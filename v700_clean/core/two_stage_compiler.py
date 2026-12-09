"""Phase 2A-R & 2A-R2 (R1 + R2-1 + R2-2 + R3): 两阶段闭环任务结构编译器（含 I/O 依赖边确定性回写与三类事件粒度门禁）。

Phase 2A-R2 升级清单：
1. **R2-1（Stage 2 契约 -> Stage 1 DAG 确定性九步依赖回写闭环）**：
   - 步骤 1–2：Stage 1 生成初始 DAG 骨架 → Stage 2 分批补全全部事件 I/O 契约与粒度元数据；
   - 步骤 3–4：确定性核验真实生产者→消费者契约（`derive_verified_io_backprop_edges`），为每条缺失数据流边生成结构化反例；
   - 步骤 5：仅基于已证实的 I/O 数据依赖提出边修订（**严禁无证据加边，严禁错误串行化独立并行事件！**）；
   - 步骤 6：Kahn 拓扑无环检查（若加边会引入环路则当场拒绝该边并报 I/O 环路反例）；
   - 步骤 7：重验并行组与条件分支（仅拆分确实存在数据依赖的冲突对，保留所有真正独立的并行事件！）；
   - 步骤 8–9：重验受影响端点的契约与全部 T1–T10 门禁，全量通过才签发 `PLAN_VERIFIED`！
2. **R2-2（三类事件粒度验证与复合展开门禁 T10）**：
   - 支持显式声明 `event_class` (`atomic_operation | logical_composite | verification`)、`action_boundary`、`observable_acceptance`、`contains_multiple_required_ops`；
   - 拦截粗粒度压缩（如 `6104387_2` 吞并 song/album/playlist 检索）与无依据额外副作用动作（如 `deactivate spotify`）；
3. **E4 / E5 / E6 干净消融开关**：
   - `enable_io_backprop=False, enable_granularity_gate=False` -> **E4**（两阶段基线）
   - `enable_io_backprop=True,  enable_granularity_gate=False` -> **E5**（两阶段 + R2-1 依赖边回写）
   - `enable_io_backprop=True,  enable_granularity_gate=True`  -> **E6**（两阶段 + R2-1 依赖边回写 + R2-2 粒度验证）
"""
from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import norm_token
from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_feedback import FeedbackRoundRecord, _merge_usage, compute_modified_fields
from v700_clean.core.semantic_roles import canonicalize_verb_minimal
from v700_clean.core.task_compiler import (
    CompiledTaskStructure,
    DependencyEdge,
    EnvGroundingStatus,
    PlanStatus,
    ValidationCounterexample,
    _COND_TRIGGER_RE,
    _SPLIT_BRANCH_RE,
)
from v700_clean.core.task_completeness_verifier import (
    OFFICIAL_APPWORLD_APPS,
    UNSUPPORTED_APPWORLD_APPS,
    _SW_NON_ACTIVATABLE_OBJECTS,
    _has_path,
    _kahn_topo_and_cycle_check,
    audit_instruction_env_grounding,
    compile_and_verify_task_candidate,
    extract_deterministic_instruction_requirements,
)

# 不得作为生产者→消费者跨事件数据依赖依据的通用初始环境只读词（避免把独立事件误串行化！）
_GENERIC_ENV_INITIAL_TOKENS: frozenset[str] = frozenset({
    "env", "environment", "start_room", "kitchen", "workshop", "greenhouse", "outside", "foundry",
    "art_studio", "bedroom", "living_room", "bathroom", "hallway", "disk", "file_system", "supervisor",
    "supervisor_account", "supervisor_creds", "creds", "credentials", "initial_state",
})


# ==============================================================================
# 1. Stage 1 与 Stage 2 专用精简提示词（加入 R2-2 三类事件粒度规范，零测试集硬编码）
# ==============================================================================

STAGE1_SKELETON_SYSTEM_PROMPT = """You are Stage 1 (Task Skeleton, Granularity & DAG Planner) of a two-stage Task Structure Compiler.
Output ONLY a compact skeleton JSON object with EXACTLY these keys:
{
  "unsupported_capabilities": [],
  "requirements": [
    {"req_id": "R1", "clause": "<concise clause from instruction>", "required_action": "<canonical verb>", "required_object": "<target>", "critical": true}
  ],
  "skeleton_events": [
    {
      "event_id": "E1",
      "title": "<short snake_case title>",
      "event_class": "atomic_operation | verification",
      "predicate": "<canonical verb>",
      "object": "<natural lowercase target>",
      "tool": "default_in_env",
      "destination": "default_in_env",
      "critical": true,
      "contains_multiple_required_ops": false,
      "covers_req_ids": ["R1"]
    }
  ],
  "dependencies": [["E1", "E2"]],
  "parallel_groups": [],
  "conditional_branches": [
    {"condition": "<explicit condition>", "true_event": "<action when true>", "false_event": "<action when false>", "branch_event_ids": ["E4"]}
  ],
  "final_acceptance_criteria": ["<concise explicit end-to-end completion criteria required by the instruction>"]
}

Strict Stage-1 Rules:
1. ENVIRONMENT HONESTY (NO SILENT GOAL SUBSTITUTION):
   - In `appworld`, ONLY these 11 official apps exist: api_docs, supervisor, amazon, phone, file_system, spotify, venmo, gmail, splitwise, simple_note, todoist. If the instruction requires a non-existent app (e.g. calendar, bank, slack, paypal), list it in `unsupported_capabilities` and DO NOT substitute another app!
   - In `scienceworld`, closed doors/containers/bee hives MUST use predicate `"open"`, NEVER `"activate"`. If an instruction demands an unsupported apparatus (e.g. litmus paper / pH acid-base box), list it in `unsupported_capabilities`.
2. ATOMIC EVENT GRANULARITY & ZERO SPURIOUS EXTRA EVENTS (R2-2):
   - Every distinct data source, retrieval, transformation, action, or verification step MUST be its own `atomic_operation` or `verification` event!
   - NEVER compress multiple distinct data sources or steps into one coarse event (e.g. if an instruction asks to export songs from song library, album library, AND all playlists into a CSV, emit SEPARATE atomic `list` events for song library, album library, and playlists BEFORE the `export` event!).
   - NEVER invent unrequested side-effect or cleanup actions (e.g. NEVER emit `deactivate spotify`, `logout`, `delete`, or `cancel` unless the instruction explicitly asks for it!).
   - Keep a single quantified action on homogeneous items (e.g. "collect two seeds", "water both pots") as ONE event; emit separate events for distinct items/sources/branches/parallel tasks.
3. STRICT ACYCLIC DAG & PARALLEL INDEPENDENCE:
   - `dependencies` MUST be a strict DAG: NEVER create self-loops `["E1", "E1"]`, NEVER create cycles, only use declared event_ids.
   - Connect every sequential producer->consumer step explicitly in `dependencies` (e.g. retrieving seeds -> planting seeds -> watering -> waiting -> focusing).
   - If two events are genuinely independent (e.g. listing songs vs listing albums, or two independent queries/sensors), DO NOT put a dependency edge between them! Zero-edge DAG `dependencies: []` is completely valid when all events are mutually independent.
   - Put >=2 mutually independent events into `parallel_groups` ONLY when there is NO directed path between them in `dependencies`. Never output `[[]]` or single-element sublists.
4. CONDITIONAL BRANCHES, CANONICAL PREDICATES & FINAL CRITERIA:
   - Use standard canonical verb lemmas: pick_up, retrieve, locate, move, plant, water, open, wait, focus_on, connect, inspect, examine, measure, pour, activate, deactivate, mix, teleport, calculate, filter, remove, verify, login, list, search, query, shift, disable, refund, follow, create, add, export, pay, reply, cancel, message, request, complete, clone, test, publish, snapshot, apply, deploy, read, redact, quarantine, load, migrate, clean, notify, merge, download, decrypt, split, copy, replay, commit, rotate, archive, plan, promote, select.
   - Whenever the instruction contains conditional logic (if/else/otherwise/unless/only if/quarantine invalid vs load valid), populate `conditional_branches`.
   - Every item in `final_acceptance_criteria` must directly correspond to explicit action(s) present in `skeleton_events`.

Output ONLY the single compact JSON object. No markdown fences or prose."""


