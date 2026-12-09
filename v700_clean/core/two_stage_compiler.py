"""Phase 2A-R (R1 + R3): 两阶段复杂长程任务结构编译器（Stage 1 骨架+DAG -> Stage 2 分批契约 -> 确定性合并验证）。

核心设计目的（解决 Phase 2A 暴露的长任务截断 `6104387_2` 与图修订振荡 `CT25`/`CT28`）：
1. **Stage 1（轻量骨架 + 需求可追溯 `R_i` + 严格无环 DAG）**：
   - 仅输出轻量 JSON（`unsupported_capabilities`, `requirements`, `skeleton_events`, `dependencies`, `parallel_groups`, `conditional_branches`, `final_acceptance_criteria`），典型体积 500–900 tokens，彻底杜绝超长输出截断；
   - 先验核查环境事实冲突（`UNSUPPORTED_ENVIRONMENT`），若命中环境不支持能力（如 AW `calendar`/`bank`、SW `litmus paper`），立即中止且绝不借目标替换签发 `PLAN_VERIFIED`；
   - 在轻量骨架上执行确定性图结构门禁与最多 3 轮定点修订（零自环、零循环、并行无冲突、需求零遗漏）；
2. **Stage 2（锁定骨架的分批事件契约补全，每批 <= 4 个事件）**：
   - 严格锁定 Stage 1 已验证的 `event_id` 集合与 `dependencies` 边集；
   - 逐批为事件补齐十要素语义角色（`semantic_roles`）、`inputs`、`outputs`、`precondition`、`postcondition`、`intermediate_state`、`constraints`、`exclusions`；
3. **确定性合并器与终审门禁（`merge_stage1_and_stage2` + `T1–T9`）**：
   - 硬校验 Stage 1 与 Stage 2 的 `event_id` 一一双射（零事件遗漏、零依赖边丢失）；
   - 运行完整 9 项确定性硬门禁（`T1–T9`，含 Bug R1 合法零边 DAG、Bug R2 终局验收零兜底、R3 `R_i -> E_j` 与零静默目标替换）；
   - 仅在 Stage 2 契约存在 I/O 或终局验收缺口时做有限定点修订（总修订预算仍受限于 `<= 3` 轮），完整保存两阶段每轮审计轨迹。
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


# ==============================================================================
# 1. Stage 1 与 Stage 2 专用精简提示词（同构冻结 9B，严禁测试集硬编码）
# ==============================================================================

STAGE1_SKELETON_SYSTEM_PROMPT = """You are Stage 1 (Task Skeleton & DAG Planner) of a two-stage Task Structure Compiler.
Output ONLY a compact skeleton JSON object (do NOT fill full I/O contracts or preconditions yet!) with EXACTLY these keys:
{
  "unsupported_capabilities": [],
  "requirements": [
    {"req_id": "R1", "clause": "<concise clause from instruction>", "required_action": "<canonical verb>", "required_object": "<target>", "critical": true}
  ],
  "skeleton_events": [
    {"event_id": "E1", "title": "<short snake_case title>", "predicate": "<canonical verb>", "object": "<natural lowercase target>", "tool": "default_in_env", "destination": "default_in_env", "critical": true, "covers_req_ids": ["R1"]}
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
2. ZERO CRITICAL EVENT OMISSION (`R_i -> E_j`):
   - First extract EVERY distinct required action/verification/final-commit clause from the instruction into `requirements` (R1..Rm).
   - Emit an explicit `skeleton_events` node (E1..Ek) covering EVERY critical requirement (NEVER skip `measure`, `focus_on`, `complete`, `verify`, `deactivate`, `disable`, `export`, `refund`, `open`, `water`, `plant`, `mix`, `redact`, `rotate`, `quarantine`, `replay`, `promote`).
   - Keep a single quantified action on homogeneous items (e.g. "collect two seeds", "water both pots") as ONE event; emit separate events for distinct items/targets/branches or parallel tasks (e.g. "find blue paint and yellow paint", "run unit tests in both Python environments in parallel").
3. STRICT ACYCLIC DAG & PARALLEL INDEPENDENCE:
   - `dependencies` MUST be a strict DAG: NEVER create self-loops `["E1", "E1"]`, NEVER create cycles, only use declared event_ids.
   - If two events are genuinely independent (e.g. two independent queries or two parallel sensors/tests), DO NOT put a dependency edge between them! Zero-edge DAG `dependencies: []` is completely valid when all events are mutually independent.
   - Put >=2 mutually independent events into `parallel_groups` ONLY when there is NO directed path between them in `dependencies`. Never output `[[]]` or single-element sublists.
4. CONDITIONAL BRANCHES, CANONICAL PREDICATES & FINAL CRITERIA:
   - Use standard canonical verb lemmas: pick_up, retrieve, locate, move, plant, water, open, wait, focus_on, connect, inspect, examine, measure, pour, activate, deactivate, mix, teleport, calculate, filter, remove, verify, login, list, search, query, shift, disable, refund, follow, create, add, export, pay, reply, cancel, message, request, complete, clone, test, publish, snapshot, apply, deploy, read, redact, quarantine, load, migrate, clean, notify, merge, download, decrypt, split, copy, replay, commit, rotate, archive, plan, promote.
   - Whenever the instruction contains conditional logic (if/else/otherwise/unless/only if/quarantine invalid vs load valid), populate `conditional_branches`.
   - Every item in `final_acceptance_criteria` must directly correspond to explicit action(s) present in `skeleton_events`.

Output ONLY the single compact JSON object. No markdown fences or prose."""


STAGE1_REVISION_SYSTEM_PROMPT = """You are fixing specific deterministic Stage-1 DAG / requirement counterexamples in a compact Task Skeleton JSON.
Strict Rule: Fix ONLY the flagged graph/requirement defects (e.g. remove self-loops/cycles, fix parallel_groups vs dependencies contradiction, add missing critical event, or fix unsupported affordance). Keep all valid events and edges intact.
Output ONLY the updated compact JSON object."""


STAGE2_ENRICH_SYSTEM_PROMPT = """You are Stage 2 (Per-Event Contract Enricher) of a two-stage Task Structure Compiler.
Given a LOCKED Stage-1 Task Skeleton (event_ids and DAG dependencies are FIXED and MUST NOT be changed!) and a target batch of event_ids, output ONLY a JSON object with key `"event_contracts"` containing one entry per event_id in the batch:
{
  "event_contracts": [
    {
      "event_id": "E1",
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
      "inputs": ["<non-empty list: initial env artifact OR exact output artifact name produced by an upstream dependency event>"],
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
2. NEVER emit empty `inputs` (initial events with no upstream dependencies MUST list starting context like `["env"]`, `["start_room"]`, `["supervisor_account"]`, etc.) and NEVER emit empty `outputs`.
3. I/O ALIGNMENT WITH LOCKED DAG:
   - If `[E_u, E_v]` is in `dependencies`, `E_v.inputs` SHOULD consume an output artifact produced by `E_u` (from `upstream_outputs`).
   - NEVER consume an artifact produced by an event that is NOT an ancestor of this event in `dependencies`!
   - Use UNIQUE snake_case output artifact names across different events so producers are unambiguous.
4. Make `postcondition` and `intermediate_state` explicitly state the achieved result so every final acceptance criterion is clearly evidenced.

Output ONLY the JSON object. No markdown fences or prose."""


# ==============================================================================
# 2. Stage 1 确定性骨架验证器与 Stage 1+2 确定性合并器
# ==============================================================================

def verify_stage1_skeleton(
    task_id: str,
    env_domain: str,
    instruction: str,
    skeleton: Optional[Dict[str, Any]],
    initial_obs: str = "",
    strict_env_affordance: bool = True,
) -> Tuple[PlanStatus, EnvGroundingStatus, List[ValidationCounterexample], Dict[str, bool]]:
    """对 Stage 1 轻量骨架运行快速确定性门禁（DAG 无环、并行无冲突、需求覆盖、环境冲突拦截）。"""
    errors: List[ValidationCounterexample] = []
    gates: Dict[str, bool] = {
        "S1_skeleton_schema": True,
        "S1_dag_acyclic": True,
        "S1_parallel_valid": True,
        "S1_branches_valid": True,
        "S1_requirements_covered": True,
        "S1_env_grounded": True,
    }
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

    # Parallel group 独立性校验（解决 CT25 振荡）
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
                            f"If {u} and {v} run concurrently (like two independent sensors/fetches/tests), DELETE the edge between {u} and {v} in `dependencies`. Otherwise remove one from parallel_groups and delete the sublist if <2 remain.",
                        )
                    )
                    break

    # Conditional branch 校验
    raw_cb = skeleton.get("conditional_branches") or []
    cond_hit = _COND_TRIGGER_RE.search(instruction) or _SPLIT_BRANCH_RE.search(instruction)
    if cond_hit and not (isinstance(raw_cb, list) and any(isinstance(b, dict) and str(b.get("condition") or "").strip() for b in raw_cb)):
        gates["S1_branches_valid"] = False
        errors.append(ValidationCounterexample("S1_branches_valid", "conditional_branches", f"Conditional cue '{cond_hit.group(0)}' present but conditional_branches is empty.", cond_hit.group(0), "Add explicit {condition, true_event, false_event, branch_event_ids}."))

    # Final criteria 非空校验
    fcs = [str(x).strip() for x in (skeleton.get("final_acceptance_criteria") or []) if str(x or "").strip()]
    if not fcs:
        gates["S1_requirements_covered"] = False
        errors.append(ValidationCounterexample("S1_requirements_covered", "final_acceptance_criteria", "Missing final_acceptance_criteria.", "", "List explicit end-to-end acceptance criteria matching skeleton_events."))

    # SW / AW 环境可操作性预检（例如 `activate bee hive` 直接在 Stage 1 就拦截！）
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

    # 关键指令动作快速漏检拦截（确保像 use-thermometer-141 漏掉 measure 在 Stage 1 立即发现并补齐！）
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
    for idx, sev in enumerate(skel_evs):
        eid = str(sev.get("event_id") or "").strip()
        c = contracts_by_eid.get(eid) or {}
        # Stage 1 锁定 event_id / predicate / critical / covers_req_ids；Stage 2 补齐十要素角色与 I/O 契约
        sroles = c.get("semantic_roles") if isinstance(c.get("semantic_roles"), dict) else {}
        merged_events.append({
            "event_id": eid,
            "title": str(sev.get("title") or f"{sev.get('predicate','')}_{sev.get('object','')}").strip(),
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

    # 构建 clause_to_event_map 来自 requirements + covers_req_ids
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
# 3. 两阶段端到端编译与有限反例修订主入口（R1）
# ==============================================================================

@dataclass
class TwoStageTaskOutcome:
    stage1_initial_skeleton: Optional[Dict[str, Any]]
    stage1_final_skeleton: Optional[Dict[str, Any]]
    stage1_rounds: List[FeedbackRoundRecord]
    stage2_batch_count: int
    stage2_contracts: Dict[str, Dict[str, Any]]
    stage2_rounds: List[FeedbackRoundRecord]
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
    stage1_fn: Optional[Callable[[], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage1_revise_fn: Optional[Callable[[Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage2_batch_fn: Optional[Callable[[Dict[str, Any], List[str], Dict[str, List[str]], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
    stage2_revise_fn: Optional[Callable[[Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]] = None,
) -> TwoStageTaskOutcome:
    """R1 两阶段编译主链路（Stage 1 轻量骨架+DAG -> Stage 2 分批契约 -> 确定性合并 + T1–T9 终审）。"""
    max_total_revisions = max(0, min(3, int(max_total_revisions)))
    total_usage: Dict[str, Any] = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": 0.0}
    raw_outputs: List[str] = []

    # ---- Step 0 (R3): 先验检查环境事实冲突！若已确认 UNSUPPORTED_ENVIRONMENT，直接诚实拒止（零静默目标替换！） ----
    pre_env_status, pre_conflicts = (
        audit_instruction_env_grounding(instruction, env_domain, initial_obs=initial_obs)
        if strict_env_affordance
        else (EnvGroundingStatus.UNKNOWN, [])
    )
    if pre_conflicts:
        unsup_compiled = compile_and_verify_task_candidate(
            task_id=task_id,
            env_domain=env_domain,
            instruction=instruction,
            candidate={"unsupported_capabilities": pre_conflicts, "events": [], "dependencies": [], "final_acceptance_criteria": []},
            initial_obs=initial_obs,
            strict_env_affordance=True,
            enforce_instruction_grounding=True,
        )
        return TwoStageTaskOutcome(
            stage1_initial_skeleton=None,
            stage1_final_skeleton=None,
            stage1_rounds=[],
            stage2_batch_count=0,
            stage2_contracts={},
            stage2_rounds=[],
            initial_merged_candidate=None,
            final_merged_candidate=None,
            initial_compiled=unsup_compiled,
            final_compiled=unsup_compiled,
            revisions_performed=0,
            total_usage=total_usage,
            raw_outputs=[],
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
            max_tokens=1600,
            temperature=0.0,
            seed=seed,
        )
    total_usage = _merge_usage(total_usage, u_s1)
    raw_outputs.append(raw_s1)

    cur_skel = copy.deepcopy(skel0)
    s1_status, s1_env, s1_errs, s1_gates = verify_stage1_skeleton(
        task_id, env_domain, instruction, cur_skel, initial_obs=initial_obs, strict_env_affordance=strict_env_affordance
    )
    s1_rounds: List[FeedbackRoundRecord] = []
    used_revisions = 0

    # Stage 1 轻量骨架有限修订（最多分配 min(2, max_total_revisions) 轮，保留 >=1 轮给 Stage 2 终审！）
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
                max_tokens=1800,
                temperature=0.0,
                seed=seed + r_idx * 37,
            )
        total_usage = _merge_usage(total_usage, u_r)
        raw_outputs.append(new_raw)
        used_revisions += 1
        ns, n_env, n_errs, n_gates = verify_stage1_skeleton(
            task_id, env_domain, instruction, new_skel, initial_obs=initial_obs, strict_env_affordance=strict_env_affordance
        )
        s1_rounds.append(
            FeedbackRoundRecord(
                round_idx=r_idx,
                original_candidate=orig_snap,
                failed_gates=failed_gates,
                counterexamples=[e.to_dict() for e in s1_errs],
                modified_fields=compute_modified_fields(orig_snap, new_skel),
                new_candidate=copy.deepcopy(new_skel),
                new_raw_output=new_raw,
                new_validation_result={"status": ns.value, "gate_results": n_gates, "hard_errors": [e.to_dict() for e in n_errs]},
                usage=u_r,
            )
        )
        if new_skel is not None and (ns == PlanStatus.PLAN_VERIFIED or len(n_errs) <= len(s1_errs)):
            cur_skel = copy.deepcopy(new_skel)
            s1_status, s1_env, s1_errs, s1_gates = ns, n_env, n_errs, n_gates
        if s1_status in (PlanStatus.PLAN_VERIFIED, PlanStatus.UNSUPPORTED_ENVIRONMENT):
            break

    # 若 Stage 1 骨架解析失败或命中 UNSUPPORTED_ENVIRONMENT，直接编译返回
    if not isinstance(cur_skel, dict) or not (cur_skel.get("skeleton_events") or cur_skel.get("events")) or s1_status == PlanStatus.UNSUPPORTED_ENVIRONMENT:
        comp_fail = compile_and_verify_task_candidate(
            task_id=task_id,
            env_domain=env_domain,
            instruction=instruction,
            candidate=cur_skel,
            initial_obs=initial_obs,
            strict_env_affordance=strict_env_affordance,
        )
        return TwoStageTaskOutcome(
            stage1_initial_skeleton=copy.deepcopy(skel0),
            stage1_final_skeleton=copy.deepcopy(cur_skel),
            stage1_rounds=s1_rounds,
            stage2_batch_count=0,
            stage2_contracts={},
            stage2_rounds=[],
            initial_merged_candidate=copy.deepcopy(cur_skel),
            final_merged_candidate=copy.deepcopy(cur_skel),
            initial_compiled=comp_fail,
            final_compiled=comp_fail,
            revisions_performed=used_revisions,
            total_usage=total_usage,
            raw_outputs=raw_outputs,
        )

    # ---- Stage 2: 锁定 Stage 1 骨架，按拓扑顺序分批（每批 <= batch_size 个事件）补齐十要素角色与 I/O 契约 ----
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
                "Fill complete Stage-2 event_contracts ONLY for the target event_ids listed above, strictly aligned with the locked DAG dependencies."
            )
            b_res, b_raw, u_b = client.chat_json(
                system_prompt=STAGE2_ENRICH_SYSTEM_PROMPT,
                user_prompt=b_prompt,
                max_tokens=2000,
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

    # ---- Deterministic Merge + 完整 T1–T9 硬门禁验证 ----
    merged0, merge_errs = merge_stage1_and_stage2(cur_skel, contracts_by_eid)
    init_compiled = compile_and_verify_task_candidate(
        task_id=task_id,
        env_domain=env_domain,
        instruction=instruction,
        candidate=merged0,
        initial_obs=initial_obs,
        strict_env_affordance=strict_env_affordance,
    )
    if merge_errs:
        init_compiled.validation_report.hard_errors.extend(merge_errs)
        init_compiled.validation_report.passed = False
        init_compiled.validation_report.status = PlanStatus.PLAN_UNVERIFIED
        init_compiled.task_contract.status = PlanStatus.PLAN_UNVERIFIED

    cur_merged = copy.deepcopy(merged0)
    cur_compiled = init_compiled
    s2_rounds: List[FeedbackRoundRecord] = []

    # 剩余修订预算用于 Stage 2 合并终审定点修复（确保总修订数 <= max_total_revisions）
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
                client=client,
                task_id=task_id,
                env_domain=env_domain,
                instruction=instruction,
                prev_candidate=orig_snap or {},
                counterexamples=ces,
                round_idx=used_revisions + 1,
                initial_obs=initial_obs,
                seed=seed + 200,
            )
        total_usage = _merge_usage(total_usage, u_r)
        raw_outputs.append(new_raw)
        used_revisions += 1
        new_comp = compile_and_verify_task_candidate(
            task_id=task_id,
            env_domain=env_domain,
            instruction=instruction,
            candidate=new_merged,
            initial_obs=initial_obs,
            strict_env_affordance=strict_env_affordance,
        )
        s2_rounds.append(
            FeedbackRoundRecord(
                round_idx=used_revisions,
                original_candidate=orig_snap,
                failed_gates=failed_gates,
                counterexamples=[c.to_dict() for c in ces],
                modified_fields=compute_modified_fields(orig_snap, new_merged),
                new_candidate=copy.deepcopy(new_merged),
                new_raw_output=new_raw,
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

    return TwoStageTaskOutcome(
        stage1_initial_skeleton=copy.deepcopy(skel0),
        stage1_final_skeleton=copy.deepcopy(cur_skel),
        stage1_rounds=s1_rounds,
        stage2_batch_count=len(batches),
        stage2_contracts=contracts_by_eid,
        stage2_rounds=s2_rounds,
        initial_merged_candidate=copy.deepcopy(merged0),
        final_merged_candidate=copy.deepcopy(cur_merged),
        initial_compiled=init_compiled,
        final_compiled=cur_compiled,
        revisions_performed=used_revisions,
        total_usage=total_usage,
        raw_outputs=raw_outputs,
    )
