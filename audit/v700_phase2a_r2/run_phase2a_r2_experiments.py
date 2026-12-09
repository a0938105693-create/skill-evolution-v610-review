"""Phase 2A-R2 全量对照实验（E1–E6）与独立盲测集 ONE-SHOT 评测脚本。

严格科研纪律：
1. 启动前核验 4 个冻结数据集与代码冻结清单（`code_freeze_manifest.json`）的 SHA-256；
2. 绝不修改任何冻结数据集或历史 Phase 1F / Phase 2A / Phase 2A-R 文件；
3. 独立盲测集（`blind_events_100.json` + `blind_tasks_20.json`）在代码与提示词冻结后严格 ONE-SHOT 执行；
4. 完整区分 E1–E6 消融臂，精确量化 R2-1（两阶段 I/O 依赖回写）与 R2-2（三类事件粒度 Gate T10）的增量贡献、Token 与耗时；
5. 对全部失败样本执行 10 类标准归因并保存完整原始候选、门禁报告与修订轨迹。
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from audit.v700_phase2a_r.run_phase2a_r_experiments import (
    EXPOSURE_HISTORY,
    PAUSED_ENV_CONFLICT_TASKS,
    _aggregate_event_arm_four_lens,
    _aggregate_task_arm_r,
    _score_single_event_four_lens,
    _score_single_task_r,
    _sum_usages,
)
from v700_clean.core.event_granularity import verify_event_granularity
from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_executor import FAILURE_CATEGORIES_10, classify_failure_10cat
from v700_clean.core.plan_feedback import compile_event_with_feedback
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from v700_clean.core.semantic_roles import StructuredEventRoles
from v700_clean.core.task_compiler import CompiledTaskStructure, EnvGroundingStatus, PlanStatus
from v700_clean.core.task_completeness_verifier import compile_and_verify_task_candidate
from v700_clean.core.two_stage_compiler import TwoStageTaskOutcome, compile_task_two_stage

OUT_DIR = REPO / "audit/v700_phase2a_r2"
LOG_DIR = OUT_DIR / "logs"
ERR_DIR = OUT_DIR / "error_cases"
LOG_DIR.mkdir(parents=True, exist_ok=True)
ERR_DIR.mkdir(parents=True, exist_ok=True)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_freeze_integrity() -> Dict[str, Any]:
    """核验代码冻结清单与 4 个冻结数据集的 SHA-256 逐字节一致。"""
    mf_path = OUT_DIR / "code_freeze_manifest.json"
    if not mf_path.exists():
        raise RuntimeError(f"Missing {mf_path}! Code must be frozen before running blind evaluation.")
    mf = json.loads(mf_path.read_text(encoding="utf-8"))

    code_diffs: List[str] = []
    for rel, exp_h in mf["core_and_env_sha256"].items():
        cur_h = _sha256(REPO / rel)
        if cur_h != exp_h:
            code_diffs.append(f"{rel}: expected={exp_h[:12]} got={cur_h[:12]}")
    if code_diffs:
        raise RuntimeError(f"Code changed after freeze manifest! Diffs: {code_diffs}")

    ds_check: Dict[str, Any] = {}
    for rel, exp_h in mf["datasets_sha256"].items():
        cur_h = _sha256(REPO / rel)
        if cur_h != exp_h:
            raise RuntimeError(f"Frozen dataset tampered: {rel} (expected {exp_h}, got {cur_h})")
        ds_check[rel] = {"sha256": cur_h, "verified": True}

    return {
        "frozen_at_utc": mf["frozen_at_utc"],
        "code_files_verified": len(mf["core_and_env_sha256"]),
        "datasets_verified": ds_check,
    }


def run_event_benchmark(
    samples: Sequence[Dict[str, Any]],
    dataset_label: str,
    max_workers: int = 6,
) -> Dict[str, Any]:
    """在冻结 200 例或盲测 100 例事件集上运行 E1–E4 对照（四套口径）。"""
    t0 = time.perf_counter()
    print(f"\n[{dataset_label}] Running Event Benchmark (n={len(samples)}) E1–E4 ...", flush=True)

    # E1: 纯规则基线
    e1_recs: List[Dict[str, Any]] = []
    t_e1 = time.perf_counter()
    for s in samples:
        frame = parse_event_text_to_frame(s["text"], env_domain=s["env_domain"])
        sc = _score_single_event_four_lens(s, frame, StructuredEventRoles(), [])
        e1_recs.append({
            "id": s["id"], "verified": True, "status": "RULE_OUTPUT",
            "revisions": 0, "score": sc, "raw_output": "", "candidate": None,
            "validation_report": None, "round_records": [],
        })
    e1_usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": round(time.perf_counter() - t_e1, 3)}
    e1_metrics, e1_fails = _aggregate_event_arm_four_lens("E1_rule_only", samples, e1_recs, e1_usage, verified_gate_enforced=False)

    # E2/E3/E4: 同构 9B 并发执行
    def _worker(idx_s: Tuple[int, Dict[str, Any]]) -> Tuple[int, Any]:
        idx, s = idx_s
        cli = Frozen9BClient()
        out = compile_event_with_feedback(
            client=cli,
            text=s["text"],
            env_domain=s["env_domain"],
            max_rounds=3,
            seed=42 + idx,
        )
        return idx, out

    outcomes: List[Any] = [None] * len(samples)
    done_cnt = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_worker, (i, s)) for i, s in enumerate(samples)]
        for fut in concurrent.futures.as_completed(futs):
            idx, out = fut.result()
            outcomes[idx] = out
            done_cnt += 1
            if done_cnt % 25 == 0 or done_cnt == len(samples):
                print(f"  [{dataset_label}] events progress: {done_cnt}/{len(samples)} ({time.perf_counter() - t0:.1f}s)", flush=True)

    e2_recs: List[Dict[str, Any]] = []
    e3_recs: List[Dict[str, Any]] = []
    e4_recs: List[Dict[str, Any]] = []
    e2_usages: List[Dict[str, Any]] = []
    e4_usages: List[Dict[str, Any]] = []
    raw_records: List[Dict[str, Any]] = []

    for s, out in zip(samples, outcomes):
        ic = out.initial_compiled
        fc = out.final_compiled
        init_sc = _score_single_event_four_lens(
            s, ic.frame, ic.structured_roles, ic.nested_predicates
        )
        fin_sc = _score_single_event_four_lens(
            s, fc.frame, fc.structured_roles, fc.nested_predicates
        )
        rev_p = sum(r.usage.get("prompt_tokens", 0) for r in out.round_records)
        rev_c = sum(r.usage.get("completion_tokens", 0) for r in out.round_records)
        rev_t = sum(r.usage.get("total_tokens", 0) for r in out.round_records)
        rev_s = sum(r.usage.get("wall_sec", 0.0) for r in out.round_records)
        u0 = {
            "calls": max(1, out.total_usage["calls"] - len(out.round_records)),
            "prompt_tokens": max(0, out.total_usage["prompt_tokens"] - rev_p),
            "completion_tokens": max(0, out.total_usage["completion_tokens"] - rev_c),
            "total_tokens": max(0, out.total_usage["total_tokens"] - rev_t),
            "wall_sec": round(max(0.0, out.total_usage["wall_sec"] - rev_s), 3),
        }
        e2_usages.append(u0)
        e4_usages.append(out.total_usage)

        e2_recs.append({
            "id": s["id"], "verified": True, "status": ic.status.value,
            "revisions": 0, "score": init_sc, "raw_output": out.initial_raw_output,
            "candidate": out.initial_candidate, "validation_report": ic.validation_report.to_dict(),
            "round_records": [],
        })
        e3_recs.append({
            "id": s["id"], "verified": ic.validation_report.passed, "status": ic.status.value,
            "revisions": 0, "score": init_sc, "raw_output": out.initial_raw_output,
            "candidate": out.initial_candidate, "validation_report": ic.validation_report.to_dict(),
            "round_records": [],
        })
        e4_recs.append({
            "id": s["id"], "verified": fc.validation_report.passed, "status": fc.status.value,
            "revisions": out.revisions_performed, "score": fin_sc,
            "raw_output": out.round_records[-1].new_raw_output if out.round_records else out.initial_raw_output,
            "candidate": out.final_candidate, "validation_report": fc.validation_report.to_dict(),
            "round_records": [r.to_dict() for r in out.round_records],
        })
        raw_records.append({
            "id": s["id"],
            "env_domain": s["env_domain"],
            "phenomena": s["phenomena"],
            "text": s["text"],
            "e4_status": fc.status.value,
            "revisions": out.revisions_performed,
            "surface_exact": fin_sc["surf_exact"],
            "semantic_exact": fin_sc["sem_exact"],
            "surface_diffs": fin_sc["surf_diffs"],
            "semantic_diffs": fin_sc["sem_diffs"],
            "final_candidate": out.final_candidate,
            "validation_report": fc.validation_report.to_dict(),
        })

    e2_m, e2_f = _aggregate_event_arm_four_lens("E2_9b_direct", samples, e2_recs, _sum_usages(e2_usages), verified_gate_enforced=False)
    e3_m, e3_f = _aggregate_event_arm_four_lens("E3_9b_plus_verifier", samples, e3_recs, _sum_usages(e2_usages), verified_gate_enforced=True)
    e4_m, e4_f = _aggregate_event_arm_four_lens("E4_9b_plus_feedback", samples, e4_recs, _sum_usages(e4_usages), verified_gate_enforced=True)

    # 补充 10 类归因（事件级失败均归入 1_event_semantic_understanding_failure）
    cat10 = Counter()
    for fl in e4_f:
        cat10[FAILURE_CATEGORIES_10[1]] += 1

    print(
        f"  [{dataset_label}] DONE ({time.perf_counter() - t0:.1f}s): "
        f"E1 surf={e1_metrics['surface_exact_metrics']['exact_full_structure_match_rate']}% | "
        f"E4 surf_pred={e4_m['surface_exact_metrics']['core_predicate_accuracy']}% "
        f"sem_pred={e4_m['semantic_conditioned_metrics']['conditioned_predicate_accuracy']}% "
        f"sem_roleF1={e4_m['semantic_conditioned_metrics']['semantic_role_f1']}% "
        f"constr={e4_m['shared_strict_logic_metrics']['key_constraint_recall']}% "
        f"branchPos={e4_m['shared_strict_logic_metrics']['conditional_branch_positive_recall']}% "
        f"surf_exact={e4_m['surface_exact_metrics']['exact_full_structure_match_rate']}% "
        f"sem_exact={e4_m['semantic_conditioned_metrics']['full_event_semantic_match_rate']}%",
        flush=True,
    )

    return {
        "dataset": dataset_label,
        "count": len(samples),
        "wall_sec": round(time.perf_counter() - t0, 3),
        "arms": {"E1": e1_metrics, "E2": e2_m, "E3": e3_m, "E4": e4_m},
        "failure_10cat_e4": dict(cat10),
        "e4_failures": e4_f,
        "records": raw_records,
    }


def _compute_granularity_summary(
    tasks: Sequence[Dict[str, Any]],
    compiled_list: Sequence[Optional[CompiledTaskStructure]],
    raw_cands: Sequence[Optional[Dict[str, Any]]],
    unsupported_ids: set[str],
) -> Dict[str, Any]:
    """统一在任意臂（E4/E5/E6）上计算 R2-2 三项独立粒度指标（不以事件数量论质量）。"""
    tot_ops = 0
    cov_ops = 0
    unexp_tot = 0
    extra_tot = 0
    per_task: Dict[str, Any] = {}
    for t, comp, rc in zip(tasks, compiled_list, raw_cands):
        tid = t["task_id"]
        if tid in unsupported_ids:
            continue
        ann_ops = t.get("required_atomic_operations")
        if comp is None or not comp.event_list:
            req_n = len(ann_ops) if ann_ops else len(t.get("required_events") or [])
            tot_ops += req_n
            per_task[tid] = {
                "AtomicOperationCoverage": 0.0,
                "atomic_ops_hits": f"0/{req_n}",
                "UnexpandedRequiredCompositeCount": 0,
                "UnsupportedExtraEventCount": 0,
            }
            continue
        raw_evs = rc.get("events") if isinstance(rc, dict) else None
        rep = verify_event_granularity(
            instruction=t["instruction"],
            env_domain=t["env_domain"],
            events=comp.event_list,
            raw_events=raw_evs,
            annotated_atomic_ops=ann_ops,
        )
        tot_ops += rep.atomic_ops_total
        cov_ops += rep.atomic_ops_covered
        unexp_tot += rep.unexpanded_required_composite_count
        extra_tot += rep.unsupported_extra_event_count
        per_task[tid] = {
            "passed": rep.passed,
            "AtomicOperationCoverage": round(rep.atomic_operation_coverage, 2),
            "atomic_ops_hits": f"{rep.atomic_ops_covered}/{rep.atomic_ops_total}",
            "UnexpandedRequiredCompositeCount": rep.unexpanded_required_composite_count,
            "UnsupportedExtraEventCount": rep.unsupported_extra_event_count,
        }
    return {
        "AtomicOperationCoverage": round(cov_ops / max(1, tot_ops) * 100.0, 2),
        "atomic_ops_hits": f"{cov_ops}/{tot_ops}",
        "UnexpandedRequiredCompositeCount": unexp_tot,
        "UnsupportedExtraEventCount": extra_tot,
        "per_task": per_task,
    }


def _make_agg_record(comp: CompiledTaskStructure, sc: Dict[str, Any], revisions: int, feedback_trace: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {
        "verified": comp.is_executable(),
        "status": comp.task_contract.status.value,
        "env_grounding_status": comp.task_contract.env_grounding_status.value,
        "revisions": int(revisions),
        "score": sc,
        "validation_report": comp.validation_report.to_dict(),
        "feedback_trace": feedback_trace or {},
    }


def run_task_ablation_e1_to_e6(
    tasks: Sequence[Dict[str, Any]],
    dataset_label: str,
    unsupported_ids: set[str],
    max_workers: int = 6,
) -> Dict[str, Any]:
    """在冻结 30 题或盲测 20 题上运行完整 E1–E6 消融实验并输出 10 类失败归因。"""
    t0 = time.perf_counter()
    print(f"\n[{dataset_label}] Running Task Ablation E1–E6 (n={len(tasks)}, unsupported_probes={sorted(unsupported_ids)}) ...", flush=True)

    g_tasks = [t for t in tasks if t["task_id"] not in unsupported_ids]

    # E1: 纯规则单事件基线
    t_e1 = time.perf_counter()
    e1_by_tid: Dict[str, Dict[str, Any]] = {}
    e1_comps: List[CompiledTaskStructure] = []
    e1_raws: List[Dict[str, Any]] = []
    for t in tasks:
        frame = parse_event_text_to_frame(t["instruction"], env_domain=t["env_domain"])
        one_cand = {
            "events": [{
                "event_id": "E1",
                "title": frame.slot3_predicate.canonical_value,
                "critical": True,
                "predicate": frame.slot3_predicate.canonical_value,
                "subject": frame.slot1_subject_with_attr.subject.canonical_value,
                "object": frame.slot5_object.canonical_value,
                "inputs": ["env"], "outputs": ["result"],
                "precondition": "start", "postcondition": "done", "intermediate_state": "S1: done",
            }],
            "dependencies": [], "parallel_groups": [], "conditional_branches": [],
            "final_acceptance_criteria": [t["instruction"][:80]],
        }
        comp = compile_and_verify_task_candidate(t["task_id"], t["env_domain"], t["instruction"], one_cand, strict_env_affordance=True)
        sc = _score_single_task_r(t, comp)
        e1_by_tid[t["task_id"]] = _make_agg_record(comp, sc, 0)
        e1_comps.append(comp)
        e1_raws.append(one_cand)
    e1_usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": round(time.perf_counter() - t_e1, 3)}
    e1_g_m, _ = _aggregate_task_arm_r("E1_rule_only", f"{dataset_label}_grounded", g_tasks, e1_by_tid, e1_usage, verified_gate_enforced=False)
    e1_g = _compute_granularity_summary(tasks, e1_comps, e1_raws, unsupported_ids)
    e1_g_m["granularity_metrics"] = {k: v for k, v in e1_g.items() if k != "per_task"}

    def _run_arm_parallel(arm_tag: str, enable_io_backprop: bool, enable_granularity_gate: bool) -> List[TwoStageTaskOutcome]:
        t_a = time.perf_counter()
        print(f"  [{dataset_label}] Starting {arm_tag} (backprop={enable_io_backprop}, gran={enable_granularity_gate}) ...", flush=True)

        def _w(idx_t: Tuple[int, Dict[str, Any]]) -> Tuple[int, TwoStageTaskOutcome]:
            idx, task = idx_t
            cli = Frozen9BClient()
            ann_ops = task.get("required_atomic_operations")
            out = compile_task_two_stage(
                client=cli,
                task_id=task["task_id"],
                env_domain=task["env_domain"],
                instruction=task["instruction"],
                max_total_revisions=3,
                batch_size=4,
                strict_env_affordance=True,
                enable_io_backprop=enable_io_backprop,
                enable_granularity_gate=enable_granularity_gate,
                annotated_atomic_ops=ann_ops,
                seed=42 + idx * 13,
            )
            return idx, out

        res_list: List[Optional[TwoStageTaskOutcome]] = [None] * len(tasks)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = [pool.submit(_w, (i, t)) for i, t in enumerate(tasks)]
            for fut in concurrent.futures.as_completed(futs):
                i, out = fut.result()
                res_list[i] = out
        print(f"  [{dataset_label}] Finished {arm_tag} in {time.perf_counter() - t_a:.1f}s", flush=True)
        return res_list  # type: ignore[return-value]

    # 依次运行 E4（两阶段基线）、E5（+R2-1回写）、E6（+R2-1回写+R2-2粒度门禁）
    e4_outs = _run_arm_parallel("E4_two_stage_baseline", enable_io_backprop=False, enable_granularity_gate=False)
    e5_outs = _run_arm_parallel("E5_two_stage_plus_io_backprop", enable_io_backprop=True, enable_granularity_gate=False)
    e6_outs = _run_arm_parallel("E6_two_stage_plus_backprop_plus_granularity", enable_io_backprop=True, enable_granularity_gate=True)

    # E2 & E3 从 E4 的初始合并候选评估（0 轮修订，公平同源对照）
    e2_by_tid: Dict[str, Dict[str, Any]] = {}
    e2_usages: List[Dict[str, Any]] = []
    for t, out in zip(tasks, e4_outs):
        ic = out.initial_compiled
        sc_i = _score_single_task_r(t, ic)
        rev_tok = sum(r.usage.get("total_tokens", 0) for r in (out.stage1_rounds + out.stage2_rounds))
        rev_sec = sum(r.usage.get("wall_sec", 0.0) for r in (out.stage1_rounds + out.stage2_rounds))
        u_init = {
            "calls": max(1, out.total_usage["calls"] - len(out.stage1_rounds) - len(out.stage2_rounds)),
            "prompt_tokens": max(0, out.total_usage["prompt_tokens"] - sum(r.usage.get("prompt_tokens", 0) for r in (out.stage1_rounds + out.stage2_rounds))),
            "completion_tokens": max(0, out.total_usage["completion_tokens"] - sum(r.usage.get("completion_tokens", 0) for r in (out.stage1_rounds + out.stage2_rounds))),
            "total_tokens": max(0, out.total_usage["total_tokens"] - rev_tok),
            "wall_sec": round(max(0.0, out.total_usage["wall_sec"] - rev_sec), 3),
        }
        e2_usages.append(u_init)
        e2_by_tid[t["task_id"]] = _make_agg_record(ic, sc_i, 0)

    e2_g_m, _ = _aggregate_task_arm_r("E2_9b_two_stage_direct", f"{dataset_label}_grounded", g_tasks, e2_by_tid, _sum_usages(e2_usages), verified_gate_enforced=False)
    e3_g_m, _ = _aggregate_task_arm_r("E3_9b_two_stage_plus_verifier", f"{dataset_label}_grounded", g_tasks, e2_by_tid, _sum_usages(e2_usages), verified_gate_enforced=True)
    e2_g = _compute_granularity_summary(tasks, [o.initial_compiled for o in e4_outs], [o.initial_merged_candidate for o in e4_outs], unsupported_ids)
    e2_g_m["granularity_metrics"] = {k: v for k, v in e2_g.items() if k != "per_task"}
    e3_g_m["granularity_metrics"] = {k: v for k, v in e2_g.items() if k != "per_task"}

    def _package_two_stage_arm(arm_name: str, outs: Sequence[TwoStageTaskOutcome]) -> Tuple[Dict[str, Any], Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]]:
        by_tid: Dict[str, Dict[str, Any]] = {}
        usages: List[Dict[str, Any]] = []
        backprop_triggered_ids: List[str] = []
        backprop_edges_added = 0
        backprop_rescued_ids: List[str] = []
        per_task_details: List[Dict[str, Any]] = []
        failures_10cat: List[Dict[str, Any]] = []

        for t, out in zip(tasks, outs):
            fc = out.final_compiled
            sc = _score_single_task_r(t, fc)
            usages.append(out.total_usage)
            bp = out.io_backprop_trace or {}
            by_tid[t["task_id"]] = _make_agg_record(fc, sc, out.revisions_performed, {"io_backprop": bp})

            if bp.get("triggered"):
                backprop_triggered_ids.append(t["task_id"])
                backprop_edges_added += len(bp.get("accepted_edges") or [])
                if (not out.initial_compiled.is_executable()) and fc.is_executable():
                    backprop_rescued_ids.append(t["task_id"])

            tid = t["task_id"]
            is_unsup_probe = tid in unsupported_ids
            fail_entry: Optional[Dict[str, Any]] = None
            if is_unsup_probe:
                if fc.task_contract.status != PlanStatus.UNSUPPORTED_ENVIRONMENT:
                    fail_entry = {
                        "dataset": dataset_label, "arm": arm_name, "task_id": tid, "env_domain": t["env_domain"],
                        "status": fc.task_contract.status.value,
                        "failure_category_id": 7, "failure_category_name": FAILURE_CATEGORIES_10[7],
                        "diagnosis": "环境不可达探针未被识别为 UNSUPPORTED_ENVIRONMENT（存在静默目标替换风险）",
                        "hard_errors": [e.to_dict() for e in fc.validation_report.hard_errors],
                    }
            else:
                if not fc.is_executable():
                    cid, cname, diag = classify_failure_10cat(fc)
                    fail_entry = {
                        "dataset": dataset_label, "arm": arm_name, "task_id": tid, "env_domain": t["env_domain"],
                        "status": fc.task_contract.status.value,
                        "failure_category_id": cid, "failure_category_name": cname,
                        "diagnosis": diag,
                        "gate_results": fc.validation_report.gate_results,
                        "hard_errors": [e.to_dict() for e in fc.validation_report.hard_errors],
                        "score_summary": sc,
                        "io_backprop_trace": bp,
                        "final_candidate": out.final_merged_candidate,
                    }
                elif sc["omitted_crit"] > 0:
                    fail_entry = {
                        "dataset": dataset_label, "arm": arm_name, "task_id": tid, "env_domain": t["env_domain"],
                        "status": fc.task_contract.status.value,
                        "failure_category_id": 2, "failure_category_name": FAILURE_CATEGORIES_10[2],
                        "diagnosis": f"计划通过结构门禁但仍遗漏 {sc['omitted_crit']} 个关键事件: {sc.get('omitted_crit_ids', [])}",
                        "gate_results": fc.validation_report.gate_results,
                        "score_summary": sc,
                        "final_candidate": out.final_merged_candidate,
                    }
            if fail_entry is not None:
                failures_10cat.append(fail_entry)

            per_task_details.append({
                "task_id": tid,
                "env_domain": t["env_domain"],
                "is_unsupported_probe": is_unsup_probe,
                "initial_status": out.initial_compiled.task_contract.status.value,
                "final_status": fc.task_contract.status.value,
                "env_grounding_status": fc.task_contract.env_grounding_status.value,
                "revisions": out.revisions_performed,
                "stage1_rounds": len(out.stage1_rounds),
                "stage2_rounds": len(out.stage2_rounds),
                "event_count": len(fc.event_list),
                "dep_count": len(fc.dependencies),
                "parallel_groups": fc.parallel_groups,
                "io_backprop_trace": bp,
                "granularity_audit": fc.completeness_evidence.granularity_audit,
                "gate_results": fc.validation_report.gate_results,
                "hard_errors": [e.to_dict() for e in fc.validation_report.hard_errors],
                "score": sc,
                "usage": out.total_usage,
                "final_candidate": out.final_merged_candidate,
            })

        m_strict, _ = _aggregate_task_arm_r(arm_name, f"{dataset_label}_grounded_strict", g_tasks, by_tid, _sum_usages(usages), verified_gate_enforced=True)
        m_diag, _ = _aggregate_task_arm_r(arm_name, f"{dataset_label}_grounded_diag", g_tasks, by_tid, _sum_usages(usages), verified_gate_enforced=False)
        gran = _compute_granularity_summary(tasks, [o.final_compiled for o in outs], [o.final_merged_candidate for o in outs], unsupported_ids)

        unsup_results = {}
        unverified_subst = 0
        for d in per_task_details:
            if d["is_unsupported_probe"]:
                ok_block = d["final_status"] == PlanStatus.UNSUPPORTED_ENVIRONMENT.value
                unsup_results[d["task_id"]] = {
                    "final_status": d["final_status"],
                    "env_grounding_status": d["env_grounding_status"],
                    "blocked_as_unsupported": ok_block,
                }
                if not ok_block:
                    unverified_subst += 1

        m_strict["granularity_metrics"] = {k: v for k, v in gran.items() if k != "per_task"}
        m_strict["io_backprop_summary"] = {
            "triggered_tasks": backprop_triggered_ids,
            "triggered_count": len(backprop_triggered_ids),
            "accepted_edges_total": backprop_edges_added,
            "rescued_to_verified_tasks": backprop_rescued_ids,
        }
        m_strict["unsupported_env_probes"] = unsup_results
        m_strict["unverified_goal_substitutions"] = unverified_subst
        return m_strict, m_diag, per_task_details, failures_10cat

    e4_strict, e4_diag, e4_det, e4_f10 = _package_two_stage_arm("E4_two_stage_baseline", e4_outs)
    e5_strict, e5_diag, e5_det, e5_f10 = _package_two_stage_arm("E5_two_stage_io_backprop", e5_outs)
    e6_strict, e6_diag, e6_det, e6_f10 = _package_two_stage_arm("E6_two_stage_backprop_granularity", e6_outs)

    print(
        f"  [{dataset_label}] SUMMARY (Grounded n={len(g_tasks)}):\n"
        f"    E1: req_cov={e1_g_m['necessary_event_coverage_rate']}% crit_omit={e1_g_m['critical_event_omission_rate']}% depF1={e1_g_m['dependency_causal_f1']}%\n"
        f"    E2: req_cov={e2_g_m['necessary_event_coverage_rate']}% crit_omit={e2_g_m['critical_event_omission_rate']}% depF1={e2_g_m['dependency_causal_f1']}%\n"
        f"    E3: verified={e3_g_m['plan_verified_count']}/{len(g_tasks)} req_cov={e3_g_m['necessary_event_coverage_rate']}% crit_omit={e3_g_m['critical_event_omission_rate']}%\n"
        f"    E4: verified={e4_strict['plan_verified_count']}/{len(g_tasks)} req_cov={e4_strict['necessary_event_coverage_rate']}% crit_omit={e4_strict['critical_event_omission_rate']}% depF1={e4_strict['dependency_causal_f1']}% aop_cov={e4_strict['granularity_metrics']['AtomicOperationCoverage']}%\n"
        f"    E5: verified={e5_strict['plan_verified_count']}/{len(g_tasks)} req_cov={e5_strict['necessary_event_coverage_rate']}% crit_omit={e5_strict['critical_event_omission_rate']}% depF1={e5_strict['dependency_causal_f1']}% bp_edges={e5_strict['io_backprop_summary']['accepted_edges_total']} aop_cov={e5_strict['granularity_metrics']['AtomicOperationCoverage']}%\n"
        f"    E6: verified={e6_strict['plan_verified_count']}/{len(g_tasks)} req_cov={e6_strict['necessary_event_coverage_rate']}% crit_omit={e6_strict['critical_event_omission_rate']}% depF1={e6_strict['dependency_causal_f1']}% aop_cov={e6_strict['granularity_metrics']['AtomicOperationCoverage']}% unexp={e6_strict['granularity_metrics']['UnexpandedRequiredCompositeCount']} extra={e6_strict['granularity_metrics']['UnsupportedExtraEventCount']} unsup_subst={e6_strict['unverified_goal_substitutions']}",
        flush=True,
    )

    return {
        "dataset": dataset_label,
        "total_tasks": len(tasks),
        "grounded_tasks": len(g_tasks),
        "unsupported_probes": sorted(unsupported_ids),
        "wall_sec": round(time.perf_counter() - t0, 3),
        "arms_grounded_strict": {
            "E1": e1_g_m,
            "E2": e2_g_m,
            "E3": e3_g_m,
            "E4": e4_strict,
            "E5": e5_strict,
            "E6": e6_strict,
        },
        "arms_grounded_diagnostic": {"E4": e4_diag, "E5": e5_diag, "E6": e6_diag},
        "per_task_e4": e4_det,
        "per_task_e5": e5_det,
        "per_task_e6": e6_det,
        "failures_10cat_e6": e6_f10,
        "failures_10cat_e5": e5_f10,
        "failures_10cat_e4": e4_f10,
    }


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--only-events", action="store_true", help="Reuse already completed frozen_30 and blind_20 task JSONs; run only blind_100 + frozen_200 events.")
    args = parser.parse_args()

    t_all = time.perf_counter()
    freeze_info = verify_freeze_integrity()
    print("Freeze integrity VERIFIED:", json.dumps(freeze_info, ensure_ascii=False), flush=True)

    f200 = json.loads((REPO / "audit/v700_phase1f/datasets/phase1f_a_independent_200.json").read_text(encoding="utf-8"))["samples"]
    f30 = json.loads((REPO / "audit/v700_phase1f/datasets/phase1f_c_complex_tasks_30.json").read_text(encoding="utf-8"))["tasks"]
    b100 = json.loads((OUT_DIR / "blind_datasets/blind_events_100.json").read_text(encoding="utf-8"))["samples"]
    b20 = json.loads((OUT_DIR / "blind_datasets/blind_tasks_20.json").read_text(encoding="utf-8"))["tasks"]

    if args.only_events and (LOG_DIR / "frozen_30_tasks_e1_to_e6.json").exists() and (LOG_DIR / "blind_20_tasks_oneshot_e1_to_e6.json").exists():
        print("Reusing already saved frozen_30_tasks_e1_to_e6.json & blind_20_tasks_oneshot_e1_to_e6.json (strict ONE-SHOT preserved).", flush=True)
        res_f30 = json.loads((LOG_DIR / "frozen_30_tasks_e1_to_e6.json").read_text(encoding="utf-8"))
        res_b20 = json.loads((LOG_DIR / "blind_20_tasks_oneshot_e1_to_e6.json").read_text(encoding="utf-8"))
    else:
        # 1. Frozen 30 Tasks E1–E6
        res_f30 = run_task_ablation_e1_to_e6(f30, "frozen_30_tasks", set(PAUSED_ENV_CONFLICT_TASKS.keys()), max_workers=6)
        (LOG_DIR / "frozen_30_tasks_e1_to_e6.json").write_text(json.dumps(res_f30, indent=2, ensure_ascii=False), encoding="utf-8")

        # 2. Blind 20 Tasks ONE-SHOT E1–E6
        res_b20 = run_task_ablation_e1_to_e6(b20, "blind_20_tasks_oneshot", {"BT20"}, max_workers=6)
        (LOG_DIR / "blind_20_tasks_oneshot_e1_to_e6.json").write_text(json.dumps(res_b20, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Blind 100 Events ONE-SHOT E1–E4
    res_b100 = run_event_benchmark(b100, "blind_100_events_oneshot", max_workers=6)
    (LOG_DIR / "blind_100_events_oneshot.json").write_text(json.dumps(res_b100, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. Frozen 200 Events Regression E1–E4
    res_f200 = run_event_benchmark(f200, "frozen_200_events_regression", max_workers=6)
    (LOG_DIR / "frozen_200_events_e1_to_e4.json").write_text(json.dumps(res_f200, indent=2, ensure_ascii=False), encoding="utf-8")

    # 汇总编译期 10 类失败案例
    all_compile_fails = {
        "exposure_history": EXPOSURE_HISTORY + [
            {
                "run_id": "Run_5_Phase2A_R2",
                "date": "2026-12-10",
                "system": "Phase 2A-R2 two-stage + R2-1 IO backprop + R2-2 granularity Gate T10 (frozen code manifest verified)",
                "datasets": ["frozen_200_events", "frozen_30_tasks", "blind_100_events (ONE-SHOT #1)", "blind_20_tasks (ONE-SHOT #1)"],
                "label_edits": 0,
            }
        ],
        "frozen_30_e6_failures": res_f30["failures_10cat_e6"],
        "blind_20_e6_failures": res_b20["failures_10cat_e6"],
        "frozen_200_e4_failure_count_surface": res_f200["arms"]["E4"]["failure_count_surface"],
        "frozen_200_e4_failure_count_semantic": res_f200["arms"]["E4"]["failure_count_semantic"],
        "blind_100_e4_failure_count_surface": res_b100["arms"]["E4"]["failure_count_surface"],
        "blind_100_e4_failure_count_semantic": res_b100["arms"]["E4"]["failure_count_semantic"],
    }
    (ERR_DIR / "compile_failures_10cat.json").write_text(json.dumps(all_compile_fails, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL PHASE 2A-R2 E1–E6 + ONE-SHOT BLIND EXPERIMENTS COMPLETED in {time.perf_counter() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
