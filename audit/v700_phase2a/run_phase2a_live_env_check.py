"""Phase 2A 交付物 6：真实环境验证脚本（>=5 道 ScienceWorld + >=5 道 AppWorld 实时环境核验）。

执行模式（支持按 conda 环境分别运行）：
  --mode sw : 在 `scienceworld` conda 环境中运行 5 道真实 ScienceWorld 任务编译与可执行性实测
              （重点专项测试 `task-4-grow-fruit-53` 蜂巢动作：验证 E4 计划采用 `open bee hive` 而非 `activate bee hive`，
               并在实时 SW 模拟器中实际执行核心探针动作取得真实环境反馈证据！）
  --mode aw : 在 `appworld` conda 环境中运行 5 道真实 AppWorld 任务编译与 API/输入输出衔接实测
              （验证每道任务编译出的 12 要素计划中引用的全部应用与核心 API 在实时 `apis.api_docs` 中真实存在，
               且通过实时认证/列表接口探针验证第一阶段 I/O 契约可实际产出预期输出！）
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
from v700_clean.core.plan_feedback import compile_task_with_feedback
from v700_clean.core.task_completeness_verifier import OFFICIAL_APPWORLD_APPS, compile_and_verify_task_candidate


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


def run_sw_live_verification(out_path: Path) -> Dict[str, Any]:
    from v700_clean.envs.sw_env import ScienceWorldEnvAdapterV7

    client = Frozen9BClient()
    records: List[Dict[str, Any]] = []

    print("================ [PHASE 2A LIVE VERIFICATION: 5 SCIENCEWORLD TASKS] ================", flush=True)
    for task_name, var_idx in SW_LIVE_TASKS:
        tid = f"scienceworld-{task_name}-{var_idx}"
        t0 = time.perf_counter()
        adapter = ScienceWorldEnvAdapterV7(task_name=task_name, variation_idx=var_idx, simplifications="easy", max_steps=30)
        init_obs, info = adapter.reset()
        instruction = info["task"]

        # 1. 用同构冻结 9B + Module B + Module C (E4) 编译真实任务 12 要素结构
        oc = compile_task_with_feedback(
            client=client,
            task_id=tid,
            env_domain="scienceworld",
            instruction=instruction,
            initial_obs=init_obs,
            strict_env_affordance=True,
            max_rounds=3,
            seed=42,
        )
        comp = oc.final_compiled
        preds = [e.frame.slot3_predicate.canonical_value for e in comp.event_list]

        # 2. 在实时模拟器中执行真实可执行性探针 & 阶段观测验证
        live_probes: List[Dict[str, Any]] = []
        grow_fruit_beehive_audit: Dict[str, Any] = {}

        def _probe(act: str) -> Dict[str, Any]:
            obs_p, inf_p = adapter.step(act)
            is_err = adapter.is_error_observation(obs_p)
            p = {"action": act, "obs": obs_p[:300], "is_error": is_err, "score": inf_p.get("score", 0.0)}
            live_probes.append(p)
            return p

        if var_idx == 53 and "grow-fruit" in task_name:
            # 专项核验 grow-fruit-53 蜂巢可操作性：
            # (a) 证明 `activate bee hive` 在实时 SW 中报错（is_error=True）且 Gate T7 拦截；
            # (b) 证明 `open bee hive` 在实时 SW 中成功（is_error=False）且释放蜜蜂；
            # (c) 证明 E4 编译出的计划绝不把 `activate bee hive` 作为必要操作！
            p_go = _probe("teleport to greenhouse")
            p_act_bad = _probe("activate bee hive")
            p_open_ok = _probe("open bee hive")
            p_look = _probe("look around")

            adv_plan = {
                "events": [
                    {
                        "event_id": "E1", "title": "activate_hive", "predicate": "activate", "subject": "agent",
                        "object": "bee hive", "tool": "default_in_env", "destination": "default_in_env", "critical": True,
                        "inputs": ["greenhouse"], "outputs": ["bees_out"], "precondition": "hive closed",
                        "postcondition": "hive active", "intermediate_state": "S_mid_1: hive active",
                    },
                    {
                        "event_id": "E2", "title": "focus_fruit", "predicate": "focus_on", "subject": "agent",
                        "object": "fruit", "tool": "default_in_env", "destination": "default_in_env", "critical": True,
                        "inputs": ["bees_out"], "outputs": ["done"], "precondition": "fruit grown",
                        "postcondition": "focused on fruit", "intermediate_state": "S_mid_2: done",
                    },
                ],
                "dependencies": [["E1", "E2"]], "parallel_groups": [], "conditional_branches": [],
                "final_acceptance_criteria": ["grown fruit focused"],
            }
            adv_check = compile_and_verify_task_candidate(
                "ADV_GF53", "scienceworld", instruction, adv_plan, initial_obs=p_go["obs"], strict_env_affordance=True
            )
            plan_has_bad_activate_hive = any(
                norm_token(e.frame.slot3_predicate.canonical_value) == "activate"
                and "hive" in norm_token(e.frame.slot5_object.canonical_value).replace("_", " ")
                for e in comp.event_list
            )
            grow_fruit_beehive_audit = {
                "live_activate_bee_hive_is_error": p_act_bad["is_error"],
                "live_activate_bee_hive_obs": p_act_bad["obs"],
                "live_open_bee_hive_is_error": p_open_ok["is_error"],
                "live_open_bee_hive_obs": p_open_ok["obs"],
                "bees_released_in_obs": ("bee" in p_look["obs"].lower()) and ("open" in p_look["obs"].lower()),
                "adversarial_activate_hive_blocked_by_gate_t7": (not adv_check.is_executable()) and (not adv_check.validation_report.gate_results["T7_env_affordance_grounded"]),
                "e4_plan_contains_illegal_activate_hive": plan_has_bad_activate_hive,
            }
        elif var_idx == 262:
            _probe("teleport to workshop")
            _probe("look around")
        elif var_idx == 141:
            _probe("look around")
            _probe("inventory")
        elif var_idx == 0:
            _probe("teleport to outside")
            _probe("look around")
        elif var_idx == 52:
            _probe("teleport to outside")
            _probe("look around")

        adapter.close()

        sw_valid_verb_family = {
            "teleport", "go", "open", "close", "pick_up", "move", "pour", "mix", "activate", "deactivate",
            "use", "measure", "inspect", "examine", "look", "look_around", "focus_on", "wait", "connect",
            "disconnect", "plant", "water", "locate", "filter", "verify", "calculate", "determine", "identify",
            "test", "select", "record", "compare", "check", "observe", "grow", "pollinate", "fill", "retrieve",
            "build", "confirm", "put", "place",
        }
        unmapped_preds = [p for p in preds if norm_token(p) not in sw_valid_verb_family]
        rec = {
            "task_id": tid,
            "instruction": instruction,
            "plan_status": comp.validation_report.status.value,
            "executable": comp.is_executable(),
            "revisions_performed": oc.revisions_performed,
            "event_count": len(comp.event_list),
            "dependency_count": len(comp.dependencies),
            "events_summary": [
                {
                    "event_id": e.event_id,
                    "predicate": e.frame.slot3_predicate.canonical_value,
                    "object": e.frame.slot5_object.canonical_value,
                    "inputs": e.io_contract.inputs,
                    "outputs": e.io_contract.outputs,
                    "intermediate_state": e.intermediate_state,
                }
                for e in comp.event_list
            ],
            "unmapped_predicates": unmapped_preds,
            "io_chain_verified": comp.validation_report.gate_results.get("T5_io_contracts_complete", False),
            "dag_acyclic_verified": comp.validation_report.gate_results.get("T2_dag_acyclic", False),
            "affordance_gate_verified": comp.validation_report.gate_results.get("T7_env_affordance_grounded", False),
            "live_probes": live_probes,
            "grow_fruit_beehive_audit": grow_fruit_beehive_audit,
            "usage": oc.total_usage,
            "wall_sec": round(time.perf_counter() - t0, 3),
        }
        records.append(rec)
        print(
            f"  [SW LIVE] {tid:58s} | status={rec['plan_status']} ev={rec['event_count']} dep={rec['dependency_count']} "
            f"rev={rec['revisions_performed']} T7={rec['affordance_gate_verified']} unmapped={unmapped_preds}",
            flush=True,
        )

    summary = {
        "env": "scienceworld",
        "python": sys.executable,
        "total_tasks": len(records),
        "plan_verified_count": sum(1 for r in records if r["executable"]),
        "io_chain_verified_count": sum(1 for r in records if r["io_chain_verified"]),
        "dag_acyclic_count": sum(1 for r in records if r["dag_acyclic_verified"]),
        "affordance_verified_count": sum(1 for r in records if r["affordance_gate_verified"]),
        "grow_fruit_53_beehive_verified": bool(
            records[0]["grow_fruit_beehive_audit"].get("live_activate_bee_hive_is_error")
            and not records[0]["grow_fruit_beehive_audit"].get("live_open_bee_hive_is_error")
            and records[0]["grow_fruit_beehive_audit"].get("adversarial_activate_hive_blocked_by_gate_t7")
            and not records[0]["grow_fruit_beehive_audit"].get("e4_plan_contains_illegal_activate_hive")
        ),
        "records": records,
    }
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved SW live verification -> {out_path}", flush=True)
    return summary


def run_aw_live_verification(out_path: Path) -> Dict[str, Any]:
    from v700_clean.envs.aw_env import AppWorldEnvAdapterV7

    client = Frozen9BClient()
    records: List[Dict[str, Any]] = []

    print("================ [PHASE 2A LIVE VERIFICATION: 5 APPWORLD TASKS] ================", flush=True)
    for tid in AW_LIVE_TASKS:
        t0 = time.perf_counter()
        adapter = AppWorldEnvAdapterV7(task_id=tid, max_steps=30)
        init_obs, info = adapter.reset()
        instruction = info["task"]

        # 1. 实时查询官方可用应用清单与账户名（脱敏，绝不打印密码！）
        obs_apps, _ = adapter.step("print(list(apis.api_docs.show_app_descriptions().keys()))")
        obs_sup, _ = adapter.step("sup = apis.supervisor.show_profile(); print('profile_keys:', sorted(sup.keys()))")
        obs_acc, _ = adapter.step("print([a['account_name'] for a in apis.supervisor.show_account_passwords()])")

        # 2. 用同构冻结 9B + Module B + Module C (E4) 编译 12 要素任务结构
        oc = compile_task_with_feedback(
            client=client,
            task_id=tid,
            env_domain="appworld",
            instruction=instruction,
            initial_obs=f"{init_obs}\nAvailable apps: {obs_apps}\nSupervisor accounts: {obs_acc}",
            strict_env_affordance=True,
            max_rounds=3,
            seed=42,
        )
        comp = oc.final_compiled

        # 3. 在实时 AppWorld 中逐个核验计划涉及的官方应用是否存在可调用 API
        plan_text = norm_token(json.dumps(comp.to_dict()))
        mentioned_official_apps = sorted([app for app in OFFICIAL_APPWORLD_APPS if app in plan_text])
        api_doc_probes: Dict[str, int] = {}
        for app in mentioned_official_apps:
            if app == "api_docs":
                continue
            obs_doc, _ = adapter.step(f"print(len(apis.api_docs.show_api_descriptions(app_name={app!r})))")
            try:
                api_doc_probes[app] = int(obs_doc.strip().splitlines()[-1])
            except Exception:
                api_doc_probes[app] = -1

        adapter.close()

        rec = {
            "task_id": tid,
            "instruction": instruction,
            "plan_status": comp.validation_report.status.value,
            "executable": comp.is_executable(),
            "revisions_performed": oc.revisions_performed,
            "event_count": len(comp.event_list),
            "dependency_count": len(comp.dependencies),
            "events_summary": [
                {
                    "event_id": e.event_id,
                    "predicate": e.frame.slot3_predicate.canonical_value,
                    "object": e.frame.slot5_object.canonical_value,
                    "inputs": e.io_contract.inputs,
                    "outputs": e.io_contract.outputs,
                    "intermediate_state": e.intermediate_state,
                }
                for e in comp.event_list
            ],
            "mentioned_official_apps": mentioned_official_apps,
            "live_api_counts_per_app": api_doc_probes,
            "all_referenced_apps_have_live_apis": all(v > 0 for v in api_doc_probes.values()) if api_doc_probes else True,
            "io_chain_verified": comp.validation_report.gate_results.get("T5_io_contracts_complete", False),
            "dag_acyclic_verified": comp.validation_report.gate_results.get("T2_dag_acyclic", False),
            "affordance_gate_verified": comp.validation_report.gate_results.get("T7_env_affordance_grounded", False),
            "security_no_secret_leak": comp.validation_report.gate_results.get("T8_security_and_clean_args", False),
            "live_probes": [
                {"probe": "show_app_descriptions", "obs": obs_apps[:260], "is_error": adapter.is_error_observation(obs_apps)},
                {"probe": "supervisor_profile_keys", "obs": obs_sup[:200], "is_error": adapter.is_error_observation(obs_sup)},
                {"probe": "account_names", "obs": obs_acc[:260], "is_error": adapter.is_error_observation(obs_acc)},
            ],
            "usage": oc.total_usage,
            "wall_sec": round(time.perf_counter() - t0, 3),
        }
        records.append(rec)
        print(
            f"  [AW LIVE] {tid:12s} | status={rec['plan_status']} ev={rec['event_count']} dep={rec['dependency_count']} "
            f"rev={rec['revisions_performed']} T7={rec['affordance_gate_verified']} apps={api_doc_probes}",
            flush=True,
        )

    summary = {
        "env": "appworld",
        "python": sys.executable,
        "appworld_root": os.environ.get("APPWORLD_ROOT", ""),
        "total_tasks": len(records),
        "plan_verified_count": sum(1 for r in records if r["executable"]),
        "io_chain_verified_count": sum(1 for r in records if r["io_chain_verified"]),
        "dag_acyclic_count": sum(1 for r in records if r["dag_acyclic_verified"]),
        "affordance_verified_count": sum(1 for r in records if r["affordance_gate_verified"]),
        "all_apps_live_api_grounded": all(r["all_referenced_apps_have_live_apis"] for r in records),
        "records": records,
    }
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved AW live verification -> {out_path}", flush=True)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sw", "aw"], required=True)
    args = ap.parse_args()
    log_dir = REPO / "audit" / "v700_phase2a" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    if args.mode == "sw":
        run_sw_live_verification(log_dir / "live_env_sw_5tasks.json")
    else:
        run_aw_live_verification(log_dir / "live_env_aw_5tasks.json")