STAGE1_REVISION_SYSTEM_PROMPT = """You are fixing specific deterministic Stage-1 DAG, granularity, or requirement counterexamples in a compact Task Skeleton JSON.
Strict Rule: Fix ONLY the flagged defects (expand any coarse composite into atomic_operation events, remove any unsupported extra event, remove self-loops/cycles, fix parallel_groups vs dependencies conflict, add missing critical event, or fix unsupported affordance). Keep all valid events and edges intact.
Output ONLY the updated compact JSON object."""


STAGE2_ENRICH_SYSTEM_PROMPT = """You are Stage 2 (Per-Event Contract & Granularity Enricher) of a two-stage Task Structure Compiler.
Given a LOCKED Stage-1 Task Skeleton and a target batch of event_ids, output ONLY a JSON object with key `"event_contracts"` containing one entry per event_id in the batch:
{
  "event_contracts": [
    {
      "event_id": "E1",
      "event_class": "atomic_operation | verification",
      "action_boundary": "<clear start-to-end scope boundary of this single event>",
      "observable_acceptance": "<concrete observable evidence proving postcondition>",
      "contains_multiple_required_ops": false,
      "semantic_roles": {
        "entity_head": "<core noun head>",
        "identifying_modifiers": ["<classifying/identity modifiers>"],
        "mutable_attributes": ["<temporary state/condition modifiers>"],
        "agent": "agent",
        "patient": "<target object phrase>",
        "recipient": "default_in_env",
        "source": "default_in_env",
        "destination": "<target destination or 'default_in_env'>",
        "instrument": "<explicit tool or 'default_in_env'>",
        "quantity_or_measure": "default_in_env"
      },
      "quantifier": "exists_1",
      "quant_count": null,
      "inputs": ["<non-empty list: initial env context OR exact output artifact name produced by an upstream dependency event>"],
      "outputs": ["<non-empty list of unique snake_case artifact names produced by this event>"],
      "precondition": "<concise precondition state>",
      "postcondition": "<concise postcondition state explicitly reflecting the event's achieved result>",
      "intermediate_state": "S_mid_1: <concise observable intermediate state>",
      "constraints": ["<relevant hard constraints>"],
      "exclusions": []
    }
  ]
}

Strict Stage-2 Rules:
1. Emit contracts for EVERY `event_id` requested in the batch — exact same `event_id` strings, no extras, no omissions.
2. NEVER emit empty `inputs` (initial events MUST list starting context like `["env"]`, `["start_room"]`, `["supervisor_account"]`) and NEVER emit empty `outputs`.
3. I/O DATA-FLOW PRECISION:
   - Use UNIQUE snake_case output artifact names across different events so producers are unambiguous.
   - If event E_v truly requires an artifact produced by event E_u, reference E_u's exact output artifact name in `E_v.inputs`.
   - If two events are genuinely independent/parallel, DO NOT make one consume the other's outputs!
4. Make `postcondition`, `intermediate_state`, and `observable_acceptance` explicitly reflect the event's achieved state and data artifacts.

Output ONLY the JSON object. No markdown fences or prose."""


# ==============================================================================
# 2. R2-1: Stage 2 契约 -> Stage 1 DAG 确定性九步依赖回写算法
# ==============================================================================

def derive_verified_io_backprop_edges(
    events: Sequence[Dict[str, Any]],
    existing_dependencies: Sequence[Any],
) -> Tuple[List[Dict[str, str]], List[ValidationCounterexample]]:
    """步骤 3–4：确定性核验真实 I/O 生产者→消费者，提取所有缺失但有确凿契约证据的依赖边与结构化反例。"""
    id_set = {str(e.get("event_id") or "").strip() for e in events if isinstance(e, dict) and str(e.get("event_id") or "").strip()}
    adj: Dict[str, List[str]] = {eid: [] for eid in id_set}
    for d in existing_dependencies:
        if isinstance(d, (list, tuple)) and len(d) >= 2:
            u, v = str(d[0]).strip(), str(d[1]).strip()
        elif isinstance(d, dict):
            u = str(d.get("src_event_id") or d.get("from") or d.get("src") or "").strip()
            v = str(d.get("dst_event_id") or d.get("to") or d.get("dst") or "").strip()
        else:
            continue
        if u in id_set and v in id_set and u != v:
            adj[u].append(v)

    # 仅索引非泛环境词的真实产物（若有多个事件同名产出同一词则视为歧义不自动推断，避免无依据加边！）
    prod_counts: Dict[str, List[str]] = {}
    for ev in events:
        if not isinstance(ev, dict):
            continue
        eid = str(ev.get("event_id") or "").strip()
        for o in (ev.get("outputs") or []):
            on = norm_token(o)
            if on and on not in _GENERIC_ENV_INITIAL_TOKENS:
                prod_counts.setdefault(on, [])
                if eid not in prod_counts[on]:
                    prod_counts[on].append(eid)

    unique_producer: Dict[str, str] = {art: eids[0] for art, eids in prod_counts.items() if len(eids) == 1}

    proposed: List[Dict[str, str]] = []
    ces: List[ValidationCounterexample] = []
    seen_pairs: Set[Tuple[str, str]] = set()
    for ev in events:
        if not isinstance(ev, dict):
            continue
        dst_eid = str(ev.get("event_id") or "").strip()
        for inp in (ev.get("inputs") or []):
            in_n = norm_token(inp)
            src_eid = unique_producer.get(in_n)
            if src_eid and src_eid != dst_eid and not _has_path(adj, src_eid, dst_eid):
                if (src_eid, dst_eid) not in seen_pairs:
                    seen_pairs.add((src_eid, dst_eid))
                    proposed.append({"src_event_id": src_eid, "dst_event_id": dst_eid, "artifact": str(inp)})
                    ces.append(
                        ValidationCounterexample(
                            gate_id="T5_io_contracts_complete",
                            field_path="dependencies",
                            message=f"Verified I/O data dependency missing in Stage-1 DAG: {dst_eid} consumes '{inp}' uniquely produced by {src_eid}.",
                            evidence=f"{src_eid}.outputs -> '{inp}' -> {dst_eid}.inputs",
                            required_fix=f"Back-propagate verified I/O dependency edge [{src_eid}, {dst_eid}] into Stage-1 DAG and re-verify acyclicity and parallel_groups.",
                        )
                    )
    return proposed, ces


