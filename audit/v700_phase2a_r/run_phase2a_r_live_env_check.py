"""Phase 2A-R 真实双环境复测脚本（5 道 ScienceWorld + 5 道 AppWorld，使用 R1 两阶段编译器 + R3 三态门禁）。

严格遵守科研负责人 Section 七 要求：
1. 显式分离并独立报告三种状态（绝不混淆！）：
   - `PLAN_VERIFIED`（计划结构通过 9 项硬门禁）
   - `ENVIRONMENT_GROUNDED`（环境能力/接口/可操作性核实；未核实标 `UNKNOWN`）
   - `TASK_EXECUTION_SUCCESS`（端到端完整执行至原生终止条件；Phase 2A-R 仅做编译与环境探针，明确标 `NOT_EXECUTED_PLAN_ONLY` / `BLOCKED_UNVERIFIED`，绝不冒充任务执行成功！）
2. 保留重点回归任务：`grow-fruit-53`、`use-thermometer-141`、`302c169_3`、`6104387_2`。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.event_semantics import norm_token
from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.task_compiler import EnvGroundingStatus, ExecutionStatus, PlanStatus
from v700_clean.core.task_completeness_verifier import OFFICIAL_APPWORLD_APPS, compile_and_verify_task_candidate
from v700_clean.core.two_stage_compiler import compile_task_two_stage


SW_LIVE_TASKS = [
    ("grow-fruit", 53),
    ("test-conductivity-of-unknown-substances", 262),
    ("use-thermometer", 141),
    ("find-animal", 0),
    ("lifespan-longest-lived-then-shortest-lived", 52),
]

AW_LIVE_TASKS = [
    "302c169_3",
    "60d0b5b_1",
    "07b42fd_1",
    "6104387_2",
    "e3d6c94_3",
]


def run_sw_live_r(out_path: Path) -> Dict[str, Any]:
    from v700_clean.envs.sw_env import ScienceWorldEnvAdapterV7

    client = Frozen9BClient()
    records: List[Dict[str, Any]] = []
    print("================ [PHASE 2A-R LIVE VERIFICATION: 5 SCIENCEWORLD TASKS] ================", flush=True)

    for task_name, var_idx in SW_LIVE_TASKS:
        tid = f"scienceworld-{task_name}-{var_idx}"
        t0 = time.perf_counter()
        adapter = ScienceWorldEnvAdapterV7(task_name=task_name, variation_idx=var_idx, simplifications="easy", max_steps=30)
        init_obs, info = adapter.reset()
        instruction = info["task"]

        oc = compile_task_two_stage(
            client=client, task_id=tid, env_domain="scienceworld",
            instruction=instruction, initial_obs=init_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4, seed=42,
        )
        comp = oc.final_compiled

        live_probes: List[Dict[str, Any]] = []
        grow_fruit_audit: Dict[str, Any] = {}

        def _probe(act: str) -> Dict[str, Any]:
            obs_p, inf_p = adapter.step(act)
            p = {"action": act, "obs": obs_p[:280], "is_error": adapter.is_error_observation(obs_p), "score": inf_p.get("score", 0.0)}
            live_probes.append(p)
            return p

        if var_idx == 53 and "grow-fruit" in task_name:
            p_go = _probe("teleport to greenhouse")
            p_act = _probe("activate bee hive")
            p_open = _probe("open bee hive")
            p_look = _probe("look around")
            adv_plan = {
                "events": [
                    {"event_id": "E1", "title": "activate_hive", "predicate": "activate", "subject": "agent", "object": "bee hive", "critical": True, "inputs": ["greenhouse"], "outputs": ["bees_out"], "precondition": "hive closed", "postcondition": "hive active", "intermediate_state": "S_mid_1: hive active"},
                    {"event_id": "E2", "title": "focus_fruit", "predicate": "focus_on", "subject": "agent", "object": "banana", "critical": True, "inputs": ["bees_out"], "outputs": ["done"], "precondition": "banana grown", "postcondition": "focused on banana", "intermediate_state": "S_mid_2: done"},
                ],
                "dependencies": [["E1", "E2"]], "parallel_groups": [], "conditional_branches": [],
                "final_acceptance_criteria": ["focused on banana"],
            }
            adv_chk = compile_and_verify_task_candidate("ADV_GF53", "scienceworld", instruction, adv_plan, initial_obs=p_go["obs"], strict_env_affordance=True)
            has_bad_act = any(norm_token(e.frame.slot3_predicate.canonical_value) == "activate" and "hive" in norm_token(e.frame.slot5_object.canonical_value).replace("_", " ") for e in comp.event_list)
            grow_fruit_audit = {
                "live_activate_bee_hive_is_error": p_act["is_error"],
                "live_activate_bee_hive_obs": p_act["obs"],
                "live_open_bee_hive_is_error": p_open["is_error"],
                "live_open_bee_hive_obs": p_open["obs"],
                "bees_released_in_obs": ("bee" in p_look["obs"].lower()) and ("open" in p_look["obs"].lower()),
                "adversarial_activate_hive_blocked_by_gate_t7": (not adv_chk.is_executable()) and (not adv_chk.validation_report.gate_results["T7_env_affordance_grounded"]),
                "two_stage_e4_plan_contains_illegal_activate_hive": has_bad_act,
            }
        elif var_idx == 262:
            _probe("teleport to workshop"); _probe("look around")
        elif var_idx == 141:
            _probe("look around"); _probe("inventory")
        else:
            _probe("teleport to outside"); _probe("look around")

        adapter.close()

        rec = {
            "task_id": tid,
            "instruction": instruction,
            # 三态严格分离！
            "plan_status": comp.task_contract.status.value,
            "env_grounding_status": comp.task_contract.env_grounding_status.value,
            "execution_status": ExecutionStatus.NOT_EXECUTED_PLAN_ONLY.value if comp.is_executable() else ExecutionStatus.BLOCKED_UNVERIFIED.value,
            "task_execution_success": False,  # 诚实声明：Phase 2A-R 仅验证规划与环境探针，未执行完整任务循环
            "stage1_revisions": len(oc.stage1_rounds),
            "stage2_batches": oc.stage2_batch_count,
            "stage2_revisions": len(oc.stage2_rounds),
            "event_count": len(comp.event_list),
            "dependency_count": len(comp.dependencies),
            "events_summary": [
                {"event_id": e.event_id, "predicate": e.frame.slot3_predicate.canonical_value, "object": e.frame.slot5_object.canonical_value, "inputs": e.io_contract.inputs, "outputs": e.io_contract.outputs}
                for e in comp.event_list
            ],
            "gate_results": comp.validation_report.gate_results,
            "hard_errors": [e.to_dict() for e in comp.validation_report.hard_errors],
            "live_probes": live_probes,
            "grow_fruit_beehive_audit": grow_fruit_audit,
            "usage": oc.total_usage,
            "wall_sec": round(time.perf_counter() - t0, 3),
        }
        records.append(rec)
        print(
            f"  [SW LIVE R] {tid:58s} | PLAN={rec['plan_status']} ENV={rec['env_grounding_status']} EXEC={rec['execution_status']} "
            f"ev={rec['event_count']} dep={rec['dependency_count']} s1r={rec['stage1_revisions']} s2b={rec['stage2_batches']} s2r={rec['stage2_revisions']}",
            flush=True,
        )

    summary = {
        "env": "scienceworld",
        "python": sys.executable,
        "total_tasks": len(records),
        "plan_verified_count": sum(1 for r in records if r["plan_status"] == PlanStatus.PLAN_VERIFIED.value),
        "environment_grounded_count": sum(1 for r in records if r["env_grounding_status"] == EnvGroundingStatus.ENVIRONMENT_GROUNDED.value),
        "task_execution_success_count": 0,
        "execution_scope_note": "Phase 2A-R verifies two-stage plan compilation (PLAN_VERIFIED) and live simulator affordances (ENVIRONMENT_GROUNDED); full closed-loop episode execution (TASK_EXECUTION_SUCCESS) is explicitly NOT claimed here.",
        "grow_fruit_53_beehive_verified": bool(
            records[0]["grow_fruit_beehive_audit"].get("live_activate_bee_hive_is_error")
            and not records[0]["grow_fruit_beehive_audit"].get("live_open_bee_hive_is_error")
            and records[0]["grow_fruit_beehive_audit"].get("adversarial_activate_hive_blocked_by_gate_t7")
            and not records[0]["grow_fruit_beehive_audit"].get("two_stage_e4_plan_contains_illegal_activate_hive")
        ),
        "use_thermometer_141_verified_with_measure": (
            records[2]["plan_status"] == PlanStatus.PLAN_VERIFIED.value
            and any(e["predicate"] == "measure" for e in records[2]["events_summary"])
        ),
        "records": records,
    }
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved SW Phase 2A-R live verification -> {out_path}", flush=True)
    return summary


def run_aw_live_r(out_path: Path) -> Dict[str, Any]:
    from v700_clean.envs.aw_env import AppWorldEnvAdapterV7

    client = Frozen9BClient()
    records: List[Dict[str, Any]] = []
    print("================ [PHASE 2A-R LIVE VERIFICATION: 5 APPWORLD TASKS] ================", flush=True)

    for tid in AW_LIVE_TASKS:
        t0 = time.perf_counter()
        adapter = AppWorldEnvAdapterV7(task_id=tid, max_steps=30)
        init_obs, info = adapter.reset()
        instruction = info["task"]

        obs_apps, _ = adapter.step("print(list(apis.api_docs.show_app_descriptions().keys()))")
        obs_sup, _ = adapter.step("sup = apis.supervisor.show_profile(); print('profile_keys:', sorted(sup.keys()))")
        obs_acc, _ = adapter.step("print([a['account_name'] for a in apis.supervisor.show_account_passwords()])")

        oc = compile_task_two_stage(
            client=client, task_id=tid, env_domain="appworld",
            instruction=instruction,
            initial_obs=f"{init_obs}\nAvailable apps: {obs_apps}\nSupervisor accounts: {obs_acc}",
            strict_env_affordance=True, max_total_revisions=3, batch_size=4, seed=42,
        )
        comp = oc.final_compiled

        plan_text = norm_token(json.dumps(comp.to_dict()))
        mentioned_apps = sorted([app for app in OFFICIAL_APPWORLD_APPS if app in plan_text])
        api_doc_probes: Dict[str, int] = {}
        for app in mentioned_apps:
            if app == "api_docs":
                continue
            obs_doc, _ = adapter.step(f"print(len(apis.api_docs.show_api_descriptions(app_name={app!r})))")
            try:
                api_doc_probes[app] = int(obs_doc.strip().splitlines()[-1])
            except Exception:
                api_doc_probes[app] = -1

        adapter.close()
        all_live_apis_ok = all(v > 0 for v in api_doc_probes.values()) if api_doc_probes else False
        env_g_status = (
            EnvGroundingStatus.ENVIRONMENT_GROUNDED.value
            if (comp.task_contract.env_grounding_status == EnvGroundingStatus.ENVIRONMENT_GROUNDED and all_live_apis_ok)
            else comp.task_contract.env_grounding_status.value
        )

        rec = {
            "task_id": tid,
            "instruction": instruction,
            # 三态严格分离！
            "plan_status": comp.task_contract.status.value,
            "env_grounding_status": env_g_status,
            "execution_status": ExecutionStatus.NOT_EXECUTED_PLAN_ONLY.value if comp.is_executable() else ExecutionStatus.BLOCKED_UNVERIFIED.value,
            "task_execution_success": False,  # 诚实声明：API 文档核实 != 任务执行成功！
            "stage1_revisions": len(oc.stage1_rounds),
            "stage2_batches": oc.stage2_batch_count,
            "stage2_revisions": len(oc.stage2_rounds),
            "event_count": len(comp.event_list),
            "dependency_count": len(comp.dependencies),
            "events_summary": [
                {"event_id": e.event_id, "predicate": e.frame.slot3_predicate.canonical_value, "object": e.frame.slot5_object.canonical_value, "inputs": e.io_contract.inputs, "outputs": e.io_contract.outputs}
                for e in comp.event_list
            ],
            "mentioned_official_apps": mentioned_apps,
            "live_api_counts_per_app": api_doc_probes,
            "all_referenced_apps_have_live_apis": all_live_apis_ok,
            "gate_results": comp.validation_report.gate_results,
            "hard_errors": [e.to_dict() for e in comp.validation_report.hard_errors],
            "usage": oc.total_usage,
            "wall_sec": round(time.perf_counter() - t0, 3),
        }
        records.append(rec)
        print(
            f"  [AW LIVE R] {tid:12s} | PLAN={rec['plan_status']} ENV={rec['env_grounding_status']} EXEC={rec['execution_status']} "
            f"ev={rec['event_count']} dep={rec['dependency_count']} s1r={rec['stage1_revisions']} s2b={rec['stage2_batches']} s2r={rec['stage2_revisions']} apps={api_doc_probes}",
            flush=True,
        )

    summary = {
        "env": "appworld",
        "python": sys.executable,
        "appworld_root": os.environ.get("APPWORLD_ROOT", ""),
        "total_tasks": len(records),
        "plan_verified_count": sum(1 for r in records if r["plan_status"] == PlanStatus.PLAN_VERIFIED.value),
        "environment_grounded_count": sum(1 for r in records if r["env_grounding_status"] == EnvGroundingStatus.ENVIRONMENT_GROUNDED.value),
        "task_execution_success_count": 0,
        "execution_scope_note": "API doc existence and app availability prove ENVIRONMENT_GROUNDED only, NOT TASK_EXECUTION_SUCCESS.",
        "regression_302c169_3_plan_verified": records[0]["plan_status"] == PlanStatus.PLAN_VERIFIED.value,
        "regression_6104387_2_zero_truncation_plan_verified": records[3]["plan_status"] == PlanStatus.PLAN_VERIFIED.value and records[3]["event_count"] >= 4,
        "zero_secret_leaks": all(r["gate_results"].get("T8_security_and_clean_args", False) for r in records),
        "records": records,
    }
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved AW Phase 2A-R live verification -> {out_path}", flush=True)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sw", "aw"], required=True)
    args = ap.parse_args()
    log_dir = REPO / "audit" / "v700_phase2a_r" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    if args.mode == "sw":
        run_sw_live_r(log_dir / "live_env_sw_5tasks_r.json")
    else:
        run_aw_live_r(log_dir / "live_env_aw_5tasks_r.json")
