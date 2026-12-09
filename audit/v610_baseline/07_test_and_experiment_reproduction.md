# 07. 离线测试复现、确定性缺陷探针与历史实验复算报告（Test & Experiment Reproduction）

> **审计基准**：commit `0c7512e6ca39291314d3326f244b5021cd3901d4`（与 `v200_clean/` `diff -rq` 0 差异）
> **严格诚实原则**：仅将实际执行并通过的离线测试标记为 PASS；强依赖在线 `LLMClient` 的契约套件明确标记为 `NOT RUN (LLM-dependent)`，绝不虚报通过。

---

## 1. 离线单元测试执行复现（完整命令与原始输出）

### 1.1 `tests/test_v200_unit.py`（双 Conda 环境复现：`10/10 PASS`）

**执行命令**：
```bash
REPO="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo"
SW_PY="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/anaconda3/envs/scienceworld/bin/python"
AW_PY="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/anaconda3/envs/appworld/bin/python"

PYTHONPATH="$REPO/code" "$SW_PY" -m v200_clean.tests.test_v200_unit
PYTHONPATH="$REPO/code" "$AW_PY" -m v200_clean.tests.test_v200_unit
```

**原始输出（SW 与 AW 两环境完全一致，退出码 `0`）**：
```text
PASS test_granularity_comparison (including strict var_type algebra)
PASS test_nsi_infoflow_validation
PASS test_json_parse
PASS test_operation_catalog_reuse_and_retract
PASS test_sw_prefix_compaction
PASS test_structural_plan_issues
PASS test_alignment_and_quote_grounding
PASS test_v520_alignment_and_branch_hygiene
PASS test_v600_root_cause_upgrades
PASS test_context_format_budget
ALL CORE UNIT TESTS PASSED!
```

### 1.2 在线 LLM 依赖契约套件状态诚实披露

| 测试文件 | 函数数 | 依赖条件 | Phase 0 执行状态 | 说明 |
| :--- | :---: | :--- | :---: | :--- |
| `tests/test_v200_unit.py` | 10 | 纯离线确定性 | **PASS (10/10)** | SW/AW 双环境退出码 0；但未覆盖以下 8 个 P0 确定性缺陷 |
| `tests/test_module_contracts.py` | 5 (`M0/M1/M2/M3/M6`) | 全部需在线 `LLMClient` | **NOT RUN (LLM-dependent)** | 通读确认全部 5 个函数必传 `llm: LLMClient`，离线试调 `test_m6` 报 `TypeError: missing 1 required positional argument: 'llm'` |
| `tests/test_v510_contracts.py` | 5 (`part_verifier..realign`) | 全部需在线 `LLMClient` | **NOT RUN (LLM-dependent)** | 通读确认全部 5 个函数必传 `llm: LLMClient` |
| `tests/run_gate2_*.py` & `run_matched_*.py` | 4 脚本 | 在线 LLM + 模拟器 | **NOT RUN (Online E2E)** | 属于在线评测脚本，Phase 0 只读审计未触发在线调用 |

---

## 2. 8 项确定性缺陷探针实测结果（100% 离线可复现，`VERIFIED`）

通过只读 Python 探针在 `scienceworld` Conda 环境下直接调用 `code/v200_clean/` 目标函数（零修改任何源码），全部 8 项缺陷均 100% 复现：

