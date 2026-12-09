"""Phase 2A-R2 (R2-4 / E7): 真实环境计划引导闭环执行器与 10 类失败归因模块。

严格遵循科研负责人 Phase 2A-R2 授权边界：
1. **严格执行前门禁（Module D）**：未通过全部门禁（`not compiled_plan.is_executable()`）的计划严禁送入模拟器执行，
   必须立即返回 `BLOCKED_UNVERIFIED` 且 `env_steps_executed == 0`；
2. **三态严格分离**：
   - `PLAN_VERIFIED` / `PLAN_UNVERIFIED` / `UNSUPPORTED_ENVIRONMENT`
   - `ENVIRONMENT_GROUNDED` / `UNSUPPORTED_ENVIRONMENT` / `UNKNOWN`
   - `TASK_EXECUTION_SUCCESS`（仅当原生模拟器返回 `won == True`） / `TASK_EXECUTION_FAILED` / `BLOCKED_UNVERIFIED`
   严禁将前两项等同于第三项；
3. **逐事件闭环观测与后置条件检查**：
   - 逐事件保存实际动作、脱敏后环境观察、输入输出状态、状态转移判定、后置条件核验、失败位置以及是否触发回退或局部重规划；
4. **同构模型与零技能晋升原则**：
   - 仅使用同构冻结 9B 模型（`Frozen9BClient`），零外部教师模型；
   - 严禁将任何临时执行记录晋升为正式 L0/L1/L2 或复合技能（`formal_skill_promoted = False`）；
5. **敏感凭据全程脱敏**：所有落盘日志与步骤轨迹均通过 `redact_secrets` / `sanitize_record` 脱敏。
"""
from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.security import redact_secrets, sanitize_record
from v700_clean.core.task_compiler import (
    CompiledTaskStructure,
    EnvGroundingStatus,
    ExecutionStatus,
    PlanStatus,
    TaskEventNode,
)
from v700_clean.envs.base import BaseEnvAdapter


# ------------------------------------------------------------------------------
# 1. 10 类失败归因标准枚举（对应 Phase 2A-R2 第五章）
# ------------------------------------------------------------------------------

FAILURE_CATEGORIES_10: Dict[int, str] = {
    1: "1_event_semantic_understanding_failure",
    2: "2_necessary_event_omission",
    3: "3_event_granularity_too_coarse",
    4: "4_event_granularity_too_fine",
    5: "5_io_contract_error",
    6: "6_dependency_error",
    7: "7_env_operation_unreachable",
    8: "8_final_acceptance_criteria_error",
    9: "9_execution_strategy_failure",
    10: "10_env_state_change_or_initial_assumption_error",
}

_READONLY_QUERY_PREDICATES = frozenset({
    "locate", "inspect", "examine", "read", "list", "search", "retrieve",
    "query", "fetch", "measure", "verify", "check", "compute", "calculate",
    "compare", "filter", "aggregate", "identify", "find", "login", "authenticate",
})


# ------------------------------------------------------------------------------
# 2. 逐步骤与逐事件执行数据结构
# ------------------------------------------------------------------------------

@dataclass
class StepTraceRecord:
    global_step: int
    event_id: str
    thought_preview: str
    action: str
    observation: str
    is_error_obs: bool
    is_doc_or_noop: bool
    state_changed: bool
    guard_warning: str
    score_after: float
    done_after: bool
    won_after: bool
    subtask_done_claimed: bool
    wall_sec: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "global_step": self.global_step,
            "event_id": self.event_id,
            "thought_preview": self.thought_preview,
            "action": self.action,
            "observation": self.observation,
            "is_error_obs": self.is_error_obs,
            "is_doc_or_noop": self.is_doc_or_noop,
            "state_changed": self.state_changed,
            "guard_warning": self.guard_warning,
            "score_after": self.score_after,
            "done_after": self.done_after,
            "won_after": self.won_after,
            "subtask_done_claimed": self.subtask_done_claimed,
            "wall_sec": round(self.wall_sec, 3),
        }