def apply_verified_io_edge_backpropagation(
    merged_candidate: Dict[str, Any],
    task_id: str,
    env_domain: str,
    instruction: str,
    initial_obs: str = "",
    strict_env_affordance: bool = True,
    enable_granularity_gate: bool = False,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
) -> Tuple[Dict[str, Any], CompiledTaskStructure, Dict[str, Any]]:
    """步骤 5–9：严格基于已证实 I/O 证据执行依赖边回写、无环检验、并行组/分支重验与受影响契约复审。"""
    updated = copy.deepcopy(merged_candidate)
    events = updated.get("events") or []
    raw_deps = list(updated.get("dependencies") or [])
    ev_ids = [str(e.get("event_id") or "").strip() for e in events if isinstance(e, dict) and str(e.get("event_id") or "").strip()]

    # 步骤 3–4：确定性派生缺失的已证实 I/O 依赖边
    proposed, missing_ces = derive_verified_io_backprop_edges(events, raw_deps)

    # 构造当前合法边集
    cur_edges: List[DependencyEdge] = []
    cur_pairs: Set[Tuple[str, str]] = set()
    for d in raw_deps:
        if isinstance(d, (list, tuple)) and len(d) >= 2:
            u, v = str(d[0]).strip(), str(d[1]).strip()
        elif isinstance(d, dict):
            u = str(d.get("src_event_id") or d.get("from") or d.get("src") or "").strip()
            v = str(d.get("dst_event_id") or d.get("to") or d.get("dst") or "").strip()
        else:
            continue
        if u in ev_ids and v in ev_ids and u != v and (u, v) not in cur_pairs:
            cur_edges.append(DependencyEdge(src_event_id=u, dst_event_id=v))
            cur_pairs.add((u, v))

    # 步骤 5–6：逐条试探回写，仅在保持严格无环（Kahn cycle_nodes == []）时采纳！
    accepted_edges: List[Dict[str, str]] = []
    rejected_cycle_edges: List[Dict[str, str]] = []
    affected_events: Set[str] = set()

    for p in proposed:
        u, v, art = p["src_event_id"], p["dst_event_id"], p["artifact"]
        if (u, v) in cur_pairs:
            continue
        trial_edges = cur_edges + [DependencyEdge(src_event_id=u, dst_event_id=v, reason="verified_io_backprop", artifact_passed=art)]
        _, cyc = _kahn_topo_and_cycle_check(ev_ids, trial_edges)
        if cyc:
            rejected_cycle_edges.append({"src_event_id": u, "dst_event_id": v, "artifact": art, "cycle_nodes": cyc})
        else:
            cur_edges = trial_edges
            cur_pairs.add((u, v))
            raw_deps.append([u, v])
            accepted_edges.append(p)
            affected_events.add(u)
            affected_events.add(v)

    updated["dependencies"] = raw_deps

    # 步骤 7：重验并行组与条件分支（仅拆除因真实数据依赖不再独立的成员对，绝不盲目串行化独立并行事件！）
    adj: Dict[str, List[str]] = {eid: [] for eid in ev_ids}
    for e in cur_edges:
        adj[e.src_event_id].append(e.dst_event_id)

    orig_par = updated.get("parallel_groups") or []
    new_par: List[List[str]] = []
    adjusted_par_notes: List[str] = []
    for grp in orig_par if isinstance(orig_par, list) else []:
        if not isinstance(grp, list) or len(grp) < 2:
            continue
        clean_g = [str(x).strip() for x in grp if str(x or "").strip() in set(ev_ids)]
        # 贪心保留最大互无传递依赖的独立子集（确保真正独立的事件保持并行！）
        kept: List[str] = []
        removed: List[str] = []
        for cand_eid in clean_g:
            if any(_has_path(adj, k, cand_eid) or _has_path(adj, cand_eid, k) for k in kept):
                removed.append(cand_eid)
            else:
                kept.append(cand_eid)
        if removed:
            adjusted_par_notes.append(f"split_dependent_from_parallel:{clean_g}->kept={kept},removed={removed}")
        if len(kept) >= 2:
            new_par.append(kept)
    updated["parallel_groups"] = new_par

    # 步骤 8：检查受影响事件的契约完整性（inputs/outputs/pre/post/intermediate_state 非空）
    affected_reverified: Dict[str, bool] = {}
    for ev in events:
        if isinstance(ev, dict) and str(ev.get("event_id") or "").strip() in affected_events:
            eid = str(ev["event_id"]).strip()
            affected_reverified[eid] = bool(ev.get("inputs") and ev.get("outputs") and ev.get("precondition") and ev.get("postcondition") and ev.get("intermediate_state"))

    # 步骤 9：全量运行 T1–T10 终审门禁，未全部通过绝不放行！
    recompiled = compile_and_verify_task_candidate(
        task_id=task_id,
        env_domain=env_domain,
        instruction=instruction,
        candidate=updated,
        initial_obs=initial_obs,
        strict_env_affordance=strict_env_affordance,
        enable_granularity_gate=enable_granularity_gate,
        annotated_atomic_ops=annotated_atomic_ops,
    )
    # 若有边因环路被拒绝，确保 T2/T5 不放行
    if rejected_cycle_edges:
        recompiled.validation_report.gate_results["T2_dag_acyclic"] = False
        recompiled.validation_report.passed = False
        recompiled.validation_report.status = PlanStatus.PLAN_UNVERIFIED
        recompiled.task_contract.status = PlanStatus.PLAN_UNVERIFIED
        for rc in rejected_cycle_edges:
            recompiled.validation_report.hard_errors.append(
                ValidationCounterexample(
                    gate_id="T2_dag_acyclic",
                    field_path="dependencies",
                    message=f"Rejected I/O backprop edge [{rc['src_event_id']}, {rc['dst_event_id']}] for artifact '{rc['artifact']}' because it would create cycle {rc['cycle_nodes']}.",
                    evidence=str(rc),
                    required_fix="Fix cyclic input/output consumer-producer definitions so data flow is strictly acyclic.",
                )
            )

    backprop_trace = {
        "triggered": len(proposed) > 0,
        "proposed_edges": proposed,
        "accepted_edges": accepted_edges,
        "rejected_cycle_edges": rejected_cycle_edges,
        "missing_edge_counterexamples": [c.to_dict() for c in missing_ces],
        "adjusted_parallel_groups": adjusted_par_notes,
        "affected_events_reverified": affected_reverified,
        "post_backprop_status": recompiled.task_contract.status.value,
    }
    recompiled.completeness_evidence.io_backprop_trace = backprop_trace
    return updated, recompiled, backprop_trace


# ==============================================================================
# 3. Stage 1 确定性骨架验证器与 Stage 1+2 确定性合并器
# ==============================================================================

