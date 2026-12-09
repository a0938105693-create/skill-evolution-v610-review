# Phase 2A-R2 永久回归测试报告（04_permanent_regression_tests）

## 1. 全量离线回归矩阵（0 退化实证）

| 测试套件 | 运行环境 | 用例规模 | 实测结果 | 覆盖核心不变量 |
| :--- | :---: | :---: | :---: | :--- |
| `v700_clean/tests/test_phase2a_r2_regression.py` | ScienceWorld (Py3.10) | **18 项** | **18/18 PASS** | R2-1 九步回写×5、R2-2 Gate T10 粒度×5、R2-3 五维终局/Bug R2/T9×3、R2-4 执行器阻断/脱敏/重规划/AW 记分修复×5 |
| `v700_clean/tests/test_phase2a_r2_regression.py` | AppWorld (Py3.11) | **18 项** | **18/18 PASS** | 同上（双环境一致性验证） |
| `v700_clean/tests/test_phase2a_r_regression.py` | SW (Py3.10) + AW (Py3.11) | **23 项** | **23/23 PASS** | Bug R1 零边 DAG、Bug R2 零兜底、R2 十要素角色与条件动作等价、R3 T9/CT10/19/20、TS1–TS4 |
| `v700_clean/tests/test_phase2a_compiler_unit.py` | SW (Py3.10) + AW (Py3.11) | **12 项** | **12/12 PASS** | 事件级 E1–E9、任务级 T1–T8、蜂巢 `activate`->`open`、名词 `a plant` 防误杀 |
| `audit/v700_phase1f/property_tests/test_phase1f_b_scope_algebra_properties.py` | AppWorld (Py3.11) | **2,400 组** | **2,400/2,400 PASS** | 范围代数反身性、反对称性、传递性、排斥优先、未验证拒绝、域隔离与前后置交互 |
| `v700_clean/tests/test_phase1a..1e` | AppWorld (Py3.11) | **66 黄金 + Probe 1–8 + 51 旧技能隔离** | **100% PASS** | Probe 1–8 全通、51 条旧技能 100% 保持 `LEGACY_UNVERIFIED`（trusted=0） |

## 2. 本轮单元测试与实测日志审计暴露并根治的 4 项真实代码缺陷

1. **`v700_clean/core/security.py` JSON 密码脱敏漏洞**：原正则未兼容 JSON 带引号键名（如 `"password": "[REDACTED_SECRET]"`），导致 AppWorld 返回的 JSON 明文密码未被脱敏；被 `test_r2_4_executor_closed_loop_success_and_secret_redaction` 立即拦截并修复为 `['"]?\s*[:=]`，此后全量日志 `detect_secrets = 0`。
2. **`v700_clean/core/event_granularity.py` 多源资源匹配缺口与泛占位词误判**：补齐 `liked albums` / `playlists` 多源展开正则，并将 `"object"` 纳入泛占位停用词表，避免 `focus_on target object` 误拒 `focus_on banana fruit`。
3. **`v700_clean/core/task_completeness_verifier.py` 多事件终局支撑与词性歧义**：将事件自身 `io_contract.inputs/outputs` 纳入终局实体证据，并将浇水完成态限定为 `\bwater(?:ed|ing)\b`（绝不误伤名词 `water temperature`）。
4. **`v700_clean/envs/aw_env.py` `TestTracker.to_dict()["failures"]` 记分键名缺陷**：实测 AppWorld 发现 `won=False` 时 `score` 被虚算为 `100.0`，根因是旧版误用 `"fails"` 而真实键名为 `"failures"`；已在冻结盲测收官后隔离修复并由 `test_r2_4_aw_env_failures_key_scoring_no_inflation` 永久锁死防回归。

## 3. 真实运行日志摘录（完整日志见 `audit/v700_phase2a_r2/logs/regression_tests_log.txt`）

