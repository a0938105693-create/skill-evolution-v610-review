# 01. 仓库资产清点与基线冻结报告（v610 Baseline Inventory）

> **审计基线锚点**：
> - 仓库路径：`/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo`
> - GitHub 仓库：`https://github.com/a0938105693-create/skill-evolution-v610-review`（分支：`main`）
> - 冻结 Commit SHA：`0c7512e6ca39291314d3326f244b5021cd3901d4` (`VERIFIED`)
> - 与工作区 `v200_clean/` 一致性核验：`diff -rq --exclude="__pycache__" --exclude="runs"` 返回 **0 差异** (`VERIFIED`)
> - Phase 0 覆盖度：**103/103** 仓库文件清点率 **100%**；`code/v200_clean/` **41/41** 文件源码通读与 AST 扫描率 **100%**；**7/7** Meta-Skills 检查率 **100%**；核心 Prompt 检查率 **100%**。

---

## 1. 仓库顶层资产统计

| 顶层目录 | 文件数 | 总字节数 | 说明 |
| :--- | :---: | :---: | :--- |
| `(root)` | 1 | 15,582 | `README.md`（122 行，含已知问题与实验摘要） |
| `code/v200_clean/` | 41 | 642,250 | 全部 v610 源码、Meta-Skills、配置、测试与夹具 |
| `method_originals/` | 19 | 973,519 | 论文全文、方法一/二伪代码规格、V9.3/V9.4、对齐清单与预注册协议 |
| `docs/` | 9 | 327,597 | 历史方案、诊断报告与用户原始提示词汇编 |
| `experiments/` | 33 | 1,606,945 | v525/v600/v610 技能库、日志、紧凑汇总、冻结评测与 6 份案例解剖 |
| **合计（不含 `.git`）** | **103** | **3,565,893** | **全量冻结，Phase 0 零修改** |

> 补充说明：原始大体积完整执行轨迹文件（`runs/*/traces/*_ours.json`）及 `live.jsonl` 位于受保护的只读工作目录 `/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/`，Phase 0 已直接读取其中全部 6 个实验目录的 `live.jsonl`、6 份 `skill_library.json`、3 份 `frozen_pass1` 汇总与 12 条原始轨迹 JSON。

---

## 2. `code/v200_clean/` 全量 41 文件与 AST 精确行号清单

### 2.1 核心数据结构、LLM 与 Prompt 层（`core/`）

1. **`code/v200_clean/__init__.py`**（1 行，30 B）：包标识文件。
2. **`code/v200_clean/core/__init__.py`**（0 行，0 B）：空包初始化文件。
3. **`code/v200_clean/core/schemas.py`**（825 行，39,289 B）：核心数据结构、粒度比对代数、信息流与对齐静态检查器。
   - `class VariableSpec [L18-L49]`：`normalized_type [L27-L29]`、`normalized_values [L31-L35]`、`to_dict [L37-L38]`、`from_dict [L41-L49]`
   - `class GranularitySignature [L53-L101]`：`abstraction_level [L59-L60]`、`typed_inputs [L62-L63]`、`compact_str [L65-L75]`、`to_dict [L77-L82]`、`from_dict [L85-L101]`
   - `def _canonical_type_group(var_type) [L104-L119]`
   - `def compare_variable_slot(a, b) [L122-L169]`
   - `def compare_granularity(a, b) [L172-L191]`
   - `def match_granularity_for_call(skill_gran, subtask_gran) [L194-L215]`
   - `class SubtaskSpec [L222-L259]`：`to_dict [L234-L245]`、`from_dict [L248-L259]`
   - `class TaskPlan [L263-L294]`：`to_dict [L273-L282]`、`from_dict [L285-L294]`
   - `class ProcedureStep [L301-L318]`、`class WorkflowNode [L322-L343]`、`class SkillGotcha [L347-L364]`
   - `class SkillNode [L368-L504]`：`render_for_actor [L391-L455]`、`to_dict [L457-L479]`、`from_dict [L482-L504]`
   - `def is_placeholder_slot_value(val) [L507-L523]`、`def is_bad_concrete_slot_value(val) [L526-L531]`、`def is_ungrounded_runtime_slot_value(val, var_type) [L534-L548]`
   - `def check_granularity_alignment(skill) [L551-L606]`
   - `def validate_skill_infoflow(skill) [L609-L691]`
   - `class StepRecord [L698-L710]`、`class SubtaskSpan [L714-L725]`、`class EpisodeTrace [L729-L768]`（`steps_for_subtask [L745-L746]`、`terminated_without_win [L749-L750]`、`to_dict [L752-L768]`）
   - `class Method2Diagnosis [L772-L825]`（`render_for_retry [L790-L806]`、`to_dict [L808-L825]`）
