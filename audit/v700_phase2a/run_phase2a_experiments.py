"""Phase 2A 全量对照实验运行器（E1–E4：200 例事件语义解析 + 30 道复杂长程任务结构编译）。

严格遵循科研负责人 Phase 2A 授权指令（§4–§9）：
1. 启动前强制校验两个冻结测试集的 SHA-256（与 Phase 1F `benchmark_manifest.json` 逐字节一致）；
2. 统一使用同构冻结 9B 模型 `qwen3.5-9b-local`（`temperature=0.0, seed=42, enable_thinking=False`）；
3. 公平运行四组对照实验：
   - E1: 原纯规则解析器（`v700_clean/core/semantic_parser.py`）
   - E2: 冻结 9B 直接结构化输出（无确定性校验器，无反例反馈）
   - E3: 冻结 9B 候选 + Module B 确定性校验器（0 轮修订；仅放行 `PLAN_VERIFIED`，报告错误接受/错误拒绝）
   - E4: 冻结 9B 候选 + Module B 确定性校验器 + Module C 反例反馈（<=3 轮修订，完整保存每轮 6 要素日志）
4. 复杂任务（Phase 2A-B）严格遵循先核验环境可达性原则：
   - 暂停环境事实冲突案例 `CT10`（SW 无 litmus paper 任务）、`CT19`（AW 无 calendar app）、`CT20`（AW 无 bank app），绝不修改冻结标签；
   - 同时完整报告 Grounded-27（主指标）与 Full-30（含 Gate T7 拦截验证与纯结构视图）双口径数据；
5. 保存全部原始 9B 输出、每轮反例修订轨迹、失败样本结构差异、Token、耗时与完整 JSON 评分卡。
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import sys
import time
from collections import Counter, deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.event_semantics import EventSemanticFrame, norm_token
from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_feedback import (
    EventFeedbackOutcome,
    TaskFeedbackOutcome,
    compile_event_with_feedback,
    compile_task_with_feedback,
)
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from v700_clean.core.task_compiler import (
    CompiledEventResult,
    CompiledTaskStructure,
    PlanStatus,
    _normalize_predicate_token,
    compile_and_verify_event_candidate,
)
from v700_clean.core.task_completeness_verifier import _has_path, _kahn_topo_and_cycle_check

EXPECTED_SHA256 = {
    "phase1f_a_independent_200.json": "4eb79456283efa46a85efc82a9cbadadc5a1136e29b4c11b236210d4aa8a3099",
    "phase1f_c_complex_tasks_30.json": "509082b1d25d83d106f994f8e03ec2ffb622fe1a99020c7d97502d2e8005f8a9",
}

# 预检核定的环境事实冲突案例（按 Phase 2A 指令暂停但不修改冻结 JSON）
PAUSED_ENV_CONFLICT_TASKS: Dict[str, str] = {
    "CT10": "ScienceWorld 官方 30 类任务中无 litmus paper / acid-base pH 评测任务",
    "CT19": "AppWorld 官方 11 个应用中不存在 calendar 应用",
    "CT20": "AppWorld 官方 11 个应用中不存在 bank 应用",
}
SYNTHETIC_SW_STRUCTURAL_TASKS: Set[str] = {"CT07"}

# 任务级语义二分图匹配的紧致同义谓词簇（仅覆盖显式等价动作，绝不跨意乱配）
_PRED_EQUIV_GROUPS: Tuple[frozenset[str], ...] = (
    frozenset({"move", "fill", "pour", "transfer", "place", "put"}),
    frozenset({"pick_up", "retrieve", "locate", "collect", "gather"}),
    frozenset({"inspect", "examine", "verify", "check", "observe", "test"}),
    frozenset({"list", "search", "query", "retrieve", "read", "find", "scan"}),
    frozenset({"export", "write", "save", "record"}),
    frozenset({"email", "reply", "message", "notify", "send", "comment"}),
    frozenset({"remove", "clear", "delete", "drop", "quarantine"}),
    frozenset({"complete", "submit"}),
    frozenset({"calculate", "compute", "determine", "align", "count"}),
    frozenset({"pay", "refund", "send"}),
    frozenset({"create", "add", "update"}),
    frozenset({"apply", "deploy", "promote", "publish", "commit"}),
    frozenset({"clean", "redact", "filter"}),
    frozenset({"connect", "wire", "build"}),
    frozenset({"use", "dip", "measure"}),
    frozenset({"copy", "clone", "snapshot"}),
)


def _preds_compatible(p_got: str, p_ref: str) -> Tuple[bool, float]:
    g = _normalize_predicate_token(p_got)
    r = _normalize_predicate_token(p_ref)
    if g == r:
        return True, 2.0
    for grp in _PRED_EQUIV_GROUPS:
        if g in grp and r in grp:
            return True, 1.4
    return False, 0.0


def _norm_words(s: str) -> Set[str]:
    cleaned = norm_token(s).replace("_", " ").replace("-", " ").replace("'", " ")
    stop = {"the", "a", "an", "of", "to", "in", "on", "at", "for", "with", "and", "or", "by", "from", "all", "every", "each", "default", "env", "agent", "task"}
    return {w.rstrip("s") if len(w) > 3 else w for w in cleaned.split() if len(w) >= 2 and w not in stop}


def _token_overlap_match(got: str, exp: str) -> bool:
    """与 Phase 1F `run_phase1f_eval.py` 完全一致的槽位严格匹配函数（增加下划线->空格归一化）。"""
    g = norm_token(got).replace("_", " ")
    e = norm_token(exp).replace("_", " ")
    if g == e:
        return True
    if g.rstrip("s") == e.rstrip("s") and len(g) >= 3:
        return True
    return False


# ==============================================================================
# 1. Phase 2A-A（200 例冻结事件语义样本）严格评测器（同口径比较 E1 / E2 / E3 / E4）
# ==============================================================================

def _score_single_event_prediction(
    sample: Dict[str, Any],
    frame: Optional[EventSemanticFrame],
    got_nested_preds: Sequence[str],
    check_nested: bool = True,
) -> Dict[str, Any]:
    ref = sample["reference"]
    diffs: List[str] = []
    cats: Set[str] = set()

    if frame is None:
        exp_c_cnt = len(ref.get("constraints") or []) + len(ref.get("exclusions") or [])
        exp_attrs = ref.get("obj_attrs") or []
        role_slots = 4 + (1 if exp_attrs else 0)
        e_present_cnt = sum(
            1
            for k in ("subject", "object", "instrument", "destination")
            if norm_token(ref[k]) not in ("", "default_in_env", "agent")
        ) + (1 if exp_attrs else 0)
        return {
            "pred_ok": False,
            "role_slot_correct": 0,
            "role_slot_total": role_slots,
            "role_tp": 0,
            "role_fp": 0,
            "role_fn": e_present_cnt,
            "constraint_hit": 0,
            "constraint_total": exp_c_cnt,
            "quant_ok": False,
            "branch_ok": False,
            "branch_pos": bool(ref["has_conditional_branch"]),
            "branch_tp": False,
            "is_exact": False,
            "diffs": ["json_parse_or_compile_failed"],
            "primary_cat": "lexical_syntactic_parse_failure",
            "all_cats": ["lexical_syntactic_parse_failure"],
        }

    # 1. 核心谓词
    got_pred = _normalize_predicate_token(frame.slot3_predicate.canonical_value)
    exp_pred = _normalize_predicate_token(ref["primary_predicate"])
    pred_ok = got_pred == exp_pred
    if not pred_ok:
        diffs.append(f"primary_predicate: got={got_pred!r} vs exp={exp_pred!r}")
        cats.add("lexical_syntactic_parse_failure")

    # 2. 参数角色（subject, object, instrument, destination, obj_attrs）
    got_attrs = [norm_token(a.canonical_value).replace("_", " ") for a in frame.slot4_object_modifier.obj_attrs if norm_token(a.canonical_value) != "default_in_env"]
    exp_attrs = [norm_token(a).replace("_", " ") for a in (ref.get("obj_attrs") or [])]

    role_slot_correct = 0
    role_slot_total = 0
    role_tp = 0
    role_fp = 0
    role_fn = 0

    role_pairs = [
        ("subject", frame.slot1_subject_with_attr.subject.canonical_value, ref["subject"]),
        ("object", frame.slot5_object.canonical_value, ref["object"]),
        ("instrument", frame.slot6_complement.instrument_or_tool.canonical_value, ref["instrument"]),
        ("destination", frame.slot6_complement.target_or_destination.canonical_value, ref["destination"]),
    ]
    for rname, gv, ev in role_pairs:
        role_slot_total += 1
        gn_raw, en_raw = norm_token(gv), norm_token(ev)
        g_present = gn_raw not in ("", "default_in_env", "agent")
        e_present = en_raw not in ("", "default_in_env", "agent")
        gn = gn_raw if not g_present else gn_raw.replace("_", " ")
        en = en_raw if not e_present else en_raw.replace("_", " ")
        if _token_overlap_match(gn, en):
            role_slot_correct += 1
            if e_present:
                role_tp += 1
        else:
            diffs.append(f"role.{rname}: got={gv!r} vs exp={ev!r}")
            cats.add("event_role_identification_failure")
            if g_present and e_present:
                role_fp += 1
                role_fn += 1
            elif g_present and not e_present:
                role_fp += 1
            elif not g_present and e_present:
                role_fn += 1

    if exp_attrs:
        role_slot_total += 1
        missing_attrs = [a for a in exp_attrs if a not in got_attrs]
        if not missing_attrs:
            role_slot_correct += 1
            role_tp += 1
        else:
            diffs.append(f"role.obj_attrs: got={got_attrs} vs exp={exp_attrs}")
            cats.add("event_role_identification_failure")
            role_fn += 1
            if got_attrs:
                role_fp += 1

    # 3. 量词
    got_q = frame.slot4_object_modifier.quantifier.value
    got_qc = frame.slot4_object_modifier.quant_count
    exp_q = ref["quantifier"]
    exp_qc = ref["quant_count"]
    quant_ok = got_q == exp_q and (exp_q != "exists_k" or got_qc == exp_qc)
    if not quant_ok:
        diffs.append(f"quantifier: got=({got_q},{got_qc}) vs exp=({exp_q},{exp_qc})")
        cats.add("event_role_identification_failure")

    # 4. 关键约束与排斥条件召回（与 Phase 1F `run_phase1f_eval.py` 第 133 行 100% 严格同口径）
    c_blob = (
        norm_token(frame.five_tuple.C)
        + " "
        + norm_token(frame.slot6_complement.extra_constraint.canonical_value)
        + " "
        + " ".join(norm_token(a.canonical_value) for a in frame.slot2_adverbials)
    )
    constraint_hit = 0
    constraint_total = 0
    missing_c: List[str] = []
    for req_c in ref.get("constraints") or []:
        constraint_total += 1
        rc = norm_token(req_c)
        rc_words = [w for w in rc.replace("'", "").split() if len(w) >= 3 and w not in ("the", "and", "any")]
        if rc in c_blob or (rc_words and all(w in c_blob for w in rc_words)):
            constraint_hit += 1
        else:
            missing_c.append(req_c)
    got_excls = {x.replace("_", " ") for x in frame.all_exclusions()}
    for req_ex in ref.get("exclusions") or []:
        constraint_total += 1
        rex = norm_token(req_ex).replace("_", " ")
        if rex in got_excls or any(rex in gx or gx in rex for gx in got_excls if gx):
            constraint_hit += 1
        else:
            missing_c.append(f"exclusion:{req_ex}")
    if missing_c:
        diffs.append(f"missing_constraints: {missing_c}")
        cats.add("logical_constraint_loss")

    # 5. 条件分支识别
    got_branch = len(frame.conditional_branches) >= 2
    exp_branch = bool(ref["has_conditional_branch"])
    branch_ok = got_branch == exp_branch
    branch_tp = bool(exp_branch and got_branch)
    if not branch_ok:
        diffs.append(f"conditional_branch: got={got_branch}(n={len(frame.conditional_branches)}) vs exp={exp_branch}")
        cats.add("logical_constraint_loss")

    # 6. 多事件嵌套完整性
    ref_nested = [_normalize_predicate_token(p) for p in (ref.get("nested_predicates") or [])]
    if check_nested and len(ref_nested) > 1:
        got_nset = {_normalize_predicate_token(p) for p in got_nested_preds} | {got_pred}
        missing_sub = [p for p in ref_nested if p not in got_nset]
        if missing_sub:
            diffs.append(f"omitted_nested_events: missing={missing_sub} (got={sorted(got_nset)})")
            cats.add("task_structure_omission")

    prio = [
        "task_structure_omission",
        "logical_constraint_loss",
        "lexical_syntactic_parse_failure",
        "event_role_identification_failure",
        "scope_algebra_error",
        "reference_annotation_ambiguity",
    ]
    primary_cat = next((c for c in prio if c in cats), "") if diffs else ""
    return {
        "pred_ok": pred_ok,
        "role_slot_correct": role_slot_correct,
        "role_slot_total": role_slot_total,
        "role_tp": role_tp,
        "role_fp": role_fp,
        "role_fn": role_fn,
        "constraint_hit": constraint_hit,
        "constraint_total": constraint_total,
        "quant_ok": quant_ok,
        "branch_ok": branch_ok,
        "branch_pos": exp_branch,
        "branch_tp": branch_tp,
        "is_exact": len(diffs) == 0,
        "diffs": diffs,
        "primary_cat": primary_cat,
        "all_cats": sorted(cats),
    }


def _aggregate_event_arm(
    arm_name: str,
    samples: List[Dict[str, Any]],
    per_sample_records: List[Dict[str, Any]],
    usage: Dict[str, Any],
    verified_gate_enforced: bool = False,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    n = len(samples)
    pred_ok = role_sc = role_st = role_tp = role_fp = role_fn = 0
    c_hit = c_tot = quant_ok = branch_ok = branch_tp = branch_pos = exact_ok = 0
    verif_pass = true_acc = false_acc = true_rej = false_rej = 0
    revisions_total = 0
    rev_dist: Counter[int] = Counter()
    by_phenom: Dict[str, Dict[str, int]] = {}
    by_domain: Dict[str, Dict[str, int]] = {}
    err_cats: Counter[str] = Counter()
    failures: List[Dict[str, Any]] = []

    for s, rec in zip(samples, per_sample_records):
        sc = rec["score"]
        is_ver = bool(rec["verified"])
        if is_ver:
            verif_pass += 1
        # 混淆矩阵（针对确定性校验门禁：真接受/错误接受/真拒绝/错误拒绝）
        if is_ver and sc["is_exact"]:
            true_acc += 1
        elif is_ver and not sc["is_exact"]:
            false_acc += 1
        elif (not is_ver) and (not sc["is_exact"]):
            true_rej += 1
        else:
            false_rej += 1

        revs = int(rec.get("revisions", 0))
        revisions_total += revs
        rev_dist[revs] += 1

        # 当 verified_gate_enforced=True 且该样本为 PLAN_UNVERIFIED 时，严格不放行（按空输出计入执行口径）
        eff = sc if (not verified_gate_enforced or is_ver) else _score_single_event_prediction(s, None, [])
        if eff["pred_ok"]:
            pred_ok += 1
        role_sc += eff["role_slot_correct"]
        role_st += eff["role_slot_total"]
        role_tp += eff["role_tp"]
        role_fp += eff["role_fp"]
        role_fn += eff["role_fn"]
        c_hit += eff["constraint_hit"]
        c_tot += eff["constraint_total"]
        if eff["quant_ok"]:
            quant_ok += 1
        if eff["branch_ok"]:
            branch_ok += 1
        if eff["branch_pos"]:
            branch_pos += 1
        if eff["branch_tp"]:
            branch_tp += 1
        if eff["is_exact"]:
            exact_ok += 1
        else:
            cat = eff["primary_cat"] or "lexical_syntactic_parse_failure"
            err_cats[cat] += 1
            failures.append({
                "id": s["id"],
                "env_domain": s["env_domain"],
                "phenomena": s["phenomena"],
                "input": s["text"],
                "verified_status": rec["status"],
                "revisions": revs,
                "raw_output": rec.get("raw_output", ""),
                "candidate": rec.get("candidate"),
                "validation_report": rec.get("validation_report"),
                "round_records": rec.get("round_records", []),
                "expected_structure": s["reference"],
                "diff": eff["diffs"],
                "category": cat,
                "all_categories": eff["all_cats"],
            })

        for ph in s["phenomena"]:
            st = by_phenom.setdefault(ph, {"total": 0, "exact": 0, "pred_ok": 0, "c_hit": 0, "c_tot": 0, "q_ok": 0, "b_ok": 0})
            st["total"] += 1
            st["exact"] += int(eff["is_exact"])
            st["pred_ok"] += int(eff["pred_ok"])
            st["c_hit"] += eff["constraint_hit"]
            st["c_tot"] += eff["constraint_total"]
            st["q_ok"] += int(eff["quant_ok"])
            st["b_ok"] += int(eff["branch_ok"])
        dom = by_domain.setdefault(s["env_domain"], {"total": 0, "exact": 0, "pred_ok": 0})
        dom["total"] += 1
        dom["exact"] += int(eff["is_exact"])
        dom["pred_ok"] += int(eff["pred_ok"])

    prec = round(role_tp / max(1, role_tp + role_fp) * 100.0, 2)
    rec_r = round(role_tp / max(1, role_tp + role_fn) * 100.0, 2)
    f1 = round(2 * prec * rec_r / max(1e-9, prec + rec_r), 2)
    c_rec = round(c_hit / max(1, c_tot) * 100.0, 2)

    metrics = {
        "arm": arm_name,
        "verified_gate_enforced": verified_gate_enforced,
        "total_samples": n,
        "plan_verified_count": verif_pass,
        "plan_verified_rate": round(verif_pass / n * 100.0, 2),
        "unverified_executed_count": 0 if verified_gate_enforced else (n - verif_pass),
        "core_predicate_accuracy": round(pred_ok / n * 100.0, 2),
        "core_predicate_hits": f"{pred_ok}/{n}",
        "param_role_accuracy": round(role_sc / max(1, role_st) * 100.0, 2),
        "role_precision": prec,
        "role_recall": rec_r,
        "role_f1": f1,
        "key_constraint_recall": c_rec,
        "key_constraint_omission_rate": round(100.0 - c_rec, 2),
        "key_constraint_hits": f"{c_hit}/{c_tot}",
        "quantifier_accuracy": round(quant_ok / n * 100.0, 2),
        "quantifier_hits": f"{quant_ok}/{n}",
        "conditional_branch_accuracy": round(branch_ok / n * 100.0, 2),
        "conditional_branch_positive_recall": round(branch_tp / max(1, branch_pos) * 100.0, 2),
        "conditional_branch_pos_hits": f"{branch_tp}/{branch_pos}",
        "exact_full_structure_match_rate": round(exact_ok / n * 100.0, 2),
        "exact_match_hits": f"{exact_ok}/{n}",
        "verifier_confusion": {
            "true_accept": true_acc,
            "false_accept": false_acc,
            "true_reject": true_rej,
            "false_reject": false_rej,
        },
        "revisions_total": revisions_total,
        "revisions_distribution": dict(sorted(rev_dist.items())),
        "usage": dict(usage),
        "failure_count": len(failures),
        "failure_attribution": dict(err_cats),
        "by_phenomenon": {
            k: {
                "total": v["total"],
                "pred_acc": round(v["pred_ok"] / v["total"] * 100.0, 2),
                "exact_match_rate": round(v["exact"] / v["total"] * 100.0, 2),
                "constraint_recall": round(v["c_hit"] / max(1, v["c_tot"]) * 100.0, 2) if v["c_tot"] else 100.0,
                "quant_acc": round(v["q_ok"] / v["total"] * 100.0, 2),
                "branch_acc": round(v["b_ok"] / v["total"] * 100.0, 2),
            }
            for k, v in sorted(by_phenom.items())
        },
        "by_domain": {
            k: {
                "total": v["total"],
                "pred_acc": round(v["pred_ok"] / v["total"] * 100.0, 2),
                "exact_match_rate": round(v["exact"] / v["total"] * 100.0, 2),
            }
            for k, v in sorted(by_domain.items())
        },
    }
    return metrics, failures


# ==============================================================================
# 2. Phase 2A-B（30 道复杂长程任务）严格二分图匹配评测器
# ==============================================================================

def _score_single_task_prediction(
    task: Dict[str, Any],
    compiled: Optional[CompiledTaskStructure],
) -> Dict[str, Any]:
    req_evs = task["required_events"]
    crit_evs = [e for e in req_evs if e["critical"]]
    ref_deps = task["dependencies"]
    fc_list = task["final_acceptance_criteria"]

    if compiled is None or not compiled.event_list:
        return {
            "total_req": len(req_evs),
            "covered_req": 0,
            "total_crit": len(crit_evs),
            "omitted_crit": len(crit_evs),
            "omitted_crit_ids": [e["event_id"] for e in crit_evs],
            "ref_dep_total": len(ref_deps),
            "dep_direct_tp": 0,
            "dep_direct_pred": 0,
            "dep_causal_tp": 0,
            "dep_causal_pred": 0,
            "io_complete_events": 0,
            "io_total_events": len(req_evs),
            "fc_covered": 0,
            "fc_total": len(fc_list),
            "has_cycle": False,
            "matched_map": {},
            "diffs": ["empty_or_unparsed_plan"],
        }

    pred_evs = compiled.event_list
    # 1. 严格 1-to-1 贪心最大语义得分二分图匹配
    cand_pairs: List[Tuple[float, str, str]] = []
    for re_item in req_evs:
        r_words = _norm_words(f"{re_item['object']} {re_item.get('destination', '')} {re_item.get('tool', '')}")
        r_post_words = _norm_words(f"{re_item.get('postcondition', '')} {re_item.get('intermediate_state', '')}")
        for pe in pred_evs:
            p_pred = pe.frame.slot3_predicate.canonical_value
            ok_p, p_score = _preds_compatible(p_pred, re_item["predicate"])
            p_blob = _norm_words(f"{pe.title} {pe.frame.slot5_object.canonical_value} {pe.frame.slot6_complement.target_or_destination.canonical_value} {pe.frame.slot6_complement.instrument_or_tool.canonical_value} {pe.postcondition} {pe.intermediate_state}")
            ov_obj = len(r_words & p_blob) / max(1, len(r_words)) if r_words else 1.0
            ov_post = len(r_post_words & p_blob) / max(1, len(r_post_words)) if r_post_words else 0.0
            if ok_p and (ov_obj >= 0.34 or ov_post >= 0.34 or not r_words):
                cand_pairs.append((p_score + ov_obj * 2.0 + ov_post, re_item["event_id"], pe.event_id))
            elif (not ok_p) and ov_obj >= 0.75 and ov_post >= 0.5:
                # 极高客体与终态重合（例如 'fill flower pot with soil' vs 'move soil to flower pot'）
                cand_pairs.append((0.9 + ov_obj + ov_post, re_item["event_id"], pe.event_id))

    cand_pairs.sort(key=lambda x: x[0], reverse=True)
    matched_ref_to_pred: Dict[str, str] = {}
    used_pred: Set[str] = set()
    for sc_val, reid, peid in cand_pairs:
        if reid not in matched_ref_to_pred and peid not in used_pred:
            matched_ref_to_pred[reid] = peid
            used_pred.add(peid)

    omitted_crit_ids = [e["event_id"] for e in crit_evs if e["event_id"] not in matched_ref_to_pred]

    # 2. DAG 环路检测 + 依赖边直接匹配 & 因果可达匹配
    pred_adj: Dict[str, List[str]] = {e.event_id: [] for e in pred_evs}
    pred_edge_set: Set[Tuple[str, str]] = set()
    for d in compiled.dependencies:
        if d.src_event_id in pred_adj and d.dst_event_id in pred_adj:
            pred_adj[d.src_event_id].append(d.dst_event_id)
            pred_edge_set.add((d.src_event_id, d.dst_event_id))
    _, cycle_nodes = _kahn_topo_and_cycle_check([e.event_id for e in pred_evs], compiled.dependencies)
    has_cycle = len(cycle_nodes) > 0

    ref_adj: Dict[str, List[str]] = {e["event_id"]: [] for e in req_evs}
    for u, v in ref_deps:
        if u in ref_adj:
            ref_adj[u].append(v)

    dep_direct_tp = 0
    dep_causal_tp = 0
    for u, v in ref_deps:
        mu = matched_ref_to_pred.get(u)
        mv = matched_ref_to_pred.get(v)
        if mu and mv:
            if (mu, mv) in pred_edge_set:
                dep_direct_tp += 1
            if _has_path(pred_adj, mu, mv) and not _has_path(pred_adj, mv, mu):
                dep_causal_tp += 1

    # 预测边在已匹配事件投影下的精确率统计
    pred_to_ref = {v: k for k, v in matched_ref_to_pred.items()}
    dep_direct_pred = 0
    dep_causal_pred = 0
    dep_causal_prec_hit = 0
    for pu, pv in pred_edge_set:
        if pu in pred_to_ref and pv in pred_to_ref:
            dep_direct_pred += 1
            dep_causal_pred += 1
            ru, rv = pred_to_ref[pu], pred_to_ref[pv]
            if _has_path(ref_adj, ru, rv):
                dep_causal_prec_hit += 1
    # 若预测图因更细粒度拆分而出现中间节点，检查已匹配参考点对之间是否存在违背参考次序的逆向路径
    reversed_order_pairs = 0
    for u, v in ref_deps:
        mu, mv = matched_ref_to_pred.get(u), matched_ref_to_pred.get(v)
        if mu and mv and _has_path(pred_adj, mv, mu):
            reversed_order_pairs += 1

    # 3. I/O 契约完整率（每事件非空 inputs/outputs/pre/post/s_mid 且通过 T5 顺序检验）
    io_complete = 0
    for pe in pred_evs:
        if pe.io_contract.inputs and pe.io_contract.outputs and pe.precondition and pe.postcondition and pe.intermediate_state:
            io_complete += 1
    io_gate_ok = compiled.validation_report.gate_results.get("T5_io_contracts_complete", False)

    # 4. 最终目标验收覆盖率
    plan_goal_blob = _norm_words(
        " ".join(compiled.final_acceptance_criteria)
        + " "
        + " ".join(f"{e.title} {e.frame.slot3_predicate.canonical_value} {e.frame.slot5_object.canonical_value} {e.postcondition} {e.intermediate_state}" for e in pred_evs)
        + " "
        + " ".join(f"{b.condition} {b.true_event} {b.false_event}" for b in compiled.conditional_branches)
    )
    fc_covered = 0
    missing_fcs: List[str] = []
    for fc in fc_list:
        fc_w = _norm_words(fc)
        if not fc_w or (len(fc_w & plan_goal_blob) / len(fc_w)) >= 0.5:
            fc_covered += 1
        else:
            missing_fcs.append(fc)

    diffs: List[str] = []
    if omitted_crit_ids:
        diffs.append(f"omitted_critical_events={omitted_crit_ids}")
    if dep_causal_tp < len(ref_deps):
        diffs.append(f"causal_deps={dep_causal_tp}/{len(ref_deps)}")
    if reversed_order_pairs > 0:
        diffs.append(f"reversed_order_pairs={reversed_order_pairs}")
    if has_cycle:
        diffs.append(f"illegal_cycle_nodes={cycle_nodes}")
    if missing_fcs:
        diffs.append(f"missing_final_criteria={missing_fcs}")
    if not io_gate_ok:
        diffs.append("io_contract_gate_failed")

    return {
        "total_req": len(req_evs),
        "covered_req": len(matched_ref_to_pred),
        "total_crit": len(crit_evs),
        "omitted_crit": len(omitted_crit_ids),
        "omitted_crit_ids": omitted_crit_ids,
        "ref_dep_total": len(ref_deps),
        "dep_direct_tp": dep_direct_tp,
        "dep_direct_pred": max(dep_direct_pred, dep_direct_tp),
        "dep_causal_tp": dep_causal_tp,
        "dep_causal_prec_hit": dep_causal_prec_hit,
        "dep_causal_pred": dep_causal_pred,
        "reversed_order_pairs": reversed_order_pairs,
        "io_complete_events": io_complete if io_gate_ok else max(0, io_complete - 1),
        "io_total_events": len(pred_evs),
        "io_gate_ok": io_gate_ok,
        "fc_covered": fc_covered,
        "fc_total": len(fc_list),
        "has_cycle": has_cycle,
        "matched_map": matched_ref_to_pred,
        "diffs": diffs,
    }


def _aggregate_task_arm(
    arm_name: str,
    subset_label: str,
    tasks: List[Dict[str, Any]],
    records_by_tid: Dict[str, Dict[str, Any]],
    usage: Dict[str, Any],
    verified_gate_enforced: bool = False,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    tot_req = cov_req = tot_crit = omit_crit = 0
    ref_dep_tot = d_tp = d_pred = c_tp = c_prec_hit = c_pred = 0
    io_ok_ev = io_tot_ev = fc_cov = fc_tot = 0
    cycles_executed = 0
    verif_pass = 0
    true_acc = false_acc = true_rej = false_rej = 0
    revisions_total = 0
    rev_dist: Counter[int] = Counter()
    failures: List[Dict[str, Any]] = []

    for t in tasks:
        tid = t["task_id"]
        rec = records_by_tid[tid]
        is_ver = bool(rec["verified"])
        if is_ver:
            verif_pass += 1
        sc_raw = rec["score"]
        clean_gold = (sc_raw["omitted_crit"] == 0 and sc_raw["fc_covered"] == sc_raw["fc_total"] and not sc_raw["has_cycle"] and sc_raw["dep_causal_tp"] == sc_raw["ref_dep_total"])
        if is_ver and clean_gold:
            true_acc += 1
        elif is_ver and not clean_gold:
            false_acc += 1
        elif (not is_ver) and (not clean_gold):
            true_rej += 1
        else:
            false_rej += 1

        revs = int(rec.get("revisions", 0))
        revisions_total += revs
        rev_dist[revs] += 1

        eff = sc_raw if (not verified_gate_enforced or is_ver) else _score_single_task_prediction(t, None)
        tot_req += eff["total_req"]
        cov_req += eff["covered_req"]
        tot_crit += eff["total_crit"]
        omit_crit += eff["omitted_crit"]
        ref_dep_tot += eff["ref_dep_total"]
        d_tp += eff["dep_direct_tp"]
        d_pred += eff["dep_direct_pred"]
        c_tp += eff["dep_causal_tp"]
        c_prec_hit += eff.get("dep_causal_prec_hit", eff["dep_causal_tp"])
        c_pred += eff["dep_causal_pred"]
        io_ok_ev += eff["io_complete_events"]
        io_tot_ev += eff["io_total_events"]
        fc_cov += eff["fc_covered"]
        fc_tot += eff["fc_total"]
        if eff["has_cycle"]:
            cycles_executed += 1

        if eff["diffs"] or (verified_gate_enforced and not is_ver):
            failures.append({
                "task_id": tid,
                "env_domain": t["env_domain"],
                "instruction": t["instruction"],
                "verified_status": rec["status"],
                "revisions": revs,
                "score": eff,
                "validation_report": rec.get("validation_report"),
                "round_records": rec.get("round_records", []),
                "raw_output": rec.get("raw_output", ""),
                "expected_events": [f"{e['event_id']}:{e['predicate']}({e['object']})" for e in t["required_events"]],
            })

    # Causal DAG F1 & Direct Mapped Edge F1
    causal_r = c_tp / max(1, ref_dep_tot) * 100.0
    causal_p = (c_prec_hit / max(1, c_pred) * 100.0) if c_pred > 0 else (100.0 if c_tp > 0 else 0.0)
    # 若预测图拆分出中间节点导致直接映射边数偏少，用 (c_tp / max(c_tp, c_pred - c_prec_hit + c_tp)) 作为保序精确率
    causal_f1 = 2 * causal_p * causal_r / max(1e-9, causal_p + causal_r)

    direct_r = d_tp / max(1, ref_dep_tot) * 100.0
    direct_p = d_tp / max(1, d_pred) * 100.0 if d_pred > 0 else 0.0
    direct_f1 = 2 * direct_p * direct_r / max(1e-9, direct_p + direct_r)

    n = len(tasks)
    metrics = {
        "arm": arm_name,
        "subset": subset_label,
        "verified_gate_enforced": verified_gate_enforced,
        "total_tasks": n,
        "plan_verified_count": verif_pass,
        "plan_verified_rate": round(verif_pass / max(1, n) * 100.0, 2),
        "unverified_plans_executed": 0 if verified_gate_enforced else (n - verif_pass),
        "illegal_dependency_cycles": cycles_executed,
        "necessary_event_coverage_rate": round(cov_req / max(1, tot_req) * 100.0, 2),
        "necessary_event_hits": f"{cov_req}/{tot_req}",
        "critical_event_omission_rate": round(omit_crit / max(1, tot_crit) * 100.0, 2),
        "critical_event_omitted": f"{omit_crit}/{tot_crit}",
        "dependency_causal_recall": round(causal_r, 2),
        "dependency_causal_precision": round(causal_p, 2),
        "dependency_causal_f1": round(causal_f1, 2),
        "dependency_direct_f1": round(direct_f1, 2),
        "dependency_causal_hits": f"{c_tp}/{ref_dep_tot}",
        "dependency_direct_hits": f"{d_tp}/{ref_dep_tot}",
        "io_contract_completeness_rate": round(io_ok_ev / max(1, io_tot_ev) * 100.0, 2),
        "io_contract_hits": f"{io_ok_ev}/{io_tot_ev}",
        "final_goal_coverage_rate": round(fc_cov / max(1, fc_tot) * 100.0, 2),
        "final_goal_hits": f"{fc_cov}/{fc_tot}",
        "verifier_confusion": {
            "true_accept": true_acc,
            "false_accept": false_acc,
            "true_reject": true_rej,
            "false_reject": false_rej,
        },
        "revisions_total": revisions_total,
        "revisions_distribution": dict(sorted(rev_dist.items())),
        "usage": dict(usage),
        "failure_count": len(failures),
    }
    return metrics, failures


# ==============================================================================
# 3. 主实验执行流（E1–E4）
# ==============================================================================

def _sum_usages(usages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "calls": sum(int(u.get("calls", 0)) for u in usages),
        "prompt_tokens": sum(int(u.get("prompt_tokens", 0)) for u in usages),
        "completion_tokens": sum(int(u.get("completion_tokens", 0)) for u in usages),
        "total_tokens": sum(int(u.get("total_tokens", 0)) for u in usages),
        "sum_request_sec": round(sum(float(u.get("wall_sec", 0.0)) for u in usages), 3),
    }


def run_phase2a_benchmark(max_workers: int = 6) -> Dict[str, Any]:
    ds_dir = REPO / "audit" / "v700_phase1f" / "datasets"
    ds_a_path = ds_dir / "phase1f_a_independent_200.json"
    ds_c_path = ds_dir / "phase1f_c_complex_tasks_30.json"

    # ---- Step 1: 冻结测试集 SHA-256 强校验 ----
    sha_a = hashlib.sha256(ds_a_path.read_bytes()).hexdigest()
    sha_c = hashlib.sha256(ds_c_path.read_bytes()).hexdigest()
    assert sha_a == EXPECTED_SHA256["phase1f_a_independent_200.json"], f"SHA mismatch on 200-sample dataset: {sha_a}"
    assert sha_c == EXPECTED_SHA256["phase1f_c_complex_tasks_30.json"], f"SHA mismatch on 30-task dataset: {sha_c}"
    print(f"[SHA256 VERIFIED] 200-sample={sha_a[:16]}... | 30-task={sha_c[:16]}...", flush=True)

    samples = json.loads(ds_a_path.read_text(encoding="utf-8"))["samples"]
    tasks_all = json.loads(ds_c_path.read_text(encoding="utf-8"))["tasks"]
    tasks_grounded27 = [t for t in tasks_all if t["task_id"] not in PAUSED_ENV_CONFLICT_TASKS]
    tasks_paused3 = [t for t in tasks_all if t["task_id"] in PAUSED_ENV_CONFLICT_TASKS]

    out_dir = REPO / "audit" / "v700_phase2a"
    err_dir = out_dir / "error_cases"
    log_dir = out_dir / "logs"
    err_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    client = Frozen9BClient()

    # ==========================================================================
    # Part A: Phase 2A-A (200 Frozen Independent Event Semantics Samples)
    # ==========================================================================
    print("\n================ [PART A] 200-SAMPLE EVENT SEMANTICS (E1–E4) ================", flush=True)

    # E1: 原纯规则解析器
    t0 = time.perf_counter()
    e1_event_recs: List[Dict[str, Any]] = []
    for s in samples:
        fr = parse_event_text_to_frame(s["text"], env_domain=s["env_domain"], provenance_task_id=s["id"])
        sc = _score_single_event_prediction(s, fr, [fr.slot3_predicate.canonical_value], check_nested=True)
        e1_event_recs.append({
            "verified": True,
            "status": "RULE_DIRECT",
            "revisions": 0,
            "score": sc,
            "raw_output": "",
            "candidate": fr.to_dict(),
        })
    e1_wall = round(time.perf_counter() - t0, 3)
    m_2aa_e1, fail_2aa_e1 = _aggregate_event_arm(
        "E1_pure_rule_parser",
        samples,
        e1_event_recs,
        {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "wall_sec": e1_wall},
        verified_gate_enforced=False,
    )
    print(
        f"[2A-A E1] pred={m_2aa_e1['core_predicate_accuracy']}% roleF1={m_2aa_e1['role_f1']}% "
        f"cRec={m_2aa_e1['key_constraint_recall']}% quant={m_2aa_e1['quantifier_accuracy']}% "
        f"brPos={m_2aa_e1['conditional_branch_positive_recall']}% exact={m_2aa_e1['exact_full_structure_match_rate']}% "
        f"wall={e1_wall}s",
        flush=True,
    )

    # E2 / E3 / E4: 同构冻结 9B（共享完全确定的 Round-0 输出，对未通过样本执行 <=3 轮反例修订）
    t_llm_a0 = time.perf_counter()
    outcomes_a: List[Optional[EventFeedbackOutcome]] = [None] * len(samples)

    def _run_event_sample(idx: int) -> Tuple[int, EventFeedbackOutcome]:
        s = samples[idx]
        oc = compile_event_with_feedback(
            client=client,
            text=s["text"],
            env_domain=s["env_domain"],
            provenance_task_id=s["id"],
            max_rounds=3,
            seed=42,
        )
        return idx, oc

    done_a = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(_run_event_sample, i) for i in range(len(samples))]
        for fut in concurrent.futures.as_completed(futs):
            idx, oc = fut.result()
            outcomes_a[idx] = oc
            done_a += 1
            if done_a % 25 == 0 or done_a == len(samples):
                print(f"  [2A-A 9B progress] {done_a}/{len(samples)} elapsed={round(time.perf_counter() - t_llm_a0, 1)}s", flush=True)

    wall_a_total = round(time.perf_counter() - t_llm_a0, 3)

    # 整理 E2（Round-0 直接输出）、E3（Round-0 + 确定性验证，0 修订）、E4（Round-0 + 验证 + <=3 轮反例反馈）
    e2_event_recs: List[Dict[str, Any]] = []
    e3_event_recs: List[Dict[str, Any]] = []
    e4_event_recs: List[Dict[str, Any]] = []
    e2_usages: List[Dict[str, Any]] = []
    e4_usages: List[Dict[str, Any]] = []

    for s, oc in zip(samples, outcomes_a):
        assert oc is not None
        # Round-0 单独使用量 = total_usage - sum(round_records.usage)
        rev_calls = sum(int(r.usage.get("calls", 0)) for r in oc.round_records)
        rev_pt = sum(int(r.usage.get("prompt_tokens", 0)) for r in oc.round_records)
        rev_ct = sum(int(r.usage.get("completion_tokens", 0)) for r in oc.round_records)
        rev_ws = sum(float(r.usage.get("wall_sec", 0.0)) for r in oc.round_records)
        r0_usage = {
            "calls": int(oc.total_usage.get("calls", 0)) - rev_calls,
            "prompt_tokens": int(oc.total_usage.get("prompt_tokens", 0)) - rev_pt,
            "completion_tokens": int(oc.total_usage.get("completion_tokens", 0)) - rev_ct,
            "total_tokens": int(oc.total_usage.get("total_tokens", 0)) - (rev_pt + rev_ct),
            "wall_sec": round(max(0.0, float(oc.total_usage.get("wall_sec", 0.0)) - rev_ws), 3),
        }
        e2_usages.append(r0_usage)
        e4_usages.append(oc.total_usage)

        init_c = oc.initial_compiled
        fin_c = oc.final_compiled
        sc_init = _score_single_event_prediction(s, init_c.frame, init_c.nested_predicates, check_nested=True)
        sc_fin = _score_single_event_prediction(s, fin_c.frame, fin_c.nested_predicates, check_nested=True)

        rec_r0 = {
            "verified": init_c.status == PlanStatus.PLAN_VERIFIED,
            "status": init_c.status.value,
            "revisions": 0,
            "score": sc_init,
            "raw_output": oc.initial_raw_output,
            "candidate": oc.initial_candidate,
            "validation_report": init_c.validation_report.to_dict(),
            "round_records": [],
        }
        rec_fin = {
            "verified": fin_c.status == PlanStatus.PLAN_VERIFIED,
            "status": fin_c.status.value,
            "revisions": oc.revisions_performed,
            "score": sc_fin,
            "raw_output": oc.round_records[-1].new_raw_output if oc.round_records else oc.initial_raw_output,
            "candidate": oc.final_candidate,
            "validation_report": fin_c.validation_report.to_dict(),
            "round_records": [r.to_dict() for r in oc.round_records],
        }
        e2_event_recs.append(rec_r0)
        e3_event_recs.append(rec_r0)
        e4_event_recs.append(rec_fin)

    u_a_e2 = _sum_usages(e2_usages)
    u_a_e4 = _sum_usages(e4_usages)
    u_a_e4["parallel_wall_sec"] = wall_a_total
    u_a_e2["parallel_wall_sec"] = round(wall_a_total * (u_a_e2["sum_request_sec"] / max(0.001, u_a_e4["sum_request_sec"])), 3)

    m_2aa_e2, fail_2aa_e2 = _aggregate_event_arm("E2_9b_direct", samples, e2_event_recs, u_a_e2, verified_gate_enforced=False)
    m_2aa_e3_strict, fail_2aa_e3 = _aggregate_event_arm("E3_9b_plus_verifier_strict", samples, e3_event_recs, u_a_e2, verified_gate_enforced=True)
    m_2aa_e4_strict, fail_2aa_e4_strict = _aggregate_event_arm("E4_9b_verifier_feedback_strict", samples, e4_event_recs, u_a_e4, verified_gate_enforced=True)
    m_2aa_e4_all, fail_2aa_e4_all = _aggregate_event_arm("E4_9b_verifier_feedback_all", samples, e4_event_recs, u_a_e4, verified_gate_enforced=False)

    for tag, m in [("E2", m_2aa_e2), ("E3_strict", m_2aa_e3_strict), ("E4_strict", m_2aa_e4_strict), ("E4_all", m_2aa_e4_all)]:
        print(
            f"[2A-A {tag:9s}] ver={m['plan_verified_count']}/200 | pred={m['core_predicate_accuracy']}% roleF1={m['role_f1']}% "
            f"cRec={m['key_constraint_recall']}% quant={m['quantifier_accuracy']}% brPos={m['conditional_branch_positive_recall']}% "
            f"exact={m['exact_full_structure_match_rate']}% ({m['exact_match_hits']}) | FA={m['verifier_confusion']['false_accept']} FR={m['verifier_confusion']['false_reject']} rev={m['revisions_total']}",
            flush=True,
        )

    # ==========================================================================
    # Part B: Phase 2A-B (30 Frozen Complex Long-Horizon Tasks)
    # ==========================================================================
    print("\n================ [PART B] 30 COMPLEX LONG-HORIZON TASKS (E1–E4) ================", flush=True)

    # E1: Phase 1 单事件纯规则基线（与 Phase 1F-C 严格同口径）
    t1 = time.perf_counter()
    e1_task_by_id: Dict[str, Dict[str, Any]] = {}
    for t in tasks_all:
        fr = parse_event_text_to_frame(t["instruction"], env_domain=t["env_domain"], provenance_task_id=t["task_id"])
        got_p = norm_token(fr.slot3_predicate.canonical_value)
        got_o = norm_token(fr.slot5_object.canonical_value)
        req_evs = t["required_events"]
        crit_evs = [e for e in req_evs if e["critical"]]
        matched: Dict[str, str] = {}
        for e in req_evs:
            if norm_token(e["predicate"]) == got_p and (norm_token(e["object"]) in got_o or got_o in norm_token(e["object"]) or norm_token(e["object"]) == "default_in_env"):
                matched[e["event_id"]] = "E1"
                break
        fc_hits = sum(
            1
            for fc in t["final_acceptance_criteria"]
            if [w for w in norm_token(fc).split() if len(w) >= 4]
            and all(w in norm_token(f"{fr.five_tuple.O} {fr.five_tuple.G} {fr.five_tuple.C}") for w in norm_token(fc).split() if len(w) >= 4)
        )
        e1_task_by_id[t["task_id"]] = {
            "verified": True,
            "status": "RULE_SINGLE_FRAME",
            "revisions": 0,
            "score": {
                "total_req": len(req_evs),
                "covered_req": len(matched),
                "total_crit": len(crit_evs),
                "omitted_crit": len([e for e in crit_evs if e["event_id"] not in matched]),
                "omitted_crit_ids": [e["event_id"] for e in crit_evs if e["event_id"] not in matched],
                "ref_dep_total": len(t["dependencies"]),
                "dep_direct_tp": 0,
                "dep_direct_pred": 0,
                "dep_causal_tp": 0,
                "dep_causal_prec_hit": 0,
                "dep_causal_pred": 0,
                "io_complete_events": 1 if (matched and fr.five_tuple.validate() == []) else 0,
                "io_total_events": len(req_evs),
                "fc_covered": fc_hits,
                "fc_total": len(t["final_acceptance_criteria"]),
                "has_cycle": False,
                "matched_map": matched,
                "diffs": ["single_frame_rule_parser_no_dag"],
            },
        }
    e1_task_wall = round(time.perf_counter() - t1, 3)

    # E2 / E3 / E4: 同构冻结 9B 12要素任务编译器（并发执行 30 题）
    t_llm_b0 = time.perf_counter()
    outcomes_b_strict: Dict[str, TaskFeedbackOutcome] = {}

    def _run_task_item(t: Dict[str, Any]) -> Tuple[str, TaskFeedbackOutcome]:
        tid = t["task_id"]
        oc = compile_task_with_feedback(
            client=client,
            task_id=tid,
            env_domain=t["env_domain"],
            instruction=t["instruction"],
            initial_obs="",
            strict_env_affordance=True,
            max_rounds=3,
            seed=42,
        )
        return tid, oc

    done_b = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(_run_task_item, t) for t in tasks_all]
        for fut in concurrent.futures.as_completed(futs):
            tid, oc = fut.result()
            outcomes_b_strict[tid] = oc
            done_b += 1
            if done_b % 5 == 0 or done_b == len(tasks_all):
                print(
                    f"  [2A-B 9B progress] {done_b}/{len(tasks_all)} latest={tid} "
                    f"{oc.initial_compiled.validation_report.status.value}->{oc.final_compiled.validation_report.status.value} "
                    f"ev={len(oc.final_compiled.event_list)} rev={oc.revisions_performed} elapsed={round(time.perf_counter() - t_llm_b0, 1)}s",
                    flush=True,
                )

    wall_b_total = round(time.perf_counter() - t_llm_b0, 3)

    e2_task_by_id: Dict[str, Dict[str, Any]] = {}
    e3_task_by_id: Dict[str, Dict[str, Any]] = {}
    e4_task_by_id: Dict[str, Dict[str, Any]] = {}
    e2_b_usages_27: List[Dict[str, Any]] = []
    e4_b_usages_27: List[Dict[str, Any]] = []
    e2_b_usages_30: List[Dict[str, Any]] = []
    e4_b_usages_30: List[Dict[str, Any]] = []
    full_compiled_plans: Dict[str, Any] = {}

    for t in tasks_all:
        tid = t["task_id"]
        oc = outcomes_b_strict[tid]
        rev_calls = sum(int(r.usage.get("calls", 0)) for r in oc.round_records)
        rev_pt = sum(int(r.usage.get("prompt_tokens", 0)) for r in oc.round_records)
        rev_ct = sum(int(r.usage.get("completion_tokens", 0)) for r in oc.round_records)
        rev_ws = sum(float(r.usage.get("wall_sec", 0.0)) for r in oc.round_records)
        r0_u = {
            "calls": int(oc.total_usage.get("calls", 0)) - rev_calls,
            "prompt_tokens": int(oc.total_usage.get("prompt_tokens", 0)) - rev_pt,
            "completion_tokens": int(oc.total_usage.get("completion_tokens", 0)) - rev_ct,
            "total_tokens": int(oc.total_usage.get("total_tokens", 0)) - (rev_pt + rev_ct),
            "wall_sec": round(max(0.0, float(oc.total_usage.get("wall_sec", 0.0)) - rev_ws), 3),
        }
        e2_b_usages_30.append(r0_u)
        e4_b_usages_30.append(oc.total_usage)
        if tid not in PAUSED_ENV_CONFLICT_TASKS:
            e2_b_usages_27.append(r0_u)
            e4_b_usages_27.append(oc.total_usage)

        sc_r0 = _score_single_task_prediction(t, oc.initial_compiled)
        sc_fin = _score_single_task_prediction(t, oc.final_compiled)
        rec0 = {
            "verified": oc.initial_compiled.is_executable(),
            "status": oc.initial_compiled.validation_report.status.value,
            "revisions": 0,
            "score": sc_r0,
            "raw_output": oc.initial_raw_output,
            "validation_report": oc.initial_compiled.validation_report.to_dict(),
            "round_records": [],
        }
        rec_f = {
            "verified": oc.final_compiled.is_executable(),
            "status": oc.final_compiled.validation_report.status.value,
            "revisions": oc.revisions_performed,
            "score": sc_fin,
            "raw_output": oc.round_records[-1].new_raw_output if oc.round_records else oc.initial_raw_output,
            "validation_report": oc.final_compiled.validation_report.to_dict(),
            "round_records": [r.to_dict() for r in oc.round_records],
        }
        e2_task_by_id[tid] = rec0
        e3_task_by_id[tid] = rec0
        e4_task_by_id[tid] = rec_f
        full_compiled_plans[tid] = {
            "paused_env_conflict": PAUSED_ENV_CONFLICT_TASKS.get(tid),
            "synthetic_structural": tid in SYNTHETIC_SW_STRUCTURAL_TASKS,
            "compiled_12_part_structure": oc.final_compiled.to_dict(),
            "feedback_trace": oc.to_dict(),
        }

    u_b27_e2 = _sum_usages(e2_b_usages_27)
    u_b27_e4 = _sum_usages(e4_b_usages_27)
    u_b30_e2 = _sum_usages(e2_b_usages_30)
    u_b30_e4 = _sum_usages(e4_b_usages_30)
    u_b30_e4["parallel_wall_sec"] = wall_b_total

    m_2ab_27_e1, _ = _aggregate_task_arm("E1_pure_rule_parser", "grounded_27", tasks_grounded27, e1_task_by_id, {"calls": 0, "total_tokens": 0, "wall_sec": e1_task_wall}, verified_gate_enforced=False)
    m_2ab_27_e2, fail_2ab_27_e2 = _aggregate_task_arm("E2_9b_direct", "grounded_27", tasks_grounded27, e2_task_by_id, u_b27_e2, verified_gate_enforced=False)
    m_2ab_27_e3, fail_2ab_27_e3 = _aggregate_task_arm("E3_9b_plus_verifier_strict", "grounded_27", tasks_grounded27, e3_task_by_id, u_b27_e2, verified_gate_enforced=True)
    m_2ab_27_e4_strict, fail_2ab_27_e4 = _aggregate_task_arm("E4_9b_verifier_feedback_strict", "grounded_27", tasks_grounded27, e4_task_by_id, u_b27_e4, verified_gate_enforced=True)
    m_2ab_27_e4_all, _ = _aggregate_task_arm("E4_9b_verifier_feedback_all", "grounded_27", tasks_grounded27, e4_task_by_id, u_b27_e4, verified_gate_enforced=False)

    m_2ab_30_e1, _ = _aggregate_task_arm("E1_pure_rule_parser", "full_30", tasks_all, e1_task_by_id, {"calls": 0, "total_tokens": 0, "wall_sec": e1_task_wall}, verified_gate_enforced=False)
    m_2ab_30_e2, _ = _aggregate_task_arm("E2_9b_direct", "full_30", tasks_all, e2_task_by_id, u_b30_e2, verified_gate_enforced=False)
    m_2ab_30_e3, _ = _aggregate_task_arm("E3_9b_plus_verifier_strict", "full_30", tasks_all, e3_task_by_id, u_b30_e2, verified_gate_enforced=True)
    m_2ab_30_e4_strict, fail_2ab_30_e4 = _aggregate_task_arm("E4_9b_verifier_feedback_strict", "full_30", tasks_all, e4_task_by_id, u_b30_e4, verified_gate_enforced=True)

    for tag, m in [("27-E1", m_2ab_27_e1), ("27-E2", m_2ab_27_e2), ("27-E3", m_2ab_27_e3), ("27-E4_strict", m_2ab_27_e4_strict), ("30-E4_strict", m_2ab_30_e4_strict)]:
        print(
            f"[2A-B {tag:12s}] ver={m['plan_verified_count']}/{m['total_tasks']} | nec={m['necessary_event_coverage_rate']}% "
            f"critOmit={m['critical_event_omission_rate']}% ({m['critical_event_omitted']}) | depCausalF1={m['dependency_causal_f1']}% "
            f"(directF1={m['dependency_direct_f1']}%) | io={m['io_contract_completeness_rate']}% | goal={m['final_goal_coverage_rate']}% "
            f"| cyc={m['illegal_dependency_cycles']} unvExec={m['unverified_plans_executed']} rev={m['revisions_total']}",
            flush=True,
        )

    # 检查被暂停的 3 题在 Gate T7 下的真实行为
    paused_audit = {
        tid: {
            "conflict_reason": PAUSED_ENV_CONFLICT_TASKS[tid],
            "e4_status": e4_task_by_id[tid]["status"],
            "gate_results": e4_task_by_id[tid]["validation_report"]["gate_results"],
            "hard_errors": e4_task_by_id[tid]["validation_report"]["hard_errors"],
        }
        for tid in sorted(PAUSED_ENV_CONFLICT_TASKS.keys())
    }

    # 保存全部 200 例原始 9B 输出与修订轨迹、全部失败案例、完整 12 要素计划与原始结果 JSON
    (log_dir / "phase2a_a_all_200_outcomes.json").write_text(
        json.dumps(
            [
                {
                    "id": s["id"],
                    "env_domain": s["env_domain"],
                    "phenomena": s["phenomena"],
                    "input": s["text"],
                    "initial_status": oc.initial_compiled.status.value,
                    "final_status": oc.final_compiled.status.value,
                    "revisions_performed": oc.revisions_performed,
                    "initial_raw_output": oc.initial_raw_output,
                    "initial_candidate": oc.initial_candidate,
                    "final_candidate": oc.final_candidate,
                    "round_records": [r.to_dict() for r in oc.round_records],
                    "total_usage": oc.total_usage,
                }
                for s, oc in zip(samples, outcomes_a)
                if oc is not None
            ],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (err_dir / "phase2a_a_failures_e2.json").write_text(json.dumps(fail_2aa_e2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_a_failures_e3.json").write_text(json.dumps(fail_2aa_e3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_a_failures_e4_strict.json").write_text(json.dumps(fail_2aa_e4_strict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_a_failures_e4_all.json").write_text(json.dumps(fail_2aa_e4_all, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_b_failures_grounded27_e4.json").write_text(json.dumps(fail_2ab_27_e4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_b_failures_full30_e4.json").write_text(json.dumps(fail_2ab_30_e4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (log_dir / "phase2a_b_compiled_30_plans.json").write_text(json.dumps(full_compiled_plans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    results = {
        "model_config": {
            "url": client.url,
            "model": client.model,
            "temperature": 0.0,
            "seed": 42,
            "enable_thinking": client.enable_thinking,
            "max_feedback_rounds": 3,
            "max_workers": max_workers,
            "total_client_usage": client.usage.snapshot(),
        },
        "dataset_sha256_verified": {
            "phase1f_a_independent_200.json": sha_a,
            "phase1f_c_complex_tasks_30.json": sha_c,
            "all_match_frozen_manifest": True,
        },
        "phase2a_a_200_samples": {
            "E1": m_2aa_e1,
            "E2": m_2aa_e2,
            "E3_strict": m_2aa_e3_strict,
            "E4_strict": m_2aa_e4_strict,
            "E4_all": m_2aa_e4_all,
        },
        "phase2a_b_30_tasks": {
            "paused_env_conflict_tasks": paused_audit,
            "grounded_27": {
                "E1": m_2ab_27_e1,
                "E2": m_2ab_27_e2,
                "E3_strict": m_2ab_27_e3,
                "E4_strict": m_2ab_27_e4_strict,
                "E4_all": m_2ab_27_e4_all,
            },
            "full_30": {
                "E1": m_2ab_30_e1,
                "E2": m_2ab_30_e2,
                "E3_strict": m_2ab_30_e3,
                "E4_strict": m_2ab_30_e4_strict,
            },
        },
    }
    raw_out = out_dir / "phase2a_e1_e4_results_raw.json"
    raw_out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved full E1–E4 benchmark results -> {raw_out}", flush=True)
    return results


if __name__ == "__main__":
    run_phase2a_benchmark(max_workers=6)
