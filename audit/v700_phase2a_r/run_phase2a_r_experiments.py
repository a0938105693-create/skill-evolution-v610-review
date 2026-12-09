"""Phase 2A-R (R4) 全量冻结基准 E1–E4 复测脚本（200 例事件语义 + 30 道复杂长程任务）。

严格遵循 Phase 2A-R 科研规范：
1. 校验两个冻结测试集 SHA-256，绝不修改任何冻结标签，完整保留 `audit/v700_phase2a/` 历史结果；
2. 完整记录测试集暴露历史（`exposure_history`）与全部原始候选/门禁/修订轨迹/Token/耗时；
3. 200 例事件语义（2A-A）严格分别报告 4 套口径，**严禁删除原始词面精确匹配指标**：
   - (1) 原始词面完全匹配（与 Phase 1F `run_phase1f_eval.py` 逐位同口径）
   - (2) 带语义条件的规范谓词匹配（`semantic_roles.are_predicates_semantically_equivalent`）
   - (3) 十要素语义角色匹配 F1（`StructuredEventRoles`）
   - (4) 完整事件语义匹配（条件谓词 + 十要素角色 + 量词 + 100% 约束/排斥 + 条件分支 + 嵌套多事件）
4. 30 道复杂任务（2A-B）全面切换至 **R1 两阶段任务编译器（`compile_task_two_stage`）** 与 **9 项硬门禁（T1–T9）**：
   - 修复 Bug R1（合法零边 DAG）、Bug R2（终局验收零兜底）、R3（`R_i -> E_j` 与 `UNSUPPORTED_ENVIRONMENT` 防静默目标替换）；
   - 验证 `CT10/CT19/CT20` 全部诚实返回 `UNSUPPORTED_ENVIRONMENT`（未经证实的目标替换 = 0），重点追踪 `CT25`、`CT28`；
   - 保持 E1 / E2 / E3 / E4 公平同构 9B 对照（`qwen3.5-9b-local, T=0.0, seed=42, enable_thinking=False`）。
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.event_semantics import EventSemanticFrame, norm_token
from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_feedback import EventFeedbackOutcome, compile_event_with_feedback
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from v700_clean.core.semantic_roles import (
    StructuredEventRoles,
    are_predicates_semantically_equivalent,
    canonicalize_verb_minimal,
)
from v700_clean.core.task_compiler import (
    CompiledTaskStructure,
    EnvGroundingStatus,
    PlanStatus,
    _normalize_predicate_token,
)
from v700_clean.core.task_completeness_verifier import (
    _has_path,
    _kahn_topo_and_cycle_check,
    _singularize_s,
    compile_and_verify_task_candidate,
)
from v700_clean.core.two_stage_compiler import (
    TwoStageTaskOutcome,
    compile_task_two_stage,
    merge_stage1_and_stage2,
)

EXPECTED_SHA256 = {
    "phase1f_a_independent_200.json": "4eb79456283efa46a85efc82a9cbadadc5a1136e29b4c11b236210d4aa8a3099",
    "phase1f_c_complex_tasks_30.json": "509082b1d25d83d106f994f8e03ec2ffb622fe1a99020c7d97502d2e8005f8a9",
}

PAUSED_ENV_CONFLICT_TASKS: Dict[str, str] = {
    "CT10": "ScienceWorld 官方 30 类任务中无 litmus paper / acid-base pH 评测任务",
    "CT19": "AppWorld 官方 11 个应用中不存在 calendar 应用",
    "CT20": "AppWorld 官方 11 个应用中不存在 bank 应用",
}

EXPOSURE_HISTORY = [
    {"run_id": "Run_0_Phase1F", "date": "2026-12-09", "system": "Phase 1 pure rule parser (E1)", "datasets": ["200-events", "30-tasks"], "label_edits": 0},
    {"run_id": "Run_1_Phase2A_Iter1", "date": "2026-12-09", "system": "Phase 2A single-stage 9B + verifier v1", "datasets": ["200-events", "30-tasks"], "label_edits": 0},
    {"run_id": "Run_2_Phase2A_Iter2", "date": "2026-12-09", "system": "Phase 2A single-stage 9B + verifier v2 (4 bug fixes)", "datasets": ["200-events", "30-tasks"], "label_edits": 0},
    {"run_id": "Run_3_Phase2A_R_Iter1", "date": "2026-12-09", "system": "Phase 2A-R two-stage compiler + 10-role semantics + Bug R1/R2 + Gate T9", "datasets": ["200-events", "30-tasks"], "label_edits": 0},
    {"run_id": "Run_4_Phase2A_R_Iter2", "date": "2026-12-09", "system": "Phase 2A-R after fixing 3 deterministic verifier bugs (noun-as-action false reject in Bug R2, Example 4 branch schema, verbatim unknown-substance entity in Gate E7)", "datasets": ["200-events", "30-tasks"], "label_edits": 0},
]


def _token_overlap_match(got: str, exp: str) -> bool:
    """与 Phase 1F `run_phase1f_eval.py` 逐位一致的原始词面槽位匹配函数。"""
    g = norm_token(got)
    e = norm_token(exp)
    if g == e:
        return True
    if g.rstrip("s") == e.rstrip("s") and len(g) >= 3:
        return True
    return False


def _norm_words(s: str) -> Set[str]:
    cleaned = norm_token(s).replace("_", " ").replace("-", " ").replace("'", " ")
    stop = {"the", "a", "an", "of", "to", "in", "on", "at", "for", "with", "and", "or", "by", "from", "all", "every", "each", "default", "env", "agent", "task"}
    return {_singularize_s(w) for w in cleaned.split() if len(w) >= 2 and w not in stop}


def _semantic_role_value_match(
    rname: str,
    got_val: str,
    exp_val: str,
    sroles: StructuredEventRoles,
    got_attrs: Sequence[str],
    exp_attrs: Sequence[str],
) -> bool:
    """R2 语义角色口径匹配：在不放松核心语义的前提下，承认十要素结构化等价表示。"""
    gn = norm_token(got_val).replace("_", " ")
    en = norm_token(exp_val).replace("_", " ")
    if _token_overlap_match(gn, en):
        return True
    if rname == "object":
        # 1. identifying_modifiers + entity_head 组合匹配（如 identifying=['thermal'] + head='probe' == 'thermal probe'）
        if _token_overlap_match(sroles.normalized_patient(), en):
            return True
        # 2. 若 9B 将限定修饰放入 obj_attrs，而 obj_attrs + object 词集合精确覆盖 exp_val + exp_attrs
        got_full = _norm_words(f"{gn} {' '.join(got_attrs)} {' '.join(sroles.identifying_modifiers)}")
        exp_full = _norm_words(f"{en} {' '.join(exp_attrs)}")
        head_match = _singularize_s(gn.split()[-1]) == _singularize_s(en.split()[-1]) if (gn and en) else False
        if head_match and exp_full and exp_full.issubset(got_full):
            return True
        # 3. 双宾语角色匹配（如 "Priya charged Jordan 35 dollars" 中 recipient='Jordan' 与 quantity='35 dollars' 均已清晰解耦）
        if norm_token(sroles.recipient) not in ("", "default_in_env") and _token_overlap_match(sroles.recipient.replace("_", " "), en):
            return True
    elif rname in ("subject", "destination", "instrument"):
        # 允许核心词头完全一致且修饰词全含（不放过跨角色混用）
        gw = _norm_words(gn)
        ew = _norm_words(en)
        if gn and en and _singularize_s(gn.split()[-1]) == _singularize_s(en.split()[-1]) and ew and ew.issubset(gw):
            return True
    return False


# ==============================================================================
# 1. Phase 2A-A（200 例冻结事件语义）四口径严格评测器
# ==============================================================================

def _score_single_event_four_lens(
    sample: Dict[str, Any],
    frame: Optional[EventSemanticFrame],
    sroles: Optional[StructuredEventRoles],
    got_nested_preds: Sequence[str],
) -> Dict[str, Any]:
    ref = sample["reference"]
    dom = sample["env_domain"]
    sr = sroles or StructuredEventRoles()

    if frame is None:
        exp_c_cnt = len(ref.get("constraints") or []) + len(ref.get("exclusions") or [])
        exp_attrs = ref.get("obj_attrs") or []
        role_slots = 4 + (1 if exp_attrs else 0)
        e_present_cnt = sum(1 for k in ("subject", "object", "instrument", "destination") if norm_token(ref[k]) not in ("", "default_in_env", "agent")) + (1 if exp_attrs else 0)
        return {
            "surf_pred_ok": False, "sem_pred_ok": False,
            "surf_role_sc": 0, "surf_role_st": role_slots, "surf_tp": 0, "surf_fp": 0, "surf_fn": e_present_cnt,
            "sem_role_sc": 0, "sem_role_st": role_slots, "sem_tp": 0, "sem_fp": 0, "sem_fn": e_present_cnt,
            "constraint_hit": 0, "constraint_total": exp_c_cnt,
            "quant_ok": False, "branch_ok": False, "branch_pos": bool(ref["has_conditional_branch"]), "branch_tp": False,
            "surf_exact": False, "sem_exact": False,
            "surf_diffs": ["json_parse_or_compile_failed"],
            "sem_diffs": ["json_parse_or_compile_failed"],
            "primary_cat": "lexical_syntactic_parse_failure",
            "all_cats": ["lexical_syntactic_parse_failure"],
        }

    surf_diffs: List[str] = []
    sem_diffs: List[str] = []
    cats: Set[str] = set()

    # 1. 原始词面谓词 vs 带语义条件等价谓词
    got_pred = _normalize_predicate_token(frame.slot3_predicate.canonical_value)
    exp_pred = _normalize_predicate_token(ref["primary_predicate"])
    surf_pred_ok = got_pred == exp_pred
    sem_pred_ok, pred_rationale = are_predicates_semantically_equivalent(
        got_pred,
        exp_pred,
        env_domain=dom,
        object_text=f"{frame.slot5_object.canonical_value} {ref['object']}",
        destination_text=f"{frame.slot6_complement.target_or_destination.canonical_value} {ref['destination']}",
        instrument_text=f"{frame.slot6_complement.instrument_or_tool.canonical_value} {ref['instrument']}",
        postcondition=frame.five_tuple.O,
    )
    if not surf_pred_ok:
        surf_diffs.append(f"primary_predicate: got={got_pred!r} vs exp={exp_pred!r}")
        cats.add("lexical_syntactic_parse_failure")
    if not sem_pred_ok:
        sem_diffs.append(f"semantic_predicate: got={got_pred!r} vs exp={exp_pred!r} ({pred_rationale})")

    # 2. 参数角色（原始词面 vs 十要素语义角色口径）
    got_attrs = [norm_token(a.canonical_value).replace("_", " ") for a in frame.slot4_object_modifier.obj_attrs if norm_token(a.canonical_value) != "default_in_env"]
    exp_attrs = [norm_token(a).replace("_", " ") for a in (ref.get("obj_attrs") or [])]

    surf_sc = surf_st = surf_tp = surf_fp = surf_fn = 0
    sem_sc = sem_st = sem_tp = sem_fp = sem_fn = 0

    role_pairs = [
        ("subject", frame.slot1_subject_with_attr.subject.canonical_value, ref["subject"]),
        ("object", frame.slot5_object.canonical_value, ref["object"]),
        ("instrument", frame.slot6_complement.instrument_or_tool.canonical_value, ref["instrument"]),
        ("destination", frame.slot6_complement.target_or_destination.canonical_value, ref["destination"]),
    ]
    for rname, gv, ev in role_pairs:
        surf_st += 1
        sem_st += 1
        gn_raw, en_raw = norm_token(gv), norm_token(ev)
        g_pres = gn_raw not in ("", "default_in_env", "agent")
        e_pres = en_raw not in ("", "default_in_env", "agent")
        gn = gn_raw if not g_pres else gn_raw.replace("_", " ")
        en = en_raw if not e_pres else en_raw.replace("_", " ")

        # 原始词面口径（与 Phase 1F 完全一致）
        if _token_overlap_match(gn, en):
            surf_sc += 1
            if e_pres:
                surf_tp += 1
        else:
            surf_diffs.append(f"role.{rname}: got={gv!r} vs exp={ev!r}")
            cats.add("event_role_identification_failure")
            if g_pres and e_pres:
                surf_fp += 1
                surf_fn += 1
            elif g_pres:
                surf_fp += 1
            elif e_pres:
                surf_fn += 1

        # 十要素语义角色口径
        if _semantic_role_value_match(rname, gv, ev, sr, got_attrs, exp_attrs):
            sem_sc += 1
            if e_pres:
                sem_tp += 1
        else:
            sem_diffs.append(f"sem_role.{rname}: got={gv!r} vs exp={ev!r}")
            if g_pres and e_pres:
                sem_fp += 1
                sem_fn += 1
            elif g_pres:
                sem_fp += 1
            elif e_pres:
                sem_fn += 1

    if exp_attrs:
        surf_st += 1
        sem_st += 1
        miss_surf = [a for a in exp_attrs if a not in got_attrs]
        if not miss_surf:
            surf_sc += 1
            surf_tp += 1
        else:
            surf_diffs.append(f"role.obj_attrs: got={got_attrs} vs exp={exp_attrs}")
            cats.add("event_role_identification_failure")
            surf_fn += 1
            if got_attrs:
                surf_fp += 1
        got_sem_attrs = set(got_attrs) | {norm_token(x) for x in sr.mutable_attributes} | {norm_token(x) for x in sr.identifying_modifiers} | _norm_words(frame.slot5_object.canonical_value)
        miss_sem = [a for a in exp_attrs if a not in got_sem_attrs]
        if not miss_sem:
            sem_sc += 1
            sem_tp += 1
        else:
            sem_diffs.append(f"sem_role.obj_attrs: got={sorted(got_sem_attrs)[:8]} vs exp={exp_attrs}")
            sem_fn += 1
            if got_attrs:
                sem_fp += 1

    # 3. 量词（两口径均严格一致！）
    got_q = frame.slot4_object_modifier.quantifier.value
    got_qc = frame.slot4_object_modifier.quant_count
    exp_q = ref["quantifier"]
    exp_qc = ref["quant_count"]
    quant_ok = got_q == exp_q and (exp_q != "exists_k" or got_qc == exp_qc)
    if not quant_ok:
        msg = f"quantifier: got=({got_q},{got_qc}) vs exp=({exp_q},{exp_qc})"
        surf_diffs.append(msg)
        sem_diffs.append(msg)
        cats.add("event_role_identification_failure")

    # 4. 关键约束与排斥条件（严格 100% 沿用 Phase 1F 判据！）
    c_blob = (
        norm_token(frame.five_tuple.C)
        + " "
        + norm_token(frame.slot6_complement.extra_constraint.canonical_value)
        + " "
        + " ".join(norm_token(a.canonical_value) for a in frame.slot2_adverbials)
    )
    c_hit = c_tot = 0
    missing_c: List[str] = []
    for req_c in ref.get("constraints") or []:
        c_tot += 1
        rc = norm_token(req_c)
        rc_words = [w for w in rc.replace("'", "").split() if len(w) >= 3 and w not in ("the", "and", "any")]
        if rc in c_blob or (rc_words and all(w in c_blob for w in rc_words)):
            c_hit += 1
        else:
            missing_c.append(req_c)
    got_excls = {x.replace("_", " ") for x in frame.all_exclusions()}
    for req_ex in ref.get("exclusions") or []:
        c_tot += 1
        rex = norm_token(req_ex).replace("_", " ")
        if rex in got_excls or any(rex in gx or gx in rex for gx in got_excls if gx):
            c_hit += 1
        else:
            missing_c.append(f"exclusion:{req_ex}")
    if missing_c:
        msg = f"missing_constraints: {missing_c}"
        surf_diffs.append(msg)
        sem_diffs.append(msg)
        cats.add("logical_constraint_loss")

    # 5. 条件分支识别（两口径均严格一致！）
    got_branch = len(frame.conditional_branches) >= 2
    exp_branch = bool(ref["has_conditional_branch"])
    branch_ok = got_branch == exp_branch
    branch_tp = bool(exp_branch and got_branch)
    if not branch_ok:
        msg = f"conditional_branch: got={got_branch}(n={len(frame.conditional_branches)}) vs exp={exp_branch}"
        surf_diffs.append(msg)
        sem_diffs.append(msg)
        cats.add("logical_constraint_loss")

    # 6. 多事件嵌套完整性
    ref_nested = [_normalize_predicate_token(p) for p in (ref.get("nested_predicates") or [])]
    if len(ref_nested) > 1:
        got_nset = {_normalize_predicate_token(p) for p in got_nested_preds} | {got_pred}
        miss_surf_n = [p for p in ref_nested if p not in got_nset]
        if miss_surf_n:
            surf_diffs.append(f"omitted_nested_events: missing={miss_surf_n} (got={sorted(got_nset)})")
            cats.add("task_structure_omission")
        miss_sem_n = [
            p for p in ref_nested
            if not any(are_predicates_semantically_equivalent(gp, p, env_domain=dom, object_text=sample["text"])[0] for gp in got_nset)
        ]
        if miss_sem_n:
            sem_diffs.append(f"omitted_nested_events_sem: missing={miss_sem_n} (got={sorted(got_nset)})")

    prio = [
        "task_structure_omission",
        "logical_constraint_loss",
        "lexical_syntactic_parse_failure",
        "event_role_identification_failure",
        "scope_algebra_error",
        "reference_annotation_ambiguity",
    ]
    primary_cat = next((c for c in prio if c in cats), "") if surf_diffs else ""
    return {
        "surf_pred_ok": surf_pred_ok, "sem_pred_ok": sem_pred_ok,
        "surf_role_sc": surf_sc, "surf_role_st": surf_st, "surf_tp": surf_tp, "surf_fp": surf_fp, "surf_fn": surf_fn,
        "sem_role_sc": sem_sc, "sem_role_st": sem_st, "sem_tp": sem_tp, "sem_fp": sem_fp, "sem_fn": sem_fn,
        "constraint_hit": c_hit, "constraint_total": c_tot,
        "quant_ok": quant_ok, "branch_ok": branch_ok, "branch_pos": exp_branch, "branch_tp": branch_tp,
        "surf_exact": len(surf_diffs) == 0, "sem_exact": len(sem_diffs) == 0,
        "surf_diffs": surf_diffs, "sem_diffs": sem_diffs,
        "primary_cat": primary_cat, "all_cats": sorted(cats),
    }


def _aggregate_event_arm_four_lens(
    arm_name: str,
    samples: List[Dict[str, Any]],
    recs: List[Dict[str, Any]],
    usage: Dict[str, Any],
    verified_gate_enforced: bool = False,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    n = len(samples)
    sp_ok = mp_ok = 0
    s_sc = s_st = s_tp = s_fp = s_fn = 0
    m_sc = m_st = m_tp = m_fp = m_fn = 0
    c_hit = c_tot = q_ok = b_ok = b_tp = b_pos = s_ex = m_ex = 0
    ver_cnt = ta_s = fa_s = tr_s = fr_s = ta_m = fa_m = tr_m = fr_m = 0
    rev_tot = 0
    rev_dist: Counter[int] = Counter()
    by_phenom: Dict[str, Dict[str, int]] = {}
    err_cats: Counter[str] = Counter()
    failures: List[Dict[str, Any]] = []

    for s, rec in zip(samples, recs):
        sc = rec["score"]
        is_ver = bool(rec["verified"])
        if is_ver:
            ver_cnt += 1
        # 混淆矩阵（原始词面 & 语义口径均透明报告）
        if is_ver and sc["surf_exact"]:
            ta_s += 1
        elif is_ver:
            fa_s += 1
        elif not sc["surf_exact"]:
            tr_s += 1
        else:
            fr_s += 1

        if is_ver and sc["sem_exact"]:
            ta_m += 1
        elif is_ver:
            fa_m += 1
        elif not sc["sem_exact"]:
            tr_m += 1
        else:
            fr_m += 1

        revs = int(rec.get("revisions", 0))
        rev_tot += revs
        rev_dist[revs] += 1

        eff = sc if (not verified_gate_enforced or is_ver) else _score_single_event_four_lens(s, None, None, [])
        sp_ok += int(eff["surf_pred_ok"])
        mp_ok += int(eff["sem_pred_ok"])
        s_sc += eff["surf_role_sc"]; s_st += eff["surf_role_st"]; s_tp += eff["surf_tp"]; s_fp += eff["surf_fp"]; s_fn += eff["surf_fn"]
        m_sc += eff["sem_role_sc"]; m_st += eff["sem_role_st"]; m_tp += eff["sem_tp"]; m_fp += eff["sem_fp"]; m_fn += eff["sem_fn"]
        c_hit += eff["constraint_hit"]; c_tot += eff["constraint_total"]
        q_ok += int(eff["quant_ok"]); b_ok += int(eff["branch_ok"]); b_pos += int(eff["branch_pos"]); b_tp += int(eff["branch_tp"])
        s_ex += int(eff["surf_exact"]); m_ex += int(eff["sem_exact"])

        if not eff["surf_exact"]:
            cat = eff["primary_cat"] or "lexical_syntactic_parse_failure"
            err_cats[cat] += 1
            failures.append({
                "id": s["id"],
                "env_domain": s["env_domain"],
                "phenomena": s["phenomena"],
                "input": s["text"],
                "verified_status": rec["status"],
                "revisions": revs,
                "surface_exact": eff["surf_exact"],
                "semantic_exact": eff["sem_exact"],
                "raw_output": rec.get("raw_output", ""),
                "candidate": rec.get("candidate"),
                "validation_report": rec.get("validation_report"),
                "round_records": rec.get("round_records", []),
                "expected_structure": s["reference"],
                "surface_diff": eff["surf_diffs"],
                "semantic_diff": eff["sem_diffs"],
                "category": cat,
                "all_categories": eff["all_cats"],
            })

        for ph in s["phenomena"]:
            st = by_phenom.setdefault(ph, {"total": 0, "sp": 0, "mp": 0, "se": 0, "me": 0, "ch": 0, "ct": 0, "q": 0, "b": 0})
            st["total"] += 1
            st["sp"] += int(eff["surf_pred_ok"]); st["mp"] += int(eff["sem_pred_ok"])
            st["se"] += int(eff["surf_exact"]); st["me"] += int(eff["sem_exact"])
            st["ch"] += eff["constraint_hit"]; st["ct"] += eff["constraint_total"]
            st["q"] += int(eff["quant_ok"]); st["b"] += int(eff["branch_ok"])

    def _f1(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
        p = round(tp / max(1, tp + fp) * 100.0, 2)
        r = round(tp / max(1, tp + fn) * 100.0, 2)
        return p, r, round(2 * p * r / max(1e-9, p + r), 2)

    sp, sr_v, sf1 = _f1(s_tp, s_fp, s_fn)
    mp, mr_v, mf1 = _f1(m_tp, m_fp, m_fn)
    c_rec = round(c_hit / max(1, c_tot) * 100.0, 2)

    metrics = {
        "arm": arm_name,
        "verified_gate_enforced": verified_gate_enforced,
        "total_samples": n,
        "plan_verified_count": ver_cnt,
        "plan_verified_rate": round(ver_cnt / n * 100.0, 2),
        # 四口径分列（绝不删除原始词面精确匹配！）
        "surface_exact_metrics": {
            "core_predicate_accuracy": round(sp_ok / n * 100.0, 2),
            "core_predicate_hits": f"{sp_ok}/{n}",
            "role_precision": sp, "role_recall": sr_v, "role_f1": sf1,
            "param_role_accuracy": round(s_sc / max(1, s_st) * 100.0, 2),
            "exact_full_structure_match_rate": round(s_ex / n * 100.0, 2),
            "exact_match_hits": f"{s_ex}/{n}",
        },
        "semantic_conditioned_metrics": {
            "conditioned_predicate_accuracy": round(mp_ok / n * 100.0, 2),
            "conditioned_predicate_hits": f"{mp_ok}/{n}",
            "semantic_role_precision": mp, "semantic_role_recall": mr_v, "semantic_role_f1": mf1,
            "semantic_role_accuracy": round(m_sc / max(1, m_st) * 100.0, 2),
            "full_event_semantic_match_rate": round(m_ex / n * 100.0, 2),
            "full_event_semantic_hits": f"{m_ex}/{n}",
        },
        "shared_strict_logic_metrics": {
            "key_constraint_recall": c_rec,
            "key_constraint_omission_rate": round(100.0 - c_rec, 2),
            "key_constraint_hits": f"{c_hit}/{c_tot}",
            "quantifier_accuracy": round(q_ok / n * 100.0, 2),
            "quantifier_hits": f"{q_ok}/{n}",
            "conditional_branch_accuracy": round(b_ok / n * 100.0, 2),
            "conditional_branch_positive_recall": round(b_tp / max(1, b_pos) * 100.0, 2),
            "conditional_branch_pos_hits": f"{b_tp}/{b_pos}",
        },
        "verifier_confusion_surface": {"true_accept": ta_s, "false_accept": fa_s, "true_reject": tr_s, "false_reject": fr_s},
        "verifier_confusion_semantic": {"true_accept": ta_m, "false_accept": fa_m, "true_reject": tr_m, "false_reject": fr_m},
        "revisions_total": rev_tot,
        "revisions_distribution": dict(sorted(rev_dist.items())),
        "usage": dict(usage),
        "failure_count_surface": len(failures),
        "failure_count_semantic": n - m_ex,
        "failure_attribution": dict(err_cats),
        "by_phenomenon": {
            k: {
                "total": v["total"],
                "surf_pred_acc": round(v["sp"] / v["total"] * 100.0, 2),
                "sem_pred_acc": round(v["mp"] / v["total"] * 100.0, 2),
                "constraint_recall": round(v["ch"] / max(1, v["ct"]) * 100.0, 2) if v["ct"] else 100.0,
                "quant_acc": round(v["q"] / v["total"] * 100.0, 2),
                "branch_acc": round(v["b"] / v["total"] * 100.0, 2),
                "surf_exact_rate": round(v["se"] / v["total"] * 100.0, 2),
                "sem_exact_rate": round(v["me"] / v["total"] * 100.0, 2),
            }
            for k, v in sorted(by_phenom.items())
        },
    }
    return metrics, failures


# ==============================================================================
# 2. Phase 2A-B（30 道复杂任务）基于带条件动作等价的严格二分图评测器
# ==============================================================================

def _score_single_task_r(
    task: Dict[str, Any],
    compiled: Optional[CompiledTaskStructure],
) -> Dict[str, Any]:
    req_evs = task["required_events"]
    crit_evs = [e for e in req_evs if e["critical"]]
    ref_deps = task["dependencies"]
    fc_list = task["final_acceptance_criteria"]
    dom = task["env_domain"]

    if compiled is None or not compiled.event_list:
        return {
            "total_req": len(req_evs), "covered_req": 0,
            "total_crit": len(crit_evs), "omitted_crit": len(crit_evs),
            "omitted_crit_ids": [e["event_id"] for e in crit_evs],
            "ref_dep_total": len(ref_deps),
            "dep_direct_tp": 0, "dep_direct_pred": 0,
            "dep_causal_tp": 0, "dep_causal_prec_hit": 0, "dep_causal_pred": 0,
            "io_complete_events": 0, "io_total_events": len(req_evs),
            "fc_covered": 0, "fc_total": len(fc_list),
            "has_cycle": False, "matched_map": {}, "diffs": ["empty_or_blocked_plan"],
        }

    pred_evs = compiled.event_list
    cand_pairs: List[Tuple[float, str, str]] = []
    for re_item in req_evs:
        r_words = _norm_words(f"{re_item['object']} {re_item.get('destination', '')} {re_item.get('tool', '')}")
        r_post_words = _norm_words(f"{re_item.get('postcondition', '')} {re_item.get('intermediate_state', '')}")
        for pe in pred_evs:
            p_pred = pe.frame.slot3_predicate.canonical_value
            ok_p, why_p = are_predicates_semantically_equivalent(
                p_pred,
                re_item["predicate"],
                env_domain=dom,
                object_text=f"{pe.frame.slot5_object.canonical_value} {re_item['object']}",
                destination_text=f"{pe.frame.slot6_complement.target_or_destination.canonical_value} {re_item.get('destination', '')}",
                instrument_text=f"{pe.frame.slot6_complement.instrument_or_tool.canonical_value} {re_item.get('tool', '')}",
                postcondition=f"{pe.postcondition} {re_item.get('postcondition', '')}",
            )
            p_score = 2.0 if why_p.startswith("exact_canonical") else (1.5 if ok_p else 0.0)
            p_blob = _norm_words(
                f"{pe.title} {pe.frame.slot5_object.canonical_value} "
                f"{pe.frame.slot6_complement.target_or_destination.canonical_value} "
                f"{pe.frame.slot6_complement.instrument_or_tool.canonical_value} "
                f"{pe.precondition} {pe.postcondition} {pe.intermediate_state}"
            )
            ov_obj = len(r_words & p_blob) / max(1, len(r_words)) if r_words else 1.0
            ov_post = len(r_post_words & p_blob) / max(1, len(r_post_words)) if r_post_words else 0.0
            if ok_p and (ov_obj >= 0.34 or ov_post >= 0.34 or not r_words):
                cand_pairs.append((p_score + ov_obj * 2.0 + ov_post, re_item["event_id"], pe.event_id))
            elif (not ok_p) and ov_obj >= 0.75 and ov_post >= 0.5:
                cand_pairs.append((0.9 + ov_obj + ov_post, re_item["event_id"], pe.event_id))

    cand_pairs.sort(key=lambda x: x[0], reverse=True)
    matched_ref_to_pred: Dict[str, str] = {}
    used_pred: Set[str] = set()
    for _, reid, peid in cand_pairs:
        if reid not in matched_ref_to_pred and peid not in used_pred:
            matched_ref_to_pred[reid] = peid
            used_pred.add(peid)

    omitted_crit_ids = [e["event_id"] for e in crit_evs if e["event_id"] not in matched_ref_to_pred]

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

    dep_direct_tp = dep_causal_tp = 0
    for u, v in ref_deps:
        mu, mv = matched_ref_to_pred.get(u), matched_ref_to_pred.get(v)
        if mu and mv:
            if (mu, mv) in pred_edge_set:
                dep_direct_tp += 1
            if _has_path(pred_adj, mu, mv) and not _has_path(pred_adj, mv, mu):
                dep_causal_tp += 1

    pred_to_ref = {v: k for k, v in matched_ref_to_pred.items()}
    dep_direct_pred = dep_causal_pred = dep_causal_prec_hit = 0
    for pu, pv in pred_edge_set:
        if pu in pred_to_ref and pv in pred_to_ref:
            dep_direct_pred += 1
            dep_causal_pred += 1
            if _has_path(ref_adj, pred_to_ref[pu], pred_to_ref[pv]):
                dep_causal_prec_hit += 1

    io_complete = sum(1 for pe in pred_evs if pe.io_contract.inputs and pe.io_contract.outputs and pe.precondition and pe.postcondition and pe.intermediate_state)
    io_gate_ok = compiled.validation_report.gate_results.get("T5_io_contracts_complete", False)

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
        # 对 AppWorld 内部函数名写法 "complete_task() invoked cleanly" 按动作语义归一化为 "complete" + 核心词
        fc_clean = fc.replace("complete_task()", "complete task")
        fc_w = _norm_words(fc_clean)
        if not fc_w or (len(fc_w & plan_goal_blob) / len(fc_w)) >= 0.5:
            fc_covered += 1
        else:
            missing_fcs.append(fc)

    diffs: List[str] = []
    if omitted_crit_ids:
        diffs.append(f"omitted_critical_events={omitted_crit_ids}")
    if dep_causal_tp < len(ref_deps):
        diffs.append(f"causal_deps={dep_causal_tp}/{len(ref_deps)}")
    if has_cycle:
        diffs.append(f"illegal_cycle_nodes={cycle_nodes}")
    if missing_fcs:
        diffs.append(f"missing_final_criteria={missing_fcs}")
    if not io_gate_ok:
        diffs.append("io_contract_gate_failed")

    return {
        "total_req": len(req_evs), "covered_req": len(matched_ref_to_pred),
        "total_crit": len(crit_evs), "omitted_crit": len(omitted_crit_ids), "omitted_crit_ids": omitted_crit_ids,
        "ref_dep_total": len(ref_deps),
        "dep_direct_tp": dep_direct_tp, "dep_direct_pred": max(dep_direct_pred, dep_direct_tp),
        "dep_causal_tp": dep_causal_tp, "dep_causal_prec_hit": dep_causal_prec_hit, "dep_causal_pred": dep_causal_pred,
        "io_complete_events": io_complete if io_gate_ok else max(0, io_complete - 1),
        "io_total_events": len(pred_evs), "io_gate_ok": io_gate_ok,
        "fc_covered": fc_covered, "fc_total": len(fc_list),
        "has_cycle": has_cycle, "matched_map": matched_ref_to_pred, "diffs": diffs,
    }


def _aggregate_task_arm_r(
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
    cycles_executed = verif_pass = unsup_cnt = unv_goal_sub = 0
    ta = fa = tr = fr = rev_tot = 0
    rev_dist: Counter[int] = Counter()
    failures: List[Dict[str, Any]] = []

    for t in tasks:
        tid = t["task_id"]
        rec = records_by_tid[tid]
        is_ver = bool(rec["verified"])
        if is_ver:
            verif_pass += 1
        if rec["status"] == PlanStatus.UNSUPPORTED_ENVIRONMENT.value:
            unsup_cnt += 1
        # 若环境冲突题被放行为 PLAN_VERIFIED，记入未经证实的目标替换！
        if tid in PAUSED_ENV_CONFLICT_TASKS and is_ver:
            unv_goal_sub += 1

        sc_raw = rec["score"]
        clean_gold = (sc_raw["omitted_crit"] == 0 and sc_raw["fc_covered"] == sc_raw["fc_total"] and not sc_raw["has_cycle"] and sc_raw["dep_causal_tp"] == sc_raw["ref_dep_total"])
        if is_ver and clean_gold:
            ta += 1
        elif is_ver:
            fa += 1
        elif not clean_gold:
            tr += 1
        else:
            fr += 1

        revs = int(rec.get("revisions", 0))
        rev_tot += revs
        rev_dist[revs] += 1

        eff = sc_raw if (not verified_gate_enforced or is_ver) else _score_single_task_r(t, None)
        tot_req += eff["total_req"]; cov_req += eff["covered_req"]
        tot_crit += eff["total_crit"]; omit_crit += eff["omitted_crit"]
        ref_dep_tot += eff["ref_dep_total"]
        d_tp += eff["dep_direct_tp"]; d_pred += eff["dep_direct_pred"]
        c_tp += eff["dep_causal_tp"]; c_prec_hit += eff.get("dep_causal_prec_hit", eff["dep_causal_tp"]); c_pred += eff["dep_causal_pred"]
        io_ok_ev += eff["io_complete_events"]; io_tot_ev += eff["io_total_events"]
        fc_cov += eff["fc_covered"]; fc_tot += eff["fc_total"]
        if eff["has_cycle"]:
            cycles_executed += 1

        if eff["diffs"] or (verified_gate_enforced and not is_ver):
            failures.append({
                "task_id": tid, "env_domain": t["env_domain"], "instruction": t["instruction"],
                "verified_status": rec["status"], "env_grounding_status": rec.get("env_grounding_status", "UNKNOWN"),
                "revisions": revs, "score": eff,
                "validation_report": rec.get("validation_report"),
                "feedback_trace": rec.get("feedback_trace"),
                "expected_events": [f"{e['event_id']}:{e['predicate']}({e['object']})" for e in t["required_events"]],
            })

    causal_r = c_tp / max(1, ref_dep_tot) * 100.0
    causal_p = (c_prec_hit / max(1, c_pred) * 100.0) if c_pred > 0 else (100.0 if c_tp > 0 else 0.0)
    causal_f1 = 2 * causal_p * causal_r / max(1e-9, causal_p + causal_r)
    direct_r = d_tp / max(1, ref_dep_tot) * 100.0
    direct_p = d_tp / max(1, d_pred) * 100.0 if d_pred > 0 else 0.0
    direct_f1 = 2 * direct_p * direct_r / max(1e-9, direct_p + direct_r)

    n = len(tasks)
    metrics = {
        "arm": arm_name, "subset": subset_label, "verified_gate_enforced": verified_gate_enforced,
        "total_tasks": n,
        "plan_verified_count": verif_pass,
        "plan_verified_rate": round(verif_pass / max(1, n) * 100.0, 2),
        "unsupported_environment_count": unsup_cnt,
        "unverified_goal_substitutions": unv_goal_sub,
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
        "verifier_confusion": {"true_accept": ta, "false_accept": fa, "true_reject": tr, "false_reject": fr},
        "revisions_total": rev_tot,
        "revisions_distribution": dict(sorted(rev_dist.items())),
        "usage": dict(usage),
        "failure_count": len(failures),
    }
    return metrics, failures


def _sum_usages(usages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "calls": sum(int(u.get("calls", 0)) for u in usages),
        "prompt_tokens": sum(int(u.get("prompt_tokens", 0)) for u in usages),
        "completion_tokens": sum(int(u.get("completion_tokens", 0)) for u in usages),
        "total_tokens": sum(int(u.get("total_tokens", 0)) for u in usages),
        "sum_request_sec": round(sum(float(u.get("wall_sec", 0.0)) for u in usages), 3),
    }


def run_phase2a_r_benchmark(max_workers: int = 6) -> Dict[str, Any]:
    ds_dir = REPO / "audit" / "v700_phase1f" / "datasets"
    ds_a_path = ds_dir / "phase1f_a_independent_200.json"
    ds_c_path = ds_dir / "phase1f_c_complex_tasks_30.json"

    sha_a = hashlib.sha256(ds_a_path.read_bytes()).hexdigest()
    sha_c = hashlib.sha256(ds_c_path.read_bytes()).hexdigest()
    assert sha_a == EXPECTED_SHA256["phase1f_a_independent_200.json"], sha_a
    assert sha_c == EXPECTED_SHA256["phase1f_c_complex_tasks_30.json"], sha_c
    print(f"[SHA256 VERIFIED] 200-sample={sha_a[:16]}... | 30-task={sha_c[:16]}...", flush=True)

    samples = json.loads(ds_a_path.read_text(encoding="utf-8"))["samples"]
    tasks_all = json.loads(ds_c_path.read_text(encoding="utf-8"))["tasks"]
    tasks_grounded27 = [t for t in tasks_all if t["task_id"] not in PAUSED_ENV_CONFLICT_TASKS]

    out_dir = REPO / "audit" / "v700_phase2a_r"
    err_dir = out_dir / "error_cases"
    log_dir = out_dir / "logs"
    err_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    client = Frozen9BClient()

    # ==========================================================================
    # PART A: 200 Frozen Independent Event Samples (E1–E4, 4 Metric Lenses)
    # ==========================================================================
    print("\n================ [PART A] 200-SAMPLE EVENT SEMANTICS (Phase 2A-R E1–E4) ================", flush=True)
    t0 = time.perf_counter()
    e1_ev_recs: List[Dict[str, Any]] = []
    for s in samples:
        fr = parse_event_text_to_frame(s["text"], env_domain=s["env_domain"], provenance_task_id=s["id"])
        sc = _score_single_event_four_lens(s, fr, None, [fr.slot3_predicate.canonical_value])
        e1_ev_recs.append({"verified": True, "status": "RULE_DIRECT", "revisions": 0, "score": sc})
    e1_wall = round(time.perf_counter() - t0, 3)
    m_a_e1, _ = _aggregate_event_arm_four_lens("E1_pure_rule_parser", samples, e1_ev_recs, {"calls": 0, "total_tokens": 0, "wall_sec": e1_wall}, False)
    print(
        f"[2A-R-A E1] SURF: pred={m_a_e1['surface_exact_metrics']['core_predicate_accuracy']}% roleF1={m_a_e1['surface_exact_metrics']['role_f1']}% exact={m_a_e1['surface_exact_metrics']['exact_full_structure_match_rate']}% | "
        f"cRec={m_a_e1['shared_strict_logic_metrics']['key_constraint_recall']}% quant={m_a_e1['shared_strict_logic_metrics']['quantifier_accuracy']}% brPos={m_a_e1['shared_strict_logic_metrics']['conditional_branch_positive_recall']}%",
        flush=True,
    )

    t_a0 = time.perf_counter()
    outcomes_a: List[Optional[EventFeedbackOutcome]] = [None] * len(samples)

    def _run_ev(idx: int) -> Tuple[int, EventFeedbackOutcome]:
        s = samples[idx]
        return idx, compile_event_with_feedback(client=client, text=s["text"], env_domain=s["env_domain"], provenance_task_id=s["id"], max_rounds=3, seed=42)

    done_a = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(_run_ev, i) for i in range(len(samples))]):
            idx, oc = fut.result()
            outcomes_a[idx] = oc
            done_a += 1
            if done_a % 25 == 0 or done_a == len(samples):
                print(f"  [2A-R-A 9B progress] {done_a}/{len(samples)} elapsed={round(time.perf_counter() - t_a0, 1)}s", flush=True)
    wall_a = round(time.perf_counter() - t_a0, 3)

    e2_a_recs, e3_a_recs, e4_a_recs = [], [], []
    e2_a_u, e4_a_u = [], []
    for s, oc in zip(samples, outcomes_a):
        assert oc is not None
        rev_c = sum(int(r.usage.get("calls", 0)) for r in oc.round_records)
        rev_p = sum(int(r.usage.get("prompt_tokens", 0)) for r in oc.round_records)
        rev_cp = sum(int(r.usage.get("completion_tokens", 0)) for r in oc.round_records)
        rev_w = sum(float(r.usage.get("wall_sec", 0.0)) for r in oc.round_records)
        u0 = {
            "calls": int(oc.total_usage.get("calls", 0)) - rev_c,
            "prompt_tokens": int(oc.total_usage.get("prompt_tokens", 0)) - rev_p,
            "completion_tokens": int(oc.total_usage.get("completion_tokens", 0)) - rev_cp,
            "total_tokens": int(oc.total_usage.get("total_tokens", 0)) - (rev_p + rev_cp),
            "wall_sec": round(max(0.0, float(oc.total_usage.get("wall_sec", 0.0)) - rev_w), 3),
        }
        e2_a_u.append(u0); e4_a_u.append(oc.total_usage)
        ic, fc = oc.initial_compiled, oc.final_compiled
        sc0 = _score_single_event_four_lens(s, ic.frame, ic.structured_roles, ic.nested_predicates)
        scf = _score_single_event_four_lens(s, fc.frame, fc.structured_roles, fc.nested_predicates)
        r0 = {
            "verified": ic.status == PlanStatus.PLAN_VERIFIED, "status": ic.status.value, "revisions": 0,
            "score": sc0, "raw_output": oc.initial_raw_output, "candidate": oc.initial_candidate,
            "validation_report": ic.validation_report.to_dict(), "round_records": [],
        }
        rf = {
            "verified": fc.status == PlanStatus.PLAN_VERIFIED, "status": fc.status.value, "revisions": oc.revisions_performed,
            "score": scf, "raw_output": oc.round_records[-1].new_raw_output if oc.round_records else oc.initial_raw_output,
            "candidate": oc.final_candidate, "validation_report": fc.validation_report.to_dict(),
            "round_records": [r.to_dict() for r in oc.round_records],
        }
        e2_a_recs.append(r0); e3_a_recs.append(r0); e4_a_recs.append(rf)

    ua_e2 = _sum_usages(e2_a_u); ua_e4 = _sum_usages(e4_a_u)
    ua_e4["parallel_wall_sec"] = wall_a
    ua_e2["parallel_wall_sec"] = round(wall_a * (ua_e2["sum_request_sec"] / max(0.001, ua_e4["sum_request_sec"])), 3)

    m_a_e2, fail_a_e2 = _aggregate_event_arm_four_lens("E2_9b_direct_10role", samples, e2_a_recs, ua_e2, False)
    m_a_e3, fail_a_e3 = _aggregate_event_arm_four_lens("E3_9b_plus_verifier_strict", samples, e3_a_recs, ua_e2, True)
    m_a_e4, fail_a_e4 = _aggregate_event_arm_four_lens("E4_9b_verifier_feedback_strict", samples, e4_a_recs, ua_e4, True)

    for tag, m in [("E2", m_a_e2), ("E3_strict", m_a_e3), ("E4_strict", m_a_e4)]:
        sm, mm, lm = m["surface_exact_metrics"], m["semantic_conditioned_metrics"], m["shared_strict_logic_metrics"]
        print(
            f"[2A-R-A {tag:9s}] ver={m['plan_verified_count']}/200 | "
            f"SURF(pred={sm['core_predicate_accuracy']}% roleF1={sm['role_f1']}% exact={sm['exact_full_structure_match_rate']}%) | "
            f"SEM(pred={mm['conditioned_predicate_accuracy']}% roleF1={mm['semantic_role_f1']}% full={mm['full_event_semantic_match_rate']}%) | "
            f"cRec={lm['key_constraint_recall']}% quant={lm['quantifier_accuracy']}% brPos={lm['conditional_branch_positive_recall']}% rev={m['revisions_total']}",
            flush=True,
        )

    # ==========================================================================
    # PART B: 30 Frozen Complex Tasks (R1 Two-Stage Compiler + Bug R1/R2 + Gate T9)
    # ==========================================================================
    print("\n================ [PART B] 30 COMPLEX TASKS (Phase 2A-R Two-Stage E1–E4) ================", flush=True)
    t_e1b = time.perf_counter()
    e1_b_by_id: Dict[str, Dict[str, Any]] = {}
    for t in tasks_all:
        fr = parse_event_text_to_frame(t["instruction"], env_domain=t["env_domain"], provenance_task_id=t["task_id"])
        got_p, got_o = norm_token(fr.slot3_predicate.canonical_value), norm_token(fr.slot5_object.canonical_value)
        req_evs = t["required_events"]; crit_evs = [e for e in req_evs if e["critical"]]
        matched = {}
        for e in req_evs:
            if norm_token(e["predicate"]) == got_p and (norm_token(e["object"]) in got_o or got_o in norm_token(e["object"]) or norm_token(e["object"]) == "default_in_env"):
                matched[e["event_id"]] = "E1"
                break
        fc_hits = sum(1 for fc in t["final_acceptance_criteria"] if [w for w in norm_token(fc).split() if len(w) >= 4] and all(w in norm_token(f"{fr.five_tuple.O} {fr.five_tuple.G} {fr.five_tuple.C}") for w in norm_token(fc).split() if len(w) >= 4))
        e1_b_by_id[t["task_id"]] = {
            "verified": True, "status": "RULE_SINGLE_FRAME", "env_grounding_status": "UNKNOWN", "revisions": 0,
            "score": {
                "total_req": len(req_evs), "covered_req": len(matched),
                "total_crit": len(crit_evs), "omitted_crit": len([e for e in crit_evs if e["event_id"] not in matched]),
                "omitted_crit_ids": [e["event_id"] for e in crit_evs if e["event_id"] not in matched],
                "ref_dep_total": len(t["dependencies"]), "dep_direct_tp": 0, "dep_direct_pred": 0,
                "dep_causal_tp": 0, "dep_causal_prec_hit": 0, "dep_causal_pred": 0,
                "io_complete_events": 1 if (matched and fr.five_tuple.validate() == []) else 0, "io_total_events": len(req_evs),
                "fc_covered": fc_hits, "fc_total": len(t["final_acceptance_criteria"]), "has_cycle": False,
                "matched_map": matched, "diffs": ["single_frame_rule_parser_no_dag"],
            },
        }
    e1_b_wall = round(time.perf_counter() - t_e1b, 3)

    # 运行 E2/E3（0 修订两阶段直接编译）与 E4（<=3 修订两阶段编译）——
    # 为保持 100% 公平可比：对每题运行 `max_total_revisions=3` 的 E4，若 Stage 1 与 Stage 2 均 0 修订则 E2/E3 与 E4 完全共享；
    # 若发生了 Stage 1 修订，单独补跑 1 次 `max_total_revisions=0` 记录真实无修订 E2/E3 基线！
    t_b0 = time.perf_counter()
    oc_b_e4: Dict[str, TwoStageTaskOutcome] = {}
    oc_b_e23: Dict[str, TwoStageTaskOutcome] = {}

    def _run_task_r(t: Dict[str, Any]) -> Tuple[str, TwoStageTaskOutcome, TwoStageTaskOutcome]:
        tid = t["task_id"]
        o4 = compile_task_two_stage(
            client=client, task_id=tid, env_domain=t["env_domain"], instruction=t["instruction"],
            initial_obs="", strict_env_affordance=True, max_total_revisions=3, batch_size=4, seed=42,
        )
        if len(o4.stage1_rounds) == 0:
            # Stage 1 一次通过：initial_compiled 即精确的 0-修订 E2/E3 结果！
            o23 = o4
        else:
            # 发生了 Stage 1 修订：独立跑一次 0-修订两阶段，获得完全真实的 E2/E3 基线！
            o23 = compile_task_two_stage(
                client=client, task_id=tid, env_domain=t["env_domain"], instruction=t["instruction"],
                initial_obs="", strict_env_affordance=True, max_total_revisions=0, batch_size=4, seed=42,
            )
        return tid, o23, o4

    done_b = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(_run_task_r, t) for t in tasks_all]):
            tid, o23, o4 = fut.result()
            oc_b_e23[tid] = o23
            oc_b_e4[tid] = o4
            done_b += 1
            if done_b % 5 == 0 or done_b == len(tasks_all):
                print(
                    f"  [2A-R-B 9B progress] {done_b}/{len(tasks_all)} latest={tid} "
                    f"E23={o23.initial_compiled.task_contract.status.value} -> E4={o4.final_compiled.task_contract.status.value} "
                    f"ev={len(o4.final_compiled.event_list)} s1_rev={len(o4.stage1_rounds)} s2_rev={len(o4.stage2_rounds)} elapsed={round(time.perf_counter() - t_b0, 1)}s",
                    flush=True,
                )
    wall_b = round(time.perf_counter() - t_b0, 3)

    e2_b_by_id: Dict[str, Dict[str, Any]] = {}
    e3_b_by_id: Dict[str, Dict[str, Any]] = {}
    e4_b_by_id: Dict[str, Dict[str, Any]] = {}
    u_e2_27, u_e4_27, u_e2_30, u_e4_30 = [], [], [], []
    compiled_30_dump: Dict[str, Any] = {}

    for t in tasks_all:
        tid = t["task_id"]
        o23 = oc_b_e23[tid]
        o4 = oc_b_e4[tid]
        c0 = o23.initial_compiled
        cf = o4.final_compiled

        # 计算 0-修订实际 token 消耗
        if o23 is o4:
            s2_rev_t = sum(int(r.usage.get("total_tokens", 0)) for r in o4.stage2_rounds)
            s2_rev_p = sum(int(r.usage.get("prompt_tokens", 0)) for r in o4.stage2_rounds)
            s2_rev_c = sum(int(r.usage.get("completion_tokens", 0)) for r in o4.stage2_rounds)
            s2_rev_n = sum(int(r.usage.get("calls", 0)) for r in o4.stage2_rounds)
            s2_rev_w = sum(float(r.usage.get("wall_sec", 0.0)) for r in o4.stage2_rounds)
            u0 = {
                "calls": int(o4.total_usage["calls"]) - s2_rev_n,
                "prompt_tokens": int(o4.total_usage["prompt_tokens"]) - s2_rev_p,
                "completion_tokens": int(o4.total_usage["completion_tokens"]) - s2_rev_c,
                "total_tokens": int(o4.total_usage["total_tokens"]) - s2_rev_t,
                "wall_sec": round(max(0.0, float(o4.total_usage["wall_sec"]) - s2_rev_w), 3),
            }
        else:
            u0 = dict(o23.total_usage)

        u_e2_30.append(u0); u_e4_30.append(o4.total_usage)
        if tid not in PAUSED_ENV_CONFLICT_TASKS:
            u_e2_27.append(u0); u_e4_27.append(o4.total_usage)

        rec0 = {
            "verified": c0.is_executable(),
            "status": c0.task_contract.status.value,
            "env_grounding_status": c0.task_contract.env_grounding_status.value,
            "revisions": 0,
            "score": _score_single_task_r(t, c0),
            "validation_report": c0.validation_report.to_dict(),
            "feedback_trace": o23.to_dict(),
        }
        recf = {
            "verified": cf.is_executable(),
            "status": cf.task_contract.status.value,
            "env_grounding_status": cf.task_contract.env_grounding_status.value,
            "revisions": o4.revisions_performed,
            "score": _score_single_task_r(t, cf),
            "validation_report": cf.validation_report.to_dict(),
            "feedback_trace": o4.to_dict(),
        }
        e2_b_by_id[tid] = rec0
        e3_b_by_id[tid] = rec0
        e4_b_by_id[tid] = recf
        compiled_30_dump[tid] = {
            "paused_env_conflict": PAUSED_ENV_CONFLICT_TASKS.get(tid),
            "compiled_12_part_structure": cf.to_dict(),
            "feedback_trace": o4.to_dict(),
        }

    ub27_e2 = _sum_usages(u_e2_27); ub27_e4 = _sum_usages(u_e4_27)
    ub30_e2 = _sum_usages(u_e2_30); ub30_e4 = _sum_usages(u_e4_30)
    ub30_e4["parallel_wall_sec"] = wall_b

    m_b27_e1, _ = _aggregate_task_arm_r("E1_pure_rule_parser", "grounded_27", tasks_grounded27, e1_b_by_id, {"calls": 0, "total_tokens": 0, "wall_sec": e1_b_wall}, False)
    m_b27_e2, fail_b27_e2 = _aggregate_task_arm_r("E2_two_stage_9b_direct", "grounded_27", tasks_grounded27, e2_b_by_id, ub27_e2, False)
    m_b27_e3, fail_b27_e3 = _aggregate_task_arm_r("E3_two_stage_9b_verifier_strict", "grounded_27", tasks_grounded27, e3_b_by_id, ub27_e2, True)
    m_b27_e4_strict, fail_b27_e4 = _aggregate_task_arm_r("E4_two_stage_9b_feedback_strict", "grounded_27", tasks_grounded27, e4_b_by_id, ub27_e4, True)
    m_b27_e4_all, _ = _aggregate_task_arm_r("E4_two_stage_9b_feedback_all", "grounded_27", tasks_grounded27, e4_b_by_id, ub27_e4, False)

    m_b30_e4_strict, fail_b30_e4 = _aggregate_task_arm_r("E4_two_stage_9b_feedback_strict", "full_30", tasks_all, e4_b_by_id, ub30_e4, True)

    for tag, m in [("27-E1", m_b27_e1), ("27-E2", m_b27_e2), ("27-E3", m_b27_e3), ("27-E4_strict", m_b27_e4_strict), ("27-E4_all", m_b27_e4_all), ("30-E4_strict", m_b30_e4_strict)]:
        print(
            f"[2A-R-B {tag:12s}] ver={m['plan_verified_count']}/{m['total_tasks']} unsup={m['unsupported_environment_count']} unvSub={m['unverified_goal_substitutions']} | "
            f"nec={m['necessary_event_coverage_rate']}% critOmit={m['critical_event_omission_rate']}% ({m['critical_event_omitted']}) | "
            f"depCausalF1={m['dependency_causal_f1']}% (directF1={m['dependency_direct_f1']}%) | io={m['io_contract_completeness_rate']}% | goal={m['final_goal_coverage_rate']}% | "
            f"cyc={m['illegal_dependency_cycles']} unvExec={m['unverified_plans_executed']} rev={m['revisions_total']}",
            flush=True,
        )

    paused_audit = {
        tid: {
            "conflict_reason": PAUSED_ENV_CONFLICT_TASKS[tid],
            "e4_plan_status": e4_b_by_id[tid]["status"],
            "e4_env_grounding_status": e4_b_by_id[tid]["env_grounding_status"],
            "executable": e4_b_by_id[tid]["verified"],
            "gate_results": e4_b_by_id[tid]["validation_report"]["gate_results"],
            "hard_errors": e4_b_by_id[tid]["validation_report"]["hard_errors"],
        }
        for tid in sorted(PAUSED_ENV_CONFLICT_TASKS.keys())
    }
    print("\n=== Paused-3 (CT10/CT19/CT20) Anti-Substitution Audit ===")
    for tid, pa in paused_audit.items():
        print(f"  {tid}: plan={pa['e4_plan_status']} env={pa['e4_env_grounding_status']} exec={pa['executable']}", flush=True)

    # 重点回归任务追踪：CT25 & CT28
    print("\n=== Key Regression Tasks (CT25 & CT28) ===")
    for tid in ("CT25", "CT28"):
        r = e4_b_by_id[tid]
        print(f"  {tid}: status={r['status']} rev={r['revisions']} diffs={r['score']['diffs']} errs={[e['gate_id']+':'+e['message'] for e in r['validation_report']['hard_errors'][:2]]}", flush=True)

    # 落盘全部原始日志与失败案例
    (log_dir / "phase2a_r_a_all_200_outcomes.json").write_text(
        json.dumps(
            [
                {
                    "id": s["id"], "env_domain": s["env_domain"], "phenomena": s["phenomena"], "input": s["text"],
                    "initial_status": oc.initial_compiled.status.value, "final_status": oc.final_compiled.status.value,
                    "revisions_performed": oc.revisions_performed,
                    "initial_raw_output": oc.initial_raw_output, "initial_candidate": oc.initial_candidate,
                    "final_candidate": oc.final_candidate,
                    "structured_roles": oc.final_compiled.structured_roles.to_dict(),
                    "round_records": [r.to_dict() for r in oc.round_records], "total_usage": oc.total_usage,
                }
                for s, oc in zip(samples, outcomes_a)
                if oc is not None
            ],
            ensure_ascii=False, indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    (log_dir / "phase2a_r_b_compiled_30_plans.json").write_text(json.dumps(compiled_30_dump, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_r_a_failures_e2.json").write_text(json.dumps(fail_a_e2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_r_a_failures_e3.json").write_text(json.dumps(fail_a_e3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_r_a_failures_e4_strict.json").write_text(json.dumps(fail_a_e4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_r_b_failures_grounded27_e4.json").write_text(json.dumps(fail_b27_e4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / "phase2a_r_b_failures_full30_e4.json").write_text(json.dumps(fail_b30_e4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    results = {
        "model_config": {
            "url": client.url, "model": client.model, "temperature": 0.0, "seed": 42,
            "enable_thinking": client.enable_thinking, "max_feedback_rounds": 3,
            "two_stage_batch_size": 4, "max_workers": max_workers,
            "total_client_usage": client.usage.snapshot(),
        },
        "dataset_sha256_verified": {
            "phase1f_a_independent_200.json": sha_a,
            "phase1f_c_complex_tasks_30.json": sha_c,
            "all_match_frozen_manifest": True,
        },
        "dataset_exposure_history": EXPOSURE_HISTORY,
        "phase2a_r_a_200_samples": {
            "E1": m_a_e1, "E2": m_a_e2, "E3_strict": m_a_e3, "E4_strict": m_a_e4,
        },
        "phase2a_r_b_30_tasks": {
            "paused_env_conflict_tasks": paused_audit,
            "key_regression_tasks": {tid: {"status": e4_b_by_id[tid]["status"], "revisions": e4_b_by_id[tid]["revisions"], "score": e4_b_by_id[tid]["score"]} for tid in ("CT25", "CT28")},
            "grounded_27": {
                "E1": m_b27_e1, "E2": m_b27_e2, "E3_strict": m_b27_e3, "E4_strict": m_b27_e4_strict, "E4_all": m_b27_e4_all,
            },
            "full_30": {"E4_strict": m_b30_e4_strict},
        },
    }
    raw_out = out_dir / "phase2a_r_e1_e4_results_raw.json"
    raw_out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved full Phase 2A-R E1–E4 benchmark results -> {raw_out}", flush=True)
    return results


if __name__ == "__main__":
    run_phase2a_r_benchmark(max_workers=6)