def verify_stage1_skeleton(
    task_id: str,
    env_domain: str,
    instruction: str,
    skeleton: Optional[Dict[str, Any]],
    initial_obs: str = "",
    strict_env_affordance: bool = True,
    enable_granularity_gate: bool = False,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
) -> Tuple[PlanStatus, EnvGroundingStatus, List[ValidationCounterexample], Dict[str, bool]]:
    """对 Stage 1 轻量骨架运行快速确定性门禁（DAG 无环、并行无冲突、需求覆盖、环境冲突与 R2-2 粒度预检）。"""
    errors: List[ValidationCounterexample] = []
    gates: Dict[str, bool] = {
        "S1_skeleton_schema": True,
        "S1_dag_acyclic": True,
        "S1_parallel_valid": True,
        "S1_branches_valid": True,
        "S1_requirements_covered": True,
        "S1_env_grounded": True,
    }
    if enable_granularity_gate:
        gates["S1_granularity_precheck"] = True

    env_status, env_conflicts = (
        audit_instruction_env_grounding(instruction, env_domain, initial_obs=initial_obs)
        if strict_env_affordance
        else (EnvGroundingStatus.UNKNOWN, [])
    )
    if env_conflicts:
        gates["S1_env_grounded"] = False
        for cmsg in env_conflicts:
            errors.append(
                ValidationCounterexample(
                    "S1_env_grounded",
                    "unsupported_capabilities",
                    f"UNSUPPORTED_ENVIRONMENT: {cmsg}",
                    cmsg,
                    "Do not silently substitute user goal; halt with UNSUPPORTED_ENVIRONMENT.",
                )
            )
        return PlanStatus.UNSUPPORTED_ENVIRONMENT, EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT, errors, gates

    if not isinstance(skeleton, dict):
        gates["S1_skeleton_schema"] = False
        errors.append(ValidationCounterexample("S1_skeleton_schema", "$root", "Stage 1 skeleton is not a valid JSON object.", str(type(skeleton).__name__), "Return one valid compact JSON skeleton."))
        return PlanStatus.PLAN_UNVERIFIED, env_status, errors, gates

    cand_unsup = [str(x).strip() for x in (skeleton.get("unsupported_capabilities") or []) if str(x or "").strip()]
    if cand_unsup and strict_env_affordance:
        gates["S1_env_grounded"] = False
        errors.append(
            ValidationCounterexample("S1_env_grounded", "unsupported_capabilities", f"Planner declared unsupported capabilities: {cand_unsup}", str(cand_unsup), "Keep UNSUPPORTED_ENVIRONMENT.")
        )
        return PlanStatus.UNSUPPORTED_ENVIRONMENT, EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT, errors, gates

    raw_evs = skeleton.get("skeleton_events") or skeleton.get("events") or []
    if not isinstance(raw_evs, list) or len(raw_evs) < 2:
        gates["S1_skeleton_schema"] = False
        errors.append(ValidationCounterexample("S1_skeleton_schema", "skeleton_events", f"Need >=2 skeleton events, got {len(raw_evs) if isinstance(raw_evs, list) else 0}.", "", "Decompose all distinct actions into E1, E2, ..."))
        return PlanStatus.PLAN_UNVERIFIED, env_status, errors, gates

    ev_ids: List[str] = []
    ev_by_id: Dict[str, Dict[str, Any]] = {}
    for idx, ev in enumerate(raw_evs):
        if not isinstance(ev, dict):
            gates["S1_skeleton_schema"] = False
            errors.append(ValidationCounterexample("S1_skeleton_schema", f"skeleton_events[{idx}]", "Event is not a dict.", "", "Emit dict for every event."))
            continue
        eid = str(ev.get("event_id") or "").strip()
        pred = canonicalize_verb_minimal(str(ev.get("predicate") or ""))
        if not eid or eid in ev_by_id:
            gates["S1_skeleton_schema"] = False
            errors.append(ValidationCounterexample("S1_skeleton_schema", f"skeleton_events[{idx}].event_id", f"Missing or duplicate event_id '{eid}'.", eid, f"Assign unique event_id 'E{idx+1}'."))
            continue
        if not pred:
            gates["S1_skeleton_schema"] = False
            errors.append(ValidationCounterexample("S1_skeleton_schema", f"skeleton_events.{eid}.predicate", "Missing predicate.", "", "Provide canonical verb predicate."))
            continue
        ev_ids.append(eid)
        ev_by_id[eid] = ev

    # DAG 无环与边校验（Bug R1：允许合法零依赖边 DAG！）
    raw_deps = skeleton.get("dependencies") or []
    dep_objs: List[DependencyEdge] = []
    adj: Dict[str, List[str]] = {eid: [] for eid in ev_ids}
    for idx, d in enumerate(raw_deps if isinstance(raw_deps, list) else []):
        if isinstance(d, (list, tuple)) and len(d) >= 2:
            u, v = str(d[0]).strip(), str(d[1]).strip()
        elif isinstance(d, dict):
            u = str(d.get("src_event_id") or d.get("from") or d.get("src") or "").strip()
            v = str(d.get("dst_event_id") or d.get("to") or d.get("dst") or "").strip()
        else:
            gates["S1_dag_acyclic"] = False
            errors.append(ValidationCounterexample("S1_dag_acyclic", f"dependencies[{idx}]", "Invalid edge format.", str(d), "Use [src_event_id, dst_event_id]."))
            continue
        if u not in ev_by_id or v not in ev_by_id:
            gates["S1_dag_acyclic"] = False
            errors.append(ValidationCounterexample("S1_dag_acyclic", f"dependencies[{idx}]", f"Dangling edge [{u}, {v}].", f"{u}->{v}", "Reference only declared event_ids."))
            continue
        if u == v:
            gates["S1_dag_acyclic"] = False
            errors.append(ValidationCounterexample("S1_dag_acyclic", f"dependencies[{idx}]", f"Self-loop [{u}, {u}] is forbidden.", u, f"DELETE the self-loop edge ['{u}', '{u}'] from dependencies."))
            continue
        dep_objs.append(DependencyEdge(src_event_id=u, dst_event_id=v))
        adj[u].append(v)

    _, cycle_nodes = _kahn_topo_and_cycle_check(ev_ids, dep_objs)
    if cycle_nodes:
        gates["S1_dag_acyclic"] = False
        errors.append(ValidationCounterexample("S1_dag_acyclic", "dependencies", f"Cycle detected involving {cycle_nodes}.", str(cycle_nodes), "Remove back-edge(s) to make dependencies a strict acyclic DAG."))

    # Parallel group 独立性校验
    raw_par = skeleton.get("parallel_groups") or []
    for idx, grp in enumerate(raw_par if isinstance(raw_par, list) else []):
        if not isinstance(grp, list) or len(grp) < 2:
            gates["S1_parallel_valid"] = False
            errors.append(ValidationCounterexample("S1_parallel_valid", f"parallel_groups[{idx}]", f"Parallel group {grp!r} must have >=2 event_ids.", str(grp), "DELETE empty [] or 1-element sublists from parallel_groups completely."))
            continue
        clean_g = [str(x).strip() for x in grp if str(x or "").strip()]
        bad = [x for x in clean_g if x not in ev_by_id]
        if bad:
            gates["S1_parallel_valid"] = False
            errors.append(ValidationCounterexample("S1_parallel_valid", f"parallel_groups[{idx}]", f"Unknown event_ids in parallel_groups: {bad}.", str(bad), "Use only declared event_ids."))
            continue
        for i in range(len(clean_g)):
            for j in range(i + 1, len(clean_g)):
                u, v = clean_g[i], clean_g[j]
                if _has_path(adj, u, v) or _has_path(adj, v, u):
                    gates["S1_parallel_valid"] = False
                    errors.append(
                        ValidationCounterexample(
                            "S1_parallel_valid",
                            f"parallel_groups[{idx}]",
                            f"Conflict: ({u}, {v}) are listed in parallel_groups AND have a directed dependency path between them.",
                            f"conflict:{u}<->{v}",
                            f"If {u} and {v} run concurrently, DELETE the edge between {u} and {v} in `dependencies`. Otherwise remove one from parallel_groups and delete the sublist if <2 remain.",
                        )
                    )
                    break

    raw_cb = skeleton.get("conditional_branches") or []
    cond_hit = _COND_TRIGGER_RE.search(instruction) or _SPLIT_BRANCH_RE.search(instruction)
    if cond_hit and not (isinstance(raw_cb, list) and any(isinstance(b, dict) and str(b.get("condition") or "").strip() for b in raw_cb)):
        gates["S1_branches_valid"] = False
        errors.append(ValidationCounterexample("S1_branches_valid", "conditional_branches", f"Conditional cue '{cond_hit.group(0)}' present but conditional_branches is empty.", cond_hit.group(0), "Add explicit {condition, true_event, false_event, branch_event_ids}."))

    fcs = [str(x).strip() for x in (skeleton.get("final_acceptance_criteria") or []) if str(x or "").strip()]
    if not fcs:
        gates["S1_requirements_covered"] = False
        errors.append(ValidationCounterexample("S1_requirements_covered", "final_acceptance_criteria", "Missing final_acceptance_criteria.", "", "List explicit end-to-end acceptance criteria matching skeleton_events."))

    if strict_env_affordance:
        dom = norm_token(env_domain)
        if dom == "scienceworld":
            for eid, ev in ev_by_id.items():
                ep = canonicalize_verb_minimal(str(ev.get("predicate") or ""))
                eo = norm_token(str(ev.get("object") or "")).replace("_", " ")
                if ep == "activate" and any(na in eo for na in _SW_NON_ACTIVATABLE_OBJECTS):
                    gates["S1_env_grounded"] = False
                    errors.append(ValidationCounterexample("S1_env_grounded", f"skeleton_events.{eid}", f"Cannot 'activate' container/hive '{eo}' in ScienceWorld.", f"activate {eo}", f"Change predicate of {eid} from 'activate' to 'open'."))
        elif dom == "appworld":
            for eid, ev in ev_by_id.items():
                blob = norm_token(f"{ev.get('title','')} {ev.get('object','')} {ev.get('tool','')} {ev.get('destination','')}")
                for bad_app in UNSUPPORTED_APPWORLD_APPS:
                    if re.search(rf"\b{re.escape(bad_app)}\b", blob):
                        gates["S1_env_grounded"] = False
                        errors.append(ValidationCounterexample("S1_env_grounded", f"skeleton_events.{eid}", f"Unsupported AppWorld app '{bad_app}' referenced.", bad_app, f"Use only official AppWorld apps {sorted(OFFICIAL_APPWORLD_APPS)} or report unsupported_capabilities."))

    det_reqs = extract_deterministic_instruction_requirements(instruction, env_domain)
    skel_preds = {canonicalize_verb_minimal(str(ev.get("predicate") or "")) for ev in ev_by_id.values()}
    skel_text = norm_token(" ".join(f"{ev.get('title','')} {ev.get('predicate','')} {ev.get('object','')}" for ev in ev_by_id.values())).replace("_", " ")
    hard_req_verbs = {
        "focus_on", "complete", "submit", "open", "deactivate", "disable", "refund",
        "export", "water", "plant", "mix", "measure", "verify", "redact", "rotate",
        "quarantine", "decrypt", "split", "replay", "promote", "publish", "deploy",
    }
    for rq in det_reqs:
        ra = canonicalize_verb_minimal(rq["required_action"])
        if ra not in hard_req_verbs:
            continue
        ok = ra in skel_preds
        if not ok:
            if ra == "complete":
                ok = "submit" in skel_preds
            elif ra == "disable" and norm_token(env_domain) in ("appworld", "general"):
                ok = "deactivate" in skel_preds
            elif ra == "export":
                ok = bool({"write", "save"} & skel_preds)
            elif ra == "verify":
                ok = bool({"inspect", "examine", "test", "replay"} & skel_preds)
            elif ra == "water":
                ok = "pour" in skel_preds and "water" in skel_text
            elif ra == "plant":
                ok = "move" in skel_preds and "seed" in skel_text
            elif ra == "refund":
                ok = bool({"pay", "send"} & skel_preds) and "refund" in skel_text
        if not ok:
            gates["S1_requirements_covered"] = False
            errors.append(
                ValidationCounterexample(
                    "S1_requirements_covered",
                    "skeleton_events",
                    f"Required instruction action '{ra}' (from clause '{rq['clause'][:80]}') is missing from skeleton_events.",
                    f"missing_action:{ra}",
                    f"Add an explicit event with predicate='{ra}' covering '{rq['clause'][:80]}' and wire its dependencies.",
                )
            )

    # R2-2 Stage 1 粒度预检：尽早在轻骨架阶段展开粗粒度复合事件与剔除无依据额外副作用事件！
    if enable_granularity_gate and ev_by_id:
        stub_events = []
        for eid in ev_ids:
            sev = ev_by_id[eid]
            stub_events.append({
                "event_id": eid,
                "title": str(sev.get("title") or f"{sev.get('predicate','')}_{sev.get('object','')}"),
                "predicate": str(sev.get("predicate") or ""),
                "subject": "agent",
                "object": str(sev.get("object") or "default_in_env"),
                "tool": str(sev.get("tool") or "default_in_env"),
                "destination": str(sev.get("destination") or "default_in_env"),
                "event_class": sev.get("event_class"),
                "contains_multiple_required_ops": sev.get("contains_multiple_required_ops", False),
                "env_atomic_justification": sev.get("env_atomic_justification", ""),
                "inputs": ["env"], "outputs": [f"out_{eid}"],
                "precondition": "ready", "postcondition": f"{sev.get('predicate','')} {sev.get('object','')} done",
                "intermediate_state": f"S_{eid}: done",
            })
        stub_comp = compile_and_verify_task_candidate(
            task_id=task_id, env_domain=env_domain, instruction=instruction,
            candidate={"events": stub_events, "dependencies": raw_deps, "parallel_groups": raw_par, "conditional_branches": raw_cb, "final_acceptance_criteria": fcs or ["done"]},
            initial_obs=initial_obs, strict_env_affordance=False, enforce_instruction_grounding=False,
            enable_granularity_gate=True, annotated_atomic_ops=annotated_atomic_ops,
        )
        g_errs = [e for e in stub_comp.validation_report.hard_errors if e.gate_id == "T10_event_granularity_verified"]
        if g_errs:
            gates["S1_granularity_precheck"] = False
            errors.extend(g_errs)

    status = PlanStatus.PLAN_VERIFIED if not errors else PlanStatus.PLAN_UNVERIFIED
    return status, env_status, errors, gates


