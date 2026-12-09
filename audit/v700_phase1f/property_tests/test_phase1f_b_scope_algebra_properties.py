"""Phase 1F-B: 范围代数（`scope_algebra.py`）大规模属性测试套件（2,000 组随机+对抗属性验证）。

严格遵循科研审查红线：
- 覆盖全部 9 项核心数学与逻辑性质 + 前后置条件/排斥域继承测试（合计 2,000 组确定性种子生成用例）；
- 如果任何性质被反例击穿，**严禁删除测试或放宽判据**，而是完整落盘最小反例供深入数学归因（算法 Bug vs 适用前提限定）。
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import (
    ComplementSlot,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SlotScope,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    norm_token,
)
from v700_clean.core.scope_algebra import (
    ScopeRelation,
    compare_event_scopes,
    compare_slot_scope,
)

# 固定领域无关的受控测试全集与分类本体（用于可复现随机生成）
_UNIVERSE_ITEMS = [
    "item_a", "item_b", "item_c", "item_d", "item_e", "item_f", "item_g", "item_h",
]
_UNIVERSE_SUBCATS = ["cat_alpha", "cat_beta", "cat_gamma"]
_TAXONOMY: Dict[str, List[str]] = {
    "item_a": ["cat_alpha"],
    "item_b": ["cat_alpha"],
    "item_c": ["cat_beta"],
    "item_d": ["cat_beta"],
    "item_e": ["cat_gamma"],
    "item_f": ["cat_gamma"],
    "item_g": ["cat_alpha", "cat_beta"],  # 跨子类边界实体
    "item_h": [],                         # 无子类孤立实体
}
_ENV_DOMAINS = ["scienceworld", "appworld", "alfworld", "webshop"]
_INTERACTION_FLAGS = ["voltage_match", "acid_glass_only", "same_vendor", "utc_aligned"]


def _rand_slot(
    rng: random.Random,
    role: str = "object",
    allow_domain_set: bool = True,
    force_domain_set: bool = False,
) -> SlotScope:
    if force_domain_set or (allow_domain_set and rng.random() < 0.65):
        n_inst = rng.randint(1, 4)
        insts = tuple(sorted(rng.sample(_UNIVERSE_ITEMS, n_inst)))
        n_sub = rng.randint(0, 2)
        v_subs = tuple(sorted(rng.sample(_UNIVERSE_SUBCATS, n_sub)))
        rem_subs = [c for c in _UNIVERSE_SUBCATS if c not in v_subs]
        u_subs = tuple(sorted(rng.sample(rem_subs, rng.randint(0, len(rem_subs))))) if rem_subs else ()
        # 排斥池：不得直接等于 insts 或 v_subs（满足合法 SlotScope 不变式），但**可以**是属于某 v_sub 的具体实体（如 item_a 属于 cat_alpha！）
        cand_excl = [x for x in _UNIVERSE_ITEMS if x not in insts] + [c for c in rem_subs if c not in u_subs]
        excls = tuple(sorted(rng.sample(cand_excl, rng.randint(0, min(2, len(cand_excl)))))) if cand_excl else ()
        prov = {x: [f"t_{x}"] for x in insts + v_subs}
        return SlotScope(
            canonical_value=f"$var.{role}",
            domain_type=DomainType.DOMAIN_SET,
            semantic_role=role,
            var_type="Object",
            domain_desc=f"set_{len(insts)}_{len(v_subs)}",
            verified_subcategories=v_subs,
            unverified_subcategories=u_subs,
            exclusions=excls,
            verified_instances=insts,
            provenance=prov,
            is_task_arg=True,
            slot_name=role,
        )
    else:
        val = rng.choice(_UNIVERSE_ITEMS)
        cand_excl = [x for x in _UNIVERSE_ITEMS if x != val]
        excls = tuple(sorted(rng.sample(cand_excl, rng.randint(0, 1)))) if rng.random() < 0.25 else ()
        return SlotScope(
            canonical_value=val,
            domain_type=DomainType.CONCRETE,
            semantic_role=role,
            var_type="Object",
            exclusions=excls,
            verified_instances=(val,),
            provenance={val: [f"t_{val}"]},
            is_task_arg=True,
            slot_name=role,
        )


def _mk_frame(
    env: str,
    pred: str,
    obj_slot: SlotScope,
    subj: str = "agent",
    tool_slot: Optional[SlotScope] = None,
    dest_slot: Optional[SlotScope] = None,
    pre_I: str = "",
    post_O: str = "",
    interaction_constraints: Sequence[str] = (),
) -> EventSemanticFrame:
    s0 = EnvContextSlot(env_domain=SlotScope(canonical_value=env, domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
    s1 = SubjectWithAttrSlot(
        subject=SlotScope.default_agent()
        if subj == "agent"
        else SlotScope(canonical_value=subj, domain_type=DomainType.CONCRETE, semantic_role="subject")
    )
    s2 = [SlotScope.default_env("adverbial")]
    s3 = SlotScope(canonical_value=pred, domain_type=DomainType.CONCRETE, semantic_role="predicate")
    s4 = ObjectModifierSlot()
    s6 = ComplementSlot(
        instrument_or_tool=tool_slot or SlotScope.default_env("instrument"),
        target_or_destination=dest_slot or SlotScope.default_env("destination"),
    )
    ft = compile_five_tuple_from_slots(
        s0, s1, s2, s3, s4, obj_slot, s6,
        precondition_I=pre_I,
        postcondition_O=post_O,
        interaction_constraints=interaction_constraints,
    )
    return EventSemanticFrame(
        slot0_env_context=s0,
        slot1_subject_with_attr=s1,
        slot2_adverbials=s2,
        slot3_predicate=s3,
        slot4_object_modifier=s4,
        slot5_object=obj_slot,
        slot6_complement=s6,
        five_tuple=ft,
        polarity_tag=pred,
        interaction_constraints=list(interaction_constraints),
    )


def _is_le(rel: ScopeRelation) -> bool:
    return rel in (ScopeRelation.EXACT_MATCH, ScopeRelation.A_CONTAINED_IN_B)


def run_property_suite(seed: int = 20261209) -> Dict[str, Any]:
    rng = random.Random(seed)
    results: Dict[str, Dict[str, Any]] = {}
    all_counterexamples: List[Dict[str, Any]] = []

    def _record(prop_name: str, total: int, fails: List[Dict[str, Any]]) -> None:
        results[prop_name] = {
            "total_cases": total,
            "passed": total - len(fails),
            "failed": len(fails),
            "pass_rate": round((total - len(fails)) / max(1, total) * 100.0, 2),
            "sample_counterexamples": fails[:5],
        }
        for fx in fails[:10]:
            all_counterexamples.append({"property": prop_name, **fx})

    # ------------------------------------------------------------------
    # P1: Reflexivity (200 cases)
    # ------------------------------------------------------------------
    p1_fails: List[Dict[str, Any]] = []
    for i in range(200):
        sl = _rand_slot(rng, role="object")
        fr = _mk_frame("scienceworld", "move", sl)
        r = compare_event_scopes(fr, fr, taxonomy=_TAXONOMY)
        if r.relation != ScopeRelation.EXACT_MATCH:
            p1_fails.append({"case": i, "slot": sl.to_dict(), "got": r.to_dict(), "expected": "EXACT_MATCH"})
    _record("P1_reflexivity", 200, p1_fails)

    # ------------------------------------------------------------------
    # P2: Antisymmetry & Symmetry (300 cases)
    # ------------------------------------------------------------------
    p2_fails: List[Dict[str, Any]] = []
    dual_map = {
        ScopeRelation.EXACT_MATCH: ScopeRelation.EXACT_MATCH,
        ScopeRelation.A_CONTAINED_IN_B: ScopeRelation.B_CONTAINED_IN_A,
        ScopeRelation.B_CONTAINED_IN_A: ScopeRelation.A_CONTAINED_IN_B,
        ScopeRelation.CONFLICT: ScopeRelation.CONFLICT,
        ScopeRelation.DISJOINT: ScopeRelation.DISJOINT,
    }
    for i in range(300):
        fa = _mk_frame("scienceworld", "heat", _rand_slot(rng, role="object"), dest_slot=_rand_slot(rng, role="destination"))
        fb = _mk_frame("scienceworld", "heat", _rand_slot(rng, role="object"), dest_slot=_rand_slot(rng, role="destination"))
        rab = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
        rba = compare_event_scopes(fb, fa, taxonomy=_TAXONOMY)
        if dual_map[rab.relation] != rba.relation:
            p2_fails.append({
                "case": i,
                "A": fa.slot5_object.to_dict(),
                "B": fb.slot5_object.to_dict(),
                "A_dest": fa.slot6_complement.target_or_destination.to_dict(),
                "B_dest": fb.slot6_complement.target_or_destination.to_dict(),
                "rel_AB": rab.relation.value,
                "rel_BA": rba.relation.value,
                "expected_BA": dual_map[rab.relation].value,
            })
    _record("P2_antisymmetry_and_symmetry", 300, p2_fails)

    # ------------------------------------------------------------------
    # P3: Transitivity (400 cases, 含对抗排斥域与子类叠加)
    # ------------------------------------------------------------------
    p3_fails: List[Dict[str, Any]] = []
    p3_applicable_chains = 0
    for i in range(400):
        # 50% 纯随机三元组 + 50% 偏置构造更容易满足 A<=B<=C 的嵌套三元组（含随机排斥与子类）
        if i < 200:
            sa, sb, sc = _rand_slot(rng), _rand_slot(rng), _rand_slot(rng)
        else:
            # 构造嵌套实例/子类并注入不同排斥，专门检验双范围包含传递性
            base_inst = tuple(sorted(rng.sample(_UNIVERSE_ITEMS, rng.randint(1, 2))))
            mid_inst = tuple(sorted(set(base_inst) | set(rng.sample(_UNIVERSE_ITEMS, rng.randint(0, 2)))))
            top_inst = tuple(sorted(set(mid_inst) | set(rng.sample(_UNIVERSE_ITEMS, rng.randint(0, 2)))))
            base_sub = tuple(sorted(rng.sample(_UNIVERSE_SUBCATS, rng.randint(0, 1))))
            mid_sub = tuple(sorted(set(base_sub) | set(rng.sample(_UNIVERSE_SUBCATS, rng.randint(0, 1)))))
            top_sub = tuple(sorted(set(mid_sub) | set(rng.sample(_UNIVERSE_SUBCATS, rng.randint(0, 1)))))

            def _mk_ds(insts, subs):
                cand_e = [x for x in _UNIVERSE_ITEMS if x not in insts]
                ex = tuple(sorted(rng.sample(cand_e, rng.randint(0, 2)))) if cand_e else ()
                return SlotScope(
                    canonical_value="$var.object",
                    domain_type=DomainType.DOMAIN_SET,
                    semantic_role="object",
                    domain_desc="gen",
                    verified_instances=insts,
                    verified_subcategories=subs,
                    exclusions=ex,
                    provenance={k: ["t"] for k in insts + subs},
                    is_task_arg=True,
                )

            sa = _mk_ds(base_inst, base_sub)
            sb = _mk_ds(mid_inst, mid_sub)
            sc = _mk_ds(top_inst, top_sub)

        fa = _mk_frame("scienceworld", "heat", sa)
        fb = _mk_frame("scienceworld", "heat", sb)
        fc = _mk_frame("scienceworld", "heat", sc)
        rab = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
        rbc = compare_event_scopes(fb, fc, taxonomy=_TAXONOMY)
        if _is_le(rab.relation) and _is_le(rbc.relation):
            p3_applicable_chains += 1
            rac = compare_event_scopes(fa, fc, taxonomy=_TAXONOMY)
            if not _is_le(rac.relation):
                p3_fails.append({
                    "case": i,
                    "A": sa.to_dict(),
                    "B": sb.to_dict(),
                    "C": sc.to_dict(),
                    "rel_AB": rab.relation.value,
                    "rel_BC": rbc.relation.value,
                    "rel_AC": rac.relation.value,
                    "evidence_AC": rac.evidence,
                })
    _record("P3_transitivity", 400, p3_fails)
    results["P3_transitivity"]["applicable_chains_checked"] = p3_applicable_chains

    # ------------------------------------------------------------------
    # P4: Direction Consistency / Semantic Set-Inclusion Soundness (200 cases)
    #     若 A <= B 且具体成员 x <= A，则 x 必须满足 x <= B（绝不可被 B 排斥或拒绝！）
    # ------------------------------------------------------------------
    p4_fails: List[Dict[str, Any]] = []
    p4_checked_sub_pairs = 0
    for i in range(200):
        # 刻意构造包含子类与排斥项的双范围对，检验语义成员集合是否真包含
        sub_a = tuple(sorted(rng.sample(_UNIVERSE_SUBCATS, rng.randint(1, 2))))
        sub_b = tuple(sorted(set(sub_a) | set(rng.sample(_UNIVERSE_SUBCATS, rng.randint(0, 1)))))
        inst_a = tuple(sorted(rng.sample(_UNIVERSE_ITEMS, rng.randint(1, 2))))
        inst_b = tuple(sorted(set(inst_a) | set(rng.sample(_UNIVERSE_ITEMS, rng.randint(0, 2)))))
        cand_ea = [x for x in _UNIVERSE_ITEMS if x not in inst_a]
        cand_eb = [x for x in _UNIVERSE_ITEMS if x not in inst_b]
        sa = SlotScope(
            canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
            domain_desc="A", verified_instances=inst_a, verified_subcategories=sub_a,
            exclusions=tuple(sorted(rng.sample(cand_ea, rng.randint(0, 1)))),
            provenance={k: ["t"] for k in inst_a + sub_a}, is_task_arg=True,
        )
        sb = SlotScope(
            canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
            domain_desc="B", verified_instances=inst_b, verified_subcategories=sub_b,
            exclusions=tuple(sorted(rng.sample(cand_eb, rng.randint(0, 2)))),
            provenance={k: ["t"] for k in inst_b + sub_b}, is_task_arg=True,
        )
        fa, fb = _mk_frame("scienceworld", "heat", sa), _mk_frame("scienceworld", "heat", sb)
        rab = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
        if _is_le(rab.relation):
            p4_checked_sub_pairs += 1
            for item in _UNIVERSE_ITEMS:
                sx = SlotScope(canonical_value=item, domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True)
                fx = _mk_frame("scienceworld", "heat", sx)
                rxa = compare_event_scopes(fx, fa, taxonomy=_TAXONOMY)
                if _is_le(rxa.relation):
                    rxb = compare_event_scopes(fx, fb, taxonomy=_TAXONOMY)
                    if not _is_le(rxb.relation):
                        p4_fails.append({
                            "case": i,
                            "member_x": item,
                            "member_tax": _TAXONOMY[item],
                            "A": sa.to_dict(),
                            "B": sb.to_dict(),
                            "rel_AB": rab.relation.value,
                            "rel_xA": rxa.relation.value,
                            "rel_xB": rxb.relation.value,
                        })
                        break
    _record("P4_direction_and_semantic_inclusion_soundness", 200, p4_fails)
    results["P4_direction_and_semantic_inclusion_soundness"]["subsumption_pairs_checked"] = p4_checked_sub_pairs

    # ------------------------------------------------------------------
    # P5: Exclusion Priority (200 cases)
    # ------------------------------------------------------------------
    p5_fails: List[Dict[str, Any]] = []
    for i in range(200):
        # 选一个 item，将其加入 B.exclusions，即使其所属子类在 B.verified_subcategories 中！
        excl_item = rng.choice(["item_a", "item_b", "item_c", "item_d", "item_e", "item_f", "item_g"])
        item_cats = _TAXONOMY[excl_item]
        other_insts = [x for x in _UNIVERSE_ITEMS if x != excl_item]
        sb = SlotScope(
            canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
            domain_desc="B", verified_instances=tuple(rng.sample(other_insts, 2)),
            verified_subcategories=tuple(item_cats),
            exclusions=(excl_item,),
            provenance={k: ["t"] for k in other_insts[:2] + item_cats}, is_task_arg=True,
        )
        sa = SlotScope(canonical_value=excl_item, domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True)
        res = compare_event_scopes(_mk_frame("scienceworld", "move", sa), _mk_frame("scienceworld", "move", sb), taxonomy=_TAXONOMY)
        if res.relation != ScopeRelation.CONFLICT:
            p5_fails.append({"case": i, "excl_item": excl_item, "got": res.to_dict(), "expected": "CONFLICT"})
    _record("P5_exclusion_priority", 200, p5_fails)

    # ------------------------------------------------------------------
    # P6: Unverified Member Rejection (200 cases)
    # ------------------------------------------------------------------
    p6_fails: List[Dict[str, Any]] = []
    for i in range(200):
        v_insts = ("item_a", "item_b")
        sb = SlotScope(
            canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
            var_type="Object", domain_desc="alpha_only",
            verified_instances=v_insts, verified_subcategories=("cat_alpha",),
            unverified_subcategories=("cat_beta", "cat_gamma"),
            provenance={"item_a": ["t1"], "item_b": ["t2"], "cat_alpha": ["t1", "t2"]}, is_task_arg=True,
        )
        unverified_item = rng.choice(["item_c", "item_d", "item_e", "item_f", "item_h"])
        sa = SlotScope(canonical_value=unverified_item, domain_type=DomainType.CONCRETE, semantic_role="object", var_type="Object", is_task_arg=True)
        res = compare_event_scopes(_mk_frame("scienceworld", "move", sa), _mk_frame("scienceworld", "move", sb), taxonomy=_TAXONOMY)
        if _is_le(res.relation):
            p6_fails.append({"case": i, "unverified_item": unverified_item, "got": res.to_dict(), "expected": "DISJOINT"})
    _record("P6_unverified_member_rejection", 200, p6_fails)

    # ------------------------------------------------------------------
    # P7: Variable Role Preservation (150 cases: subject<->object, tool<->dest)
    # ------------------------------------------------------------------
    p7_fails: List[Dict[str, Any]] = []
    for i in range(150):
        x, y = rng.sample(_UNIVERSE_ITEMS, 2)
        if i % 2 == 0:
            # subject <-> object 互换
            fa = _mk_frame("appworld", "send", SlotScope(canonical_value=y, domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True), subj=x)
            fb = _mk_frame("appworld", "send", SlotScope(canonical_value=x, domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True), subj=y)
        else:
            # tool <-> destination 互换
            fa = _mk_frame(
                "scienceworld", "measure",
                SlotScope(canonical_value="item_h", domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True),
                tool_slot=SlotScope(canonical_value=x, domain_type=DomainType.CONCRETE, semantic_role="instrument", is_task_arg=True),
                dest_slot=SlotScope(canonical_value=y, domain_type=DomainType.CONCRETE, semantic_role="destination", is_task_arg=True),
            )
            fb = _mk_frame(
                "scienceworld", "measure",
                SlotScope(canonical_value="item_h", domain_type=DomainType.CONCRETE, semantic_role="object", is_task_arg=True),
                tool_slot=SlotScope(canonical_value=y, domain_type=DomainType.CONCRETE, semantic_role="instrument", is_task_arg=True),
                dest_slot=SlotScope(canonical_value=x, domain_type=DomainType.CONCRETE, semantic_role="destination", is_task_arg=True),
            )
        r = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
        if r.relation in (ScopeRelation.EXACT_MATCH, ScopeRelation.A_CONTAINED_IN_B, ScopeRelation.B_CONTAINED_IN_A):
            p7_fails.append({"case": i, "x": x, "y": y, "got": r.to_dict()})
    _record("P7_variable_role_preservation", 150, p7_fails)

    # ------------------------------------------------------------------
    # P8: Env Domain Isolation (150 cases)
    # ------------------------------------------------------------------
    p8_fails: List[Dict[str, Any]] = []
    for i in range(150):
        e1, e2 = rng.sample(_ENV_DOMAINS, 2)
        sl = _rand_slot(rng)
        r = compare_event_scopes(_mk_frame(e1, "move", sl), _mk_frame(e2, "move", sl), taxonomy=_TAXONOMY)
        if r.relation != ScopeRelation.DISJOINT:
            p8_fails.append({"case": i, "e1": e1, "e2": e2, "got": r.to_dict(), "expected": "DISJOINT"})
    _record("P8_env_domain_isolation", 150, p8_fails)

    # ------------------------------------------------------------------
    # P9: Multi-Variable Interaction Constraints & Pre/Post Entailment (200 cases)
    #     100 组：交互约束冲突 (forbid:X vs X) + 缺失交互约束（B 要求交互约束但 A 不满足）
    #     100 组：前置条件/后置条件逻辑冲突（如 A 要求 pre="container_closed" 而 B 仅支持 pre="container_open"）
    # ------------------------------------------------------------------
    p9_fails: List[Dict[str, Any]] = []
    for i in range(200):
        sl = SlotScope(canonical_value="item_a", domain_type=DomainType.CONCRETE, semantic_role="object", verified_instances=("item_a",), provenance={"item_a": ["t1"]}, is_task_arg=True)
        flag = rng.choice(_INTERACTION_FLAGS)
        if i < 60:
            # 显式矛盾交互约束
            fa = _mk_frame("scienceworld", "connect", sl, interaction_constraints=[f"forbid:{flag}"])
            fb = _mk_frame("scienceworld", "connect", sl, interaction_constraints=[flag])
            r = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
            if r.relation != ScopeRelation.CONFLICT:
                p9_fails.append({"case": i, "sub": "contradictory_interaction", "flag": flag, "got": r.to_dict(), "expected": "CONFLICT"})
        elif i < 130:
            # B 要求额外交互约束 flag，而 A 未声明满足 flag（A 不得被判为无条件满足 B！）
            fa = _mk_frame("scienceworld", "connect", sl, interaction_constraints=[])
            fb = _mk_frame("scienceworld", "connect", sl, interaction_constraints=[flag])
            r = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
            if _is_le(r.relation):
                p9_fails.append({"case": i, "sub": "missing_required_interaction_constraint", "flag": flag, "got": r.to_dict(), "expected": "DISJOINT_OR_CONFLICT"})
        else:
            # 前置条件/后置条件不相容：A 的前置状态与 B 的前置契约冲突，不得被判为 EXACT_MATCH / A_CONTAINED_IN_B！
            fa = _mk_frame("scienceworld", "move", sl, pre_I="container_locked=true; room=kitchen", post_O="item_in_box=true")
            fb = _mk_frame("scienceworld", "move", sl, pre_I="container_locked=false; room=kitchen", post_O="item_in_box=true")
            r = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
            if _is_le(r.relation):
                p9_fails.append({"case": i, "sub": "precondition_conflict", "pre_A": fa.five_tuple.I, "pre_B": fb.five_tuple.I, "got": r.to_dict(), "expected": "DISJOINT_OR_CONFLICT"})
    _record("P9_interaction_and_pre_post_constraints", 200, p9_fails)

    # ------------------------------------------------------------------
    # P10: 多标签桥接排斥继承 + 后置条件冲突 + 联合多维传递性压力测试 (400 cases)
    # ------------------------------------------------------------------
    p10_fails: List[Dict[str, Any]] = []
    for i in range(400):
        if i < 100:
            # 桥接实体 item_g ∈ [cat_alpha, cat_beta]：A 含 cat_alpha 且不排斥 cat_beta，B 含 cat_alpha 但排斥 cat_beta -> A 不可包含于 B！
            sa = SlotScope(
                canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
                domain_desc="alpha", verified_instances=("item_a", "item_b"), verified_subcategories=("cat_alpha",),
                exclusions=(), provenance={"item_a": ["t1"], "item_b": ["t2"], "cat_alpha": ["t1"]}, is_task_arg=True,
            )
            sb = SlotScope(
                canonical_value="$var.object", domain_type=DomainType.DOMAIN_SET, semantic_role="object",
                domain_desc="alpha_no_beta", verified_instances=("item_a", "item_b"), verified_subcategories=("cat_alpha",),
                exclusions=("cat_beta",), provenance={"item_a": ["t1"], "item_b": ["t2"], "cat_alpha": ["t1"]}, is_task_arg=True,
            )
            r = compare_event_scopes(_mk_frame("scienceworld", "move", sa), _mk_frame("scienceworld", "move", sb), taxonomy=_TAXONOMY)
            if _is_le(r.relation):
                p10_fails.append({"case": i, "sub": "bridge_subcategory_exclusion_leak", "got": r.to_dict()})
        elif i < 200:
            # 后置条件显式冲突
            sl = SlotScope(canonical_value="item_a", domain_type=DomainType.CONCRETE, semantic_role="object", verified_instances=("item_a",), provenance={"item_a": ["t1"]}, is_task_arg=True)
            fa = _mk_frame("scienceworld", "move", sl, post_O="item_in_box=true; door_open=false")
            fb = _mk_frame("scienceworld", "move", sl, post_O="item_in_box=false; door_open=false")
            r = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
            if r.relation != ScopeRelation.CONFLICT:
                p10_fails.append({"case": i, "sub": "postcondition_conflict", "got": r.to_dict(), "expected": "CONFLICT"})
        else:
            # 联合多维传递性：同时随机生成 slot5.object + slot6.dest + interaction_constraints + five_tuple.I
            def _rand_joint_frame():
                obj = _rand_slot(rng, role="object", force_domain_set=True)
                dest = _rand_slot(rng, role="destination", force_domain_set=True)
                ics = rng.sample(_INTERACTION_FLAGS, rng.randint(0, 2))
                pre_k = rng.sample(["door_open=true", "power_on=true", "logged_in=true"], rng.randint(0, 2))
                return _mk_frame("scienceworld", "move", obj, dest_slot=dest, pre_I="; ".join(pre_k), interaction_constraints=ics)

            fa, fb, fc = _rand_joint_frame(), _rand_joint_frame(), _rand_joint_frame()
            rab = compare_event_scopes(fa, fb, taxonomy=_TAXONOMY)
            rbc = compare_event_scopes(fb, fc, taxonomy=_TAXONOMY)
            if _is_le(rab.relation) and _is_le(rbc.relation):
                rac = compare_event_scopes(fa, fc, taxonomy=_TAXONOMY)
                if not _is_le(rac.relation):
                    p10_fails.append({
                        "case": i, "sub": "joint_multidim_transitivity",
                        "rel_AB": rab.relation.value, "rel_BC": rbc.relation.value, "rel_AC": rac.relation.value,
                    })
    _record("P10_bridge_postcond_and_joint_transitivity", 400, p10_fails)

    total_cases = sum(v["total_cases"] for v in results.values())
    total_passed = sum(v["passed"] for v in results.values())
    total_failed = sum(v["failed"] for v in results.values())
    return {
        "seed": seed,
        "total_property_cases": total_cases,
        "total_passed": total_passed,
        "total_failed": total_failed,
        "overall_pass_rate": round(total_passed / max(1, total_cases) * 100.0, 2),
        "properties": results,
        "counterexamples": all_counterexamples,
    }


def main() -> None:
    res = run_property_suite()
    print(f"PHASE 1F-B PROPERTY SUITE: {res['total_passed']}/{res['total_property_cases']} ({res['overall_pass_rate']}%) | failed={res['total_failed']}")
    for k, v in res["properties"].items():
        extra = ""
        if "applicable_chains_checked" in v:
            extra = f" (chains={v['applicable_chains_checked']})"
        elif "subsumption_pairs_checked" in v:
            extra = f" (sub_pairs={v['subsumption_pairs_checked']})"
        print(f"  {k:46s} | {v['passed']:4d}/{v['total_cases']:<4d} ({v['pass_rate']:6.2f}%) | fails={v['failed']}{extra}")


if __name__ == "__main__":
    main()