```text
  [PASS] R2_equiv2_locate_vs_retrieve_and_inspect_vs_measure_forbidden: True
  [PASS] R2_equiv3_disable_vs_deactivate_digital_only_not_physical_stove: True
  [PASS] R3_1_ct19_calendar_silent_substitution_blocked_as_unsupported: True
  [PASS] R3_2_ct20_bank_silent_substitution_blocked_as_unsupported: True
  [PASS] R3_3_ct10_litmus_paper_blocked_as_unsupported: True
  [PASS] R3_4_three_tier_status_separation_verified: True
  [PASS] R3_5_req_to_event_traceability_blocks_omitted_measure: True
  [PASS] TS1_two_stage_merger_rejects_omitted_event_id: True
  [PASS] TS2_ct25_two_stage_fixes_parallel_conflict_in_1_round: True
  [PASS] TS3_ct28_two_stage_fixes_self_loop_in_1_round: True
  [PASS] TS4_aw_6104387_2_batched_two_stage_zero_truncation_pass: True
ALL PHASE 2A-R PERMANENT REGRESSION TESTS PASSED: 23/23
  [PASS] U1_json_extract_and_think_strip: True
  [PASS] U2_event_gates_reject_passive_and_dropped_negation: True
  [PASS] U3_event_no_false_reject_spatial_under: True
  [PASS] U4_event_feedback_loop_resolves_counterexamples: True
  [PASS] U5_task_12_part_schema_and_grow_fruit_pass: True
  [PASS] U6_grow_fruit_activate_beehive_rejected_and_fixed_to_open: True
  [PASS] U7_dag_cycle_hard_rejected: True
  [PASS] U8_parallel_transitive_conflict_rejected: True
  [PASS] U9_appworld_unsupported_calendar_app_rejected: True
  [PASS] U10_secret_rejected_and_field_diff_exact: True
  [PASS] U11_event_gates_reject_from_as_dest_and_temporal_forall: True
  [PASS] U12_gate_t6_no_false_reject_on_noun_plant: True
ALL PHASE 2A UNIT TESTS PASSED: 12/12
PHASE 1F-B PROPERTY SUITE: 2400/2400 (100.0%) | failed=0
  P1_reflexivity                                 |  200/200  (100.00%) | fails=0
  P2_antisymmetry_and_symmetry                   |  300/300  (100.00%) | fails=0
  P3_transitivity                                |  400/400  (100.00%) | fails=0 (chains=135)
  P4_direction_and_semantic_inclusion_soundness  |  200/200  (100.00%) | fails=0 (sub_pairs=126)
  P5_exclusion_priority                          |  200/200  (100.00%) | fails=0
  P6_unverified_member_rejection                 |  200/200  (100.00%) | fails=0
  P7_variable_role_preservation                  |  150/150  (100.00%) | fails=0
  P8_env_domain_isolation                        |  150/150  (100.00%) | fails=0
  P9_interaction_and_pre_post_constraints        |  200/200  (100.00%) | fails=0
  P10_bridge_postcond_and_joint_transitivity     |  400/400  (100.00%) | fails=0
PASS test_1c_probe1_no_same_type_over_subsumption (Probe 1A & 1B FIXED)
PASS test_1d_probe2_safe_parameterization (Probe 2 FIXED)
PASS test_1d_probe3_strict_workflow_parser_no_silent_downgrade (Probe 3 FIXED)
PASS test_1d_probe4_infoflow_and_infinite_loop_hard_reject (Probe 4 FIXED)
PASS test_1d_probe5_range_hardcoding_and_matcher_integration (Probe 5 FIXED)
PASS test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked (Probe 6 FIXED)
PASS test_1e_probe7_aw_ast_guard_and_strict_extract (Probe 7 FIXED)
PASS test_1e_probe8_sw_error_detection_and_syntax_fix (Probe 8 FIXED)
ALL 8 PERMANENT REGRESSION PROBES (Probe 1-8) PASSED (8/8)!
```
