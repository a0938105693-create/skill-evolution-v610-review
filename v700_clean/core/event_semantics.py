"""Phase 1A: 事件语义框架 (EventSemanticFrame)、闭世界槽位作用域 (SlotScope) 与技能生命周期契约。

权威方法依据：
- `method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（Schema 1–4：SlotValue、
  EventSemanticFrame [S0 + 六大语法槽位 + 五元组 <D_S, I, G, O, C, J>]、SkillContract）
- `method_originals/08_paper1_v94_closed_loop_audit_20261130.md`（ContentHash 与零退化）
- `method_originals/15b_preregistration_v103_20261207.md`（PROVISIONAL / stage_verified_probes 隔离）
- Phase 1 强制要求 1–9（LEGACY_UNVERIFIED 隔离、禁止默认放行、禁止运行期实体入参、范围可追溯到验证实例、敏感凭据检测）。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from v700_clean.core.security import detect_secrets


# ==============================================================================
# 1. 强类型枚举与方法一不可变锚点常量
# ==============================================================================

class DomainType(str, Enum):
    CONCRETE = "concrete"
    DOMAIN_SET = "domain_set"
    DEFAULT_IN_ENV = "default_in_env"
    RUNTIME_DISCOVERED = "runtime_discovered"


class QuantifierKind(str, Enum):
    EXISTS_1 = "exists_1"
    EXISTS_K = "exists_k"
    FORALL = "forall"


class StageKind(str, Enum):
    STATE_CHANGE = "state_change"
    INFO_QUERY = "info_query"
    CONDITIONAL_BRANCH = "conditional_branch"
    FINAL_COMMIT = "final_commit"


class SkillLifecycleStatus(str, Enum):
    """严格技能生命周期状态机：只有 VERIFIED 允许进入正式检索匹配。"""
    LEGACY_UNVERIFIED = "LEGACY_UNVERIFIED"
    CANDIDATE = "CANDIDATE"
    PROVISIONAL = "PROVISIONAL"
    VERIFIED = "VERIFIED"
    ARCHIVED = "ARCHIVED"


class SkillKind(str, Enum):
    ATOMIC_SKILL = "atomic_skill"
    COMPOSITE_WORKFLOW = "composite_workflow"


# 严格遵循 V8 规格：核心谓词与施事主语不可作为抽象泛化放宽的维度
IMMUTABLE_ANCHOR_SLOTS: frozenset[str] = frozenset({"slot3.predicate", "slot1.subject"})

EXPANDABLE_SLOT_PRIORITY: Tuple[str, ...] = (
    "slot5.object",
    "slot6.target_or_destination",
    "slot6.instrument_or_tool",
    "slot4.obj_attr_pred",
    "slot6.result_predicative",
    "slot2.adverbials",
)

# 明确省略/默认语义标记（零 null 规范）
EXPLICIT_OMISSION_VALUES: frozenset[str] = frozenset({"agent", "default_in_env", "runtime_discovered"})

# 运行期派生变量名/占位符检测（Requirement 5：严禁未经验证的运行期实体成为通用技能参数）
_PLACEHOLDER_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"^\$var\.", re.I),
    re.compile(r"^<[^>]+>$"),
    re.compile(r"^\{[^}]+\}$"),
    re.compile(r"^(?:any|some|unknown|tbd|todo|none|null|n/a|dynamic|varies|conditional|depends)(?:[_\s-].*)?$", re.I),
    re.compile(r"^(?:found|retrieved|filtered|qualified|selected|computed|derived|last|current|previous|next|target|result|output)_[a-z0-9_]+$", re.I),
    re.compile(r"^[a-z]+_(?:list|dict|map|items|records|results|amount|id|ids|count|email|token|obj|entity)$", re.I),
)


def norm_token(text: Any) -> str:
    """确定性标准化字符串：小写、压缩空白。"""
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def is_runtime_or_placeholder_value(val: str) -> bool:
    """判断一个字符串是否是占位符或运行期派生变量名（如 `last_request_amount`, `artist_list`, `found_living_entity`, `any_room`）。"""
    s = str(val or "").strip()
    if not s:
        return True
    if s.lower() in EXPLICIT_OMISSION_VALUES:
        return False
    # 明确包含括号/模板变量
    if "${" in s or "$var." in s:
        return True
    for pat in _PLACEHOLDER_PATTERNS:
        if pat.match(s):
            return True
    return False


# ==============================================================================
# 2. Fail-Closed 布尔验证门禁工具（Requirement 4：禁止默认放行缺失的验证字段）
# ==============================================================================

def strict_bool_gate(
    payload: Any,
    required_true_keys: Sequence[str],
    required_empty_keys: Sequence[str] = (),
    required_false_keys: Sequence[str] = (),
) -> Tuple[bool, List[str]]:
    """严格 Fail-Closed 门禁：任何缺失键、非布尔值、应真为假、应假为真或非空错误列表一律拒绝。"""
    errors: List[str] = []
    if not isinstance(payload, dict):
        return False, ["gate_payload_not_dict"]

    for k in required_true_keys:
        if k not in payload:
            errors.append(f"missing_required_bool_key:{k}")
        elif not isinstance(payload[k], bool):
            errors.append(f"non_bool_gate_value:{k}:{type(payload[k]).__name__}")
        elif payload[k] is not True:
            errors.append(f"gate_key_not_true:{k}")

    for k in required_false_keys:
        if k not in payload:
            errors.append(f"missing_required_false_key:{k}")
        elif not isinstance(payload[k], bool):
            errors.append(f"non_bool_gate_value:{k}:{type(payload[k]).__name__}")
        elif payload[k] is not False:
            errors.append(f"gate_key_not_false:{k}")

    for k in required_empty_keys:
        if k not in payload:
            errors.append(f"missing_required_empty_key:{k}")
            continue
        val = payload[k]
        if isinstance(val, (list, tuple, set, dict)):
            if len(val) > 0:
                errors.append(f"gate_key_non_empty:{k}:len={len(val)}")
        elif isinstance(val, str):
            if val.strip():
                errors.append(f"gate_key_non_empty:{k}")
        elif val is not None:
            errors.append(f"gate_key_unexpected_type:{k}:{type(val).__name__}")

    return len(errors) == 0, errors


# ==============================================================================
# 3. SCHEMA 1: SlotScope（闭世界单槽位范围与可追溯验证凭证）
# ==============================================================================

def _dedup_norm_tuple(values: Iterable[str]) -> Tuple[str, ...]:
    out: List[str] = []
    seen: Set[str] = set()
    for v in values or ():
        s = str(v or "").strip()
        if not s:
            continue
        k = norm_token(s)
        if k not in seen:
            seen.add(k)
            out.append(s)
    return tuple(out)


@dataclass
class SlotScope:
    """单个事件语义槽位的标准化取值、闭世界范围集合与实例级验证溯源。"""
    canonical_value: str
    domain_type: DomainType = DomainType.CONCRETE
    semantic_role: str = "unspecified"
    raw_phrase: str = ""
    var_type: str = "Any"  # 仅作语义标注，严禁单独用于推导 SUBSUMES！
    domain_desc: str = ""
    verified_subcategories: Tuple[str, ...] = ()
    unverified_subcategories: Tuple[str, ...] = ()
    exclusions: Tuple[str, ...] = ()
    verified_instances: Tuple[str, ...] = ()
    # Requirement 8：每个已声明的 verified_instance / verified_subcategory 必须可追溯到真实 task_id/probe_id
    provenance: Dict[str, List[str]] = field(default_factory=dict)
    is_task_arg: bool = False
    slot_name: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.domain_type, str):
            self.domain_type = DomainType(self.domain_type)
        self.canonical_value = str(self.canonical_value or "").strip()
        self.raw_phrase = str(self.raw_phrase or "").strip()
        self.semantic_role = str(self.semantic_role or "unspecified").strip()
        self.var_type = str(self.var_type or "Any").strip()
        self.domain_desc = str(self.domain_desc or "").strip()
        self.slot_name = str(self.slot_name or "").strip()
        self.verified_subcategories = _dedup_norm_tuple(self.verified_subcategories)
        self.unverified_subcategories = _dedup_norm_tuple(self.unverified_subcategories)
        self.exclusions = _dedup_norm_tuple(self.exclusions)
        self.verified_instances = _dedup_norm_tuple(self.verified_instances)
        clean_prov: Dict[str, List[str]] = {}
        for k, vlist in (self.provenance or {}).items():
            ks = str(k or "").strip()
            if not ks:
                continue
            vals = [str(x).strip() for x in (vlist or []) if str(x or "").strip()]
            if vals:
                clean_prov[ks] = list(dict.fromkeys(vals))
        self.provenance = clean_prov

    def normalized_verified_instances(self) -> Set[str]:
        return {norm_token(x) for x in self.verified_instances}

    def normalized_verified_subcategories(self) -> Set[str]:
        return {norm_token(x) for x in self.verified_subcategories}

    def normalized_unverified_subcategories(self) -> Set[str]:
        return {norm_token(x) for x in self.unverified_subcategories}

    def normalized_exclusions(self) -> Set[str]:
        return {norm_token(x) for x in self.exclusions}

    def provenance_keys_normalized(self) -> Dict[str, List[str]]:
        return {norm_token(k): v for k, v in self.provenance.items() if v}

    def validate(self, strict_verified: bool = False, field_path: str = "slot") -> List[str]:
        """校验单槽位闭世界不变式、防占位符/运行期污染、以及（正式库模式下）范围验证可追溯性。"""
        errs: List[str] = []
        if not self.canonical_value:
            errs.append(f"{field_path}:empty_canonical_value")

        # 集合互斥不变式：verified_subcategories ∩ unverified_subcategories == ∅
        v_sub = self.normalized_verified_subcategories()
        u_sub = self.normalized_unverified_subcategories()
        overlap_sub = sorted(v_sub & u_sub)
        if overlap_sub:
            errs.append(f"{field_path}:verified_unverified_subcategory_overlap:{overlap_sub}")

        # 排斥域互斥不变式：exclusions 不得与 verified_instances / verified_subcategories 冲突
        excl = self.normalized_exclusions()
        v_inst = self.normalized_verified_instances()
        if excl & v_inst:
            errs.append(f"{field_path}:exclusion_conflicts_verified_instances:{sorted(excl & v_inst)}")
        if excl & v_sub:
            errs.append(f"{field_path}:exclusion_conflicts_verified_subcategories:{sorted(excl & v_sub)}")

        # Requirement 5: runtime_discovered 严禁成为显式任务形参
        if self.domain_type == DomainType.RUNTIME_DISCOVERED and self.is_task_arg:
            errs.append(f"{field_path}:runtime_discovered_cannot_be_task_arg")
        if self.domain_type == DomainType.DEFAULT_IN_ENV and self.is_task_arg:
            errs.append(f"{field_path}:default_in_env_cannot_be_task_arg")

        # Requirement 5: concrete 或 domain_set 的实参/已验证值不得包含未接地运行期占位符
        if self.domain_type == DomainType.CONCRETE and self.is_task_arg:
            if is_runtime_or_placeholder_value(self.canonical_value):
                errs.append(f"{field_path}:runtime_or_placeholder_concrete_arg:{self.canonical_value}")

        bad_inst = [x for x in self.verified_instances if is_runtime_or_placeholder_value(x)]
        if bad_inst:
            errs.append(f"{field_path}:placeholder_in_verified_instances:{bad_inst}")

        # Requirement 9: 槽位不得携带明文凭据
        for txt in (self.canonical_value, self.raw_phrase, self.domain_desc, *self.verified_instances):
            if detect_secrets(txt, include_email_pii=False):
                errs.append(f"{field_path}:secret_detected_in_slot")
                break

        # Requirement 8: 正式已验证技能的范围必须能 100% 追溯到实际验证实例
        if strict_verified and self.is_task_arg:
            prov_norm = self.provenance_keys_normalized()
            if self.domain_type == DomainType.CONCRETE:
                cv_norm = norm_token(self.canonical_value)
                if cv_norm not in v_inst:
                    errs.append(f"{field_path}:concrete_value_not_in_verified_instances:{self.canonical_value}")
                if cv_norm not in prov_norm:
                    errs.append(f"{field_path}:untraceable_concrete_provenance:{self.canonical_value}")
            elif self.domain_type == DomainType.DOMAIN_SET:
                if not self.domain_desc:
                    errs.append(f"{field_path}:domain_set_missing_domain_desc")
                if len(v_inst) < 2:
                    errs.append(f"{field_path}:domain_set_fewer_than_2_verified_instances:{len(v_inst)}")
                for inst in self.verified_instances:
                    if norm_token(inst) not in prov_norm:
                        errs.append(f"{field_path}:untraceable_instance_provenance:{inst}")
                for subc in self.verified_subcategories:
                    if norm_token(subc) not in prov_norm:
                        errs.append(f"{field_path}:untraceable_subcategory_provenance:{subc}")
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_phrase": self.raw_phrase,
            "canonical_value": self.canonical_value,
            "domain_type": self.domain_type.value,
            "semantic_role": self.semantic_role,
            "var_type": self.var_type,
            "domain_desc": self.domain_desc,
            "verified_subcategories": list(self.verified_subcategories),
            "unverified_subcategories": list(self.unverified_subcategories),
            "exclusions": list(self.exclusions),
            "verified_instances": list(self.verified_instances),
            "provenance": copy.deepcopy(self.provenance) if hasattr(self, "provenance") else {},
            "is_task_arg": bool(self.is_task_arg),
            "slot_name": self.slot_name,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SlotScope":
        return cls(
            canonical_value=str(d.get("canonical_value") or ""),
            domain_type=DomainType(d.get("domain_type") or DomainType.CONCRETE.value),
            semantic_role=str(d.get("semantic_role") or "unspecified"),
            raw_phrase=str(d.get("raw_phrase") or ""),
            var_type=str(d.get("var_type") or "Any"),
            domain_desc=str(d.get("domain_desc") or ""),
            verified_subcategories=tuple(d.get("verified_subcategories") or ()),
            unverified_subcategories=tuple(d.get("unverified_subcategories") or ()),
            exclusions=tuple(d.get("exclusions") or ()),
            verified_instances=tuple(d.get("verified_instances") or ()),
            provenance=dict(d.get("provenance") or {}),
            is_task_arg=bool(d.get("is_task_arg", False)),
            slot_name=str(d.get("slot_name") or ""),
        )

    @classmethod
    def default_env(cls, semantic_role: str) -> "SlotScope":
        return cls(
            canonical_value="default_in_env",
            domain_type=DomainType.DEFAULT_IN_ENV,
            semantic_role=semantic_role,
            is_task_arg=False,
        )

    @classmethod
    def default_agent(cls) -> "SlotScope":
        return cls(
            canonical_value="agent",
            domain_type=DomainType.DEFAULT_IN_ENV,
            semantic_role="subject",
            var_type="Agent",
            is_task_arg=False,
        )

    @classmethod
    def runtime_discovered(cls, semantic_role: str, raw_phrase: str = "") -> "SlotScope":
        return cls(
            canonical_value="runtime_discovered",
            domain_type=DomainType.RUNTIME_DISCOVERED,
            semantic_role=semantic_role,
            raw_phrase=raw_phrase,
            is_task_arg=False,
        )


import copy  # placed after helper usage for clean module imports


# ==============================================================================
# 4. SCHEMA 2: EventSemanticFrame（S0 + 六大语法槽位 + 五元组 <D_S,I,G,O,C,J>）
# ==============================================================================

@dataclass
class EnvContextSlot:
    env_domain: SlotScope
    default_precond_note: str = "default_in_env"

    def validate(self, strict_verified: bool = False) -> List[str]:
        errs = self.env_domain.validate(strict_verified=False, field_path="slot0.env_domain")
        if self.env_domain.domain_type != DomainType.CONCRETE or norm_token(self.env_domain.canonical_value) in EXPLICIT_OMISSION_VALUES:
            errs.append("slot0.env_domain:must_be_explicit_concrete_domain")
        if not str(self.default_precond_note or "").strip():
            errs.append("slot0.default_precond_note:empty")
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "env_domain": self.env_domain.to_dict(),
            "default_precond_note": self.default_precond_note,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "EnvContextSlot":
        return cls(
            env_domain=SlotScope.from_dict(d["env_domain"]),
            default_precond_note=str(d.get("default_precond_note") or "default_in_env"),
        )


@dataclass
class SubjectWithAttrSlot:
    subject: SlotScope = field(default_factory=SlotScope.default_agent)
    subj_attrs: List[SlotScope] = field(default_factory=lambda: [SlotScope.default_env("subj_attr")])

    def validate(self, strict_verified: bool = False) -> List[str]:
        errs = self.subject.validate(strict_verified=strict_verified, field_path="slot1.subject")
        if not self.subj_attrs:
            errs.append("slot1.subj_attrs:empty_list")
        for i, attr in enumerate(self.subj_attrs):
            errs.extend(attr.validate(strict_verified=strict_verified, field_path=f"slot1.subj_attrs[{i}]"))
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subj_attrs": [a.to_dict() for a in self.subj_attrs],
            "subject": self.subject.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SubjectWithAttrSlot":
        return cls(
            subject=SlotScope.from_dict(d["subject"]),
            subj_attrs=[SlotScope.from_dict(x) for x in (d.get("subj_attrs") or [])],
        )


@dataclass
class ObjectModifierSlot:
    obj_attrs: List[SlotScope] = field(default_factory=lambda: [SlotScope.default_env("obj_attr")])
    obj_attr_pred: SlotScope = field(default_factory=lambda: SlotScope.default_env("obj_attr_pred"))
    quantifier: QuantifierKind = QuantifierKind.EXISTS_1
    quant_count: Optional[int] = None

    def __post_init__(self) -> None:
        if isinstance(self.quantifier, str):
            self.quantifier = QuantifierKind(self.quantifier)

    def validate(self, strict_verified: bool = False) -> List[str]:
        errs: List[str] = []
        if not self.obj_attrs:
            errs.append("slot4.obj_attrs:empty_list")
        for i, a in enumerate(self.obj_attrs):
            errs.extend(a.validate(strict_verified=strict_verified, field_path=f"slot4.obj_attrs[{i}]"))
        errs.extend(self.obj_attr_pred.validate(strict_verified=strict_verified, field_path="slot4.obj_attr_pred"))
        if self.quantifier == QuantifierKind.EXISTS_K:
            if not isinstance(self.quant_count, int) or self.quant_count < 2:
                errs.append(f"slot4.quant_count:exists_k_requires_int_ge_2:{self.quant_count}")
        elif self.quant_count is not None and self.quant_count != 1:
            errs.append(f"slot4.quant_count:unexpected_count_for_{self.quantifier.value}:{self.quant_count}")
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_attrs": [a.to_dict() for a in self.obj_attrs],
            "obj_attr_pred": self.obj_attr_pred.to_dict(),
            "quantifier": self.quantifier.value,
            "quant_count": self.quant_count,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ObjectModifierSlot":
        return cls(
            obj_attrs=[SlotScope.from_dict(x) for x in (d.get("obj_attrs") or [])],
            obj_attr_pred=SlotScope.from_dict(d["obj_attr_pred"]),
            quantifier=QuantifierKind(d.get("quantifier") or QuantifierKind.EXISTS_1.value),
            quant_count=d.get("quant_count"),
        )


@dataclass
class ComplementSlot:
    instrument_or_tool: SlotScope = field(default_factory=lambda: SlotScope.default_env("instrument"))
    target_or_destination: SlotScope = field(default_factory=lambda: SlotScope.default_env("destination"))
    result_predicative: SlotScope = field(default_factory=lambda: SlotScope.default_env("result_predicative"))
    extra_constraint: SlotScope = field(default_factory=lambda: SlotScope.default_env("constraint"))

    def validate(self, strict_verified: bool = False) -> List[str]:
        errs: List[str] = []
        errs.extend(self.instrument_or_tool.validate(strict_verified=strict_verified, field_path="slot6.instrument_or_tool"))
        errs.extend(self.target_or_destination.validate(strict_verified=strict_verified, field_path="slot6.target_or_destination"))
        errs.extend(self.result_predicative.validate(strict_verified=strict_verified, field_path="slot6.result_predicative"))
        errs.extend(self.extra_constraint.validate(strict_verified=strict_verified, field_path="slot6.extra_constraint"))
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instrument_or_tool": self.instrument_or_tool.to_dict(),
            "target_or_destination": self.target_or_destination.to_dict(),
            "result_predicative": self.result_predicative.to_dict(),
            "extra_constraint": self.extra_constraint.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ComplementSlot":
        return cls(
            instrument_or_tool=SlotScope.from_dict(d["instrument_or_tool"]),
            target_or_destination=SlotScope.from_dict(d["target_or_destination"]),
            result_predicative=SlotScope.from_dict(d["result_predicative"]),
            extra_constraint=SlotScope.from_dict(d["extra_constraint"]),
        )


@dataclass
class FiveTuple:
    """方法一确定性编译五元结构契约 <D_S, I, G, O, C, J>。"""
    D_S: str
    I: str
    G: str
    O: str
    C: str
    J: str

    def validate(self) -> List[str]:
        errs: List[str] = []
        for k in ("D_S", "I", "G", "O", "C", "J"):
            val = str(getattr(self, k, "") or "").strip()
            if not val:
                errs.append(f"five_tuple.{k}:empty")
        return errs

    def to_dict(self) -> Dict[str, str]:
        return {"D_S": self.D_S, "I": self.I, "G": self.G, "O": self.O, "C": self.C, "J": self.J}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "FiveTuple":
        return cls(
            D_S=str(d.get("D_S") or ""),
            I=str(d.get("I") or ""),
            G=str(d.get("G") or ""),
            O=str(d.get("O") or ""),
            C=str(d.get("C") or ""),
            J=str(d.get("J") or ""),
        )


@dataclass
class ConditionalBranchSpec:
    condition: str
    outcome_or_action: str
    verified_by: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "condition": self.condition,
            "outcome_or_action": self.outcome_or_action,
            "verified_by": list(self.verified_by),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ConditionalBranchSpec":
        return cls(
            condition=str(d.get("condition") or ""),
            outcome_or_action=str(d.get("outcome_or_action") or ""),
            verified_by=[str(x) for x in (d.get("verified_by") or []) if str(x).strip()],
        )


def compile_five_tuple_from_slots(
    slot0: EnvContextSlot,
    slot1: SubjectWithAttrSlot,
    slot2: List[SlotScope],
    slot3: SlotScope,
    slot4: ObjectModifierSlot,
    slot5: SlotScope,
    slot6: ComplementSlot,
    precondition_I: str = "",
    postcondition_O: str = "",
    verification_J: str = "",
    interaction_constraints: Sequence[str] = (),
) -> FiveTuple:
    """严格遵循 V8 规格：由 Python 根据 S0 + 六大语法槽位确定性编译五元组 <D_S, I, G, O, C, J>。"""
    env_dom = slot0.env_domain.canonical_value
    obj_str = slot5.domain_desc if (slot5.domain_type == DomainType.DOMAIN_SET and slot5.domain_desc) else slot5.canonical_value
    dest_str = slot6.target_or_destination.canonical_value
    tool_str = slot6.instrument_or_tool.canonical_value
    res_str = slot6.result_predicative.canonical_value

    ds_parts = [f"env={env_dom}", f"patient={obj_str}"]
    if dest_str != "default_in_env":
        ds_parts.append(f"dest={dest_str}")
    if tool_str != "default_in_env":
        ds_parts.append(f"tool={tool_str}")
    D_S = "; ".join(ds_parts)

    I = precondition_I.strip() or f"env_ready({env_dom}); precond={slot0.default_precond_note}"

    quant_tag = f"{slot4.quantifier.value}({slot4.quant_count})" if slot4.quant_count else slot4.quantifier.value
    g_parts = [f"{slot3.canonical_value}({quant_tag} {obj_str})"]
    if slot4.obj_attr_pred.canonical_value != "default_in_env":
        g_parts.append(f"attr={slot4.obj_attr_pred.canonical_value}")
    if tool_str != "default_in_env":
        g_parts.append(f"with={tool_str}")
    if dest_str != "default_in_env":
        g_parts.append(f"to={dest_str}")
    if res_str != "default_in_env":
        g_parts.append(f"result={res_str}")
    G = " ".join(g_parts)

    O = postcondition_O.strip() or f"achieved({G})"

    c_parts: List[str] = []
    for adv in slot2:
        if adv.canonical_value != "default_in_env":
            c_parts.append(f"adv:{adv.canonical_value}")
    if slot6.extra_constraint.canonical_value != "default_in_env":
        c_parts.append(f"constraint:{slot6.extra_constraint.canonical_value}")
    all_excl = sorted(
        set(slot3.exclusions)
        | set(slot5.exclusions)
        | set(slot6.instrument_or_tool.exclusions)
        | set(slot6.target_or_destination.exclusions)
        | set(slot6.extra_constraint.exclusions)
    )
    if all_excl:
        c_parts.append(f"exclusions:{','.join(all_excl)}")
    for ic in interaction_constraints:
        if str(ic).strip():
            c_parts.append(f"interaction:{str(ic).strip()}")
    C = "; ".join(c_parts) if c_parts else "default_in_env"

    J = verification_J.strip() or f"observable_witness({O})"
    return FiveTuple(D_S=D_S, I=I, G=G, O=O, C=C, J=J)


@dataclass
class EventSemanticFrame:
    """完整事件语义框架：S0 环境上下文 + 六大语法槽位（零省略）+ 五元组 + 阶段类型 + 条件分支。"""
    slot0_env_context: EnvContextSlot
    slot1_subject_with_attr: SubjectWithAttrSlot
    slot2_adverbials: List[SlotScope]
    slot3_predicate: SlotScope
    slot4_object_modifier: ObjectModifierSlot
    slot5_object: SlotScope
    slot6_complement: ComplementSlot
    five_tuple: FiveTuple
    polarity_tag: str
    stage_kind: StageKind = StageKind.STATE_CHANGE
    conditional_branches: List[ConditionalBranchSpec] = field(default_factory=list)
    interaction_constraints: List[str] = field(default_factory=list)
    extra_slots: Dict[str, SlotScope] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.stage_kind, str):
            self.stage_kind = StageKind(self.stage_kind)
        self.polarity_tag = norm_token(self.polarity_tag or self.slot3_predicate.canonical_value)

    def get_canonical_slot_map(self) -> Dict[str, SlotScope]:
        """返回用于范围代数逐槽比对的 10 个核心语法键。"""
        adv_combined = (
            self.slot2_adverbials[0]
            if len(self.slot2_adverbials) == 1
            else SlotScope(
                canonical_value=" && ".join(sorted(norm_token(a.canonical_value) for a in self.slot2_adverbials)),
                domain_type=DomainType.DEFAULT_IN_ENV
                if all(a.domain_type == DomainType.DEFAULT_IN_ENV for a in self.slot2_adverbials)
                else DomainType.CONCRETE,
                semantic_role="adverbial",
            )
        )
        quant_str = (
            f"{self.slot4_object_modifier.quantifier.value}:{self.slot4_object_modifier.quant_count}"
            if self.slot4_object_modifier.quant_count is not None
            else self.slot4_object_modifier.quantifier.value
        )
        quant_slot = SlotScope(
            canonical_value=quant_str,
            domain_type=DomainType.CONCRETE,
            semantic_role="quantifier",
            var_type="Quantifier",
            is_task_arg=False,
        )
        return {
            "slot1.subject": self.slot1_subject_with_attr.subject,
            "slot2.adverbials": adv_combined,
            "slot3.predicate": self.slot3_predicate,
            "slot4.obj_attr_pred": self.slot4_object_modifier.obj_attr_pred,
            "slot4.quantifier": quant_slot,
            "slot5.object": self.slot5_object,
            "slot6.instrument_or_tool": self.slot6_complement.instrument_or_tool,
            "slot6.target_or_destination": self.slot6_complement.target_or_destination,
            "slot6.result_predicative": self.slot6_complement.result_predicative,
            "slot6.extra_constraint": self.slot6_complement.extra_constraint,
        }

    def all_exclusions(self) -> Set[str]:
        out: Set[str] = set()
        for sl in self.get_canonical_slot_map().values():
            out |= sl.normalized_exclusions()
        for sl in self.slot2_adverbials:
            out |= sl.normalized_exclusions()
        for sl in self.extra_slots.values():
            out |= sl.normalized_exclusions()
        return out

    def task_arg_slots(self) -> Dict[str, SlotScope]:
        """收集全部 `is_task_arg=True` 的显式形参槽位（按 slot_name 或规范键索引）。"""
        args: Dict[str, SlotScope] = {}
        for k, sl in self.get_canonical_slot_map().items():
            if sl.is_task_arg:
                args[sl.slot_name or k] = sl
        for k, sl in self.extra_slots.items():
            if sl.is_task_arg:
                args[sl.slot_name or k] = sl
        return args

    def validate(self, strict_verified: bool = False) -> List[str]:
        errs: List[str] = []
        errs.extend(self.slot0_env_context.validate(strict_verified=strict_verified))
        errs.extend(self.slot1_subject_with_attr.validate(strict_verified=strict_verified))
        if not self.slot2_adverbials:
            errs.append("slot2_adverbials:empty_list")
        for i, adv in enumerate(self.slot2_adverbials):
            errs.extend(adv.validate(strict_verified=strict_verified, field_path=f"slot2_adverbials[{i}]"))
        errs.extend(self.slot3_predicate.validate(strict_verified=False, field_path="slot3.predicate"))
        if self.slot3_predicate.domain_type != DomainType.CONCRETE or norm_token(self.slot3_predicate.canonical_value) in EXPLICIT_OMISSION_VALUES:
            errs.append("slot3.predicate:must_be_explicit_concrete_predicate")
        errs.extend(self.slot4_object_modifier.validate(strict_verified=strict_verified))
        errs.extend(self.slot5_object.validate(strict_verified=strict_verified, field_path="slot5.object"))
        errs.extend(self.slot6_complement.validate(strict_verified=strict_verified))
        errs.extend(self.five_tuple.validate())
        if not self.polarity_tag:
            errs.append("polarity_tag:empty")
        if self.stage_kind == StageKind.CONDITIONAL_BRANCH and len(self.conditional_branches) < 2:
            errs.append("conditional_branch_stage_requires_ge_2_branches")
        for ek, esl in self.extra_slots.items():
            errs.extend(esl.validate(strict_verified=strict_verified, field_path=f"extra_slots.{ek}"))
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slot0_env_context": self.slot0_env_context.to_dict(),
            "slot1_subject_with_attr": self.slot1_subject_with_attr.to_dict(),
            "slot2_adverbials": [a.to_dict() for a in self.slot2_adverbials],
            "slot3_predicate": self.slot3_predicate.to_dict(),
            "slot4_object_modifier": self.slot4_object_modifier.to_dict(),
            "slot5_object": self.slot5_object.to_dict(),
            "slot6_complement": self.slot6_complement.to_dict(),
            "five_tuple": self.five_tuple.to_dict(),
            "polarity_tag": self.polarity_tag,
            "stage_kind": self.stage_kind.value,
            "conditional_branches": [b.to_dict() for b in self.conditional_branches],
            "interaction_constraints": list(self.interaction_constraints),
            "extra_slots": {k: v.to_dict() for k, v in self.extra_slots.items()},
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "EventSemanticFrame":
        return cls(
            slot0_env_context=EnvContextSlot.from_dict(d["slot0_env_context"]),
            slot1_subject_with_attr=SubjectWithAttrSlot.from_dict(d["slot1_subject_with_attr"]),
            slot2_adverbials=[SlotScope.from_dict(x) for x in (d.get("slot2_adverbials") or [])],
            slot3_predicate=SlotScope.from_dict(d["slot3_predicate"]),
            slot4_object_modifier=ObjectModifierSlot.from_dict(d["slot4_object_modifier"]),
            slot5_object=SlotScope.from_dict(d["slot5_object"]),
            slot6_complement=ComplementSlot.from_dict(d["slot6_complement"]),
            five_tuple=FiveTuple.from_dict(d["five_tuple"]),
            polarity_tag=str(d.get("polarity_tag") or ""),
            stage_kind=StageKind(d.get("stage_kind") or StageKind.STATE_CHANGE.value),
            conditional_branches=[ConditionalBranchSpec.from_dict(x) for x in (d.get("conditional_branches") or [])],
            interaction_constraints=[str(x) for x in (d.get("interaction_constraints") or [])],
            extra_slots={k: SlotScope.from_dict(v) for k, v in (d.get("extra_slots") or {}).items()},
        )


# ==============================================================================
# 5. SCHEMA 4: SkillRecord（标准技能契约 + 生命周期状态隔离 + ContentHash）
# ==============================================================================

@dataclass
class SkillRecord:
    """v700 统一技能契约记录（正式库与 LEGACY_UNVERIFIED / CANDIDATE / PROVISIONAL 严格隔离）。"""
    skill_id: str
    name: str
    kind: SkillKind
    abstraction_level: int
    status: SkillLifecycleStatus
    scope: EventSemanticFrame
    version: int = 1
    outputs: Dict[str, str] = field(default_factory=dict)
    workflow: List[Dict[str, Any]] = field(default_factory=list)
    gotchas: List[Dict[str, Any]] = field(default_factory=list)
    exemplars: List[Dict[str, Any]] = field(default_factory=list)
    verified_task_ids: List[str] = field(default_factory=list)
    stage_verified_probes: List[str] = field(default_factory=list)
    parent_ids: List[str] = field(default_factory=list)
    child_ids: List[str] = field(default_factory=list)
    content_hash: str = ""
    legacy_migration_meta: Optional[Dict[str, Any]] = None

    def __post_init__(self) -> None:
        if isinstance(self.kind, str):
            self.kind = SkillKind(self.kind)
        if isinstance(self.status, str):
            self.status = SkillLifecycleStatus(self.status)
        if not self.content_hash:
            self.content_hash = self.compute_content_hash()

    def compute_content_hash(self) -> str:
        payload = {
            "name": self.name,
            "kind": self.kind.value,
            "abstraction_level": self.abstraction_level,
            "scope": self.scope.to_dict(),
            "outputs": self.outputs,
            "workflow": self.workflow,
            "gotchas": self.gotchas,
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def is_trusted_formal(self) -> bool:
        """仅 VERIFIED 技能允许参与正式技能匹配与执行复用。"""
        return self.status == SkillLifecycleStatus.VERIFIED

    def validate(self) -> List[str]:
        strict = self.status == SkillLifecycleStatus.VERIFIED
        errs: List[str] = []
        if not str(self.skill_id or "").strip():
            errs.append("skill_id:empty")
        if not str(self.name or "").strip():
            errs.append("name:empty")
        if self.abstraction_level < 0:
            errs.append(f"abstraction_level:negative:{self.abstraction_level}")
        errs.extend(self.scope.validate(strict_verified=strict))

        # Requirement 8: VERIFIED 技能必须有真实全题验证记录，不可为空
        if strict and not self.verified_task_ids:
            errs.append("verified_skill_missing_verified_task_ids")

        # Requirement 9: 技能体与 gotchas 严禁包含明文凭据
        for g in self.gotchas:
            for v in (g.values() if isinstance(g, dict) else (str(g),)):
                if detect_secrets(str(v), include_email_pii=False):
                    errs.append("secret_detected_in_gotchas")
                    break
        for nd in self.workflow:
            if detect_secrets(json.dumps(nd, ensure_ascii=False), include_email_pii=False):
                errs.append("secret_detected_in_workflow")
                break
        return errs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "kind": self.kind.value,
            "abstraction_level": self.abstraction_level,
            "version": self.version,
            "status": self.status.value,
            "scope": self.scope.to_dict(),
            "outputs": dict(self.outputs),
            "workflow": copy.deepcopy(self.workflow),
            "gotchas": copy.deepcopy(self.gotchas),
            "exemplars": copy.deepcopy(self.exemplars),
            "verified_task_ids": list(self.verified_task_ids),
            "stage_verified_probes": list(self.stage_verified_probes),
            "parent_ids": list(self.parent_ids),
            "child_ids": list(self.child_ids),
            "content_hash": self.content_hash,
            "legacy_migration_meta": copy.deepcopy(self.legacy_migration_meta),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillRecord":
        return cls(
            skill_id=str(d["skill_id"]),
            name=str(d["name"]),
            kind=SkillKind(d.get("kind") or SkillKind.ATOMIC_SKILL.value),
            abstraction_level=int(d.get("abstraction_level", 0)),
            version=int(d.get("version", 1)),
            status=SkillLifecycleStatus(d["status"]),
            scope=EventSemanticFrame.from_dict(d["scope"]),
            outputs=dict(d.get("outputs") or {}),
            workflow=list(d.get("workflow") or []),
            gotchas=list(d.get("gotchas") or []),
            exemplars=list(d.get("exemplars") or []),
            verified_task_ids=list(d.get("verified_task_ids") or []),
            stage_verified_probes=list(d.get("stage_verified_probes") or []),
            parent_ids=list(d.get("parent_ids") or []),
            child_ids=list(d.get("child_ids") or []),
            content_hash=str(d.get("content_hash") or ""),
            legacy_migration_meta=d.get("legacy_migration_meta"),
        )
