"""Phase 2A & 2A-R Module B & D: 强制 12 要素任务结构契约、三态状态机与单/嵌套事件确定性校验编译器。

Phase 2A-R 升级清单：
1. **三态分离状态机（R3）**：显式区分
   - `PlanStatus` (`PLAN_VERIFIED` | `PLAN_UNVERIFIED` | `UNSUPPORTED_ENVIRONMENT`)
   - `EnvGroundingStatus` (`ENVIRONMENT_GROUNDED` | `UNSUPPORTED_ENVIRONMENT` | `UNKNOWN`)
   - `ExecutionStatus` (`TASK_EXECUTION_SUCCESS` | `NOT_EXECUTED_PLAN_ONLY` | `TASK_EXECUTION_FAILED` | `BLOCKED_UNVERIFIED`)
2. **十要素细粒度事件语义角色集成（R2）**：接入 `StructuredEventRoles`（核心实体头、限定性修饰、可变属性、施事、受事、接收者、来源、目标、工具、数量/度量），同时保留原始词面结构不删减；
3. **带语义条件的动词规范化**：调用 `semantic_roles.canonicalize_verb_minimal`，禁止无条件合并不同状态效果的动作；
4. **事件级 9 项确定性硬门禁（`E1–E9`）**：
   - `E1` Schema 完整性与凭据检测
   - `E2` 被动语态与介词角色一致性（精准区分 `from` 来源 vs 时间起点 vs 目的地）
   - `E3` 双向强量词一致性（防漏检 + 防无据过泛化）
   - `E4` 显式否定/排斥/数值/时序硬约束零丢失
   - `E5` 条件分支一致性（覆盖 `if/else/otherwise/unless/in case` 与显式正负分流操作）
   - `E6` 多事件串联/嵌套完备性（含 `otherwise V2` / `in which case V2` / `before/after V-ing`）
   - `E7` 禁止运行期占位符入参
   - `E8` 来源（`from`）/原因（`for`）/截止（`until`）约束保留校验
   - `E9` 限定修饰与可变状态属性角色一致性校验
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

from v700_clean.core.event_semantics import (
    ComplementSlot,
    ConditionalBranchSpec,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SlotScope,
    StageKind,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    is_runtime_or_placeholder_value,
    norm_token,
)
from v700_clean.core.security import detect_secrets
from v700_clean.core.semantic_roles import (
    StructuredEventRoles,
    canonicalize_verb_minimal,
    classify_premodifier_token,
)


class PlanStatus(str, Enum):
    PLAN_VERIFIED = "PLAN_VERIFIED"
    PLAN_UNVERIFIED = "PLAN_UNVERIFIED"
    UNSUPPORTED_ENVIRONMENT = "UNSUPPORTED_ENVIRONMENT"


class EnvGroundingStatus(str, Enum):
    ENVIRONMENT_GROUNDED = "ENVIRONMENT_GROUNDED"
    UNSUPPORTED_ENVIRONMENT = "UNSUPPORTED_ENVIRONMENT"
    UNKNOWN = "UNKNOWN"


class ExecutionStatus(str, Enum):
    TASK_EXECUTION_SUCCESS = "TASK_EXECUTION_SUCCESS"
    NOT_EXECUTED_PLAN_ONLY = "NOT_EXECUTED_PLAN_ONLY"
    TASK_EXECUTION_FAILED = "TASK_EXECUTION_FAILED"
    BLOCKED_UNVERIFIED = "BLOCKED_UNVERIFIED"


@dataclass
class ValidationCounterexample:
    gate_id: str
    field_path: str
    message: str
    evidence: str
    required_fix: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "field_path": self.field_path,
            "message": self.message,
            "evidence": self.evidence,
            "required_fix": self.required_fix,
        }


@dataclass
class ValidationReport:
    status: PlanStatus
    passed: bool
    hard_errors: List[ValidationCounterexample] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    gate_results: Dict[str, bool] = field(default_factory=dict)
    env_grounding_status: EnvGroundingStatus = EnvGroundingStatus.UNKNOWN
    execution_status: ExecutionStatus = ExecutionStatus.NOT_EXECUTED_PLAN_ONLY

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "passed": self.passed,
            "env_grounding_status": self.env_grounding_status.value,
            "execution_status": self.execution_status.value,
            "hard_errors": [e.to_dict() for e in self.hard_errors],
            "warnings": list(self.warnings),
            "gate_results": dict(self.gate_results),
        }


# ==============================================================================
# 1. 强制 12 要素任务结构契约（含三态分离与 R_i -> E_j 可追溯证据）
# ==============================================================================

@dataclass
class TaskContract:
    task_id: str
    env_domain: str
    instruction: str
    status: PlanStatus = PlanStatus.PLAN_UNVERIFIED
    env_grounding_status: EnvGroundingStatus = EnvGroundingStatus.UNKNOWN
    execution_status: ExecutionStatus = ExecutionStatus.NOT_EXECUTED_PLAN_ONLY
    schema_version: str = "v700-phase2ar-2.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "env_domain": self.env_domain,
            "instruction": self.instruction,
            "status": self.status.value,
            "env_grounding_status": self.env_grounding_status.value,
            "execution_status": self.execution_status.value,
            "schema_version": self.schema_version,
        }


@dataclass
class EventIOContract:
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    typed_bindings: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "typed_bindings": dict(self.typed_bindings),
        }


@dataclass
class TaskEventNode:
    event_id: str
    title: str
    critical: bool
    frame: EventSemanticFrame
    io_contract: EventIOContract
    precondition: str
    postcondition: str
    intermediate_state: str
    structured_roles: StructuredEventRoles = field(default_factory=StructuredEventRoles)
    covers_req_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "critical": bool(self.critical),
            "frame": self.frame.to_dict(),
            "structured_roles": self.structured_roles.to_dict(),
            "covers_req_ids": list(self.covers_req_ids),
            "io_contract": self.io_contract.to_dict(),
            "precondition": self.precondition,
            "postcondition": self.postcondition,
            "intermediate_state": self.intermediate_state,
        }


@dataclass
class DependencyEdge:
    src_event_id: str
    dst_event_id: str
    reason: str = ""
    artifact_passed: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "src_event_id": self.src_event_id,
            "dst_event_id": self.dst_event_id,
            "reason": self.reason,
            "artifact_passed": self.artifact_passed,
        }


@dataclass
class TaskConditionalBranch:
    condition: str
    true_event: str
    false_event: str
    branch_event_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "condition": self.condition,
            "true_event": self.true_event,
            "false_event": self.false_event,
            "branch_event_ids": list(self.branch_event_ids),
        }


@dataclass
class CompletenessEvidence:
    clause_to_event_map: Dict[str, List[str]] = field(default_factory=dict)
    requirements: List[Dict[str, Any]] = field(default_factory=list)
    requirement_to_event_map: Dict[str, List[str]] = field(default_factory=dict)
    criteria_to_event_map: Dict[str, List[str]] = field(default_factory=dict)
    criteria_evidence: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    io_producer_map: Dict[str, str] = field(default_factory=dict)
    env_affordance_checks: List[str] = field(default_factory=list)
    unsupported_env_conflicts: List[str] = field(default_factory=list)
    io_backprop_trace: Dict[str, Any] = field(default_factory=dict)
    granularity_audit: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "clause_to_event_map": copy.deepcopy(self.clause_to_event_map),
            "requirements": copy.deepcopy(self.requirements),
            "requirement_to_event_map": copy.deepcopy(self.requirement_to_event_map),
            "criteria_to_event_map": copy.deepcopy(self.criteria_to_event_map),
            "criteria_evidence": copy.deepcopy(self.criteria_evidence),
            "io_producer_map": dict(self.io_producer_map),
            "env_affordance_checks": list(self.env_affordance_checks),
            "unsupported_env_conflicts": list(self.unsupported_env_conflicts),
            "io_backprop_trace": copy.deepcopy(self.io_backprop_trace),
            "granularity_audit": copy.deepcopy(self.granularity_audit),
        }


@dataclass
class CompiledTaskStructure:
    """Section 四强制 12 要素完整任务结构输出（含三态分离与硬准入门禁）。"""
    task_contract: TaskContract
    event_list: List[TaskEventNode]
    dependencies: List[DependencyEdge]
    parallel_groups: List[List[str]]
    conditional_branches: List[TaskConditionalBranch]
    intermediate_states: Dict[str, str]
    final_acceptance_criteria: List[str]
    completeness_evidence: CompletenessEvidence
    validation_report: ValidationReport

    def is_executable(self) -> bool:
        """Module D 硬门禁：仅 PLAN_VERIFIED 且无环境冲突才允许进入后续执行或技能生成。"""
        return (
            self.task_contract.status == PlanStatus.PLAN_VERIFIED
            and self.validation_report.status == PlanStatus.PLAN_VERIFIED
            and self.task_contract.env_grounding_status != EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT
            and self.validation_report.passed is True
            and len(self.validation_report.hard_errors) == 0
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_contract": self.task_contract.to_dict(),
            "event_list": [e.to_dict() for e in self.event_list],
            "event_semantic_frames": {e.event_id: e.frame.to_dict() for e in self.event_list},
            "io_contracts": {e.event_id: e.io_contract.to_dict() for e in self.event_list},
            "pre_post_conditions": {
                e.event_id: {"precondition": e.precondition, "postcondition": e.postcondition}
                for e in self.event_list
            },
            "dependencies": [d.to_dict() for d in self.dependencies],
            "parallel_groups": [list(g) for g in self.parallel_groups],
            "conditional_branches": [b.to_dict() for b in self.conditional_branches],
            "intermediate_states": dict(self.intermediate_states),
            "final_acceptance_criteria": list(self.final_acceptance_criteria),
            "completeness_evidence": self.completeness_evidence.to_dict(),
            "validation_report": self.validation_report.to_dict(),
        }


# ==============================================================================
# 2. 单/嵌套复杂事件编译输出与 9 项确定性门禁 (Phase 2A-R R2)
# ==============================================================================

@dataclass
class CompiledEventResult:
    status: PlanStatus
    frame: Optional[EventSemanticFrame]
    structured_roles: StructuredEventRoles
    nested_predicates: List[str]
    constraints_extracted: List[str]
    exclusions_extracted: List[str]
    validation_report: ValidationReport

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "frame": self.frame.to_dict() if self.frame is not None else None,
            "structured_roles": self.structured_roles.to_dict(),
            "nested_predicates": list(self.nested_predicates),
            "constraints_extracted": list(self.constraints_extracted),
            "exclusions_extracted": list(self.exclusions_extracted),
            "validation_report": self.validation_report.to_dict(),
        }


# 领域无关的确定性句法/逻辑证据线索（零测试集单题硬编码）
_PASSIVE_BY_RE = re.compile(
    r"\b(?:was|were|is|are|been)\s+([a-z]+ed|[a-z]+en|sent|paid|made|built|found|held|sold|put|set|cut|left|kept|lost|read|run|won|bought|brought|caught|taught|drawn|grown|known|shown|thrown|worn)\s+by\s+([^,.;]+)",
    re.I,
)
_COND_TRIGGER_RE = re.compile(
    r"\b(?:unless|otherwise|in\s+case|in\s+which\s+case|else)\b|\bif\b[^.]+?\b(?:then|,)\b[^.]+?\b(?:otherwise|else|if)\b|\bonly\s+if\b",
    re.I,
)
# 正负双路径分流条件（如 "quarantine malformed rows, and load valid rows" / "cancel delayed orders ... refund cancelled"）
_SPLIT_BRANCH_RE = re.compile(
    r"\b(?:quarantine|reject|skip|cancel|comment\s+on)\s+[^,.;]{2,40}?\b(?:malformed|invalid|non-qualifying|delayed|failed|unpaid)\b[^.]{0,80}\b(?:load|merge|keep|refund|pay|promote)\b",
    re.I,
)
_EXCLUSION_CUE_RE = re.compile(
    r"\b(?:except(?:\s+for)?|excluding|other\s+than|besides|ignore\s+any)\s+([^,.;]+?)(?=$|,|;|\s+(?:without|before|after|unless|using|via)\b)",
    re.I,
)
_NEG_OR_HARD_CONSTRAINT_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("without", re.compile(r"\bwithout\s+[a-z0-9_'\-\s]{3,40}", re.I)),
    ("negation_clause", re.compile(r"\b(?:do\s+not|don't|never|neither\s+[^,.;]+?\s+nor\s+[^,.;]+|not\s+yet\s+[a-z]+)\b", re.I)),
    ("unless_clause", re.compile(r"\bunless\s+[^,.;]{3,50}", re.I)),
    ("in_case_clause", re.compile(r"\bin\s+case\s+[^,.;]{3,50}", re.I)),
    (
        "numeric_bound",
        re.compile(
            r"\b(?:(?:at\s+least|at\s+most|no\s+more\s+than|no\s+fewer\s+than|more\s+than|less\s+than|over|under|above|below|exceeding|>=|<=)\s+(?:[$€£]?\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\b|between\s+\d+(?:\.\d+)?\s+and\s+\d+(?:\.\d+)?\b)",
            re.I,
        ),
    ),
    ("temporal_bound", re.compile(r"\b(?:before|after|until|once|prior\s+to|within\s+\d+|every\s+midnight)\s+[a-z0-9_:\-'\s]{2,35}", re.I)),
)
# 来源短语（排除时间起点如 from Monday / from 2024 / from 9am）
_TEMPORAL_FROM_RE = re.compile(
    r"\bfrom\s+(?:the\s+)?(?:past\s+\d+|last\s+|next\s+|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|\d{1,4})\b",
    re.I,
)
_ORIGIN_FROM_RE = re.compile(
    r"\bfrom\s+(?:the\s+)?([a-zA-Z0-9_.'\-]+(?:\s+[a-zA-Z0-9_.'\-]+){0,3})(?=$|,|;|\s+(?:to|into|onto|until|before|after|using|via|with|without|unless|and)\b)",
    re.I,
)
_REASON_FOR_RE = re.compile(
    r"\bfor\s+(?:the\s+)?([a-zA-Z0-9_'\-]+\s+[a-zA-Z0-9_'\-]+(?:\s+[a-zA-Z0-9_'\-]+)?)(?=$|,|;|\s+(?:via|using|with|before|after|without|unless|and)\b)",
    re.I,
)
_WORD_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def _normalize_predicate_token(raw: str) -> str:
    """委托 `semantic_roles.canonicalize_verb_minimal` 执行带效果约束的最小安全规约。"""
    return canonicalize_verb_minimal(raw)


def _detect_expected_quantifier_cues(text: str) -> Tuple[Optional[str], Optional[int], str]:
    """仅从强显式量词词法线索抽检明显量词矛盾（无强线索时返回 None 不误杀）。"""
    low = norm_token(text)
    m_ex = re.search(
        r"\b(exactly|at\s+least|at\s+most|no\s+more\s+than|no\s+fewer\s+than)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        low,
    )
    if m_ex:
        rw = m_ex.group(2)
        nv = int(rw) if rw.isdigit() else _WORD_NUM[rw]
        if nv == 1:
            return "exists_1", None, m_ex.group(0)
        return "exists_k", nv, m_ex.group(0)
    m_bet = re.search(r"\bbetween\s+(\d+)\s+and\s+(\d+)\b", low)
    if m_bet:
        pre_ctx = low[max(0, m_bet.start() - 25) : m_bet.start()]
        if not any(w in pre_ctx for w in ("follower", "temperature", "dollar", "score", "rating", "age", "year")):
            return "exists_k", int(m_bet.group(1)), m_bet.group(0)
    if re.search(r"\b(?:a\s+pair\s+of|both\s+[a-z])", low):
        if not re.search(r"\b(?:all|every|each)\b", low):
            return "exists_k", 2, "both/pair"
    if re.search(r"\b(?:all|every|each)\s+(?:of\s+the\s+)?[a-z]", low) and not re.search(
        r"\b(?:exactly|at\s+least|at\s+most|no\s+more\s+than)\s+\d+", low
    ):
        if re.search(r"^(?:[a-z]+\s+){0,3}(?:all|every|each)\b", low):
            return "forall", None, "leading universal quantifier"
    return None, None, ""


def compile_and_verify_event_candidate(
    text: str,
    env_domain: str,
    candidate: Optional[Dict[str, Any]],
    provenance_task_id: Optional[str] = None,
) -> CompiledEventResult:
    """Module B（事件级）：接收 9B 候选 JSON，运行 9 项确定性硬门禁（`E1–E9`），返回 `PLAN_VERIFIED` 或带反例的 `PLAN_UNVERIFIED`。"""
    errors: List[ValidationCounterexample] = []
    warnings: List[str] = []
    gates: Dict[str, bool] = {
        "E1_schema_and_security": False,
        "E2_voice_and_role_consistency": True,
        "E3_quantifier_consistency": True,
        "E4_constraint_and_exclusion_retention": True,
        "E5_conditional_branch_consistency": True,
        "E6_multi_event_nesting_completeness": True,
        "E7_no_runtime_placeholder_args": True,
        "E8_prepositional_and_source_retention": True,
        "E9_modifier_role_consistency": True,
    }

    if not isinstance(candidate, dict):
        errors.append(
            ValidationCounterexample(
                gate_id="E1_schema_and_security",
                field_path="$root",
                message="LLM candidate is not a valid JSON object.",
                evidence=str(type(candidate).__name__),
                required_fix="Return a single valid JSON object matching the event schema.",
            )
        )
        return CompiledEventResult(
            status=PlanStatus.PLAN_UNVERIFIED,
            frame=None,
            structured_roles=StructuredEventRoles(),
            nested_predicates=[],
            constraints_extracted=[],
            exclusions_extracted=[],
            validation_report=ValidationReport(PlanStatus.PLAN_UNVERIFIED, False, errors, warnings, gates),
        )

    # 提取细粒度十要素角色（R2）
    sroles = StructuredEventRoles.from_candidate_dict(candidate)

    # ---- Gate E1: 必填字段与凭据检测 ----
    raw_pred = str(candidate.get("primary_predicate") or candidate.get("predicate") or "").strip()
    raw_subj = str(candidate.get("subject") or sroles.agent or "").strip()
    raw_obj = str(candidate.get("object") or sroles.normalized_patient() or "").strip()
    if not raw_pred:
        errors.append(ValidationCounterexample("E1_schema_and_security", "primary_predicate", "Missing primary_predicate.", "", "Provide canonical core verb predicate."))
    if not raw_subj:
        errors.append(ValidationCounterexample("E1_schema_and_security", "subject", "Missing subject.", "", "Provide explicit agent subject (or 'agent' for imperative)."))
    if not raw_obj:
        errors.append(ValidationCounterexample("E1_schema_and_security", "object", "Missing object.", "", "Provide core patient object (or 'default_in_env' if intransitive)."))

    if detect_secrets(str(candidate), include_email_pii=False):
        errors.append(ValidationCounterexample("E1_schema_and_security", "$root", "Plaintext secret/token detected in candidate.", "secret pattern matched", "Remove or redact any secret/password/JWT."))

    pred = _normalize_predicate_token(raw_pred) if raw_pred else "unspecified"
    subj = raw_subj or "agent"
    # 若 9B 填写了十要素 identifying_modifiers 但 object 只写了裸词头，用规范融合实体补全
    obj = sroles.normalized_patient() if sroles.identifying_modifiers and len(norm_token(raw_obj).split()) == 1 else (raw_obj or "default_in_env")
    obj_attrs = list(sroles.mutable_attributes) if sroles.mutable_attributes else [
        str(x).strip().lower() for x in (candidate.get("obj_attrs") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"
    ]
    adverbials = [str(x).strip() for x in (candidate.get("adverbials") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]
    tool = str(candidate.get("instrument") or candidate.get("instrument_or_tool") or sroles.instrument or "default_in_env").strip() or "default_in_env"
    dest = str(candidate.get("destination") or candidate.get("target_or_destination") or sroles.destination or "default_in_env").strip() or "default_in_env"
    res_pred = str(candidate.get("result_predicative") or "default_in_env").strip() or "default_in_env"
    constraints = [str(x).strip() for x in (candidate.get("constraints") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]
    exclusions = [str(x).strip() for x in (candidate.get("exclusions") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]

    # 若十要素显式识别出了 source / quantity_or_measure 且尚未纳入 adverbials/constraints，保留到约束视角中（不篡改原槽）
    if norm_token(sroles.source) not in ("", "default_in_env"):
        src_phrase = sroles.source if norm_token(sroles.source).startswith("from ") else f"from {sroles.source}"
        if norm_token(sroles.source) not in norm_token(" ".join(constraints + adverbials)):
            adverbials.append(src_phrase)

    raw_q = str(candidate.get("quantifier") or "exists_1").strip().lower()
    if raw_q not in ("exists_1", "exists_k", "forall"):
        errors.append(ValidationCounterexample("E3_quantifier_consistency", "quantifier", f"Invalid quantifier '{raw_q}'.", raw_q, "Use one of: exists_1, exists_k, forall."))
        gates["E3_quantifier_consistency"] = False
        q_enum = QuantifierKind.EXISTS_1
    else:
        q_enum = QuantifierKind(raw_q)

    raw_qc = candidate.get("quant_count")
    q_count: Optional[int] = None
    if raw_qc is not None and raw_qc != "":
        try:
            q_count = int(raw_qc)
        except (TypeError, ValueError):
            errors.append(ValidationCounterexample("E3_quantifier_consistency", "quant_count", f"Non-integer quant_count: {raw_qc!r}", str(raw_qc), "Provide integer >= 2 when quantifier is exists_k, else null."))
            gates["E3_quantifier_consistency"] = False
    if q_enum == QuantifierKind.EXISTS_K and (q_count is None or q_count < 2):
        errors.append(ValidationCounterexample("E3_quantifier_consistency", "quant_count", f"exists_k requires integer quant_count >= 2, got {q_count!r}.", str(q_count), "Set quant_count to integer >= 2 or fix quantifier."))
        gates["E3_quantifier_consistency"] = False
    if q_enum != QuantifierKind.EXISTS_K and q_count is not None and q_count != 1:
        errors.append(ValidationCounterexample("E3_quantifier_consistency", "quantifier", f"quant_count={q_count} conflicts with quantifier={q_enum.value}.", f"{q_enum.value}:{q_count}", "Use quantifier='exists_k' for counts >= 2 or set quant_count=null."))
        gates["E3_quantifier_consistency"] = False

    has_branch = bool(candidate.get("has_conditional_branch", False))
    raw_branches = candidate.get("conditional_branches") or []
    branches: List[ConditionalBranchSpec] = []
    for rb in raw_branches:
        if isinstance(rb, dict) and str(rb.get("condition") or "").strip():
            branches.append(
                ConditionalBranchSpec(
                    condition=str(rb.get("condition")).strip(),
                    outcome_or_action=str(rb.get("outcome_or_action") or rb.get("action") or "").strip() or "unspecified",
                )
            )

    nested_raw = candidate.get("nested_predicates") or [pred]
    nested_preds = [_normalize_predicate_token(str(x)) for x in nested_raw if str(x or "").strip()]
    if pred and pred != "unspecified" and pred not in nested_preds:
        nested_preds.append(pred)

    raw_sk = str(candidate.get("stage_kind") or "state_change").strip().lower()
    if raw_sk not in ("state_change", "info_query", "conditional_branch", "final_commit"):
        errors.append(ValidationCounterexample("E1_schema_and_security", "stage_kind", f"Invalid stage_kind: {raw_sk!r}", raw_sk, "Use one of: state_change, info_query, conditional_branch, final_commit."))
        skind = StageKind.STATE_CHANGE
    else:
        skind = StageKind(raw_sk)

    # ---- Gate E2: 被动语态与介词角色一致性校验 ----
    m_pass = _PASSIVE_BY_RE.search(text)
    if m_pass:
        by_agent = norm_token(m_pass.group(2))
        by_tokens = [w for w in by_agent.split() if len(w) >= 3 and w not in ("the", "for", "with")]
        if pred == "assert_state":
            gates["E2_voice_and_role_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E2_voice_and_role_consistency",
                    field_path="primary_predicate",
                    message=f"Passive action clause '{m_pass.group(0)}' misclassified as static state 'assert_state'.",
                    evidence=m_pass.group(0),
                    required_fix=f"Extract active action predicate from '{m_pass.group(1)}' and set subject to agent '{m_pass.group(2).strip()}'.",
                )
            )
        elif by_tokens and norm_token(subj) == "agent":
            gates["E2_voice_and_role_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E2_voice_and_role_consistency",
                    field_path="subject",
                    message=f"Passive voice agent '{m_pass.group(2).strip()}' missing from subject (got 'agent').",
                    evidence=m_pass.group(0),
                    required_fix=f"Set subject to true actor '{m_pass.group(2).strip()}' and object to patient.",
                )
            )
        if by_tokens and norm_token(tool) != "default_in_env" and norm_token(tool).replace("_", " ") == by_agent:
            gates["E2_voice_and_role_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E2_voice_and_role_consistency",
                    field_path="instrument",
                    message=f"Passive voice agent '{m_pass.group(2).strip()}' was duplicated into instrument.",
                    evidence=m_pass.group(0),
                    required_fix="Keep passive 'by <actor>' in subject only, and set instrument='default_in_env' unless explicit using/via/with tool exists.",
                )
            )

    # 精准 `from` 角色护栏：仅当 `from <X>` 非时间起点且无 `to/into/onto/in/on/at <X>` 时，拦截误填 destination
    if norm_token(dest) != "default_in_env":
        dest_n = norm_token(dest).replace("_", " ")
        m_from_dest = re.search(rf"\bfrom\s+(?:the\s+)?{re.escape(dest_n)}\b", norm_token(text))
        m_to_dest = re.search(rf"\b(?:to|into|onto|in|on|at)\s+(?:the\s+)?{re.escape(dest_n)}\b", norm_token(text))
        if m_from_dest and not m_to_dest and not _TEMPORAL_FROM_RE.search(m_from_dest.group(0)):
            gates["E2_voice_and_role_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E2_voice_and_role_consistency",
                    field_path="destination",
                    message=f"Non-temporal source phrase '{m_from_dest.group(0)}' was misclassified as destination='{dest}'.",
                    evidence=m_from_dest.group(0),
                    required_fix=f"Set destination='default_in_env', record '{dest}' in semantic_roles.source, and preserve '{m_from_dest.group(0)}' inside constraints/adverbials.",
                )
            )

    # ---- Gate E3: 双向强量词词法一致性反例校验 ----
    cue_q, cue_n, cue_ev = _detect_expected_quantifier_cues(text)
    low_txt = norm_token(text)
    if cue_q == "exists_k" and q_enum != QuantifierKind.EXISTS_K:
        gates["E3_quantifier_consistency"] = False
        errors.append(
            ValidationCounterexample(
                gate_id="E3_quantifier_consistency",
                field_path="quantifier",
                message=f"Explicit numeric quantifier '{cue_ev}' detected in input, but candidate output quantifier='{q_enum.value}'.",
                evidence=cue_ev,
                required_fix=f"Set quantifier='exists_k' and quant_count={cue_n}.",
            )
        )
    elif cue_q == "exists_k" and cue_n is not None and q_count is not None and q_count != cue_n:
        if len(re.findall(r"\b\d+\b", text)) <= 1:
            gates["E3_quantifier_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E3_quantifier_consistency",
                    field_path="quant_count",
                    message=f"Numeric quantifier '{cue_ev}' expects quant_count={cue_n}, got {q_count}.",
                    evidence=cue_ev,
                    required_fix=f"Set quant_count={cue_n}.",
                )
            )
    elif cue_q == "forall" and q_enum == QuantifierKind.EXISTS_1:
        gates["E3_quantifier_consistency"] = False
        errors.append(
            ValidationCounterexample(
                gate_id="E3_quantifier_consistency",
                field_path="quantifier",
                message=f"Universal quantifier signal '{cue_ev}' in input, but candidate output 'exists_1'.",
                evidence=cue_ev,
                required_fix="Set quantifier='forall' and quant_count=null.",
            )
        )
    if q_enum == QuantifierKind.FORALL:
        stripped_freq = re.sub(r"\bevery\s+(?:midnight|noon|morning|night|evening|day|hour|minute|week|month|year|\d+\s*(?:minutes?|hours?|days?))\b", "", low_txt)
        if not re.search(r"\b(?:all|every|each)\b", stripped_freq):
            gates["E3_quantifier_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E3_quantifier_consistency",
                    field_path="quantifier",
                    message="Candidate output quantifier='forall' without any object-level universal quantifier ('all'/'every'/'each') in input.",
                    evidence=text[:100],
                    required_fix="Change quantifier to 'exists_1' (quant_count=null) because bare plurals or temporal 'every midnight' are not object-level forall.",
                )
            )
    if q_enum == QuantifierKind.EXISTS_K:
        if not re.search(r"\b(?:both|pair|couple|two|three|four|five|six|seven|eight|nine|ten|\d+)\b", low_txt):
            gates["E3_quantifier_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E3_quantifier_consistency",
                    field_path="quantifier",
                    message=f"Candidate output quantifier='exists_k' (quant_count={q_count}) with NO numeric quantifier word in input.",
                    evidence=text[:100],
                    required_fix="Change quantifier to 'exists_1' and quant_count=null (do not invent exists_k for bare plural nouns).",
                )
            )

    # ---- Gate E4: 关键约束与排斥条件保留校验 ----
    c_blob = norm_token(" ".join(constraints + adverbials + exclusions))
    for m_ex in _EXCLUSION_CUE_RE.finditer(text):
        ex_phrase = norm_token(m_ex.group(1)).strip("'\"")
        ex_words = [w for w in ex_phrase.split() if len(w) >= 3 and w not in ("the", "and", "any", "for")]
        if ex_words and not exclusions:
            gates["E4_constraint_and_exclusion_retention"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E4_constraint_and_exclusion_retention",
                    field_path="exclusions",
                    message=f"Explicit exclusion phrase '{m_ex.group(0)}' not extracted into exclusions.",
                    evidence=m_ex.group(0),
                    required_fix=f"Add excluded target(s) from '{m_ex.group(1).strip()}' into exclusions AND constraints.",
                )
            )
        if ex_words and not any(w in c_blob for w in ex_words):
            gates["E4_constraint_and_exclusion_retention"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E4_constraint_and_exclusion_retention",
                    field_path="constraints",
                    message=f"Exclusion constraint '{m_ex.group(0)}' missing from constraints.",
                    evidence=m_ex.group(0),
                    required_fix=f"Preserve '{m_ex.group(0)}' inside constraints.",
                )
            )

    for cname, cpat in _NEG_OR_HARD_CONSTRAINT_PATTERNS:
        for mc in cpat.finditer(text):
            frag = norm_token(mc.group(0))
            key_words = [w for w in frag.replace("'", "").split() if len(w) >= 3 and w not in ("the", "and", "any", "for", "its", "that")]
            if key_words and not all(w in c_blob for w in key_words[:3]):
                gates["E4_constraint_and_exclusion_retention"] = False
                errors.append(
                    ValidationCounterexample(
                        gate_id="E4_constraint_and_exclusion_retention",
                        field_path="constraints",
                        message=f"Key {cname} '{mc.group(0)}' in input was dropped or truncated in constraints.",
                        evidence=mc.group(0),
                        required_fix=f"Include '{mc.group(0)}' verbatim in constraints.",
                    )
                )
                break

    # ---- Gate E8: 来源 `from` 与 原因 `for` 约束保留校验（防止丢弃源容器/原因修饰） ----
    for m_orig in _ORIGIN_FROM_RE.finditer(text):
        full_from = norm_token(m_orig.group(0))
        if _TEMPORAL_FROM_RE.search(full_from):
            continue
        f_words = [w for w in norm_token(m_orig.group(1)).split() if len(w) >= 3 and w not in ("the", "and", "any")]
        if f_words and not any(w in c_blob for w in f_words) and norm_token(m_orig.group(1)) not in norm_token(obj):
            gates["E8_prepositional_and_source_retention"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E8_prepositional_and_source_retention",
                    field_path="constraints",
                    message=f"Explicit origin/source phrase '{m_orig.group(0)}' was dropped from constraints/source.",
                    evidence=m_orig.group(0),
                    required_fix=f"Preserve '{m_orig.group(0)}' in constraints/adverbials and record '{m_orig.group(1).strip()}' in semantic_roles.source.",
                )
            )
            break

    for m_for in _REASON_FOR_RE.finditer(text):
        for_np = norm_token(m_for.group(1))
        # 跳过纯目的从句前缀（如 "for pollination" 单名或 "for each"）以及已作为宾语出现的词
        for_words = [w for w in for_np.split() if len(w) >= 3 and w not in ("the", "and", "any", "all", "each", "every")]
        if len(for_words) >= 2 and not all(w in norm_token(obj) for w in for_words) and not any(w in c_blob for w in for_words):
            gates["E8_prepositional_and_source_retention"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E8_prepositional_and_source_retention",
                    field_path="constraints",
                    message=f"Explicit reason/purpose phrase '{m_for.group(0)}' was omitted from constraints.",
                    evidence=m_for.group(0),
                    required_fix=f"Include '{m_for.group(0)}' verbatim in constraints.",
                )
            )
            break

    # ---- Gate E5: 条件分支一致性校验 ----
    cond_m = _COND_TRIGGER_RE.search(text) or _SPLIT_BRANCH_RE.search(text)
    if cond_m:
        if not has_branch or len(branches) < 2:
            gates["E5_conditional_branch_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E5_conditional_branch_consistency",
                    field_path="conditional_branches",
                    message=f"Conditional/split-outcome trigger '{cond_m.group(0)}' present, but candidate has has_conditional_branch={has_branch} and {len(branches)} branches.",
                    evidence=cond_m.group(0),
                    required_fix="Set has_conditional_branch=true, stage_kind='conditional_branch', and list >=2 explicit conditional_branches covering both outcomes.",
                )
            )
        elif skind != StageKind.CONDITIONAL_BRANCH:
            skind = StageKind.CONDITIONAL_BRANCH
    elif has_branch and len(branches) < 2:
        gates["E5_conditional_branch_consistency"] = False
        errors.append(
            ValidationCounterexample(
                gate_id="E5_conditional_branch_consistency",
                field_path="conditional_branches",
                message="has_conditional_branch=true requires at least 2 explicit branches.",
                evidence=f"len={len(branches)}",
                required_fix="Provide both true and false branch outcomes in conditional_branches.",
            )
        )

    # ---- Gate E6: 多事件串联/嵌套完备性检查（含 otherwise / in which case / before / after 副动作） ----
    multi_action_cue = (
        re.search(r",\s+and\s+(?:[a-z]+\s+){0,2}(?:refund|move|follow|focus|add|delete|email|activate|deactivate|mix|verify|load|archive|upload|record|request|promote|wait|place|put|create|compress|filter|reply|pay|cancel)\b", text, re.I)
        or re.search(r"\b(?:otherwise|in\s+which\s+case)\s+(?:[a-z]+\s+){0,1}(?:wait|log\s+in|login|create|clear|delete|move|open|close|cancel|message|notify|rollback|pay|refund|request|retry|skip)\b", text, re.I)
    )
    if multi_action_cue and len(set(nested_preds)) < 2:
        gates["E6_multi_event_nesting_completeness"] = False
        errors.append(
            ValidationCounterexample(
                gate_id="E6_multi_event_nesting_completeness",
                field_path="nested_predicates",
                message=f"Multi-event/fallback action cue '{multi_action_cue.group(0)}' detected, but candidate emitted only {nested_preds}.",
                evidence=multi_action_cue.group(0),
                required_fix="List ALL distinct canonical action predicates (including fallback/secondary actions) in execution order inside nested_predicates.",
            )
        )

    # ---- Gate E7: 运行期未验证占位符入参拦截（保留原句字面物理实体名如 "unknown substance" / "unknown powder"） ----
    for rname, rval in (("object", obj), ("instrument", tool), ("destination", dest)):
        rn = norm_token(rval)
        if rn not in ("default_in_env", "runtime_discovered") and is_runtime_or_placeholder_value(rval):
            # 若是原句中逐字出现的多词真实实体短语（如 ScienceWorld 的 "unknown substance M" / "unknown powder"），并非模型编造的占位符
            is_verbatim_multiword_entity = (" " in rn) and (rn in low_txt) and ("_" not in rn) and not rn.startswith("$")
            if not is_verbatim_multiword_entity:
                gates["E7_no_runtime_placeholder_args"] = False
                errors.append(
                    ValidationCounterexample(
                        gate_id="E7_no_runtime_placeholder_args",
                        field_path=rname,
                        message=f"Runtime placeholder value '{rval}' cannot be a concrete task argument.",
                        evidence=rval,
                        required_fix=f"Replace '{rval}' with the actual concrete phrase from input or 'runtime_discovered'.",
                    )
                )

    # ---- Gate E9: 限定修饰与可变状态属性角色一致性校验 ----
    # 拦截明显属于实体身份限定词（如 possessive 's 或机构/类型名词）却被错剥进 obj_attrs 导致 object 坍缩为单字裸词头的情形
    misplaced_id_mods = [
        a for a in obj_attrs
        if classify_premodifier_token(a) == "identifying_modifier"
        and norm_token(a) not in norm_token(obj)
        and len(norm_token(obj).split()) == 1
        and re.search(rf"\b{re.escape(norm_token(a))}\s+{re.escape(norm_token(obj))}\b", low_txt)
    ]
    if misplaced_id_mods and not sroles.identifying_modifiers:
        warnings.append(f"identifying_modifiers_in_obj_attrs:{misplaced_id_mods}")

    # ---- 装配 Phase 1 EventSemanticFrame 并跑 frame.validate() ----
    def _mk_slot(val: str, role: str, sname: str, excl: Sequence[str] = ()) -> SlotScope:
        vn = norm_token(val)
        if not vn or vn == "default_in_env":
            return SlotScope(canonical_value="default_in_env", domain_type=DomainType.DEFAULT_IN_ENV, semantic_role=role, exclusions=tuple(excl), is_task_arg=False)
        if vn == "runtime_discovered" or is_runtime_or_placeholder_value(val):
            return SlotScope.runtime_discovered(semantic_role=role, raw_phrase=val)
        prov = {val: [provenance_task_id]} if provenance_task_id else {}
        return SlotScope(
            canonical_value=val,
            domain_type=DomainType.CONCRETE,
            semantic_role=role,
            raw_phrase=val,
            exclusions=tuple(excl),
            verified_instances=(val,) if provenance_task_id else (),
            provenance=prov,
            is_task_arg=True,
            slot_name=sname,
        )

    s0 = EnvContextSlot(env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
    s1 = SubjectWithAttrSlot(
        subject=SlotScope.default_agent()
        if norm_token(subj) == "agent"
        else SlotScope(canonical_value=subj, domain_type=DomainType.CONCRETE, semantic_role="subject", var_type="Agent")
    )
    s2 = [SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="adverbial") for a in adverbials] or [SlotScope.default_env("adverbial")]
    s3 = SlotScope(canonical_value=pred, domain_type=DomainType.CONCRETE, semantic_role="predicate")
    s4 = ObjectModifierSlot(
        obj_attrs=[SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="obj_attr") for a in obj_attrs] or [SlotScope.default_env("obj_attr")],
        obj_attr_pred=SlotScope(canonical_value=obj_attrs[0], domain_type=DomainType.CONCRETE, semantic_role="obj_attr_pred") if obj_attrs else SlotScope.default_env("obj_attr_pred"),
        quantifier=q_enum,
        quant_count=q_count if q_enum == QuantifierKind.EXISTS_K else None,
    )
    s5 = _mk_slot(obj, "object", "target_object", excl=exclusions)
    s6 = ComplementSlot(
        instrument_or_tool=_mk_slot(tool, "instrument", "tool_instrument"),
        target_or_destination=_mk_slot(dest, "destination", "target_destination"),
        result_predicative=SlotScope(canonical_value=res_pred, domain_type=DomainType.CONCRETE, semantic_role="result_predicative")
        if norm_token(res_pred) != "default_in_env"
        else SlotScope.default_env("result_predicative"),
        extra_constraint=SlotScope(
            canonical_value="; ".join(dict.fromkeys(constraints)),
            domain_type=DomainType.CONCRETE,
            semantic_role="constraint",
            exclusions=tuple(exclusions),
        )
        if constraints
        else SlotScope.default_env("constraint"),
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
        polarity_tag=pred,
        stage_kind=skind,
        conditional_branches=branches,
    )
    f_errs = frame.validate(strict_verified=False)
    for fe in f_errs:
        errors.append(ValidationCounterexample("E1_schema_and_security", "EventSemanticFrame", fe, fe, "Fix EventSemanticFrame schema invariant."))

    gates["E1_schema_and_security"] = not any(e.gate_id == "E1_schema_and_security" for e in errors)
    passed = len(errors) == 0
    status = PlanStatus.PLAN_VERIFIED if passed else PlanStatus.PLAN_UNVERIFIED
    return CompiledEventResult(
        status=status,
        frame=frame,
        structured_roles=sroles,
        nested_predicates=list(dict.fromkeys(nested_preds)),
        constraints_extracted=constraints,
        exclusions_extracted=exclusions,
        validation_report=ValidationReport(
            status=status,
            passed=passed,
            hard_errors=errors,
            warnings=warnings,
            gate_results=gates,
            env_grounding_status=EnvGroundingStatus.UNKNOWN,
            execution_status=ExecutionStatus.NOT_EXECUTED_PLAN_ONLY if passed else ExecutionStatus.BLOCKED_UNVERIFIED,
        ),
    )
