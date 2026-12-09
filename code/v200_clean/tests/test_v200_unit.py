"""v200_clean 核心组件单元测试（离线零 LLM + 真实 SW/AW 适配器加载测试）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from v200_clean.core.llm import parse_json_object, format_steps_with_budget
from v200_clean.core.schemas import (
    GranularitySignature,
    SkillNode,
    StepRecord,
    VariableSpec,
    WorkflowNode,
    compare_granularity,
    validate_skill_infoflow,
)
from v200_clean.agents.executor import SkillLibrary, _quote_in_observations
from v200_clean.core.schemas import check_granularity_alignment
from v200_clean.agents.planner import _conform_to_catalog, _parse_subtasks, _structural_plan_issues


def test_granularity_comparison() -> None:
    g_l0_water = GranularitySignature(
        action_intent="measure_temperature",
        env_domain="scienceworld",
        variables={
            "target_entity": VariableSpec("target_entity", "water", "concrete", "known_substance", ["water"]),
            "tool": VariableSpec("tool", "thermometer", "concrete", "measurement_tool", ["thermometer"]),
        },
    )
    g_l0_metal = GranularitySignature(
        action_intent="measure_temperature",
        env_domain="scienceworld",
        variables={
            "target_entity": VariableSpec("target_entity", "copper", "concrete", "known_substance", ["copper"]),
            "tool": VariableSpec("tool", "thermometer", "concrete", "measurement_tool", ["thermometer"]),
        },
    )
    g_l1 = GranularitySignature(
        action_intent="measure_temperature",
        env_domain="scienceworld",
        variables={
            "target_entity": VariableSpec("target_entity", "$var.target_entity", "range", "known_substance", ["water", "copper"]),
            "tool": VariableSpec("tool", "thermometer", "concrete", "measurement_tool", ["thermometer"]),
        },
    )
    assert compare_granularity(g_l0_water, g_l0_water)["relation"] == "EQUAL"
    assert compare_granularity(g_l0_water, g_l0_metal)["relation"] == "DISJOINT"
    assert compare_granularity(g_l1, g_l0_water)["relation"] == "SUBSUMES"
    assert compare_granularity(g_l0_metal, g_l1)["relation"] == "SUBSUMED_BY"
    # 强类型代数校验：Location 与 Object 严格不可比 (DISJOINT)
    g_loc = GranularitySignature(
        action_intent="locate_target",
        env_domain="scienceworld",
        variables={"target": VariableSpec("target", "$var.target", "range", "room", ["kitchen"], var_type="Location")},
    )
    g_obj = GranularitySignature(
        action_intent="locate_target",
        env_domain="scienceworld",
        variables={"target": VariableSpec("target", "metal pot", "concrete", "object", ["metal pot"], var_type="Object")},
    )
    assert compare_granularity(g_loc, g_obj)["relation"] == "DISJOINT"
    print("PASS test_granularity_comparison (including strict var_type algebra)")


def test_nsi_infoflow_validation() -> None:
    g = GranularitySignature(
        action_intent="retrieve_records",
        env_domain="appworld",
        variables={"app": VariableSpec("app", "phone", "concrete", "target app", ["phone"], var_type="App")},
    )
    good_sk = SkillNode(
        skill_id="L0_test",
        name="retrieve-all",
        description="Retrieves paginated records.",
        level=0,
        granularity=g,
        outputs={"records": "List"},
        precondition_I="Authenticated",
        postcondition_O="All pages retrieved",
        verification_criteria_J="Empty tail page reached",
        workflow=[
            WorkflowNode("S1", "action", "Authenticate $var.app", reads=["app"], writes=["token"], next="S2"),
            WorkflowNode("S2", "loop", "For page_index = 0, 1, 2...", reads=["token"], writes=["page_items"], next={"body": "S3", "done": "S4"}),
            WorkflowNode("S3", "branch", "If page_items empty -> S4 else append & S2", reads=["page_items"], writes=["records"], next={"yes": "S4", "no": "S2"}),
            WorkflowNode("S4", "end_success", "All pages collected", reads=["records"], writes=[], next=None),
        ],
    )
    v_good = validate_skill_infoflow(good_sk)
    assert v_good["valid"] and not v_good["errors"] and not v_good["warnings"], f"Unexpected errors: {v_good}"

    bad_sk = SkillNode(
        skill_id="L0_bad",
        name="broken-edge",
        description="Broken graph.",
        level=0,
        granularity=g,
        precondition_I="",
        postcondition_O="",
        verification_criteria_J="",
        workflow=[WorkflowNode("S1", "action", "Do x", reads=["app"], writes=[], next="S99")],
    )
    v_bad = validate_skill_infoflow(bad_sk)
    assert not v_bad["valid"] and any("dangling_edge" in e for e in v_bad["errors"])
    print("PASS test_nsi_infoflow_validation")


def test_json_parse() -> None:
    obj = parse_json_object("<think>hidden</think>\n```json\n{\"a\": 1, \"b\": [2, 3]}\n```")
    assert obj == {"a": 1, "b": [2, 3]}
    print("PASS test_json_parse")


def _mk_l0(sid: str, intent: str, val: str, task: str, stage: int = 0) -> SkillNode:
    g = GranularitySignature(
        action_intent=intent, env_domain="scienceworld",
        variables={"target_entity": VariableSpec("target_entity", val, "concrete", "substance", [val], var_type="Object")},
    )
    return SkillNode(skill_id=sid, name=sid, description="d", level=0, granularity=g, precondition_I="", postcondition_O="",
                     verification_criteria_J="", workflow=[WorkflowNode("S1", "end_success", "done $var.target_entity")], replay_verified=True,
                     source_task_id=task, source_stage_idx=stage)


def test_operation_catalog_reuse_and_retract() -> None:
    lib = SkillLibrary()
    lib.add(_mk_l0("a", "measure_temperature", "water", "t1", 1))
    lib.add(_mk_l0("b", "measure_temperature", "copper", "t2", 1))
    cat = lib.operation_catalog("scienceworld")
    assert len(cat) == 1 and cat[0]["action_intent"] == "measure_temperature"
    assert set(cat[0]["typed_slots"]["target_entity"]["known_values"]) == {"water", "copper"}
    assert [s.skill_id for s in lib.same_intent_l0(lib.skills["a"])] == ["b"]
    # 规划器复用已有意图：槽位名与类型按操作词表对齐
    raw = [{"name": "m", "reuse_intent": "measure_temperature", "goal": "g",
            "granularity": {"action_intent": "measure_temp_of_item",
                            "variables": {"target_entity": {"value": "ice", "var_type": "Thing"}, "extra": {"value": "x"}}}}]
    sts = _parse_subtasks(raw, "scienceworld", "task")
    _conform_to_catalog(sts, raw, {e["action_intent"]: e for e in cat})
    g = sts[0].granularity
    assert g.action_intent == "measure_temperature" and list(g.variables) == ["target_entity"]
    assert g.variables["target_entity"].var_type == "Object"
    # 撤回：只撤回该题该阶段及之后的 L0
    gone = lib.retract("t2", 0)
    assert gone == ["b"] and "a" in lib.skills
    print("PASS test_operation_catalog_reuse_and_retract")


def test_alignment_and_quote_grounding() -> None:
    g = GranularitySignature(action_intent="locate_object", env_domain="scienceworld",
                             variables={"target_entity": VariableSpec("target_entity", "metal pot", "concrete", "object", ["metal pot"], var_type="Object"),
                                        "room": VariableSpec("room", "kitchen", "concrete", "room", ["kitchen"], var_type="Location")})
    good = SkillNode(skill_id="g", name="g", description="", level=0, granularity=g, precondition_I="", postcondition_O="", verification_criteria_J="",
                     workflow=[WorkflowNode("S1", "action", "teleport to $var.room", ["room"], [], "S2"),
                               WorkflowNode("S2", "action", "focus on $var.target_entity", ["target_entity"], [], "S3"),
                               WorkflowNode("S3", "end_success", "done")])
    assert check_granularity_alignment(good) == [], check_granularity_alignment(good)
    bad = SkillNode(skill_id="b", name="b", description="", level=0,
                    granularity=GranularitySignature(action_intent="locate_metal_pot", env_domain="scienceworld", variables=dict(g.variables)),
                    precondition_I="", postcondition_O="", verification_criteria_J="",
                    workflow=[WorkflowNode("S1", "action", "teleport to kitchen", [], [], "S2"),
                              WorkflowNode("S2", "action", "focus on $var.target_entity and $var.tool", ["target_entity"], [], "S3"),
                              WorkflowNode("S3", "end_success", "done")])
    iss = " | ".join(check_granularity_alignment(bad))
    assert "hardcoded" in iss and "undeclared" in iss and "never used" in iss and "contains the concrete value" in iss, iss
    recs = [StepRecord(1, 0, "", "focus on pot", "You focus on the metal pot.")]
    assert _quote_in_observations("You focus on the metal pot", recs)
    assert not _quote_in_observations("You focus on the thermometer", recs)
    assert _quote_in_observations("You focus ... metal pot", recs)
    print("PASS test_alignment_and_quote_grounding")


def test_structural_plan_issues() -> None:
    task = "Measure unknown substance B, which is located around the living room. First, focus on the thermometer."
    mk = lambda loc, ob: {"name": "s", "granularity": {"action_intent": "find_and_focus", "variables": {
        "place": {"value": loc, "var_type": "Location"}, "target": {"value": ob, "var_type": "Object"}}}}
    sts = _parse_subtasks([mk("living room", "thermometer"), mk("living room", "unknown substance B")], "scienceworld", task)
    iss = _structural_plan_issues(sts, task, "This room is called the kitchen. In it, you see: a chair")
    assert len(iss) == 1 and "thermometer" in iss[0], iss
    sts2 = _parse_subtasks([mk("kitchen", "thermometer")], "scienceworld", task)
    assert _structural_plan_issues(sts2, task, "This room is called the kitchen. In it, you see: a thermometer") == []
    print("PASS test_structural_plan_issues")


def test_sw_prefix_compaction() -> None:
    from v200_clean.envs.sw_env import ScienceWorldEnvAdapter
    env = ScienceWorldEnvAdapter.__new__(ScienceWorldEnvAdapter)
    acts = ["teleport to kitchen", "open drawr", "open drawer", "1", "look around", "focus on pot"]
    obs = ["You teleport", "No known action matches that input.", "Ambiguous request: ...", "The drawer is now open.", "room", "You focus"]
    assert env.compact_replay_actions(acts, obs) == ["teleport to kitchen", "open drawer", "1", "look around", "focus on pot"]
    print("PASS test_sw_prefix_compaction")


def test_context_format_budget() -> None:
    recs = [
        StepRecord(step_idx=i, subtask_idx=0, raw_response=f"act {i}", action=f"act {i}", observation=f"obs {i} " * 20)
        for i in range(1, 6)
    ]
    txt = format_steps_with_budget(recs, llm=None, max_tokens_budget=5000)
    assert "Step 1" in txt and "Step 5" in txt
    print("PASS test_context_format_budget")


def test_v520_alignment_and_branch_hygiene() -> None:
    # 1. 当具体值恰好与槽位名同名时，$var.<slot> 不得被误判为硬编码字面量
    g_same = GranularitySignature(
        action_intent="update_record",
        env_domain="appworld",
        variables={"target_id": VariableSpec("target_id", "target_id", "concrete", "id", ["target_id"], var_type="String")},
    )
    sk_same = SkillNode(
        skill_id="s_same", name="s", description="", level=0, granularity=g_same,
        precondition_I="", postcondition_O="", verification_criteria_J="",
        workflow=[WorkflowNode("S1", "action", "update $var.target_id", ["target_id"], [], "S2"),
                  WorkflowNode("S2", "end_success", "done")],
    )
    assert check_granularity_alignment(sk_same) == [], check_granularity_alignment(sk_same)

    # 2. 退化分支（yes 与 no 指向相同动作节点）必须被静态信息流拦下
    sk_degen = SkillNode(
        skill_id="s_deg", name="deg", description="", level=0, granularity=g_same,
        precondition_I="", postcondition_O="", verification_criteria_J="",
        workflow=[
            WorkflowNode("S1", "branch", "check $var.target_id", ["target_id"], [], {"yes": "S2", "no": "S3"}),
            WorkflowNode("S2", "action", "move to box", [], [], "S4"),
            WorkflowNode("S3", "action", "move to box", [], [], "S4"),
            WorkflowNode("S4", "end_success", "done"),
        ],
    )
    vf = validate_skill_infoflow(sk_degen)
    assert not vf["valid"] and any("degenerate_branch" in e for e in vf["errors"]), vf

    # 3. L1 range 槽位若只有 <2 个真实已验证值或含占位符，必须被对齐门禁拦下
    g_bad_l1 = GranularitySignature(
        action_intent="measure_item",
        env_domain="scienceworld",
        variables={
            "dest": VariableSpec("dest", "$var.dest", "range", "box", ["green box", "dynamic"], var_type="Object"),
        },
    )
    sk_bad_l1 = SkillNode(
        skill_id="L1_bad", name="bad-l1", description="", level=1, granularity=g_bad_l1,
        precondition_I="", postcondition_O="", verification_criteria_J="",
        workflow=[WorkflowNode("S1", "action", "move to $var.dest", ["dest"], [], "S2"),
                  WorkflowNode("S2", "end_success", "done")],
    )
    al_iss = " | ".join(check_granularity_alignment(sk_bad_l1))
    assert "placeholder" in al_iss and "fewer than 2" in al_iss, al_iss

    # 4. _parse_subtasks 自动剥离运行时占位符槽位；词表签名不匹配被 _structural_plan_issues 检出
    sts_ph = _parse_subtasks([
        {"name": "sel", "granularity": {"action_intent": "teleport_and_focus", "variables": {
            "target_object": {"value": "thermometer", "var_type": "Object"},
            "runtime_list": {"value": "List[Alarm]", "var_type": "List"},
        }}}
    ], "scienceworld", "First, focus on the thermometer.")
    assert "runtime_list" not in sts_ph[0].granularity.variables
    cat_map = {"teleport_and_focus": {"action_intent": "teleport_and_focus", "typed_slots": {"target_location": {}, "target_object": {}}}}
    st_iss = _structural_plan_issues(sts_ph, "First, focus on the thermometer.", "", catalog_by_intent=cat_map)
    assert any("expecting slots" in x for x in st_iss), st_iss

    # 5. 'Observation:' 引用头剥离 + 槽位名颜色词检测 + 蒸馏字面量自动参数化
    from v200_clean.agents.distiller import _auto_parameterize_slots
    recs_obs = [StepRecord(5, 0, "", "focus on thermometer", "You focus on the thermometer.")]
    assert _quote_in_observations('"Observation: You focus on the thermometer."', recs_obs)
    sts_col = _parse_subtasks([
        {"name": "p", "granularity": {"action_intent": "place_item", "variables": {
            "destination_blue": {"value": "blue box", "var_type": "Object"}
        }}}
    ], "scienceworld", "Place it in the blue box.")
    col_iss = _structural_plan_issues(sts_col, "Place it in the blue box.", "")
    assert any("embeds concrete value word 'blue'" in x for x in col_iss), col_iss
    sk_lit = SkillNode(
        skill_id="s_lit", name="lit", description="", level=0,
        granularity=GranularitySignature("update_alarm", "appworld", {
            "target_alarm": VariableSpec("target_alarm", "go-to-sleep alarm", "concrete", "alarm", ["go-to-sleep alarm"], "Object"),
        }),
        precondition_I="", postcondition_O="", verification_criteria_J="",
        workflow=[WorkflowNode("S1", "action", "Find alarm labeled 'go-to-sleep' in list", ["target_alarm"], [], "S2"),
                  WorkflowNode("S2", "end_success", "done")],
    )
    _auto_parameterize_slots(sk_lit)
    assert "$var.target_alarm" in sk_lit.workflow[0].spec and check_granularity_alignment(sk_lit) == []

    # 6. 运行时派生散文描述不得冒充规划期静态槽位；replay_context 序列化保持完整且不污染 render_for_actor
    from v200_clean.core.schemas import is_ungrounded_runtime_slot_value
    assert is_ungrounded_runtime_slot_value("The amount of the most recent payment", "Number")
    assert is_ungrounded_runtime_slot_value("Robert's contact ID", "String")
    assert not is_ungrounded_runtime_slot_value("Robert", "String")
    assert not is_ungrounded_runtime_slot_value("-50.0", "Number")
    sts_rt = _parse_subtasks([
        {"name": "refund", "granularity": {"action_intent": "refund_payment", "variables": {
            "payment_amount": {"value": "The amount of the most recent payment", "var_type": "Number"},
            "target_contact_id": {"value": "Robert's contact ID", "var_type": "String"},
        }}}
    ], "appworld", "Send Robert the money back.")
    rt_iss = _structural_plan_issues(sts_rt, "Send Robert the money back.", "")
    assert len(rt_iss) >= 2 and all("runtime-derived description" in x for x in rt_iss), rt_iss
    sk_lit.replay_context = {"subtask_idx": 1, "prefix_actions": {"0": ["x=1"]}}
    sk_round = SkillNode.from_dict(sk_lit.to_dict())
    assert sk_round.replay_context.get("subtask_idx") == 1
    assert "prefix_actions" not in sk_round.render_for_actor()
    print("PASS test_v520_alignment_and_branch_hygiene")


def test_v600_root_cause_upgrades():
    from v200_clean.agents.planner import _parse_subtasks, _strip_ungrounded_location_slots
    from v200_clean.core.schemas import (
        GranularitySignature,
        SkillNode,
        SubtaskSpec,
        VariableSpec,
        WorkflowNode,
        compare_variable_slot,
        is_placeholder_slot_value,
        match_granularity_for_call,
    )
    from v200_clean.envs.aw_env import AppWorldEnvAdapter

    # 1. compare_variable_slot(range, None) 严格 DISJOINT；match_granularity_for_call 支持子集形参但缺失必填形参 DISJOINT
    r_loc = VariableSpec("target_location", "$var.target_location", "range", "rooms", ["kitchen", "workshop"], "Location")
    r_obj = VariableSpec("target_object", "$var.target_object", "range", "items", ["pot", "box"], "Container")
    c_obj = VariableSpec("target_object", "blue box", "concrete", "", ["blue box"], "Object")
    c_loc = VariableSpec("target_location", "kitchen", "concrete", "", ["kitchen"], "Location")
    assert compare_variable_slot(r_loc, None) == "DISJOINT"
    assert compare_variable_slot(r_obj, c_obj) == "SUBSUMES"  # Container 与 Object 同属 entity 兼容
    assert compare_variable_slot(r_loc, c_obj) == "DISJOINT"  # Location 与 Object 仍严格互斥

    g_sk = GranularitySignature("move_item", "scienceworld", {"target_object": r_obj})
    g_st_sup = GranularitySignature("move_item", "scienceworld", {"target_object": c_obj, "target_location": c_loc})
    g_sk_need2 = GranularitySignature("move_item", "scienceworld", {"target_object": r_obj, "target_location": r_loc})
    g_st_only1 = GranularitySignature("move_item", "scienceworld", {"target_object": c_obj})
    assert match_granularity_for_call(g_sk, g_st_sup)["relation"] == "SUBSUMES"
    assert match_granularity_for_call(g_sk_need2, g_st_only1)["relation"] == "DISJOINT"

    # 2. 伪蛇形占位符拦截
    assert is_placeholder_slot_value("any_room")
    assert is_placeholder_slot_value("found_living_entity")
    assert not is_placeholder_slot_value("living room")

    # 3. 含局部 writes 变量 ($var.measured_val) 的 L1 技能不得被 match_for_subtask 误拒
    lib = SkillLibrary()
    sk_w = SkillNode(
        skill_id="L1_measure_1", name="measure", description="", level=1,
        granularity=GranularitySignature("measure_item", "scienceworld", {"target_object": r_obj}),
        outputs={"measured_val": "Number"},
        precondition_I="I", postcondition_O="O", verification_criteria_J="J",
        workflow=[
            WorkflowNode("S1", "action", "measure $var.target_object", ["target_object"], ["measured_val"], "S2"),
            WorkflowNode("S2", "branch", "if $var.measured_val > 0 go S3 else S4", ["measured_val"], [], {"yes": "S3", "no": "S4"}),
            WorkflowNode("S3", "action", "put $var.target_object in box A", ["target_object"], [], "S5"),
            WorkflowNode("S4", "action", "put $var.target_object in box B", ["target_object"], [], "S5"),
            WorkflowNode("S5", "end_success", "done"),
        ],
        replay_verified=True,
    )
    lib.add(sk_w)
    st_m = SubtaskSpec(0, "m", "g", GranularitySignature("measure_item", "scienceworld", {"target_object": c_obj}), "I", "O", "J")
    assert lib.match_for_subtask(st_m) is sk_w

    # 4. 非末阶段 complete_task 保护（环境协议适配器层）
    aw_env = AppWorldEnvAdapter("302c169_3", max_steps=50)
    guarded, gnote = aw_env.guard_non_final_stage_action("print(1)\napis.supervisor.complete_task(status='success')")
    assert "# [BLOCKED IN NON-FINAL STAGE]" in guarded and "STAGE SCOPE NOTICE" in gnote
    untouched, unote = aw_env.guard_non_final_stage_action("print(1)")
    assert untouched == "print(1)" and unote == ""

    # 5. _strip_ungrounded_location_slots 剥离未接地臆测 Location 槽位但保留任务原文提及的地点
    sts = _parse_subtasks([
        {"name": "s0", "granularity": {"action_intent": "locate_in_room", "variables": {
            "target_object": {"value": "thermometer", "var_type": "Object"},
            "target_location": {"value": "living room", "var_type": "Location"},
        }}},
        {"name": "s1", "granularity": {"action_intent": "place_in_room", "variables": {
            "target_object": {"value": "gallium", "var_type": "Object"},
            "target_location": {"value": "hallway", "var_type": "Location"},
        }}},
    ], "scienceworld", "Find the thermometer and place gallium in the hallway.")
    _strip_ungrounded_location_slots(sts, "Find the thermometer and place gallium in the hallway.", "You are in the kitchen.", {"locate_in_room": {}})
    assert "target_location" not in sts[0].granularity.variables and sts[0].granularity.action_intent == "locate_search"
    assert "target_location" in sts[1].granularity.variables
    print("PASS test_v600_root_cause_upgrades")


if __name__ == "__main__":
    test_granularity_comparison()
    test_nsi_infoflow_validation()
    test_json_parse()
    test_operation_catalog_reuse_and_retract()
    test_sw_prefix_compaction()
    test_structural_plan_issues()
    test_alignment_and_quote_grounding()
    test_v520_alignment_and_branch_hygiene()
    test_v600_root_cause_upgrades()
    test_context_format_budget()
    print("ALL CORE UNIT TESTS PASSED!")