def merge_stage1_and_stage2(
    skeleton: Dict[str, Any],
    contracts_by_eid: Dict[str, Dict[str, Any]],
) -> Tuple[Optional[Dict[str, Any]], List[ValidationCounterexample]]:
    """确定性合并 Stage 1 锁定骨架与 Stage 2 逐事件契约，强制检查 1-to-1 event_id 一致性（零遗漏/零篡改）。"""
    errs: List[ValidationCounterexample] = []
    skel_evs = skeleton.get("skeleton_events") or skeleton.get("events") or []
    if not isinstance(skel_evs, list) or not skel_evs:
        return None, [ValidationCounterexample("T1_events_and_frames", "skeleton_events", "Cannot merge empty Stage 1 skeleton.", "", "Provide valid Stage 1 skeleton.")]

    skel_ids = [str(ev.get("event_id") or "").strip() for ev in skel_evs if isinstance(ev, dict)]
    missing_ids = [eid for eid in skel_ids if eid not in contracts_by_eid]
    extra_ids = [eid for eid in contracts_by_eid if eid not in set(skel_ids)]
    if missing_ids:
        errs.append(ValidationCounterexample("T1_events_and_frames", "event_contracts", f"Stage 2 omitted contracts for Stage 1 event_ids: {missing_ids}.", str(missing_ids), f"Provide contracts for all missing event_ids: {missing_ids}."))
    if extra_ids:
        errs.append(ValidationCounterexample("T1_events_and_frames", "event_contracts", f"Stage 2 invented undeclared event_ids not in Stage 1: {extra_ids}.", str(extra_ids), "Remove undeclared event_ids; keep exact Stage 1 bijection."))

    merged_events: List[Dict[str, Any]] = []
    for sev in skel_evs:
        eid = str(sev.get("event_id") or "").strip()
        c = contracts_by_eid.get(eid) or {}
        sroles = c.get("semantic_roles") if isinstance(c.get("semantic_roles"), dict) else {}
        merged_events.append({
            "event_id": eid,
            "title": str(sev.get("title") or f"{sev.get('predicate','')}_{sev.get('object','')}").strip(),
            "event_class": str(c.get("event_class") or sev.get("event_class") or "atomic_operation").strip(),
            "action_boundary": str(c.get("action_boundary") or "").strip(),
            "observable_acceptance": str(c.get("observable_acceptance") or c.get("intermediate_state") or "").strip(),
            "contains_multiple_required_ops": bool(c.get("contains_multiple_required_ops", sev.get("contains_multiple_required_ops", False))),
            "env_atomic_justification": str(c.get("env_atomic_justification") or sev.get("env_atomic_justification") or "").strip(),
            "predicate": str(sev.get("predicate") or "").strip(),
            "subject": str(sroles.get("agent") or c.get("subject") or "agent").strip(),
            "object": str(sev.get("object") or sroles.get("patient") or "default_in_env").strip(),
            "tool": str(sev.get("tool") or sroles.get("instrument") or "default_in_env").strip(),
            "destination": str(sev.get("destination") or sroles.get("destination") or "default_in_env").strip(),
            "critical": bool(sev.get("critical", True)),
            "covers_req_ids": list(sev.get("covers_req_ids") or []),
            "semantic_roles": sroles,
            "quantifier": str(c.get("quantifier") or "exists_1").strip(),
            "quant_count": c.get("quant_count"),
            "inputs": list(c.get("inputs") or []),
            "outputs": list(c.get("outputs") or []),
            "precondition": str(c.get("precondition") or "").strip(),
            "postcondition": str(c.get("postcondition") or "").strip(),
            "intermediate_state": str(c.get("intermediate_state") or "").strip(),
            "constraints": list(c.get("constraints") or []),
            "exclusions": list(c.get("exclusions") or []),
        })

    clause_map: Dict[str, List[str]] = {}
    for rq in (skeleton.get("requirements") or []):
        if isinstance(rq, dict) and rq.get("req_id") and rq.get("clause"):
            rid = str(rq["req_id"]).strip()
            eids = [ev["event_id"] for ev in merged_events if rid in (ev.get("covers_req_ids") or [])]
            clause_map[str(rq["clause"])] = eids

    merged = {
        "unsupported_capabilities": list(skeleton.get("unsupported_capabilities") or []),
        "requirements": list(skeleton.get("requirements") or []),
        "events": merged_events,
        "dependencies": copy.deepcopy(skeleton.get("dependencies") or []),
        "parallel_groups": copy.deepcopy(skeleton.get("parallel_groups") or []),
        "conditional_branches": copy.deepcopy(skeleton.get("conditional_branches") or []),
        "final_acceptance_criteria": list(skeleton.get("final_acceptance_criteria") or []),
        "clause_to_event_map": clause_map,
    }
    return merged, errs


