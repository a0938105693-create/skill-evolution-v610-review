"""Phase 2A-R2 (R2-4 / E7): 10 道真实环境完整闭环执行脚本（5 ScienceWorld + 5 AppWorld）。

严格科研协议：
1. 每道任务先读取真实模拟器初始状态与官方指令，随后对比编译 E4（两阶段基线）、E5（+R2-1回写）、E6（+R2-1回写+R2-2粒度门禁 T10）；
2. 将 E6 编译产物送入 `execute_verified_plan_closed_loop`（Module D 硬门禁：未达 `PLAN_VERIFIED` 必须 0 步阻断！）；
3. 执行过程中逐事件保存实际动作、脱敏环境观察、输入输出、状态转移判定、后置条件检验、失败位置以及是否触发回退/局部重规划；
4. 严格分别报告三层状态：`PLAN_VERIFIED`、`ENVIRONMENT_GROUNDED`、`TASK_EXECUTION_SUCCESS`（仅当原生模拟器返回 `won == True`）；
5. 严格 `formal_skill_promoted = False`，所有落盘结果经 `sanitize_record` 脱敏并通过 `detect_secrets` 零泄露断言！
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_executor import execute_verified_plan_closed_loop
from v700_clean.core.security import detect_secrets, sanitize_record
from v700_clean.core.task_compiler import EnvGroundingStatus, ExecutionStatus, PlanStatus
from v700_clean.core.two_stage_compiler import compile_task_two_stage

OUT_DIR = REPO / "audit/v700_phase2a_r2"
LOG_DIR = OUT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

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


def _summarize_compile(outcome: Any) -> Dict[str, Any]:
    fc = outcome.final_compiled
    return {
        "initial_status": outcome.initial_compiled.task_contract.status.value,
        "final_status": fc.task_contract.status.value,
        "env_grounding_status": fc.task_contract.env_grounding_status.value,
        "is_executable": fc.is_executable(),
        "revisions": outcome.revisions_performed,
        "event_count": len(fc.event_list),
        "events_brief": [
            f"{e.event_id}:{e.frame.slot3_predicate.canonical_value}({e.frame.slot5_object.canonical_value})"
            for e in fc.event_list
        ],
        "dep_count": len(fc.dependencies),
        "dependencies": [[d.src_event_id, d.dst_event_id] for d in fc.dependencies],
        "parallel_groups": fc.parallel_groups,
        "io_backprop_trace": outcome.io_backprop_trace,
        "granularity_audit": fc.completeness_evidence.granularity_audit,
        "gate_results": fc.validation_report.gate_results,
        "hard_errors": [e.to_dict() for e in fc.validation_report.hard_errors],
        "usage": outcome.total_usage,
    }


def run_sw_live_e7(max_steps: int = 40) -> Dict[str, Any]:
    from v700_clean.envs.sw_env import ScienceWorldEnvAdapterV7

    print(f"================ [PHASE 2A-R2 E7 LIVE EXECUTION: 5 SCIENCEWORLD TASKS (max_steps={max_steps})] ================", flush=True)
    t_all = time.perf_counter()
    records: List[Dict[str, Any]] = []

    for idx, (task_name, var_idx) in enumerate(SW_LIVE_TASKS):
        tid = f"scienceworld-{task_name}-{var_idx}"
        t0 = time.perf_counter()
        # 1. 预读取真实环境指令与初始观察，立即关闭以保证执行时全新 reset
        probe_adapter = ScienceWorldEnvAdapterV7(task_name=task_name, variation_idx=var_idx, simplifications="easy", max_steps=max_steps)
        init_obs, info = probe_adapter.reset()
        instruction = info["task"]
        probe_adapter.close()

        print(f"\n[SW {idx+1}/5] {tid} | instr={instruction[:110]}...", flush=True)

        # 2. 编译消融对照：E4（无回写无粒度） vs E5（+R2-1回写） vs E6（+R2-1回写+R2-2粒度门禁）
        c_e4 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="scienceworld",
            instruction=instruction, initial_obs=init_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=False, enable_granularity_gate=False, seed=42,
        )
        c_e5 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="scienceworld",
            instruction=instruction, initial_obs=init_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=True, enable_granularity_gate=False, seed=42,
        )
        c_e6 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="scienceworld",
            instruction=instruction, initial_obs=init_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=True, enable_granularity_gate=True, seed=42,
        )

        # 3. 使用 E6 编译结果执行真实闭环模拟（未通过门禁时 Module D 自动 0 步阻断！）
        exec_adapter = ScienceWorldEnvAdapterV7(task_name=task_name, variation_idx=var_idx, simplifications="easy", max_steps=max_steps)
        exec_client = Frozen9BClient()
        exec_res = execute_verified_plan_closed_loop(
            plan=c_e6.final_compiled,
            adapter=exec_adapter,
            client=exec_client,
            max_steps=max_steps,
            max_replans_per_task=2,
            temperature=0.0,
            seed=42,
        )

        rec = {
            "task_id": tid,
            "task_name": task_name,
            "variation_idx": var_idx,
            "env_domain": "scienceworld",
            "instruction": instruction,
            "max_steps": max_steps,
            "compile_comparison": {
                "E4_two_stage": _summarize_compile(c_e4),
                "E5_plus_io_backprop": _summarize_compile(c_e5),
                "E6_plus_backprop_granularity": _summarize_compile(c_e6),
            },
            "three_tier_status": {
                "PLAN_VERIFIED": c_e6.final_compiled.task_contract.status == PlanStatus.PLAN_VERIFIED,
                "ENVIRONMENT_GROUNDED": c_e6.final_compiled.task_contract.env_grounding_status == EnvGroundingStatus.ENVIRONMENT_GROUNDED,
                "TASK_EXECUTION_SUCCESS": exec_res.execution_status == ExecutionStatus.TASK_EXECUTION_SUCCESS.value,
                "plan_status_str": c_e6.final_compiled.task_contract.status.value,
                "env_grounding_str": c_e6.final_compiled.task_contract.env_grounding_status.value,
                "execution_status_str": exec_res.execution_status,
            },
            "execution_result": exec_res.to_dict(),
            "wall_sec_total": round(time.perf_counter() - t0, 3),
            "formal_skill_promoted": False,
        }
        records.append(rec)
        print(
            f"  => E4={c_e4.final_compiled.task_contract.status.value} | "
            f"E5={c_e5.final_compiled.task_contract.status.value} (bp_edges={len((c_e5.io_backprop_trace or {}).get('accepted_edges') or [])}) | "
            f"E6={c_e6.final_compiled.task_contract.status.value} | "
            f"EXEC={exec_res.execution_status} won={exec_res.won} score={exec_res.native_score} best={exec_res.best_score} "
            f"steps={exec_res.env_steps_executed}/{max_steps} replans={exec_res.replan_count} "
            f"fail_cat={exec_res.failure_category_name or 'NONE'} ({rec['wall_sec_total']}s)",
            flush=True,
        )

    summary = {
        "env_domain": "scienceworld",
        "model": "qwen3.5-9b-local",
        "max_steps": max_steps,
        "total_tasks": len(records),
        "e4_plan_verified_count": sum(1 for r in records if r["compile_comparison"]["E4_two_stage"]["final_status"] == "PLAN_VERIFIED"),
        "e5_plan_verified_count": sum(1 for r in records if r["compile_comparison"]["E5_plus_io_backprop"]["final_status"] == "PLAN_VERIFIED"),
        "e6_plan_verified_count": sum(1 for r in records if r["three_tier_status"]["PLAN_VERIFIED"]),
        "environment_grounded_count": sum(1 for r in records if r["three_tier_status"]["ENVIRONMENT_GROUNDED"]),
        "task_execution_success_count": sum(1 for r in records if r["three_tier_status"]["TASK_EXECUTION_SUCCESS"]),
        "unverified_plans_executed": sum(
            1 for r in records
            if (not r["three_tier_status"]["PLAN_VERIFIED"]) and r["execution_result"]["env_steps_executed"] > 0
        ),
        "avg_native_score": round(sum(r["execution_result"]["native_score"] for r in records) / max(1, len(records)), 2),
        "avg_best_score": round(sum(r["execution_result"]["best_score"] for r in records) / max(1, len(records)), 2),
        "total_replans": sum(r["execution_result"]["replan_count"] for r in records),
        "formal_skills_promoted": 0,
        "wall_sec": round(time.perf_counter() - t_all, 3),
        "records": records,
    }
    clean_summary, _ = sanitize_record(summary, redact_email_pii=False)
    dumped = json.dumps(clean_summary, indent=2, ensure_ascii=False)
    leaks = detect_secrets(dumped, include_email_pii=False)
    if leaks:
        raise RuntimeError(f"Secret leak detected in SW E7 log: {leaks}")
    out_path = LOG_DIR / "live_sw_5_tasks_e7.json"
    out_path.write_text(dumped, encoding="utf-8")
    print(f"\nSaved {out_path} (secret_leaks=0, wall={summary['wall_sec']}s)", flush=True)
    return clean_summary


def run_aw_live_e7(max_steps: int = 35) -> Dict[str, Any]:
    from v700_clean.envs.aw_env import AppWorldEnvAdapterV7

    print(f"================ [PHASE 2A-R2 E7 LIVE EXECUTION: 5 APPWORLD TASKS (max_steps={max_steps})] ================", flush=True)
    t_all = time.perf_counter()
    records: List[Dict[str, Any]] = []

    for idx, aw_tid in enumerate(AW_LIVE_TASKS):
        tid = f"appworld-{aw_tid}"
        t0 = time.perf_counter()
        # 1. 预读取真实环境指令与可用应用清单，立即关闭保证执行期全新环境
        probe_adapter = AppWorldEnvAdapterV7(task_id=aw_tid, max_steps=max_steps)
        init_obs, info = probe_adapter.reset()
        instruction = info["task"]
        apps_obs, _ = probe_adapter.step("print(list(apis.api_docs.show_app_descriptions().keys()))")
        probe_adapter.close()
        grounded_obs = f"{init_obs}\nAvailable Official Apps: {apps_obs}"

        print(f"\n[AW {idx+1}/5] {tid} | instr={instruction[:110]}...", flush=True)

        # 2. 编译消融对照：E4 vs E5 vs E6
        c_e4 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="appworld",
            instruction=instruction, initial_obs=grounded_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=False, enable_granularity_gate=False, seed=42,
        )
        c_e5 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="appworld",
            instruction=instruction, initial_obs=grounded_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=True, enable_granularity_gate=False, seed=42,
        )
        c_e6 = compile_task_two_stage(
            client=Frozen9BClient(), task_id=tid, env_domain="appworld",
            instruction=instruction, initial_obs=grounded_obs,
            strict_env_affordance=True, max_total_revisions=3, batch_size=4,
            enable_io_backprop=True, enable_granularity_gate=True, seed=42,
        )

        # 3. 执行真实闭环模拟（Module D 强制门禁）
        exec_adapter = AppWorldEnvAdapterV7(task_id=aw_tid, max_steps=max_steps)
        exec_client = Frozen9BClient()
        exec_res = execute_verified_plan_closed_loop(
            plan=c_e6.final_compiled,
            adapter=exec_adapter,
            client=exec_client,
            max_steps=max_steps,
            max_replans_per_task=2,
            temperature=0.0,
            seed=42,
        )

        rec = {
            "task_id": tid,
            "aw_task_id": aw_tid,
            "env_domain": "appworld",
            "instruction": instruction,
            "max_steps": max_steps,
            "compile_comparison": {
                "E4_two_stage": _summarize_compile(c_e4),
                "E5_plus_io_backprop": _summarize_compile(c_e5),
                "E6_plus_backprop_granularity": _summarize_compile(c_e6),
            },
            "three_tier_status": {
                "PLAN_VERIFIED": c_e6.final_compiled.task_contract.status == PlanStatus.PLAN_VERIFIED,
                "ENVIRONMENT_GROUNDED": c_e6.final_compiled.task_contract.env_grounding_status == EnvGroundingStatus.ENVIRONMENT_GROUNDED,
                "TASK_EXECUTION_SUCCESS": exec_res.execution_status == ExecutionStatus.TASK_EXECUTION_SUCCESS.value,
                "plan_status_str": c_e6.final_compiled.task_contract.status.value,
                "env_grounding_str": c_e6.final_compiled.task_contract.env_grounding_status.value,
                "execution_status_str": exec_res.execution_status,
            },
            "execution_result": exec_res.to_dict(),
            "wall_sec_total": round(time.perf_counter() - t0, 3),
            "formal_skill_promoted": False,
        }
        records.append(rec)
        ga6 = (c_e6.final_compiled.completeness_evidence.granularity_audit or {})
        print(
            f"  => E4={c_e4.final_compiled.task_contract.status.value} | "
            f"E5={c_e5.final_compiled.task_contract.status.value} | "
            f"E6={c_e6.final_compiled.task_contract.status.value} "
            f"(aop={ga6.get('AtomicOperationCoverage')}% unexp={ga6.get('UnexpandedRequiredCompositeCount')} extra={ga6.get('UnsupportedExtraEventCount')}) | "
            f"EXEC={exec_res.execution_status} won={exec_res.won} score={exec_res.native_score} "
            f"steps={exec_res.env_steps_executed}/{max_steps} replans={exec_res.replan_count} "
            f"fail_cat={exec_res.failure_category_name or 'NONE'} ({rec['wall_sec_total']}s)",
            flush=True,
        )

    summary = {
        "env_domain": "appworld",
        "model": "qwen3.5-9b-local",
        "max_steps": max_steps,
        "total_tasks": len(records),
        "e4_plan_verified_count": sum(1 for r in records if r["compile_comparison"]["E4_two_stage"]["final_status"] == "PLAN_VERIFIED"),
        "e5_plan_verified_count": sum(1 for r in records if r["compile_comparison"]["E5_plus_io_backprop"]["final_status"] == "PLAN_VERIFIED"),
        "e6_plan_verified_count": sum(1 for r in records if r["three_tier_status"]["PLAN_VERIFIED"]),
        "environment_grounded_count": sum(1 for r in records if r["three_tier_status"]["ENVIRONMENT_GROUNDED"]),
        "task_execution_success_count": sum(1 for r in records if r["three_tier_status"]["TASK_EXECUTION_SUCCESS"]),
        "unverified_plans_executed": sum(
            1 for r in records
            if (not r["three_tier_status"]["PLAN_VERIFIED"]) and r["execution_result"]["env_steps_executed"] > 0
        ),
        "avg_native_score": round(sum(r["execution_result"]["native_score"] for r in records) / max(1, len(records)), 2),
        "total_replans": sum(r["execution_result"]["replan_count"] for r in records),
        "formal_skills_promoted": 0,
        "wall_sec": round(time.perf_counter() - t_all, 3),
        "records": records,
    }
    clean_summary, _ = sanitize_record(summary, redact_email_pii=False)
    dumped = json.dumps(clean_summary, indent=2, ensure_ascii=False)
    leaks = detect_secrets(dumped, include_email_pii=False)
    if leaks:
        raise RuntimeError(f"Secret leak detected in AW E7 log: {leaks}")
    out_path = LOG_DIR / "live_aw_5_tasks_e7.json"
    out_path.write_text(dumped, encoding="utf-8")
    print(f"\nSaved {out_path} (secret_leaks=0, wall={summary['wall_sec']}s)", flush=True)
    return clean_summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["sw", "aw"], required=True)
    parser.add_argument("--max-steps", type=int, default=0)
    args = parser.parse_args()
    if args.mode == "sw":
        run_sw_live_e7(max_steps=args.max_steps or 40)
    else:
        run_aw_live_e7(max_steps=args.max_steps or 35)


if __name__ == "__main__":
    main()
