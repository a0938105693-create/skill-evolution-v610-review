"""v510 Gate 1 增补契约：全部用例取自 Gate 2 (v500) 真实失败轨迹与真实入库技能。

  --part verifier : 阶段核验器（真实轨迹 4 条 + 原 5 条黄金用例）
  --part skills   : 技能入库门禁（确定性对齐 + 审校），3 条坏技能必须拦下，好技能放行
  --part plan_sw / plan_aw : 规划器接地 / 意图命名 / 复用正确性
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from v200_clean.agents.executor import SkillLibrary, verify_subtask_completion
from v200_clean.core.llm import LLMClient
from v200_clean.core.schemas import SkillNode, StepRecord, TaskPlan, check_granularity_alignment

RUNS = _ROOT / "v200_clean" / "runs"


def _steps(td):
    return [StepRecord(**s) for s in td["steps"]]


def part_verifier(llm: LLMClient) -> bool:
    from v200_clean.tests.test_module_contracts import test_m2_verifier_golden

    print("\n==== [V510] Stage verifier on real traces ====", flush=True)
    cases = []
    d = json.loads((RUNS / "gate2_v500_sw/traces/scienceworld-task-10-use-thermometer-141_ours.json").read_text())
    pl = TaskPlan.from_dict(d["plan"])
    cases.append(("SW thermometer-141 stage0: only teleport+look, must have focused", False, pl.subtasks[0], _steps(d["traces"][1]), pl.task_instruction, d["traces"][1].get("initial_obs", "")))
    d = json.loads((RUNS / "gate2_v500_aw/traces/60d0b5b_1_ours.json").read_text())
    pl = TaskPlan.from_dict(d["plan"])
    st = [s for s in _steps(d["traces"][3]) if s.step_idx <= 17]
    cases.append(("AW 60d0b5b_1 stage0: Robert Martinez / 74.0 found", True, pl.subtasks[0], st, pl.task_instruction, d["traces"][3].get("initial_obs", "")))
    d = json.loads((RUNS / "pilot10_aw_final/traces/302c169_3_ours.json").read_text())
    pl = TaskPlan.from_dict(d["plan"])
    all_s = _steps(d["traces"][3])
    end1 = max(s.step_idx for s in all_s if s.subtask_idx == 1)
    cases.append(("AW 302c169_3 stage1: updated to 12:20 (should be 21:50)", False, pl.subtasks[1], [s for s in all_s if s.step_idx <= end1], pl.task_instruction, d["traces"][3].get("initial_obs", "")))
    d = json.loads((RUNS / "gate2_v500_aw/traces/302c169_3_ours.json").read_text())
    pl = TaskPlan.from_dict(d["plan"])
    cases.append(("AW 302c169_3 stage1: correctly updated 21:30 -> 21:50", True, pl.subtasks[1], _steps(d["traces"][2]), pl.task_instruction, d["traces"][2].get("initial_obs", "")))
    v520 = json.loads((Path(__file__).parent / "fixtures/v520_diag_cases.json").read_text())
    pl_fk = TaskPlan.from_dict(v520["aw_fake_alarm_plan"])
    tr_fk = v520["aw_fake_alarm_trace"]
    cases.append(("AW 302c169_3 stage1: fabricated new alarm 743 instead of existing", False, pl_fk.subtasks[1], _steps(tr_fk), pl_fk.task_instruction, tr_fk.get("initial_obs", "")))
    passed = 0
    for name, exp, sub, steps, task, io in cases:
        ok, ev, gap = verify_subtask_completion(sub, steps, llm, task_instruction=task, initial_obs=io)
        hit = ok == exp
        passed += hit
        print(f"  {name:62s} got={ok!s:5s} exp={exp!s:5s} => {'PASS' if hit else 'FAIL'} | {(gap or ev)[:160]}", flush=True)
    old_ok = test_m2_verifier_golden(llm)
    print(f"  real-trace {passed}/{len(cases)} | old goldens {'5/5' if old_ok else 'FAIL'}", flush=True)
    return passed == len(cases) and old_ok


def part_skills(llm: LLMClient) -> bool:
    from v200_clean.agents.distiller import review_skill_quality
    from v200_clean.envs.aw_env import AppWorldEnvAdapter

    print("\n==== [V510] Skill admission gates on real admitted skills ====", flush=True)
    sw = {s["skill_id"]: s for s in json.loads((RUNS / "gate2_v500_sw/skill_library.json").read_text())["skills"]}
    aw = {s["skill_id"]: s for s in json.loads((RUNS / "gate2_v500_aw/skill_library.json").read_text())["skills"]}
    sw_syn = (Path(__file__).resolve().parent.parent / "configs" / "codex_sw_system_prompt.md").read_text().replace("{{skill_reference}}", "")
    aw_syn = AppWorldEnvAdapter("302c169_3").syntax_guide()
    v520 = json.loads((Path(__file__).parent / "fixtures/v520_diag_cases.json").read_text())
    cases = [
        ("SW locate-substance-b: hardcoded room + focuses thermometer", False, sw["L0_locate-unknown-substance-b_c3a936"], sw_syn),
        ("SW locate-substance-b: teleport to an object slot", False, sw["L0_locate-unknown-substance-b_a715e8"], sw_syn),
        ("AW identify-alarm: login(username=app, password=keyword)", False, aw["L0_identify-go-to-sleep-alarm_eea00c"], aw_syn),
        ("AW delay-sleep-alarm (good)", True, aw["L0_delay-sleep-alarm_f9ae61"], aw_syn),
        ("SW L1 teleport_and_focus (good)", True, v520["good_sw_l1_teleport"], sw_syn),
        ("SW measure-and-select-box: degenerate branch + hardcoded room", False, v520["bad_sw_l0_degen"], sw_syn),
        ("SW L1 measure-and-select: 1-val range + dynamic + degen branch", False, v520["bad_sw_l1_degen"], sw_syn),
        ("AW select-alarm: creates fake alarm 22:00 inside select skill", False, v520["bad_aw_l0_create_in_select"], aw_syn),
    ]
    passed = 0
    for name, exp, d, syn in cases:
        sk = SkillNode.from_dict(d)
        align = check_granularity_alignment(sk)
        ok, issues = review_skill_quality(sk, llm, seed=42, env_syntax=syn)
        hit = ok == exp
        passed += hit
        print(f"  {name:60s} approved={ok!s:5s} exp={exp!s:5s} => {'PASS' if hit else 'FAIL'}", flush=True)
        for it in issues[:4]:
            print(f"      - {it[:200]}", flush=True)
        if not issues and align:
            print(f"      (alignment notes: {align})", flush=True)
    print(f"  skills {passed}/{len(cases)}", flush=True)
    return passed == len(cases)


def _plan_text(pl: TaskPlan) -> str:
    return json.dumps([s.to_dict() for s in pl.subtasks], ensure_ascii=False).lower()


def part_plan_sw(llm: LLMClient) -> bool:
    from v200_clean.agents.planner import build_and_verify_task_plan
    from v200_clean.envs.sw_env import ScienceWorldEnvAdapter

    print("\n==== [V510] Planner grounding (SW) ====", flush=True)
    ok_all = True
    env = ScienceWorldEnvAdapter("task-2a-test-conductivity", 412, simplifications="easy", max_steps=30)
    try:
        io, _ = env.reset()
        pl = build_and_verify_task_plan(env, io, llm, max_revisions=2, seed=42)
    finally:
        env.close()
    c1 = "multimeter" not in _plan_text(pl)
    print(f"  conductivity-412 no invented device: {'PASS' if c1 else 'FAIL'} | {[s.granularity.compact_str() for s in pl.subtasks]}", flush=True)
    ok_all &= c1
    env = ScienceWorldEnvAdapter("task-10-use-thermometer", 141, simplifications="easy", max_steps=30)
    try:
        io, _ = env.reset()
        pl = build_and_verify_task_plan(env, io, llm, max_revisions=2, seed=42)
    finally:
        env.close()
    c2 = len(pl.subtasks) <= 3
    bad_intent = [s.granularity.action_intent for s in pl.subtasks if any(t in s.granularity.action_intent for t in ("thermometer", "living", "bedroom", "substance_b", "green", "blue"))]
    hard_loc = [s.name for s in pl.subtasks if any(v.value.lower() == "living room" for v in s.granularity.variables.values())
                and any(v.value.lower() == "thermometer" for v in s.granularity.variables.values())]
    print(f"  thermometer-141 stages<=3: {'PASS' if c2 else 'FAIL'} | generic intents: {'PASS' if not bad_intent else 'FAIL ' + str(bad_intent)} | "
          f"no invented thermometer location: {'PASS' if not hard_loc else 'FAIL ' + str(hard_loc)}", flush=True)
    print(f"    plan: {[s.granularity.compact_str() for s in pl.subtasks]}", flush=True)
    ok_all &= c2 and not bad_intent and not hard_loc

    # v520: 当库内已有 teleport_and_focus(target_location, target_object) 时，对位置未知的 thermometer 绝不能硬凑地点，且条件分支两个箱子都必须进变量组
    v520 = json.loads((Path(__file__).parent / "fixtures/v520_diag_cases.json").read_text())
    lib_sw = SkillLibrary()
    lib_sw.add(SkillNode.from_dict(v520["good_sw_l1_teleport"]))
    env = ScienceWorldEnvAdapter("task-10-use-thermometer", 45, simplifications="easy", max_steps=30)
    try:
        io, _ = env.reset()
        pl45 = build_and_verify_task_plan(env, io, llm, max_revisions=2, library=lib_sw, seed=42)
    finally:
        env.close()
    hard_loc45 = [s.name for s in pl45.subtasks if any(v.value.lower() == "living room" for v in s.granularity.variables.values())
                  and any(v.value.lower() == "thermometer" for v in s.granularity.variables.values())]
    all_vals45 = {v.value.lower() for s in pl45.subtasks for v in s.granularity.variables.values()}
    both_boxes = ("green box" in all_vals45) and ("blue box" in all_vals45)
    print(f"  thermometer-45 (with L1_teleport_and_focus in lib) no guessed thermometer room: {'PASS' if not hard_loc45 else 'FAIL'} | "
          f"both conditional boxes in slots: {'PASS' if both_boxes else 'FAIL'}", flush=True)
    print(f"    plan45: {[s.granularity.compact_str() for s in pl45.subtasks]}", flush=True)
    ok_all &= (not hard_loc45) and both_boxes
    return ok_all


def part_plan_aw(llm: LLMClient) -> bool:
    from v200_clean.agents.planner import build_and_verify_task_plan
    from v200_clean.envs.aw_env import AppWorldEnvAdapter

    print("\n==== [V510] Planner reuse correctness (AW) ====", flush=True)
    lib = SkillLibrary()
    lib.load_dict(json.loads((RUNS / "gate2_v500_aw/skill_library.json").read_text()))
    env = AppWorldEnvAdapter("302c169_1", max_steps=50)
    try:
        io, _ = env.reset()
        pl = build_and_verify_task_plan(env, io, llm, max_revisions=2, library=lib, seed=42)
    finally:
        env.close()
    last = pl.subtasks[-1].granularity.action_intent
    c = last != "list_and_filter_alarms"
    reuse = [s.granularity.action_intent for s in pl.subtasks if s.granularity.action_intent in {e["action_intent"] for e in lib.operation_catalog("appworld")}]
    print(f"  302c169_1 final stage not a list intent: {'PASS' if c else 'FAIL'} | reused={reuse} | plan={[s.granularity.compact_str() for s in pl.subtasks]}", flush=True)

    # v520: 302c169_3 空库首规划不得臆造 weekend 条件，不得把纯内存筛选拆成独立微阶段，也不得残留 List[...] 占位槽位
    env3 = AppWorldEnvAdapter("302c169_3", max_steps=50)
    try:
        io3, _ = env3.reset()
        pl3 = build_and_verify_task_plan(env3, io3, llm, max_revisions=2, library=None, seed=42)
    finally:
        env3.close()
    ptxt3 = _plan_text(pl3)
    no_weekend = "weekend" not in ptxt3
    no_list_ph = not any("list[" in v.value.lower() for s in pl3.subtasks for v in s.granularity.variables.values())
    no_curtime_plus = "current_time +" not in ptxt3 and "current time +" not in ptxt3
    print(f"  302c169_3 fresh plan no hallucinated 'weekend': {'PASS' if no_weekend else 'FAIL'} | no List[...] placeholder: {'PASS' if no_list_ph else 'FAIL'} | "
          f"no 'current_time +': {'PASS' if no_curtime_plus else 'FAIL'} | plan={[s.granularity.compact_str() for s in pl3.subtasks]}", flush=True)
    return c and no_weekend and no_list_ph and no_curtime_plus


def part_realign(llm: LLMClient) -> bool:
    """真实轨迹：执行者在阶段 2（测导电性）里没做任何测试，凭先验直接把锅放进蓝盒通关。
    期望：阶段 1（传送+聚焦）证据成立且在第 2 步结束；阶段 2 无观测证据 → 未核验；末阶段以通关为准拿到剩余步。"""
    from v200_clean.agents.executor import realign_spans_after_early_win
    from v200_clean.core.schemas import SubtaskSpan

    print("\n==== [V520] Evidence-anchored realignment after an early win ====", flush=True)
    d = json.loads((Path(__file__).parent / "fixtures/sw_conductivity412_early_win.json").read_text())
    pl = TaskPlan.from_dict(d["plan"])
    td = d["traces"][0]
    steps = _steps(td)
    spans = [SubtaskSpan(**sp) for sp in td["subtask_spans"]]
    win_stage = spans[-1].subtask_idx
    new = realign_spans_after_early_win(pl, steps, spans, win_stage, llm, initial_obs=td.get("initial_obs", ""))
    for sp in new:
        print(f"  stage {sp.subtask_idx} {sp.subtask_name:40s} achieved={sp.achieved!s:5s} range=[{sp.t_start},{sp.t_end}] {(sp.gap or sp.evidence)[:120]}", flush=True)
    by = {sp.subtask_idx: sp for sp in new}
    c1 = by[0].achieved and by[0].t_end == 2
    c2 = not by[1].achieved
    c3 = by[2].achieved and by[2].t_end == steps[-1].step_idx
    print(f"  stage0 kept: {c1} | stage1 unevidenced: {c2} | final gets the rest: {c3}", flush=True)
    return c1 and c2 and c3


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["verifier", "skills", "plan_sw", "plan_aw", "realign"], required=True)
    a = ap.parse_args()
    llm = LLMClient()
    ok = {"verifier": part_verifier, "skills": part_skills, "plan_sw": part_plan_sw, "plan_aw": part_plan_aw, "realign": part_realign}[a.part](llm)
    print(f"[V510 {a.part}] {'PASS' if ok else 'FAIL'}", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