# ==============================================================================
# 4. 两阶段闭环主入口（支持 E4 / E5 / E6 干净消融！）
# ==============================================================================

@dataclass
class TwoStageTaskOutcome:
    stage1_initial_skeleton: Optional[Dict[str, Any]]
    stage1_final_skeleton: Optional[Dict[str, Any]]
    stage1_rounds: List[FeedbackRoundRecord]
    stage2_batch_count: int
    stage2_contracts: Dict[str, Dict[str, Any]]
    stage2_rounds: List[FeedbackRoundRecord]
    io_backprop_trace: Dict[str, Any]
    initial_merged_candidate: Optional[Dict[str, Any]]
    final_merged_candidate: Optional[Dict[str, Any]]
    initial_compiled: CompiledTaskStructure
    final_compiled: CompiledTaskStructure
    revisions_performed: int
    total_usage: Dict[str, Any]
    raw_outputs: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.final_compiled.task_contract.task_id,
            "initial_status": self.initial_compiled.validation_report.status.value,
            "final_status": self.final_compiled.validation_report.status.value,
            "env_grounding_status": self.final_compiled.task_contract.env_grounding_status.value,
            "execution_status": self.final_compiled.task_contract.execution_status.value,
            "executable": self.final_compiled.is_executable(),
            "stage1_revisions": len(self.stage1_rounds),
            "stage2_batches": self.stage2_batch_count,
            "stage2_revisions": len(self.stage2_rounds),
            "revisions_performed": self.revisions_performed,
            "io_backprop_trace": copy.deepcopy(self.io_backprop_trace),
            "granularity_audit": copy.deepcopy(self.final_compiled.completeness_evidence.granularity_audit),
            "total_usage": dict(self.total_usage),
            "stage1_rounds": [r.to_dict() for r in self.stage1_rounds],
            "stage2_rounds": [r.to_dict() for r in self.stage2_rounds],
            "final_validation": self.final_compiled.validation_report.to_dict(),
        }


