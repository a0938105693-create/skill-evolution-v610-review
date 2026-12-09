"""Phase 2A-R2 (R2-2): 三类事件粒度规范、独立必要原子操作提取与粒度验证门禁（Gate T10）。

核心设计（严格对应科研负责人 Phase 2A-R2 §二 R2-2）：
1. **三类显式事件分类（`EventGranularityClass`）**：
   - `atomic_operation`：原子操作事件（单一环境可执行动作或不可再分的原子步骤）；
   - `logical_composite`：逻辑复合事件（包含 ≥2 个必要内部操作的复合块，除非有环境原生单步原子证明，否则必须展开！）；
   - `verification`：验收/终局事件（后置状态检验、断言、焦点锁定或任务提交）。
2. **九要素事件粒度契约（`EventGranularitySpec`）**：
   明确作用边界、核心谓词、参与实体、输入、输出、前置条件、后置条件、可观察验收条件、是否含多个必要操作。
3. **三项独立粒度质量指标（不以事件数量论英雄！）**：
   - `AtomicOperationCoverage`（必要原子操作覆盖率，目标 100%）
   - `UnexpandedRequiredCompositeCount`（必要复合操作未展开数量，目标 0）
   - `UnsupportedExtraEventCount`（无依据的额外事件数量，目标 0）
重点针对 AppWorld `6104387_2`（粗粒度压缩 + 捏造 `deactivate spotify`）与复杂长程任务建立确定性硬校验！
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import norm_token
from v700_clean.core.semantic_roles import (
    are_predicates_semantically_equivalent,
    canonicalize_verb_minimal,
)
from v700_clean.core.task_compiler import TaskEventNode, ValidationCounterexample


class EventGranularityClass(str, Enum):
    ATOMIC_OPERATION = "atomic_operation"
    LOGICAL_COMPOSITE = "logical_composite"
    VERIFICATION = "verification"


@dataclass
class EventGranularitySpec:
    """R2-2 强制九要素事件粒度声明。"""
    event_id: str
    event_class: EventGranularityClass
    action_boundary: str
    core_predicate: str
    participating_entities: List[str] = field(default_factory=list)
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    precondition: str = ""
    postcondition: str = ""
    observable_acceptance: str = ""
    contains_multiple_required_ops: bool = False
    env_atomic_justification: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_class": self.event_class.value,
            "action_boundary": self.action_boundary,
            "core_predicate": self.core_predicate,
            "participating_entities": list(self.participating_entities),
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "precondition": self.precondition,
            "postcondition": self.postcondition,
            "observable_acceptance": self.observable_acceptance,
            "contains_multiple_required_ops": bool(self.contains_multiple_required_ops),
            "env_atomic_justification": self.env_atomic_justification,
        }


@dataclass
class GranularityAuditReport:
    passed: bool
    atomic_operation_coverage: float
    atomic_ops_covered: int
    atomic_ops_total: int
    unexpanded_required_composite_count: int
    unsupported_extra_event_count: int
    required_atomic_operations: List[Dict[str, Any]] = field(default_factory=list)
    covered_op_map: Dict[str, List[str]] = field(default_factory=dict)
    unexpanded_composites: List[Dict[str, Any]] = field(default_factory=list)
    unsupported_extra_events: List[Dict[str, Any]] = field(default_factory=list)
    event_granularity_specs: List[EventGranularitySpec] = field(default_factory=list)
    counterexamples: List[ValidationCounterexample] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "AtomicOperationCoverage": round(self.atomic_operation_coverage, 2),
            "atomic_ops_hits": f"{self.atomic_ops_covered}/{self.atomic_ops_total}",
            "UnexpandedRequiredCompositeCount": self.unexpanded_required_composite_count,
            "UnsupportedExtraEventCount": self.unsupported_extra_event_count,
            "required_atomic_operations": list(self.required_atomic_operations),
            "covered_op_map": dict(self.covered_op_map),
            "unexpanded_composites": list(self.unexpanded_composites),
            "unsupported_extra_events": list(self.unsupported_extra_events),
            "event_granularity_specs": [s.to_dict() for s in self.event_granularity_specs],
            "counterexamples": [c.to_dict() for c in self.counterexamples],
        }


_VERIFICATION_PREDICATES: frozenset[str] = frozenset({
    "verify", "inspect", "examine", "test", "replay", "focus_on", "complete", "submit", "assert_state",
})

# 环境合法前置准备操作（即使指令未逐字写出，在对应环境域也属于合法支撑步骤，绝不误杀为 unsupported extra）
_LEGITIMATE_PREREQ_PREDS_BY_DOMAIN: Dict[str, frozenset[str]] = {
    "appworld": frozenset({"login", "list", "search", "query", "retrieve", "inspect", "verify", "complete", "filter", "calculate", "format"}),
    "scienceworld": frozenset({"teleport", "locate", "open", "pick_up", "inspect", "examine", "look", "wait", "focus_on", "move", "verify"}),
    "general": frozenset({"read", "locate", "inspect", "verify", "filter", "calculate", "select"}),
}

# 明确具有破坏性/状态改变且必须有指令明确依据的动作（如无依据严禁凭空编造！解决 6104387_2 捏造 `deactivate spotify`）
_REQUIRES_INSTRUCTION_EVIDENCE_PREDS: Dict[str, Tuple[str, ...]] = {
    "deactivate": ("deactivate", "turn off", "switch off", "shut off", "stop", "disable"),
    "disable": ("disable", "turn off", "deactivate", "mute"),
    "delete": ("delete", "remove", "purge", "erase", "drop", "clear", "prune", "clean"),
    "cancel": ("cancel", "return", "refund", "abort"),
    "pay": ("pay", "paid", "settle", "transfer", "reimburse", "refund", "send"),
    "refund": ("refund", "reimburse", "pay back"),
    "email": ("email", "mail", "reply", "send", "notify", "support"),
    "message": ("message", "text", "sms", "notify", "support", "reply"),
    "publish": ("publish", "release", "tag", "deploy", "promote"),
    "deploy": ("deploy", "promote", "production", "release"),
    "rotate": ("rotate", "revoke", "compromised"),
    "encrypt": ("encrypt", "cipher"),
    "decrypt": ("decrypt", "vault key"),
    "logout": ("logout", "log out", "sign out"),
    "close": ("close", "shut", "seal"),
    "boil": ("boil", "steam", "100"),
    "melt": ("melt", "liquid", "molten"),
    "freeze": ("freeze", "ice", "freezer"),
    "mix": ("mix", "stir", "paint", "combine"),
}


def infer_event_granularity_class(ev: TaskEventNode, raw_event_dict: Optional[Dict[str, Any]] = None) -> EventGranularityClass:
    """确定性判定事件三分类：atomic_operation | logical_composite | verification。"""
    if isinstance(raw_event_dict, dict):
        raw_cls = norm_token(raw_event_dict.get("event_class") or "")
        if raw_cls in ("atomic_operation", "logical_composite", "verification"):
            return EventGranularityClass(raw_cls)
        if bool(raw_event_dict.get("contains_multiple_required_ops", False)):
            return EventGranularityClass.LOGICAL_COMPOSITE
    pred = canonicalize_verb_minimal(ev.frame.slot3_predicate.canonical_value)
    if pred in _VERIFICATION_PREDICATES:
        return EventGranularityClass.VERIFICATION
    # 若单个事件对象/标题同时串联多个独立数据源或动作（例如 "songs, albums, and playlists" 且动作是 export），标为 logical_composite
    obj_l = norm_token(f"{ev.title} {ev.frame.slot5_object.canonical_value}").replace("_", " ")
    if re.search(r"\b(?:and\s+all|all\s+.*\s+and\s+.*)\b", obj_l) and pred in ("export", "write", "save", "process", "handle"):
        return EventGranularityClass.LOGICAL_COMPOSITE
    return EventGranularityClass.ATOMIC_OPERATION


def extract_required_atomic_operations_from_instruction(
    instruction: str,
    env_domain: str,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """提取任务的独立必要原子操作清单（优先使用独立人工标注，否则从指令确定性展开多源/多步原子操作）。"""
    if annotated_atomic_ops:
        return [dict(x) for x in annotated_atomic_ops]

    ins = str(instruction or "")
    low = norm_token(ins)
    dom = norm_token(env_domain)
    ops: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()

    def _add(pred: str, obj: str, ev_cls: str = "atomic_operation", src_clause: str = "") -> None:
        key = (canonicalize_verb_minimal(pred), norm_token(obj)[:24])
        if key not in seen:
            seen.add(key)
            ops.append({
                "op_id": f"AOP_{len(ops) + 1}",
                "predicate": canonicalize_verb_minimal(pred),
                "object": obj,
                "event_class": ev_cls,
                "critical": True,
                "source_clause": src_clause or f"{pred} {obj}",
            })

    # 1. 多源数据采集展开检测（专门根治如 AppWorld 6104387_2 将 song library / album library / playlists 压缩为单个 export！）
    if dom == "appworld":
        # 检测 Spotify 多数据源（songs / albums / playlists）
        if "spotify" in low:
            has_multi_sources = sum(1 for k in ("song", "album", "playlist", "artist") if re.search(rf"\b{k}s?\b", low)) >= 2
            if has_multi_sources:
                if re.search(r"\bsong(?:\s+and\s+album)?\s+library\b|\bliked\s+songs?\b|\ball\s+(?:the\s+|my\s+)?songs?\b|\bsongs\b", low):
                    _add("list", "song library", "atomic_operation", "list songs in library")
                if re.search(r"\balbum\s+library\b|\b(?:saved|liked)\s+albums?\b|\ball\s+(?:the\s+|my\s+)?albums?\b|\balbums\b", low):
                    _add("list", "album library", "atomic_operation", "list albums in library")
                if re.search(r"\b(?:all\s+(?:user\s+|my\s+)?)?playlists\b|\bspotify\s+playlists?\b", low):
                    _add("list", "playlists", "atomic_operation", "list all playlists")
        # 显式导出 CSV / JSON 文件
        m_exp = re.search(r"\b(?:export|write|save)\b[^.;]{0,90}\b([~./a-z0-9_\-]+\.(?:csv|json))\b", low)
        if m_exp:
            _add("export", m_exp.group(1), "atomic_operation", f"export to {m_exp.group(1)}")
        elif re.search(r"\b(?:export|write\s+a\s+combined\s+csv|save\s+a\s+summary)\b", low):
            _add("export", "output file", "atomic_operation", "export output file")
        # 显式闹钟移动 / 禁用 / 退款 / 关注 / 取消 / 添加
        if re.search(r"\b(?:move|shift)\b[^.;]{0,40}\balarm\b", low):
            _add("shift", "target alarm", "atomic_operation", "shift target alarm")
        if re.search(r"\bdisable\b", low):
            _add("disable", "remaining alarms", "atomic_operation", "disable remaining items")
        if re.search(r"\brefund\b|\breimburse\b", low):
            _add("refund", "refund transaction", "atomic_operation", "send refund")
        if re.search(r"\bfollow\b", low):
            _add("follow", "qualified artists", "atomic_operation", "follow qualified artists")
        if re.search(r"\bcancel\b", low):
            _add("cancel", "target orders", "atomic_operation", "cancel target items")
        if re.search(r"\bverify\b", low):
            _add("verify", "final state", "verification", "verify final state")
        if re.search(r"\bcomplete\s+the\s+task\b", low):
            _add("complete", "task", "verification", "complete the task")

    elif dom == "scienceworld":
        if re.search(r"\b(?:collect|pick\s+up)\b[^.;]{0,30}\bseed", low) or ("grow" in low and "seed" in low):
            _add("pick_up", "seeds", "atomic_operation", "collect seeds")
        if re.search(r"\bfill\b[^.;]{0,30}\bsoil\b|\bsoil\b[^.;]{0,30}\bpot", low):
            _add("move", "soil into flower pots", "atomic_operation", "fill pots with soil")
        if re.search(r"(?<!\ba\s)\bplant(?:ing)?\b[^.;]{0,25}\bseed", low) or ("grow" in low and "crosspollinat" in low.replace("-", "").replace(" ", "")):
            _add("plant", "seeds", "atomic_operation", "plant seeds")
        if re.search(r"\bwater(?:ing)?\s+(?:both|the|all|\d)", low):
            _add("water", "flower pots", "atomic_operation", "water pots")
        if re.search(r"\bbee\s*hive\b|\bcross[\s-]*pollinat", low):
            _add("open", "bee hive", "atomic_operation", "open bee hive for pollination")
        if re.search(r"\bmeasure\b[^.;]{0,30}\btemperature\b", low):
            _add("measure", "temperature", "atomic_operation", "measure temperature")
        if re.search(r"\bconnect\b|\bclosed\s+circuit\b", low):
            _add("connect", "circuit", "atomic_operation", "connect circuit")
        if re.search(r"\bmix\b", low):
            _add("mix", "container", "atomic_operation", "mix substances")
        if re.search(r"\bactivate\b[^.;]{0,25}\b(?:stove|freezer|furnace|oven)", low):
            _add("activate", "appliance", "atomic_operation", "activate appliance")
        if re.search(r"\bdeactivate\b", low):
            _add("deactivate", "appliance", "atomic_operation", "deactivate appliance")
        if re.search(r"\bfocus\s+on\b", low):
            _add("focus_on", "target object", "verification", "focus on target")

    else:
        # general 领域通过确定性子句提取器补充
        from v700_clean.core.task_completeness_verifier import extract_deterministic_instruction_requirements
        for rq in extract_deterministic_instruction_requirements(ins, dom):
            ev_cls = "verification" if canonicalize_verb_minimal(rq["required_action"]) in _VERIFICATION_PREDICATES else "atomic_operation"
            _add(rq["required_action"], rq["required_object_hint"] or "target", ev_cls, rq["clause"])

    # 若规则未提取出任何特定操作，回退到确定性子句需求提取，保证非空审计覆盖
    if not ops:
        from v700_clean.core.task_completeness_verifier import extract_deterministic_instruction_requirements
        for rq in extract_deterministic_instruction_requirements(ins, dom):
            ev_cls = "verification" if canonicalize_verb_minimal(rq["required_action"]) in _VERIFICATION_PREDICATES else "atomic_operation"
            _add(rq["required_action"], rq["required_object_hint"] or "target", ev_cls, rq["clause"])

    return ops


def verify_event_granularity(
    instruction: str,
    env_domain: str,
    events: Sequence[TaskEventNode],
    raw_events: Optional[Sequence[Dict[str, Any]]] = None,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
) -> GranularityAuditReport:
    """R2-2 确定性事件粒度验证器（Gate T10）：计算 3 项指标并产出具名反例。"""
    raw_by_eid: Dict[str, Dict[str, Any]] = {}
    if raw_events:
        for r in raw_events:
            if isinstance(r, dict) and r.get("event_id"):
                raw_by_eid[str(r["event_id"]).strip()] = r

    ins_low = norm_token(instruction)
    dom = norm_token(env_domain)
    req_ops = extract_required_atomic_operations_from_instruction(instruction, env_domain, annotated_atomic_ops=annotated_atomic_ops)
    specs: List[EventGranularitySpec] = []
    unexpanded: List[Dict[str, Any]] = []
    unsupported_extra: List[Dict[str, Any]] = []
    counterexamples: List[ValidationCounterexample] = []

    # 1. 为每个候选事件构建九要素粒度规格并检查未展开复合事件 & 无依据额外事件
    for ev in events:
        rdict = raw_by_eid.get(ev.event_id, {})
        gcls = infer_event_granularity_class(ev, rdict)
        pred = canonicalize_verb_minimal(ev.frame.slot3_predicate.canonical_value)
        obj = ev.frame.slot5_object.canonical_value
        dest = ev.frame.slot6_complement.target_or_destination.canonical_value
        tool = ev.frame.slot6_complement.instrument_or_tool.canonical_value
        entities = [x for x in (obj, dest, tool) if norm_token(x) not in ("", "default_in_env")]
        multi_ops = bool(rdict.get("contains_multiple_required_ops", False)) or (gcls == EventGranularityClass.LOGICAL_COMPOSITE)
        atomic_just = str(rdict.get("env_atomic_justification") or "").strip()
        obs_acc = str(rdict.get("observable_acceptance") or ev.intermediate_state or ev.postcondition).strip()
        boundary = str(rdict.get("action_boundary") or f"{ev.precondition} -> {pred}({obj}) -> {ev.postcondition}").strip()

        spec = EventGranularitySpec(
            event_id=ev.event_id,
            event_class=gcls,
            action_boundary=boundary,
            core_predicate=pred,
            participating_entities=entities,
            inputs=list(ev.io_contract.inputs),
            outputs=list(ev.io_contract.outputs),
            precondition=ev.precondition,
            postcondition=ev.postcondition,
            observable_acceptance=obs_acc,
            contains_multiple_required_ops=multi_ops,
            env_atomic_justification=atomic_just,
        )
        specs.append(spec)

        # (a) 检查逻辑复合事件是否未展开
        if multi_ops and not atomic_just:
            info = {"event_id": ev.event_id, "predicate": pred, "object": obj, "reason": "logical_composite_not_expanded_into_atomic_operations"}
            unexpanded.append(info)
            counterexamples.append(
                ValidationCounterexample(
                    gate_id="T10_event_granularity_verified",
                    field_path=f"events.{ev.event_id}",
                    message=f"Event {ev.event_id} ('{pred} {obj}') is an unexpanded composite operation containing multiple required steps.",
                    evidence=str(info),
                    required_fix=f"Expand {ev.event_id} into explicit atomic_operation events (one per distinct data source/retrieval/action) with explicit I/O and DAG dependencies.",
                )
            )

        # (b) 检查无依据的破坏性/副作用额外事件（如 6104387_2 中捏造的 `deactivate spotify`！）
        if pred in _REQUIRES_INSTRUCTION_EVIDENCE_PREDS:
            cues = _REQUIRES_INSTRUCTION_EVIDENCE_PREDS[pred]
            ev_obj_words = [w for w in norm_token(obj).replace("_", " ").split() if len(w) >= 3]
            has_action_cue = any(re.search(rf"\b{re.escape(c)}", ins_low) for c in cues)
            # 放行被标注必要原子操作显式要求的动作
            in_req_ops = any(
                are_predicates_semantically_equivalent(pred, ro["predicate"], env_domain=dom, object_text=f"{obj} {ro['object']}")[0]
                for ro in req_ops
            )
            if not has_action_cue and not in_req_ops:
                # 若不在该环境合法前置动作集内，则判定为无依据额外事件！
                if pred not in _LEGITIMATE_PREREQ_PREDS_BY_DOMAIN.get(dom, frozenset()):
                    uinfo = {"event_id": ev.event_id, "predicate": pred, "object": obj, "reason": f"action '{pred}' has zero evidence in instruction or prerequisites"}
                    unsupported_extra.append(uinfo)
                    counterexamples.append(
                        ValidationCounterexample(
                            gate_id="T10_event_granularity_verified",
                            field_path=f"events.{ev.event_id}",
                            message=f"Unsupported extra event {ev.event_id} ('{pred} {obj}'): instruction does NOT request '{pred}' and it is not a required prerequisite.",
                            evidence=str(uinfo),
                            required_fix=f"REMOVE unsupported extra event {ev.event_id} ('{pred} {obj}') and re-wire any dangling edges.",
                        )
                    )

    # 2. 检查必要原子操作覆盖率（要求由 atomic_operation 或 verification 事件逐一覆盖，禁止一个粗 export 吞并所有数据源查询！）
    covered_op_map: Dict[str, List[str]] = {}
    missing_ops: List[Dict[str, Any]] = []
    for ro in req_ops:
        op_id = ro["op_id"]
        ro_pred = canonicalize_verb_minimal(ro["predicate"])
        ro_obj = norm_token(ro["object"]).replace("_", " ")
        ro_words = {
            w.rstrip("s") if len(w) > 3 and not w.endswith("ss") else w
            for w in ro_obj.split()
            if len(w) >= 3 and w not in ("the", "all", "target", "object", "item", "items", "output", "file", "task", "final", "state", "appliance", "substance", "substances")
        }
        matched_eids: List[str] = []
        for ev, sp in zip(events, specs):
            ev_pred = sp.core_predicate
            eq, _ = are_predicates_semantically_equivalent(
                ev_pred,
                ro_pred,
                env_domain=dom,
                object_text=f"{ev.frame.slot5_object.canonical_value} {ro['object']}",
                destination_text=ev.frame.slot6_complement.target_or_destination.canonical_value,
                postcondition=ev.postcondition,
            )
            if not eq:
                continue
            ev_blob = norm_token(f"{ev.title} {ev.frame.slot5_object.canonical_value} {ev.frame.slot6_complement.target_or_destination.canonical_value} {ev.postcondition} {ev.intermediate_state}").replace("_", " ")
            ev_words = {w.rstrip("s") if len(w) > 3 and not w.endswith("ss") else w for w in ev_blob.split() if len(w) >= 3}
            if not ro_words or bool(ro_words & ev_words) or ro_pred in ("complete", "submit", "wait", "login", "focus_on"):
                matched_eids.append(ev.event_id)
        covered_op_map[op_id] = matched_eids
        if not matched_eids:
            missing_ops.append(ro)

    # 检测粗粒度压缩：如果存在多个同类独立检索源（如 song library + album library + playlists）缺失，而计划里只有一个 export/process 吞并了它们
    if missing_ops:
        missing_list_ops = [m for m in missing_ops if canonicalize_verb_minimal(m["predicate"]) in ("list", "retrieve", "search", "query")]
        has_coarse_sink = any(sp.core_predicate in ("export", "write", "save", "create", "add") for sp in specs)
        if len(missing_list_ops) >= 2 and has_coarse_sink:
            comp_ev = next(sp for sp in specs if sp.core_predicate in ("export", "write", "save", "create", "add"))
            if not any(u["event_id"] == comp_ev.event_id for u in unexpanded):
                cinfo = {
                    "event_id": comp_ev.event_id,
                    "predicate": comp_ev.core_predicate,
                    "object": comp_ev.participating_entities[0] if comp_ev.participating_entities else "target",
                    "missing_expanded_ops": [f"{m['predicate']}({m['object']})" for m in missing_list_ops],
                    "reason": "coarse_composite_compressed_multiple_required_data_retrievals",
                }
                unexpanded.append(cinfo)
                counterexamples.append(
                    ValidationCounterexample(
                        gate_id="T10_event_granularity_verified",
                        field_path=f"events.{comp_ev.event_id}",
                        message=f"Coarse-grained compression detected: {comp_ev.event_id} ('{comp_ev.core_predicate}') omitted required atomic retrieval operations {cinfo['missing_expanded_ops']}.",
                        evidence=str(cinfo),
                        required_fix=f"Expand {comp_ev.event_id} by adding separate atomic events for EACH required source {cinfo['missing_expanded_ops']} BEFORE {comp_ev.event_id}, and connect their outputs to {comp_ev.event_id}.",
                    )
                )
        else:
            for mo in missing_ops[:4]:
                counterexamples.append(
                    ValidationCounterexample(
                        gate_id="T10_event_granularity_verified",
                        field_path="events",
                        message=f"Required atomic operation {mo['op_id']} ('{mo['predicate']} {mo['object']}') is not covered by any event.",
                        evidence=str(mo),
                        required_fix=f"Add an explicit atomic_operation event with predicate='{mo['predicate']}' and object='{mo['object']}' with valid I/O and DAG dependencies.",
                    )
                )

    tot_ops = len(req_ops)
    cov_ops = tot_ops - len(missing_ops)
    cov_pct = (cov_ops / tot_ops * 100.0) if tot_ops > 0 else 100.0
    passed = (cov_ops == tot_ops) and (len(unexpanded) == 0) and (len(unsupported_extra) == 0)

    return GranularityAuditReport(
        passed=passed,
        atomic_operation_coverage=cov_pct,
        atomic_ops_covered=cov_ops,
        atomic_ops_total=tot_ops,
        unexpanded_required_composite_count=len(unexpanded),
        unsupported_extra_event_count=len(unsupported_extra),
        required_atomic_operations=req_ops,
        covered_op_map=covered_op_map,
        unexpanded_composites=unexpanded,
        unsupported_extra_events=unsupported_extra,
        event_granularity_specs=specs,
        counterexamples=counterexamples,
    )