4. **`code/v200_clean/core/llm.py`**（364 行，16,387 B）：同构 9B OpenAI 兼容客户端、上下文裁剪、JSON 解析与无提示压缩器（含内嵌 `_COMPRESS_SYSTEM [L279-L290]`）。
   - `def strip_think [L21-L27]`、`def estimate_tokens [L30-L34]`、`def estimate_messages_tokens [L37-L38]`、`def parse_json_object [L41-L68]`
   - `class UsageTracker [L71-L106]`：`__init__ [L74-L79]`、`record [L81-L86]`、`snapshot [L88-L96]`、`diff_since [L98-L106]`
   - `class LLMClient [L109-L273]`：`__init__ [L112-L123]`、`_shrink_messages_for_ctx [L125-L155]`、`chat [L157-L225]`、`chat_json [L227-L273]`
   - `def format_steps_with_budget [L293-L364]`
5. **`code/v200_clean/core/prompts.py`**（106 行，5,016 B）：从 `meta_skills/*.md` 切片加载 13 个核心角色 Prompt，并定义 2 个基线 Prompt。
   - `def _read_meta [L9-L10]`、`def _extract_section [L13-L45]`
   - 导出常量：`PLANNER_SYSTEM [L57]`、`PLAN_VERIFIER_SYSTEM [L58]`、`SUBTASK_VERIFIER_SYSTEM [L61]`、`M2_MACRO_PHASE_SYSTEM [L64]`、`M2_LOCALIZE_SYSTEM [L65]`、`M2_BACKWARD_REGRESS_SYSTEM [L66]`、`M2_GROUNDING_AUDIT_SYSTEM [L67]`、`DISTILL_PROCEDURE_SYSTEM [L70]`、`REFINE_PROCEDURE_DIFF_SYSTEM [L71]`、`SKILL_REVIEWER_SYSTEM [L72]`、`ABSTRACTION_PLANNER_SYSTEM [L75]`、`SIBLING_STAGE_MATCHER_SYSTEM [L76]`、`INVARIANT_SYNTH_SYSTEM [L77]`、`RETRIEVAL_VERIFIER_SYSTEM [L80]`、`BASELINE_REFLEXION_SYSTEM [L85-L89]`、`BASELINE_ERROR_PATTERN_SYSTEM [L91-L106]`。

### 2.2 智能体核心流水线层（`agents/`）

6. **`code/v200_clean/agents/__init__.py`**（0 行，0 B）
7. **`code/v200_clean/agents/planner.py`**（430 行，22,459 B）：任务流规划与证伪式核验。
   - `def _slug [L26-L28]`、`def _snake [L31-L33]`、`def _parse_subtasks [L36-L107]`
   - `def _structural_plan_issues [L110-L211]`、`def _strip_ungrounded_location_slots [L214-L238]`、`def _conform_to_catalog [L241-L263]`
   - `def build_and_verify_task_plan [L266-L430]`
8. **`code/v200_clean/agents/executor.py`**（746 行，38,084 B）：技能库检索、阶段执行循环、阶段完成核验与提前通关区间重对齐。
   - `class SkillLibrary [L42-L235]`：`__init__ [L45-L46]`、`add [L48-L49]`、`list_all [L51-L52]`、`match_for_subtask [L54-L134]`、`operation_catalog [L136-L183]`、`find_schema [L185-L189]`、`same_intent_l0 [L191-L204]`、`is_covered_by_l1 [L206-L210]`、`retract [L212-L220]`、`to_dict [L222-L228]`、`load_dict [L230-L235]`
   - `def _norm_txt [L238-L241]`、`def _quote_step_idx [L244-L255]`、`def _quote_in_observations [L258-L260]`
   - `def verify_subtask_completion [L263-L274]`、`def verify_stage_with_anchor [L277-L352]`、`def realign_spans_after_early_win [L355-L402]`
   - `def _build_task_flow_board [L405-L453]`、`def _compress_conversation_if_needed [L456-L478]`、`def _stage_step_cap [L482-L488]`
   - `def execute_plan_step_by_step [L491-L746]`
9. **`code/v200_clean/agents/method2.py`**（390 行，20,949 B）：方法二 4 步归因实现。
   - `def _locate_failed_subtask_idx [L35-L39]`、`def _code_line [L42-L45]`、`def _build_action_timeline [L48-L66]`、`def _dedup_consecutive_steps [L69-L77]`、`def _stage_steps [L80-L81]`
   - `def run_method2_diagnosis [L84-L390]`