def compile_task_two_stage(
    client: Optional[Frozen9BClient],
    task_id: str,
    env_domain: str,
    instruction: str,
    initial_obs: str = "",
    strict_env_affordance: bool = True,
    max_total_revisions: int = 3,
    batch_size: int = 4,
    seed: int = 42,
    enable_io_backprop: bool = True,
    enable_granularity_gate: bool = False,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
    stage1_fn: Optional[Callable[[], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage1_revise_fn: Optional[Callable[[Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage2_batch_fn: Optional[Callable[[Dict[str, Any], List[str], Dict[str, List[str]], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage2_revise_fn: Optional[Callable[[Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
) -> TwoStageTaskOutcome:
    """R1 + R2-1 + R2-2 两阶段闭环编译主链路。"""
    max_total_revisions = max(0, min(3, int(max_total_revisions)))
    total_usage: Dict[str, Any] = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": 0.0}
    raw_outputs: List[str] = []

    pre_env_status, pre_conflicts = (
        audit_instruction_env_grounding(instruction, env_domain, initial_obs=initial_obs)
        if strict_env_affordance
        else (EnvGroundingStatus.UNKNOWN, [])
    )
    if pre_conflicts:
        unsup_compiled = compile_and_verify_task_candidate(
            task_id=task_id, env_domain=env_domain, instruction=instruction,
            candidate={"unsupported_capabilities": pre_conflicts, "events": [], "dependencies": [], "final_acceptance_criteria": []},
            initial_obs=initial_obs, strict_env_affordance=True, enforce_instruction_grounding=True,
            enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
        )
        return TwoStageTaskOutcome(
            stage1_initial_skeleton=None, stage1_final_skeleton=None, stage1_rounds=[],
            stage2_batch_count=0, stage2_contracts={}, stage2_rounds=[], io_backprop_trace={"triggered": False},
            initial_merged_candidate=None, final_merged_candidate=None,
            initial_compiled=unsup_compiled, final_compiled=unsup_compiled,
            revisions_performed=0, total_usage=total_usage, raw_outputs=[],
        )

    # ---- Stage 1: 生成轻量事件骨架 + 需求映射 + 严格 DAG ----
    obs_snip = f"\nInitial Environment Observation:\n{initial_obs[:1200]}\n" if initial_obs else ""
    if stage1_fn is not None:
        skel0, raw_s1, u_s1 = stage1_fn()
    else:
        assert client is not None
        s1_prompt = (
            f"Task ID: {task_id} | Environment Domain: {env_domain}\n"
            f"Task Instruction:\n{instruction}\n{obs_snip}\n"
            "Output ONLY the compact Stage-1 Skeleton JSON (requirements, skeleton_events, dependencies, parallel_groups, conditional_branches, final_acceptance_criteria)."
        )
        skel0, raw_s1, u_s1 = client.chat_json(
            system_prompt=STAGE1_SKELETON_SYSTEM_PROMPT,
            user_prompt=s1_prompt,
            max_tokens=1800,
            temperature=0.0,
            seed=seed,
        )
    total_usage = _merge_usage(total_usage, u_s1)
    raw_outputs.append(raw_s1)

    cur_skel = copy.deepcopy(skel0)
    s1_status, s1_env, s1_errs, s1_gates = verify_stage1_skeleton(
        task_id, env_domain, instruction, cur_skel,
        initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
        enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
    )
    s1_rounds: List[FeedbackRoundRecord] = []
    used_revisions = 0

    s1_budget = min(2, max_total_revisions) if max_total_revisions >= 2 else max_total_revisions
    for r_idx in range(1, s1_budget + 1):
        if s1_status in (PlanStatus.PLAN_VERIFIED, PlanStatus.UNSUPPORTED_ENVIRONMENT):
            break
        orig_snap = copy.deepcopy(cur_skel)
        failed_gates = [g for g, ok in s1_gates.items() if not ok]
        if stage1_revise_fn is not None:
            new_skel, new_raw, u_r = stage1_revise_fn(orig_snap or {}, s1_errs, r_idx)
        else:
            assert client is not None
            rev_prompt = (
                f"Task ID: {task_id} | Environment Domain: {env_domain}\n"
                f"Task Instruction:\n{instruction}\n{obs_snip}\n"
                f"Previous Stage-1 Skeleton JSON:\n{json.dumps(orig_snap or {}, ensure_ascii=False, indent=2)}\n\n"
                f"Stage-1 Counterexamples (MUST ALL BE RESOLVED):\n{json.dumps([e.to_dict() for e in s1_errs], ensure_ascii=False, indent=2)}\n\n"
                "Apply ONLY the minimal targeted edits needed to resolve all counterexamples. Output ONLY the compact revised JSON."
            )
            new_skel, new_raw, u_r = client.chat_json(
                system_prompt=STAGE1_REVISION_SYSTEM_PROMPT,
                user_prompt=rev_prompt,
                max_tokens=2000,
                temperature=0.0,
                seed=seed + r_idx * 37,
            )
        total_usage = _merge_usage(total_usage, u_r)
        raw_outputs.append(new_raw)
        used_revisions += 1
        ns, n_env, n_errs, n_gates = verify_stage1_skeleton(
            task_id, env_domain, instruction, new_skel,
            initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
            enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
        )
        s1_rounds.append(
            FeedbackRoundRecord(
                round_idx=r_idx, original_candidate=orig_snap, failed_gates=failed_gates,
                counterexamples=[e.to_dict() for e in s1_errs],
                modified_fields=compute_modified_fields(orig_snap, new_skel),
                new_candidate=copy.deepcopy(new_skel), new_raw_output=new_raw,
                new_validation_result={"status": ns.value, "gate_results": n_gates, "hard_errors": [e.to_dict() for e in n_errs]},
                usage=u_r,
            )
        )
        if new_skel is not None and (ns == PlanStatus.PLAN_VERIFIED or len(n_errs) <= len(s1_errs)):
            cur_skel = copy.deepcopy(new_skel)
            s1_status, s1_env, s1_errs, s1_gates = ns, n_env, n_errs, n_gates
        if s1_status in (PlanStatus.PLAN_VERIFIED, PlanStatus.UNSUPPORTED_ENVIRONMENT):
            break

    if not isinstance(cur_skel, dict) or not (cur_skel.get("skeleton_events") or cur_skel.get("events")) or s1_status == PlanStatus.UNSUPPORTED_ENVIRONMENT:
        comp_fail = compile_and_verify_task_candidate(
            task_id=task_id, env_domain=env_domain, instruction=instruction,
            candidate=cur_skel, initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
            enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
        )
        return TwoStageTaskOutcome(
            stage1_initial_skeleton=copy.deepcopy(skel0), stage1_final_skeleton=copy.deepcopy(cur_skel),
            stage1_rounds=s1_rounds, stage2_batch_count=0, stage2_contracts={}, stage2_rounds=[],
            io_backprop_trace={"triggered": False},
            initial_merged_candidate=copy.deepcopy(cur_skel), final_merged_candidate=copy.deepcopy(cur_skel),
            initial_compiled=comp_fail, final_compiled=comp_fail,
            revisions_performed=used_revisions, total_usage=total_usage, raw_outputs=raw_outputs,
        )

    # ---- Stage 2: 锁定 Stage 1 骨架，按拓扑顺序分批补齐十要素角色、粒度声明与 I/O 契约 ----
    skel_evs = cur_skel.get("skeleton_events") or cur_skel.get("events") or []
    all_eids = [str(ev.get("event_id") or "").strip() for ev in skel_evs if isinstance(ev, dict) and str(ev.get("event_id") or "").strip()]
    dep_edges = [
        DependencyEdge(str(d[0]).strip(), str(d[1]).strip())
        for d in (cur_skel.get("dependencies") or [])
        if isinstance(d, (list, tuple)) and len(d) >= 2
    ]
    topo_ids, _ = _kahn_topo_and_cycle_check(all_eids, dep_edges)
    ordered_eids = topo_ids + [eid for eid in all_eids if eid not in set(topo_ids)]

    contracts_by_eid: Dict[str, Dict[str, Any]] = {}
    upstream_outputs: Dict[str, List[str]] = {}
    batches = [ordered_eids[i : i + batch_size] for i in range(0, len(ordered_eids), batch_size)]

    for b_idx, batch_eids in enumerate(batches, start=1):
        if stage2_batch_fn is not None:
            b_res, b_raw, u_b = stage2_batch_fn(cur_skel, batch_eids, copy.deepcopy(upstream_outputs), b_idx)
        else:
            assert client is not None
            b_prompt = (
                f"Task ID: {task_id} | Environment Domain: {env_domain}\n"
                f"Task Instruction:\n{instruction}\n{obs_snip}\n"
                f"LOCKED Stage-1 Skeleton:\n{json.dumps(cur_skel, ensure_ascii=False, indent=2)}\n\n"
                f"Already Produced Upstream Outputs (by event_id):\n{json.dumps(upstream_outputs, ensure_ascii=False)}\n\n"
                f"Target Event Batch ({b_idx}/{len(batches)}): {batch_eids}\n"
                "Fill complete Stage-2 event_contracts ONLY for the target event_ids listed above, strictly aligned with the locked DAG."
            )
            b_res, b_raw, u_b = client.chat_json(
                system_prompt=STAGE2_ENRICH_SYSTEM_PROMPT,
                user_prompt=b_prompt,
                max_tokens=2200,
                temperature=0.0,
                seed=seed + 100 + b_idx * 19,
            )
        total_usage = _merge_usage(total_usage, u_b)
        raw_outputs.append(b_raw)
        if isinstance(b_res, dict) and isinstance(b_res.get("event_contracts"), list):
            for citem in b_res["event_contracts"]:
                if isinstance(citem, dict) and str(citem.get("event_id") or "").strip():
                    ceid = str(citem["event_id"]).strip()
                    contracts_by_eid[ceid] = citem
                    upstream_outputs[ceid] = [str(x).strip() for x in (citem.get("outputs") or []) if str(x or "").strip()]

    # ---- Deterministic Merge + 初始终审 ----
    merged0, merge_errs = merge_stage1_and_stage2(cur_skel, contracts_by_eid)
    init_compiled = compile_and_verify_task_candidate(
        task_id=task_id, env_domain=env_domain, instruction=instruction,
        candidate=merged0, initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
        enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
    )
    if merge_errs:
        init_compiled.validation_report.hard_errors.extend(merge_errs)
        init_compiled.validation_report.passed = False
        init_compiled.validation_report.status = PlanStatus.PLAN_UNVERIFIED
        init_compiled.task_contract.status = PlanStatus.PLAN_UNVERIFIED

    cur_merged = copy.deepcopy(merged0)
    cur_compiled = init_compiled
    io_backprop_trace: Dict[str, Any] = {"triggered": False, "accepted_edges": [], "rejected_cycle_edges": []}

    # ---- R2-1 确定性九步 I/O 依赖边回写闭环（零额外 LLM 消耗，仅据已证实 I/O 数据流修订 DAG！） ----
    if enable_io_backprop and isinstance(cur_merged, dict) and not cur_compiled.is_executable():
        cur_merged, cur_compiled, io_backprop_trace = apply_verified_io_edge_backpropagation(
            cur_merged,
            task_id=task_id, env_domain=env_domain, instruction=instruction,
            initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
            enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
        )
        # 同步将回写后的 DAG 与并行组写回 Stage 1 最终骨架视图，保持前后一致！
        if io_backprop_trace.get("accepted_edges"):
            cur_skel["dependencies"] = copy.deepcopy(cur_merged.get("dependencies") or [])
            cur_skel["parallel_groups"] = copy.deepcopy(cur_merged.get("parallel_groups") or [])

    # ---- 若回写后仍有其余硬门禁反例（如 T6/T10），用剩余预算做有限定点修订，且每轮修订后同样执行 R2-1 回写闭环！ ----
    s2_rounds: List[FeedbackRoundRecord] = []
    remaining_budget = max(0, max_total_revisions - used_revisions)
    for r_idx in range(1, remaining_budget + 1):
        if cur_compiled.is_executable() or cur_compiled.validation_report.status == PlanStatus.UNSUPPORTED_ENVIRONMENT:
            break
        orig_snap = copy.deepcopy(cur_merged)
        failed_gates = [g for g, ok in cur_compiled.validation_report.gate_results.items() if not ok]
        ces = list(cur_compiled.validation_report.hard_errors)
        if stage2_revise_fn is not None:
            new_merged, new_raw, u_r = stage2_revise_fn(orig_snap or {}, ces, r_idx)
        else:
            assert client is not None
            from v700_clean.core.task_planner import revise_task_candidate

            new_merged, new_raw, u_r = revise_task_candidate(
                client=client, task_id=task_id, env_domain=env_domain, instruction=instruction,
                prev_candidate=orig_snap or {}, counterexamples=ces,
                round_idx=used_revisions + 1, initial_obs=initial_obs, seed=seed + 200,
            )
        total_usage = _merge_usage(total_usage, u_r)
        raw_outputs.append(new_raw)
        used_revisions += 1
        if enable_io_backprop and isinstance(new_merged, dict):
            new_merged, new_comp, bp_tr = apply_verified_io_edge_backpropagation(
                new_merged,
                task_id=task_id, env_domain=env_domain, instruction=instruction,
                initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
                enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
            )
            if bp_tr.get("triggered"):
                io_backprop_trace = bp_tr
        else:
            new_comp = compile_and_verify_task_candidate(
                task_id=task_id, env_domain=env_domain, instruction=instruction,
                candidate=new_merged, initial_obs=initial_obs, strict_env_affordance=strict_env_affordance,
                enable_granularity_gate=enable_granularity_gate, annotated_atomic_ops=annotated_atomic_ops,
            )
        s2_rounds.append(
            FeedbackRoundRecord(
                round_idx=used_revisions, original_candidate=orig_snap, failed_gates=failed_gates,
                counterexamples=[c.to_dict() for c in ces],
                modified_fields=compute_modified_fields(orig_snap, new_merged),
                new_candidate=copy.deepcopy(new_merged), new_raw_output=new_raw,
                new_validation_result=new_comp.validation_report.to_dict(),
                usage=u_r,
            )
        )
        if new_merged is not None and (
            new_comp.is_executable()
            or len(new_comp.validation_report.hard_errors) <= len(cur_compiled.validation_report.hard_errors)
        ):
            cur_merged = copy.deepcopy(new_merged)
            cur_compiled = new_comp
        if cur_compiled.is_executable():
            break

    cur_compiled.completeness_evidence.io_backprop_trace = copy.deepcopy(io_backprop_trace)
    return TwoStageTaskOutcome(
        stage1_initial_skeleton=copy.deepcopy(skel0),
        stage1_final_skeleton=copy.deepcopy(cur_skel),
        stage1_rounds=s1_rounds,
        stage2_batch_count=len(batches),
        stage2_contracts=contracts_by_eid,
        stage2_rounds=s2_rounds,
        io_backprop_trace=io_backprop_trace,
        initial_merged_candidate=copy.deepcopy(merged0),
        final_merged_candidate=copy.deepcopy(cur_merged),
        initial_compiled=init_compiled,
        final_compiled=cur_compiled,
        revisions_performed=used_revisions,
        total_usage=total_usage,
        raw_outputs=raw_outputs,
    )
