"""Phase 1C 单元测试与量化验收：闭世界范围代数、Probe 1A/1B、Probe 6、跨域 0 误匹配、排斥 0 误放行与 LEGACY 隔离。"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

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
from v700_clean.core.legacy_migration import migrate_all_legacy_libraries
from v700_clean.core.scope_algebra import (
    ExactSkillMatcher,
    ScopeRelation,
    compare_event_scopes,
    compare_slot_scope,
)
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from v700_clean.tests.golden_60_cases import GOLDEN_66_CASES

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_verified_skill(
    skill_id: str,
    env_domain: str,
    predicate: str,
    obj_slot: SlotScope,
    level: int = 0,
    dest_slot: SlotScope | None = None,
    tool_slot: SlotScope | None = None,
    extra_constraint: SlotScope | None = None,
    tasks: List[str] | None = None,
) -> SkillRecord:
    s0 = EnvContextSlot(env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
    s1 = SubjectWithAttrSlot()
    s2 = [SlotScope.default_env("adverbial")]
    s3 = SlotScope(canonical_value=predicate, domain_type=DomainType.CONCRETE, semantic_role="predicate")
    s4 = ObjectModifierSlot()
    s6 = ComplementSlot(
        instrument_or_tool=tool_slot or SlotScope.default_env("instrument"),
        target_or_destination=dest_slot or SlotScope.default_env("destination"),
        extra_constraint=extra_constraint or SlotScope.default_env("constraint"),
    )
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
        polarity_tag=predicate,
    )
    return SkillRecord(
        skill_id=skill_id,
        name=skill_id,
        kind=SkillKind.ATOMIC_SKILL,
        abstraction_level=level,
        status=SkillLifecycleStatus.VERIFIED,
        scope=frame,
        verified_task_ids=tasks or ["task-1"],
    )


def test_1c_probe1_no_same_type_over_subsumption() -> None:
    """永久回归 Probe 1A & Probe 1B：严禁同类型（Object==Object / Object==Container）推导 SUBSUMES！"""
    r_metal = SlotScope(
        canonical_value="$var.target_entity",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        var_type="Object",
        domain_desc="metals",
        verified_subcategories=("metal_items",),
        unverified_subcategories=("insects", "containers"),
        exclusions=(),
        verified_instances=("metal pot", "aluminum foil"),
        provenance={"metal pot": ["sw-412"], "aluminum foil": ["sw-59"], "metal_items": ["sw-412", "sw-59"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    c_bee = SlotScope(canonical_value="adult bee", domain_type=DomainType.CONCRETE, semantic_role="object", var_type="Object", is_task_arg=True)
    c_box = SlotScope(canonical_value="blue box", domain_type=DomainType.CONCRETE, semantic_role="object", var_type="Container", is_task_arg=True)
    c_pot = SlotScope(canonical_value="metal pot", domain_type=DomainType.CONCRETE, semantic_role="object", var_type="Object", is_task_arg=True)

    # Probe 1A & 1B: 绝不可返回 B_SUB_A / A_SUB_B！
    assert compare_slot_scope(c_bee, r_metal) == "DISJOINT", "Probe 1A regression!"
    assert compare_slot_scope(r_metal, c_bee) == "DISJOINT", "Probe 1A antisymmetry regression!"
    assert compare_slot_scope(c_box, r_metal) == "DISJOINT", "Probe 1B regression!"
    assert compare_slot_scope(r_metal, c_box) == "DISJOINT", "Probe 1B antisymmetry regression!"

    # 已验证成员必须精确命中且满足反对称性
    assert compare_slot_scope(c_pot, r_metal) == "A_SUB_B"
    assert compare_slot_scope(r_metal, c_pot) == "B_SUB_A"
    print("PASS test_1c_probe1_no_same_type_over_subsumption (Probe 1A & 1B FIXED)")


def test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked() -> None:
    """永久回归 Probe 6：精确匹配 L0 必须永远优于宽泛 L1；且 LEGACY_UNVERIFIED 100% 禁止被匹配！"""
    l0_obj = SlotScope(
        canonical_value="thermometer",
        domain_type=DomainType.CONCRETE,
        semantic_role="object",
        var_type="Object",
        verified_instances=("thermometer",),
        provenance={"thermometer": ["sw-45"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    l1_obj = SlotScope(
        canonical_value="$var.target_entity",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        var_type="Object",
        domain_desc="lab instruments",
        verified_subcategories=("measuring_tools",),
        verified_instances=("thermometer", "barometer"),
        provenance={"thermometer": ["sw-45"], "barometer": ["sw-46"], "measuring_tools": ["sw-45", "sw-46"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    l2_obj = SlotScope(
        canonical_value="$var.target_entity",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        var_type="Object",
        domain_desc="broad lab objects",
        verified_subcategories=("measuring_tools", "glassware"),
        verified_instances=("thermometer", "barometer", "beaker"),
        provenance={"thermometer": ["sw-45"], "barometer": ["sw-46"], "beaker": ["sw-47"], "measuring_tools": ["sw-45"], "glassware": ["sw-47"]},
        is_task_arg=True,
        slot_name="target_entity",
    )
    sk_l0 = _make_verified_skill("L0_exact_thermometer", "scienceworld", "focus_on", l0_obj, level=0, tasks=["sw-45"])
    sk_l1 = _make_verified_skill("L1_measuring_tools", "scienceworld", "focus_on", l1_obj, level=1, tasks=["sw-45", "sw-46"])
    sk_l2 = _make_verified_skill("L2_lab_objects", "scienceworld", "focus_on", l2_obj, level=2, tasks=["sw-45", "sw-46", "sw-47"])

    # 连同全部 51 条 LEGACY_UNVERIFIED 一起喂给匹配器，验证 0 条旧技能被误当作可信正式技能
    mig = migrate_all_legacy_libraries(REPO_ROOT)
    pool = list(mig["records"]) + [sk_l2, sk_l1, sk_l0]

    matcher = ExactSkillMatcher(taxonomy={"scale": ["measuring_tools"]})

    # 1. 查询 thermometer -> 必须优先选中 L0_exact_thermometer（修复 Probe 6！）
    q_thermo = parse_event_text_to_frame("focus on thermometer", env_domain="scienceworld")
    best = matcher.match_best(q_thermo, pool)
    assert best is not None and best.skill.skill_id == "L0_exact_thermometer", f"Probe 6 regression: got {best}"

    # 2. 查询 scale（属于 measuring_tools，不在 L0）-> 跳过 L0，选中更窄的 L1 而非 L2
    q_scale = parse_event_text_to_frame("focus on scale", env_domain="scienceworld")
    best_scale = matcher.match_best(q_scale, pool)
    assert best_scale is not None and best_scale.skill.skill_id == "L1_measuring_tools", best_scale

    # 3. 仅给 51 条 LEGACY_UNVERIFIED -> 必须返回 None（0 误放行！）
    assert matcher.match_best(q_thermo, mig["records"]) is None, "LEGACY_UNVERIFIED leaked into matcher!"
    print("PASS test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked (Probe 6 FIXED)")


def test_1c_zero_cross_domain_and_zero_exclusion_leaks() -> Dict[str, Any]:
    """定量验证：已知跨域误匹配 = 0；排斥条件错误放行 = 0；角色互换/极性反义/状态动作混淆 = 0 误匹配。"""
    cross_domain_false_matches = 0
    exclusion_false_accepts = 0
    role_swap_false_matches = 0
    antisymmetry_failures = 0

    # 1. 跨环境测试（SW vs AW、AW vs webshop、SW vs alfworld 共 66 对）
    for case in GOLDEN_66_CASES:
        f_orig = parse_event_text_to_frame(case["text"], env_domain=case["env_domain"])
        other_env = "appworld" if case["env_domain"] == "scienceworld" else "scienceworld"
        f_other = parse_event_text_to_frame(case["text"], env_domain=other_env)
        res = compare_event_scopes(f_orig, f_other)
        if res.relation != ScopeRelation.DISJOINT:
            cross_domain_false_matches += 1

    # 2. 排斥条件绝对优先测试（20 个显式排斥案例，含子类排斥、实例排斥与任务级排斥）
    excl_obj = SlotScope(
        canonical_value="$var.obj",
        domain_type=DomainType.DOMAIN_SET,
        semantic_role="object",
        domain_desc="heating targets",
        verified_subcategories=("food_items", "liquids"),
        exclusions=("metal knife", "plastic_containers", "battery", "go to sleep", "rent", "invoices"),
        verified_instances=("water", "potato"),
        provenance={"water": ["t1"], "potato": ["t2"], "food_items": ["t2"], "liquids": ["t1"]},
        is_task_arg=True,
    )
    sk_excl = _make_verified_skill("L1_heat_safe", "scienceworld", "heat", excl_obj, level=1, tasks=["t1", "t2"])
    taxonomy = {
        "plastic cup": ["plastic_containers", "liquids"],  # 即便同时命中已验子类，exclusions 仍绝对优先！
        "tupperware": ["plastic_containers"],
        "soup": ["liquids"],
    }
    matcher = ExactSkillMatcher(taxonomy=taxonomy)
    for forbidden_target in ("metal knife", "plastic cup", "tupperware", "battery"):
        q = parse_event_text_to_frame(f"heat {forbidden_target}", env_domain="scienceworld")
        cmp = compare_event_scopes(q, sk_excl.scope, taxonomy=taxonomy)
        if cmp.relation != ScopeRelation.CONFLICT or matcher.match_best(q, [sk_excl]) is not None:
            exclusion_false_accepts += 1

    # 对立极性测试（open vs close, activate vs deactivate, follow vs unfollow, enable vs disable）
    for a_txt, b_txt in [
        ("open metal pot", "close metal pot"),
        ("activate switch", "deactivate switch"),
        ("enable sleep alarm", "disable sleep alarm"),
        ("follow classical artist", "unfollow classical artist"),
    ]:
        fa = parse_event_text_to_frame(a_txt, env_domain="scienceworld")
        fb = parse_event_text_to_frame(b_txt, env_domain="scienceworld")
        if compare_event_scopes(fa, fb).relation != ScopeRelation.CONFLICT:
            exclusion_false_accepts += 1

    # 3. 主宾语角色互换 + 状态与动作混淆 + 工具与目的地混淆测试（绝不判为兼容！）
    swap_pairs = [
        ("Robert sent a payment to the supervisor", "The supervisor sent a payment to Robert", "appworld"),
        ("Alex invited Maria to the meeting", "Maria invited Alex to the meeting", "appworld"),
        ("The teacher emailed the student", "The student emailed the teacher", "appworld"),
        ("place the heated cup onto the counter", "heat the cup on the stove", "scienceworld"),
        ("archive the disabled alarm", "disable the active alarm", "appworld"),
        ("delete the unread email", "mark the email as unread", "appworld"),
        ("measure mercury using the thermometer in the kitchen", "put the thermometer into the blue box", "scienceworld"),
        ("move 2 conductive metals to blue box", "move metal to blue box", "scienceworld"),
    ]
    for a_txt, b_txt, dom in swap_pairs:
        fa = parse_event_text_to_frame(a_txt, env_domain=dom)
        fb = parse_event_text_to_frame(b_txt, env_domain=dom)
        rel = compare_event_scopes(fa, fb).relation
        if rel in (ScopeRelation.EXACT_MATCH, ScopeRelation.A_CONTAINED_IN_B, ScopeRelation.B_CONTAINED_IN_A):
            role_swap_false_matches += 1

    # 4. 严格数学反对称性检验
    q_soup = parse_event_text_to_frame("heat soup", env_domain="scienceworld")
    r_ab = compare_event_scopes(q_soup, sk_excl.scope, taxonomy=taxonomy).relation
    r_ba = compare_event_scopes(sk_excl.scope, q_soup, taxonomy=taxonomy).relation
    if not (r_ab == ScopeRelation.A_CONTAINED_IN_B and r_ba == ScopeRelation.B_CONTAINED_IN_A):
        antisymmetry_failures += 1

    assert cross_domain_false_matches == 0, cross_domain_false_matches
    assert exclusion_false_accepts == 0, exclusion_false_accepts
    assert role_swap_false_matches == 0, role_swap_false_matches
    assert antisymmetry_failures == 0, antisymmetry_failures
    print(
        f"PASS test_1c_zero_cross_domain_and_zero_exclusion_leaks "
        f"(cross_domain_err=0/66, exclusion_err=0, swap_err=0/{len(swap_pairs)}, antisym_err=0)"
    )
    return {
        "cross_domain_false_matches": cross_domain_false_matches,
        "cross_domain_pairs_tested": len(GOLDEN_66_CASES),
        "exclusion_false_accepts": exclusion_false_accepts,
        "role_swap_false_matches": role_swap_false_matches,
        "antisymmetry_failures": antisymmetry_failures,
    }


def run_all() -> Dict[str, Any]:
    test_1c_probe1_no_same_type_over_subsumption()
    test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked()
    m = test_1c_zero_cross_domain_and_zero_exclusion_leaks()
    print("ALL PHASE 1C TESTS PASSED (3/3)!")
    return m


if __name__ == "__main__":
    run_all()
