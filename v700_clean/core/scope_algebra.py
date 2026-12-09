"""Phase 1C: 闭世界范围代数（Algo 2）与自底向上精确技能匹配器（Algo 3 核心）。

权威方法依据：
- `method_originals/03_paper1_method12_pseudocode_v8_20261126.md [L270-L370]`：
  - Gate 0: `S0_env_context` 环境域 0-LLM 跨域硬隔离 (`DISJOINT`)；
  - Gate 1: 核心谓词极性与操作族门控（反义极性 -> `CONFLICT`，无关操作 -> `DISJOINT`）；
  - Gate 2: `exclusions` 排斥域与硬约束一票否决（严格优先于 `verified_instances` 与 `verified_subcategories`）；
  - Gate 3: 逐槽闭世界集合比较（**严禁以同类型 `var_type` 推导范围包含**，彻底根治 Probe 1A/1B）；
  - Gate 4: 笛卡尔积合取映射，数学保证反对称性；
  - Algo 3 检索排序：**低抽象精确优先（L0 精确 -> L1 最小覆盖 -> L2 最小覆盖）**，彻底根治 Probe 6，并 100% 拦截 `LEGACY_UNVERIFIED`。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import (
    IMMUTABLE_ANCHOR_SLOTS,
    DomainType,
    EventSemanticFrame,
    SkillLifecycleStatus,
    SkillRecord,
    SlotScope,
    norm_token,
)


class ScopeRelation(str, Enum):
    EXACT_MATCH = "EXACT_MATCH"
    A_CONTAINED_IN_B = "A_CONTAINED_IN_B"  # B 严格包含 A（B subsumes A）
    B_CONTAINED_IN_A = "B_CONTAINED_IN_A"  # A 严格包含 B（A subsumes B）
    CONFLICT = "CONFLICT"                  # 极性对立、排斥域冲突或硬约束冲突
    DISJOINT = "DISJOINT"                  # 跨域、无关谓词、未验证成员或部分交叉


# 通用对称反义动作谓词对（领域无关的动作极性保护）
_OPPOSITE_PREDICATE_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("open", "close"),
    ("activate", "deactivate"),
    ("enable", "disable"),
    ("connect", "disconnect"),
    ("follow", "unfollow"),
    ("like", "unlike"),
    ("heat", "cool"),
    ("boil", "freeze"),
    ("approve", "reject"),
    ("buy", "sell"),
    ("borrow", "lend"),
    ("add", "remove"),
    ("create", "delete"),
    ("pay", "refund"),
    ("send", "request"),
    ("lock", "unlock"),
    ("mute", "unmute"),
)

_OPPOSITE_PREDICATE_SET: frozenset[Tuple[str, str]] = frozenset(
    pair for a, b in _OPPOSITE_PREDICATE_PAIRS for pair in ((a, b), (b, a))
)


@dataclass
class ScopeCompareResult:
    relation: ScopeRelation
    slot_diffs: Dict[str, str]
    single_gap_slot: Optional[str] = None
    domain_tightness: int = 99
    evidence: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "relation": self.relation.value,
            "slot_diffs": dict(self.slot_diffs),
            "single_gap_slot": self.single_gap_slot,
            "domain_tightness": self.domain_tightness,
            "evidence": self.evidence,
        }


def _instance_subcategories(val_norm: str, taxonomy: Optional[Dict[str, Sequence[str]]]) -> Set[str]:
    """查询显式验证本体映射表（仅用于已实证子类归属，严禁凭泛化大类 `Object==Object` 越权推导）。"""
    if not taxonomy:
        return set()
    raw = taxonomy.get(val_norm)
    if raw is None:
        for k, v in taxonomy.items():
            if norm_token(k) == val_norm:
                raw = v
                break
    return {norm_token(x) for x in (raw or ()) if norm_token(x)}


def _is_excluded_by_slot(val_norm: str, target_slot: SlotScope, taxonomy: Optional[Dict[str, Sequence[str]]]) -> bool:
    """排斥条件绝对优先判定：若值本身或其所属子类命中 `exclusions`，必判排斥。"""
    excl = target_slot.normalized_exclusions()
    if not excl:
        return False
    if val_norm in excl:
        return True
    subcats = _instance_subcategories(val_norm, taxonomy)
    if subcats & excl:
        return True
    return False


def _closed_world_member_check(
    concrete_val: str,
    domain_slot: SlotScope,
    taxonomy: Optional[Dict[str, Sequence[str]]] = None,
) -> str:
    """严格闭世界单值成员判定（返回 `'CONFLICT' | 'MEMBER' | 'NOT_MEMBER'`）。

    铁律（Requirement 2 & 8）：
    1. 命中 `exclusions` -> `'CONFLICT'`（绝对优先！）；
    2. 命中 `unverified_subcategories` -> `'NOT_MEMBER'`（未验子类绝不放行！）；
    3. 命中 `verified_instances` -> `'MEMBER'`（O(1) 确定性命中）；
    4. 显式子类归属命中 `verified_subcategories` -> `'MEMBER'`；
    5. 其余一切情况（即使 `var_type` 相同！）一律返回 `'NOT_MEMBER'`！
    """
    vn = norm_token(concrete_val)
    if not vn:
        return "NOT_MEMBER"

    if _is_excluded_by_slot(vn, domain_slot, taxonomy):
        return "CONFLICT"

    subcats = _instance_subcategories(vn, taxonomy)
    unver_sub = domain_slot.normalized_unverified_subcategories()
    if vn in unver_sub or (subcats & unver_sub):
        return "NOT_MEMBER"

    if vn in domain_slot.normalized_verified_instances():
        return "MEMBER"

    ver_sub = domain_slot.normalized_verified_subcategories()
    if ver_sub and (vn in ver_sub or (subcats & ver_sub)):
        return "MEMBER"

    # 闭世界默认拒绝：严禁凭 var_type 相同推导 SUBSUMES！
    return "NOT_MEMBER"


def _exclusion_disjoint_from_domain(
    excl_tok: str,
    slot: SlotScope,
    taxonomy: Optional[Dict[str, Sequence[str]]],
) -> bool:
    """判定排斥项 `excl_tok`（可为具体实例或子类名）是否确定与 `slot` 的语义外延严格不相交。

    数学不变式（保障双范围包含的语义集合包含可靠性与排斥继承）：
    1. 若 `excl_tok` 已在 `slot.exclusions` 中，则双方同步排斥 -> True；
    2. 若 `excl_tok` 命中 `slot.verified_instances` 或 `slot.verified_subcategories`，则必相交 -> False；
    3. 若 `slot` 的任一 `verified_instances` 在 `taxonomy` 中属于子类 `excl_tok`，则必相交 -> False；
    4. 若 `slot.verified_subcategories` 非空：
       - 若无 `taxonomy` 可查，闭世界保守返回 False（须显式继承到 `slot.exclusions`）；
       - 若 `excl_tok` 是具体实例：若其在 `taxonomy` 中未知，或所属子类与 `slot.verified_subcategories` 有交，返回 False；
       - 若 `excl_tok` 是子类：若 `taxonomy` 中存在任何同时归属 `excl_tok` 与 `slot.verified_subcategories` 且未被 `slot.exclusions` 排除的跨子类桥接实例，返回 False；
    5. 其余情形可证明不相交 -> True。
    """
    en = norm_token(excl_tok)
    if not en:
        return True
    s_excl = slot.normalized_exclusions()
    if en in s_excl:
        return True
    s_inst = slot.normalized_verified_instances()
    s_sub = slot.normalized_verified_subcategories()
    if en in s_inst or en in s_sub:
        return False

    # 检查 slot 的已验证实例是否属于排斥子类 en
    for inst in s_inst:
        if en in _instance_subcategories(inst, taxonomy):
            return False

    if not s_sub:
        return True

    if not taxonomy:
        return False

    norm_tax: Dict[str, Set[str]] = {norm_token(k): {norm_token(c) for c in (v or ()) if norm_token(c)} for k, v in taxonomy.items()}
    all_tax_cats: Set[str] = set().union(*norm_tax.values()) if norm_tax else set()

    # 情形 A: en 是 taxonomy 中的已知实体实例
    if en in norm_tax:
        return len(norm_tax[en] & s_sub) == 0

    # 情形 B: en 是 taxonomy 中的已知子类（检查是否存在同时落入 en 与 s_sub 的未排斥桥接实体）
    if en in all_tax_cats:
        for item_k, item_cats in norm_tax.items():
            if item_k in s_excl:
                continue
            if en in item_cats and (item_cats & s_sub):
                return False
        return True

    # 情形 C: en 既不在 taxonomy 实体表也不在子类表 -> 未知其是否落入 s_sub，闭世界保守拒绝！
    return False


def _extract_explicit_kv_propositions(expr: str) -> Dict[str, str]:
    """从前置/后置条件字符串中提取可判定的显式 `key=value` 原子逻辑命题（忽略自动生成的默认占位串）。"""
    out: Dict[str, str] = {}
    s = str(expr or "").strip()
    if not s:
        return out
    for part in s.split(";"):
        p = part.strip()
        if not p or "=" not in p:
            continue
        k, v = p.split("=", 1)
        kn = norm_token(k)
        vn = norm_token(v)
        # 忽略由 compile_five_tuple_from_slots 自动生成的纯元数据前缀（如 precond=default_in_env）
        if kn in ("precond", "env", "patient", "dest", "tool") or not kn or not vn:
            continue
        out[kn] = vn
    return out


def _compare_prop_requirements(props_a: Dict[str, str], props_b: Dict[str, str]) -> str:
    """比较两组可判定 `key=value` 命题集：同键异值 -> CONFLICT；否则按集合包含给出 EQ / A_SUB_B / B_SUB_A / DISJOINT。

    语义说明：对于前置条件/交互约束，`A` 满足 `B` 的全部前提要求即 `props_b ⊆ props_a`（A_SUB_B）。
    """
    if not props_a and not props_b:
        return "EQ"
    for k in set(props_a.keys()) & set(props_b.keys()):
        if props_a[k] != props_b[k]:
            return "CONFLICT"
    items_a = set(props_a.items())
    items_b = set(props_b.items())
    if items_a == items_b:
        return "EQ"
    if items_b.issubset(items_a):
        return "A_SUB_B"
    if items_a.issubset(items_b):
        return "B_SUB_A"
    return "DISJOINT"


def _compare_interaction_constraints(ic_a_raw: Sequence[str], ic_b_raw: Sequence[str]) -> str:
    """比较两组多变量交互约束：检测 `forbid:X` vs `X` 冲突，并按所需约束覆盖度返回 EQ / A_SUB_B / B_SUB_A / DISJOINT。"""
    ic_a = {norm_token(x) for x in (ic_a_raw or ()) if norm_token(x)}
    ic_b = {norm_token(x) for x in (ic_b_raw or ()) if norm_token(x)}
    if not ic_a and not ic_b:
        return "EQ"
    for ca in ic_a:
        if ca.startswith("forbid:") and ca[7:].strip() in ic_b:
            return "CONFLICT"
    for cb in ic_b:
        if cb.startswith("forbid:") and cb[7:].strip() in ic_a:
            return "CONFLICT"
    if ic_a == ic_b:
        return "EQ"
    # A 满足 B 的全部交互约束（ic_b ⊂ ic_a）-> A 可安全调用 B (A_SUB_B)；反之 B_SUB_A
    if ic_b.issubset(ic_a):
        return "A_SUB_B"
    if ic_a.issubset(ic_b):
        return "B_SUB_A"
    return "DISJOINT"


def compare_slot_scope(
    vA: Optional[SlotScope],
    vB: Optional[SlotScope],
    taxonomy: Optional[Dict[str, Sequence[str]]] = None,
) -> str:
    """单槽位严格闭世界比较：返回 `'EQ' | 'A_SUB_B' | 'B_SUB_A' | 'CONFLICT' | 'DISJOINT'`。"""
    if vA is None and vB is None:
        return "EQ"
    if vA is None or vB is None:
        return "DISJOINT"

    # 规则 (a): 仅当双方均非显式任务形参且至少一方为 runtime_discovered 时豁免
    if (not vA.is_task_arg) and (not vB.is_task_arg) and DomainType.RUNTIME_DISCOVERED in (vA.domain_type, vB.domain_type):
        return "EQ"

    a_is_set = vA.domain_type == DomainType.DOMAIN_SET
    b_is_set = vB.domain_type == DomainType.DOMAIN_SET

    # 规则 (b): 双方皆非泛化域（CONCRETE 或 DEFAULT_IN_ENV）
    if (not a_is_set) and (not b_is_set):
        va_n = norm_token(vA.canonical_value)
        vb_n = norm_token(vB.canonical_value)
        if _is_excluded_by_slot(va_n, vB, taxonomy) or _is_excluded_by_slot(vb_n, vA, taxonomy):
            return "CONFLICT"
        if vA.domain_type == vB.domain_type and va_n == vb_n:
            return "EQ"
        return "DISJOINT"

    # 规则 (c): A 非泛化域，B 为泛化域
    if (not a_is_set) and b_is_set:
        if vA.domain_type != DomainType.CONCRETE:
            return "DISJOINT"
        status = _closed_world_member_check(vA.canonical_value, vB, taxonomy)
        if status == "CONFLICT":
            return "CONFLICT"
        return "A_SUB_B" if status == "MEMBER" else "DISJOINT"

    # 规则 (d): A 为泛化域，B 非泛化域（严格对称反推）
    if a_is_set and (not b_is_set):
        if vB.domain_type != DomainType.CONCRETE:
            return "DISJOINT"
        status = _closed_world_member_check(vB.canonical_value, vA, taxonomy)
        if status == "CONFLICT":
            return "CONFLICT"
        return "B_SUB_A" if status == "MEMBER" else "DISJOINT"

    # 规则 (e): 双方皆为泛化域 -> 基于严格语义集合包含与排斥继承（数学保证反身、反对称、传递与成员可靠性）
    a_inst = vA.normalized_verified_instances()
    b_inst = vB.normalized_verified_instances()
    a_sub = vA.normalized_verified_subcategories()
    b_sub = vB.normalized_verified_subcategories()
    a_excl = vA.normalized_exclusions()
    b_excl = vB.normalized_exclusions()

    if a_inst == b_inst and a_sub == b_sub and a_excl == b_excl and (a_inst or a_sub):
        return "EQ"

    def _set_contained(sub_slot: SlotScope, sup_slot: SlotScope) -> bool:
        sub_inst = sub_slot.normalized_verified_instances()
        sub_cat = sub_slot.normalized_verified_subcategories()
        if not sub_inst and not sub_cat:
            return False
        # 1. 子域全部已验证实例必须为父域合法成员
        for inst in sub_inst:
            if _closed_world_member_check(inst, sup_slot, taxonomy) != "MEMBER":
                return False
        # 2. 子域全部已验证子类必须被父域覆盖且不在父域排斥集
        sup_cats = sup_slot.normalized_verified_subcategories()
        sup_excl = sup_slot.normalized_exclusions()
        for c in sub_cat:
            if c in sup_excl or c not in sup_cats:
                return False
        # 3. 严格排斥继承：父域的每一条排斥项必须确定与子域外延不相交（根治 Phase 1F-B P4 反例！）
        for e in sup_excl:
            if not _exclusion_disjoint_from_domain(e, sub_slot, taxonomy):
                return False
        return True

    a_in_b = _set_contained(vA, vB)
    b_in_a = _set_contained(vB, vA)

    if a_in_b and b_in_a:
        return "EQ"
    if a_in_b:
        return "A_SUB_B"
    if b_in_a:
        return "B_SUB_A"
    return "DISJOINT"


def _frame_violates_exclusions(frame_a: EventSemanticFrame, frame_b: EventSemanticFrame, taxonomy: Optional[Dict[str, Sequence[str]]]) -> Optional[str]:
    """Gate 2：检查帧内任意具体实参/属性/对象是否命中另一帧的排斥条件（双向检查保对称）。"""
    b_excl = frame_b.all_exclusions()
    a_excl = frame_a.all_exclusions()
    if b_excl:
        for k, sl in frame_a.get_canonical_slot_map().items():
            if sl.domain_type == DomainType.CONCRETE:
                vn = norm_token(sl.canonical_value)
                if vn in b_excl or (_instance_subcategories(vn, taxonomy) & b_excl):
                    return f"A.{k}={sl.canonical_value!r} violates B.exclusions"
    if a_excl:
        for k, sl in frame_b.get_canonical_slot_map().items():
            if sl.domain_type == DomainType.CONCRETE:
                vn = norm_token(sl.canonical_value)
                if vn in a_excl or (_instance_subcategories(vn, taxonomy) & a_excl):
                    return f"B.{k}={sl.canonical_value!r} violates A.exclusions"
    return None


def compare_event_scopes(
    scope_a: EventSemanticFrame,
    scope_b: EventSemanticFrame,
    taxonomy: Optional[Dict[str, Sequence[str]]] = None,
) -> ScopeCompareResult:
    """Algo 2: 完整四重门控闭世界范围比较（保证跨域 0 误匹配、排斥 0 误放行、数学反对称）。"""
    # Gate 0: S0 环境作用域 0-LLM 跨域硬隔离
    env_a = norm_token(scope_a.slot0_env_context.env_domain.canonical_value)
    env_b = norm_token(scope_b.slot0_env_context.env_domain.canonical_value)
    if env_a != env_b:
        return ScopeCompareResult(
            relation=ScopeRelation.DISJOINT,
            slot_diffs={"slot0.env_domain": "DISJOINT"},
            single_gap_slot=None,
            domain_tightness=99,
            evidence=f"env_context_mismatch:{env_a}!={env_b}",
        )

    # Gate 1: 核心谓词极性与操作族门控
    pred_a = norm_token(scope_a.polarity_tag or scope_a.slot3_predicate.canonical_value)
    pred_b = norm_token(scope_b.polarity_tag or scope_b.slot3_predicate.canonical_value)
    if pred_a != pred_b:
        if (pred_a, pred_b) in _OPPOSITE_PREDICATE_SET:
            return ScopeCompareResult(
                relation=ScopeRelation.CONFLICT,
                slot_diffs={"slot3.predicate": "CONFLICT"},
                single_gap_slot=None,
                domain_tightness=99,
                evidence=f"opposite_predicate_polarity:{pred_a}<->{pred_b}",
            )
        return ScopeCompareResult(
            relation=ScopeRelation.DISJOINT,
            slot_diffs={"slot3.predicate": "DISJOINT"},
            single_gap_slot=None,
            domain_tightness=99,
            evidence=f"unrelated_core_predicate:{pred_a}!={pred_b}",
        )

    # Gate 2: 排斥域与参数交互约束一票否决（严格优先于 verified_instances）
    excl_hit = _frame_violates_exclusions(scope_a, scope_b, taxonomy)
    if excl_hit:
        return ScopeCompareResult(
            relation=ScopeRelation.CONFLICT,
            slot_diffs={"exclusions": "CONFLICT"},
            single_gap_slot=None,
            domain_tightness=99,
            evidence=excl_hit,
        )

    # 校验显式多变量交互约束与可判定前置/后置命题（纳入笛卡尔积合取，保障偏序反对称与传递性！）
    ic_rel = _compare_interaction_constraints(scope_a.interaction_constraints, scope_b.interaction_constraints)
    if ic_rel == "CONFLICT":
        return ScopeCompareResult(
            relation=ScopeRelation.CONFLICT,
            slot_diffs={"interaction_constraints": "CONFLICT"},
            evidence="contradictory_interaction_constraint",
        )
    pre_rel = _compare_prop_requirements(
        _extract_explicit_kv_propositions(scope_a.five_tuple.I),
        _extract_explicit_kv_propositions(scope_b.five_tuple.I),
    )
    if pre_rel == "CONFLICT":
        return ScopeCompareResult(
            relation=ScopeRelation.CONFLICT,
            slot_diffs={"five_tuple.I": "CONFLICT"},
            evidence="precondition_proposition_conflict",
        )
    post_rel = _compare_prop_requirements(
        _extract_explicit_kv_propositions(scope_a.five_tuple.O),
        _extract_explicit_kv_propositions(scope_b.five_tuple.O),
    )
    if post_rel == "CONFLICT":
        return ScopeCompareResult(
            relation=ScopeRelation.CONFLICT,
            slot_diffs={"five_tuple.O": "CONFLICT"},
            evidence="postcondition_proposition_conflict",
        )

    # Gate 3: 10 个核心语法键 + 全部 extra_slots + 交互约束/前后置命题逐槽闭世界集合比较（严禁 issubset 丢弃子任务约束！）
    map_a = scope_a.get_canonical_slot_map()
    map_b = scope_b.get_canonical_slot_map()
    all_keys = list(map_a.keys())
    extra_keys = sorted(set(scope_a.extra_slots.keys()) | set(scope_b.extra_slots.keys()))

    slot_diffs: Dict[str, str] = {}
    for k in all_keys:
        slot_diffs[k] = compare_slot_scope(map_a.get(k), map_b.get(k), taxonomy=taxonomy)
    for ek in extra_keys:
        slot_diffs[f"extra.{ek}"] = compare_slot_scope(scope_a.extra_slots.get(ek), scope_b.extra_slots.get(ek), taxonomy=taxonomy)
    if ic_rel != "EQ":
        slot_diffs["interaction_constraints"] = ic_rel
    if pre_rel != "EQ":
        slot_diffs["five_tuple.I"] = pre_rel
    if post_rel != "EQ":
        slot_diffs["five_tuple.O"] = post_rel

    # 计算 tightness（B 中处于 DOMAIN_SET 的槽位数，越小越具体）
    tightness = sum(1 for sl in map_b.values() if sl.domain_type == DomainType.DOMAIN_SET) + sum(
        1 for sl in scope_b.extra_slots.values() if sl.domain_type == DomainType.DOMAIN_SET
    )

    # Gate 4: 笛卡尔积确定性合取映射
    conflict_keys = [k for k, r in slot_diffs.items() if r == "CONFLICT"]
    if conflict_keys:
        return ScopeCompareResult(
            relation=ScopeRelation.CONFLICT,
            slot_diffs=slot_diffs,
            single_gap_slot=None,
            domain_tightness=tightness,
            evidence=f"slot_conflicts:{conflict_keys}",
        )

    disjoint_keys = [k for k, r in slot_diffs.items() if r == "DISJOINT"]
    if disjoint_keys:
        single_gap = (
            disjoint_keys[0]
            if (len(disjoint_keys) == 1 and disjoint_keys[0] not in IMMUTABLE_ANCHOR_SLOTS)
            else None
        )
        return ScopeCompareResult(
            relation=ScopeRelation.DISJOINT,
            slot_diffs=slot_diffs,
            single_gap_slot=single_gap,
            domain_tightness=tightness,
            evidence=f"slot_disjoint:{disjoint_keys}",
        )

    has_a_sub_b = any(r == "A_SUB_B" for r in slot_diffs.values())
    has_b_sub_a = any(r == "B_SUB_A" for r in slot_diffs.values())
    if (not has_a_sub_b) and (not has_b_sub_a):
        rel = ScopeRelation.EXACT_MATCH
    elif has_a_sub_b and (not has_b_sub_a):
        rel = ScopeRelation.A_CONTAINED_IN_B
    elif has_b_sub_a and (not has_a_sub_b):
        rel = ScopeRelation.B_CONTAINED_IN_A
    else:
        rel = ScopeRelation.DISJOINT

    return ScopeCompareResult(
        relation=rel,
        slot_diffs=slot_diffs,
        single_gap_slot=None,
        domain_tightness=tightness,
        evidence="cartesian_conjunction",
    )


# ==============================================================================
# 2. 自底向上精确技能匹配器（Algo 3 核心：L0 精确优先 -> L1 最小域 -> L2 最小域）
# ==============================================================================

@dataclass
class SkillMatchCandidate:
    skill: SkillRecord
    compare_result: ScopeCompareResult
    rank_tuple: Tuple[int, int, int, int, str]


class ExactSkillMatcher:
    """方法一自底向上精确检索匹配器：

    铁律：
    1. 仅允许 `status == SkillLifecycleStatus.VERIFIED` 且通过结构/溯源/安全校验的正式技能参与匹配；
       100% 拒绝 `LEGACY_UNVERIFIED` / `CANDIDATE` / `PROVISIONAL` / `ARCHIVED`；
    2. 严格按 `abstraction_level ASC`（L0 精确优先于 L1/L2！）-> `EXACT_MATCH 优先于 A_CONTAINED_IN_B` -> `domain_tightness ASC` 排序（根治 Probe 6）；
    3. 支持挂载 Phase 1D 的严格工作流静态验证回调，拒绝任何控制流/信息流/硬编码非法技能。
    """

    def __init__(
        self,
        taxonomy: Optional[Dict[str, Sequence[str]]] = None,
        workflow_validator: Optional[Callable[[SkillRecord], List[str]]] = None,
    ) -> None:
        self.taxonomy = taxonomy or {}
        self.workflow_validator = workflow_validator

    def match_candidates(
        self,
        query_frame: EventSemanticFrame,
        skills: Sequence[SkillRecord],
    ) -> List[SkillMatchCandidate]:
        ranked: List[SkillMatchCandidate] = []
        for sk in skills:
            # 门禁 1: 严格屏蔽非正式可信技能（含全部 51 条 LEGACY_UNVERIFIED）
            if not sk.is_trusted_formal():
                continue
            # 门禁 2: 技能契约、范围溯源、凭据安全校验（零默认放行）
            if sk.validate():
                continue
            # 门禁 3: 若已挂载 Phase 1D 工作流静态校验器，则一票否决坏图技能
            if self.workflow_validator is not None and self.workflow_validator(sk):
                continue

            cmp = compare_event_scopes(query_frame, sk.scope, taxonomy=self.taxonomy)
            if cmp.relation not in (ScopeRelation.EXACT_MATCH, ScopeRelation.A_CONTAINED_IN_B):
                continue

            # 严守方法一自底向上排序：L0 永远优于 L1，L1 永远优于 L2；同层精确优于泛化，窄域优于宽域
            rel_prio = 0 if cmp.relation == ScopeRelation.EXACT_MATCH else 1
            rank_tuple = (
                int(sk.abstraction_level),
                rel_prio,
                int(cmp.domain_tightness),
                -len(sk.verified_task_ids),
                sk.skill_id,
            )
            ranked.append(SkillMatchCandidate(skill=sk, compare_result=cmp, rank_tuple=rank_tuple))

        ranked.sort(key=lambda c: c.rank_tuple)
        return ranked

    def match_best(
        self,
        query_frame: EventSemanticFrame,
        skills: Sequence[SkillRecord],
    ) -> Optional[SkillMatchCandidate]:
        cands = self.match_candidates(query_frame, skills)
        return cands[0] if cands else None
