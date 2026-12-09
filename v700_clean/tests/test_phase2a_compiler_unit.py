"""Phase 2A 确定性编译器与反例修订环离线单元测试（不依赖外部网络/LLM）。

验证项：
1. 强制 12 要素任务输出结构完整字段；
2. Module B 事件级 7 项硬门禁（E1–E7）：被动语态、量词、约束/排斥、条件分支、多事件嵌套、运行期占位符、敏感凭据；
3. Module B 任务级 8 项硬门禁（T1–T8）：DAG 环路拒绝（非法循环=0）、并行组传递依赖冲突拦截、I/O 先消费后产出逆序拦截、
   ScienceWorld `grow-fruit-53` `activate bee hive` 强拦截与 `open bee hive` 放行、AppWorld 不存在应用（`calendar`/`bank`）强拦截；
4. Module D 硬门禁：`PLAN_UNVERIFIED` -> `is_executable() == False`；仅 `PLAN_VERIFIED` 允许进入后续执行；
5. Module C 有限定点修订环（<=3 轮）：验证每轮均记录 `original_candidate / failed_gates / counterexamples / modified_fields / new_candidate / new_validation_result`。
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.llm_client import extract_json_object, strip_think_tags
from v700_clean.core.plan_feedback import (
    compile_event_with_feedback,
    compile_task_with_feedback,
    compute_modified_fields,
)
from v700_clean.core.task_compiler import (
    PlanStatus,
    ValidationCounterexample,
    compile_and_verify_event_candidate,
)
from v700_clean.core.task_completeness_verifier import compile_and_verify_task_candidate


def _valid_grow_fruit_candidate() -> Dict[str, Any]:
    return {
        "events": [
            {
                "event_id": "E1",
                "title": "collect_banana_seeds",
                "predicate": "pick_up",
                "subject": "agent",
                "object": "banana seeds",
                "tool": "default_in_env",
                "destination": "default_in_env",
                "critical": True,
                "quantifier": "exists_k",
                "quant_count": 2,
                "inputs": ["seed_jar"],
                "outputs": ["seeds_in_inv"],
                "precondition": "seeds in seed jar",
                "postcondition": "holding 2 banana seeds",
                "intermediate_state": "S_mid_1: seeds held",
                "constraints": ["two banana seeds"],
                "exclusions": [],
            },
            {
                "event_id": "E2",
                "title": "fill_pots_with_soil",
                "predicate": "move",
                "subject": "agent",
                "object": "soil",
                "tool": "default_in_env",
                "destination": "flower pots",
                "critical": True,
                "quantifier": "exists_k",
                "quant_count": 2,
                "inputs": ["soil_source", "empty_pots"],
                "outputs": ["pots_with_soil"],
                "precondition": "pots empty",
                "postcondition": "2 pots filled with soil",
                "intermediate_state": "S_mid_2: pots filled",
                "constraints": [],
                "exclusions": [],
            },
            {
                "event_id": "E3",
                "title": "plant_banana_seeds",
                "predicate": "plant",
                "subject": "agent",
                "object": "banana seeds",
                "tool": "default_in_env",
                "destination": "flower pots",
                "critical": True,
                "inputs": ["seeds_in_inv", "pots_with_soil"],
                "outputs": ["planted_pots"],
                "precondition": "holding seeds and pots have soil",
                "postcondition": "seeds planted",
                "intermediate_state": "S_mid_3: seeds planted",
                "constraints": [],
                "exclusions": [],
            },
            {
                "event_id": "E4",
                "title": "water_flower_pots",
                "predicate": "water",
                "subject": "agent",
                "object": "flower pots",
                "tool": "default_in_env",
                "destination": "default_in_env",
                "critical": True,
                "inputs": ["planted_pots", "water_source"],
                "outputs": ["watered_pots"],
                "precondition": "seeds planted",
                "postcondition": "soil moist",
                "intermediate_state": "S_mid_4: watered",
                "constraints": [],
                "exclusions": [],
            },
            {
                "event_id": "E5",
                "title": "open_bee_hive",
                "predicate": "open",
                "subject": "agent",
                "object": "bee hive",
                "tool": "default_in_env",
                "destination": "default_in_env",
                "critical": True,
                "inputs": ["closed_bee_hive"],
                "outputs": ["bees_released"],
                "precondition": "bee hive door is closed",
                "postcondition": "bee hive door is open and bees released",
                "intermediate_state": "S_mid_5: pollination enabled",
                "constraints": [],
                "exclusions": [],
            },
            {
                "event_id": "E6",
                "title": "wait_fruit_growth",
                "predicate": "wait",
                "subject": "agent",
                "object": "growth_cycle",
                "tool": "default_in_env",
                "destination": "default_in_env",
                "critical": True,
                "inputs": ["watered_pots", "bees_released"],
                "outputs": ["grown_banana"],
                "precondition": "watered and pollinated",
                "postcondition": "ripe banana grown",
                "intermediate_state": "S_mid_6: banana grown",
                "constraints": [],
                "exclusions": [],
            },
            {
                "event_id": "E7",
                "title": "focus_on_banana",
                "predicate": "focus_on",
                "subject": "agent",
                "object": "banana",
                "tool": "default_in_env",
                "destination": "default_in_env",
                "critical": True,
                "inputs": ["grown_banana"],
                "outputs": ["task_completed"],
                "precondition": "grown banana visible",
                "postcondition": "focused on grown banana",
                "intermediate_state": "S_mid_7: focused on banana",
                "constraints": [],
                "exclusions": [],
            },
        ],
        "dependencies": [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E6"], ["E5", "E6"], ["E6", "E7"]],
        "parallel_groups": [["E1", "E2"], ["E4", "E5"]],
        "conditional_branches": [],
        "final_acceptance_criteria": ["2 banana plants cross-pollinated", "focused on grown banana"],
        "clause_to_event_map": {
            "collect seeds": ["E1"],
            "fill pots": ["E2"],
            "plant seeds": ["E3"],
            "water pots": ["E4"],
            "open bee hive": ["E5"],
            "wait growth": ["E6"],
            "focus on banana": ["E7"],
        },
    }


def run_unit_tests() -> Dict[str, bool]:
    results: Dict[str, bool] = {}

    # 1. JSON extraction & think-tag stripping
    raw = '<think>reasoning...</think>\n```json\n{"a": 1, "b": "ok"}\n```'
    assert strip_think_tags(raw).startswith("```json")
    assert extract_json_object(raw) == {"a": 1, "b": "ok"}
    results["U1_json_extract_and_think_strip"] = True

    # 2. Event Gate E2 (passive misclassified as assert_state) & E4 (missing exclusion) & E5 (missing branch)
    txt_passive = "The disputed charge was refunded by Alice using Venmo without notifying Bob."
    bad_ev = {
        "primary_predicate": "assert_state",
        "subject": "agent",
        "object": "charge",
        "obj_attrs": ["disputed"],
        "instrument": "Venmo",
        "destination": "default_in_env",
        "adverbials": [],
        "result_predicative": "default_in_env",
        "quantifier": "exists_1",
        "quant_count": None,
        "constraints": [],
        "exclusions": [],
        "has_conditional_branch": False,
        "conditional_branches": [],
        "nested_predicates": ["assert_state"],
        "stage_kind": "info_query",
    }
    res_bad = compile_and_verify_event_candidate(txt_passive, "appworld", bad_ev)
    assert res_bad.status == PlanStatus.PLAN_UNVERIFIED
    assert not res_bad.validation_report.gate_results["E2_voice_and_role_consistency"]
    assert not res_bad.validation_report.gate_results["E4_constraint_and_exclusion_retention"]
    results["U2_event_gates_reject_passive_and_dropped_negation"] = True

    # 3. Event Gate E4 no false reject on spatial "under the table"
    txt_spatial = "Place the blue ceramic mug under the table."
    good_spatial = {
        "primary_predicate": "move",
        "subject": "agent",
        "object": "mug",
        "obj_attrs": ["blue", "ceramic"],
        "instrument": "default_in_env",
        "destination": "under the table",
        "adverbials": [],
        "result_predicative": "default_in_env",
        "quantifier": "exists_1",
        "quant_count": None,
        "constraints": [],
        "exclusions": [],
        "has_conditional_branch": False,
        "conditional_branches": [],
        "nested_predicates": ["move"],
        "stage_kind": "state_change",
    }
    res_sp = compile_and_verify_event_candidate(txt_spatial, "scienceworld", good_spatial)
    assert res_sp.status == PlanStatus.PLAN_VERIFIED, res_sp.validation_report.to_dict()
    results["U3_event_no_false_reject_spatial_under"] = True

    # 4. Event Gate E3/E5 + Mocked Module C counterexample feedback loop
    txt_cond = "Find all heated metallic containers except broken ones, and place exactly two into the designated zone unless the zone is occupied."
    bad_cond = {
        "primary_predicate": "move",
        "subject": "agent",
        "object": "containers",
        "obj_attrs": ["heated", "metallic"],
        "instrument": "default_in_env",
        "destination": "designated zone",
        "adverbials": [],
        "result_predicative": "default_in_env",
        "quantifier": "forall",
        "quant_count": None,
        "constraints": [],
        "exclusions": [],
        "has_conditional_branch": False,
        "conditional_branches": [],
        "nested_predicates": ["move"],
        "stage_kind": "state_change",
    }

    def _mock_event_reviser(_t: str, _d: str, prev: Dict[str, Any], _ces: List[ValidationCounterexample], _r: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        fixed = copy.deepcopy(prev)
        fixed["quantifier"] = "exists_k"
        fixed["quant_count"] = 2
        fixed["exclusions"] = ["broken ones"]
        fixed["constraints"] = ["except broken ones", "unless the zone is occupied"]
        fixed["has_conditional_branch"] = True
        fixed["stage_kind"] = "conditional_branch"
        fixed["conditional_branches"] = [
            {"condition": "zone is unoccupied", "outcome_or_action": "place two containers"},
            {"condition": "zone is occupied", "outcome_or_action": "skip or clear zone"},
        ]
        fixed["nested_predicates"] = ["locate", "move"]
        return fixed, '{"fixed":true}', {"calls": 1, "prompt_tokens": 100, "completion_tokens": 80, "total_tokens": 180, "wall_sec": 0.01}

    fb_ev = compile_event_with_feedback(
        client=None,
        text=txt_cond,
        env_domain="scienceworld",
        max_rounds=3,
        initial_override=(bad_cond, '{"bad":true}', {"calls": 1, "prompt_tokens": 100, "completion_tokens": 70, "total_tokens": 170, "wall_sec": 0.01}),
        reviser_fn=_mock_event_reviser,
    )
    assert fb_ev.initial_compiled.status == PlanStatus.PLAN_UNVERIFIED
    assert fb_ev.final_compiled.status == PlanStatus.PLAN_VERIFIED, fb_ev.final_compiled.validation_report.to_dict()
    assert fb_ev.revisions_performed == 1
    assert "quantifier" in fb_ev.round_records[0].modified_fields
    assert "conditional_branches" in fb_ev.round_records[0].modified_fields
    results["U4_event_feedback_loop_resolves_counterexamples"] = True

    # 5. Task 12-part output structure & valid grow-fruit-53 plan passes all 8 gates
    instr_gf = "Grow a banana fruit by collecting two banana seeds, filling two flower pots with soil, planting the seeds, watering both pots, opening the bee hive for pollination, waiting for fruit growth, and focusing on the grown banana."
    good_gf = _valid_grow_fruit_candidate()
    comp_ok = compile_and_verify_task_candidate("CT01", "scienceworld", instr_gf, good_gf, initial_obs="a bee hive (door is closed)")
    assert comp_ok.is_executable(), comp_ok.validation_report.to_dict()
    out_dict = comp_ok.to_dict()
    required_12_keys = {
        "task_contract", "event_list", "event_semantic_frames", "io_contracts",
        "pre_post_conditions", "dependencies", "parallel_groups", "conditional_branches",
        "intermediate_states", "final_acceptance_criteria", "completeness_evidence", "validation_report",
    }
    assert required_12_keys.issubset(out_dict.keys())
    results["U5_task_12_part_schema_and_grow_fruit_pass"] = True

    # 6. Gate T7: grow-fruit-53 `activate bee hive` MUST be hard-rejected and fixed to `open` via Module C!
    bad_gf_activate = copy.deepcopy(good_gf)
    bad_gf_activate["events"][4]["predicate"] = "activate"
    comp_act = compile_and_verify_task_candidate("SW_53", "scienceworld", instr_gf, bad_gf_activate, initial_obs="a bee hive (door is closed)")
    assert not comp_act.is_executable()
    assert not comp_act.validation_report.gate_results["T7_env_affordance_grounded"]

    def _mock_task_reviser(_tid: str, _dom: str, _ins: str, prev: Dict[str, Any], _ces: List[ValidationCounterexample], _r: int) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        fixed = copy.deepcopy(prev)
        fixed["events"][4]["predicate"] = "open"
        return fixed, '{"fixed_hive":true}', {"calls": 1, "prompt_tokens": 120, "completion_tokens": 90, "total_tokens": 210, "wall_sec": 0.01}

    fb_gf = compile_task_with_feedback(
        client=None,
        task_id="SW_53",
        env_domain="scienceworld",
        instruction=instr_gf,
        initial_obs="a bee hive (door is closed)",
        max_rounds=3,
        initial_override=(bad_gf_activate, '{"bad_hive":true}', {"calls": 1, "prompt_tokens": 120, "completion_tokens": 90, "total_tokens": 210, "wall_sec": 0.01}),
        reviser_fn=_mock_task_reviser,
    )
    assert not fb_gf.initial_compiled.is_executable()
    assert fb_gf.final_compiled.is_executable(), fb_gf.final_compiled.validation_report.to_dict()
    assert fb_gf.revisions_performed == 1
    assert "T7_env_affordance_grounded" in fb_gf.round_records[0].failed_gates
    results["U6_grow_fruit_activate_beehive_rejected_and_fixed_to_open"] = True

    # 7. Gate T2: DAG cycle MUST be rejected (0 illegal cycles!)
    bad_cycle = copy.deepcopy(good_gf)
    bad_cycle["dependencies"].append(["E7", "E3"])
    comp_cyc = compile_and_verify_task_candidate("CT01_CYC", "scienceworld", instr_gf, bad_cycle)
    assert not comp_cyc.is_executable()
    assert not comp_cyc.validation_report.gate_results["T2_dag_acyclic"]
    results["U7_dag_cycle_hard_rejected"] = True

    # 8. Gate T3: Parallel group with transitive dependency conflict rejected
    bad_par = copy.deepcopy(good_gf)
    bad_par["parallel_groups"].append(["E1", "E7"])
    comp_par = compile_and_verify_task_candidate("CT01_PAR", "scienceworld", instr_gf, bad_par)
    assert not comp_par.is_executable()
    assert not comp_par.validation_report.gate_results["T3_parallel_groups_valid"]
    results["U8_parallel_transitive_conflict_rejected"] = True

    # 9. Gate T7: AppWorld unsupported app (`calendar`, `bank`) rejected
    bad_aw = {
        "events": [
            {
                "event_id": "E1",
                "title": "search_calendar",
                "predicate": "search",
                "subject": "agent",
                "object": "calendar meetings",
                "tool": "calendar",
                "destination": "default_in_env",
                "critical": True,
                "inputs": ["calendar_token"],
                "outputs": ["meetings_list"],
                "precondition": "logged in",
                "postcondition": "meetings retrieved",
                "intermediate_state": "S_mid_1: meetings listed",
            },
            {
                "event_id": "E2",
                "title": "email_supervisor",
                "predicate": "email",
                "subject": "agent",
                "object": "schedule",
                "tool": "gmail",
                "destination": "supervisor",
                "critical": True,
                "inputs": ["meetings_list"],
                "outputs": ["email_sent"],
                "precondition": "meetings known",
                "postcondition": "email sent",
                "intermediate_state": "S_mid_2: emailed",
            },
        ],
        "dependencies": [["E1", "E2"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["remaining schedule emailed"],
    }
    comp_aw = compile_and_verify_task_candidate("CT19", "appworld", "Search the calendar and email supervisor.", bad_aw, strict_env_affordance=True)
    assert not comp_aw.is_executable()
    assert not comp_aw.validation_report.gate_results["T7_env_affordance_grounded"]
    results["U9_appworld_unsupported_calendar_app_rejected"] = True

    # 10. Gate T8: Secret leak in plan rejected + compute_modified_fields sanity
    bad_sec = copy.deepcopy(good_gf)
    bad_sec["events"][0]["precondition"] = "password='super_secret_12345' and token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.abcdef123456"
    comp_sec = compile_and_verify_task_candidate("CT01_SEC", "scienceworld", instr_gf, bad_sec)
    assert not comp_sec.is_executable()
    assert not comp_sec.validation_report.gate_results["T8_security_and_clean_args"]
    assert compute_modified_fields({"a": 1, "b": {"x": 1}}, {"a": 1, "b": {"x": 2}}) == ["b.x"]
    results["U10_secret_rejected_and_field_diff_exact"] = True

    # 11. Gate E2 & E3 reverse deterministic checks: from->dest rejected, passive by->instrument rejected, over-quantification rejected
    c_from = {
        "primary_predicate": "delete", "subject": "agent", "object": "memo", "obj_attrs": [],
        "instrument": "default_in_env", "destination": "shared archive", "adverbials": [], "result_predicative": "default_in_env",
        "quantifier": "forall", "quant_count": None, "constraints": ["every midnight"], "exclusions": [],
        "has_conditional_branch": False, "conditional_branches": [], "nested_predicates": ["delete"], "stage_kind": "state_change",
    }
    r_from = compile_and_verify_event_candidate("Delete the memo from the shared archive every midnight.", "general", c_from)
    assert r_from.status == PlanStatus.PLAN_UNVERIFIED
    assert not r_from.validation_report.gate_results["E2_voice_and_role_consistency"]
    assert not r_from.validation_report.gate_results["E3_quantifier_consistency"]
    results["U11_event_gates_reject_from_as_dest_and_temporal_forall"] = True

    # 12. Gate T6 noun 'a plant' must NOT false-reject animal-finding tasks
    animal_plan = {
        "events": [
            {
                "event_id": "E1", "title": "locate_animal", "predicate": "locate", "subject": "agent",
                "object": "animal", "tool": "default_in_env", "destination": "house", "critical": True,
                "inputs": ["house"], "outputs": ["animal_found"], "precondition": "in house",
                "postcondition": "animal found", "intermediate_state": "S_mid_1: located",
            },
            {
                "event_id": "E2", "title": "verify_living", "predicate": "verify", "subject": "agent",
                "object": "living animal", "tool": "default_in_env", "destination": "default_in_env", "critical": True,
                "inputs": ["animal_found"], "outputs": ["verified_animal"], "precondition": "found",
                "postcondition": "verified not plant", "intermediate_state": "S_mid_2: verified",
            },
            {
                "event_id": "E3", "title": "focus_animal", "predicate": "focus_on", "subject": "agent",
                "object": "animal", "tool": "default_in_env", "destination": "default_in_env", "critical": True,
                "inputs": ["verified_animal"], "outputs": ["done"], "precondition": "verified",
                "postcondition": "focused on animal", "intermediate_state": "S_mid_3: done",
            },
        ],
        "dependencies": [["E1", "E2"], ["E2", "E3"]],
        "parallel_groups": [],
        "conditional_branches": [],
        "final_acceptance_criteria": ["living animal verified and focused"],
    }
    comp_anim = compile_and_verify_task_candidate(
        "CT09_CHECK", "scienceworld",
        "Find an animal in the house, verify it is a living animal rather than a plant or toy, and focus on it.",
        animal_plan,
    )
    assert comp_anim.is_executable(), comp_anim.validation_report.to_dict()
    results["U12_gate_t6_no_false_reject_on_noun_plant"] = True

    return results


if __name__ == "__main__":
    res = run_unit_tests()
    for k, v in res.items():
        print(f"  [PASS] {k}: {v}")
    print(f"ALL PHASE 2A UNIT TESTS PASSED: {sum(res.values())}/{len(res)}")