@dataclass
class EventExecutionRecord:
    event_id: str
    title: str
    predicate: str
    expected_inputs: List[str]
    expected_outputs: List[str]
    precondition: str
    postcondition: str
    status: str  # "completed" | "failed" | "skipped_env_done" | "not_started"
    steps: List[StepTraceRecord] = field(default_factory=list)
    state_transition_observed: bool = False
    postcondition_verified: bool = False
    postcondition_evidence: str = ""
    produced_outputs_observed: List[str] = field(default_factory=list)
    replan_triggered: bool = False
    replan_reason: str = ""
    replan_recovered: bool = False
    failure_note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "predicate": self.predicate,
            "expected_inputs": list(self.expected_inputs),
            "expected_outputs": list(self.expected_outputs),
            "precondition": self.precondition,
            "postcondition": self.postcondition,
            "status": self.status,
            "step_count": len(self.steps),
            "steps": [s.to_dict() for s in self.steps],
            "state_transition_observed": self.state_transition_observed,
            "postcondition_verified": self.postcondition_verified,
            "postcondition_evidence": self.postcondition_evidence,
            "produced_outputs_observed": list(self.produced_outputs_observed),
            "replan_triggered": self.replan_triggered,
            "replan_reason": self.replan_reason,
            "replan_recovered": self.replan_recovered,
            "failure_note": self.failure_note,
        }


@dataclass
class TaskExecutionResult:
    task_id: str
    env_domain: str
    instruction: str
    plan_status: str
    env_grounding_status: str
    execution_status: str
    won: bool
    native_score: float
    best_score: float
    env_steps_executed: int
    max_steps: int
    terminated_with_penalty: bool
    replan_count: int
    failure_location: str
    failure_category_id: Optional[int]
    failure_category_name: str
    failure_diagnosis: str
    event_order: List[str]
    event_records: List[EventExecutionRecord] = field(default_factory=list)
    llm_usage: Dict[str, Any] = field(default_factory=dict)
    wall_sec: float = 0.0
    formal_skill_promoted: bool = False  # Phase 2A-R2 硬约束：永不为 True
    isolated_record_only: bool = True

    def to_dict(self) -> Dict[str, Any]:
        raw = {
            "task_id": self.task_id,
            "env_domain": self.env_domain,
            "instruction": self.instruction,
            "plan_status": self.plan_status,
            "env_grounding_status": self.env_grounding_status,
            "execution_status": self.execution_status,
            "won": self.won,
            "native_score": self.native_score,
            "best_score": self.best_score,
            "env_steps_executed": self.env_steps_executed,
            "max_steps": self.max_steps,
            "terminated_with_penalty": self.terminated_with_penalty,
            "replan_count": self.replan_count,
            "failure_location": self.failure_location,
            "failure_category_id": self.failure_category_id,
            "failure_category_name": self.failure_category_name,
            "failure_diagnosis": self.failure_diagnosis,
            "event_order": list(self.event_order),
            "event_records": [r.to_dict() for r in self.event_records],
            "llm_usage": dict(self.llm_usage),
            "wall_sec": round(self.wall_sec, 3),
            "formal_skill_promoted": False,
            "isolated_record_only": True,
        }
        clean, _ = sanitize_record(raw, redact_email_pii=False)
        return clean


# ------------------------------------------------------------------------------
# 3. 拓扑排序与任务流看板构造
# ------------------------------------------------------------------------------

def topological_event_order(plan: CompiledTaskStructure) -> List[TaskEventNode]:
    """按依赖 DAG 与原始声明顺序做稳定 Kahn 拓扑排序。"""
    nodes = list(plan.event_list)
    node_map = {e.event_id: e for e in nodes}
    order_idx = {e.event_id: i for i, e in enumerate(nodes)}
    indeg: Dict[str, int] = {e.event_id: 0 for e in nodes}
    adj: Dict[str, List[str]] = {e.event_id: [] for e in nodes}

    for dep in plan.dependencies:
        if dep.src_event_id in node_map and dep.dst_event_id in node_map and dep.src_event_id != dep.dst_event_id:
            if dep.dst_event_id not in adj[dep.src_event_id]:
                adj[dep.src_event_id].append(dep.dst_event_id)
                indeg[dep.dst_event_id] += 1

    ready = sorted([eid for eid, d in indeg.items() if d == 0], key=lambda x: order_idx[x])
    q = deque(ready)
    ordered: List[TaskEventNode] = []
    seen = set()
    while q:
        u = q.popleft()
        if u in seen:
            continue
        seen.add(u)
        ordered.append(node_map[u])
        next_ready: List[str] = []
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                next_ready.append(v)
        for v in sorted(next_ready, key=lambda x: order_idx[x]):
            q.append(v)

    for e in nodes:
        if e.event_id not in seen:
            ordered.append(e)
    return ordered


