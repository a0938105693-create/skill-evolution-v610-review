"""Phase 1B 单元测试与 66 例黄金集量化验收：核心谓词、参数语义角色、关键约束保留、Schema 完整性。"""
from __future__ import annotations

from typing import Any, Dict, List

from v700_clean.core.event_semantics import norm_token
from v700_clean.core.semantic_parser import (
    compile_and_validate_llm_frame_candidate,
    parse_event_text_to_frame,
)
from v700_clean.tests.golden_60_cases import GOLDEN_66_CASES


def evaluate_golden_66_parsing() -> Dict[str, Any]:
    total = len(GOLDEN_66_CASES)
    assert total >= 60, f"Expected >=60 golden cases, got {total}"

    pred_ok = 0
    role_ok = 0
    role_total = 0
    constraint_ok = 0
    constraint_total = 0
    schema_ok = 0
    failures: List[Dict[str, Any]] = []

    for case in GOLDEN_66_CASES:
        frame = parse_event_text_to_frame(case["text"], env_domain=case["env_domain"], provenance_task_id=case["id"])
        exp = case["expected"]
        case_errs: List[str] = []

        # 1. Schema 完整性
        v_errs = frame.validate(strict_verified=False)
        if not v_errs:
            schema_ok += 1
        else:
            case_errs.append(f"schema_errors={v_errs}")

        # 2. 核心谓词准确率
        got_pred = norm_token(frame.slot3_predicate.canonical_value)
        if got_pred == norm_token(exp["predicate"]):
            pred_ok += 1
        else:
            case_errs.append(f"predicate got={got_pred!r} exp={exp['predicate']!r}")

        # 3. 参数语义角色准确率（subject, object, instrument, destination, obj_attr, result_predicative, quantifier）
        checks = [
            ("subject", frame.slot1_subject_with_attr.subject.canonical_value, exp.get("subject")),
            ("object", frame.slot5_object.canonical_value, exp.get("object")),
            ("instrument", frame.slot6_complement.instrument_or_tool.canonical_value, exp.get("instrument")),
            ("destination", frame.slot6_complement.target_or_destination.canonical_value, exp.get("destination")),
            ("obj_attr", frame.slot4_object_modifier.obj_attr_pred.canonical_value, exp.get("obj_attr")),
            ("result_predicative", frame.slot6_complement.result_predicative.canonical_value, exp.get("result_predicative")),
            ("quantifier", frame.slot4_object_modifier.quantifier.value, exp.get("quantifier")),
            ("quant_count", str(frame.slot4_object_modifier.quant_count) if frame.slot4_object_modifier.quant_count is not None else None, str(exp["quant_count"]) if "quant_count" in exp else None),
            ("stage_kind", frame.stage_kind.value, exp.get("stage_kind")),
        ]
        for role_name, got_v, exp_v in checks:
            if exp_v is None:
                continue
            role_total += 1
            if norm_token(got_v) == norm_token(exp_v):
                role_ok += 1
            else:
                case_errs.append(f"role.{role_name} got={got_v!r} exp={exp_v!r}")

        if "min_branches" in exp:
            role_total += 1
            if len(frame.conditional_branches) >= exp["min_branches"]:
                role_ok += 1
            else:
                case_errs.append(f"branches got={len(frame.conditional_branches)} exp>={exp['min_branches']}")

        # 4. 关键约束与排斥条件保留率（必须 100%）
        c_blob = norm_token(frame.five_tuple.C) + " " + norm_token(frame.slot6_complement.extra_constraint.canonical_value)
        for req_c in exp.get("constraints_must_contain") or []:
            constraint_total += 1
            if norm_token(req_c) in c_blob:
                constraint_ok += 1
            else:
                case_errs.append(f"missing_constraint:{req_c!r} in C={frame.five_tuple.C!r}")
        for req_ex in exp.get("exclusions") or []:
            constraint_total += 1
            if norm_token(req_ex) in frame.all_exclusions():
                constraint_ok += 1
            else:
                case_errs.append(f"missing_exclusion:{req_ex!r} in excl={sorted(frame.all_exclusions())}")

        if case_errs:
            failures.append({"id": case["id"], "category": case["category"], "text": case["text"], "errors": case_errs})

    metrics = {
        "total_cases": total,
        "predicate_accuracy": round(pred_ok / total * 100.0, 2),
        "predicate_hits": f"{pred_ok}/{total}",
        "role_accuracy": round(role_ok / max(1, role_total) * 100.0, 2),
        "role_hits": f"{role_ok}/{role_total}",
        "constraint_retention_rate": round(constraint_ok / max(1, constraint_total) * 100.0, 2),
        "constraint_hits": f"{constraint_ok}/{constraint_total}",
        "schema_completeness_rate": round(schema_ok / total * 100.0, 2),
        "schema_hits": f"{schema_ok}/{total}",
        "failures": failures,
    }
    return metrics


def test_1b_llm_candidate_validation_fail_closed() -> None:
    # 缺失必填字段 -> 拒绝
    f1, e1 = compile_and_validate_llm_frame_candidate({"predicate": "move"}, env_domain="scienceworld")
    assert f1 is None and any("missing_required_candidate_key" in x for x in e1), e1

    # 运行期占位变量作为 concrete 实参 -> 拒绝 (Requirement 5)
    f2, e2 = compile_and_validate_llm_frame_candidate(
        {"subject": "agent", "predicate": "refund", "object": "last_request_amount"},
        env_domain="appworld",
    )
    assert f2 is None and any("runtime_or_placeholder_concrete_arg" in x for x in e2), e2

    # 布尔门禁 False -> 拒绝 (Requirement 4)
    f3, e3 = compile_and_validate_llm_frame_candidate(
        {"subject": "agent", "predicate": "move", "object": "metal pot", "verified": False},
        env_domain="scienceworld",
    )
    assert f3 is None and any("gate_key_not_true:verified" in x for x in e3), e3

    # 合法候选 -> 编译通过且五元组完整
    f4, e4 = compile_and_validate_llm_frame_candidate(
        {
            "subject": "agent",
            "predicate": "move",
            "object": "metal pot",
            "target_or_destination": "blue box",
            "verified": True,
        },
        env_domain="scienceworld",
    )
    assert f4 is not None and e4 == [] and f4.five_tuple.validate() == [], (f4, e4)
    print("PASS test_1b_llm_candidate_validation_fail_closed")


def run_all() -> Dict[str, Any]:
    test_1b_llm_candidate_validation_fail_closed()
    m = evaluate_golden_66_parsing()
    print(
        f"GOLDEN 66 METRICS: pred={m['predicate_accuracy']}% ({m['predicate_hits']}), "
        f"role={m['role_accuracy']}% ({m['role_hits']}), "
        f"constraints={m['constraint_retention_rate']}% ({m['constraint_hits']}), "
        f"schema={m['schema_completeness_rate']}% ({m['schema_hits']}), "
        f"failures={len(m['failures'])}"
    )
    for f in m["failures"]:
        print("  FAIL CASE:", f)
    assert m["predicate_accuracy"] >= 95.0, m
    assert m["role_accuracy"] >= 95.0, m
    assert m["constraint_retention_rate"] == 100.0, m
    assert m["schema_completeness_rate"] == 100.0, m
    print("ALL PHASE 1B TESTS & 66-CASE GOLDEN THRESHOLDS PASSED!")
    return m


if __name__ == "__main__":
    run_all()
