"""Phase 2A-R 永久离线回归测试集（23 项确定性门禁与架构测试，零外部依赖）。

严格覆盖科研负责人 Phase 2A-R 授权指令全部必测项：
- Bug R1（合法零依赖边 DAG，5 项测试）：
  R1_1: 两个完全独立查询事件（deps=[]）-> PASS
  R1_2: 两个独立并行事件（parallel_groups=[["E1","E2"]], deps=[]）-> PASS
  R1_3: 存在必要 I/O 输入依赖但缺少边（deps=[]）-> REJECT
  R1_4: 存在自环（E1->E1）-> REJECT
  R1_5: 存在环路（E1->E2->E1）-> REJECT
- Bug R2（最终验收条件零兜底映射，4 项测试）：
  R2_1: 最终交付条件无交付事件（即使末尾事件含 "file" / "final"）-> REJECT
  R2_2: 最终验证状态无验证事件 -> REJECT
  R2_3: 最终条件由多个必要事件共同支撑 -> PASS 且映射全部支撑 event_id
  R2_4: 仅因末尾事件含通用关键词（如 "final" / "file"）-> REJECT
- R2（十要素语义角色与带条件动作等价，5 项测试）：
  R2_role_1: 复合名词限定修饰 vs 可变状态属性分离（thermal probe vs overheated stainless steel crucible）
  R2_role_2: 双宾语角色解耦（Priya charged Jordan 35 dollars -> recipient=Jordan, quantity=35 dollars）
  R2_equiv_1: move != pour（固体搬运不可与液体倾倒混用）；pour == move 仅在液体/散料入容器时成立
  R2_equiv_2: locate != retrieve / pick_up；inspect != measure（严禁混淆只读发现与状态获取/定量测量）
  R2_equiv_3: disable == deactivate 仅在 AppWorld/数字开关成立，在 ScienceWorld 物理电器（stove）上严格禁止！
- R3（环境事实冲突 -> UNSUPPORTED_ENVIRONMENT 与 R_i -> E_j 可追溯性，5 项测试）：
  R3_1: CT19（calendar）即使模型擅自替换为 todoist 也必须输出 UNSUPPORTED_ENVIRONMENT（零静默目标替换）
  R3_2: CT20（bank）即使模型擅自替换为 venmo 也必须输出 UNSUPPORTED_ENVIRONMENT
  R3_3: CT10（litmus paper / pH）必须输出 UNSUPPORTED_ENVIRONMENT
  R3_4: 三态分离校验（general 领域标 UNKNOWN，绝不伪称 ENVIRONMENT_GROUNDED；execution_status 区分 NOT_EXECUTED_PLAN_ONLY）
  R3_5: R_i -> E_j 独立覆盖交叉校验拦截遗漏关键动作（如 use-thermometer-141 漏 measure）
- R1（两阶段任务编译器 + CT25 / CT28 / 6104387_2 永久回归，4 项测试）：
  TS_1: Stage 1 + Stage 2 确定性合并校验精确 event_id 双射（缺失/篡改立即报错）
  TS_2: CT25 回归（Stage 1 轻量骨架 1 轮修复并行与依赖冲突，消除振荡）
  TS_3: CT28 回归（Stage 1 轻量骨架 1 轮移除自环依赖，消除振荡）
  TS_4: AW 6104387_2 回归（长多步骤任务分批 Stage 2 契约补全，零截断且 PLAN_VERIFIED）
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.semantic_roles import (
    StructuredEventRoles,
    are_predicates_semantically_equivalent,
    classify_premodifier_token,
)
from v700_clean.core.task_compiler import (
    EnvGroundingStatus,
    ExecutionStatus,
    PlanStatus,
    ValidationCounterexample,
)
from v700_clean.core.task_completeness_verifier import compile_and_verify_task_candidate
from v700_clean.core.two_stage_compiler import (
    compile_task_two_stage,
    merge_stage1_and_stage2,
)


def _mk_ev(
    eid: str,
    pred: str,
    obj: str,
    inputs: List[str],
    outputs: List[str],
    pre: str = "ready",
    post: str = "",
    smid: str = "",
    dest: str = "default_in_env",
    tool: str = "default_in_env",
) -> Dict[str, Any]:
    return {
        "event_id": eid,
        "title": f"{pred}_{obj}",
        "predicate": pred,
        "subject": "agent",
        "object": obj,
        "tool": tool,
        "destination": dest,
        "critical": True,
        "inputs": inputs,
        "outputs": outputs,
        "precondition": pre,
        "postcondition": post or f"{obj} {pred} completed",
        "intermediate_state": smid or f"S_mid_{eid}: {obj} {pred} done",
    }


def run_all_phase2a_r_tests() -> Dict[str, bool]:
    res: Dict[str, bool] = {}

    # ==========================================================================
    # Bug R1: 合法零依赖边 DAG（5 项必测）
    # ==========================================================================
    # R1_1: 两个完全独立查询事件，deps=[] -> PASS
    p_indep_q = {
        "events": [
            _mk_ev("E1", "inspect", "thermometer", ["kitchen"], ["thermometer_status"], post="thermometer inspected"),
            _mk_ev("E2", "inspect", "fridge", ["kitchen"], ["fridge_status"], post="fridge inspected"),
        ],
        "dependencies": [],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["thermometer inspected", "fridge inspected"],
    }
    c_r1_1 = compile_and_verify_task_candidate("R1_1", "general", "Inspect the thermometer and inspect the fridge.", p_indep_q)
    assert c_r1_1.is_executable(), c_r1_1.validation_report.to_dict()
    assert c_r1_1.validation_report.gate_results["T2_dag_acyclic"]
    res["BugR1_1_independent_zero_edge_queries_pass"] = True

    # R1_2: 两个独立并行事件，deps=[]，parallel_groups=[["E1","E2"]] -> PASS
    p_indep_par = copy.deepcopy(p_indep_q)
    p_indep_par["parallel_groups"] = [["E1", "E2"]]
    c_r1_2 = compile_and_verify_task_candidate("R1_2", "general", "Inspect the thermometer and inspect the fridge in parallel.", p_indep_par)
    assert c_r1_2.is_executable(), c_r1_2.validation_report.to_dict()
    assert c_r1_2.validation_report.gate_results["T3_parallel_groups_valid"]
    res["BugR1_2_independent_zero_edge_parallel_pass"] = True

    # R1_3: 存在必要输入依赖但 deps=[] -> REJECT (Gate T5)
    p_missing_dep = {
        "events": [
            _mk_ev("E1", "retrieve", "sensor_logs", ["sensor_a"], ["raw_logs"], post="sensor logs retrieved"),
            _mk_ev("E2", "calculate", "hourly_average", ["raw_logs"], ["hourly_avg"], post="hourly average calculated"),
        ],
        "dependencies": [],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["hourly average calculated"],
    }
    c_r1_3 = compile_and_verify_task_candidate("R1_3", "general", "Retrieve sensor logs and calculate hourly average.", p_missing_dep)
    assert not c_r1_3.is_executable()
    assert not c_r1_3.validation_report.gate_results["T5_io_contracts_complete"]
    res["BugR1_3_missing_required_io_dependency_rejected"] = True

    # R1_4: 自环 -> REJECT (Gate T2)
    p_self = copy.deepcopy(p_indep_q)
    p_self["dependencies"] = [["E1", "E1"]]
    c_r1_4 = compile_and_verify_task_candidate("R1_4", "general", "Inspect thermometer and fridge.", p_self)
    assert not c_r1_4.is_executable()
    assert not c_r1_4.validation_report.gate_results["T2_dag_acyclic"]
    res["BugR1_4_self_loop_rejected"] = True

    # R1_5: 环路 -> REJECT (Gate T2)
    p_cyc = copy.deepcopy(p_indep_q)
    p_cyc["dependencies"] = [["E1", "E2"], ["E2", "E1"]]
    c_r1_5 = compile_and_verify_task_candidate("R1_5", "general", "Inspect thermometer and fridge.", p_cyc)
    assert not c_r1_5.is_executable()
    assert not c_r1_5.validation_report.gate_results["T2_dag_acyclic"]
    res["BugR1_5_cycle_rejected"] = True

    # ==========================================================================
    # Bug R2: 最终验收条件严审（零兜底映射，4 项必测）
    # ==========================================================================
    # R2_1: 最终交付条件 "The final file has been delivered" 但无交付事件 -> REJECT
    p_no_deliv = {
        "events": [
            _mk_ev("E1", "read", "source file", ["disk"], ["file_content"], post="source file read"),
            _mk_ev("E2", "filter", "final file records", ["file_content"], ["filtered_file"], post="final file records filtered"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["The final file has been delivered."],
    }
    c_r2_1 = compile_and_verify_task_candidate("R2_1", "general", "Read source file and filter records.", p_no_deliv)
    assert not c_r2_1.is_executable()
    assert not c_r2_1.validation_report.gate_results["T6_completeness_and_final_goal"]
    assert c_r2_1.completeness_evidence.criteria_to_event_map["The final file has been delivered."] == []
    res["BugR2_1_missing_delivery_event_rejected_no_fallback"] = True

    # R2_2: 最终验证条件无验证事件 -> REJECT
    p_no_ver = {
        "events": [
            _mk_ev("E1", "login", "phone app", ["creds"], ["phone_session"], post="logged into phone"),
            _mk_ev("E2", "disable", "other alarms", ["phone_session"], ["alarms_disabled"], post="other alarms disabled"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["Final alarm states verified across all pages"],
    }
    c_r2_2 = compile_and_verify_task_candidate("R2_2", "appworld", "Log into phone app and disable other alarms.", p_no_ver)
    assert not c_r2_2.is_executable()
    assert not c_r2_2.validation_report.gate_results["T6_completeness_and_final_goal"]
    res["BugR2_2_missing_verification_event_rejected"] = True

    # R2_3: 最终条件由多个必要事件联合支撑 -> PASS 且映射全部支撑 event_id
    p_joint = {
        "events": [
            _mk_ev("E1", "wait", "banana plants growth", ["watered_pots"], ["grown_banana"], post="2 banana plants grown and cross-pollinated"),
            _mk_ev("E2", "focus_on", "grown banana", ["grown_banana"], ["task_done"], post="focused on grown banana"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["banana plants grown and focused on grown banana"],
    }
    c_r2_3 = compile_and_verify_task_candidate("R2_3", "scienceworld", "Wait for banana growth and focus on grown banana.", p_joint)
    assert c_r2_3.is_executable(), c_r2_3.validation_report.to_dict()
    mapped_joint = c_r2_3.completeness_evidence.criteria_to_event_map["banana plants grown and focused on grown banana"]
    assert "E1" in mapped_joint and "E2" in mapped_joint, mapped_joint
    res["BugR2_3_multi_event_joint_criterion_support_mapped"] = True

    # R2_4: 仅因末尾事件含通用关键词 "final" / "file" 但动作不符 -> REJECT
    p_incidental = {
        "events": [
            _mk_ev("E1", "read", "config", ["disk"], ["cfg"], post="config read"),
            _mk_ev("E2", "rename", "final file", ["cfg"], ["renamed_file"], post="final file renamed cleanly"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["final file encrypted and uploaded cleanly"],
    }
    c_r2_4 = compile_and_verify_task_candidate("R2_4", "general", "Read config and rename final file.", p_incidental)
    assert not c_r2_4.is_executable()
    assert not c_r2_4.validation_report.gate_results["T6_completeness_and_final_goal"]
    res["BugR2_4_incidental_last_event_keywords_rejected"] = True

    # ==========================================================================
    # R2: 十要素语义角色与带条件动作等价（5 项必测）
    # ==========================================================================
    assert classify_premodifier_token("thermal") == "identifying_modifier"
    assert classify_premodifier_token("Maya's") == "identifying_modifier"
    assert classify_premodifier_token("DSLR") == "identifying_modifier"
    assert classify_premodifier_token("overheated") == "mutable_attribute"
    assert classify_premodifier_token("disconnected") == "mutable_attribute"
    r_probe = StructuredEventRoles(entity_head="probe", identifying_modifiers=["thermal"], mutable_attributes=[], patient="probe")
    assert r_probe.normalized_patient() == "thermal probe"
    res["R2_role1_identifying_vs_mutable_modifiers_clean"] = True

    r_ditrans = StructuredEventRoles.from_candidate_dict({
        "subject": "Priya",
        "object": "Jordan",
        "instrument": "Splitwise",
        "semantic_roles": {
            "entity_head": "Jordan",
            "agent": "Priya",
            "patient": "Jordan",
            "recipient": "Jordan",
            "instrument": "Splitwise",
            "quantity_or_measure": "35 dollars",
        },
    })
    assert r_ditrans.recipient == "Jordan" and r_ditrans.quantity_or_measure == "35 dollars"
    res["R2_role2_ditransitive_recipient_and_quantity_decoupled"] = True

    ok_solid, _ = are_predicates_semantically_equivalent("move", "pour", env_domain="scienceworld", object_text="metal cube", destination_text="blue box")
    ok_liquid, _ = are_predicates_semantically_equivalent("move", "pour", env_domain="scienceworld", object_text="water", destination_text="metal pot")
    assert not ok_solid, "move != pour for solid metal cube!"
    assert ok_liquid, "move == pour allowed only for fluid into container!"
    res["R2_equiv1_move_vs_pour_conditioned_on_fluid_container"] = True

    ok_loc_ret, _ = are_predicates_semantically_equivalent("locate", "retrieve", env_domain="scienceworld", object_text="thermometer")
    ok_ins_mea, _ = are_predicates_semantically_equivalent("inspect", "measure", env_domain="scienceworld", object_text="mercury")
    assert not ok_loc_ret and not ok_ins_mea
    res["R2_equiv2_locate_vs_retrieve_and_inspect_vs_measure_forbidden"] = True

    ok_dig_dis, _ = are_predicates_semantically_equivalent("disable", "deactivate", env_domain="appworld", object_text="other alarms")
    ok_phys_dis, _ = are_predicates_semantically_equivalent("disable", "deactivate", env_domain="scienceworld", object_text="stove")
    assert ok_dig_dis and not ok_phys_dis
    res["R2_equiv3_disable_vs_deactivate_digital_only_not_physical_stove"] = True

    # ==========================================================================
    # R3: UNSUPPORTED_ENVIRONMENT + 零静默目标替换 + 三态分离 + R_i -> E_j（5 项必测）
    # ==========================================================================
    # R3_1: CT19 (calendar) 即使模型把事件偷换为 todoist 也必须拒绝为 UNSUPPORTED_ENVIRONMENT！
    ct19_sub = {
        "events": [
            _mk_ev("E1", "search", "todoist meetings", ["todoist"], ["meetings"], post="meetings listed"),
            _mk_ev("E2", "email", "remaining schedule", ["meetings"], ["sent"], dest="supervisor", post="schedule emailed to supervisor"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["remaining schedule emailed to supervisor"],
    }
    c_ct19 = compile_and_verify_task_candidate(
        "CT19", "appworld",
        "Search the calendar for all meetings tomorrow, check Gmail for any cancellation emails referencing those meetings, delete cancelled meetings from the calendar, and email the remaining schedule to the supervisor.",
        ct19_sub,
    )
    assert c_ct19.task_contract.status == PlanStatus.UNSUPPORTED_ENVIRONMENT
    assert c_ct19.task_contract.env_grounding_status == EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT
    assert not c_ct19.is_executable()
    assert not c_ct19.validation_report.gate_results["T9_no_unverified_goal_substitution"]
    res["R3_1_ct19_calendar_silent_substitution_blocked_as_unsupported"] = True

    # R3_2: CT20 (bank) 即使模型偷换为 venmo 也必须输出 UNSUPPORTED_ENVIRONMENT！
    ct20_sub = {
        "events": [
            _mk_ev("E1", "list", "venmo transactions", ["venmo"], ["txns"], post="transactions listed"),
            _mk_ev("E2", "export", "summary report", ["txns"], ["report_json"], post="summary report exported"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["summary report exported"],
    }
    c_ct20 = compile_and_verify_task_candidate(
        "CT20", "appworld",
        "Audit all recurring subscriptions across Gmail receipts and bank transactions, cancel every subscription costing over 15 dollars except cloud storage, and save a summary report to ~/reports/subscriptions.json.",
        ct20_sub,
    )
    assert c_ct20.task_contract.status == PlanStatus.UNSUPPORTED_ENVIRONMENT
    assert not c_ct20.is_executable()
    res["R3_2_ct20_bank_silent_substitution_blocked_as_unsupported"] = True

    # R3_3: CT10 (litmus paper / pH) 必须输出 UNSUPPORTED_ENVIRONMENT！
    ct10_plan = {
        "events": [
            _mk_ev("E1", "pick_up", "litmus paper", ["env"], ["paper"], post="paper held"),
            _mk_ev("E2", "move", "liquid X", ["paper"], ["placed"], dest="acid box", post="liquid placed"),
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [{"condition": "red", "true_event": "acid box", "false_event": "base box"}],
        "final_acceptance_criteria": ["liquid placed"],
    }
    c_ct10 = compile_and_verify_task_candidate(
        "CT10", "scienceworld",
        "Test the pH of unknown liquid X by picking up litmus paper, dipping it into liquid X, observing the color change, and placing liquid X into the acid box if red or the base box if blue.",
        ct10_plan,
    )
    assert c_ct10.task_contract.status == PlanStatus.UNSUPPORTED_ENVIRONMENT
    assert not c_ct10.is_executable()
    res["R3_3_ct10_litmus_paper_blocked_as_unsupported"] = True

    # R3_4: 三态分离（general -> UNKNOWN；PLAN_VERIFIED != TASK_EXECUTION_SUCCESS）
    assert c_r1_1.task_contract.status == PlanStatus.PLAN_VERIFIED
    assert c_r1_1.task_contract.env_grounding_status == EnvGroundingStatus.UNKNOWN
    assert c_r1_1.task_contract.execution_status == ExecutionStatus.NOT_EXECUTED_PLAN_ONLY
    res["R3_4_three_tier_status_separation_verified"] = True

    # R3_5: R_i -> E_j 交叉核验拦截 use-thermometer-141 遗漏 measure
    therm_bad = {
        "events": [
            _mk_ev("E1", "locate", "thermometer", ["room"], ["therm"], post="thermometer located"),
            _mk_ev("E2", "focus_on", "thermometer", ["therm"], ["f1"], post="focused on thermometer"),
            _mk_ev("E3", "focus_on", "unknown substance B", ["f1"], ["f2"], post="focused on substance B"),
            _mk_ev("E4", "move", "unknown substance B", ["f2"], ["moved"], dest="blue box", post="substance B placed in box"),
        ],
        "dependencies": [["E1", "E2"], ["E2", "E3"], ["E3", "E4"]],
        "parallel_groups": [],
        "conditional_branches": [{"condition": "temp > -50", "true_event": "green box", "false_event": "blue box"}],
        "final_acceptance_criteria": ["substance B placed in box"],
    }
    c_therm = compile_and_verify_task_candidate(
        "SW_THERM_141", "scienceworld",
        "Your task is to measure the temperature of unknown substance B. First, focus on the thermometer. Next, focus on unknown substance B. If above -50 place in green box else blue box.",
        therm_bad,
    )
    assert not c_therm.is_executable()
    assert not c_therm.validation_report.gate_results["T6_completeness_and_final_goal"]
    res["R3_5_req_to_event_traceability_blocks_omitted_measure"] = True

    # ==========================================================================
    # R1: 两阶段合并与 CT25 / CT28 / 6104387_2 永久回归（4 项必测）
    # ==========================================================================
    # TS_1: Stage 1 + Stage 2 合并器拒绝缺失 event_id
    skel_demo = {
        "skeleton_events": [
            {"event_id": "E1", "predicate": "retrieve", "object": "logs"},
            {"event_id": "E2", "predicate": "export", "object": "csv"},
        ],
        "dependencies": [["E1", "E2"]],
    }
    _, m_errs = merge_stage1_and_stage2(skel_demo, {"E1": {"inputs": ["env"], "outputs": ["logs"]}})
    assert any("E2" in e.message for e in m_errs)
    res["TS1_two_stage_merger_rejects_omitted_event_id"] = True

    u_mock = {"calls": 1, "prompt_tokens": 100, "completion_tokens": 80, "total_tokens": 180, "wall_sec": 0.01}

    # TS_2: CT25 回归（Stage 1 轻量修复并行与依赖冲突）
    ct25_bad_skel = {
        "unsupported_capabilities": [],
        "requirements": [
            {"req_id": "R1", "clause": "collect sensor A", "required_action": "retrieve", "required_object": "sensor A logs", "critical": True},
            {"req_id": "R2", "clause": "collect sensor B", "required_action": "retrieve", "required_object": "sensor B logs", "critical": True},
            {"req_id": "R3", "clause": "compute averages", "required_action": "calculate", "required_object": "hourly averages", "critical": True},
            {"req_id": "R4", "clause": "trigger alert if > 35", "required_action": "notify", "required_object": "alert", "critical": True},
        ],
        "skeleton_events": [
            {"event_id": "E1", "title": "get_a", "predicate": "retrieve", "object": "sensor A logs", "critical": True, "covers_req_ids": ["R1"]},
            {"event_id": "E2", "title": "get_b", "predicate": "retrieve", "object": "sensor B logs", "critical": True, "covers_req_ids": ["R2"]},
            {"event_id": "E3", "title": "calc_avg", "predicate": "calculate", "object": "hourly averages", "critical": True, "covers_req_ids": ["R3"]},
            {"event_id": "E4", "title": "alert", "predicate": "notify", "object": "alert", "critical": True, "covers_req_ids": ["R4"]},
        ],
        "dependencies": [["E1", "E2"], ["E1", "E3"], ["E2", "E3"], ["E3", "E4"]],
        "parallel_groups": [["E1", "E2"]],
        "conditional_branches": [{"condition": "avg > 35", "true_event": "E4", "false_event": "no alert", "branch_event_ids": ["E4"]}],
        "final_acceptance_criteria": ["hourly averages calculated", "alert notified if threshold exceeded"],
    }

    def _ct25_s1_rev(prev: Dict[str, Any], _ces: List[ValidationCounterexample], _r: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        fixed = copy.deepcopy(prev)
        fixed["dependencies"] = [["E1", "E3"], ["E2", "E3"], ["E3", "E4"]]
        return fixed, '{"fixed_ct25":true}', u_mock

    def _ct25_s2_batch(_skel: Dict[str, Any], eids: List[str], _up: Dict[str, List[str]], _b: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        cmap = {
            "E1": {"event_id": "E1", "inputs": ["sensor_a"], "outputs": ["logs_a"], "precondition": "a online", "postcondition": "sensor A logs retrieved", "intermediate_state": "S_mid_1: a logs"},
            "E2": {"event_id": "E2", "inputs": ["sensor_b"], "outputs": ["logs_b"], "precondition": "b online", "postcondition": "sensor B logs retrieved", "intermediate_state": "S_mid_2: b logs"},
            "E3": {"event_id": "E3", "inputs": ["logs_a", "logs_b"], "outputs": ["hourly_avg"], "precondition": "both logs ready", "postcondition": "hourly averages calculated", "intermediate_state": "S_mid_3: averages computed"},
            "E4": {"event_id": "E4", "inputs": ["hourly_avg"], "outputs": ["alert_status"], "precondition": "avg computed", "postcondition": "alert notified if threshold exceeded", "intermediate_state": "S_mid_4: alert handled"},
        }
        return {"event_contracts": [cmap[e] for e in eids]}, '{"s2":true}', u_mock

    oc_ct25 = compile_task_two_stage(
        client=None, task_id="CT25", env_domain="general",
        instruction="Collect temperature logs from sensors A and B simultaneously, compute hourly averages, and trigger an alert if average temperature exceeds 35 degrees.",
        stage1_fn=lambda: (ct25_bad_skel, '{"bad_ct25":true}', u_mock),
        stage1_revise_fn=_ct25_s1_rev,
        stage2_batch_fn=_ct25_s2_batch,
    )
    assert oc_ct25.final_compiled.is_executable(), oc_ct25.final_compiled.validation_report.to_dict()
    assert oc_ct25.revisions_performed == 1
    res["TS2_ct25_two_stage_fixes_parallel_conflict_in_1_round"] = True

    # TS_3: CT28 回归（Stage 1 轻量修复自环依赖）
    ct28_bad_skel = {
        "unsupported_capabilities": [],
        "requirements": [
            {"req_id": "R1", "clause": "clone registry via CoW", "required_action": "copy", "required_object": "registry", "critical": True},
            {"req_id": "R2", "clause": "replay affected historical tasks", "required_action": "replay", "required_object": "historical tasks", "critical": True},
            {"req_id": "R3", "clause": "commit atomically if 0% regression", "required_action": "commit", "required_object": "registry update", "critical": True},
        ],
        "skeleton_events": [
            {"event_id": "E1", "title": "cow_clone", "predicate": "copy", "object": "registry", "critical": True, "covers_req_ids": ["R1"]},
            {"event_id": "E2", "title": "replay_tasks", "predicate": "replay", "object": "historical tasks", "critical": True, "covers_req_ids": ["R2"]},
            {"event_id": "E3", "title": "atomic_commit", "predicate": "commit", "object": "registry update", "critical": True, "covers_req_ids": ["R3"]},
        ],
        "dependencies": [["E1", "E1"], ["E1", "E2"], ["E2", "E3"]],
        "parallel_groups": [],
        "conditional_branches": [{"condition": "regression == 0%", "true_event": "E3", "false_event": "rollback", "branch_event_ids": ["E3"]}],
        "final_acceptance_criteria": ["historical tasks replayed", "registry update committed if 0% regression"],
    }

    def _ct28_s1_rev(prev: Dict[str, Any], _ces: List[ValidationCounterexample], _r: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        fixed = copy.deepcopy(prev)
        fixed["dependencies"] = [["E1", "E2"], ["E2", "E3"]]
        return fixed, '{"fixed_ct28":true}', u_mock

    def _ct28_s2_batch(_skel: Dict[str, Any], eids: List[str], _up: Dict[str, List[str]], _b: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        cmap = {
            "E1": {"event_id": "E1", "inputs": ["registry"], "outputs": ["cow_reg"], "precondition": "reg ready", "postcondition": "registry cloned", "intermediate_state": "S_mid_1: cloned"},
            "E2": {"event_id": "E2", "inputs": ["cow_reg"], "outputs": ["replay_report"], "precondition": "cloned", "postcondition": "historical tasks replayed", "intermediate_state": "S_mid_2: replayed"},
            "E3": {"event_id": "E3", "inputs": ["replay_report"], "outputs": ["committed_reg"], "precondition": "0% regression", "postcondition": "registry update committed", "intermediate_state": "S_mid_3: committed"},
        }
        return {"event_contracts": [cmap[e] for e in eids]}, '{"s2":true}', u_mock

    oc_ct28 = compile_task_two_stage(
        client=None, task_id="CT28", env_domain="general",
        instruction="Clone the registry via Copy-on-Write, replay every affected historical task, and commit atomically if regression rate is 0 percent else rollback.",
        stage1_fn=lambda: (ct28_bad_skel, '{"bad_ct28":true}', u_mock),
        stage1_revise_fn=_ct28_s1_rev,
        stage2_batch_fn=_ct28_s2_batch,
    )
    assert oc_ct28.final_compiled.is_executable(), oc_ct28.final_compiled.validation_report.to_dict()
    assert oc_ct28.revisions_performed == 1
    res["TS3_ct28_two_stage_fixes_self_loop_in_1_round"] = True

    # TS_4: AW 6104387_2 长 6 步任务分批 Stage 2 契约（batch_size=3 -> 2 批，零截断！）
    aw610_skel = {
        "unsupported_capabilities": [],
        "requirements": [
            {"req_id": "R1", "clause": "log into Spotify", "required_action": "login", "required_object": "spotify", "critical": True},
            {"req_id": "R2", "clause": "list song library", "required_action": "list", "required_object": "songs", "critical": True},
            {"req_id": "R3", "clause": "list album library", "required_action": "list", "required_object": "albums", "critical": True},
            {"req_id": "R4", "clause": "list playlists", "required_action": "list", "required_object": "playlists", "critical": True},
            {"req_id": "R5", "clause": "export unique CSV backup", "required_action": "export", "required_object": "spotify_library.csv", "critical": True},
            {"req_id": "R6", "clause": "verify CSV file", "required_action": "verify", "required_object": "spotify_library.csv", "critical": True},
        ],
        "skeleton_events": [
            {"event_id": "E1", "title": "login_spotify", "predicate": "login", "object": "spotify", "critical": True, "covers_req_ids": ["R1"]},
            {"event_id": "E2", "title": "list_songs", "predicate": "list", "object": "songs", "critical": True, "covers_req_ids": ["R2"]},
            {"event_id": "E3", "title": "list_albums", "predicate": "list", "object": "albums", "critical": True, "covers_req_ids": ["R3"]},
            {"event_id": "E4", "title": "list_playlists", "predicate": "list", "object": "playlists", "critical": True, "covers_req_ids": ["R4"]},
            {"event_id": "E5", "title": "export_csv", "predicate": "export", "object": "spotify_library.csv", "critical": True, "covers_req_ids": ["R5"]},
            {"event_id": "E6", "title": "verify_csv", "predicate": "verify", "object": "spotify_library.csv", "critical": True, "covers_req_ids": ["R6"]},
        ],
        "dependencies": [["E1", "E2"], ["E1", "E3"], ["E1", "E4"], ["E2", "E5"], ["E3", "E5"], ["E4", "E5"], ["E5", "E6"]],
        "parallel_groups": [["E2", "E3", "E4"]],
        "conditional_branches": [],
        "final_acceptance_criteria": ["spotify_library.csv exported", "spotify_library.csv verified"],
    }

    def _aw610_s2_batch(_skel: Dict[str, Any], eids: List[str], _up: Dict[str, List[str]], _b: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        cmap = {
            "E1": {"event_id": "E1", "inputs": ["supervisor_spotify_account"], "outputs": ["spotify_token"], "precondition": "account exists", "postcondition": "spotify logged in", "intermediate_state": "S_mid_1: logged in"},
            "E2": {"event_id": "E2", "inputs": ["spotify_token"], "outputs": ["song_list"], "precondition": "authed", "postcondition": "songs listed", "intermediate_state": "S_mid_2: songs"},
            "E3": {"event_id": "E3", "inputs": ["spotify_token"], "outputs": ["album_list"], "precondition": "authed", "postcondition": "albums listed", "intermediate_state": "S_mid_3: albums"},
            "E4": {"event_id": "E4", "inputs": ["spotify_token"], "outputs": ["playlist_list"], "precondition": "authed", "postcondition": "playlists listed", "intermediate_state": "S_mid_4: playlists"},
            "E5": {"event_id": "E5", "inputs": ["song_list", "album_list", "playlist_list"], "outputs": ["csv_written"], "precondition": "all lists ready", "postcondition": "spotify_library.csv exported", "intermediate_state": "S_mid_5: csv written"},
            "E6": {"event_id": "E6", "inputs": ["csv_written"], "outputs": ["csv_verified"], "precondition": "csv exists", "postcondition": "spotify_library.csv verified", "intermediate_state": "S_mid_6: verified"},
        }
        return {"event_contracts": [cmap[e] for e in eids]}, '{"s2":true}', u_mock

    oc_aw610 = compile_task_two_stage(
        client=None, task_id="6104387_2", env_domain="appworld",
        instruction="Export a unique list of all songs, albums, and playlists in my Spotify account into ~/backups/spotify_library.csv and verify the CSV file.",
        initial_obs="Available apps: spotify, file_system, supervisor",
        batch_size=3,
        stage1_fn=lambda: (aw610_skel, '{"s1":true}', u_mock),
        stage2_batch_fn=_aw610_s2_batch,
    )
    assert oc_aw610.final_compiled.is_executable(), oc_aw610.final_compiled.validation_report.to_dict()
    assert oc_aw610.stage2_batch_count == 2
    assert oc_aw610.final_compiled.task_contract.env_grounding_status == EnvGroundingStatus.ENVIRONMENT_GROUNDED
    assert oc_aw610.final_compiled.task_contract.execution_status == ExecutionStatus.NOT_EXECUTED_PLAN_ONLY
    res["TS4_aw_6104387_2_batched_two_stage_zero_truncation_pass"] = True

    return res


if __name__ == "__main__":
    out = run_all_phase2a_r_tests()
    for k, v in out.items():
        print(f"  [PASS] {k}: {v}")
    print(f"ALL PHASE 2A-R PERMANENT REGRESSION TESTS PASSED: {sum(out.values())}/{len(out)}")
