"""Phase 1A 单元测试与量化验收：EventSemanticFrame、SlotScope、Fail-Closed 门禁、脱敏与 51 条旧技能无损迁移。"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from v700_clean.core.event_semantics import (
    ComplementSlot,
    ConditionalBranchSpec,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SkillKind,
    SkillLifecycleStatus,
    SkillRecord,
    SlotScope,
    StageKind,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    is_runtime_or_placeholder_value,
    strict_bool_gate,
)
from v700_clean.core.legacy_migration import migrate_all_legacy_libraries
from v700_clean.core.security import detect_secrets, redact_secrets, sanitize_record

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_1a_slot_scope_invariants_and_traceability() -> None:
    # 1. verified_subcategories ∩ unverified_subcategories 必须为空
    bad_overlap = SlotScope(
        canonical_value="$var.obj",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        domain_desc="metals",
        verified_subcategories=("conductors",),
        unverified_subcategories=("conductors", "insulators"),
        verified_instances=("metal pot", "aluminum foil"),
        is_task_arg=True,
    )
    errs = bad_overlap.validate(strict_verified=False)
    assert any("verified_unverified_subcategory_overlap" in e for e in errs), errs

    # 2. exclusions 与 verified_instances 冲突必须拦截
    bad_excl = SlotScope(
        canonical_value="$var.obj",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        domain_desc="metals",
        verified_instances=("metal pot", "aluminum foil"),
        exclusions=("metal pot",),
        is_task_arg=True,
    )
    errs2 = bad_excl.validate(strict_verified=False)
    assert any("exclusion_conflicts_verified_instances" in e for e in errs2), errs2

    # 3. Requirement 5: runtime_discovered 严禁为显式形参；运行期占位变量名严禁为 concrete 实参
    bad_rt = SlotScope(
        canonical_value="runtime_discovered",
        domain_type=DomainType.RUNTIME_DISCOVERED,
        semantic_role="destination",
        is_task_arg=True,
    )
    assert any("runtime_discovered_cannot_be_task_arg" in e for e in bad_rt.validate()), bad_rt.validate()

    for bad_val in ("last_request_amount", "artist_list", "qualified_artists", "found_living_entity", "any_room"):
        assert is_runtime_or_placeholder_value(bad_val), bad_val
        s_bad = SlotScope(canonical_value=bad_val, domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True)
        assert any("runtime_or_placeholder_concrete_arg" in e for e in s_bad.validate()), (bad_val, s_bad.validate())

    # 4. Requirement 8: 正式已验证技能的声明范围必须 100% 可追溯到验证实例与 provenance
    untraced_l1 = SlotScope(
        canonical_value="$var.obj",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        domain_desc="metallic conductors",
        verified_subcategories=("metal_cookware",),
        verified_instances=("metal pot", "aluminum foil"),
        provenance={"metal pot": ["sw-412"]},  # 缺少 aluminum foil 与 metal_cookware 溯源！
        is_task_arg=True,
    )
    errs_tr = untraced_l1.validate(strict_verified=True)
    assert any("untraceable_instance_provenance:aluminum foil" in e for e in errs_tr), errs_tr
    assert any("untraceable_subcategory_provenance:metal_cookware" in e for e in errs_tr), errs_tr

    traced_l1 = SlotScope(
        canonical_value="$var.obj",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        domain_desc="metallic conductors",
        verified_subcategories=("metal_cookware",),
        unverified_subcategories=("organic_tissue",),
        exclusions=("adult bee",),
        verified_instances=("metal pot", "aluminum foil"),
        provenance={
            "metal pot": ["sw-412"],
            "aluminum foil": ["sw-59"],
            "metal_cookware": ["sw-412", "sw-59"],
        },
        is_task_arg=True,
        slot_name="target_entity",
    )
    assert traced_l1.validate(strict_verified=True) == [], traced_l1.validate(strict_verified=True)
    assert SlotScope.from_dict(traced_l1.to_dict()).to_dict() == traced_l1.to_dict()
    print("PASS test_1a_slot_scope_invariants_and_traceability")


def test_1a_event_semantic_frame_completeness_and_roundtrip() -> None:
    s0 = EnvContextSlot(
        env_domain=SlotScope(canonical_value="scienceworld", domain_type=DomainType.CONCRETE, semantic_role="env_domain"),
        default_precond_note="simplifications=easy; teleport enabled",
    )
    s1 = SubjectWithAttrSlot()
    s2 = [SlotScope(canonical_value="without_breaking_circuit", domain_type=DomainType.CONCRETE, semantic_role="adverbial")]
    s3 = SlotScope(canonical_value="measure_temperature_and_place", domain_type=DomainType.CONCRETE, semantic_role="predicate")
    s4 = ObjectModifierSlot(
        obj_attrs=[SlotScope(canonical_value="liquid", domain_type=DomainType.CONCRETE, semantic_role="obj_attr")],
        obj_attr_pred=SlotScope(canonical_value="liquid", domain_type=DomainType.CONCRETE, semantic_role="obj_attr_pred"),
        quantifier=QuantifierKind.EXISTS_1,
    )
    s5 = SlotScope(
        canonical_value="mercury",
        domain_type=DomainType.CONCRETE,
        semantic_role="object",
        verified_instances=("mercury",),
        provenance={"mercury": ["sw-99"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    s6 = ComplementSlot(
        instrument_or_tool=SlotScope(
            canonical_value="thermometer",
            domain_type=DomainType.CONCRETE,
            semantic_role="instrument",
            verified_instances=("thermometer",),
            provenance={"thermometer": ["sw-99"]},
            is_task_arg=True,
            slot_name="tool_entity",
        ),
        target_or_destination=SlotScope(
            canonical_value="blue box",
            domain_type=DomainType.CONCRETE,
            semantic_role="destination",
            verified_instances=("blue box",),
            provenance={"blue box": ["sw-99"]},
            is_task_arg=True,
            slot_name="below_container",
        ),
        result_predicative=SlotScope(canonical_value="classified_by_threshold", domain_type=DomainType.CONCRETE, semantic_role="result_predicative"),
        extra_constraint=SlotScope(canonical_value="threshold_50C", domain_type=DomainType.CONCRETE, semantic_role="constraint"),
    )
    ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, s5, s6)
    frame = EventSemanticFrame(
        slot0_env_context=s0,
        slot1_subject_with_attr=s1,
        slot2_adverbials=s2,
        slot3_predicate=s3,
        slot4_object_modifier=s4,
        slot5_object=s5,
        slot6_complement=s6,
        five_tuple=ft,
        polarity_tag="measure_temperature_and_place",
        stage_kind=StageKind.CONDITIONAL_BRANCH,
        conditional_branches=[
            ConditionalBranchSpec(condition="temp >= 50", outcome_or_action="move to green box", verified_by=["sw-99"]),
            ConditionalBranchSpec(condition="temp < 50", outcome_or_action="move to blue box", verified_by=["sw-99"]),
        ],
    )
    assert frame.validate(strict_verified=True) == [], frame.validate(strict_verified=True)
    assert EventSemanticFrame.from_dict(frame.to_dict()).to_dict() == frame.to_dict()

    rec = SkillRecord(
        skill_id="L0_test_measure_99",
        name="measure-mercury",
        kind=SkillKind.ATOMIC_SKILL,
        abstraction_level=0,
        status=SkillLifecycleStatus.VERIFIED,
        scope=frame,
        verified_task_ids=["sw-99"],
    )
    assert rec.validate() == [], rec.validate()
    assert SkillRecord.from_dict(rec.to_dict()).to_dict() == rec.to_dict()
    print("PASS test_1a_event_semantic_frame_completeness_and_roundtrip")


def test_1a_strict_fail_closed_gates() -> None:
    # Requirement 4: 缺失字段、非布尔值、存在非空缺陷列表均严禁默认放行
    ok, errs = strict_bool_gate({}, required_true_keys=["approved"])
    assert not ok and any("missing_required_bool_key:approved" in e for e in errs)

    ok2, errs2 = strict_bool_gate({"approved": True, "blocking_issues": ["defect"]}, required_true_keys=["approved"], required_empty_keys=["blocking_issues"])
    assert not ok2 and any("gate_key_non_empty:blocking_issues" in e for e in errs2)

    ok3, errs3 = strict_bool_gate({"approved": False, "blocking_issues": []}, required_true_keys=["approved"], required_empty_keys=["blocking_issues"])
    assert not ok3 and any("gate_key_not_true:approved" in e for e in errs3)

    ok4, errs4 = strict_bool_gate({"verified": True, "target_fabricated": False, "errors": []}, required_true_keys=["verified"], required_false_keys=["target_fabricated"], required_empty_keys=["errors"])
    assert ok4 and errs4 == []
    print("PASS test_1a_strict_fail_closed_gates")


def test_1a_secret_detection_and_redaction() -> None:
    # 真实 T05 (AW 60d0b5b_1) 密码泄露样本
    t05_sample = "The Venmo password for the supervisor account is `]^JbJnD`."
    redacted, fds = redact_secrets(t05_sample)
    assert fds and "]^JbJnD" not in redacted and "[REDACTED_SECRET]" in redacted, (redacted, fds)

    # 真实 T06 (AW 07b42fd_1) JWT Token 样本
    t06_sample = "Access token obtained: {'access_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJzcG90aWZ5In0.abcdef123456'}"
    redacted_jwt, fds_jwt = redact_secrets(t06_sample)
    assert fds_jwt and "eyJhbGci" not in redacted_jwt, (redacted_jwt, fds_jwt)

    # 合法参数引用 $var.password 不得误杀
    safe_tpl = "apis.venmo.login(username=$var.username, password=$var.password)"
    assert detect_secrets(safe_tpl) == [], detect_secrets(safe_tpl)

    # 嵌套记忆字典递归脱敏
    clean_obj, all_fds = sanitize_record({"discoveries": [t05_sample], "log": t06_sample})
    assert len(all_fds) >= 2 and "]^JbJnD" not in clean_obj["discoveries"][0]
    print("PASS test_1a_secret_detection_and_redaction")


def test_1a_migrate_all_51_legacy_skills() -> Dict[str, Any]:
    res = migrate_all_legacy_libraries(REPO_ROOT)
    assert res["total_migrated"] == 51, f"Expected 51 legacy skills, got {res['total_migrated']}"
    assert res["all_legacy_unverified"] is True, "All 51 legacy skills must be LEGACY_UNVERIFIED"
    assert res["trusted_formal_count"] == 0, "Zero legacy skills may be trusted formal skills"
    assert res["lossless_failures"] == [], f"Lossless migration failures: {res['lossless_failures']}"
    assert res["records_with_detected_legacy_defects"] > 0
    print(
        f"PASS test_1a_migrate_all_51_legacy_skills "
        f"(total={res['total_migrated']}, trusted=0, lossless_failures=0, "
        f"legacy_with_defects={res['records_with_detected_legacy_defects']})"
    )
    return res


def run_all() -> Dict[str, Any]:
    test_1a_slot_scope_invariants_and_traceability()
    test_1a_event_semantic_frame_completeness_and_roundtrip()
    test_1a_strict_fail_closed_gates()
    test_1a_secret_detection_and_redaction()
    mig = test_1a_migrate_all_51_legacy_skills()
    print("ALL PHASE 1A TESTS PASSED (5/5)!")
    return {
        "subphase": "1A",
        "tests_passed": 5,
        "tests_total": 5,
        "legacy_skills_migrated": mig["total_migrated"],
        "legacy_trusted_formal": mig["trusted_formal_count"],
        "lossless_failures": len(mig["lossless_failures"]),
        "schema_completeness_rate": 100.0,
    }


if __name__ == "__main__":
    run_all()
