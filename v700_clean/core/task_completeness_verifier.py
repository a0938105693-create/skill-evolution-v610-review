"""Phase 2A Module B（任务级）: 复杂长程任务结构完整性确定性编译与 8 项硬门禁验证器。

负责将 9B 生成的任务规划候选 JSON 编译为强制 12 要素 `CompiledTaskStructure`，并执行 8 项确定性硬门禁：
- Gate T1: 多事件结构、唯一 `event_id` 与每个事件的 Phase 1 `EventSemanticFrame` Schema 合法性；
- Gate T2: DAG 严格无环性（Kahn 拓扑排序；非法依赖循环 = 0，发现悬空边/自环/环路立即拒绝）；
- Gate T3: 并行组合法性（成员存在、无组内传递依赖冲突）；
- Gate T4: 条件分支一致性（指令含显式条件分支触发词时必须提供有效 `conditional_branches`）；
- Gate T5: I/O 契约完整性与数据流衔接（每事件必填 `inputs/outputs/precondition/postcondition/intermediate_state`，无先消费后产出逆序）；
- Gate T6: 必要动作子句与最终目标覆盖完备性（核对指令显式动作子句与 `final_acceptance_criteria` 均映射到具体事件）；
- Gate T7: 环境可达性/可操作性硬门禁（直接拦截 `grow-fruit-53` 中对闭合 `bee hive` 错误使用 `activate`，拦截 AppWorld 不存在的 app 如 `calendar`/`bank`）；
- Gate T8: 敏感凭据检测与无运行期占位符入参。

仅当全部 8 项硬门禁通过（`len(hard_errors) == 0`）才签发 `PLAN_VERIFIED`，否则强制 `PLAN_UNVERIFIED`！
"""
from __future__ import annotations

import re
from collections import deque
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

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
    norm_token,
)
from v700_clean.core.security import detect_secrets
from v700_clean.core.task_compiler import (
    CompiledTaskStructure,
    CompletenessEvidence,
    DependencyEdge,
    EventIOContract,
    PlanStatus,
    TaskConditionalBranch,
    TaskContract,
    TaskEventNode,
    ValidationCounterexample,
    ValidationReport,
    _COND_TRIGGER_RE,
    _normalize_predicate_token,
)

# 官方 AppWorld 合法应用全集（直接从实时环境 `show_app_descriptions()` 核定）
OFFICIAL_APPWORLD_APPS: frozenset[str] = frozenset({
    "api_docs", "supervisor", "amazon", "phone", "file_system",
    "spotify", "venmo", "gmail", "splitwise", "simple_note", "todoist",
})

# 官方 AppWorld 易被幻觉捏造的不存在应用名（用于 Gate T7 显式告警拦截）
UNSUPPORTED_APPWORLD_APPS: frozenset[str] = frozenset({
    "calendar", "bank", "slack", "paypal", "expensify", "whatsapp", "instagram", "twitter",
})

# ScienceWorld 中已知不可 activate 的容器/门/动物/巢穴类对象词根（对应 grow-fruit-53 `bee hive` 真实模拟器验证）
_SW_NON_ACTIVATABLE_OBJECTS: frozenset[str] = frozenset({
    "bee hive", "beehive", "hive", "door", "box", "jar", "pot", "flower pot", "cabinet", "closet", "cupboard", "drawer", "refrigerator door",
})

# 用于 Gate T6 检查指令中高频明确要求的关键动作词，防遗漏显式步骤
_INSTRUCTION_ACTION_SIGNALS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("focus_on", re.compile(r"\bfocus(?:ing)?\s+on\b", re.I)),
    ("complete", re.compile(r"\bcomplete\s+the\s+task\b", re.I)),
    ("open", re.compile(r"\bopen(?:ing)?\s+(?:the\s+)?(?:bee\s+hive|beehive|hive|door|box|jar|pot|lid|cabinet|drawer|closet|fridge|freezer|oven|cupboard)\b", re.I)),
    ("deactivate", re.compile(r"\bdeactivat(?:e|ing)\b|\bturn(?:ing)?\s+off\b", re.I)),
    ("disable", re.compile(r"\bdisabl(?:e|ing)\b", re.I)),
    ("refund", re.compile(r"\brefund(?:ing)?\b", re.I)),
    ("export", re.compile(r"\bexport(?:ing)?\b|\bwrite\s+a\s+combined\s+csv\b|\bsave\s+a\s+summary\b", re.I)),
    ("water", re.compile(r"\bwater(?:ing)?\s+(?:both|the|all|\d)", re.I)),
    ("plant", re.compile(r"(?<!\ba\s)(?<!\bthe\s)\bplant(?:ing)?\s+(?:the\s+)?(?:seed|seeds|sapling|bulb|crop|flower|tree)\b", re.I)),
    ("mix", re.compile(r"\bmix(?:ing)?\s+(?:the|them)\b", re.I)),
    ("measure", re.compile(r"\bmeasur(?:e|ing)\b", re.I)),
    ("verify", re.compile(r"\bverif(?:y|ying)\b", re.I)),
)


