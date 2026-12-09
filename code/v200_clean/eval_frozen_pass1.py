"""严格对齐 Codex 评测协议的【冻结技能库 pass@1 未见测试集评测脚本】。

评测铁律（100% 对齐 Codex `sw_sp_frozen` 与 `awm_full90_dec05`）：
1. 冻结训练期学出的 `skill_library.json`（测试期间严禁修改技能库、严禁调用方法二、严禁任何失败反思或重试）；
2. 全部评测任务严格未见（与 10 题训练任务 及 技能库所有 `verified_task_ids` 100% 互斥！）：
   - SW：直接取自 Codex 官方 `codex_sw_plan.json["test"]`（211 题官方测试集）中覆盖已训练家族的前 N 道未见测试题；
   - AW：取自同场景未见变体（严格排除训练 10 题及全部 L1 探索题）或官方 `dev.txt` 未见题；
3. 每道题严格只跑 **1 次 (`pass@1`, `T=0.0`)**，对比：
   - `raw_9b_pass1`：裸 9B 空库单次执行；
   - `ours_frozen_pass1`：加载冻结技能库后的技能感知规划 + 零提示单次执行（零方法二、零重试！）。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Set, Tuple

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.baselines.runners import run_single_native_episode
from v200_clean.core.llm import LLMClient
from v200_clean.envs.base import BaseEnvAdapter


def _select_sw_unseen_test_tasks(
    library: SkillLibrary,
    n_tasks: int = 10,
) -> Tuple[List[str], Callable[[str], BaseEnvAdapter]]:
    from v200_clean.envs.sw_env import ScienceWorldEnvAdapter, load_codex_sw_plan

    plan = load_codex_sw_plan()
    train_pilot = plan["train"][:10]
    trained_families = list(dict.fromkeys(name for name, _ in train_pilot))

    seen_ids: Set[str] = {f"scienceworld-{n}-{int(v)}" for n, v in train_pilot}
    for sk in library.list_all():
        seen_ids.update(sk.verified_task_ids)

    # 严格从 Codex 官方 test 集（211 题）按已训练家族轮询挑选 10 道 100% 未见测试题
    by_fam: Dict[str, List[Tuple[str, int]]] = {f: [] for f in trained_families}
    for name, var in plan["test"]:
        tid = f"scienceworld-{name}-{int(var)}"
        if name in by_fam and tid not in seen_ids:
            by_fam[name].append((name, int(var)))

    selected: List[Tuple[str, int]] = []
    # 轮询已训练家族保证均衡覆盖，绝不挑软柿子
    round_idx = 0
    while len(selected) < n_tasks:
        added = False
        for fam in trained_families:
            if round_idx < len(by_fam[fam]):
                selected.append(by_fam[fam][round_idx])
                added = True
                if len(selected) >= n_tasks:
                    break
        if not added:
            break
        round_idx += 1

    id_to_pair: Dict[str, Tuple[str, int]] = {}
    tids: List[str] = []
    for name, var in selected:
        tid = f"scienceworld-{name}-{var}"
        id_to_pair[tid] = (name, var)
        tids.append(tid)

    def make_env(tid: str) -> BaseEnvAdapter:
        name, var = id_to_pair[tid]
        return ScienceWorldEnvAdapter(name, var, simplifications="easy", max_steps=30)

    return tids, make_env


def _select_aw_unseen_test_tasks(
    library: SkillLibrary,
    n_tasks: int = 10,
    split: str = "in_range_unseen",
) -> Tuple[List[str], Callable[[str], BaseEnvAdapter]]:
    from v200_clean.envs.aw_env import APPWORLD_ROOT_DEFAULT, AppWorldEnvAdapter, load_codex_aw_protocol

    proto = load_codex_aw_protocol()
    train_order = list(proto["train_order"])
    pilot_10 = train_order[:10]
    pilot_bases = list(dict.fromkeys(t.split("_")[0] for t in pilot_10))

    seen_ids: Set[str] = set(pilot_10)
    for sk in library.list_all():
        seen_ids.update(sk.verified_task_ids)

    selected: List[str] = []
    if split == "dev":
        dev_file = Path(APPWORLD_ROOT_DEFAULT) / "data" / "datasets" / "dev.txt"
        dev_ids = [x.strip() for x in dev_file.read_text(encoding="utf-8").splitlines() if x.strip()]
        selected = [t for t in dev_ids if t not in seen_ids][:n_tasks]
    else:
        # 严格挑选每个训练场景族留出的最后 1 个 100% 未见变体（绝未进入训练 10 题或 L1 探索池！），不足再用 dev.txt 补齐
        for base in pilot_bases:
            cands = [tid for tid in train_order if tid.split("_")[0] == base and tid not in seen_ids and tid not in selected]
            if cands:
                selected.append(cands[-1])
            if len(selected) >= n_tasks:
                break
        if len(selected) < n_tasks:
            dev_file = Path(APPWORLD_ROOT_DEFAULT) / "data" / "datasets" / "dev.txt"
            dev_ids = [x.strip() for x in dev_file.read_text(encoding="utf-8").splitlines() if x.strip()]
            for tid in dev_ids:
                if tid not in seen_ids and tid not in selected:
                    selected.append(tid)
                    if len(selected) >= n_tasks:
                        break

    def make_env(tid: str) -> BaseEnvAdapter:
        return AppWorldEnvAdapter(tid, max_steps=50)

    return selected, make_env


def main() -> None:
    parser = argparse.ArgumentParser(description="Codex-aligned Frozen Skill Library pass@1 evaluation on unseen tasks")
    parser.add_argument("--env", choices=["sw", "aw"], required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--n-tasks", type=int, default=10)
    parser.add_argument("--aw-split", choices=["in_range_unseen", "dev"], default="in_range_unseen")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient()
    library = SkillLibrary()
    library.load_dict(json.loads(args.library.read_text(encoding="utf-8")))
    print(
        f"[frozen_pass@1] Loaded FROZEN library: L0={sum(1 for s in library.list_all() if s.level == 0)}, "
        f"L1={sum(1 for s in library.list_all() if s.level >= 1)}",
        flush=True,
    )

    if args.env == "sw":
        test_ids, make_env = _select_sw_unseen_test_tasks(library, n_tasks=args.n_tasks)
    else:
        test_ids, make_env = _select_aw_unseen_test_tasks(library, n_tasks=args.n_tasks, split=args.aw_split)

    print(f"[frozen_pass@1] Strictly UNSEEN test tasks ({len(test_ids)}): {test_ids}", flush=True)

    raw_rows: List[Dict[str, Any]] = []
    ours_rows: List[Dict[str, Any]] = []
    t_all = time.perf_counter()

    for idx, tid in enumerate(test_ids, 1):
        print(f"\n--- [UNSEEN TEST {idx}/{len(test_ids)}] {tid} ---", flush=True)
        # 1. 裸 9B 空库 pass@1 (T=0.0, 1 attempt)
        e_raw = make_env(tid)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=args.seed)
        finally:
            e_raw.close()
        raw_rows.append(
            {"task_id": tid, "won": tr_raw.won, "score": tr_raw.score, "steps": tr_raw.total_steps, "wall": round(tr_raw.wall_sec, 1)}
        )

        # 2. 我方冻结技能库 pass@1 (训练与测试统一的长程任务流图执行骨架！
        # M1 构出验证后的任务流图 G -> 逐节点严格挂载 L1 SUBSUMES / L0 EQUAL 冻结技能 -> M2 按流图顺畅单次跑完，零方法二、零重试、零提前硬截断！)
        e_plan = make_env(tid)
        try:
            init_obs, _ = e_plan.reset()
            plan = build_and_verify_task_plan(e_plan, init_obs, llm, max_revisions=1, library=library, seed=args.seed)
        finally:
            e_plan.close()

        e_ours = make_env(tid)
        try:
            tr_ours = execute_plan_step_by_step(
                env=e_ours,
                plan=plan,
                llm=llm,
                library=library,
                repair_diag=None,
                is_replay_verification=True,
                allow_early_stop_on_stage_fail=False,  # 测试态严禁粗暴提前截断，顺畅走完整张任务流图！
                temperature=0.0,
                seed=args.seed,
            )
        finally:
            e_ours.close()

        bound = tr_ours.meta.get("bound_skills", {})
        ours_rows.append(
            {
                "task_id": tid,
                "won": tr_ours.won,
                "score": tr_ours.score,
                "steps": tr_ours.total_steps,
                "wall": round(tr_ours.wall_sec, 1),
                "num_subtasks": len(plan.subtasks),
                "bound_skills": bound,
                "skill_hit": bool(bound),
            }
        )
        print(
            f"  raw_9b_pass1 : won={str(tr_raw.won):5s} score={tr_raw.score:5.1f} steps={tr_raw.total_steps:2d} | "
            f"ours_frozen_pass1: won={str(tr_ours.won):5s} score={tr_ours.score:5.1f} steps={tr_ours.total_steps:2d} bound={bound}",
            flush=True,
        )

    def _agg(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        n = max(1, len(rows))
        w = sum(1 for r in rows if r["won"])
        return {
            "n": len(rows),
            "pass_at_1": w,
            "pass_at_1_rate": round(100.0 * w / n, 1),
            "avg_score": round(sum(r["score"] for r in rows) / n, 1),
            "avg_steps": round(sum(r["steps"] for r in rows) / n, 1),
            "skill_hit_tasks": sum(1 for r in rows if r.get("skill_hit")),
        }

    summary = {
        "env": args.env,
        "library": str(args.library),
        "elapsed_sec": round(time.perf_counter() - t_all, 1),
        "raw_9b_pass1": _agg(raw_rows),
        "ours_frozen_pass1": _agg(ours_rows),
        "raw_rows": raw_rows,
        "ours_rows": ours_rows,
    }
    (args.out_dir / "frozen_pass1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n================ FROZEN SKILL LIBRARY pass@1 SUMMARY ================", flush=True)
    print(f"  raw_9b_pass1      : {summary['raw_9b_pass1']}", flush=True)
    print(f"  ours_frozen_pass1 : {summary['ours_frozen_pass1']}", flush=True)


if __name__ == "__main__":
    main()
