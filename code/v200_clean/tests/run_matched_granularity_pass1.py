"""严格受控检索评测：在匹配现有已验证正确技能精确粒度范围的 10 道严格未见测试题上验证冻结 pass@1 上限。

铁律：
1. 100% 使用磁盘已落盘的真实演化技能（gate2_v523_sw + pilot10_sw_v525 中无缺陷已验证技能），零手工编写任何一行技能步骤；
2. 10 道测试题与所有训练题、verified_task_ids、source_task_id 100% 互斥（硬断言零数据泄漏）；
3. 严格单次冻结 pass@1（T=0.0, seed=42，零方法二、零重试），同场对比 raw_9b_pass1 与 ours_controlled_pass1。
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.baselines.runners import run_single_native_episode
from v200_clean.core.llm import LLMClient
from v200_clean.envs.sw_env import ScienceWorldEnvAdapter


def main() -> None:
    out_dir = ROOT / "v200_clean" / "runs" / "frozen_pass1_sw_matched10"
    out_dir.mkdir(parents=True, exist_ok=True)
    g2 = json.loads((ROOT / "v200_clean" / "runs" / "gate2_v523_sw" / "skill_library.json").read_text(encoding="utf-8"))
    p10 = json.loads((ROOT / "v200_clean" / "runs" / "pilot10_sw_v525" / "skill_library.json").read_text(encoding="utf-8"))

    keep_p10_ids = {"L0_teleport-to-outside_cd6720", "L0_measure-temperature-and-conditionally-place_30b4b2"}
    merged_skills = list(g2["skills"]) + [s for s in p10["skills"] if s["skill_id"] in keep_p10_ids]
    lib_dict = {
        "count": len(merged_skills),
        "l0_count": sum(1 for s in merged_skills if s.get("level", 0) == 0),
        "l1_count": sum(1 for s in merged_skills if s.get("level", 0) >= 1),
        "skills": merged_skills,
    }
    (out_dir / "clean_existing_library.json").write_text(json.dumps(lib_dict, ensure_ascii=False, indent=2), encoding="utf-8")

    library = SkillLibrary()
    library.load_dict(lib_dict)
    seen_ids = set()
    for sk in library.list_all():
        seen_ids.update(sk.verified_task_ids)
        if sk.source_task_id:
            seen_ids.add(sk.source_task_id)

    matched_tasks = [
        ("task-10-use-thermometer", 214),
        ("task-10-use-thermometer", 61),
        ("task-10-use-thermometer", 171),
        ("task-10-use-thermometer", 132),
        ("task-2a-test-conductivity", 417),
        ("task-2a-test-conductivity", 397),
        ("task-2a-test-conductivity", 677),
        ("task-6-lifespan-(longest-lived-then-shortest-lived)", 93),
        ("task-6-lifespan-(longest-lived-then-shortest-lived)", 94),
        ("task-6-lifespan-(longest-lived-then-shortest-lived)", 95),
    ]
    for n, v in matched_tasks:
        tid = f"scienceworld-{n}-{v}"
        assert tid not in seen_ids, f"Leak detected: {tid}"

    print(
        f"[matched_pass@1] Loaded EXISTING VERIFIED CLEAN library: total={len(library.skills)} "
        f"(L0={lib_dict['l0_count']}, L1={lib_dict['l1_count']})",
        flush=True,
    )
    llm = LLMClient()
    raw_rows, ours_rows = [], []
    t0 = time.perf_counter()

    for idx, (n, v) in enumerate(matched_tasks, 1):
        tid = f"scienceworld-{n}-{v}"
        print(f"\n--- [MATCHED-GRANULARITY UNSEEN TEST {idx}/10] {tid} ---", flush=True)
        e_raw = ScienceWorldEnvAdapter(n, v, simplifications="easy", max_steps=30)
        try:
            tr_raw = run_single_native_episode(e_raw, llm, extra_guidance="", temperature=0.0, seed=42)
        finally:
            e_raw.close()
        raw_rows.append({"task_id": tid, "won": tr_raw.won, "score": tr_raw.score, "steps": tr_raw.total_steps})

        e_pl = ScienceWorldEnvAdapter(n, v, simplifications="easy", max_steps=30)
        try:
            io, _ = e_pl.reset()
            pl = build_and_verify_task_plan(e_pl, io, llm, max_revisions=1, library=library, seed=42)
        finally:
            e_pl.close()

        e_ours = ScienceWorldEnvAdapter(n, v, simplifications="easy", max_steps=30)
        try:
            tr_ours = execute_plan_step_by_step(
                env=e_ours,
                plan=pl,
                llm=llm,
                library=library,
                repair_diag=None,
                is_replay_verification=True,
                allow_early_stop_on_stage_fail=False,
                temperature=0.0,
                seed=42,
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
                "plan": [s.granularity.compact_str() for s in pl.subtasks],
                "bound_skills": bound,
                "skill_hit": bool(bound),
            }
        )
        print(
            f"  raw_9b_pass1 : won={str(tr_raw.won):5s} score={tr_raw.score:5.1f} steps={tr_raw.total_steps:2d} | "
            f"ours_controlled_pass1: won={str(tr_ours.won):5s} score={tr_ours.score:5.1f} steps={tr_ours.total_steps:2d} bound={bound}",
            flush=True,
        )

    def _agg(rows):
        n_ = len(rows)
        w_ = sum(1 for r in rows if r["won"])
        return {
            "n": n_,
            "pass_at_1": w_,
            "pass_at_1_rate": round(100.0 * w_ / n_, 1),
            "avg_score": round(sum(r["score"] for r in rows) / n_, 1),
            "avg_steps": round(sum(r["steps"] for r in rows) / n_, 1),
            "skill_hit_tasks": sum(1 for r in rows if r.get("skill_hit")),
        }

    summary = {
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "raw_9b_pass1": _agg(raw_rows),
        "ours_controlled_pass1": _agg(ours_rows),
        "raw_rows": raw_rows,
        "ours_rows": ours_rows,
    }
    (out_dir / "matched_pass1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n================ MATCHED-GRANULARITY FROZEN pass@1 SUMMARY ================", flush=True)
    print("  raw_9b_pass1          :", summary["raw_9b_pass1"], flush=True)
    print("  ours_controlled_pass1 :", summary["ours_controlled_pass1"], flush=True)


if __name__ == "__main__":
    main()
