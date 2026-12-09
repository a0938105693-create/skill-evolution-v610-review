"""Phase 2A Module B & D: 强制 12 要素任务结构契约与单/嵌套事件确定性校验编译器。

复用 Phase 1 确定性内核（`event_semantics.py`, `security.py`）：
1. 定义完整的 12 要素任务输出结构（`CompiledTaskStructure`）与 `PlanStatus` (`PLAN_VERIFIED` / `PLAN_UNVERIFIED`)；
2. 实现单/嵌套复杂事件的确定性编译与 7 项硬门禁校验（`compile_and_verify_event_candidate`）：
   - Gate E1: `EventSemanticFrame` Schema 完整性与凭据检测
   - Gate E2: 被动语态与主宾角色一致性（拦截 `"was <v-ed> by <agent>"` 把受事错判为主语或误判为 `assert_state`）
   - Gate E3: 量词与具体数量一致性（`all/every/each -> forall`、`exactly/at least/at most N / both / pair -> exists_k`）
   - Gate E4: 关键约束与排斥条件保留（检测原句显式 `except/excluding/without/do not/unless/before/after/at least/at most/between/neither...nor` 是否在候选中遗漏）
   - Gate E5: 条件分支一致性（原句含 `if...else/otherwise`, `unless`, `in case` 时必须有 `>=2` 分支且 `stage_kind=conditional_branch`）
   - Gate E6: 多事件嵌套完备性（原句含多动作串联时 `nested_predicates` 不得坍缩为单谓词）
   - Gate E7: 禁止运行期未验证占位符入参（Requirement 5）
3. 所有错误均以结构化 `ValidationCounterexample` 输出，供 Module C (`plan_feedback.py`) 执行有据定点修订。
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


class PlanStatus(str, Enum):
    PLAN_VERIFIED = "PLAN_VERIFIED"
    PLAN_UNVERIFIED = "PLAN_UNVERIFIED"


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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "passed": self.passed,
            "hard_errors": [e.to_dict() for e in self.hard_errors],
            "warnings": list(self.warnings),
            "gate_results": dict(self.gate_results),
        }


# ==============================================================================
# 1. 强制 12 要素任务结构契约 (Section 四)
# ==============================================================================

@dataclass
class TaskContract:
    task_id: str
    env_domain: str
    instruction: str
    status: PlanStatus = PlanStatus.PLAN_UNVERIFIED
    schema_version: str = "v700-phase2a-1.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "env_domain": self.env_domain,
            "instruction": self.instruction,
            "status": self.status.value,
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "critical": bool(self.critical),
            "frame": self.frame.to_dict(),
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
    criteria_to_event_map: Dict[str, List[str]] = field(default_factory=dict)
    io_producer_map: Dict[str, str] = field(default_factory=dict)
    env_affordance_checks: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "clause_to_event_map": copy.deepcopy(self.clause_to_event_map),
            "criteria_to_event_map": copy.deepcopy(self.criteria_to_event_map),
            "io_producer_map": dict(self.io_producer_map),
            "env_affordance_checks": list(self.env_affordance_checks),
        }


@dataclass
class CompiledTaskStructure:
    """Section 四强制 12 要素完整任务结构输出。"""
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
        """Module D 硬门禁：仅 PLAN_VERIFIED 允许进入后续执行或技能生成。"""
        return (
            self.task_contract.status == PlanStatus.PLAN_VERIFIED
            and self.validation_report.status == PlanStatus.PLAN_VERIFIED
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
# 2. 单/嵌套复杂事件编译输出与 7 项确定性门禁 (Phase 2A-A)
# ==============================================================================

@dataclass
class CompiledEventResult:
    status: PlanStatus
    frame: Optional[EventSemanticFrame]
    nested_predicates: List[str]
    constraints_extracted: List[str]
    exclusions_extracted: List[str]
    validation_report: ValidationReport

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "frame": self.frame.to_dict() if self.frame is not None else None,
            "nested_predicates": list(self.nested_predicates),
            "constraints_extracted": list(self.constraints_extracted),
            "exclusions_extracted": list(self.exclusions_extracted),
            "validation_report": self.validation_report.to_dict(),
        }


# 领域无关的确定性句法/逻辑证据线索（仅用于校验 LLM 候选是否漏掉显式结构，绝不硬编码单题答案）
_PASSIVE_BY_RE = re.compile(
    r"\b(?:was|were|is|are|been)\s+([a-z]+ed|[a-z]+en|sent|paid|made|built|found|held|sold|put|set|cut|left|kept|lost|read|run|won|bought|brought|caught|taught|drawn|grown|known|shown|thrown|worn)\s+by\s+([^,.;]+)",
    re.I,
)
_COND_TRIGGER_RE = re.compile(
    r"\b(?:unless|otherwise|in\s+case|in\s+which\s+case|else)\b|\bif\b[^.]+?\b(?:then|,)\b[^.]+?\b(?:otherwise|else|if)\b",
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
_WORD_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def _normalize_predicate_token(raw: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", norm_token(raw)).strip("_")
    # 对齐 Phase 1B (`semantic_parser.py` _VERB_LEMMA_MAP) 规范事件谓词本体（通用英语动词同义规约，零测试集硬编码）
    aliases = {
        "put": "move",
        "place": "move",
        "store": "move",
        "insert": "move",
        "deposit": "move",
        "scoop": "move",
        "find": "locate",
        "fetch": "retrieve",
        "get": "retrieve",
        "receive": "retrieve",
        "obtain": "retrieve",
        "pick": "pick_up",
        "grab": "pick_up",
        "collect": "pick_up",
        "gather": "pick_up",
        "harvest": "pick_up",
        "focus": "focus_on",
        "log_in": "login",
        "log_into": "login",
        "sign_in": "login",
        "log_out": "logout",
        "sign_out": "logout",
        "turn_off": "deactivate",
        "switch_off": "deactivate",
        "turn_on": "activate",
        "switch_on": "activate",
        "compute": "calculate",
        "reimburse": "refund",
        "forward": "send",
        "transmit": "send",
        "moisten": "water",
        "saturate": "water",
        "purge": "delete",
        "erase": "delete",
        "append": "add",
        "check": "inspect",
        "weigh": "measure",
        "stir": "mix",
        "siphon": "pour",
        "rinse": "clean",
        "alert": "notify",
        "silence": "mute",
        "text": "message",
        "spawn": "create",
    }
    return aliases.get(s, s)


def _detect_expected_quantifier_cues(text: str) -> Tuple[Optional[str], Optional[int], str]:
    """仅从强显式量词词法线索抽检明显量词矛盾（无强线索时返回 None 不误杀）。"""
    low = norm_token(text)
    # 明确 exact/at least/at most/no more than/no fewer than/between N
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
        # 仅当不是 follower_count / 数值属性区间时才作为对象量词提示
        pre_ctx = low[max(0, m_bet.start() - 25) : m_bet.start()]
        if not any(w in pre_ctx for w in ("follower", "temperature", "dollar", "score", "rating", "age", "year")):
            return "exists_k", int(m_bet.group(1)), m_bet.group(0)
    if re.search(r"\b(?:a\s+pair\s+of|both\s+[a-z])", low):
        # 若句中同时含 "all" 或 "every" 不强制覆盖
        if not re.search(r"\b(?:all|every|each)\b", low):
            return "exists_k", 2, "both/pair"
    if re.search(r"\b(?:all|every|each)\s+(?:of\s+the\s+)?[a-z]", low) and not re.search(
        r"\b(?:exactly|at\s+least|at\s+most|no\s+more\s+than)\s+\d+", low
    ):
        # 检查是否只是次级从句的 "all"（如 "in chronological order" 不会触发；若句首动词直带 all/every 则强信号）
        if re.search(r"^(?:[a-z]+\s+){0,3}(?:all|every|each)\b", low):
            return "forall", None, "leading universal quantifier"
    return None, None, ""


def compile_and_verify_event_candidate(
    text: str,
    env_domain: str,
    candidate: Optional[Dict[str, Any]],
    provenance_task_id: Optional[str] = None,
) -> CompiledEventResult:
    """Module B（事件级）：接收 9B 候选 JSON，运行 7 项确定性硬门禁，返回 `PLAN_VERIFIED` 或带反例的 `PLAN_UNVERIFIED`。"""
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
            nested_predicates=[],
            constraints_extracted=[],
            exclusions_extracted=[],
            validation_report=ValidationReport(PlanStatus.PLAN_UNVERIFIED, False, errors, warnings, gates),
        )

    # ---- Gate E1: 必填字段与凭据检测 ----
    raw_pred = str(candidate.get("primary_predicate") or candidate.get("predicate") or "").strip()
    raw_subj = str(candidate.get("subject") or "").strip()
    raw_obj = str(candidate.get("object") or "").strip()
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
    obj = raw_obj or "default_in_env"
    obj_attrs = [str(x).strip() for x in (candidate.get("obj_attrs") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]
    adverbials = [str(x).strip() for x in (candidate.get("adverbials") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]
    tool = str(candidate.get("instrument") or candidate.get("instrument_or_tool") or "default_in_env").strip() or "default_in_env"
    dest = str(candidate.get("destination") or candidate.get("target_or_destination") or "default_in_env").strip() or "default_in_env"
    res_pred = str(candidate.get("result_predicative") or "default_in_env").strip() or "default_in_env"
    constraints = [str(x).strip() for x in (candidate.get("constraints") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]
    exclusions = [str(x).strip() for x in (candidate.get("exclusions") or []) if str(x or "").strip() and norm_token(x) != "default_in_env"]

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
        # 自动拦截不一致：例如 quantifier="exists_1" 但 quant_count=3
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

    # ---- Gate E2: 被动语态与角色一致性校验 ----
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
        # 被动语态 `by <actor>` 不得被重复或错填入 instrument！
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

    # 通用介词角色护栏：`from <source>` 是来源，不是 destination！
    if norm_token(dest) != "default_in_env":
        dest_n = norm_token(dest).replace("_", " ")
        m_from_dest = re.search(rf"\bfrom\s+(?:the\s+)?{re.escape(dest_n)}\b", norm_token(text))
        m_to_dest = re.search(rf"\b(?:to|into|onto|in|on|at)\s+(?:the\s+)?{re.escape(dest_n)}\b", norm_token(text))
        if m_from_dest and not m_to_dest:
            gates["E2_voice_and_role_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E2_voice_and_role_consistency",
                    field_path="destination",
                    message=f"Source phrase '{m_from_dest.group(0)}' was misclassified as destination='{dest}'.",
                    evidence=m_from_dest.group(0),
                    required_fix=f"Set destination='default_in_env' and preserve '{m_from_dest.group(0)}' inside constraints/adverbials.",
                )
            )

    # ---- Gate E3: 强量词词法一致性反例校验（双向：既防漏检也防无据过泛化！） ----
    cue_q, cue_n, cue_ev = _detect_expected_quantifier_cues(text)
    low_txt = norm_token(text)
    if cue_q == "exists_k" and q_enum != QuantifierKind.EXISTS_K:
        # 若原句既有 all 又有 exactly N（如审稿人例句 S141），优先 exists_k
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
        # 仅在只有一个显式数字且与 cue_n 矛盾时触发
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
    # 反向门禁：原句无任何全称词（或仅是时间频率 every midnight/day/hour/week），不得错判 forall！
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
    # 反向门禁：原句无任何显式 >=2 数量词（both/pair/two..ten/\d+），不得凭空捏造 exists_k！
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
            if key_words and not any(w in c_blob for w in key_words[:3]):
                gates["E4_constraint_and_exclusion_retention"] = False
                errors.append(
                    ValidationCounterexample(
                        gate_id="E4_constraint_and_exclusion_retention",
                        field_path="constraints",
                        message=f"Key {cname} '{mc.group(0)}' in input was dropped from constraints.",
                        evidence=mc.group(0),
                        required_fix=f"Include '{mc.group(0)}' verbatim or faithfully in constraints.",
                    )
                )
                break

    # ---- Gate E5: 条件分支一致性校验 ----
    cond_m = _COND_TRIGGER_RE.search(text)
    if cond_m:
        if not has_branch or len(branches) < 2:
            gates["E5_conditional_branch_consistency"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E5_conditional_branch_consistency",
                    field_path="conditional_branches",
                    message=f"Conditional trigger '{cond_m.group(0)}' present, but candidate has has_conditional_branch={has_branch} and {len(branches)} branches.",
                    evidence=cond_m.group(0),
                    required_fix="Set has_conditional_branch=true, stage_kind='conditional_branch', and list >=2 explicit conditional_branches (true/false or unless outcomes).",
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

    # ---- Gate E6: 多事件串联/嵌套完备性检查 ----
    # 句中存在显式多动作逗号链（如 "A ..., B ..., and C ..."）
    if re.search(r",\s+and\s+(?:[a-z]+\s+){0,2}(?:refund|move|follow|focus|add|delete|email|activate|deactivate|mix|verify|load|archive|upload|record|request|promote|wait|place|put|create)\b", text, re.I):
        if len(set(nested_preds)) < 2:
            gates["E6_multi_event_nesting_completeness"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="E6_multi_event_nesting_completeness",
                    field_path="nested_predicates",
                    message="Input contains multi-event action chain, but candidate only emitted 1 predicate.",
                    evidence=text[:120],
                    required_fix="List ALL distinct action predicates in order inside nested_predicates.",
                )
            )

    # ---- Gate E7: 运行期未验证占位符入参拦截 ----
    for rname, rval in (("object", obj), ("instrument", tool), ("destination", dest)):
        if norm_token(rval) not in ("default_in_env", "runtime_discovered") and is_runtime_or_placeholder_value(rval):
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
        nested_predicates=list(dict.fromkeys(nested_preds)),
        constraints_extracted=constraints,
        exclusions_extracted=exclusions,
        validation_report=ValidationReport(status=status, passed=passed, hard_errors=errors, warnings=warnings, gate_results=gates),
    )
