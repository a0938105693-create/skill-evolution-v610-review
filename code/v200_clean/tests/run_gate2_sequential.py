"""升级版 Gate 2: 跨题串行带库演化 + NSI 强类型控制流技能质检与未见集冻结 pass@1 验收。

绝不做孤立单题测试！严格串行演化同一份 SkillLibrary：
  - SW: T01 (test-conductivity-412) -> T02 (find-animal-0)，验证跨题零毒技能、零负迁移、NSI 控制流 L0/L1 质量与严格偏序，并测未见 find-animal-225 & lifespan-93；
  - AW: T01 (302c169_3) -> T02 (60d0b5b_1)（严格留空 302c169_2 与 60d0b5b_3），验证 NSI 控制流 L0/L1 质量与严格偏序，并测未见 302c169_2 & 60d0b5b_3。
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
from v200_clean.core.schemas import compare_granularity, validate_skill_infoflow


def _audit_library(library: SkillLibrary) -> Dict[str, Any]:
    subsumes_ok = True
    infoflow_ok = True
    report = []
    for sk in library.list_all():
        flow = validate_skill_infoflow(sk)
        if not flow["valid"]:
            infoflow_ok = False
        sub_rels = []
        if sk.level >= 1:
            for cid in sk.parent_or_children_ids:
                ch = library.skills.get(cid)
                if ch:
                    rel = compare_granularity(sk.granularity, ch.granularity)["relation"]
                    sub_rels.append(f"{ch.name}=>{rel}")
                    if rel != "SUBSUMES":
                        subsumes_ok = False
        report.append(
            {
                "skill_id": sk.skill_id,
                "level": sk.level,
                "scope": sk.granularity.compact_str(),
                "outputs": sk.outputs,
                "workflow_nodes": len(sk.workflow),
                "infoflow_valid": flow["valid"],
                "infoflow_warnings": flow["warnings"],
                "subsumes": sub_rels,
                "rendered_preview": sk.render_for_actor(),
            }
        )
    return {"subsumes_ok": subsumes_ok, "infoflow_ok": infoflow_ok, "skills": report}


def run_sw_seq(out_dir: Path, seed: int = 42) -> None:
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
    unseen_targets = [("task-3-find-animal", 225)]
    for n, v in sw_plan["test"]:
        if "lifespan" in n and int(v) == 93:
            unseen_targets.append((n, 93))
            break

    id_to_pair: Dict[str, tuple[str, int]] = {}
    for n, v in train_targets + unseen_targets:
        id_to_pair[f"scienceworld-{n}-{v}"] = (n, v)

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
        print(f"\n================ [SEQ GATE 2 SW] {tid} ================", flush=True)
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
        (out_dir / "skill_library.json").write_text(json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"  [RESULT] {tid}: won={res['won']} att={res['attempts_to_solve']}/{res['attempts_used']} "
            f"score={res['best_score']} steps={res['total_env_steps']} bound1={res.get('bound_skills_attempt1')} "
            f"L0+={len(res['admitted_l0'])} lib={res['library_snapshot_counts']}",
            flush=True,
        )

    lib_audit = _audit_library(library)
    frozen_rows = []
    for n, v in unseen_targets:
        tid = f"scienceworld-{n}-{v}"
        e_raw = make_env(tid)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=seed)
        finally:
            e_raw.close()
        e_pl = make_env(tid)
        try:
            io, _ = e_pl.reset()
            pl = build_and_verify_task_plan(e_pl, io, llm, max_revisions=1, library=library, seed=seed)
        finally:
            e_pl.close()
        e_o = make_env(tid)
        try:
            tr_o = execute_plan_step_by_step(
                e_o, pl, llm, library=library, is_replay_verification=True, allow_early_stop_on_stage_fail=False, temperature=0.0, seed=seed
            )
        finally:
            e_o.close()
        row = {
            "task_id": tid,
            "raw": {"won": tr_raw.won, "score": tr_raw.score, "steps": tr_raw.total_steps},
            "ours": {"won": tr_o.won, "score": tr_o.score, "steps": tr_o.total_steps, "bound": tr_o.meta.get("bound_skills", {})},
        }
        frozen_rows.append(row)
        print(f"  [FROZEN UNSEEN] {tid}: raw={row['raw']} | ours={row['ours']}", flush=True)

    summary = {
        "env": "sw",
        "train_solved": sum(1 for r in train_rows if r["won"]),
        "train_total": len(train_rows),
        "library_audit": {k: v for k, v in lib_audit.items() if k != "skills"},
        "skills_count": len(lib_audit["skills"]),
        "frozen_unseen_rows": frozen_rows,
        "skills_detail": lib_audit["skills"],
    }
    (out_dir / "gate2_seq_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[SEQ GATE 2 SW DONE] solved={summary['train_solved']}/{summary['train_total']} audit={summary['library_audit']}", flush=True)


def run_aw_seq(out_dir: Path, seed: int = 42) -> None:
    from v200_clean.envs.aw_env import AppWorldEnvAdapter, load_codex_aw_protocol

    out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient()
    library = SkillLibrary()
    abstracted_intents: Set[str] = set()
    proto = load_codex_aw_protocol()
    train_order = list(proto["train_order"])

    train_targets = ["302c169_3", "60d0b5b_1"]
    unseen_targets = ["302c169_2", "60d0b5b_3"]  # 严格从探索池留空！
    excluded = set(train_targets) | set(unseen_targets)

    # 探索池放入同族第 2 变体 (302c169_1, 60d0b5b_2) + 其余训练池题，确保与 unseen_targets 100% 互斥
    pool_ids = [t for t in train_order if t not in excluded and (t.startswith("302c169_") or t.startswith("60d0b5b_"))]
    for t in train_order[10:45]:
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
        print(f"\n================ [SEQ GATE 2 AW] {tid} ================", flush=True)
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
        (out_dir / "skill_library.json").write_text(json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"  [RESULT] {tid}: won={res['won']} att={res['attempts_to_solve']}/{res['attempts_used']} "
            f"score={res['best_score']} steps={res['total_env_steps']} bound1={res.get('bound_skills_attempt1')} "
            f"L0+={len(res['admitted_l0'])} lib={res['library_snapshot_counts']}",
            flush=True,
        )

    lib_audit = _audit_library(library)
    frozen_rows = []
    for tid in unseen_targets:
        e_raw = make_env(tid)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=seed)
        finally:
            e_raw.close()
        e_pl = make_env(tid)
        try:
            io, _ = e_pl.reset()
            pl = build_and_verify_task_plan(e_pl, io, llm, max_revisions=1, library=library, seed=seed)
        finally:
            e_pl.close()
        e_o = make_env(tid)
        try:
            tr_o = execute_plan_step_by_step(
                e_o, pl, llm, library=library, is_replay_verification=True, allow_early_stop_on_stage_fail=False, temperature=0.0, seed=seed
            )
        finally:
            e_o.close()
        row = {
            "task_id": tid,
            "raw": {"won": tr_raw.won, "score": tr_raw.score, "steps": tr_raw.total_steps},
            "ours": {"won": tr_o.won, "score": tr_o.score, "steps": tr_o.total_steps, "bound": tr_o.meta.get("bound_skills", {})},
        }
        frozen_rows.append(row)
        print(f"  [FROZEN UNSEEN] {tid}: raw={row['raw']} | ours={row['ours']}", flush=True)

    summary = {
        "env": "aw",
        "train_solved": sum(1 for r in train_rows if r["won"]),
        "train_total": len(train_rows),
        "library_audit": {k: v for k, v in lib_audit.items() if k != "skills"},
        "skills_count": len(lib_audit["skills"]),
        "frozen_unseen_rows": frozen_rows,
        "skills_detail": lib_audit["skills"],
    }
    (out_dir / "gate2_seq_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[SEQ GATE 2 AW DONE] solved={summary['train_solved']}/{summary['train_total']} audit={summary['library_audit']}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", choices=["sw", "aw"], required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    t0 = time.perf_counter()
    if args.env == "sw":
        run_sw_seq(args.out_dir, seed=args.seed)
    else:
        run_aw_seq(args.out_dir, seed=args.seed)
    print(f"[SEQ GATE 2 {args.env.upper()}] elapsed={time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
