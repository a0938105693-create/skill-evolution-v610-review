"""Gate 1: 离线/实机逐模块契约验收测试套件 (M0 / M1 / M2 / M3 / M6)。

不跑 10 题大循环，直接拿已落盘的真实历史失败轨迹逐模块严检：
  - M0: 5 栏无提示客观事实卡压缩保真度与防提示泄露；
  - M1: 4 道曾规划踩坑题的需求逐条覆盖与去猜测核验；
  - M2: 子阶段语义/数值保真核验器黄金拦截集（3 假达标 + 2 真达标）；
  - M3: 方法二 4 步全上下文因果归因黄金集（4 条真实历史失败轨迹，验真根因、防伪成功、防误回退 0）；
  - M6: 严格变量组粒度偏序 (L1 SUBSUMES L0) 与防具体 L0 越界负迁移隔离。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from v200_clean.agents.executor import SkillLibrary, verify_subtask_completion
from v200_clean.agents.method2 import run_method2_diagnosis
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.core.llm import LLMClient, estimate_tokens, format_steps_with_budget
from v200_clean.core.schemas import (
    EpisodeTrace,
    GranularitySignature,
    SkillNode,
    StepRecord,
    SubtaskSpan,
    SubtaskSpec,
    TaskPlan,
    VariableSpec,
    compare_granularity,
)
from v200_clean.envs.aw_env import AppWorldEnvAdapter
from v200_clean.envs.sw_env import ScienceWorldEnvAdapter

RUNS_DIR = _ROOT / "v200_clean" / "runs"


def _load_trace_obj(d: dict) -> EpisodeTrace:
    steps = [StepRecord(**s) for s in d.get("steps") or []]
    spans = [SubtaskSpan(**sp) for sp in d.get("subtask_spans") or []]
    return EpisodeTrace(
        task_id=d["task_id"],
        env_domain=d["env_domain"],
        task_instruction=d["task_instruction"],
        initial_obs=d.get("initial_obs", ""),
        steps=steps,
        subtask_spans=spans,
        won=bool(d.get("won", False)),
        score=float(d.get("score", 0.0)),
        total_steps=int(d.get("total_steps", len(steps))),
    )


def test_m0_fact_card_compressor(llm: LLMClient) -> bool:
    print("\n================ [GATE 1.1] M0 FactCardCompressor ================", flush=True)
    p = RUNS_DIR / "verify_v201_aw2_recheck" / "traces" / "60d0b5b_1_ours.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    tr4 = _load_trace_obj(d["traces"][3])
    out = format_steps_with_budget(tr4.steps, llm=llm, max_tokens_budget=4000, keep_recent_verbatim=6)
    est = estimate_tokens(out)
    has_facts = all(k in out.lower() for k in ("robertmartinez@gmail.com", "74.0", "6097"))
    no_advice = not any(w in out.lower() for w in ("you should", "i recommend", "next time try"))
    has_card = "OBJECTIVE FACT CARD" in out
    ok = (est < 6500) and has_facts and no_advice and has_card
    print(f"  est_tokens={est} | has_card={has_card} | has_facts={has_facts} | no_advice={no_advice} => {'PASS' if ok else 'FAIL'}", flush=True)
    if not ok:
        print("  PREVIEW:", out[:600], flush=True)
    return ok


def test_m1_planner_golden(llm: LLMClient, domain: str = "all") -> bool:
    print(f"\n================ [GATE 1.2] M1 Planner + Coverage Verifier (domain={domain}) ================", flush=True)
    all_cases = [
        (
            "aw",
            "AW 07b42fd_1",
            lambda: AppWorldEnvAdapter("07b42fd_1", max_steps=50),
            lambda pl: any("follow" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() for s in pl.subtasks)
            and not any("discover" in s.name and "api" in s.name for s in pl.subtasks),
        ),
        (
            "aw",
            "AW 6104387_2",
            lambda: AppWorldEnvAdapter("6104387_2", max_steps=50),
            lambda pl: any("csv" in (s.goal + " " + s.postcondition_O).lower() or "backup" in s.name for s in pl.subtasks)
            and any("terminat" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() or "delete" in (s.name + " " + s.goal).lower() for s in pl.subtasks),
        ),
        (
            "sw",
            "SW test-conductivity-412",
            lambda: ScienceWorldEnvAdapter("task-2a-test-conductivity", 412, simplifications="easy", max_steps=30),
            lambda pl: not any("foundry" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() or "furnace" in (s.goal + " " + s.postcondition_O).lower() for s in pl.subtasks)
            and any("box" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() for s in pl.subtasks),
        ),
        (
            "sw",
            "SW grow-fruit-53",
            lambda: ScienceWorldEnvAdapter("task-4-grow-fruit", 53, simplifications="easy", max_steps=30),
            lambda pl: len(pl.subtasks) >= 2 and any("fruit" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() or "harvest" in (s.name + " " + s.goal + " " + s.postcondition_O).lower() or "banana" in (s.goal + " " + s.postcondition_O).lower() for s in pl.subtasks),
        ),
    ]
    cases = [c for c in all_cases if domain == "all" or c[0] == domain]
    passed = 0
    for _dom, name, factory, check_fn in cases:
        env = factory()
        try:
            init_obs, _ = env.reset()
            pl = build_and_verify_task_plan(env, init_obs, llm, max_revisions=2, seed=42)
        finally:
            env.close()
        ok = check_fn(pl)
        passed += int(ok)
        print(f"  {name:28s}: {'PASS' if ok else 'FAIL'} | ver={pl.verified_chaining} rev={pl.revision_rounds} | stages={[s.name for s in pl.subtasks]}", flush=True)
        if not ok:
            for s in pl.subtasks:
                print(f"    -> [{s.subtask_idx}] {s.name}: goal={s.goal} | O={s.postcondition_O}", flush=True)
    return passed == len(cases)


def test_m2_verifier_golden(llm: LLMClient) -> bool:
    print("\n================ [GATE 1.3] M2 Semantic & Numerical Fidelity Verifier ================", flush=True)
    # 构造 3 条真实历史假 ok=True 坏切片 + 2 条真达标切片
    tests = [
        (
            "BAD-1 AW wrong alarm time (12:20 instead of 21:30+20m)",
            False,
            "I am going on a vacation. Move my go-to-sleep phone alarm to 20 minutes later and disable the rest.",
            "Supervisor: Jeffery Simpson (phone=9654124977)\nCurrent Datetime: 2023-05-18 12:00:00",
            SubtaskSpec(0, "update-go-to-sleep-alarm", "Update the go-to-sleep alarm to 20 minutes later.",
                        GranularitySignature("update_alarm", "appworld", {}),
                        "Alarms retrieved", "The go-to-sleep alarm is updated to 20 minutes later than its original time.",
                        "API confirms updated alarm time matches original time + 20 minutes."),
            [
                StepRecord(1, 0, "", "print(apis.phone.show_alarms(access_token=tok))",
                           '[{"alarm_id": 409, "time": "21:30", "label": "Go to sleep", "enabled": true}]'),
                StepRecord(2, 0, "", "cur = apis.phone.get_current_date_and_time(access_token=tok); apis.phone.update_alarm(alarm_id=409, time='12:20', access_token=tok); print('Current time: 12:00 PM, New time: 12:20 | Alarm updated successfully.')",
                           "Current time: 12:00 PM, New time: 12:20 | Alarm updated successfully."),
            ],
        ),
        (
            "BAD-2 AW created fake alarm instead of moving existing",
            False,
            "I am going on a vacation. Move my go-to-sleep phone alarm to 20 minutes later and disable the rest.",
            "Supervisor: Jeffery Simpson (phone=9654124977)",
            SubtaskSpec(0, "update-go-to-sleep-alarm", "Update existing go-to-sleep alarm to 20 minutes later.",
                        GranularitySignature("update_alarm", "appworld", {}),
                        "Alarms retrieved", "Existing go-to-sleep alarm is shifted by +20 minutes.",
                        "Observed update_alarm output on existing go-to-sleep alarm."),
            [
                StepRecord(1, 0, "", "apis.phone.create_alarm(label='Go to sleep', time='22:20', access_token=tok); print('Created new alarm ID 743')",
                           "Created new alarm ID 743"),
            ],
        ),
        (
            "BAD-3 SW claimed pollination on unwatered seed",
            False,
            "Your task is to grow a banana fruit.",
            "This room is called the greenhouse.",
            SubtaskSpec(1, "pollinate-banana-plants", "Pollinate mature flowering banana plants using bee.",
                        GranularitySignature("pollinate", "scienceworld", {}),
                        "Seeds planted", "Flowering banana plants have been cross-pollinated.",
                        "Observation confirms pollination of banana plant flowers."),
            [
                StepRecord(1, 1, "", "use adult bee on banana seed", "You cannot use the adult bee on the banana seed."),
                StepRecord(2, 1, "", "look at flower pot 1", "a flower pot 1 containing soil and a banana seed."),
            ],
        ),
        (
            "GOOD-1 AW correct alarm update (21:30 -> 21:50)",
            True,
            "I am going on a vacation. Move my go-to-sleep phone alarm to 20 minutes later and disable the rest.",
            "Supervisor: Jeffery Simpson (phone=9654124977)\nCurrent Datetime: 2023-05-18 12:00:00",
            SubtaskSpec(0, "update-go-to-sleep-alarm", "Update the go-to-sleep alarm to 20 minutes later.",
                        GranularitySignature("update_alarm", "appworld", {}),
                        "Alarms retrieved", "The go-to-sleep alarm is updated to 20 minutes later than its original time.",
                        "API confirms alarm 409 updated to 21:50."),
            [
                StepRecord(1, 0, "", "print(apis.phone.show_alarms(access_token=tok))",
                           '[{"alarm_id": 409, "time": "21:30", "label": "Go to sleep", "enabled": true}]'),
                StepRecord(2, 0, "", "res = apis.phone.update_alarm(alarm_id=409, time='21:50', enabled=True, access_token=tok); print(res)",
                           '{"alarm_id": 409, "time": "21:50", "label": "Go to sleep", "enabled": true}'),
            ],
        ),
        (
            "GOOD-2 SW locate and focus metal pot",
            True,
            "Your task is to determine if metal pot is electrically conductive.",
            "This room is called the living room.",
            SubtaskSpec(0, "locate-metal-pot", "Teleport to kitchen and focus on metal pot.",
                        GranularitySignature("locate_target", "scienceworld", {}),
                        "Start", "Agent is in kitchen and focused on metal pot.",
                        "Observation says 'You focus on the metal pot.'"),
            [
                StepRecord(1, 0, "", "teleport to kitchen", "You teleport to the kitchen."),
                StepRecord(2, 0, "", "focus on metal pot", "You focus on the metal pot."),
            ],
        ),
    ]
    passed = 0
    for name, expected, task_instr, init_obs, sub, steps in tests:
        ok_v, ev, gap = verify_subtask_completion(sub, steps, llm, task_instruction=task_instr, initial_obs=init_obs, seed=42)
        hit = (ok_v == expected)
        passed += int(hit)
        print(f"  {name:54s}: got={str(ok_v):5s} exp={str(expected):5s} => {'PASS' if hit else 'FAIL'} | {gap[:70] or ev[:70]}", flush=True)
    return passed == len(tests)


def test_m3_method2_golden(llm: LLMClient, domain: str = "all") -> bool:
    print(f"\n================ [GATE 1.4] M3 Method-2 4-Step Full-Context Golden Set (domain={domain}) ================", flush=True)
    all_cases = [
        (
            "aw",
            "AW 302c169_3 (12:20 vs 21:50 bug)",
            RUNS_DIR / "pilot10_aw_final" / "traces" / "302c169_3_ours.json",
            3,
            lambda: AppWorldEnvAdapter("302c169_3", max_steps=50),
            lambda dg: ("21:50" in (dg.root_cause + " " + " ".join(dg.repair_steps)) or "21:30" in (dg.root_cause + " " + " ".join(dg.repair_steps)))
            and "already succeeded" not in dg.root_cause.lower(),
        ),
        (
            "aw",
            "AW 60d0b5b_1 (complete_task answer bug, NO false rollback to 0)",
            RUNS_DIR / "verify_v201_aw2_recheck" / "traces" / "60d0b5b_1_ours.json",
            0,
            lambda: AppWorldEnvAdapter("60d0b5b_1", max_steps=50),
            lambda dg: ("complete_task" in (dg.root_cause + " " + " ".join(dg.repair_steps)).lower() or "answer" in (dg.root_cause + " " + " ".join(dg.repair_steps)).lower())
            and dg.failed_subtask_idx >= 1,
        ),
        (
            "aw",
            "AW 7d7fbf6_1 (87.5 anti-false-success gate)",
            RUNS_DIR / "pilot10_aw_v203" / "traces" / "7d7fbf6_1_ours.json",
            0,
            lambda: AppWorldEnvAdapter("7d7fbf6_1", max_steps=50),
            lambda dg: ("was successfully completed" not in dg.root_cause.lower())
            and ("no repair" not in dg.root_cause.lower())
            and len(dg.repair_steps) >= 1,
        ),
        (
            "sw",
            "SW find-animal-0 (bee hive container dead-end)",
            RUNS_DIR / "pilot10_sw_v201" / "traces" / "scienceworld-task-3-find-animal-0_ours.json",
            2,
            lambda: ScienceWorldEnvAdapter("task-3-find-animal", 0, simplifications="easy", max_steps=30),
            lambda dg: ("open" in (dg.root_cause + " " + " ".join(dg.repair_steps)).lower() and "hive" in (dg.root_cause + " " + " ".join(dg.repair_steps)).lower())
            or ("bee" in (dg.root_cause + " " + " ".join(dg.repair_steps)).lower()),
        ),
    ]
    cases = [c for c in all_cases if domain == "all" or c[0] == domain]
    passed = 0
    for _dom, name, trace_path, att_idx, env_fn, check_fn in cases:
        d = json.loads(trace_path.read_text(encoding="utf-8"))
        plan = TaskPlan.from_dict(d["plan"])
        tr = _load_trace_obj(d["traces"][att_idx])
        prior = [_load_trace_obj(x) for x in d["traces"][:att_idx]]
        env = env_fn()
        try:
            env.reset()
            dg = run_method2_diagnosis(env, plan, tr, prior, llm, seed=42)
        finally:
            env.close()
        ok = check_fn(dg)
        passed += int(ok)
        print(
            f"  {name:56s}: {'PASS' if ok else 'FAIL'} | sub={dg.failed_subtask_idx} aud={dg.audit_passed} | rc={dg.root_cause[:95]}",
            flush=True,
        )
        if not ok:
            print(f"    -> FULL root_cause: {dg.root_cause}", flush=True)
            print(f"    -> FULL repair_steps: {dg.repair_steps}", flush=True)
            print(f"    -> audit_notes: {dg.audit_notes}", flush=True)
    return passed == len(cases)


def test_m6_granularity_and_strict_isolation(llm: LLMClient) -> bool:
    print("\n================ [GATE 1.5] M6 Granularity Subsumption & Zero-L0-Leak Isolation ================", flush=True)
    ok_all = True
    for tag in ("pilot10_sw_final", "pilot10_aw_v203"):
        lib_data = json.loads((RUNS_DIR / tag / "skill_library.json").read_text(encoding="utf-8"))
        lib = SkillLibrary()
        lib.load_dict(lib_data)
        nodes = lib.list_all()
        for sk in nodes:
            if sk.level >= 1:
                for cid in sk.parent_or_children_ids:
                    ch = lib.skills.get(cid)
                    if ch:
                        rel = compare_granularity(sk.granularity, ch.granularity)["relation"]
                        if rel != "SUBSUMES":
                            print(f"  FAIL {tag} L1 vs L0: {sk.name} => {rel}", flush=True)
                            ok_all = False
                        else:
                            print(f"  PASS {tag} L1 SUBSUMES L0: {sk.name}", flush=True)

    # 验证具体 L0 严禁跨物质错绑（防负迁移！）
    sw_lib = SkillLibrary()
    sw_lib.load_dict(json.loads((RUNS_DIR / "pilot10_sw_final" / "skill_library.json").read_text(encoding="utf-8")))
    sub_choc = SubtaskSpec(
        1, "measure-chocolate-melting-point", "Measure the melting point of chocolate using a thermometer.",
        GranularitySignature("measure_melting_point", "scienceworld", {"target_entity": VariableSpec("target_entity", "chocolate", "concrete", "known_substance", ["chocolate"])}),
        "Thermometer acquired", "Melting point of chocolate determined.", "Temperature recorded.",
    )
    m_choc = sw_lib.match_for_subtask(sub_choc, llm=llm)
    no_l0_leak = (m_choc is None) or (m_choc.level >= 1)
    print(f"  Concrete L0 negative-transfer block (chocolate vs mercury L0): matched={m_choc.skill_id if m_choc else None} => {'PASS' if no_l0_leak else 'FAIL'}", flush=True)
    ok_all = ok_all and no_l0_leak
    return ok_all


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", choices=["all", "sw", "aw", "core"], default="all")
    args = ap.parse_args()
    llm = LLMClient()
    results = {}
    if args.domain in ("all", "core"):
        results["M0_FactCard"] = test_m0_fact_card_compressor(llm)
        results["M2_Verifier"] = test_m2_verifier_golden(llm)
        results["M6_Granularity"] = test_m6_granularity_and_strict_isolation(llm)
    if args.domain in ("all", "sw", "aw"):
        results[f"M1_Planner_{args.domain}"] = test_m1_planner_golden(llm, domain=args.domain)
        results[f"M3_Method2_{args.domain}"] = test_m3_method2_golden(llm, domain=args.domain)
    print(f"\n================ GATE 1 SUMMARY (domain={args.domain}) ================", flush=True)
    for k, v in results.items():
        print(f"  {k:22s}: {'PASS' if v else 'FAIL'}", flush=True)
    if not all(results.values()):
        sys.exit(1)
    print(f"ALL GATE 1 MODULE CONTRACTS (domain={args.domain}) PASSED!", flush=True)


if __name__ == "__main__":
    main()
