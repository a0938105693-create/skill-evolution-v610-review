"""Phase 1D 单元测试与永久回归验收：Probe 2、Probe 3、Probe 4、Probe 5、真实坏技能拦截与安全门禁。"""
from __future__ import annotations

from typing import Any, Dict

from v700_clean.core.event_semantics import (
    ComplementSlot,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    SkillKind,
    SkillLifecycleStatus,
    SkillRecord,
    SlotScope,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
)
from v700_clean.core.scope_algebra import ExactSkillMatcher
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from v700_clean.core.workflow_ir import (
    parse_workflow_strict,
    safe_parameterize_text,
    validate_skill_workflow_strict,
    validate_workflow_graph_and_infoflow,
)


def _mk_skill(workflow, obj_slot, outputs=None, gotchas=None, level=0) -> SkillRecord:
    s0 = EnvContextSlot(env_domain=SlotScope(canonical_value="scienceworld", domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
    s1 = SubjectWithAttrSlot()
    s2 = [SlotScope.default_env("adverbial")]
    s3 = SlotScope(canonical_value="focus_on", domain_type=DomainType.CONCRETE, semantic_role="predicate")
    s4 = ObjectModifierSlot()
    s6 = ComplementSlot()
    ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, obj_slot, s6)
    frame = EventSemanticFrame(
        slot0_env_context=s0,
        slot1_subject_with_attr=s1,
        slot2_adverbials=s2,
        slot3_predicate=s3,
        slot4_object_modifier=s4,
        slot5_object=obj_slot,
        slot6_complement=s6,
        five_tuple=ft,
        polarity_tag="focus_on",
    )
    return SkillRecord(
        skill_id="sk_test",
        name="sk_test",
        kind=SkillKind.ATOMIC_SKILL,
        abstraction_level=level,
        status=SkillLifecycleStatus.VERIFIED,
        scope=frame,
        outputs=outputs or {},
        workflow=workflow,
        gotchas=gotchas or [],
        verified_task_ids=["t1", "t2"] if level >= 1 else ["t1"],
    )


def test_1d_probe2_safe_parameterization() -> None:
    """永久回归 Probe 2：复合名词 `"glass table"` 不被破坏，且 `${spotify}` 模板不被破坏为 `${$var.spotify_app}`。"""
    text = "pick up glass from glass table and put in blue box"
    out, notes = safe_parameterize_text(text, {"source_entity": "glass", "destination_container": "blue box"})
    assert out == "pick up $var.source_entity from glass table and put in $var.destination_container", (out, notes)

    aw_tpl = "apis.${spotify}.search_artists(query='')"
    out2, notes2 = safe_parameterize_text(aw_tpl, {"spotify_app": "spotify"})
    assert "${$var." not in out2 and out2 == aw_tpl, (out2, notes2)
    print("PASS test_1d_probe2_safe_parameterization (Probe 2 FIXED)")


def test_1d_probe3_strict_workflow_parser_no_silent_downgrade() -> None:
    """永久回归 Probe 3：非法节点 kind 与缺失 next 的 branch 必须硬拒绝，禁止静默降级和自动串链！"""
    bad_raw = [
        {"id": "S1", "kind": "parallel_fork", "spec": "do parallel", "next": None},
        {"id": "S2", "kind": "branch", "spec": "if x", "next": None},
        {"id": "S3", "kind": "action", "spec": "tail", "next": None},
    ]
    nodes, errs = parse_workflow_strict(bad_raw)
    assert any("invalid_node_kind:S1:'parallel_fork'" in e for e in errs), errs
    assert any("branch_requires_dict_with_ge_2_edges:S2" in e for e in errs), errs
    assert any("missing_required_next:S3" in e for e in errs), errs
    print("PASS test_1d_probe3_strict_workflow_parser_no_silent_downgrade (Probe 3 FIXED)")


def test_1d_probe4_infoflow_and_infinite_loop_hard_reject() -> None:
    """永久回归 Probe 4：自环 S1->S1、无 end_success、undeclared_read、先读后写、AW S5->S5 全部硬拒绝！"""
    # 1. Probe 4 原始自环 + 无 end_success + undeclared_read
    nodes, perrs = parse_workflow_strict([
        {"id": "S1", "kind": "action", "spec": "use $var.x", "reads": ["undeclared_var"], "writes": [], "next": "S1"},
    ])
    assert perrs == [], perrs
    res = validate_workflow_graph_and_infoflow(nodes, declared_inputs={"x"})
    assert res["valid"] is False, res
    assert any("no_reachable_end_success_node" in e for e in res["errors"]), res
    assert any("infinite_loop_or_dead_end_no_exit:S1" in e for e in res["errors"]), res
    assert any("undeclared_read:S1:undeclared_var" in e for e in res["errors"]), res

    # 2. 复现真实 AW 入库坏技能 L0_follow-qualified-artists_535800 的 S5->S5 无限自环
    aw_bad_nodes, perrs2 = parse_workflow_strict([
        {"id": "S4", "kind": "loop", "spec": "iterate $var.target_artists", "reads": ["target_artists"], "writes": [], "next": {"body": "S5", "done": "S6"}},
        {"id": "S5", "kind": "action", "spec": "follow artist", "reads": ["current_artist_id"], "writes": ["followed_artists"], "next": "S5"},
        {"id": "S6", "kind": "end_success", "spec": "done", "reads": ["followed_artists"], "writes": [], "next": None},
    ])
    assert perrs2 == [], perrs2
    res2 = validate_workflow_graph_and_infoflow(aw_bad_nodes, declared_inputs={"target_artists"}, declared_outputs={"followed_artists"})
    assert res2["valid"] is False
    assert any("infinite_loop_or_dead_end_no_exit:S5" in e for e in res2["errors"]), res2
    assert any("undeclared_read:S5:current_artist_id" in e for e in res2["errors"]), res2

    # 3. 先读后写（S1 读 temp_val，S2 才写 temp_val）必须拦截
    rbw_nodes, perrs3 = parse_workflow_strict([
        {"id": "S1", "kind": "action", "spec": "use $var.temp_val", "reads": ["temp_val"], "writes": [], "next": "S2"},
        {"id": "S2", "kind": "action", "spec": "compute temp_val", "reads": ["x"], "writes": ["temp_val"], "next": "S3"},
        {"id": "S3", "kind": "end_success", "spec": "done", "reads": ["temp_val"], "writes": [], "next": None},
    ])
    assert perrs3 == []
    res3 = validate_workflow_graph_and_infoflow(rbw_nodes, declared_inputs={"x"})
    assert res3["valid"] is False and any("read_before_write:S1:temp_val" in e for e in res3["errors"]), res3
    print("PASS test_1d_probe4_infoflow_and_infinite_loop_hard_reject (Probe 4 FIXED)")


def test_1d_probe5_range_hardcoding_and_matcher_integration() -> None:
    """永久回归 Probe 5：L1 range 槽位的 verified_instances 硬编码在 workflow/gotchas 中必须硬拒绝！"""
    l1_obj = SlotScope(
        canonical_value="$var.target_entity",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        var_type="Object",
        domain_desc="lab instruments",
        verified_subcategories=("instruments",),
        verified_instances=("thermometer", "barometer"),
        provenance={"thermometer": ["sw-45"], "barometer": ["sw-46"], "instruments": ["sw-45", "sw-46"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    bad_l1 = _mk_skill(
        workflow=[
            {"id": "S1", "kind": "action", "spec": "teleport to kitchen for thermometer then focus on $var.target_entity", "reads": ["target_entity"], "writes": ["focused"], "next": "S2"},
            {"id": "S2", "kind": "end_success", "spec": "done", "reads": ["focused"], "writes": [], "next": None},
        ],
        obj_slot=l1_obj,
        outputs={"focused": "Object"},
        level=1,
    )
    errs = validate_skill_workflow_strict(bad_l1)
    assert any("hardcoded_slot_value_in_workflow:target_entity:thermometer" in e for e in errs), errs

    # 干净合法的 L1 必须 0 错误通过并能被挂载了工作流门禁的 ExactSkillMatcher 精确命中
    good_l1 = _mk_skill(
        workflow=[
            {"id": "S1", "kind": "action", "spec": "locate $var.target_entity and focus on $var.target_entity", "reads": ["target_entity"], "writes": ["focused"], "next": "S2"},
            {"id": "S2", "kind": "end_success", "spec": "done", "reads": ["focused"], "writes": [], "next": None},
        ],
        obj_slot=l1_obj,
        outputs={"focused": "Object"},
        level=1,
    )
    assert validate_skill_workflow_strict(good_l1) == [], validate_skill_workflow_strict(good_l1)

    matcher = ExactSkillMatcher(workflow_validator=validate_skill_workflow_strict)
    q = parse_event_text_to_frame("focus on thermometer", env_domain="scienceworld")
    assert matcher.match_best(q, [bad_l1]) is None, "Bad hardcoded L1 leaked through matcher!"
    best = matcher.match_best(q, [bad_l1, good_l1])
    assert best is not None and best.skill is good_l1
    print("PASS test_1d_probe5_range_hardcoding_and_matcher_integration (Probe 5 FIXED)")


def run_all() -> Dict[str, Any]:
    test_1d_probe2_safe_parameterization()
    test_1d_probe3_strict_workflow_parser_no_silent_downgrade()
    test_1d_probe4_infoflow_and_infinite_loop_hard_reject()
    test_1d_probe5_range_hardcoding_and_matcher_integration()
    print("ALL PHASE 1D TESTS PASSED (4/4)!")
    return {"subphase": "1D", "tests_passed": 4, "tests_total": 4}


if __name__ == "__main__":
    run_all()