| 探针 ID | 目标函数与行号 | 测试输入 | 实测原始输出 | 证实的缺陷 |
| :-: | :--- | :--- | :--- | :--- |
| **Probe 1A** | `schemas.py:compare_variable_slot [L143-L146]` | `range[metals: metal pot, aluminum foil | Object]` vs `concrete[adult bee | Object]` | `PROBE_1A: SUBSUMES` | 同大类无条件 `SUBSUMES`（`M1-02`） |
| **Probe 1B** | `schemas.py:compare_variable_slot [L110, L143-L146]` | `range[metals | Object]` vs `concrete[blue box | Container]` | `PROBE_1B: SUBSUMES` | `Object` 与 `Container` 均归入 `"entity"` 跨类放行（`M1-02`） |
| **Probe 2** | `distiller.py:_auto_parameterize_slots [L163-L205]` | `"pick up glass from glass table and put in blue box"` (`source_entity="glass"`) | `pick up $var.source_entity from $var.source_entity table and put in $var.destination_container` | 正则误伤无关复合短语（`M1-06`） |
| **Probe 3** | `distiller.py:_parse_workflow [L39-L62]` | `[{"id":"S1","kind":"parallel_fork","next":None}, {"id":"S2","kind":"branch","next":None}, {"id":"S3","kind":"action"}]` | `[('S1', 'action', 'S2'), ('S2', 'branch', 'S3'), ('S3', 'action', None)]` | 非法节点静默降级 + `branch` 自动串行改图（`M1-05`） |
| **Probe 4** | `schemas.py:validate_skill_infoflow [L609-L691]` | 自环节点 `S1->S1`、无 `end_success`、`reads=["undeclared_var"]` | `{'valid': True, 'errors': [], 'warnings': ['no_explicit_end_success_node_reachable', 'undeclared_read:S1:undeclared_var']}` | 致命错误降级为被忽略的 `warnings` + 无限自环漏检（`M1-05`） |
| **Probe 5** | `schemas.py:check_granularity_alignment [L579-L603]` | L1 `range` 槽位 `verified_values=["thermometer","living thing"]`，节点写 `"teleport to kitchen for thermometer then focus on $var.target_entity"` | `PROBE_5: []` | `range` 槽位 `verified_values` 硬编码完全漏检（`M1-04`） |
| **Probe 6** | `executor.py:SkillLibrary.match_for_subtask [L91-L100]` | 库中同时含精确 `L0_exact(thermometer)` 与宽泛 `L1_broad([thermometer, living thing])`，查 `thermometer` | `PROBE_6: L1_broad` | L1 永远压过精确匹配 L0，违背方法一检索序（`M1-10`） |
| **Probe 7** | `envs/aw_env.py:guard_non_final_stage_action [L321-L337]` | `"if ok:\n    apis.supervisor.complete_task()\nprint(1)"` 后调用 `compile()` | `IndentationError: expected an indented block after 'if' statement on line 1` | 按行字符串注释破坏 Python 语法块（`EX-01`） |
| **Probe 8** | `envs/sw_env.py:is_error_observation [L172-L176]` | 3 条高频 SW 失败反馈（`not something that can be activated`, `That can't be moved there`, `Connections must specify...`） | 全部返回 **`False`** | 核心失败观测未被识别为报错，污染 M2 与前缀压缩（`EX-01`） |

---

## 3. 全部历史实验原始数据复算表（含精确 Wilson 95% 置信区间）

直接从只读原始文件 `v200_clean/runs/*/live.jsonl` 与 `frozen_pass1_*/summary.json` 逐行复算（`VERIFIED`）：

### 3.1 训练/探索集历史实验（ScienceWorld & AppWorld）