10. **`code/v200_clean/agents/distiller.py`**（475 行，21,843 B）：L0 技能蒸馏、自动参数化、审校修复与单阶段零提示回放准入。
    - `def _slug [L34-L36]`、`def _parse_workflow [L39-L62]`、`def _workflow_to_flat_procedure [L65-L79]`、`def _parse_procedure [L82-L99]`、`def _parse_gotchas [L102-L114]`、`def _skill_view [L117-L122]`
    - `def review_skill_quality [L125-L160]`、`def _auto_parameterize_slots [L163-L205]`、`def _repair_skill [L208-L240]`、`def finalize_skill_quality [L243-L260]`
    - `def distill_subtask_skill [L263-L365]`、`def verify_and_admit_skill_by_replay [L368-L475]`
11. **`code/v200_clean/agents/abstractor.py`**（639 行，32,775 B）：L0→L1 范围规划、兄弟任务探测、共性合成与多任务回放认证。
    - `def _verified_prefix [L51-L62]`
    - `def explore_and_abstract_skill_l0_to_l1 [L65-L639]`
12. **`code/v200_clean/agents/pipeline.py`**（511 行，28,088 B）：单任务端到端主控闭环。
    - `def _stage_actions [L31-L33]`、`def _stage_success [L36-L49]`
    - `def run_ours_on_task [L52-L511]`（内含局部闭包 `_record_verified_rule [L106-L130]`、`_rules_summary_for_replan [L132-L144]`、`_admit_stage [L153-L208]`、`_absorb_verified [L210-L234]`）

### 2.3 环境适配器、基线、入口脚本与配置（`envs/`, `baselines/`, `configs/`, 顶层脚本）

13. **`code/v200_clean/envs/__init__.py`**（0 行，0 B）
14. **`code/v200_clean/envs/base.py`**（65 行，2,655 B）：`class BaseEnvAdapter(ABC) [L8-L65]`（8 抽象方法 + 3 默认钩子）。
15. **`code/v200_clean/envs/sw_env.py`**（198 行，8,090 B）：`load_codex_sw_plan [L25-L26]`、`load_codex_sw_system_prompt [L29-L30]`、`class ScienceWorldEnvAdapter [L33-L198]`。
16. **`code/v200_clean/envs/aw_env.py`**（337 行，15,497 B）：`_get_remote_pool [L28-L41]`、`load_codex_aw_protocol [L49-L50]`、`_load_official_prompt_template [L53-L58]`、`get_official_prompt_template [L64-L68]`、`_render_official_messages [L71-L93]`、`extract_python_code [L96-L104]`、`class AppWorldEnvAdapter [L107-L337]`。
17. **`code/v200_clean/baselines/__init__.py`**（0 行，0 B）
18. **`code/v200_clean/baselines/runners.py`**（226 行，9,424 B）：`run_single_native_episode [L20-L99]`、`run_baseline_on_task [L102-L226]`。
19. **`code/v200_clean/run_pilot10.py`**（344 行，17,386 B）：`_build_sw_setup [L37-L72]`、`_build_aw_setup [L75-L103]`、`_summarize_results [L106-L161]`、`main [L164-L340]`。
20. **`code/v200_clean/eval_frozen_pass1.py`**（241 行，10,324 B）：`_select_sw_unseen_test_tasks [L32-L79]`、`_select_aw_unseen_test_tasks [L82-L123]`、`main [L126-L237]`。
21. **`code/v200_clean/run_aw_pilot10.sh`**（47 行，1,462 B）：AppWorld 远端环境服务启动与训练包装脚本。
22. **`code/v200_clean/configs/codex_sw_system_prompt.md`**（32 行，1,444 B）：SW 原生系统提示词（`L5` 错误宣称全部容器已打开，缺 `focus on` 负分终止契约）。
23. **`code/v200_clean/configs/codex_sw_plan.json`**（6,794 行，104,781 B）：SW 任务划分与变体索引表。
24. **`code/v200_clean/configs/codex_aw_protocol.json`**（392 行，12,308 B）：AW 任务切分与 `train_order` 协议。
25. **`code/v200_clean/configs/codex_aw_official_minimal.ipynb`**（367 行，16,906 B）：AW 官方最小提示词模板（`Cell 4` 被 `aw_env.py:L55` 以 `exec` 加载）。

### 2.4 Meta-Skills 规范文件（`meta_skills/`，7/7 全覆盖）