def render_task_flow_board(
    ordered_events: Sequence[TaskEventNode],
    active_idx: int,
    completed_ids: Sequence[str],
    failed_ids: Sequence[str],
    produced_outputs: Sequence[str],
    final_criteria: Sequence[str],
) -> str:
    """构造结构化任务流执行看板（向同构 9B 呈现当前事件契约与全局进度）。"""
    comp_set = set(completed_ids)
    fail_set = set(failed_ids)
    lines: List[str] = ["[TASK FLOW BOARD]"]
    for idx, ev in enumerate(ordered_events):
        if ev.event_id in comp_set:
            tag = "[DONE]"
        elif ev.event_id in fail_set:
            tag = "[FAILED_RETRY]"
        elif idx == active_idx:
            tag = "[ACTIVE]"
        else:
            tag = "[PENDING]"
        pred = ev.frame.slot3_predicate.canonical_value
        obj = ev.frame.slot5_object.canonical_value
        ins = ", ".join(ev.io_contract.inputs) if ev.io_contract.inputs else "none"
        outs = ", ".join(ev.io_contract.outputs) if ev.io_contract.outputs else "none"
        lines.append(
            f"  {tag} {ev.event_id}: {ev.title} (predicate={pred}, object={obj}) "
            f"| in=[{ins}] -> out=[{outs}]"
        )
        if idx == active_idx:
            lines.append(f"      Precondition: {ev.precondition}")
            lines.append(f"      Postcondition: {ev.postcondition}")
            lines.append(f"      IntermediateState: {ev.intermediate_state}")
    if produced_outputs:
        lines.append(f"  Available outputs so far: {', '.join(produced_outputs)}")
    if final_criteria:
        lines.append("  Final Acceptance Criteria:")
        for fc in final_criteria[:5]:
            lines.append(f"    - {fc}")
    return "\n".join(lines)


# ------------------------------------------------------------------------------
# 4. 10 类失败归因分类器（同时支持编译期失败与执行期失败）
# ------------------------------------------------------------------------------

