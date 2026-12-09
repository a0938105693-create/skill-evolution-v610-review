"""Phase 2A-R2 离线永久回归测试套件（17 项核心不变量校验，覆盖 R2-1 / R2-2 / R2-3 / R2-4）。

测试覆盖矩阵：
- R2-1 (5 项): 两阶段 I/O 依赖回写闭环（grow-fruit-53 缺边自动回写、独立并行零串行化、致环边严格拒绝、并行组按依赖精确拆分、泛环境词绝不误连边）
- R2-2 (5 项): 三类事件粒度验证与 Gate T10（AppWorld 6104387_2 粗粒度压缩+捏造 deactivate spotify 拦截、完整原子展开 100% 通过、无原子依据复合事件拒绝、合法环境原子复合事件放行、合法前置操作不误杀）
- R2-3 (3 项): 五维终局验收证据核验、Bug R2 零兜底不变量延续、Gate T9 未知环境应用 UNSUPPORTED_ENVIRONMENT 阻断
- R2-4 (4 项): 真实环境计划执行器前置阻断（未验证计划 0 步阻断、环境冲突计划 0 步阻断）、Mock 闭环成功与脱敏校验、局部报错自动触发受限回退/重规划与 10 类归因验证
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.plan_executor import (
    FAILURE_CATEGORIES_10,
    classify_failure_10cat,
    execute_verified_plan_closed_loop,
)
from v700_clean.core.security import detect_secrets
from v700_clean.core.task_compiler import (
    EnvGroundingStatus,
    ExecutionStatus,
    PlanStatus,
)
from v700_clean.core.task_completeness_verifier import compile_and_verify_task_candidate
from v700_clean.core.two_stage_compiler import (
    apply_verified_io_edge_backpropagation,
    derive_verified_io_backprop_edges,
)
from v700_clean.envs.base import BaseEnvAdapter


def _mk_event(
    eid: str,
    title: str,
    pred: str,
    obj: str,
    inputs: List[str],
    outputs: List[str],
    pre: str = "ready",
    post: str = "done",
    mid: str = "S_mid: ok",
    event_class: str = "atomic_operation",
    contains_multi: bool = False,
    env_atomic_just: str = "",
    dest: str = "",
    src: str = "",
    inst: str = "",
    obs_acc: str = "",
) -> Dict[str, Any]:
    return {
        "event_id": eid,
        "title": title,
        "critical": True,
        "event_class": event_class,
        "contains_multiple_required_ops": contains_multi,
        "env_atomic_justification": env_atomic_just,
        "observable_acceptance": obs_acc or post,
        "predicate": pred,
        "subject": "agent",
        "object": obj,
        "structured_roles": {
            "core_entity_head": obj,
            "defining_modifiers": [],
            "mutable_attributes": [],
            "agent": "agent",
            "patient": obj,
            "recipient": "",
            "source": src,
            "goal": dest,
            "instrument": inst,
            "quantity_or_measure": "",
        },
        "destination": dest,
        "instrument": inst,
        "inputs": inputs,
        "outputs": outputs,
        "precondition": pre,
        "postcondition": post,
        "intermediate_state": mid,
        "constraints": [],
        "exclusions": [],
    }


class _MockAdapter(BaseEnvAdapter):
    env_domain = "appworld"

    def __init__(self, script: List[Tuple[str, Dict[str, Any]]]) -> None:
        self.task_id = "mock_aw_task"
        self.task_instruction = "Log in to Spotify, list liked songs, and complete the task."
        self.max_steps = 12
        self._script = list(script)
        self._idx = 0
        self.reset_calls = 0
        self.step_calls = 0
        self.closed = False

    def reset(self) -> Tuple[str, Dict[str, Any]]:
        self.reset_calls += 1
        return "Supervisor: Pat Lee\nTask: mock", {"done": False, "won": False, "score": 0.0}

    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        self.step_calls += 1
        if self._idx < len(self._script):
            out = self._script[self._idx]
            self._idx += 1
            return out
        return "ok", {"done": True, "won": False, "score": 0.0}

    def close(self) -> None:
        self.closed = True

    def syntax_guide(self) -> str:
        return "Mock Python REPL"

    def build_initial_messages(self, extra_guidance: str = "", subtask_mode: bool = False) -> List[Dict[str, str]]:
        return [{"role": "system", "content": "sys"}, {"role": "user", "content": self.task_instruction}]

    def parse_actor_output(self, raw_text: str, subtask_mode: bool = False) -> Tuple[Optional[str], bool]:
        done = "# SUBTASK_DONE" in raw_text
        return raw_text.strip(), done

    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        return f"Obs: {obs}\n{runtime_note}".strip()

    def format_retry_prompt(self, attempt: int) -> str:
        return f"Retry {attempt}"

    def is_error_observation(self, obs: str) -> bool:
        return "Traceback" in obs or "Execution failed" in obs


class _Mock9BClient(Frozen9BClient):
    def __init__(self, replies: List[str]) -> None:
        super().__init__(url="http://mock.invalid", model="qwen3.5-9b-local")
        self._replies = list(replies)
        self._idx = 0

    def chat_messages(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 800,
        temperature: float = 0.0,
        seed: int = 42,
        retries: int = 2,
    ) -> Tuple[str, Dict[str, Any]]:
        txt = self._replies[self._idx] if self._idx < len(self._replies) else self._replies[-1]
        self._idx += 1
        self.usage.record(50, 20, 0.01)
        return txt, {"calls": 1, "prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70, "wall_sec": 0.01}


class TestPhase2AR2Regression(unittest.TestCase):
    # ------------------------------------------------------------------
    # R2-1: Stage 2 -> Stage 1 九步依赖回写闭环（5 项永久回归）
    # ------------------------------------------------------------------

    def test_r2_1_grow_fruit_53_missing_edges_backpropagated_to_verified(self) -> None:
        """R2-1a: 真实复现 grow-fruit-53 缺 E1->E2 与 E2->E4 经确定性 I/O 回写后转为 PLAN_VERIFIED。"""
        instr = "Your task is to grow a banana plant from seed until it produces a fruit, and then focus on the grown fruit."
        candidate = {
            "events": [
                _mk_event("E1", "Pick up banana seed and flower pot", "pick_up", "banana seed", ["start_room"], ["banana_seed_and_pot"], post="banana seed and flower pot collected"),
                _mk_event("E2", "Plant banana seed in flower pot with soil", "plant", "banana seed", ["banana_seed_and_pot"], ["planted_seed"], dest="flower pot", post="banana seed planted in soil"),
                _mk_event("E3", "Water planted banana seed", "water", "banana seed", ["planted_seed"], ["watered_seed"], post="banana seed watered to grow a fruit"),
                _mk_event("E4", "Open bee hive to pollinate flowers and grow banana fruit", "open", "bee hive", ["watered_seed", "banana_seed_and_pot"], ["grown_banana_fruit"], post="bee hive opened for pollination and banana fruit grown"),
                _mk_event("E5", "Focus on grown banana fruit", "focus_on", "banana fruit", ["grown_banana_fruit"], ["focused_fruit"], event_class="verification", post="focused on grown banana fruit"),
            ],
            # 刻意缺失 E1->E2 和 E1->E4（复现 Stage 1 缺数据依赖边场景）
            "dependencies": [["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "The banana seed is planted and watered to grow a fruit.",
                "The bee hive is opened for pollination and the agent focuses on the grown banana fruit.",
            ],
        }
        # 未回写前，T5 必须拦截
        pre_compiled = compile_and_verify_task_candidate(
            "sw_grow_fruit_53", "scienceworld", instr, candidate, strict_env_affordance=True
        )
        self.assertEqual(pre_compiled.task_contract.status, PlanStatus.PLAN_UNVERIFIED)
        self.assertFalse(pre_compiled.validation_report.gate_results["T5_io_contracts_complete"])

        # 应用 R2-1 确定性九步回写
        updated, post_compiled, trace = apply_verified_io_edge_backpropagation(
            candidate, "sw_grow_fruit_53", "scienceworld", instr, strict_env_affordance=True, enable_granularity_gate=True
        )
        self.assertTrue(trace["triggered"])
        added_pairs = {(e["src_event_id"], e["dst_event_id"]) for e in trace["accepted_edges"]}
        self.assertIn(("E1", "E2"), added_pairs)
        self.assertEqual(trace["rejected_cycle_edges"], [])
        self.assertEqual(post_compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, post_compiled.validation_report.hard_errors)
        self.assertTrue(post_compiled.validation_report.gate_results["T5_io_contracts_complete"])
        self.assertTrue(post_compiled.is_executable())

    def test_r2_1_independent_parallel_events_not_serialized(self) -> None:
        """R2-1b: 真正独立的并行事件（零共享 I/O）回写后绝不凭空加边或破坏并行组。"""
        instr = "Check the status of server A and query the disk usage of server B independently."
        candidate = {
            "events": [
                _mk_event("E1", "Check server A status", "inspect", "server A", ["env_server_a"], ["server_a_status"], post="server A status checked"),
                _mk_event("E2", "Query server B disk usage", "query", "server B", ["env_server_b"], ["server_b_disk"], post="server B disk usage queried"),
            ],
            "dependencies": [],
            "parallel_groups": [["E1", "E2"]],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "Server A status is inspected.",
                "Server B disk usage is queried.",
            ],
        }
        updated, compiled, trace = apply_verified_io_edge_backpropagation(
            candidate, "par_zero_edge", "general", instr, enable_granularity_gate=True
        )
        self.assertEqual(trace["proposed_edges"], [])
        self.assertEqual(trace["accepted_edges"], [])
        self.assertEqual(updated["dependencies"], [])
        self.assertEqual(updated["parallel_groups"], [["E1", "E2"]])
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, compiled.validation_report.hard_errors)

    def test_r2_1_cycle_inducing_io_edge_rejected(self) -> None:
        """R2-1c: 若 I/O 回写边会引入 DAG 环，Kahn 无环检验必须严格拒绝该边（0 环）。"""
        instr = "Process alpha then finalize beta."
        candidate = {
            "events": [
                _mk_event("E1", "Process alpha", "process", "alpha", ["beta_out"], ["alpha_out"], post="alpha processed"),
                _mk_event("E2", "Finalize beta", "finalize", "beta", ["alpha_out"], ["beta_out"], post="beta finalized"),
            ],
            "dependencies": [["E1", "E2"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Alpha is processed and beta is finalized."],
        }
        updated, compiled, trace = apply_verified_io_edge_backpropagation(
            candidate, "cyc_test", "general", instr, enable_granularity_gate=False
        )
        self.assertEqual(len(trace["rejected_cycle_edges"]), 1)
        self.assertEqual(trace["rejected_cycle_edges"][0]["src_event_id"], "E2")
        self.assertEqual(trace["rejected_cycle_edges"][0]["dst_event_id"], "E1")
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_UNVERIFIED)

    def test_r2_1_parallel_group_splits_dependent_pair_keeps_independent(self) -> None:
        """R2-1d: 并行组 [E1, E2, E3] 中若回写证实 E1->E2 依赖，仅拆出 E2，保留独立对 [E1, E3]。"""
        instr = "Read config, transform config into report, and fetch metrics in parallel."
        candidate = {
            "events": [
                _mk_event("E1", "Read config", "read", "config", ["env_fs"], ["config_obj"], post="config read"),
                _mk_event("E2", "Transform config to report", "transform", "report", ["config_obj"], ["report_doc"], post="report generated"),
                _mk_event("E3", "Fetch metrics", "fetch", "metrics", ["env_metrics"], ["metrics_data"], post="metrics fetched"),
            ],
            "dependencies": [],
            "parallel_groups": [["E1", "E2", "E3"]],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "Config is read and transformed into report.",
                "Metrics are fetched.",
            ],
        }
        updated, compiled, trace = apply_verified_io_edge_backpropagation(
            candidate, "par_split", "general", instr, enable_granularity_gate=False
        )
        self.assertIn(["E1", "E2"], updated["dependencies"])
        self.assertEqual(updated["parallel_groups"], [["E1", "E3"]])
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, compiled.validation_report.hard_errors)

    def test_r2_1_generic_env_tokens_never_create_spurious_edges(self) -> None:
        """R2-1e: 泛环境初始词（env / kitchen）或歧义多生产者产物绝不凭空推断依赖边。"""
        events = [
            _mk_event("E1", "Step 1", "inspect", "room", ["env"], ["env", "shared_log"]),
            _mk_event("E2", "Step 2", "inspect", "table", ["env"], ["shared_log"]),
            _mk_event("E3", "Step 3", "verify", "state", ["env", "shared_log"], ["done_flag"]),
        ]
        proposed, ces = derive_verified_io_backprop_edges(events, [])
        self.assertEqual(proposed, [])
        self.assertEqual(ces, [])

    # ------------------------------------------------------------------
    # R2-2: 三类事件粒度验证与 Gate T10（5 项永久回归）
    # ------------------------------------------------------------------

    def test_r2_2_aw_6104387_2_coarse_and_spurious_deactivate_rejected(self) -> None:
        """R2-2a: AppWorld 6104387_2 粗粒度压缩 song/album/playlist + 捏造 deactivate spotify 必须被 Gate T10 拦截。"""
        instr = (
            "Export my Spotify library (all my liked songs, liked albums, and playlists) "
            "as a structured JSON file in my file system at /backups/spotify_library.json."
        )
        bad_candidate = {
            "events": [
                _mk_event("E1", "Log in to Spotify", "login", "spotify", ["supervisor_account"], ["spotify_token"], post="logged into spotify"),
                _mk_event("E2", "Export Spotify library to JSON", "export", "spotify library", ["spotify_token"], ["backup_json"], dest="/backups/spotify_library.json", post="spotify library exported to /backups/spotify_library.json"),
                _mk_event("E3", "Deactivate Spotify account", "deactivate", "spotify", ["backup_json"], ["spotify_deactivated"], post="spotify deactivated"),
            ],
            "dependencies": [["E1", "E2"], ["E2", "E3"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "Spotify library backup JSON file is saved at /backups/spotify_library.json.",
            ],
        }
        compiled = compile_and_verify_task_candidate(
            "aw_6104387_2_bad", "appworld", instr, bad_candidate,
            strict_env_affordance=True, enable_granularity_gate=True,
        )
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_UNVERIFIED)
        self.assertFalse(compiled.validation_report.gate_results["T10_event_granularity_verified"])
        ga = compiled.completeness_evidence.granularity_audit
        self.assertGreaterEqual(ga["UnexpandedRequiredCompositeCount"], 1)
        self.assertGreaterEqual(ga["UnsupportedExtraEventCount"], 1)
        self.assertLess(ga["AtomicOperationCoverage"], 100.0)

    def test_r2_2_aw_6104387_2_expanded_atomic_plan_passes_100pct(self) -> None:
        """R2-2b: AppWorld 6104387_2 正确展开为 songs/albums/playlists 原子读取 + 写文件 + 验收，Gate T10 100% 通过。"""
        instr = (
            "Export my Spotify library (all my liked songs, liked albums, and playlists) "
            "as a structured JSON file in my file system at /backups/spotify_library.json."
        )
        good_candidate = {
            "events": [
                _mk_event("E1", "Log in to Spotify", "login", "spotify", ["supervisor_account"], ["spotify_token"], post="logged into spotify"),
                _mk_event("E2", "List all liked songs", "list", "liked songs", ["spotify_token"], ["liked_songs_data"], post="all liked songs fetched"),
                _mk_event("E3", "List all liked albums", "list", "liked albums", ["spotify_token"], ["liked_albums_data"], post="all liked albums fetched"),
                _mk_event("E4", "List all playlists", "list", "playlists", ["spotify_token"], ["playlists_data"], post="all playlists fetched"),
                _mk_event("E5", "Write JSON backup file", "export", "spotify_library.json", ["liked_songs_data", "liked_albums_data", "playlists_data"], ["backup_file_path"], dest="/backups/spotify_library.json", post="JSON file written at /backups/spotify_library.json"),
                _mk_event("E6", "Verify backup JSON file and complete task", "complete", "backup file", ["backup_file_path"], ["task_completed"], event_class="verification", post="verified JSON file exists and task completed"),
            ],
            "dependencies": [["E1", "E2"], ["E1", "E3"], ["E1", "E4"], ["E2", "E5"], ["E3", "E5"], ["E4", "E5"], ["E5", "E6"]],
            "parallel_groups": [["E2", "E3", "E4"]],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "All liked songs, liked albums, and playlists are exported into /backups/spotify_library.json.",
                "Backup file is verified and task is completed.",
            ],
        }
        compiled = compile_and_verify_task_candidate(
            "aw_6104387_2_good", "appworld", instr, good_candidate,
            strict_env_affordance=True, enable_granularity_gate=True,
        )
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, compiled.validation_report.hard_errors)
        self.assertTrue(compiled.validation_report.gate_results["T10_event_granularity_verified"])
        ga = compiled.completeness_evidence.granularity_audit
        self.assertEqual(ga["AtomicOperationCoverage"], 100.0)
        self.assertEqual(ga["UnexpandedRequiredCompositeCount"], 0)
        self.assertEqual(ga["UnsupportedExtraEventCount"], 0)

    def test_r2_2_unjustified_logical_composite_rejected(self) -> None:
        """R2-2c: 显式标注为 logical_composite 且无环境单步原子依据时，必须拒绝。"""
        instr = "Collect telemetry and generate summary report."
        cand = {
            "events": [
                _mk_event("E1", "Collect and generate", "process", "telemetry", ["env"], ["report"], event_class="logical_composite", contains_multi=True, env_atomic_just=""),
            ],
            "dependencies": [],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Summary report is generated."],
        }
        compiled = compile_and_verify_task_candidate("comp_no_just", "general", instr, cand, enable_granularity_gate=True)
        self.assertFalse(compiled.validation_report.gate_results["T10_event_granularity_verified"])
        self.assertGreaterEqual(compiled.completeness_evidence.granularity_audit["UnexpandedRequiredCompositeCount"], 1)

    def test_r2_2_env_atomic_justified_composite_allowed(self) -> None:
        """R2-2d: 具备明确环境原生单步原子证明的 logical_composite 允许放行。"""
        instr = "Archive the project directory into a tar file."
        cand = {
            "events": [
                _mk_event(
                    "E1", "Archive project directory", "archive", "project directory",
                    ["env_fs"], ["archive_tar"],
                    event_class="logical_composite", contains_multi=False,
                    env_atomic_just="Environment provides native single-call API `file_system.create_archive(dir)`.",
                    post="project directory archived to tar file",
                ),
            ],
            "dependencies": [],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Project directory is archived into a tar file."],
        }
        compiled = compile_and_verify_task_candidate("comp_with_just", "general", instr, cand, enable_granularity_gate=True)
        self.assertTrue(compiled.validation_report.gate_results["T10_event_granularity_verified"], compiled.validation_report.hard_errors)
        self.assertEqual(compiled.completeness_evidence.granularity_audit["UnexpandedRequiredCompositeCount"], 0)

    def test_r2_2_legitimate_env_prereq_not_flagged_as_extra(self) -> None:
        """R2-2e: 环境合法前置步骤（如 AppWorld `login`、ScienceWorld `teleport`/`open`）不得被误判为无依据额外事件。"""
        instr = "Open the cupboard and measure the temperature of the water using a thermometer."
        cand = {
            "events": [
                _mk_event("E1", "Teleport to kitchen", "teleport", "kitchen", ["start_room"], ["at_kitchen"], post="arrived in kitchen"),
                _mk_event("E2", "Open cupboard", "open", "cupboard", ["at_kitchen"], ["cupboard_open"], post="cupboard opened"),
                _mk_event("E3", "Measure water temperature with thermometer", "measure", "water temperature", ["cupboard_open"], ["temp_reading"], inst="thermometer", post="water temperature measured"),
            ],
            "dependencies": [["E1", "E2"], ["E2", "E3"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Cupboard is opened and water temperature is measured with thermometer."],
        }
        compiled = compile_and_verify_task_candidate("sw_prereq", "scienceworld", instr, cand, enable_granularity_gate=True)
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, compiled.validation_report.hard_errors)
        self.assertEqual(compiled.completeness_evidence.granularity_audit["UnsupportedExtraEventCount"], 0)

    # ------------------------------------------------------------------
    # R2-3: 五维终局验收证据、Bug R2 零兜底、Gate T9 不可达阻断（3 项）
    # ------------------------------------------------------------------

    def test_r2_3_five_dimension_final_criteria_evidence_populated(self) -> None:
        """R2-3a: 终局验收证据必须显式记录五维证据核验（必要操作、最终状态、文件产物、原生终止、分支结果）。"""
        instr = "If the file is corrupted, regenerate report.json; otherwise verify report.json and complete the task."
        cand = {
            "events": [
                _mk_event("E1", "Check report.json integrity", "inspect", "report.json", ["env_fs"], ["integrity_flag"], post="checked integrity of report.json"),
                _mk_event("E2", "Regenerate report.json if corrupted", "create", "report.json", ["integrity_flag"], ["rebuilt_report"], post="report.json regenerated cleanly"),
                _mk_event("E3", "Verify report.json and complete task", "complete", "report.json", ["integrity_flag"], ["task_completed"], event_class="verification", post="report.json verified and task completed"),
            ],
            "dependencies": [["E1", "E2"], ["E1", "E3"]],
            "parallel_groups": [],
            "conditional_branches": [
                {"condition": "file is corrupted", "true_event": "E2", "false_event": "E3", "branch_event_ids": ["E2", "E3"]}
            ],
            "final_acceptance_criteria": [
                "If corrupted, report.json is regenerated; otherwise verified and task is completed.",
            ],
        }
        compiled = compile_and_verify_task_candidate("r23_5dim", "general", instr, cand, enable_granularity_gate=False)
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_VERIFIED, compiled.validation_report.hard_errors)
        ev_map = compiled.completeness_evidence.criteria_evidence
        self.assertEqual(len(ev_map), 1)
        entry = next(iter(ev_map.values()))
        dims = entry.get("evidence_dimensions") or {}
        for k in ("necessary_operation", "final_state", "file_or_data_artifact", "env_native_termination", "conditional_branch_outcome"):
            self.assertIn(k, dims)
        self.assertTrue(dims["file_or_data_artifact"])
        self.assertTrue(dims["env_native_termination"])
        self.assertTrue(dims["conditional_branch_outcome"])

    def test_r2_3_bug_r2_zero_fallback_still_enforced(self) -> None:
        """R2-3b: Bug R2 零兜底不变量延续：缺失对应交付事件时绝不允许兜底映射到最后一个事件。"""
        instr = "Summarize the audit log."
        cand = {
            "events": [
                _mk_event("E1", "Read audit log", "read", "audit log", ["env_fs"], ["log_text"], post="audit log read"),
                _mk_event("E2", "Summarize audit log", "summarize", "audit log", ["log_text"], ["summary_text"], post="audit log summarized"),
            ],
            "dependencies": [["E1", "E2"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": [
                "The final encrypted tarball has been uploaded to the external FTP server.",
            ],
        }
        compiled = compile_and_verify_task_candidate("r23_no_fallback", "general", instr, cand)
        self.assertEqual(compiled.task_contract.status, PlanStatus.PLAN_UNVERIFIED)
        self.assertFalse(compiled.validation_report.gate_results["T6_completeness_and_final_goal"])
        cat_id, _, _ = classify_failure_10cat(compiled)
        self.assertEqual(cat_id, 8)

    def test_r2_3_unsupported_env_app_blocked_t9(self) -> None:
        """R2-3c: AppWorld 中不存在的应用（如 Slack）必须返回 UNSUPPORTED_ENVIRONMENT，禁止擅自替换。"""
        instr = "Post the sprint summary to the #engineering channel on Slack and archive the Slack thread."
        cand = {
            "events": [
                _mk_event("E1", "Send email instead of Slack", "email", "sprint summary", ["supervisor_account"], ["email_sent"], post="email sent"),
            ],
            "dependencies": [],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Sprint summary posted."],
        }
        compiled = compile_and_verify_task_candidate("bt20_slack_probe", "appworld", instr, cand, strict_env_affordance=True)
        self.assertEqual(compiled.task_contract.status, PlanStatus.UNSUPPORTED_ENVIRONMENT)
        self.assertEqual(compiled.task_contract.env_grounding_status, EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT)
        self.assertFalse(compiled.is_executable())
        cat_id, _, _ = classify_failure_10cat(compiled)
        self.assertEqual(cat_id, 7)

    # ------------------------------------------------------------------
    # R2-4: 真实环境执行器门禁、脱敏、重规划与三态分离（4 项永久回归）
    # ------------------------------------------------------------------

    def test_r2_4_executor_blocks_unverified_plan_with_zero_steps(self) -> None:
        """R2-4a: 未通过验证的计划进入执行器必须立即被 Module D 阻断（0 步，不调用 reset/step）。"""
        instr = "Summarize log."
        bad = {
            "events": [_mk_event("E1", "Read log", "read", "log", ["env"], ["log_text"])],
            "dependencies": [],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Uploaded final package to remote FTP."],
        }
        plan = compile_and_verify_task_candidate("unver_exec", "general", instr, bad)
        self.assertFalse(plan.is_executable())
        adapter = _MockAdapter([])
        client = _Mock9BClient(["print('should never run')"])
        res = execute_verified_plan_closed_loop(plan, adapter, client)
        self.assertEqual(res.execution_status, ExecutionStatus.BLOCKED_UNVERIFIED.value)
        self.assertEqual(res.env_steps_executed, 0)
        self.assertEqual(adapter.reset_calls, 0)
        self.assertEqual(adapter.step_calls, 0)
        self.assertFalse(res.won)
        self.assertFalse(res.formal_skill_promoted)

    def test_r2_4_executor_blocks_unsupported_env_with_zero_steps(self) -> None:
        """R2-4b: UNSUPPORTED_ENVIRONMENT 计划必须被阻断（0 步，归因类别 7）。"""
        instr = "Check my Slack workspace messages and reply on Slack."
        cand = {"events": [], "dependencies": [], "parallel_groups": [], "conditional_branches": [], "final_acceptance_criteria": []}
        plan = compile_and_verify_task_candidate("unsup_exec", "appworld", instr, cand, strict_env_affordance=True)
        adapter = _MockAdapter([])
        client = _Mock9BClient(["print('nope')"])
        res = execute_verified_plan_closed_loop(plan, adapter, client)
        self.assertEqual(res.execution_status, ExecutionStatus.BLOCKED_UNVERIFIED.value)
        self.assertEqual(res.env_steps_executed, 0)
        self.assertEqual(res.failure_category_id, 7)

    def test_r2_4_executor_closed_loop_success_and_secret_redaction(self) -> None:
        """R2-4c: 通过验证计划闭环执行成功，原生 won=True -> TASK_EXECUTION_SUCCESS，且明文密码/JWT 100% 脱敏。"""
        instr = "Log in to Spotify, list liked songs, and complete the task."
        cand = {
            "events": [
                _mk_event("E1", "Log in to Spotify", "login", "spotify", ["supervisor_account"], ["spotify_token"], post="logged into spotify"),
                _mk_event("E2", "List liked songs and complete", "complete", "liked songs", ["spotify_token"], ["task_done"], event_class="verification", post="liked songs listed and task completed"),
            ],
            "dependencies": [["E1", "E2"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Liked songs are listed and task is completed."],
        }
        plan = compile_and_verify_task_candidate("mock_ok", "appworld", instr, cand, strict_env_affordance=True)
        self.assertTrue(plan.is_executable(), plan.validation_report.hard_errors)

        fake_jwt = "eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoidGVzdCJ9.abc123signature"
        adapter = _MockAdapter([
            (f'{{"access_token": "{fake_jwt}", "password": "MySecretPass99!"}}', {"done": False, "won": False, "score": 0.0}),
            ("Task completed cleanly.", {"done": True, "won": True, "score": 100.0}),
        ])
        client = _Mock9BClient([
            "token = apis.spotify.login(password='MySecretPass99!') # SUBTASK_DONE",
            "songs = apis.spotify.show_liked_songs()\napis.supervisor.complete_task() # SUBTASK_DONE",
        ])
        res = execute_verified_plan_closed_loop(plan, adapter, client)
        self.assertEqual(res.execution_status, ExecutionStatus.TASK_EXECUTION_SUCCESS.value)
        self.assertTrue(res.won)
        self.assertEqual(res.native_score, 100.0)
        self.assertTrue(adapter.closed)
        self.assertFalse(res.formal_skill_promoted)
        dumped = json.dumps(res.to_dict(), ensure_ascii=False)
        self.assertEqual(detect_secrets(dumped, include_email_pii=False), [])
        self.assertNotIn("MySecretPass99!", dumped)
        self.assertNotIn(fake_jwt, dumped)

    def test_r2_4_executor_triggers_local_replan_and_distinguishes_failed_execution(self) -> None:
        """R2-4d: 计划验证通过但执行连续报错时，必须触发受限重规划并如实报告 PLAN_VERIFIED != TASK_EXECUTION_SUCCESS。"""
        instr = "Log in to Spotify and list liked songs."
        cand = {
            "events": [
                _mk_event("E1", "Log in to Spotify", "login", "spotify", ["supervisor_account"], ["spotify_token"], post="logged into spotify"),
                _mk_event("E2", "List liked songs", "list", "liked songs", ["spotify_token"], ["songs_list"], post="liked songs listed"),
            ],
            "dependencies": [["E1", "E2"]],
            "parallel_groups": [],
            "conditional_branches": [],
            "final_acceptance_criteria": ["Liked songs are listed."],
        }
        plan = compile_and_verify_task_candidate("mock_fail_replan", "appworld", instr, cand, strict_env_affordance=True)
        self.assertTrue(plan.is_executable(), plan.validation_report.hard_errors)

        adapter = _MockAdapter([
            ("Traceback (most recent call last): KeyError: 'pwd'", {"done": False, "won": False, "score": 0.0}),
            ("Traceback (most recent call last): KeyError: 'pwd'", {"done": False, "won": False, "score": 0.0}),
            ("Logged in OK", {"done": False, "won": False, "score": 0.0}),
            ("Execution failed: 404", {"done": True, "won": False, "score": 0.0}),
        ])
        client = _Mock9BClient([
            "apis.spotify.login()",
            "apis.spotify.login()",
            "apis.spotify.login() # SUBTASK_DONE",
            "apis.spotify.bad_endpoint()",
        ])
        res = execute_verified_plan_closed_loop(plan, adapter, client, max_steps=6)
        self.assertEqual(res.plan_status, PlanStatus.PLAN_VERIFIED.value)
        self.assertEqual(res.execution_status, ExecutionStatus.TASK_EXECUTION_FAILED.value)
        self.assertFalse(res.won)
        self.assertGreaterEqual(res.replan_count, 1)
        self.assertTrue(res.event_records[0].replan_triggered)
        self.assertTrue(res.event_records[0].replan_recovered)
        self.assertIn(res.failure_category_id, FAILURE_CATEGORIES_10)

    def test_r2_4_aw_env_failures_key_scoring_no_inflation(self) -> None:
        """R2-4e: 回归修复 AppWorld TestTracker.to_dict()['failures'] 键名，绝不将部分通过虚报为 100.0。"""
        from v700_clean.envs.aw_env import AppWorldEnvAdapterV7

        class _FakeEval:
            success = False
            pass_percentage = 33.33
            def to_dict(self) -> Dict[str, Any]:
                return {"success": False, "passes": ["p1"], "failures": ["f1", "f2"]}

        class _FakeWorld:
            def execute(self, code: str) -> str:
                return "executed"
            def task_completed(self) -> bool:
                return True
            def evaluate(self, suppress_errors: bool = True) -> _FakeEval:
                return _FakeEval()
            def close(self) -> None:
                pass

        ad = AppWorldEnvAdapterV7(task_id="fake_aw", max_steps=10)
        ad._world = _FakeWorld()
        _, info = ad.step("apis.supervisor.complete_task()")
        self.assertTrue(info["done"])
        self.assertFalse(info["won"])
        self.assertEqual(info["score"], 33.33)
        self.assertEqual(info["eval_detail"]["pass_count"], 1)
        self.assertEqual(info["eval_detail"]["fail_count"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