| # | 文件路径 | 行数 | 字节 | 绑定角色常量 (`core/prompts.py`) | 主要缺陷摘要 |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 26 | `meta_skills/01_task_flow_planner.md` | 80 | 8,163 | `PLANNER_SYSTEM`, `PLAN_VERIFIER_SYSTEM` | 硬限 `2..3 (at most 4)` 阶段；`missed_reuse` 未定义元素 Schema 导致 `planner.py:L390` 近似死代码；`reuse_intent` 不传给 Verifier |
| 27 | `meta_skills/02_stage_verifier.md` | 30 | 3,474 | `SUBTASK_VERIFIER_SYSTEM` | `executor.py:L303-L352` 忽略 `verified` 字段；缺分页完备性检查；文档/报错观测未被代码排除 |
| 28 | `meta_skills/03_method2_debugger.md` | 119 | 10,598 | `M2_MACRO_PHASE_SYSTEM`, `M2_LOCALIZE_SYSTEM`, `M2_BACKWARD_REGRESS_SYSTEM`, `M2_GROUNDING_AUDIT_SYSTEM` | 缺 $I(\Phi_k)$；Role 4.3 无权设 `plan_revision_needed`；无 Type A/B/AB 分类与递归细分树；`phase_verdicts`/`recovered_later`/`failed_checks` 被代码丢弃 |
| 29 | `meta_skills/04_skill_author_nsi.md` | 41 | 3,924 | `DISTILL_PROCEDURE_SYSTEM`, `REFINE_PROCEDURE_DIFF_SYSTEM` | `REFINE_PROCEDURE_DIFF_SYSTEM` 仅 2 行散文且被灌入整份 `_M04`；缺复合超边技能规范；缺无 Location 槽位探索循环约束 |
| 30 | `meta_skills/05_skill_reviewer.md` | 26 | 2,879 | `SKILL_REVIEWER_SYSTEM` | 仅限 4 类窄阻断原因；将单题硬编码房间/容器藏于 `hardcoded_secret` 造成漏放；唯一示例为 `approved: true` |
| 31 | `meta_skills/06_range_abstractor.md` | 71 | 4,691 | `ABSTRACTION_PLANNER_SYSTEM`, `SIBLING_STAGE_MATCHER_SYSTEM`, `INVARIANT_SYNTH_SYSTEM` | 限 1–2 正向探针，0 负向/边界探针；无 `L1->L2`；`selected_probe_tasks` 仅支持单槽位字符串 `slot_value` |
| 32 | `meta_skills/07_retrieval_verifier.md` | 18 | 1,894 | `RETRIEVAL_VERIFIER_SYSTEM` | 4 项阻断检查折叠为单个 `applicable` 布尔值，无分项核验表 |

### 2.5 测试脚本与离线夹具（`tests/`，9 文件全覆盖）

33. **`code/v200_clean/tests/test_v200_unit.py`**（398 行，22,485 B）：**唯一真正离线确定性单测套件**（10 个测试函数 `[L26-L384]`，SW/AW 两环境均 `10/10 PASS`）。
34. **`code/v200_clean/tests/test_module_contracts.py`**（336 行，17,826 B）：5 个模块契约测试（`M0/M1/M2/M3/M6` `[L57-L310]`），**全部强依赖在线 `LLMClient`**（Phase 0 离线模式未执行）。
35. **`code/v200_clean/tests/test_v510_contracts.py`**（224 行，13,219 B）：5 个回归契约测试（`[L29-L210]`），**全部强依赖在线 `LLMClient`**（Phase 0 离线模式未执行）。
36. **`code/v200_clean/tests/run_gate2_curriculum.py`**（145 行，7,511 B）：在线 Gate-2 课程实验脚本。
37. **`code/v200_clean/tests/run_gate2_e2e.py`**（355 行，14,287 B）：在线 Gate-2 SW/AW 端到端实验脚本。
38. **`code/v200_clean/tests/run_gate2_sequential.py`**（294 行，11,935 B）：在线 Gate-2 顺序实验脚本。
39. **`code/v200_clean/tests/run_matched_granularity_pass1.py`**（151 行，6,412 B）：在线匹配粒度冻结 `pass@1` 评测脚本。
40. **`code/v200_clean/tests/fixtures/sw_conductivity412_early_win.json`**（376 行，24,222 B）：SW 412 提前通关夹具。
41. **`code/v200_clean/tests/fixtures/v520_diag_cases.json`**（958 行，63,533 B）：v520 诊断回放夹具。

---

## 3. 权威原始研究方法材料清点（`method_originals/`，19 文件）

Phase 0 已完整通读全部 7 份权威规范（标记 `★`），并核对行号锚点：