def classify_failure_10cat(
    plan: CompiledTaskStructure,
    exec_result: Optional[TaskExecutionResult] = None,
    has_semantic_role_error: bool = False,
) -> Tuple[int, str, str]:
    """严格将任意失败归入 Phase 2A-R2 规定的 10 个标准类别之一。"""
    vr = plan.validation_report
    gates = vr.gate_results or {}
    err_gates = {e.gate_id for e in (vr.hard_errors or [])}
    err_msgs = " | ".join(e.message for e in (vr.hard_errors or []))

    # 1. 编译期 / 环境接地阻断（严格对齐 T1–T10 真实 Gate ID）
    if plan.task_contract.env_grounding_status == EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT or (
        "T7_env_affordance_grounded" in err_gates or "T9_no_unverified_goal_substitution" in err_gates
    ):
        return (7, FAILURE_CATEGORIES_10[7], f"环境操作或应用不可达/存在事实冲突: {err_msgs[:240]}")

    if "T10_event_granularity_verified" in err_gates or (gates.get("T10_event_granularity_verified") is False):
        ga = plan.completeness_evidence.granularity_audit or {}
        if int(ga.get("UnexpandedRequiredCompositeCount") or 0) > 0:
            return (3, FAILURE_CATEGORIES_10[3], f"必要复合事件未按原子操作展开: {err_msgs[:240]}")
        if int(ga.get("UnsupportedExtraEventCount") or 0) > 0:
            return (4, FAILURE_CATEGORIES_10[4], f"存在无依据额外细粒度/副作用事件: {err_msgs[:240]}")
        return (3, FAILURE_CATEGORIES_10[3], f"事件粒度校验未通过: {err_msgs[:240]}")

    if "T6_completeness_and_final_goal" in err_gates or (gates.get("T6_completeness_and_final_goal") is False):
        # 精准区分：终局验收条件缺乏支撑（类别 8） vs 必要事件遗漏（类别 2）
        t6_errs = [e for e in (vr.hard_errors or []) if e.gate_id == "T6_completeness_and_final_goal"]
        if t6_errs and all("final_acceptance_criteria" in (e.field_path or "") for e in t6_errs):
            return (8, FAILURE_CATEGORIES_10[8], f"终局验收条件缺乏明确事件证据支撑: {err_msgs[:240]}")
        return (2, FAILURE_CATEGORIES_10[2], f"必要任务事件遗漏或终局覆盖不足: {err_msgs[:240]}")

    if "T2_dag_acyclic" in err_gates or "T3_parallel_groups_valid" in err_gates or "T4_conditional_branches_valid" in err_gates:
        return (6, FAILURE_CATEGORIES_10[6], f"依赖 DAG、并行组或条件分支结构错误: {err_msgs[:240]}")

    if "T5_io_contracts_complete" in err_gates or (gates.get("T5_io_contracts_complete") is False):
        t5_errs = [e for e in (vr.hard_errors or []) if e.gate_id == "T5_io_contracts_complete"]
        if t5_errs and all("dependencies" in (e.field_path or "") or "missing" in (e.message or "").lower() for e in t5_errs):
            return (6, FAILURE_CATEGORIES_10[6], f"基于 I/O 契约的数据依赖边缺失: {err_msgs[:240]}")
        return (5, FAILURE_CATEGORIES_10[5], f"事件输入输出契约不完整或缺失前后置条件: {err_msgs[:240]}")

    if has_semantic_role_error or (not vr.passed):
        return (1, FAILURE_CATEGORIES_10[1], f"事件语义或结构解析未通过: {err_msgs[:240]}")

    # 2. 执行期失败分析（计划已通过全部门禁，但在真实模拟器中未达 native won）
    if exec_result is not None and not exec_result.won:
        all_steps = [s for er in exec_result.event_records for s in er.steps]
        obs_blob = " ".join(s.observation.lower() for s in all_steps)
        if exec_result.terminated_with_penalty:
            return (
                9,
                FAILURE_CATEGORIES_10[9],
                "执行策略错误：在 ScienceWorld 中对错误对象执行了 focus on 触发立即负分终止。",
            )
        # 检查是否是环境状态假设错误 / 物理或API环境不可达
        env_assumption_markers = (
            "no such", "doesn't appear to be", "not clear how to get there",
            "cannot be connected", "is not something that can be", "can't be moved",
            "status code: 404", "no account", "does not exist",
        )
        err_steps = [s for s in all_steps if s.is_error_obs]
        if err_steps and any(m in obs_blob for m in env_assumption_markers) and len(err_steps) >= max(3, len(all_steps) // 3):
            return (
                10,
                FAILURE_CATEGORIES_10[10],
                f"环境状态或初始假设偏差导致反复报错（错误步 {len(err_steps)}/{len(all_steps)}，失败位置 {exec_result.failure_location}）。",
            )
        # 检查是否由于步数预算耗尽且已经完成部分进度（如植物生长周期、多步分页）
        if exec_result.env_steps_executed >= exec_result.max_steps and exec_result.best_score > 0:
            if exec_result.env_domain == "scienceworld" and "grow-fruit" in exec_result.task_id:
                return (
                    10,
                    FAILURE_CATEGORIES_10[10],
                    f"环境动态状态演进周期较长（最高得分 {exec_result.best_score:.1f}），在 {exec_result.max_steps} 步预算内未完成全部生长/结果转移。",
                )
            return (
                9,
                FAILURE_CATEGORIES_10[9],
                f"执行策略探索效率不足：达到 {exec_result.max_steps} 步上限仍未通过全部环境验收（得分 {exec_result.native_score:.1f}，最高 {exec_result.best_score:.1f}，失败位置 {exec_result.failure_location}）。",
            )
        return (
            9,
            FAILURE_CATEGORIES_10[9],
            f"执行策略未满足原生终止验收（得分 {exec_result.native_score:.1f}，共 {exec_result.env_steps_executed} 步，失败位置 {exec_result.failure_location}）。",
        )

    return (9, FAILURE_CATEGORIES_10[9], "未归类执行失败")


# ------------------------------------------------------------------------------
# 5. 非终局阶段安全护栏与后置条件核验
# ------------------------------------------------------------------------------

def _guard_action_for_event(
    adapter: BaseEnvAdapter,
    ev: TaskEventNode,
    is_final_event: bool,
    action: str,
) -> Tuple[str, str]:
    """统一应用环境级非终局安全护栏（AppWorld AST 拦截 complete_task；SW 拦截非 focus 阶段误发 focus on）。"""
    if not is_final_event:
        safe_act, warn = adapter.guard_non_final_stage_action(action)
        if warn:
            return safe_act, warn
        # ScienceWorld 额外协议护栏：若当前事件不是 focus_on 且非终局，阻止误发 `focus on` 触发负分终止
        if adapter.env_domain_name == "scienceworld":
            pred = (ev.frame.slot3_predicate.canonical_value or "").lower()
            title_low = (ev.title or "").lower()
            if pred != "focus_on" and "focus" not in title_low:
                if re.match(r"^\s*focus\s+on\b", safe_act, re.I):
                    return (
                        "look around",
                        "[SW_STAGE_GUARD] Blocked premature `focus on` in non-focus event to prevent negative-penalty termination; replaced with `look around`.",
                    )
    return action, ""


def _evaluate_event_postcondition(
    ev: TaskEventNode,
    event_steps: Sequence[StepTraceRecord],
    env_domain: str,
    won: bool,
    done: bool,
) -> Tuple[bool, str]:
    """确定性核验事件后置条件是否获得真实环境观察证据支撑（不盲信模型口头宣称）。"""
    if won:
        return True, "Native simulator reported task won (score=100.0)."
    if not event_steps:
        return False, "No actions executed for this event."

    pred = (ev.frame.slot3_predicate.canonical_value or "").lower()
    valid_non_err = [s for s in event_steps if not s.is_error_obs]
    state_changed_steps = [s for s in event_steps if s.state_changed]

    # 只读查询 / 认证 / 计算类事件：至少需要 1 步非报错且非纯 api_docs 的有效返回观测
    if pred in _READONLY_QUERY_PREDICATES:
        substantive = [s for s in valid_non_err if not s.is_doc_or_noop]
        if substantive:
            last_obs = substantive[-1].observation[:160].replace("\n", " ")
            return True, f"Read/query event produced valid non-error observation at step {substantive[-1].global_step}: {last_obs}"
        return False, "Read/query event only produced error or api_docs observations without substantive data."

    # 动作 / 状态变更类事件：必须至少有 1 步有效状态转移观察（非错误且非纯文档查询）
    if state_changed_steps:
        last_s = state_changed_steps[-1]
        obs_preview = last_s.observation[:160].replace("\n", " ")
        return True, f"Action event observed state transition at step {last_s.global_step} ({last_s.action[:80]}): {obs_preview}"

    # AppWorld 中若最后一次执行成功且包含非 api_docs 的 `apis.*` 调用，即便 stdout 为空（如 void API），也视作已执行状态变更
    if env_domain == "appworld" and valid_non_err:
        for s in reversed(valid_non_err):
            if not s.is_doc_or_noop and ("apis." in s.action):
                return True, f"AppWorld API call succeeded without exception at step {s.global_step}."

    if done and not won:
        return False, "Simulator terminated without winning before postcondition was verified."
    return False, "No valid state-changing observation recorded for this action event."


def _trim_conversation_messages(messages: List[Dict[str, str]], max_turns: int = 16) -> List[Dict[str, str]]:
    """保留系统提示、初始任务消息与最近 max_turns 条交互，防止超长 API 文档撑爆上下文。"""
    if len(messages) <= 2 + max_turns:
        return list(messages)
    return messages[:2] + messages[-max_turns:]


def _extract_thought_preview(raw_text: str) -> str:
    txt = str(raw_text or "").strip()
    m = re.search(r"Thought\s*:\s*(.+?)(?:\nAction\s*:|$)", txt, re.S | re.I)
    if m:
        body = re.sub(r"\s+", " ", m.group(1)).strip()
    else:
        body = re.sub(r"```.*?```", "", txt, flags=re.S)
        body = re.sub(r"\s+", " ", body).strip()
    clean, _ = redact_secrets(body[:220], redact_email_pii=False)
    return clean


# ------------------------------------------------------------------------------
# 6. 核心闭环执行入口（同时支持 ScienceWorld 与 AppWorld）
# ------------------------------------------------------------------------------

def execute_verified_plan_closed_loop(
    plan: CompiledTaskStructure,
    adapter: BaseEnvAdapter,
    client: Frozen9BClient,
    max_steps: Optional[int] = None,
    max_replans_per_task: int = 2,
    temperature: float = 0.0,
    seed: int = 42,
) -> TaskExecutionResult:
    """在真实模拟器中执行已通过全部门禁的 CompiledTaskStructure（R2-4 / E7）。

    若 `plan.is_executable()` 为 False，立即阻断返回 `BLOCKED_UNVERIFIED`（0 环境步）。
    """
    t0 = time.perf_counter()
    step_limit = int(max_steps if max_steps is not None else adapter.max_steps)

    # 1. 硬执行前门禁（Module D）：绝不允许未验证计划或环境冲突计划触碰模拟器！
    if not plan.is_executable():
        cat_id, cat_name, diag = classify_failure_10cat(plan, exec_result=None)
        return TaskExecutionResult(
            task_id=plan.task_contract.task_id,
            env_domain=plan.task_contract.env_domain,
            instruction=plan.task_contract.instruction,
            plan_status=plan.task_contract.status.value,
            env_grounding_status=plan.task_contract.env_grounding_status.value,
            execution_status=ExecutionStatus.BLOCKED_UNVERIFIED.value,
            won=False,
            native_score=0.0,
            best_score=0.0,
            env_steps_executed=0,
            max_steps=step_limit,
            terminated_with_penalty=False,
            replan_count=0,
            failure_location="PRE_EXECUTION_GATE",
            failure_category_id=cat_id,
            failure_category_name=cat_name,
            failure_diagnosis=f"Module D 门禁阻断未验证计划进入真实环境执行: {diag}",
            event_order=[e.event_id for e in plan.event_list],
            event_records=[],
            llm_usage={"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": 0.0},
            wall_sec=round(time.perf_counter() - t0, 3),
            formal_skill_promoted=False,
            isolated_record_only=True,
        )

    ordered_events = topological_event_order(plan)
    event_order = [e.event_id for e in ordered_events]
    usage_snap = client.usage.snapshot()

    # 2. 初始化真实模拟器
    init_obs, init_info = adapter.reset()
    init_obs_clean, _ = redact_secrets(init_obs, redact_email_pii=False)

    env_domain = adapter.env_domain_name
    if env_domain == "appworld":
        protocol_note = (
            "Execution Protocol:\n"
            "- Follow the [TASK FLOW BOARD] event by event from [ACTIVE].\n"
            "- Before calling any unfamiliar app API, ALWAYS inspect its parameters via "
            "`apis.api_docs.show_api_descriptions(app_name=...)` and `apis.api_docs.show_api_doc(app_name=..., api_name=...)`.\n"
            "- For paginated list/search APIs, iterate `page_index=0, 1, ...` until an empty list `[]` is returned.\n"
            "- Store tokens/IDs/results in Python variables across steps.\n"
            "- When the current [ACTIVE] event's postcondition is genuinely satisfied, include `# SUBTASK_DONE` inside your ```python``` block (or as a trailing comment) so the controller advances to the next event.\n"
            "- Call `apis.supervisor.complete_task(...)` ONLY during the FINAL event after verifying all acceptance criteria."
        )
    else:
        protocol_note = (
            "Execution Protocol:\n"
            "- Follow the [TASK FLOW BOARD] event by event from [ACTIVE].\n"
            "- Use `teleport to LOC`, `look around`, `open OBJ`, `inventory`, `examine OBJ`, `pick up OBJ`, `move OBJ to OBJ`, `use OBJ on OBJ`, `activate OBJ`, `pour OBJ into OBJ`, `connect OBJ to OBJ`, `wait` / `wait1` as appropriate.\n"
            "- Warning: NEVER issue `focus on OBJ` until you are certain OBJ is the exact required target for the task (wrong target terminates with negative penalty).\n"
            "- Output strictly:\n"
            "Thought: <grounded reasoning>\n"
            "Action: <one exact ScienceWorld command>\n"
            "- Add `SubtaskDone: YES` on a new line ONLY when the current [ACTIVE] event's postcondition is genuinely verified in the environment."
        )

    messages = adapter.build_initial_messages(extra_guidance=protocol_note, subtask_mode=True)
    # 若适配器未自带完整初始观察（如 AppWorld 需补充 supervisor 信息），追加初始观察
    if init_obs_clean and init_obs_clean not in messages[-1]["content"]:
        messages[-1]["content"] = f"{messages[-1]['content']}\n\nInitial Environment State:\n{init_obs_clean}"

    event_records: List[EventExecutionRecord] = []
    completed_ids: List[str] = []
    failed_ids: List[str] = []
    produced_outputs: List[str] = []

    global_step = 0
    done = False
    won = False
    last_score = 0.0
    best_score = 0.0
    terminated_with_penalty = False
    replan_count = 0
    failure_location = ""

    n_events = max(1, len(ordered_events))

    try:
        for ev_idx, ev in enumerate(ordered_events):
            is_final_event = (ev_idx == n_events - 1)
            rec = EventExecutionRecord(
                event_id=ev.event_id,
                title=ev.title,
                predicate=ev.frame.slot3_predicate.canonical_value,
                expected_inputs=list(ev.io_contract.inputs),
                expected_outputs=list(ev.io_contract.outputs),
                precondition=ev.precondition,
                postcondition=ev.postcondition,
                status="not_started",
            )
            event_records.append(rec)

            if done:
                rec.status = "skipped_env_done"
                rec.postcondition_verified = won
                rec.postcondition_evidence = "Environment already terminated before this event."
                continue

            # 动态计算本事件步数上限：确保后续事件保留预算，但终局事件可用完所有剩余步数
            remaining_global = max(0, step_limit - global_step)
            if remaining_global <= 0:
                rec.status = "failed"
                rec.failure_note = "Global step budget exhausted before starting event."
                failure_location = failure_location or ev.event_id
                break

            remaining_events = n_events - ev_idx
            if is_final_event:
                ev_step_cap = remaining_global
            else:
                # 给每个非终局事件充足的探索/调用空间（至少 5 步，或按均分 + 缓冲）
                reserve_tail = max(2, remaining_events - 1)
                ev_step_cap = max(4, min(remaining_global - reserve_tail, max(6, remaining_global // remaining_events + 4)))
                ev_step_cap = max(1, min(ev_step_cap, remaining_global))

            # 注入当前事件看板
            board_txt = render_task_flow_board(
                ordered_events=ordered_events,
                active_idx=ev_idx,
                completed_ids=completed_ids,
                failed_ids=failed_ids,
                produced_outputs=produced_outputs,
                final_criteria=plan.final_acceptance_criteria,
            )
            if ev_idx == 0:
                messages[-1]["content"] = f"{messages[-1]['content']}\n\n{board_txt}\n\nBegin executing [ACTIVE] event {ev.event_id}."
            else:
                messages.append({
                    "role": "user",
                    "content": f"{board_txt}\n\nAdvance to [ACTIVE] event {ev.event_id}: {ev.title}. Verify precondition ({ev.precondition}) and satisfy postcondition ({ev.postcondition}).",
                })

            ev_steps_taken = 0
            consec_errors = 0
            ev_replanned = False
            format_retries = 0

            while ev_steps_taken < ev_step_cap and global_step < step_limit and not done:
                step_t0 = time.perf_counter()
                trimmed_msgs = _trim_conversation_messages(messages, max_turns=18)
                raw_reply, _ = client.chat_messages(
                    trimmed_msgs,
                    max_tokens=900 if env_domain == "appworld" else 350,
                    temperature=temperature,
                    seed=seed + global_step * 7,
                )
                action, done_claimed = adapter.parse_actor_output(raw_reply, subtask_mode=True)

                if not action:
                    format_retries += 1
                    messages.append({"role": "assistant", "content": raw_reply[:500]})
                    messages.append({"role": "user", "content": adapter.format_retry_prompt(format_retries)})
                    if format_retries >= 3:
                        rec.failure_note = "Exceeded 3 consecutive actor output format retries."
                        break
                    continue
                format_retries = 0

                # 应用非终局安全护栏
                safe_action, guard_warn = _guard_action_for_event(adapter, ev, is_final_event, action)

                # 执行真实环境步骤
                obs, info = adapter.step(safe_action)
                global_step += 1
                ev_steps_taken += 1

                is_err = adapter.is_error_observation(obs)
                is_doc_noop = adapter.is_doc_or_noop_observation(safe_action, obs)
                done = bool(info.get("done", False))
                won = bool(info.get("won", False))
                last_score = float(info.get("score", last_score) or 0.0)
                best_score = max(best_score, float(info.get("best_score", last_score) or last_score))
                if bool(info.get("terminated_with_penalty", False)):
                    terminated_with_penalty = True

                # 确定性状态变更判定
                state_changed = (not is_err) and (not is_doc_noop) and (bool(obs.strip()) or env_domain == "appworld")

                # 立即脱敏后写入步骤记录（绝不落盘明文密码/JWT）
                act_clean, _ = redact_secrets(safe_action, redact_email_pii=False)
                obs_clean, _ = redact_secrets(obs, redact_email_pii=False)
                thought_clean = _extract_thought_preview(raw_reply)

                step_rec = StepTraceRecord(
                    global_step=global_step,
                    event_id=ev.event_id,
                    thought_preview=thought_clean,
                    action=act_clean,
                    observation=obs_clean[:1800],
                    is_error_obs=is_err,
                    is_doc_or_noop=is_doc_noop,
                    state_changed=state_changed,
                    guard_warning=guard_warn,
                    score_after=last_score,
                    done_after=done,
                    won_after=won,
                    subtask_done_claimed=done_claimed,
                    wall_sec=round(time.perf_counter() - step_t0, 3),
                )
                rec.steps.append(step_rec)
                if state_changed:
                    rec.state_transition_observed = True

                # 构造回喂给 9B 的环境观测消息（注意：对话内部 AppWorld 变量已在 Python REPL 持久化；对日志脱敏但保留执行必需回显）
                runtime_notes: List[str] = []
                if guard_warn:
                    runtime_notes.append(guard_warn)
                if is_err:
                    consec_errors += 1
                    runtime_notes.append(
                        f"[ERROR_OBS] The previous action failed ({consec_errors} consecutive error(s)). "
                        "Inspect exact environment syntax / room objects / API docs before retrying."
                    )
                else:
                    consec_errors = 0

                # 局部失败触发回退/局部重规划机制（客观观测驱动，每事件最多 1 次，全任务最多 max_replans_per_task 次）
                need_replan = (
                    (not done)
                    and (not ev_replanned)
                    and (replan_count < max_replans_per_task)
                    and (
                        consec_errors >= 2
                        or (ev_steps_taken >= ev_step_cap - 1 and not rec.state_transition_observed)
                    )
                )
                if need_replan:
                    ev_replanned = True
                    replan_count += 1
                    rec.replan_triggered = True
                    rec.replan_reason = (
                        f"Triggered bounded fallback/replan at step {global_step}: "
                        f"consecutive_errors={consec_errors}, state_transition={rec.state_transition_observed}."
                    )
                    if ev.event_id not in failed_ids:
                        failed_ids.append(ev.event_id)
                    if env_domain == "appworld":
                        runtime_notes.append(
                            f"[LOCAL_REPLAN {ev.event_id}] Repeated API/code error detected. "
                            "Step back: inspect `apis.api_docs.show_api_descriptions(app_name=...)` / `show_api_doc(...)`, "
                            "check exact parameter names and authentication tokens, and verify outputs before retrying."
                        )
                    else:
                        runtime_notes.append(
                            f"[LOCAL_REPLAN {ev.event_id}] Repeated invalid action detected. "
                            "Step back: check `look around` and `inventory`, confirm exact object names or whether containers/doors must be `open`ed first, then retry."
                        )
                    # 允许额外 2 步完成恢复（不超过全局上限）
                    ev_step_cap = min(step_limit - global_step + ev_steps_taken, ev_step_cap + 2)

                # 回喂消息（截断极长输出以防上下文溢出）
                obs_for_llm = obs if len(obs) <= 3500 else (obs[:2400] + "\n...[truncated]...\n" + obs[-800:])
                messages.append({"role": "assistant", "content": raw_reply[:2000]})
                messages.append({
                    "role": "user",
                    "content": adapter.format_observation_turn(obs_for_llm, runtime_note="\n".join(runtime_notes)),
                })

                if done:
                    break

                # 若模型声明完成当前非终局事件，立刻确定性检查后置条件
                if (not is_final_event) and done_claimed:
                    ok_post, post_ev = _evaluate_event_postcondition(ev, rec.steps, env_domain, won=won, done=done)
                    if ok_post:
                        rec.postcondition_verified = True
                        rec.postcondition_evidence = post_ev
                        break
                    else:
                        # 拒绝模型空口宣称完成，强制继续补足证据
                        messages[-1]["content"] += (
                            f"\n[POSTCONDITION_NOT_VERIFIED] Cannot advance from {ev.event_id} yet: {post_ev} "
                            f"Execute the required action(s) to satisfy `{ev.postcondition}` first."
                        )

            # 事件收尾：最终核验本事件后置条件
            ok_post, post_ev = _evaluate_event_postcondition(ev, rec.steps, env_domain, won=won, done=done)
            rec.postcondition_verified = ok_post
            rec.postcondition_evidence = post_ev
            if ok_post:
                rec.status = "completed"
                completed_ids.append(ev.event_id)
                if rec.replan_triggered:
                    rec.replan_recovered = True
                for out_name in ev.io_contract.outputs:
                    if out_name and out_name not in produced_outputs:
                        produced_outputs.append(out_name)
                        rec.produced_outputs_observed.append(out_name)
            else:
                rec.status = "failed"
                if not rec.failure_note:
                    rec.failure_note = post_ev
                if not failure_location:
                    failure_location = ev.event_id

    finally:
        adapter.close()

    # 3. 严格三态总结（绝不把 PLAN_VERIFIED / ENVIRONMENT_GROUNDED 等同于 TASK_EXECUTION_SUCCESS）
    exec_status = (
        ExecutionStatus.TASK_EXECUTION_SUCCESS.value
        if won
        else ExecutionStatus.TASK_EXECUTION_FAILED.value
    )
    if not won and not failure_location:
        failure_location = event_order[-1] if event_order else "FINAL_EVENT"

    result = TaskExecutionResult(
        task_id=plan.task_contract.task_id,
        env_domain=plan.task_contract.env_domain,
        instruction=plan.task_contract.instruction,
        plan_status=plan.task_contract.status.value,
        env_grounding_status=plan.task_contract.env_grounding_status.value,
        execution_status=exec_status,
        won=won,
        native_score=round(last_score, 2),
        best_score=round(best_score, 2),
        env_steps_executed=global_step,
        max_steps=step_limit,
        terminated_with_penalty=terminated_with_penalty,
        replan_count=replan_count,
        failure_location="" if won else failure_location,
        failure_category_id=None,
        failure_category_name="",
        failure_diagnosis="" if won else "",
        event_order=event_order,
        event_records=event_records,
        llm_usage=client.usage.diff_since(usage_snap),
        wall_sec=round(time.perf_counter() - t0, 3),
        formal_skill_promoted=False,
        isolated_record_only=True,
    )

    if not won:
        cat_id, cat_name, diag = classify_failure_10cat(plan, exec_result=result)
        result.failure_category_id = cat_id
        result.failure_category_name = cat_name
        result.failure_diagnosis = diag

    return result
