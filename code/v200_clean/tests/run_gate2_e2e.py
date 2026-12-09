"""Gate 2: 2+2 端到端全链路闭环验收（M1 -> M2 任务流图 -> M3 方法二 -> M4 逐阶段攻克 -> M5 零提示回放 -> M6 L0->L1 -> M7 冻结 pass@1）。

验收目标：
  - SW: 训练 2 道核心代表题 (test-conductivity-412, find-animal-0) + 冻结 pass@1 测 2 道严格未见 test 题 (find-animal-225, lifespan-93)；
  - AW: 训练 2 道历史硬骨头题 (302c169_3, 60d0b5b_1) + 冻结 pass@1 测 1 道严格未见同族兄弟题 (302c169_1)；
  - 完整落盘 traces/ 与 skill_library.json，供逐行人工核查流图推进流畅度、事实卡压缩保真度、零前缀锁死与 L1 SUBSUMES L0。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Set

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.agents.pipeline import run_ours_on_task
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.baselines.runners import run_single_native_episode
from v200_clean.core.llm import LLMClient
from v200_clean.core.schemas import compare_granularity


def run_sw_gate2(out_dir: Path, seed: int = 42) -> None:
    from v200_clean.envs.sw_env import ScienceWorldEnvAdapter, load_codex_sw_plan

    out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient()
    library = SkillLibrary()
    abstracted_intents: Set[str] = set()

    sw_plan = load_codex_sw_plan()
    train_targets = [
        ("task-2a-test-conductivity", 412),
        ("task-3-find-animal", 0),
    ]
    unseen_targets = [
        ("task-3-find-animal", 225),
        ("task-3-longest-lived-then-shortest-lived", 93),
    ]
    # 查找 lifespan-93 真实任务名（对齐 codex_sw_plan.json["test"]）
    for n, v in sw_plan["test"]:
        if "lifespan" in n and int(v) == 93:
            unseen_targets[1] = (n, 93)
            break

    id_to_pair: Dict[str, tuple[str, int]] = {}
    for n, v in train_targets + unseen_targets:
        id_to_pair[f"scienceworld-{n}-{v}"] = (n, v)

    # 构造仅限 train[10:] 且与 train_targets / unseen_targets 100% 互斥的探索池
    excluded = set(id_to_pair.keys())
    pool_catalog: List[Dict[str, str]] = []
    fam_cnt: Dict[str, int] = {}
    for n, v in sw_plan["train"][10:130]:
        tid = f"scienceworld-{n}-{int(v)}"
        if tid in excluded or fam_cnt.get(n, 0) >= 3:
            continue
        fam_cnt[n] = fam_cnt.get(n, 0) + 1
        id_to_pair[tid] = (n, int(v))
        e = ScienceWorldEnvAdapter(n, int(v), simplifications="easy", max_steps=30)
        try:
            e.reset()
            pool_catalog.append({"task_id": tid, "family": n, "instruction": e.task_instruction})
        finally:
            e.close()

    def make_env(tid: str):
        n, v = id_to_pair[tid]
        return ScienceWorldEnvAdapter(n, v, simplifications="easy", max_steps=30)

    train_rows = []
    for n, v in train_targets:
        tid = f"scienceworld-{n}-{v}"
        print(f"\n================ [GATE 2 SW TRAIN] {tid} ================", flush=True)
        res = run_ours_on_task(
            task_id=tid,
            env_factory=lambda t=tid: make_env(t),
            env_factory_by_id=make_env,
            library=library,
            llm=llm,
            train_pool_catalog=pool_catalog,
            abstracted_intents=abstracted_intents,
            max_attempts=4,
            per_stage_m2_budget=3,
            max_total_attempts=8,
            enable_abstraction=True,
            max_probe_tasks=2,
            trace_dump_dir=out_dir / "traces",
            seed=seed,
        )
        train_rows.append(res)
        (out_dir / "skill_library.json").write_text(
            json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            f"  [SW TRAIN RESULT] {tid}: won={res['won']} p@1={res['pass_at_1']} w@4={res['won_at_4']} "
            f"att={res['attempts_to_solve']}/{res['attempts_used']} score={res['best_score']} "
            f"steps={res['total_env_steps']} L0+={len(res['admitted_l0'])} "
            f"lib(L0={res['library_snapshot_counts']['l0']},L1={res['library_snapshot_counts']['l1']})",
            flush=True,
        )

    # 校验所有 L1 严格 SUBSUMES 其子 L0
    subsumes_ok = True
    for sk in library.list_all():
        if sk.level >= 1:
            for cid in sk.parent_or_children_ids:
                ch = library.skills.get(cid)
                if ch:
                    rel = compare_granularity(sk.granularity, ch.granularity)["relation"]
                    print(f"  [L1 SUBSUMES CHECK] {sk.name} vs {ch.name} => {rel}", flush=True)
                    if rel != "SUBSUMES":
                        subsumes_ok = False

    # 冻结技能库 pass@1 未见 test 题验收
    frozen_rows = []
    for n, v in unseen_targets:
        tid = f"scienceworld-{n}-{v}"
        print(f"\n================ [GATE 2 SW FROZEN pass@1 UNSEEN] {tid} ================", flush=True)
        e_raw = make_env(tid)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=seed)
        finally:
            e_raw.close()
        e_pl = make_env(tid)
        try:
            init_obs, _ = e_pl.reset()
            pl = build_and_verify_task_plan(e_pl, init_obs, llm, max_revisions=1, library=library, seed=seed)
        finally:
            e_pl.close()
        e_ours = make_env(tid)
        try:
            tr_ours = execute_plan_step_by_step(
                env=e_ours,
                plan=pl,
                llm=llm,
                library=library,
                is_replay_verification=True,
                allow_early_stop_on_stage_fail=False,
                temperature=0.0,
                seed=seed,
            )
        finally:
            e_ours.close()
        row = {
            "task_id": tid,
            "raw_won": tr_raw.won,
            "raw_score": tr_raw.score,
            "raw_steps": tr_raw.total_steps,
            "ours_won": tr_ours.won,
            "ours_score": tr_ours.score,
            "ours_steps": tr_ours.total_steps,
            "bound_skills": tr_ours.meta.get("bound_skills", {}),
        }
        frozen_rows.append(row)
        print(f"  [SW FROZEN] {tid}: raw=({tr_raw.won},{tr_raw.score},{tr_raw.total_steps}st) | ours=({tr_ours.won},{tr_ours.score},{tr_ours.total_steps}st) bound={row['bound_skills']}", flush=True)

    summary = {
        "env": "sw",
        "train_solved": sum(1 for r in train_rows if r["won"]),
        "train_total": len(train_rows),
        "subsumes_ok": subsumes_ok,
        "library_counts": {
            "l0": sum(1 for s in library.list_all() if s.level == 0),
            "l1": sum(1 for s in library.list_all() if s.level >= 1),
        },
        "train_rows": [
            {
                "task_id": r["task_id"],
                "won": r["won"],
                "pass_at_1": r["pass_at_1"],
                "won_at_4": r["won_at_4"],
                "attempts": f"{r['attempts_to_solve']}/{r['attempts_used']}",
                "score": r["best_score"],
                "steps": r["total_env_steps"],
                "admitted_l0": [x["name"] for x in r["admitted_l0"]],
                "abstraction_logs": r["abstraction_logs"],
            }
            for r in train_rows
        ],
        "frozen_unseen_rows": frozen_rows,
    }
    (out_dir / "gate2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n================ GATE 2 SW SUMMARY ================", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


def run_aw_gate2(out_dir: Path, seed: int = 42) -> None:
    from v200_clean.envs.aw_env import AppWorldEnvAdapter, load_codex_aw_protocol

    out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient()
    library = SkillLibrary()
    abstracted_intents: Set[str] = set()

    proto = load_codex_aw_protocol()
    train_order = list(proto["train_order"])
    train_targets = ["302c169_3", "60d0b5b_1"]
    unseen_targets = ["302c169_1"]  # 严格从探索池排除，作为未见同族兄弟题测冻结 pass@1！

    excluded = set(train_targets) | set(unseen_targets)
    # 探索池仅取 train_order 中非目标题且包含同族兄弟 302c169_2 / 60d0b5b_2 等的 30 题
    pool_ids = [t for t in train_order if t not in excluded and (t.startswith("302c169_") or t.startswith("60d0b5b_"))]
    for t in train_order[10:40]:
        if t not in excluded and t not in pool_ids:
            pool_ids.append(t)
    pool_ids = pool_ids[:30]

    pool_catalog: List[Dict[str, str]] = []
    for tid in pool_ids:
        e = AppWorldEnvAdapter(tid, max_steps=50)
        try:
            e.reset()
            pool_catalog.append({"task_id": tid, "instruction": e.task_instruction})
        finally:
            e.close()

    def make_env(tid: str):
        return AppWorldEnvAdapter(tid, max_steps=50)

    train_rows = []
    for tid in train_targets:
        print(f"\n================ [GATE 2 AW TRAIN] {tid} ================", flush=True)
        res = run_ours_on_task(
            task_id=tid,
            env_factory=lambda t=tid: make_env(t),
            env_factory_by_id=make_env,
            library=library,
            llm=llm,
            train_pool_catalog=pool_catalog,
            abstracted_intents=abstracted_intents,
            max_attempts=4,
            per_stage_m2_budget=3,
            max_total_attempts=8,
            enable_abstraction=True,
            max_probe_tasks=2,
            trace_dump_dir=out_dir / "traces",
            seed=seed,
        )
        train_rows.append(res)
        (out_dir / "skill_library.json").write_text(
            json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            f"  [AW TRAIN RESULT] {tid}: won={res['won']} p@1={res['pass_at_1']} w@4={res['won_at_4']} "
            f"att={res['attempts_to_solve']}/{res['attempts_used']} score={res['best_score']} "
            f"steps={res['total_env_steps']} L0+={len(res['admitted_l0'])} "
            f"lib(L0={res['library_snapshot_counts']['l0']},L1={res['library_snapshot_counts']['l1']})",
            flush=True,
        )

    subsumes_ok = True
    for sk in library.list_all():
        if sk.level >= 1:
            for cid in sk.parent_or_children_ids:
                ch = library.skills.get(cid)
                if ch:
                    rel = compare_granularity(sk.granularity, ch.granularity)["relation"]
                    print(f"  [L1 SUBSUMES CHECK] {sk.name} vs {ch.name} => {rel}", flush=True)
                    if rel != "SUBSUMES":
                        subsumes_ok = False

    frozen_rows = []
    for tid in unseen_targets:
        print(f"\n================ [GATE 2 AW FROZEN pass@1 UNSEEN] {tid} ================", flush=True)
        e_raw = make_env(tid)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=seed)
        finally:
            e_raw.close()
        e_pl = make_env(tid)
        try:
            init_obs, _ = e_pl.reset()
            pl = build_and_verify_task_plan(e_pl, init_obs, llm, max_revisions=1, library=library, seed=seed)
        finally:
            e_pl.close()
        e_ours = make_env(tid)
        try:
            tr_ours = execute_plan_step_by_step(
                env=e_ours,
                plan=pl,
                llm=llm,
                library=library,
                is_replay_verification=True,
                allow_early_stop_on_stage_fail=False,
                temperature=0.0,
                seed=seed,
            )
        finally:
            e_ours.close()
        row = {
            "task_id": tid,
            "raw_won": tr_raw.won,
            "raw_score": tr_raw.score,
            "raw_steps": tr_raw.total_steps,
            "ours_won": tr_ours.won,
            "ours_score": tr_ours.score,
            "ours_steps": tr_ours.total_steps,
            "bound_skills": tr_ours.meta.get("bound_skills", {}),
        }
        frozen_rows.append(row)
        print(f"  [AW FROZEN] {tid}: raw=({tr_raw.won},{tr_raw.score},{tr_raw.total_steps}st) | ours=({tr_ours.won},{tr_ours.score},{tr_ours.total_steps}st) bound={row['bound_skills']}", flush=True)

    summary = {
        "env": "aw",
        "train_solved": sum(1 for r in train_rows if r["won"]),
        "train_total": len(train_rows),
        "subsumes_ok": subsumes_ok,
        "library_counts": {
            "l0": sum(1 for s in library.list_all() if s.level == 0),
            "l1": sum(1 for s in library.list_all() if s.level >= 1),
        },
        "train_rows": [
            {
                "task_id": r["task_id"],
                "won": r["won"],
                "pass_at_1": r["pass_at_1"],
                "won_at_4": r["won_at_4"],
                "attempts": f"{r['attempts_to_solve']}/{r['attempts_used']}",
                "score": r["best_score"],
                "steps": r["total_env_steps"],
                "admitted_l0": [x["name"] for x in r["admitted_l0"]],
                "abstraction_logs": r["abstraction_logs"],
            }
            for r in train_rows
        ],
        "frozen_unseen_rows": frozen_rows,
    }
    (out_dir / "gate2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n================ GATE 2 AW SUMMARY ================", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", choices=["sw", "aw"], required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    t0 = time.perf_counter()
    if args.env == "sw":
        run_sw_gate2(args.out_dir, seed=args.seed)
    else:
        run_aw_gate2(args.out_dir, seed=args.seed)
    print(f"[GATE 2 {args.env.upper()}] Total elapsed: {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
