"""Phase 1 汇总验收运行器：串行运行 1A -> 1B -> 1C -> 1D -> 1E 全部测试与 Probe 1–8，并输出量化评分卡 JSON。"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

from v700_clean.tests.test_phase1a_schema_and_migration import run_all as run_1a
from v700_clean.tests.test_phase1b_semantic_parser import run_all as run_1b
from v700_clean.tests.test_phase1c_scope_algebra_and_matching import run_all as run_1c
from v700_clean.tests.test_phase1d_workflow_ir_and_security import run_all as run_1d
from v700_clean.tests.test_phase1e_env_adapters_and_probes import run_all_probes_1_to_8 as run_1e


def main() -> None:
    print("================ PHASE 1 MASTER VERIFICATION ================")
    r1a = run_1a()
    r1b = run_1b()
    r1c = run_1c()
    r1d = run_1d()
    r1e = run_1e()

    summary: Dict[str, Any] = {
        "python_executable": sys.executable,
        "phase": "Phase 1 (S1: Event Semantics, Scope Algebra, Strict Workflow IR, Env Adapters)",
        "acceptance_criteria": {
            "golden_cases_count": {"actual": r1b["total_cases"], "threshold": ">=60", "passed": r1b["total_cases"] >= 60},
            "probes_1_to_8_passed": {"actual": f"{r1e['probes_passed']}/{r1e['probes_total']}", "threshold": "8/8", "passed": r1e["probes_passed"] == 8},
            "core_predicate_accuracy": {"actual": r1b["predicate_accuracy"], "threshold": ">=95.0%", "passed": r1b["predicate_accuracy"] >= 95.0},
            "param_semantic_role_accuracy": {"actual": r1b["role_accuracy"], "threshold": ">=95.0%", "passed": r1b["role_accuracy"] >= 95.0},
            "key_constraint_retention_rate": {"actual": r1b["constraint_retention_rate"], "threshold": "100.0%", "passed": r1b["constraint_retention_rate"] == 100.0},
            "cross_domain_false_matches": {"actual": r1c["cross_domain_false_matches"], "threshold": "0", "passed": r1c["cross_domain_false_matches"] == 0},
            "exclusion_false_accepts": {"actual": r1c["exclusion_false_accepts"], "threshold": "0", "passed": r1c["exclusion_false_accepts"] == 0},
            "schema_completeness_rate": {"actual": r1b["schema_completeness_rate"], "threshold": "100.0%", "passed": r1b["schema_completeness_rate"] == 100.0},
            "legacy_51_migrated_to_unverified": {
                "actual": f"{r1a['legacy_skills_migrated']}/51 (trusted={r1a['legacy_trusted_formal']}, lossless_fail={r1a['lossless_failures']})",
                "threshold": "51/51 LEGACY_UNVERIFIED & 0 trusted & 0 lossless_fail",
                "passed": r1a["legacy_skills_migrated"] == 51 and r1a["legacy_trusted_formal"] == 0 and r1a["lossless_failures"] == 0,
            },
        },
        "subphase_results": {
            "1A": r1a,
            "1B": {k: v for k, v in r1b.items() if k != "failures"},
            "1C": r1c,
            "1D": r1d,
            "1E": r1e,
        },
    }
    all_passed = all(v["passed"] for v in summary["acceptance_criteria"].values())
    summary["phase1_all_gates_passed"] = all_passed
    print("\n================ PHASE 1 QUANTITATIVE SUMMARY ================")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    assert all_passed, "One or more Phase 1 acceptance gates FAILED!"

    if len(sys.argv) >= 2 and sys.argv[1].startswith("--write-json="):
        out_path = Path(sys.argv[1].split("=", 1)[1])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote scorecard JSON to {out_path}")


if __name__ == "__main__":
    main()
