"""Phase 1F 全量评测与失败归因运行器（1F-A + 1F-B + 1F-C + 1F-D）。

严格遵循科研诚信原则：
1. 读取已冻结的 SHA-256 独立测试集（绝不混入 66 例旧黄金案例）；
2. 逐项计算全部细粒度指标（Precision / Recall / F1 / Exact Full-Structure Match / Constraint Recall / Quantifier / Branch /
   9 项范围代数数学性质 / 30 复杂任务必要事件覆盖率与关键事件遗漏率）；
3. 对全部失败样本做 6 分类归因（1F-D），并完整保存 `{input, actual_output, intermediate_structure, expected_structure, diff, category, root_cause}`。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "audit" / "v700_phase1f" / "property_tests"))

from v700_clean.core.event_semantics import norm_token
from v700_clean.core.semantic_parser import parse_event_text_to_frame
from test_phase1f_b_scope_algebra_properties import run_property_suite


def _token_overlap_match(got: str, exp: str) -> bool:
    g = norm_token(got)
    e = norm_token(exp)
    if g == e:
        return True
    # 仅允许冠词/单复数尾部 s 的最小标准化（严格不放宽核心语义）
    if g.rstrip("s") == e.rstrip("s") and len(g) >= 3:
        return True
    return False


def eval_phase1f_a(ds_path: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """在冻结的 200 例独立复杂语义集上评测当前 `v700_clean/core/semantic_parser.py`（未修改版）。"""
    data = json.loads(ds_path.read_text(encoding="utf-8"))
    samples = data["samples"]
    n = len(samples)
    assert n == 200, n

    pred_ok = 0
    role_tp = 0
    role_fp = 0
    role_fn = 0
    role_slot_correct = 0
    role_slot_total = 0

    constraint_hit = 0
    constraint_total = 0
    quant_ok = 0
    branch_ok = 0
    branch_tp = 0
    branch_pos_total = 0
    exact_match = 0

    failures: List[Dict[str, Any]] = []
    by_phenom: Dict[str, Dict[str, int]] = {}

    for s in samples:
        frame = parse_event_text_to_frame(s["text"], env_domain=s["env_domain"], provenance_task_id=s["id"])
        ref = s["reference"]
        diffs: List[str] = []
        cats: Set[str] = set()

        # 1. 核心谓词
        got_pred = norm_token(frame.slot3_predicate.canonical_value)
        exp_pred = norm_token(ref["primary_predicate"])
        if got_pred == exp_pred:
            pred_ok += 1
        else:
            diffs.append(f"primary_predicate: got={got_pred!r} vs exp={exp_pred!r}")
            cats.add("lexical_syntactic_parse_failure")

        # 2. 参数角色（subject, object, instrument, destination, primary_obj_attr）
        got_attrs = [norm_token(a.canonical_value) for a in frame.slot4_object_modifier.obj_attrs if norm_token(a.canonical_value) != "default_in_env"]
        exp_attrs = [norm_token(a) for a in (ref.get("obj_attrs") or [])]

        role_pairs = [
            ("subject", frame.slot1_subject_with_attr.subject.canonical_value, ref["subject"]),
            ("object", frame.slot5_object.canonical_value, ref["object"]),
            ("instrument", frame.slot6_complement.instrument_or_tool.canonical_value, ref["instrument"]),
            ("destination", frame.slot6_complement.target_or_destination.canonical_value, ref["destination"]),
        ]
        for rname, gv, ev in role_pairs:
            role_slot_total += 1
            gn, en = norm_token(gv), norm_token(ev)
            g_present = gn not in ("", "default_in_env", "agent")
            e_present = en not in ("", "default_in_env", "agent")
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

        # 多重定语/属性角色检查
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
        if got_q == exp_q and (exp_q != "exists_k" or got_qc == exp_qc):
            quant_ok += 1
        else:
            diffs.append(f"quantifier: got=({got_q},{got_qc}) vs exp=({exp_q},{exp_qc})")
            cats.add("event_role_identification_failure")

        # 4. 关键约束与排斥条件召回
        c_blob = norm_token(frame.five_tuple.C) + " " + norm_token(frame.slot6_complement.extra_constraint.canonical_value) + " " + " ".join(norm_token(a.canonical_value) for a in frame.slot2_adverbials)
        missing_c: List[str] = []
        for req_c in ref.get("constraints") or []:
            constraint_total += 1
            rc = norm_token(req_c)
            # 要求核心内容词均保留在约束字段中（不止出现在原句，必须被解析器提取进约束/状语！）
            rc_words = [w for w in rc.replace("'", "").split() if len(w) >= 3 and w not in ("the", "and", "any")]
            if rc in c_blob or (rc_words and all(w in c_blob for w in rc_words)):
                constraint_hit += 1
            else:
                missing_c.append(req_c)
        got_excls = frame.all_exclusions()
        for req_ex in ref.get("exclusions") or []:
            constraint_total += 1
            if norm_token(req_ex) in got_excls or any(norm_token(req_ex) in gx for gx in got_excls):
                constraint_hit += 1
            else:
                missing_c.append(f"exclusion:{req_ex}")
        if missing_c:
            diffs.append(f"missing_constraints: {missing_c}")
            cats.add("logical_constraint_loss")

        # 5. 条件分支识别
        got_branch = len(frame.conditional_branches) >= 2
        exp_branch = bool(ref["has_conditional_branch"])
        if exp_branch:
            branch_pos_total += 1
        if got_branch == exp_branch:
            branch_ok += 1
            if exp_branch:
                branch_tp += 1
        else:
            diffs.append(f"conditional_branch: got={got_branch}(n={len(frame.conditional_branches)}) vs exp={exp_branch}")
            cats.add("logical_constraint_loss")

        # 6. 多事件嵌套完整性（单事件解析器只能提取 1 个谓词 -> 多事件嵌套句必然遗漏后续子事件！）
        nested_preds = [norm_token(p) for p in (ref.get("nested_predicates") or [])]
        if len(nested_preds) > 1:
            missing_sub_ev = [p for p in nested_preds if p != got_pred]
            if missing_sub_ev:
                diffs.append(f"omitted_nested_events: missing={missing_sub_ev} (single-frame parser emits only 1 predicate)")
                cats.add("task_structure_omission")

        is_exact = len(diffs) == 0
        if is_exact:
            exact_match += 1
        else:
            # 选取主归因类别（优先级：任务结构遗漏/逻辑约束丢失/句法失败/角色失败）
            prio = [
                "task_structure_omission",
                "logical_constraint_loss",
                "lexical_syntactic_parse_failure",
                "event_role_identification_failure",
                "scope_algebra_error",
                "reference_annotation_ambiguity",
            ]
            primary_cat = next((c for c in prio if c in cats), "lexical_syntactic_parse_failure")
            failures.append({
                "id": s["id"],
                "env_domain": s["env_domain"],
                "phenomena": s["phenomena"],
                "input": s["text"],
                "actual_output": {
                    "predicate": frame.slot3_predicate.canonical_value,
                    "subject": frame.slot1_subject_with_attr.subject.canonical_value,
                    "object": frame.slot5_object.canonical_value,
                    "obj_attrs": got_attrs,
                    "instrument": frame.slot6_complement.instrument_or_tool.canonical_value,
                    "destination": frame.slot6_complement.target_or_destination.canonical_value,
                    "quantifier": frame.slot4_object_modifier.quantifier.value,
                    "quant_count": frame.slot4_object_modifier.quant_count,
                    "constraints_C": frame.five_tuple.C,
                    "exclusions": sorted(got_excls),
                    "branches": [b.to_dict() for b in frame.conditional_branches],
                    "stage_kind": frame.stage_kind.value,
                },
                "intermediate_structure": frame.to_dict(),
                "expected_structure": ref,
                "diff": diffs,
                "category": primary_cat,
                "all_categories": sorted(cats),
            })

        for ph in s["phenomena"]:
            st = by_phenom.setdefault(ph, {"total": 0, "exact": 0, "pred_ok": 0})
            st["total"] += 1
            if is_exact:
                st["exact"] += 1
            if got_pred == exp_pred:
                st["pred_ok"] += 1

    precision = round(role_tp / max(1, role_tp + role_fp) * 100.0, 2)
    recall = round(role_tp / max(1, role_tp + role_fn) * 100.0, 2)
    f1 = round(2 * precision * recall / max(1e-9, precision + recall), 2)
    c_recall = round(constraint_hit / max(1, constraint_total) * 100.0, 2)

    metrics = {
        "total_samples": n,
        "core_predicate_accuracy": round(pred_ok / n * 100.0, 2),
        "core_predicate_hits": f"{pred_ok}/{n}",
        "param_role_accuracy": round(role_slot_correct / max(1, role_slot_total) * 100.0, 2),
        "param_role_hits": f"{role_slot_correct}/{role_slot_total}",
        "role_precision": precision,
        "role_recall": recall,
        "role_f1": f1,
        "key_constraint_recall": c_recall,
        "key_constraint_omission_rate": round(100.0 - c_recall, 2),
        "key_constraint_hits": f"{constraint_hit}/{constraint_total}",
        "quantifier_accuracy": round(quant_ok / n * 100.0, 2),
        "quantifier_hits": f"{quant_ok}/{n}",
        "conditional_branch_accuracy": round(branch_ok / n * 100.0, 2),
        "conditional_branch_positive_recall": round(branch_tp / max(1, branch_pos_total) * 100.0, 2),
        "conditional_branch_pos_hits": f"{branch_tp}/{branch_pos_total}",
        "exact_full_structure_match_rate": round(exact_match / n * 100.0, 2),
        "exact_match_hits": f"{exact_match}/{n}",
        "failure_count": len(failures),
        "by_phenomenon": {
            k: {
                "total": v["total"],
                "pred_acc": round(v["pred_ok"] / v["total"] * 100.0, 2),
                "exact_match_rate": round(v["exact"] / v["total"] * 100.0, 2),
            }
            for k, v in sorted(by_phenom.items())
        },
    }
    return metrics, failures


def eval_phase1f_c(ds_path: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """在冻结的 30 道独立复杂长程任务集上，诚实评测当前 Phase 1 模块（无任务级规划编译器！）的结构覆盖率与遗漏率。"""
    data = json.loads(ds_path.read_text(encoding="utf-8"))
    tasks = data["tasks"]
    assert len(tasks) == 30, len(tasks)

    total_req_events = 0
    covered_req_events = 0
    total_crit_events = 0
    omitted_crit_events = 0
    total_deps = 0
    matched_deps = 0
    total_io_slots = 0
    complete_io_slots = 0
    total_final_criteria = 0
    covered_final_criteria = 0

    failures: List[Dict[str, Any]] = []

    for t in tasks:
        # 当前 Phase 1 仅包含单事件解析器 `parse_event_text_to_frame`（尚未实现 Phase 2 的任务级 DAG/IO 规划编译器）
        # 严格按当前真实实现运行，绝不伪造任务分解能力！
        frame = parse_event_text_to_frame(t["instruction"], env_domain=t["env_domain"], provenance_task_id=t["task_id"])
        got_pred = norm_token(frame.slot3_predicate.canonical_value)
        got_obj = norm_token(frame.slot5_object.canonical_value)

        req_evs = t["required_events"]
        total_req_events += len(req_evs)
        crit_evs = [e for e in req_evs if e["critical"]]
        total_crit_events += len(crit_evs)

        # 单事件帧最多只能匹配 1 个必要事件
        matched_ids: Set[str] = set()
        for e in req_evs:
            if norm_token(e["predicate"]) == got_pred and (
                norm_token(e["object"]) in got_obj or got_obj in norm_token(e["object"]) or norm_token(e["object"]) == "default_in_env"
            ):
                matched_ids.add(e["event_id"])
                break

        covered_req_events += len(matched_ids)
        omitted_crit = [e["event_id"] for e in crit_evs if e["event_id"] not in matched_ids]
        omitted_crit_events += len(omitted_crit)

        # 单事件帧无法输出多事件 DAG 依赖边（0 边）
        deps = t["dependencies"]
        total_deps += len(deps)
        matched_deps += 0

        # 单事件帧的 I/O 契约仅覆盖 1 个事件且无跨阶段 S_mid 链路
        total_io_slots += len(req_evs)
        if matched_ids and frame.five_tuple.validate() == []:
            complete_io_slots += 1

        # 最终验收标准覆盖：需覆盖全部关键终局事件与分支
        fc_list = t["final_acceptance_criteria"]
        total_final_criteria += len(fc_list)
        # 仅当单帧的 O 显式命中全部终局事件才算覆盖（对于 3–7 步长程任务，单帧无法覆盖多终局验收）
        fc_hits = 0
        for fc in fc_list:
            fc_words = [w for w in norm_token(fc).split() if len(w) >= 4]
            o_txt = norm_token(frame.five_tuple.O + " " + frame.five_tuple.G + " " + frame.five_tuple.C)
            if fc_words and all(w in o_txt for w in fc_words):
                fc_hits += 1
        covered_final_criteria += fc_hits

        if omitted_crit or len(deps) > 0 or fc_hits < len(fc_list):
            failures.append({
                "id": t["task_id"],
                "env_domain": t["env_domain"],
                "input": t["instruction"],
                "actual_output": {
                    "extracted_event_count": 1,
                    "single_frame_predicate": got_pred,
                    "single_frame_object": got_obj,
                    "extracted_dependencies": [],
                    "extracted_parallel_groups": [],
                    "extracted_branches": [b.to_dict() for b in frame.conditional_branches],
                },
                "intermediate_structure": frame.to_dict(),
                "expected_structure": {
                    "required_event_ids": [e["event_id"] + ":" + e["predicate"] for e in req_evs],
                    "dependencies": deps,
                    "parallel_groups": t["parallel_groups"],
                    "conditional_branches": t["conditional_branches"],
                    "final_acceptance_criteria": fc_list,
                },
                "diff": [
                    f"omitted_critical_events={len(omitted_crit)}/{len(crit_evs)} ({omitted_crit})",
                    f"omitted_dependencies={len(deps)}/{len(deps)}",
                    f"uncovered_final_criteria={len(fc_list) - fc_hits}/{len(fc_list)}",
                ],
                "category": "task_structure_omission",
                "root_cause": "Phase 1 S1 仅实现单事件语义帧解析器，尚未构建 Phase 2 的多事件长程任务结构编译器（DAG/IO/并行/分支拆解），因此在复杂长程任务上必然遗漏后续关键子事件与依赖边。",
            })

    metrics = {
        "total_tasks": len(tasks),
        "necessary_event_coverage_rate": round(covered_req_events / max(1, total_req_events) * 100.0, 2),
        "necessary_event_hits": f"{covered_req_events}/{total_req_events}",
        "critical_event_omission_rate": round(omitted_crit_events / max(1, total_crit_events) * 100.0, 2),
        "critical_event_omitted": f"{omitted_crit_events}/{total_crit_events}",
        "dependency_accuracy": round(matched_deps / max(1, total_deps) * 100.0, 2),
        "dependency_hits": f"{matched_deps}/{total_deps}",
        "io_contract_completeness_rate": round(complete_io_slots / max(1, total_io_slots) * 100.0, 2),
        "io_contract_hits": f"{complete_io_slots}/{total_io_slots}",
        "final_goal_coverage_rate": round(covered_final_criteria / max(1, total_final_criteria) * 100.0, 2),
        "final_goal_hits": f"{covered_final_criteria}/{total_final_criteria}",
        "failure_count": len(failures),
    }
    return metrics, failures


def run_all(tag: str = "baseline_unmodified_4f3d7c4") -> Dict[str, Any]:
    base = REPO / "audit" / "v700_phase1f"
    ds_a = base / "datasets" / "phase1f_a_independent_200.json"
    ds_c = base / "datasets" / "phase1f_c_complex_tasks_30.json"

    m_a, fail_a = eval_phase1f_a(ds_a)
    m_b = run_property_suite(seed=20261209)
    m_c, fail_c = eval_phase1f_c(ds_c)

    # 1F-D: 统一 6 分类归因统计
    fail_b_structured = [
        {
            "id": f"PROP_{idx+1:03d}_{ce['property']}",
            "input": ce,
            "actual_output": ce.get("got") or ce.get("rel_AC") or ce.get("rel_xB") or ce.get("rel_BA"),
            "intermediate_structure": {k: v for k, v in ce.items() if k in ("A", "B", "C", "member_x", "slot")},
            "expected_structure": ce.get("expected") or ce.get("expected_BA") or "partial_order_or_semantic_inclusion_invariant",
            "diff": [f"property_violation:{ce['property']}"],
            "category": "scope_algebra_error",
            "root_cause": f"Scope algebra property violated: {ce['property']}",
        }
        for idx, ce in enumerate(m_b["counterexamples"])
    ]

    all_six_cats = [
        "lexical_syntactic_parse_failure",
        "event_role_identification_failure",
        "logical_constraint_loss",
        "scope_algebra_error",
        "task_structure_omission",
        "reference_annotation_ambiguity",
    ]
    attr_counts = {c: 0 for c in all_six_cats}
    for f in fail_a + fail_b_structured + fail_c:
        attr_counts[f["category"]] = attr_counts.get(f["category"], 0) + 1

    err_dir = base / "error_cases"
    err_dir.mkdir(parents=True, exist_ok=True)
    (err_dir / f"phase1f_a_failures_{tag}.json").write_text(json.dumps(fail_a, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / f"phase1f_b_counterexamples_{tag}.json").write_text(json.dumps(fail_b_structured, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (err_dir / f"phase1f_c_failures_{tag}.json").write_text(json.dumps(fail_c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "evaluation_tag": tag,
        "python_executable": sys.executable,
        "dataset_sha256": {
            "phase1f_a_independent_200.json": hashlib.sha256(ds_a.read_bytes()).hexdigest(),
            "phase1f_c_complex_tasks_30.json": hashlib.sha256(ds_c.read_bytes()).hexdigest(),
        },
        "phase1f_a": m_a,
        "phase1f_b": {k: v for k, v in m_b.items() if k != "counterexamples"},
        "phase1f_c": m_c,
        "phase1f_d_failure_attribution": {
            "total_recorded_failures": len(fail_a) + len(fail_b_structured) + len(fail_c),
            "counts_by_category": attr_counts,
        },
    }

    print(f"\n================ PHASE 1F EVALUATION [{tag}] ================")
    print("1F-A (200 Independent Complex Event Samples):")
    print(
        f"  pred_acc={m_a['core_predicate_accuracy']}% ({m_a['core_predicate_hits']}) | "
        f"role_acc={m_a['param_role_accuracy']}% ({m_a['param_role_hits']}) | "
        f"P={m_a['role_precision']}% R={m_a['role_recall']}% F1={m_a['role_f1']}%"
    )
    print(
        f"  constraint_recall={m_a['key_constraint_recall']}% (omission={m_a['key_constraint_omission_rate']}%, {m_a['key_constraint_hits']}) | "
        f"quant_acc={m_a['quantifier_accuracy']}% ({m_a['quantifier_hits']}) | "
        f"branch_acc={m_a['conditional_branch_accuracy']}% (pos_recall={m_a['conditional_branch_positive_recall']}%, {m_a['conditional_branch_pos_hits']}) | "
        f"exact_match={m_a['exact_full_structure_match_rate']}% ({m_a['exact_match_hits']})"
    )
    print("\n1F-B (2,000 Automated Scope Algebra Property Tests):")
    print(f"  overall={m_b['total_passed']}/{m_b['total_property_cases']} ({m_b['overall_pass_rate']}%) | failed={m_b['total_failed']}")
    for pk, pv in m_b["properties"].items():
        print(f"    {pk:46s}: {pv['passed']:4d}/{pv['total_cases']:<4d} ({pv['pass_rate']:6.2f}%) fails={pv['failed']}")
    print("\n1F-C (30 Independent Complex Long-Horizon Tasks):")
    print(
        f"  nec_event_cov={m_c['necessary_event_coverage_rate']}% ({m_c['necessary_event_hits']}) | "
        f"crit_omission={m_c['critical_event_omission_rate']}% ({m_c['critical_event_omitted']}) | "
        f"dep_acc={m_c['dependency_accuracy']}% ({m_c['dependency_hits']}) | "
        f"io_complete={m_c['io_contract_completeness_rate']}% ({m_c['io_contract_hits']}) | "
        f"final_goal_cov={m_c['final_goal_coverage_rate']}% ({m_c['final_goal_hits']})"
    )
    print("\n1F-D Failure Attribution (6 Categories):")
    print(" ", json.dumps(attr_counts, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline_unmodified_4f3d7c4"
    res = run_all(tag=tag)
    out_sc = REPO / "audit" / "v700_phase1f" / f"scorecard_{tag}.json"
    out_sc.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved scorecard -> {out_sc}")
