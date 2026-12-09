"""v200_clean 10 题严格对照实验主驱动（支持 ScienceWorld & AppWorld，严格对齐 Codex 数据集配置）。

对比 5 臂（同单卡 GPU3 9B-4bit、同 Codex 提示与步数上限、同最大重试次数 max_attempts=4）：
  1. raw_9b        : 裸 9B 单次 pass@1
  2. pass_at_n     : 多次采样基线 (Pass@4, T=0.6)
  3. reflexion     : 整段轨迹反思基线 (Reflexion, K=4)
  4. error_pattern : 错误模式与教训累积基线 (EvoSkillBank + SkillPyramid 风格, K=4)
  5. ours_v200     : 我方干净多智能体方案（层级规划自检 -> 逐子任务执行与核验 -> 方法二四角色因果归因 -> 严格流程提炼与零提示回放 -> 向上变量范围抽象与范围内探索）

输出：
  - live.jsonl          : 每完成一题一臂实时落盘（支持中断安全复查）
  - skill_library.json  : 我方演化得到的完整可比较粒度技能库（L0 + L1）
  - summary.json        : 汇总表（通过率、pass@1、平均首次成功尝试次数 attempts_to_solve、环境步数、L0/L1 技能统计）
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Set

# 确保项目根目录在 sys.path 中
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from v200_clean.agents.executor import SkillLibrary
from v200_clean.agents.pipeline import run_ours_on_task
from v200_clean.baselines.runners import run_baseline_on_task, run_single_native_episode
from v200_clean.core.llm import LLMClient
from v200_clean.envs.base import BaseEnvAdapter


def _build_sw_setup(n_tasks: int = 10, pool_size: int = 120):
    from v200_clean.envs.sw_env import ScienceWorldEnvAdapter, load_codex_sw_plan

    plan = load_codex_sw_plan()
    train_items = list(plan["train"])
    pilot_items = train_items[:n_tasks]
    pool_items = train_items[n_tasks : n_tasks + pool_size]

    id_to_pair: Dict[str, tuple[str, int]] = {}
    pilot_ids: List[str] = []
    for name, var in pilot_items:
        tid = f"scienceworld-{name}-{var}"
        id_to_pair[tid] = (name, int(var))
        pilot_ids.append(tid)

    # 为训练探索池收集公开任务描述（仅限 Codex 官方 train[n_tasks:]，绝不触碰 test 或 pilot 自身）
    pool_catalog: List[Dict[str, str]] = []
    seen_fam_cnt: Dict[str, int] = {}
    for name, var in pool_items:
        if seen_fam_cnt.get(name, 0) >= 3:
            continue
        seen_fam_cnt[name] = seen_fam_cnt.get(name, 0) + 1
        tid = f"scienceworld-{name}-{var}"
        id_to_pair[tid] = (name, int(var))
        e = ScienceWorldEnvAdapter(name, int(var), simplifications="easy", max_steps=30)
        try:
            e.reset()
            pool_catalog.append({"task_id": tid, "family": name, "instruction": e.task_instruction})
        finally:
            e.close()

    def make_env(tid: str) -> BaseEnvAdapter:
        name, var = id_to_pair[tid]
        return ScienceWorldEnvAdapter(name, var, simplifications="easy", max_steps=30)

    return pilot_ids, pool_catalog, make_env


def _build_aw_setup(n_tasks: int = 10, pool_size: int = 80):
    from v200_clean.envs.aw_env import AppWorldEnvAdapter, load_codex_aw_protocol

    proto = load_codex_aw_protocol()
    train_order = list(proto["train_order"])
    pilot_ids = train_order[:n_tasks]
    # 严格留出每个 pilot 场景族在 train_order 中的最后 1 个变体作为 100% 未见范围内测试集（绝不进入探索池！）
    pilot_bases = {t.split("_")[0] for t in pilot_ids}
    heldout_unseen: Set[str] = set()
    for base in pilot_bases:
        sibs = [t for t in train_order[n_tasks:] if t.split("_")[0] == base]
        if len(sibs) >= 2:
            heldout_unseen.add(sibs[-1])
    pool_ids = [t for t in train_order[n_tasks : n_tasks + pool_size + len(heldout_unseen)] if t not in heldout_unseen][:pool_size]
    print(f"[v200_clean] AW held-out strictly unseen in-range test variants ({len(heldout_unseen)}): {sorted(heldout_unseen)}", flush=True)

    pool_catalog: List[Dict[str, str]] = []
    for tid in pool_ids:
        e = AppWorldEnvAdapter(tid, max_steps=50)
        try:
            e.reset()
            pool_catalog.append({"task_id": tid, "instruction": e.task_instruction})
        finally:
            e.close()

    def make_env(tid: str) -> BaseEnvAdapter:
        return AppWorldEnvAdapter(tid, max_steps=50)

    return pilot_ids, pool_catalog, make_env


def _summarize_results(records_by_method: Dict[str, List[Dict[str, Any]]], library: SkillLibrary) -> Dict[str, Any]:
    summary: Dict[str, Any] = {"methods": {}, "library": library.to_dict()}
    for m, rows in records_by_method.items():
        n = len(rows)
        w = sum(1 for r in rows if r.get("won"))
        solved_atts = [int(r["attempts_to_solve"]) for r in rows if r.get("won") and r.get("attempts_to_solve")]
        avg_att_solved = round(sum(solved_atts) / len(solved_atts), 2) if solved_atts else None
        avg_att_all = round(sum(int(r.get("attempts_used", 1)) for r in rows) / max(1, n), 2)
        avg_steps = round(sum(int(r.get("total_env_steps", 0)) for r in rows) / max(1, n), 1)
        avg_score = round(sum(float(r.get("best_score", 0.0)) for r in rows) / max(1, n), 1)
        p1 = sum(
            1 for r in rows
            if (r.get("pass_at_1") if "pass_at_1" in r else (r.get("attempts_to_solve") == 1))
        )
        w4 = sum(
            1 for r in rows
            if (r.get("won_at_4") if "won_at_4" in r else (r.get("won") and (r.get("attempts_to_solve") or 99) <= 4))
        )
        summary["methods"][m] = {
            "n": n,
            "pass_at_1": p1,
            "pass_at_1_rate": round(100.0 * p1 / max(1, n), 1),
            "solved_at_4": w4,
            "solve_rate_at_4": round(100.0 * w4 / max(1, n), 1),
            "solved": w,
            "solve_rate": round(100.0 * w / max(1, n), 1),
            "avg_attempts_on_solved": avg_att_solved,
            "avg_attempts_all": avg_att_all,
            "avg_env_steps": avg_steps,
            "avg_best_score": avg_score,
        }
        if m == "ours_v200":
            rows_sorted = sorted(rows, key=lambda r: r.get("task_idx", 0))
            summary["methods"][m]["learning_curve"] = [
                {
                    "task_idx": r.get("task_idx"),
                    "pass_at_1": r.get("pass_at_1"),
                    "won": r.get("won"),
                    "skill_hit_stages_attempt1": r.get("skill_hit_stages_attempt1", len(r.get("bound_skills_attempt1") or {})),
                    "num_subtasks": r.get("num_subtasks"),
                    "executions": r.get("attempts_used"),
                    "env_steps": r.get("total_env_steps"),
                    "lib_after": r.get("library_snapshot_counts"),
                }
                for r in rows_sorted
            ]
            hit = sum(r.get("skill_hit_stages_attempt1", 0) for r in rows)
            tot = sum(int(r.get("num_subtasks", 0)) for r in rows)
            summary["methods"][m]["skill_hit_rate_attempt1"] = round(100.0 * hit / max(1, tot), 1)
    lib_intents = {s.granularity.action_intent for s in library.list_all()}
    summary["library_redundancy"] = {
        "skills": len(library.skills),
        "intents": len(lib_intents),
        "l0_covered_by_l1": sum(1 for s in library.list_all() if s.level == 0 and library.is_covered_by_l1(s)),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="v200_clean 10-task SW/AW benchmark pilot")
    parser.add_argument("--env", choices=["sw", "aw"], required=True)
    parser.add_argument("--n-tasks", type=int, default=10)
    parser.add_argument("--max-attempts", type=int, default=4)
    parser.add_argument("--per-stage-budget", type=int, default=6)
    parser.add_argument("--max-total-attempts", type=int, default=28, help="ours: 逐阶段攻克的阶段尝试总上限")
    parser.add_argument("--max-plan-revisions", type=int, default=2, help="ours: 允许的最大重规划次数")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--no-abstraction", action="store_true")
    parser.add_argument("--resume", action="store_true", help="从已有 live.jsonl / skill_library.json 断点续跑未完成题与臂")
    parser.add_argument("--arms", default="raw_9b,pass_at_n,reflexion,error_pattern,ours_v200")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    live_path = args.out_dir / "live.jsonl"
    lib_path = args.out_dir / "skill_library.json"
    summary_path = args.out_dir / "summary.json"

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    llm = LLMClient()

    print(f"[v200_clean] Loading Codex dataset config for {args.env.upper()} (N={args.n_tasks})...", flush=True)
    if args.env == "sw":
        pilot_ids, pool_catalog, make_env = _build_sw_setup(n_tasks=args.n_tasks)
    else:
        pilot_ids, pool_catalog, make_env = _build_aw_setup(n_tasks=args.n_tasks)

    print(f"[v200_clean] Pilot tasks ({len(pilot_ids)}): {pilot_ids}", flush=True)
    print(f"[v200_clean] Train exploration pool size: {len(pool_catalog)} (strictly disjoint from pilot & test)", flush=True)

    library = SkillLibrary()
    abstracted_intents: Set[str] = set()
    records_by_method: Dict[str, List[Dict[str, Any]]] = {a: [] for a in arms}
    completed_keys: Set[tuple[int, str]] = set()

    if args.resume:
        if lib_path.exists():
            lib_data = json.loads(lib_path.read_text(encoding="utf-8"))
            library.load_dict(lib_data)
            for sk in library.list_all():
                if sk.level >= 1:
                    abstracted_intents.add(f"{sk.granularity.env_domain}::{sk.granularity.action_intent}")
        if live_path.exists():
            for line in live_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                m = str(row.get("method") or "")
                ti = int(row.get("task_idx", -1))
                if m in records_by_method and ti >= 0 and (ti, m) not in completed_keys:
                    records_by_method[m].append(row)
                    completed_keys.add((ti, m))
                    if m == "ours_v200":
                        for al in row.get("abstraction_logs") or []:
                            l1_id = al.get("l1_skill_id")
                            if l1_id and l1_id in library.skills:
                                sk = library.skills[l1_id]
                                abstracted_intents.add(f"{sk.granularity.env_domain}::{sk.granularity.action_intent}")
        print(
            f"[v200_clean] RESUME loaded {len(completed_keys)} completed (task, arm) rows | "
            f"Library L0={sum(1 for s in library.list_all() if s.level == 0)}, "
            f"L1={sum(1 for s in library.list_all() if s.level >= 1)} | "
            f"abstracted_intents={len(abstracted_intents)}",
            flush=True,
        )

    def _log_row(row: Dict[str, Any]) -> None:
        with live_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    t_global = time.perf_counter()
    for idx, tid in enumerate(pilot_ids):
        pending_arms = [a for a in arms if (idx, a) not in completed_keys]
        if not pending_arms:
            print(f"\n================ [{args.env.upper()} Task {idx + 1}/{len(pilot_ids)}] {tid} [SKIPPED — ALREADY COMPLETE] ================", flush=True)
            continue
        print(f"\n================ [{args.env.upper()} Task {idx + 1}/{len(pilot_ids)}] {tid} (pending={pending_arms}) ================", flush=True)

        # 公平复用确定性 Attempt 1 (T=0.0, 无提示) 于 raw_9b / pass_at_n / reflexion / error_pattern，零偏差省算力
        shared_a1 = None
        if any(a in pending_arms for a in ("raw_9b", "pass_at_n", "reflexion", "error_pattern")):
            e1 = make_env(tid)
            try:
                shared_a1 = run_single_native_episode(e1, llm, extra_guidance="", temperature=0.0, seed=args.seed)
            finally:
                e1.close()
            print(
                f"  [shared_attempt_1] won={shared_a1.won} score={shared_a1.score} steps={shared_a1.total_steps} ({shared_a1.wall_sec:.1f}s)",
                flush=True,
            )

        # 同题上各基线与 ours_v200 相互独立（ours_v200 跨题严格串行累积技能库），可同题并发打满单卡 GPU3 批处理！
        def _run_arm(arm_name: str) -> Dict[str, Any]:
            if arm_name in ("raw_9b", "pass_at_n", "reflexion", "error_pattern"):
                return run_baseline_on_task(
                    method=arm_name,
                    env_factory=lambda t=tid: make_env(t),
                    llm=llm,
                    max_attempts=args.max_attempts,
                    seed=args.seed,
                    shared_attempt1=shared_a1,
                )
            elif arm_name == "ours_v200":
                return run_ours_on_task(
                    task_id=tid,
                    env_factory=lambda t=tid: make_env(t),
                    env_factory_by_id=make_env,
                    library=library,
                    llm=llm,
                    train_pool_catalog=pool_catalog,
                    abstracted_intents=abstracted_intents,
                    max_attempts=args.max_attempts,
                    per_stage_m2_budget=args.per_stage_budget,
                    max_total_attempts=args.max_total_attempts,
                    max_plan_revisions=args.max_plan_revisions,
                    enable_abstraction=not args.no_abstraction,
                    max_probe_tasks=2,
                    trace_dump_dir=args.out_dir / "traces",
                    seed=args.seed,
                )
            raise ValueError(f"Unknown arm: {arm_name}")

        def _record_and_print(arm_name: str, res: Dict[str, Any]) -> None:
            if arm_name == "ours_v200":
                lib_path.write_text(json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
            res["task_idx"] = idx
            records_by_method[arm_name].append(res)
            completed_keys.add((idx, arm_name))
            _log_row(res)
            extra = ""
            if arm_name == "ours_v200":
                b_cnt = len(res.get("bound_skills_attempt1") or {})
                extra = (
                    f" | p@1={res['pass_at_1']} | w@4={res.get('won_at_4')} | bound1={b_cnt} | L0+={len(res['admitted_l0'])} "
                    f"| lib(L0={res['library_snapshot_counts']['l0']},L1={res['library_snapshot_counts']['l1']})"
                )
            print(
                f"  [{arm_name:14s}] won={str(res['won']):5s} att={str(res['attempts_to_solve']):4s}/{res['attempts_used']} "
                f"score={res['best_score']:5.1f} steps={res['total_env_steps']:3d} wall={res.get('solve_wall_sec', res.get('wall_sec', 0)):5.1f}s{extra}",
                flush=True,
            )

        # raw_9b 直接复用 shared_a1，无需占线程；单臂时留在主线程执行（避免 AppWorld SQLite 跨线程约束），多臂时并发跑
        par_arms = [a for a in pending_arms if a != "raw_9b"]
        if "raw_9b" in pending_arms:
            _record_and_print("raw_9b", _run_arm("raw_9b"))
        if len(par_arms) == 1:
            _record_and_print(par_arms[0], _run_arm(par_arms[0]))
        elif par_arms:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(par_arms))) as pool:
                futs = {pool.submit(_run_arm, a): a for a in par_arms}
                for fut in concurrent.futures.as_completed(futs):
                    a_name = futs[fut]
                    _record_and_print(a_name, fut.result())

        # 每题结束刷新一次汇总快照
        snap = _summarize_results(records_by_method, library)
        snap["elapsed_sec"] = round(time.perf_counter() - t_global, 1)
        snap["global_llm_usage"] = llm.usage.snapshot()
        summary_path.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n================ FINAL SUMMARY ================", flush=True)
    final_s = _summarize_results(records_by_method, library)
    final_s["elapsed_sec"] = round(time.perf_counter() - t_global, 1)
    final_s["global_llm_usage"] = llm.usage.snapshot()
    summary_path.write_text(json.dumps(final_s, ensure_ascii=False, indent=2), encoding="utf-8")
    for m, st in final_s["methods"].items():
        print(
            f"  {m:14s}: pass@1={st['pass_at_1']}/{st['n']} ({st['pass_at_1_rate']:5.1f}%) | "
            f"solved@4={st['solved_at_4']}/{st['n']} ({st['solve_rate_at_4']:5.1f}%) | "
            f"solved_all={st['solved']}/{st['n']} ({st['solve_rate']:5.1f}%) | "
            f"avg_att(solved)={st['avg_attempts_on_solved']} | avg_steps={st['avg_env_steps']} | avg_score={st['avg_best_score']}",
            flush=True,
        )
    print(f"  Skill Library: L0={final_s['library']['l0_count']}, L1={final_s['library']['l1_count']}", flush=True)


if __name__ == "__main__":
    main()
