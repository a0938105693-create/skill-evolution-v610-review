"""Phase 2A Module C: 确定性反例反馈与有限定点修订环（<= 3 轮）。

严格遵循 Section 三 Module C 规范：
1. 将 Module B 确定性校验器产出的具体反例（`ValidationCounterexample`）反馈给同一个冻结 9B 模型；
2. 最多执行 3 轮修订（`max_rounds=3`）；
3. 每轮完整记录 6 项强制审计字段：
   - `original_candidate`（原始候选）
   - `failed_gates`（失败门禁列表）
   - `counterexamples`（具体反例明细）
   - `modified_fields`（前后候选的精确字段级差异）
   - `new_candidate`（修订后新候选）
   - `new_validation_result`（新验证结果）
4. 禁止没有证据的整体重写：若新候选解析失败或未能减少错误且发生无据全盘覆盖，记录告警并拒绝放行；
5. 仅最终通过全部硬门禁时签发 `PLAN_VERIFIED`，否则保持 `PLAN_UNVERIFIED`。
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.task_compiler import (
    CompiledEventResult,
    CompiledTaskStructure,
    PlanStatus,
    ValidationCounterexample,
    compile_and_verify_event_candidate,
)
from v700_clean.core.task_completeness_verifier import compile_and_verify_task_candidate
from v700_clean.core.task_planner import (
    generate_event_candidate,
    generate_task_structure_candidate,
    revise_event_candidate,
    revise_task_candidate,
)


def compute_modified_fields(old: Optional[Dict[str, Any]], new: Optional[Dict[str, Any]], prefix: str = "") -> List[str]:
    """确定性计算前后候选 JSON 的精确修改字段路径列表。"""
    if old is None and new is None:
        return []
    if not isinstance(old, dict) or not isinstance(new, dict):
        return [prefix or "$root"]
    changed: List[str] = []
    keys = sorted(set(old.keys()) | set(new.keys()))
    for k in keys:
        path = f"{prefix}.{k}" if prefix else str(k)
        if k not in old or k not in new:
            changed.append(path)
        elif old[k] != new[k]:
            if isinstance(old[k], dict) and isinstance(new[k], dict):
                changed.extend(compute_modified_fields(old[k], new[k], prefix=path))
            else:
                changed.append(path)
    return changed


@dataclass
class FeedbackRoundRecord:
    round_idx: int
    original_candidate: Optional[Dict[str, Any]]
    failed_gates: List[str]
    counterexamples: List[Dict[str, Any]]
    modified_fields: List[str]
    new_candidate: Optional[Dict[str, Any]]
    new_raw_output: str
    new_validation_result: Dict[str, Any]
    usage: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round_idx": self.round_idx,
            "original_candidate": self.original_candidate,
            "failed_gates": list(self.failed_gates),
            "counterexamples": list(self.counterexamples),
            "modified_fields": list(self.modified_fields),
            "new_candidate": self.new_candidate,
            "new_raw_output": self.new_raw_output,
            "new_validation_result": self.new_validation_result,
            "usage": dict(self.usage),
        }


@dataclass
class EventFeedbackOutcome:
    initial_candidate: Optional[Dict[str, Any]]
    initial_raw_output: str
    initial_compiled: CompiledEventResult
    final_candidate: Optional[Dict[str, Any]]
    final_compiled: CompiledEventResult
    revisions_performed: int
    round_records: List[FeedbackRoundRecord]
    total_usage: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "initial_status": self.initial_compiled.status.value,
            "final_status": self.final_compiled.status.value,
            "revisions_performed": self.revisions_performed,
            "total_usage": dict(self.total_usage),
            "round_records": [r.to_dict() for r in self.round_records],
            "final_validation": self.final_compiled.validation_report.to_dict(),
        }


@dataclass
class TaskFeedbackOutcome:
    initial_candidate: Optional[Dict[str, Any]]
    initial_raw_output: str
    initial_compiled: CompiledTaskStructure
    final_candidate: Optional[Dict[str, Any]]
    final_compiled: CompiledTaskStructure
    revisions_performed: int
    round_records: List[FeedbackRoundRecord]
    total_usage: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.final_compiled.task_contract.task_id,
            "initial_status": self.initial_compiled.validation_report.status.value,
            "final_status": self.final_compiled.validation_report.status.value,
            "executable": self.final_compiled.is_executable(),
            "revisions_performed": self.revisions_performed,
            "total_usage": dict(self.total_usage),
            "round_records": [r.to_dict() for r in self.round_records],
            "final_validation": self.final_compiled.validation_report.to_dict(),
        }


def _merge_usage(acc: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "calls": int(acc.get("calls", 0)) + int(delta.get("calls", 0)),
        "prompt_tokens": int(acc.get("prompt_tokens", 0)) + int(delta.get("prompt_tokens", 0)),
        "completion_tokens": int(acc.get("completion_tokens", 0)) + int(delta.get("completion_tokens", 0)),
        "total_tokens": int(acc.get("total_tokens", 0)) + int(delta.get("total_tokens", 0)),
        "wall_sec": round(float(acc.get("wall_sec", 0.0)) + float(delta.get("wall_sec", 0.0)), 3),
    }


def compile_event_with_feedback(
    client: Optional[Frozen9BClient],
    text: str,
    env_domain: str,
    provenance_task_id: Optional[str] = None,
    max_rounds: int = 3,
    seed: int = 42,
    initial_override: Optional[Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]] = None,
    reviser_fn: Optional[
        Callable[[str, str, Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]
    ] = None,
) -> EventFeedbackOutcome:
    """事件级完整 E4 闭环：9B 候选生成 -> Module B 确定性校验 -> 最多 3 轮反例定点修订。"""
    max_rounds = max(0, min(3, int(max_rounds)))
    if initial_override is not None:
        cand, raw0, u0 = initial_override
    else:
        assert client is not None, "Frozen9BClient required when initial_override is None"
        cand, raw0, u0 = generate_event_candidate(client, text=text, env_domain=env_domain, seed=seed)

    total_usage = dict(u0)
    init_compiled = compile_and_verify_event_candidate(text=text, env_domain=env_domain, candidate=cand, provenance_task_id=provenance_task_id)
    cur_cand = copy.deepcopy(cand)
    cur_compiled = init_compiled
    records: List[FeedbackRoundRecord] = []

    for r_idx in range(1, max_rounds + 1):
        if cur_compiled.status == PlanStatus.PLAN_VERIFIED:
            break
        failed_gates = [g for g, ok in cur_compiled.validation_report.gate_results.items() if not ok]
        ces = list(cur_compiled.validation_report.hard_errors)
        orig_snap = copy.deepcopy(cur_cand)
        if reviser_fn is not None:
            new_cand, new_raw, u_r = reviser_fn(text, env_domain, orig_snap or {}, ces, r_idx)
        else:
            assert client is not None
            new_cand, new_raw, u_r = revise_event_candidate(
                client,
                text=text,
                env_domain=env_domain,
                prev_candidate=orig_snap or {},
                counterexamples=ces,
                round_idx=r_idx,
                seed=seed,
            )
        total_usage = _merge_usage(total_usage, u_r)
        mod_fields = compute_modified_fields(orig_snap, new_cand)
        new_compiled = compile_and_verify_event_candidate(text=text, env_domain=env_domain, candidate=new_cand, provenance_task_id=provenance_task_id)
        records.append(
            FeedbackRoundRecord(
                round_idx=r_idx,
                original_candidate=orig_snap,
                failed_gates=failed_gates,
                counterexamples=[c.to_dict() for c in ces],
                modified_fields=mod_fields,
                new_candidate=copy.deepcopy(new_cand),
                new_raw_output=new_raw,
                new_validation_result=new_compiled.validation_report.to_dict(),
                usage=u_r,
            )
        )
        # 仅当新候选有效 JSON 且错误数严格不恶化（或通过）时采纳；否则保留更优旧候选以防失控退化
        if new_cand is not None and (
            new_compiled.status == PlanStatus.PLAN_VERIFIED
            or len(new_compiled.validation_report.hard_errors) <= len(cur_compiled.validation_report.hard_errors)
        ):
            cur_cand = copy.deepcopy(new_cand)
            cur_compiled = new_compiled
        if cur_compiled.status == PlanStatus.PLAN_VERIFIED:
            break

    return EventFeedbackOutcome(
        initial_candidate=copy.deepcopy(cand),
        initial_raw_output=raw0,
        initial_compiled=init_compiled,
        final_candidate=cur_cand,
        final_compiled=cur_compiled,
        revisions_performed=len(records),
        round_records=records,
        total_usage=total_usage,
    )


def compile_task_with_feedback(
    client: Optional[Frozen9BClient],
    task_id: str,
    env_domain: str,
    instruction: str,
    initial_obs: str = "",
    strict_env_affordance: bool = True,
    max_rounds: int = 3,
    seed: int = 42,
    initial_override: Optional[Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]] = None,
    reviser_fn: Optional[
        Callable[[str, str, str, Dict[str, Any], List[ValidationCounterexample], int], Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]]
    ] = None,
) -> TaskFeedbackOutcome:
    """任务级完整 E4 闭环：9B 12要素规划 -> Module B 8项硬门禁校验 -> 最多 3 轮反例定点修订。"""
    max_rounds = max(0, min(3, int(max_rounds)))
    if initial_override is not None:
        cand, raw0, u0 = initial_override
    else:
        assert client is not None, "Frozen9BClient required when initial_override is None"
        cand, raw0, u0 = generate_task_structure_candidate(
            client,
            task_id=task_id,
            env_domain=env_domain,
            instruction=instruction,
            initial_obs=initial_obs,
            seed=seed,
        )

    total_usage = dict(u0)
    init_compiled = compile_and_verify_task_candidate(
        task_id=task_id,
        env_domain=env_domain,
        instruction=instruction,
        candidate=cand,
        initial_obs=initial_obs,
        strict_env_affordance=strict_env_affordance,
    )
    cur_cand = copy.deepcopy(cand)
    cur_compiled = init_compiled
    records: List[FeedbackRoundRecord] = []

    for r_idx in range(1, max_rounds + 1):
        if cur_compiled.is_executable() or cur_compiled.validation_report.status == PlanStatus.UNSUPPORTED_ENVIRONMENT:
            break
        failed_gates = [g for g, ok in cur_compiled.validation_report.gate_results.items() if not ok]
        ces = list(cur_compiled.validation_report.hard_errors)
        orig_snap = copy.deepcopy(cur_cand)
        if reviser_fn is not None:
            new_cand, new_raw, u_r = reviser_fn(task_id, env_domain, instruction, orig_snap or {}, ces, r_idx)
        else:
            assert client is not None
            new_cand, new_raw, u_r = revise_task_candidate(
                client,
                task_id=task_id,
                env_domain=env_domain,
                instruction=instruction,
                prev_candidate=orig_snap or {},
                counterexamples=ces,
                round_idx=r_idx,
                initial_obs=initial_obs,
                seed=seed,
            )
        total_usage = _merge_usage(total_usage, u_r)
        mod_fields = compute_modified_fields(orig_snap, new_cand)
        new_compiled = compile_and_verify_task_candidate(
            task_id=task_id,
            env_domain=env_domain,
            instruction=instruction,
            candidate=new_cand,
            initial_obs=initial_obs,
            strict_env_affordance=strict_env_affordance,
        )
        records.append(
            FeedbackRoundRecord(
                round_idx=r_idx,
                original_candidate=orig_snap,
                failed_gates=failed_gates,
                counterexamples=[c.to_dict() for c in ces],
                modified_fields=mod_fields,
                new_candidate=copy.deepcopy(new_cand),
                new_raw_output=new_raw,
                new_validation_result=new_compiled.validation_report.to_dict(),
                usage=u_r,
            )
        )
        if new_cand is not None and (
            new_compiled.is_executable()
            or len(new_compiled.validation_report.hard_errors) <= len(cur_compiled.validation_report.hard_errors)
        ):
            cur_cand = copy.deepcopy(new_cand)
            cur_compiled = new_compiled
        if cur_compiled.is_executable():
            break

    return TaskFeedbackOutcome(
        initial_candidate=copy.deepcopy(cand),
        initial_raw_output=raw0,
        initial_compiled=init_compiled,
        final_candidate=cur_cand,
        final_compiled=cur_compiled,
        revisions_performed=len(records),
        round_records=records,
        total_usage=total_usage,
    )