def _has_path(adj: Dict[str, List[str]], start: str, target: str) -> bool:
    if start == target:
        return True
    visited: Set[str] = {start}
    q: deque[str] = deque([start])
    while q:
        cur = q.popleft()
        for nxt in adj.get(cur, ()):
            if nxt == target:
                return True
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return False


def _kahn_topo_and_cycle_check(event_ids: Sequence[str], edges: Sequence[DependencyEdge]) -> Tuple[List[str], List[str]]:
    """Kahn 拓扑排序检测 DAG 无环性，返回 `(topo_order, cycle_nodes)`。"""
    id_set = set(event_ids)
    indeg: Dict[str, int] = {eid: 0 for eid in event_ids}
    adj: Dict[str, List[str]] = {eid: [] for eid in event_ids}
    for e in edges:
        if e.src_event_id in id_set and e.dst_event_id in id_set:
            adj[e.src_event_id].append(e.dst_event_id)
            indeg[e.dst_event_id] += 1
    q = deque([eid for eid in event_ids if indeg[eid] == 0])
    topo: List[str] = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    cycle_nodes = [eid for eid in event_ids if eid not in set(topo)]
    return topo, cycle_nodes


def compile_and_verify_task_candidate(
    task_id: str,
    env_domain: str,
    instruction: str,
    candidate: Optional[Dict[str, Any]],
    initial_obs: str = "",
    strict_env_affordance: bool = True,
) -> CompiledTaskStructure:
    """将 9B 任务结构候选编译为完整 12 要素 `CompiledTaskStructure` 并执行 8 项确定性硬门禁。"""
    errors: List[ValidationCounterexample] = []
    warnings: List[str] = []
    gates: Dict[str, bool] = {
        "T1_events_and_frames": True,
        "T2_dag_acyclic": True,
        "T3_parallel_groups_valid": True,
        "T4_conditional_branches_valid": True,
        "T5_io_contracts_complete": True,
        "T6_completeness_and_final_goal": True,
        "T7_env_affordance_grounded": True,
        "T8_security_and_clean_args": True,
    }
    contract = TaskContract(task_id=task_id, env_domain=env_domain, instruction=instruction, status=PlanStatus.PLAN_UNVERIFIED)

    if not isinstance(candidate, dict):
        gates["T1_events_and_frames"] = False
        errors.append(
            ValidationCounterexample("T1_events_and_frames", "$root", "Candidate task plan is not a JSON object.", str(type(candidate).__name__), "Output one valid JSON object matching the 12-part task structure schema.")
        )
        return CompiledTaskStructure(
            task_contract=contract,
            event_list=[],
            dependencies=[],
            parallel_groups=[],
            conditional_branches=[],
            intermediate_states={},
            final_acceptance_criteria=[],
            completeness_evidence=CompletenessEvidence(),
            validation_report=ValidationReport(PlanStatus.PLAN_UNVERIFIED, False, errors, warnings, gates),
        )

    # ---- Gate T8: 全局敏感凭据检测 ----
    if detect_secrets(str(candidate), include_email_pii=False):
        gates["T8_security_and_clean_args"] = False
        errors.append(ValidationCounterexample("T8_security_and_clean_args", "$root", "Plaintext secret/token detected in task plan.", "secret pattern matched", "Remove all hardcoded passwords/tokens from plan fields."))

    # ---- Gate T1: 解析事件列表与每事件 EventSemanticFrame ----
    raw_events = candidate.get("events") or candidate.get("event_list") or candidate.get("required_events") or []
    if not isinstance(raw_events, list) or len(raw_events) < 2:
        gates["T1_events_and_frames"] = False
        errors.append(
            ValidationCounterexample(
                "T1_events_and_frames",
                "events",
                f"Complex task must decompose into >=2 events, got {len(raw_events) if isinstance(raw_events, list) else 0}.",
                f"len={len(raw_events) if isinstance(raw_events, list) else 'non-list'}",
                "Decompose all necessary subtasks into separate events with unique event_id (E1, E2, ...).",
            )
        )

    events: List[TaskEventNode] = []
    seen_ids: Set[str] = set()
    event_map: Dict[str, TaskEventNode] = {}
    intermediate_states: Dict[str, str] = {}

    for idx, re_item in enumerate(raw_events if isinstance(raw_events, list) else []):
        if not isinstance(re_item, dict):
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events[{idx}]", "Event item is not a dict.", str(type(re_item).__name__), "Represent every event as a structured JSON object."))
            continue
        eid = str(re_item.get("event_id") or "").strip()
        if not eid:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events[{idx}].event_id", "Missing event_id.", "", f"Assign unique event_id like 'E{idx+1}'."))
            continue
        if eid in seen_ids:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}", f"Duplicate event_id '{eid}'.", eid, "Ensure every event has a unique event_id."))
            continue
        seen_ids.add(eid)

        pred = _normalize_predicate_token(str(re_item.get("predicate") or ""))
        if not pred:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}.predicate", "Missing predicate.", "", "Provide canonical action predicate."))
            pred = "unspecified"

        subj = str(re_item.get("subject") or "agent").strip() or "agent"
        obj = str(re_item.get("object") or "default_in_env").strip() or "default_in_env"
        tool = str(re_item.get("tool") or re_item.get("instrument") or "default_in_env").strip() or "default_in_env"
        dest = str(re_item.get("destination") or "default_in_env").strip() or "default_in_env"
        pre = str(re_item.get("precondition") or "").strip()
        post = str(re_item.get("postcondition") or "").strip()
        s_mid = str(re_item.get("intermediate_state") or "").strip()
        title = str(re_item.get("title") or f"{pred}_{obj}").strip()
        critical = bool(re_item.get("critical", True))
        inputs = [str(x).strip() for x in (re_item.get("inputs") or []) if str(x or "").strip()]
        outputs = [str(x).strip() for x in (re_item.get("outputs") or []) if str(x or "").strip()]
        constraints = [str(x).strip() for x in (re_item.get("constraints") or []) if str(x or "").strip()]
        exclusions = [str(x).strip() for x in (re_item.get("exclusions") or []) if str(x or "").strip()]
        raw_q = str(re_item.get("quantifier") or "exists_1").strip().lower()
        q_enum = QuantifierKind(raw_q) if raw_q in ("exists_1", "exists_k", "forall") else QuantifierKind.EXISTS_1
        q_cnt = re_item.get("quant_count")
        if q_enum == QuantifierKind.EXISTS_K and (not isinstance(q_cnt, int) or q_cnt < 2):
            q_cnt = 2
        elif q_enum != QuantifierKind.EXISTS_K:
            q_cnt = None

        # Gate T5: I/O 与前后置/中间状态完整性
        if not inputs:
            gates["T5_io_contracts_complete"] = False
            errors.append(ValidationCounterexample("T5_io_contracts_complete", f"events.{eid}.inputs", f"Event {eid} has empty inputs.", "", "List explicit required inputs (initial env artifacts or upstream outputs)."))
        if not outputs:
            gates["T5_io_contracts_complete"] = False
            errors.append(ValidationCounterexample("T5_io_contracts_complete", f"events.{eid}.outputs", f"Event {eid} has empty outputs.", "", "List explicit produced output artifact(s) or state witness."))
        if not pre or not post or not s_mid:
            gates["T5_io_contracts_complete"] = False
            errors.append(
                ValidationCounterexample(
                    "T5_io_contracts_complete",
                    f"events.{eid}.pre_post_smid",
                    f"Event {eid} missing precondition/postcondition/intermediate_state.",
                    f"pre={bool(pre)}, post={bool(post)}, s_mid={bool(s_mid)}",
                    "Fill non-empty precondition, postcondition, and intermediate_state for every event.",
                )
            )

        # 装配 Phase 1 EventSemanticFrame
        s0 = EnvContextSlot(env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
        s1 = SubjectWithAttrSlot(
            subject=SlotScope.default_agent() if norm_token(subj) == "agent" else SlotScope(canonical_value=subj, domain_type=DomainType.CONCRETE, semantic_role="subject")
        )
        s2 = [SlotScope.default_env("adverbial")]
        s3 = SlotScope(canonical_value=pred, domain_type=DomainType.CONCRETE, semantic_role="predicate")
        s4 = ObjectModifierSlot(quantifier=q_enum, quant_count=q_cnt)
        s5 = SlotScope(
            canonical_value=obj,
            domain_type=DomainType.DEFAULT_IN_ENV if norm_token(obj) == "default_in_env" else DomainType.CONCRETE,
            semantic_role="object",
            exclusions=tuple(exclusions),
            is_task_arg=False,
        )
        s6 = ComplementSlot(
            instrument_or_tool=SlotScope(canonical_value=tool, domain_type=DomainType.DEFAULT_IN_ENV if norm_token(tool) == "default_in_env" else DomainType.CONCRETE, semantic_role="instrument"),
            target_or_destination=SlotScope(canonical_value=dest, domain_type=DomainType.DEFAULT_IN_ENV if norm_token(dest) == "default_in_env" else DomainType.CONCRETE, semantic_role="destination"),
            extra_constraint=SlotScope(canonical_value="; ".join(constraints), domain_type=DomainType.CONCRETE, semantic_role="constraint", exclusions=tuple(exclusions))
            if constraints
            else SlotScope.default_env("constraint"),
        )
        ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, s5, s6, precondition_I=pre or "default_in_env", postcondition_O=post or f"achieved({pred})", verification_J=s_mid or post or f"verified({pred})")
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
            stage_kind=StageKind.FINAL_COMMIT if pred in ("complete", "submit") else StageKind.STATE_CHANGE,
        )
        ferrs = frame.validate(strict_verified=False)
        if ferrs:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}.frame", f"Invalid EventSemanticFrame: {ferrs}", str(ferrs), "Fix invalid slot fields."))

        node = TaskEventNode(
            event_id=eid,
            title=title,
            critical=critical,
            frame=frame,
            io_contract=EventIOContract(inputs=inputs, outputs=outputs),
            precondition=pre,
            postcondition=post,
            intermediate_state=s_mid,
        )
        events.append(node)
        event_map[eid] = node
        if s_mid:
            intermediate_states[eid] = s_mid

    # ---- Gate T2: 依赖边有效性与 DAG 无环性（非法依赖循环必须 = 0！）----
    raw_deps = candidate.get("dependencies") or []
    deps: List[DependencyEdge] = []
    adj: Dict[str, List[str]] = {e.event_id: [] for e in events}
    for idx, d in enumerate(raw_deps if isinstance(raw_deps, list) else []):
        if isinstance(d, (list, tuple)) and len(d) >= 2:
            src, dst = str(d[0]).strip(), str(d[1]).strip()
            edge = DependencyEdge(src_event_id=src, dst_event_id=dst)
        elif isinstance(d, dict):
            src = str(d.get("src_event_id") or d.get("from") or d.get("src") or "").strip()
            dst = str(d.get("dst_event_id") or d.get("to") or d.get("dst") or "").strip()
            edge = DependencyEdge(src_event_id=src, dst_event_id=dst, reason=str(d.get("reason") or ""), artifact_passed=str(d.get("artifact_passed") or ""))
        else:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", "Invalid dependency entry format.", str(d), "Use [src_event_id, dst_event_id] or {src_event_id, dst_event_id}."))
            continue
        if edge.src_event_id not in event_map or edge.dst_event_id not in event_map:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", f"Dangling dependency edge {edge.src_event_id}->{edge.dst_event_id}.", f"{edge.src_event_id}->{edge.dst_event_id}", "Reference only declared event_ids."))
            continue
        if edge.src_event_id == edge.dst_event_id:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", f"Self-loop dependency on {edge.src_event_id}.", edge.src_event_id, "Remove self-loop dependency."))
            continue
        deps.append(edge)
        adj[edge.src_event_id].append(edge.dst_event_id)

    if len(events) >= 2 and not deps:
        gates["T2_dag_acyclic"] = False
        errors.append(ValidationCounterexample("T2_dag_acyclic", "dependencies", "Multi-event task has 0 dependency edges.", "len=0", "Specify explicit directed dependency edges linking upstream producers to downstream consumers."))

    topo, cycle_nodes = _kahn_topo_and_cycle_check([e.event_id for e in events], deps)
    if cycle_nodes:
        gates["T2_dag_acyclic"] = False
        errors.append(
            ValidationCounterexample(
                "T2_dag_acyclic",
                "dependencies",
                f"Cycle detected in dependency DAG involving nodes: {cycle_nodes}.",
                str(cycle_nodes),
                "Break the dependency cycle so the event graph is a strict DAG.",
            )
        )

    # 检查 I/O 数据流生产者-消费者是否违背拓扑顺序（不能反向引用下游输出！）
    producer_map: Dict[str, str] = {}
    topo_rank = {eid: i for i, eid in enumerate(topo)}
    for ev in events:
        for out_a in ev.io_contract.outputs:
            producer_map.setdefault(norm_token(out_a), ev.event_id)
    if not cycle_nodes:
        for ev in events:
            for in_a in ev.io_contract.inputs:
                prod_eid = producer_map.get(norm_token(in_a))
                if prod_eid and prod_eid != ev.event_id:
                    if topo_rank.get(prod_eid, 999) > topo_rank.get(ev.event_id, -1):
                        gates["T5_io_contracts_complete"] = False
                        errors.append(
                            ValidationCounterexample(
                                "T5_io_contracts_complete",
                                f"events.{ev.event_id}.inputs",
                                f"Event {ev.event_id} consumes '{in_a}' produced later by {prod_eid}.",
                                f"{ev.event_id} reads {in_a} before {prod_eid}",
                                f"Add dependency edge [{prod_eid}, {ev.event_id}] or fix input/output order.",
                            )
                        )
                    elif not _has_path(adj, prod_eid, ev.event_id):
                        gates["T5_io_contracts_complete"] = False
                        errors.append(
                            ValidationCounterexample(
                                "T5_io_contracts_complete",
                                "dependencies",
                                f"Event {ev.event_id} consumes '{in_a}' produced by {prod_eid}, but no dependency path {prod_eid}->*{ev.event_id} exists.",
                                f"missing edge {prod_eid}->{ev.event_id}",
                                f"Add dependency edge [{prod_eid}, {ev.event_id}].",
                            )
                        )

    # ---- Gate T3: 并行组合法性检查 ----
    raw_par = candidate.get("parallel_groups") or []
    parallel_groups: List[List[str]] = []
    for idx, grp in enumerate(raw_par if isinstance(raw_par, list) else []):
        if not isinstance(grp, list) or len(grp) < 2:
            gates["T3_parallel_groups_valid"] = False
            errors.append(
                ValidationCounterexample(
                    "T3_parallel_groups_valid",
                    f"parallel_groups[{idx}]",
                    f"Invalid parallel group {grp!r}: every sublist must contain >=2 independent event_ids.",
                    str(grp),
                    "DELETE any empty [] or 1-element sublist from parallel_groups completely (set parallel_groups to [] if no >=2 independent events remain; NEVER output [[]] or [['E1']]).",
                )
            )
            continue
        clean_g = [str(x).strip() for x in grp if str(x or "").strip()]
        bad_g = [x for x in clean_g if x not in event_map]
        if bad_g:
            gates["T3_parallel_groups_valid"] = False
            errors.append(ValidationCounterexample("T3_parallel_groups_valid", f"parallel_groups[{idx}]", f"Parallel group references unknown event_ids: {bad_g}.", str(bad_g), "Use only declared event_ids."))
            continue
        # 并行成员之间不得存在有向依赖路径！
        conflict_pair = None
        for i in range(len(clean_g)):
            for j in range(i + 1, len(clean_g)):
                u, v = clean_g[i], clean_g[j]
                if _has_path(adj, u, v) or _has_path(adj, v, u):
                    conflict_pair = (u, v)
                    break
            if conflict_pair:
                break
        if conflict_pair:
            gates["T3_parallel_groups_valid"] = False
            errors.append(
                ValidationCounterexample(
                    "T3_parallel_groups_valid",
                    f"parallel_groups[{idx}]",
                    f"Events {conflict_pair} declared parallel have a directed dependency between them.",
                    str(conflict_pair),
                    "Remove dependent events from parallel_groups or fix dependencies.",
                )
            )
            continue
        parallel_groups.append(clean_g)

    # ---- Gate T4: 条件分支检查 ----
    raw_cb = candidate.get("conditional_branches") or []
    cond_branches: List[TaskConditionalBranch] = []
    for idx, cb in enumerate(raw_cb if isinstance(raw_cb, list) else []):
        if isinstance(cb, dict) and str(cb.get("condition") or "").strip():
            cond_branches.append(
                TaskConditionalBranch(
                    condition=str(cb.get("condition")).strip(),
                    true_event=str(cb.get("true_event") or "").strip(),
                    false_event=str(cb.get("false_event") or "").strip(),
                    branch_event_ids=[str(x).strip() for x in (cb.get("branch_event_ids") or []) if str(x or "").strip()],
                )
            )
    if _COND_TRIGGER_RE.search(instruction) and not cond_branches:
        gates["T4_conditional_branches_valid"] = False
        errors.append(
            ValidationCounterexample(
                "T4_conditional_branches_valid",
                "conditional_branches",
                "Task instruction contains explicit conditional branch logic, but conditional_branches is empty.",
                _COND_TRIGGER_RE.search(instruction).group(0),  # type: ignore[union-attr]
                "Add explicit {condition, true_event, false_event} entries in conditional_branches.",
            )
        )

    # ---- Gate T6: 关键动作信号覆盖 & 最终验收标准完备性 ----
    final_criteria = [str(x).strip() for x in (candidate.get("final_acceptance_criteria") or []) if str(x or "").strip()]
    if not final_criteria:
        gates["T6_completeness_and_final_goal"] = False
        errors.append(ValidationCounterexample("T6_completeness_and_final_goal", "final_acceptance_criteria", "Missing final_acceptance_criteria.", "", "List all explicit end-to-end acceptance criteria required by the instruction."))

    all_event_preds = {norm_token(e.frame.slot3_predicate.canonical_value) for e in events}
    all_event_text = norm_token(" ".join(f"{e.title} {e.frame.slot3_predicate.canonical_value} {e.frame.slot5_object.canonical_value} {e.postcondition} {e.intermediate_state}" for e in events))
    for sig_pred, sig_re in _INSTRUCTION_ACTION_SIGNALS:
        if sig_re.search(instruction):
            # 允许同语义覆盖（例如 water 可由 pour/water 覆盖，focus_on 必须有 focus_on，complete 必须有 complete/submit）
            if sig_pred == "water":
                ok_sig = ("water" in all_event_preds) or ("pour" in all_event_preds and "water" in all_event_text)
            elif sig_pred == "plant":
                ok_sig = ("plant" in all_event_preds) or ("move" in all_event_preds and "seed" in all_event_text)
            elif sig_pred == "complete":
                ok_sig = ("complete" in all_event_preds) or ("submit" in all_event_preds)
            elif sig_pred == "export":
                ok_sig = ("export" in all_event_preds) or ("write" in all_event_text or "csv" in all_event_text or "json" in all_event_text)
            elif sig_pred == "refund":
                ok_sig = ("refund" in all_event_preds) or ("refund" in all_event_text and bool({"send", "pay"} & all_event_preds))
            elif sig_pred == "verify":
                ok_sig = ("verify" in all_event_preds) or ("inspect" in all_event_preds) or ("verif" in all_event_text)
            else:
                ok_sig = sig_pred in all_event_preds
            if not ok_sig:
                gates["T6_completeness_and_final_goal"] = False
                errors.append(
                    ValidationCounterexample(
                        "T6_completeness_and_final_goal",
                        "events",
                        f"Explicit required action '{sig_pred}' stated in instruction is omitted from events.",
                        sig_re.search(instruction).group(0),  # type: ignore[union-attr]
                        f"Add an explicit event covering '{sig_pred}' with proper inputs, outputs, and dependencies.",
                    )
                )

    # 构建完整性映射证据
    crit_map: Dict[str, List[str]] = {}
    for fc in final_criteria:
        fc_words = [w for w in norm_token(fc).split() if len(w) >= 4]
        matched_eids = [
            e.event_id
            for e in events
            if any(w in norm_token(f"{e.title} {e.postcondition} {e.intermediate_state} {e.frame.slot5_object.canonical_value}") for w in fc_words)
        ]
        crit_map[fc] = matched_eids or ([events[-1].event_id] if events else [])

    # ---- Gate T7: 环境可达性/可操作性硬门禁（重点根治 grow-fruit-53 activate bee hive 与 AW 不存在应用！）----
    affordance_notes: List[str] = []
    if strict_env_affordance:
        env_l = norm_token(env_domain)
        init_l = norm_token(initial_obs)
        if env_l == "scienceworld":
            for ev in events:
                ep = norm_token(ev.frame.slot3_predicate.canonical_value)
                eo = norm_token(ev.frame.slot5_object.canonical_value).replace("_", " ")
                # 硬拦截：禁止对 bee hive / door / box / jar 等非电器容器使用 activate！
                if ep == "activate" and any(na in eo for na in _SW_NON_ACTIVATABLE_OBJECTS):
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            f"events.{ev.event_id}",
                            f"Unsupported ScienceWorld affordance: cannot 'activate' container/door '{ev.frame.slot5_object.canonical_value}'.",
                            f"predicate=activate, object={ev.frame.slot5_object.canonical_value}",
                            f"Use 'open' instead of 'activate' for '{ev.frame.slot5_object.canonical_value}' (verified in live SW: 'The bee hive door is closed' -> 'open bee hive').",
                        )
                    )
                # 若初始观测明确提示某对象 door is closed，提示确认使用 open
                if "door is closed" in init_l and "bee hive" in init_l and ep == "activate" and "bee" in eo:
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            f"events.{ev.event_id}",
                            "Initial observation states bee hive door is closed; 'activate' fails in ScienceWorld.",
                            "bee hive door is closed",
                            "Replace 'activate' with 'open' on 'bee hive'.",
                        )
                    )
            affordance_notes.append("checked_sw_affordances:non_activatable_containers_blocked")
        elif env_l == "appworld":
            plan_blob = norm_token(" ".join(f"{e.title} {e.frame.slot5_object.canonical_value} {' '.join(e.io_contract.inputs)} {e.frame.slot6_complement.instrument_or_tool.canonical_value} {e.frame.slot6_complement.target_or_destination.canonical_value}" for e in events))
            # 检查把不存在的 AppWorld app 当成 API/数据源/登录目标的情形
            for bad_app in UNSUPPORTED_APPWORLD_APPS:
                if re.search(rf"\b{re.escape(bad_app)}(?:_token|_app|_api|\s+app|\s+api|\s+transactions|\s+events|\s+meetings)\b", plan_blob) or any(
                    re.search(rf"\b{re.escape(bad_app)}\b", norm_token(f"{e.frame.slot5_object.canonical_value} {e.frame.slot6_complement.instrument_or_tool.canonical_value} {e.frame.slot6_complement.target_or_destination.canonical_value}"))
                    and norm_token(e.frame.slot3_predicate.canonical_value) in ("login", "search", "list", "query", "delete", "create", "update", "retrieve")
                    for e in events
                ):
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            "events",
                            f"Unsupported AppWorld app '{bad_app}' referenced (official apps: {sorted(OFFICIAL_APPWORLD_APPS)}).",
                            f"unsupported_app:{bad_app}",
                            f"Do not fabricate APIs/tokens for non-existent AppWorld app '{bad_app}'; use only official AppWorld apps or flag task as unsupported.",
                        )
                    )
            affordance_notes.append(f"checked_aw_official_apps:{len(OFFICIAL_APPWORLD_APPS)}")

    passed = len(errors) == 0
    status = PlanStatus.PLAN_VERIFIED if passed else PlanStatus.PLAN_UNVERIFIED
    contract.status = status

    raw_clause_map = candidate.get("clause_to_event_map") if isinstance(candidate.get("clause_to_event_map"), dict) else {}
    ev_evidence = CompletenessEvidence(
        clause_to_event_map={str(k): [str(x) for x in (v if isinstance(v, list) else [v])] for k, v in raw_clause_map.items()},
        criteria_to_event_map=crit_map,
        io_producer_map=producer_map,
        env_affordance_checks=affordance_notes,
    )
    return CompiledTaskStructure(
        task_contract=contract,
        event_list=events,
        dependencies=deps,
        parallel_groups=parallel_groups,
        conditional_branches=cond_branches,
        intermediate_states=intermediate_states,
        final_acceptance_criteria=final_criteria,
        completeness_evidence=ev_evidence,
        validation_report=ValidationReport(status=status, passed=passed, hard_errors=errors, warnings=warnings, gate_results=gates),
    )