| 实验目录 | 方法臂 | 实际完成题数 $n$ | 通关率 (`won/n`) | Wilson 95% CI | `pass@1` | `won@4` | 平均最高分 | 平均总步数 | `L0+` | 回放失败 | 无回归覆盖 (`sup`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `pilot10_sw_v400` | `raw_9b` | 10 | 2/10 (20.0%) | `[5.7%, 51.0%]` | 2/10 | — | 37.0 | 17.2 | 0 | 0 | 0 |
| `pilot10_sw_v400` | `error_pattern` | 10 | 3/10 (30.0%) | `[10.8%, 60.3%]` | — | 3/10 | 60.9 | 63.7 | 0 | 0 | 0 |
| `pilot10_sw_v400` | `reflexion` | 10 | 4/10 (40.0%) | `[16.8%, 68.7%]` | — | 4/10 | 58.4 | 51.2 | 0 | 0 | 0 |
| `pilot10_sw_v400` | `pass_at_n` | 10 | 5/10 (50.0%) | `[23.7%, 76.3%]` | — | 5/10 | 67.2 | 56.0 | 0 | 0 | 0 |
| `pilot10_sw_v525` | `ours_v200` | 10 | **8/10 (80.0%)** | `[49.0%, 94.3%]` | 1/10 | 4/10 | 88.7 | 69.8 | 11 | 7 | 1 |
| `pilot10_sw_v600` | `ours_v200` (中断于第 6 题) | 6 | 4/6 (66.7%) | `[30.0%, 90.3%]` | 0/6 | 2/6 | 79.7 | 108.2 | 9 | 3 | 0 |
| `pilot10_sw_v610` | `ours_v200` (中断于第 7 题) | 7 | **6/7 (85.7%)** | `[48.7%, 97.4%]` | 0/7 | 3/7 | 89.0 | **167.6** | 9 | 4 | **1** |
| `pilot10_aw_v400` | `raw_9b` | 10 | 0/10 (0.0%) | `[0.0%, 27.8%]` | 0/10 | — | 57.9 | 38.6 | 0 | 0 | 0 |
| `pilot10_aw_v400` | `reflexion` | 10 | 0/10 (0.0%) | `[0.0%, 27.8%]` | — | 0/10 | 70.0 | 128.6 | 0 | 0 | 0 |
| `pilot10_aw_v400` | `error_pattern` | 10 | 1/10 (10.0%) | `[1.8%, 40.4%]` | — | 1/10 | 74.0 | 131.4 | 0 | 0 | 0 |
| `pilot10_aw_v400` | `pass_at_n` | 10 | 2/10 (20.0%) | `[5.7%, 51.0%]` | — | 2/10 | 81.5 | 118.1 | 0 | 0 | 0 |
| `pilot10_aw_v525` | `ours_v200` (中断于第 5 题) | 5 | 1/5 (20.0%) | `[3.6%, 62.4%]` | 0/5 | 0/5 | 83.3 | 259.4 | 5 | 6 | 0 |
| `pilot10_aw_v600` | `ours_v200` (中断于第 3 题) | 3 | 2/3 (66.7%) | `[20.8%, 93.9%]` | 0/3 | 0/3 | 95.2 | 208.7 | 4 | 4 | 0 |
| `pilot10_aw_v610` | `ours_v200` (中断于第 3 题) | 3 | **3/3 (100.0%)** | `[43.9%, 100.0%]` | 0/3 | 1/3 | 100.0 | 114.7 | 3 | 4 | 0 |

### 3.2 冻结技能库未见泛化集 `pass@1` 复算（ScienceWorld）

| 评测目录 | `raw_9b` 通关 (Wilson 95% CI) | `raw_9b` 均分/均步 | `ours_frozen_pass1` 通关 (Wilson 95% CI) | `ours` 均分/均步 | 技能命中任务 | 核查发现 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `frozen_pass1_sw_v525` | 3/10 (30.0%, `[10.8, 60.3]`) | 57.2 / 21.0 | 4/10 (40.0%, `[16.8, 68.7]`) | 58.2 / 16.1 | **9/10** | 占位符缺陷 `L1_7407d1` 滥命中 9/10 题，拖垮 `use-thermometer-405` (82->0) |
| `frozen_pass1_sw_controlled_orig10` | 3/10 (30.0%, `[10.8, 60.3]`) | 48.9 / 20.6 | 3/10 (30.0%, `[10.8, 60.3]`) | 50.7 / 15.9 | 3/10 | 控检索后 `find-animal-225/226` 均从 25->100，但其余未命中题回退 |
| `frozen_pass1_sw_matched10` | 1/10 (10.0%, `[1.8, 40.4]`) | 36.9 / 15.5 | **4/10 (40.0%, `[16.8, 68.7]`)** | **77.4** / 20.0 | 9/10 | 同粒度未见题均分翻倍 (+40.5)，但通关率仅 40%，距目标 95% 差距巨大 |

---

## 4. 模块六 `EXP_INFRA`（环境适配、基线对称性与实验设施）逐项审计（得分：2 / 8 = 25.0%）

### [EX-01] [P0] 环境适配器错误识别与非末阶段护栏（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/envs/sw_env.py`, `code/v200_clean/envs/aw_env.py`, `code/v200_clean/configs/codex_sw_system_prompt.md`
2. **函数名称**：`ScienceWorldEnvAdapter.is_error_observation`, `AppWorldEnvAdapter.guard_non_final_stage_action`, `extract_python_code`
3. **代码行范围**：`sw_env.py [L172-L176]`、`aw_env.py [L96-L104, L321-L337]`、`codex_sw_system_prompt.md [L5, L23]`
4. **原始方法依据**：总指令 §4.2（环境负责提供真实执行反馈，程序负责确定性校验与协议保护）。
5. **当前实现行为**：(1) `aw_env.guard_non_final_stage_action` 按行注释 `complete_task(` 导致 `if/else` 块抛 `IndentationError`、多行调用抛 `SyntaxError`；(2) `extract_python_code` 无代码围栏时直接放行纯自然语言进 REPL 报 `SyntaxError`；(3) `aw_env` 未覆写 `compact_replay_actions`，导致前缀重放重跑所有报错与文档查询步；(4) `sw_env.is_error_observation` 漏检 3 类高频 SW 报错；(5) `codex_sw_system_prompt.md:L5` 错误宣称“所有容器已打开”并缺失 `focus on` 负分终止说明，污染下游全智能体。
6. **运行日志**：`T01 (grow-fruit-53)` 受“容器全开”误导；`T02 (SW 262)` `Connections must specify...` 未标 `[ERROR]`；`T03 (AW 302c169_3)` 重放浪费步数。
7. **测试命令**：Probe 7 与 Probe 8（见本报告 §2）。
8. **真实结果**：Probe 7 抛 `IndentationError`；Probe 8 对全部 3 条 SW 失败反馈返回 `False`。
9. **根因**：字符串正则替代 AST 级代码护栏、错误模式表严重不全、沿用带事实瑕疵的旧提示词。
10. **修改建议**：AW 护栏改用 Python `ast` 精确替换 `complete_task(...)` 为安全 `pass`/提示语句并补全 `compact_replay_actions`；SW 扩展确定性错误反馈识别并补齐客观语法契约（不含领域解题提示）。

### [EX-02] [P1] 对照基线公平性与指标统计准确性（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/baselines/runners.py`
2. **函数名称**：`run_single_native_episode`, `run_baseline_on_task`
3. **代码行范围**：`L20-L226`（非对称点 `L44-L50, L63-L64, L115, L220`）
4. **原始方法依据**：总指令第 1 章（实验可复现性与对照实验公平性）；`method_originals/15b_preregistration_v103_20261207.md`。
5. **当前实现行为**：共享同构 9B 与同一适配器，但缺少 `executor.py` 的 `finish_reason=="length"` 扩容重试、12K 早压缩置顶和重复动作提醒；`error_pattern` 仅单题内记忆；`action is None` 提前退出跳过 AW 评分；复用 `shared_attempt1` 时 `wall_sec` 漏加首轮耗时。
6. **运行日志**：`pilot10_sw_v400` / `pilot10_aw_v400` 基线统计日志（`live.jsonl`）。
7. **测试命令**：通读 `baselines/runners.py:L20-L226` 并逐行对照 `agents/executor.py:L610-L674`。
8. **真实结果**：存在 3 处执行器非对称与 2 处统计/评分小漏洞。
9. **根因**：`executor.py` 在 v525/v600 持续叠加了工程稳定性增强，但未同步到 `baselines/runners.py`。
10. **修改建议**：在 Phase 7 正式实验前统一底层 Actor 执行循环（共享 length 重试与压缩策略），修复 `wall_sec` 统计与 AW 提前退出评估，确保 100% 公平对照。

### [EX-03] [P1] 离线单元测试与契约测试基础设施（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/tests/test_v200_unit.py`, `test_module_contracts.py`, `test_v510_contracts.py`
2. **函数名称**：`test_v200_unit.py`（10 函数）、`test_module_contracts.py`（5 函数）、`test_v510_contracts.py`（5 函数）
3. **代码行范围**：`test_v200_unit.py [L26-L384]`、`test_module_contracts.py [L57-L310]`、`test_v510_contracts.py [L29-L210]`
4. **原始方法依据**：总指令第 5 章（各阶段必须具备可离线复现的黄金测试集与确定性门禁）。
5. **当前实现行为**：`test_v200_unit.py` 离线 10/10 PASS，但测试用例是针对旧假设编写的，未能捕获本轮发现的 8 个确定性 P0 缺陷（Probe 1–8）；另两套契约测试强依赖在线 LLM 服务，缺少 Mock/黄金离线回归测试。
6. **运行日志**：本报告 §1.1–§1.2 与 §2 实测结果。
7. **测试命令**：`PYTHONPATH=.../code "$SW_PY" -m v200_clean.tests.test_v200_unit` 及 Probe 1–8。
8. **真实结果**：10/10 离线单测通过，但 8/8 确定性缺陷探针全部触发真实 Bug。
9. **根因**：单测只验证“正向快乐路径”，未编写对抗性边界用例与默认放行回归测试。
10. **修改建议**：从 Phase 1 开始实行测试先行：每阶段先建立黄金测试集（Phase 1 60 例、Phase 3 40 例、Phase 4 150 例、Phase 5 50 例），并将 Probe 1–8 全部固化为永久回归单测。

### [EX-04] [P0] 原始实验完成率、独立泛化与统计置信区间达标度（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`experiments/pilot10_*/`, `experiments/frozen_pass1_*/`
2. **函数名称**：`run_pilot10.py:main`, `eval_frozen_pass1.py:main`
3. **代码行范围**：`run_pilot10.py [L164-L340]`、`eval_frozen_pass1.py [L126-L237]`
4. **原始方法依据**：总指令目标 A（每数据集 20/20 = 100%）、目标 E（每数据集 ≥100 独立泛化实例、观测成功率 ≥95% + Wilson CI）、目标 F（退化率 0%）。
5. **当前实现行为**：v610 在两数据集均未跑满 10 题即中止（SW 6/7 = 85.7%, CI `[48.7%, 97.4%]`, 均步 167.6；AW 3/3 = 100.0%, CI `[43.9%, 100.0%]`）；v525 SW 8/10 = 80.0%；冻结未见 `pass@1` 仅 30%–40%（`n=10`，Wilson 上界仅 68.7%），远未达到 20/20 与 ≥95%/100 目标。
6. **运行日志**：本报告 §3.1 与 §3.2 全部复算表。
7. **测试命令**：`07` 复算脚本（直接解析 `runs/*/live.jsonl` 与 `frozen_pass1_*/summary.json`）。
8. **真实结果**：无任何数据集达到 20/20 完成或 ≥95%（`n>=100`）独立泛化门槛，且存在未验证覆盖旧 L0 的零退化违规。
9. **根因**：上游 S1 表示、方法一双轨泛化、方法二确定性归因与生命周期零退化均未达标，直接反映在实验指标上。
10. **修改建议**：严格按 Phase 1–6 逐一通过 P0 门禁后再启动 Phase 7 正式多数据集实验（20 道探索集 + ≥100 独立泛化测试集 + 全量 Wilson CI 与历史零退化日志）。
