"""Gate 2：小规模串行课程验收（同一份技能库按顺序演化），专门检验"逐步累积、逐步学会"。

SW 默认：test-conductivity-412 → use-thermometer-45 → use-thermometer-141 → use-thermometer-172（后三题同族）
AW 默认：302c169_3 → 302c169_1（同族兄弟）→ 60d0b5b_1
每题输出：Attempt 1 是否一次过、命中技能的阶段数、执行次数、阶段日志、入库技能；最后输出技能库审计（类型齐次、L1 SUBSUMES L0、信息流）。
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

from v200_clean.agents.executor import SkillLibrary
from v200_clean.agents.pipeline import run_ours_on_task
from v200_clean.core.llm import LLMClient
from v200_clean.core.schemas import check_granularity_alignment, compare_granularity, validate_skill_infoflow


def _audit(library: SkillLibrary) -> Dict[str, Any]:
    out = {"skills": [], "subsumes_ok": True, "infoflow_ok": True, "alignment_ok": True, "duplicate_equal_l0": []}
    l0s = [s for s in library.list_all() if s.level == 0]
    for i in range(len(l0s)):
        for j in range(i + 1, len(l0s)):
            if compare_granularity(l0s[i].granularity, l0s[j].granularity)["relation"] == "EQUAL":
                out["duplicate_equal_l0"].append((l0s[i].skill_id, l0s[j].skill_id))
    for sk in library.list_all():
        flow = validate_skill_infoflow(sk)
        align = check_granularity_alignment(sk)
        out["infoflow_ok"] &= flow["valid"]
        out["alignment_ok"] &= (len(align) == 0)
        rels = []
        if sk.level >= 1:
            for cid in sk.parent_or_children_ids:
                ch = library.skills.get(cid)
                if ch:
                    r = compare_granularity(sk.granularity, ch.granularity)["relation"]
                    rels.append(f"{cid}:{r}")
                    out["subsumes_ok"] &= r == "SUBSUMES"
        out["skills"].append({
            "id": sk.skill_id, "level": sk.level, "scope": sk.granularity.compact_str(),
            "src": f"{sk.source_task_id}#{sk.source_stage_idx}", "nodes": len(sk.workflow),
            "infoflow": flow, "alignment_issues": align, "subsumes": rels, "render": sk.render_for_actor(),
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", choices=["sw", "aw"], required=True)
    ap.add_argument("--tasks", default="")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient()
    library = SkillLibrary()
    abstracted: Set[str] = set()
    t0 = time.perf_counter()

    if args.env == "sw":
        from v200_clean.envs.sw_env import ScienceWorldEnvAdapter, load_codex_sw_plan
        plan = load_codex_sw_plan()
        default = "task-2a-test-conductivity:412,task-10-use-thermometer:45,task-10-use-thermometer:141,task-10-use-thermometer:172"
        targets = [(x.split(":")[0], int(x.split(":")[1])) for x in (args.tasks or default).split(",")]
        id_map = {f"scienceworld-{n}-{v}": (n, v) for n, v in targets}
        test_ids = {f"scienceworld-{n}-{int(v)}" for n, v in plan["test"]}
        pool: List[Dict[str, str]] = []
        cnt: Dict[str, int] = {}
        for n, v in plan["train"][10:130]:
            tid = f"scienceworld-{n}-{int(v)}"
            if tid in id_map or tid in test_ids or cnt.get(n, 0) >= 3:
                continue
            cnt[n] = cnt.get(n, 0) + 1
            id_map[tid] = (n, int(v))
            e = ScienceWorldEnvAdapter(n, int(v), simplifications="easy", max_steps=30)
            try:
                e.reset()
                pool.append({"task_id": tid, "family": n, "instruction": e.task_instruction})
            finally:
                e.close()

        def make_env(tid: str):
            n, v = id_map[tid]
            return ScienceWorldEnvAdapter(n, v, simplifications="easy", max_steps=30)

        order = [f"scienceworld-{n}-{v}" for n, v in targets]
    else:
        from v200_clean.envs.aw_env import AppWorldEnvAdapter, load_codex_aw_protocol
        proto = load_codex_aw_protocol()
        train_order = list(proto["train_order"])
        order = (args.tasks or "302c169_3,302c169_1,60d0b5b_1").split(",")
        held_out = set()
        for base in {t.split("_")[0] for t in train_order[:10]}:
            sibs = [t for t in train_order[10:] if t.split("_")[0] == base]
            if len(sibs) >= 2:
                held_out.add(sibs[-1])
        pool_ids = [t for t in train_order[10:] if t not in order and t not in held_out]
        pool = []
        for tid in pool_ids:
            e = AppWorldEnvAdapter(tid, max_steps=50)
            try:
                e.reset()
                pool.append({"task_id": tid, "instruction": e.task_instruction})
            finally:
                e.close()

        def make_env(tid: str):
            return AppWorldEnvAdapter(tid, max_steps=50)

    rows = []
    for i, tid in enumerate(order, 1):
        print(f"\n================ [CURRICULUM {args.env.upper()} {i}/{len(order)}] {tid} ================", flush=True)
        res = run_ours_on_task(
            task_id=tid, env_factory=lambda t=tid: make_env(t), env_factory_by_id=make_env, library=library, llm=llm,
            train_pool_catalog=pool, abstracted_intents=abstracted, max_attempts=4, per_stage_m2_budget=3,
            max_total_attempts=14, enable_abstraction=True, max_probe_tasks=2, trace_dump_dir=args.out_dir / "traces", seed=args.seed,
        )
        res["task_idx"] = i - 1
        rows.append(res)
        with (args.out_dir / "live.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
        (args.out_dir / "skill_library.json").write_text(json.dumps(library.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  plan: {[c['granularity'] for c in res['standard_catalog']]}", flush=True)
        print(f"  pass@1={res['pass_at_1']} won={res['won']} solved_at_exec={res.get('attempts_to_solve')} executions={res['attempts_used']} all_stages_verified={res.get('all_stages_verified')} env_steps={res['total_env_steps']} "
              f"hit_stages={res['skill_hit_stages_attempt1']}/{res['num_subtasks']} reused={res['reused_skills']} stop={res['stop_reason']}", flush=True)
        for sl in res["stage_log"]:
            print(f"    exec {sl['exec']}: {sl}", flush=True)
        print(f"  admitted={[a['name'] for a in res['admitted_l0']]} replay_fail={len(res['replay_failures'])} "
              f"abs={[(a.get('abstracted'), a.get('reason', a.get('l1_skill_id'))) for a in res['abstraction_logs']]} lib={res['library_snapshot_counts']}", flush=True)

    audit = _audit(library)
    (args.out_dir / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[CURRICULUM DONE] solved={sum(r['won'] for r in rows)}/{len(rows)} pass@1={sum(r['pass_at_1'] for r in rows)} "
          f"subsumes_ok={audit['subsumes_ok']} infoflow_ok={audit['infoflow_ok']} alignment_ok={audit['alignment_ok']} dup_l0={len(audit['duplicate_equal_l0'])} elapsed={time.perf_counter() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