| 文件 | 行数 | 字节 | 权威定位与已核对关键锚点 |
| :--- | :---: | :---: | :--- |
| ★ `01_original_paper_full_text.txt` | 3,407 | 247,996 | 论文全文：方法一 `[L2213-L2476]`、方法二 `[L1433-L1580, L2482-L2863]`、方法三/四 `[L2869-L3295]`、消融 `[L3301-L3373]` |
| `02_method_walkthrough_and_details_20261121.md` | 927 | 127,462 | 方法一二详细推导与实现细节走查 |
| ★ `03_paper1_method12_pseudocode_v8_20261126.md` | 1,500 | 166,593 | v8 权威伪代码：SlotValue、EventSemanticFrame、SkillContract、H_lib、Algos 1–7、P1–P8、M2 4 角色与 Type A/B/AB 硬门禁 |
| ★ `04_paper1_method12_pseudocode_20tasks_20261125.md` | 1,252 | 133,439 | 20 任务级闭环规格与流程级复合技能 `composite_workflow` / `E_comp` / Wave 2 |
| `05_paper1_multiagent_constraints_blueprint_20261123.md` | 279 | 42,111 | 多智能体角色与约束蓝图 |
| `06_paper1_v6_dual_track_generalization_20261123.md` | 102 | 14,438 | 双轨泛化（抽象层级 + 流程层级）设计书 |
| ★ `07_paper1_v93_plannable_generalization_spec_20261130.md` | 293 | 38,618 | V9.3 `GlobalSkillBlueprint`、后验校准 A (`MACRO_MISSING_STAGE`) 与校准 B (`Empirical Split` 0-LLM Jaccard) |
| ★ `08_paper1_v94_closed_loop_audit_20261130.md` | 126 | 20,039 | V9.4 闭环审计与零退化验收口径（Gate S/A/B、`ContentHash`、`forgetting_rate == 0.00%`） |
| `09_paper1_v81_fix_spec_20261127.md` | 56 | 8,806 | v8.1 修订说明 |
| `10_method34_mechanism_blueprint_20261123.md` | 336 | 51,476 | 方法三/四机理蓝图（参考边界） |
| `11_three_papers_four_methods_plan_20261120.md` | 143 | 22,345 | 三篇论文四方法总览 |
| `12_independent_auditor_11sections_constraints_20261120.md` | 99 | 21,652 | 独立审计 11 节硬约束 |
| ★ `13_method_alignment_checklist_20261121.md` | 143 | 16,261 | 程序 vs LLM 职责严格切分 `[L11-L14]`、M1 8 机制 `[L40-L83]`、M2 4 步 `[L84-L89]`、G0–G5 门禁 `[L132-L143]` |
| `14_paper1_module_quant_and_cases_20261129.md` | 174 | 26,043 | 模块量化与案例 |
| `15a_preregistration_v102_20261207.md` | 51 | 4,996 | v102 预注册协议 |
| ★ `15b_preregistration_v103_20261207.md` | 28 | 4,304 | v103 预注册：`PROVISIONAL` 隔离、`stage_verified_probes`、M2 恢复与 3-seed McNemar + bootstrap CI |
| `16a_v94_sw_audit_record_20261130.md` | 95 | 11,141 | V9.4 SW 历史审计记录 |
| `16b_v94_aw_audit_record_20261130.md` | 82 | 10,276 | V9.4 AW 历史审计记录 |
| `17_early_findings.md` | 17 | 5,523 | 早期发现摘要 |

---

## 4. `docs/` 与 `experiments/` 资产清单

- **`docs/`（9 文件，327,597 B）**：`00_user_original_prompts_verbatim.md`（199L）、`01_method_theory_and_system_framework.md`（897L）、`02_four_methods_core_mechanisms.md`（137L）、`03_method1_method2_oral_report.md`（199L）、`04_skill_writing_and_evolution_diagnosis.md`（227L）、`05_comprehensive_audit_v500.md`（122L）、`06_complete_spec_and_acceptance_v510.md`（163L）、`07_agent_skill_organization_report.md`（353L）、`08_system_blueprint_and_contracts.md`（137L）。
- **`experiments/`（33 文件，1,606,945 B）**：
  - 6 份历史案例解剖（`experiments/diagnostics/01..06_*.md`，已核对并重新由原始 JSON 轨迹复核，发现若干新根因，见 `06_failure_trace_analysis.md`）。
  - 6 个训练运行目录的紧凑快照与技能库：`pilot10_{sw,aw}_{v525,v600,v610}/`（各含 `skill_library.json`, `live_compact_summary.json`, `run.log`, 以及除 `aw_v525` 外的 `summary.json`）。
  - 3 个冻结 `pass@1` 测试汇总：`frozen_pass1_sw_v525/`、`frozen_pass1_sw_controlled_orig10/`、`frozen_pass1_sw_matched10/`。
