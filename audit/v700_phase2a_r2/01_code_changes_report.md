# Phase 2A-R2 代码修改报告（01_code_changes_report）

## 1. 基线与隔离保护证明

- **目标分支**：`feat/v700-refactor`（严格基于 Phase 2A-R 提交 `98a450aa` 增量演进）。
- **只读保护核验**：
  - `v610-baseline-frozen`（`0c7512e6`）：`code/v200_clean/`、`experiments/`、`method_originals/`、`docs/` **0 修改**；
  - `audit/v700_phase1f/`（冻结数据集 `phase1f_a_independent_200.json` 与 `phase1f_c_complex_tasks_30.json`）：**0 修改**；
  - `audit/v700_phase2a/`、`audit/v700_phase2a_r/`：历史审计与实验记录 **0 修改**；
  - 独立盲测集 `audit/v700_phase2a_r2/blind_datasets/{blind_events_100.json, blind_tasks_20.json}` 于 **代码冻结前** 生成锁定，并在正式评估前由 `code_freeze_manifest.json`（冻结时刻 `2026-12-09T16:01:42Z`）完成全量 SHA-256 校验（共校验 `20` 个代码文件与 `4` 个冻结数据集）。
- **严格阶段边界**：本阶段**零正式 L0/L1/L2/复合技能入库**，未启动方法二算法重构或技能库演化（全部执行记录标记 `formal_skill_promoted = false`, `isolated_record_only = true`）。

## 2. 本阶段新增与修改模块清单

| 模块路径 | 变更类型 | 对应任务项 | 核心职责与修改原因 |
| :--- | :---: | :---: | :--- |
| `v700_clean/core/event_granularity.py` | **新增** | R2-2 (Gate T10) | 实现三类事件分类（`atomic_operation` / `logical_composite` / `verification`）、九要素 `EventGranularitySpec`、独立必要原子操作提取器及三项确定性粒度指标（`AtomicOperationCoverage`、`UnexpandedRequiredCompositeCount`、`UnsupportedExtraEventCount`）；拦截粗粒度压缩（如 AppWorld `6104387_2` 合并 `songs/albums/playlists`）与无指令依据破坏性额外动作（如 `deactivate spotify`）。 |
| `v700_clean/core/two_stage_compiler.py` | **增强** | R2-1 / R2-2 / E4–E6 | 新增九步确定性 I/O 依赖边回写算法 `derive_verified_io_backprop_edges` 与 `apply_verified_io_edge_backpropagation`；新增 Stage-1 粒度预检及 E4/E5/E6 消融开关（`enable_io_backprop`、`enable_granularity_gate`）；严格保留独立并行事件不被错误串行化，并用 Kahn 无环检验拒绝任何致环边。 |
| `v700_clean/core/task_completeness_verifier.py` | **增强** | R2-2 / R2-3 | 在 `_verify_final_acceptance_criterion_support` 中新增五维终局证据分项核验（`necessary_operation`、`final_state`、`file_or_data_artifact`、`env_native_termination`、`conditional_branch_outcome`），将事件自身 `io_contract.inputs/outputs` 纳入多事件支撑证据并严守 Bug R2 零 `events[-1]` 兜底；接入可选 Gate `T10_event_granularity_verified`；修复完成态动词 `watered/watering` 与名词 `water` 词性边界（防止误伤 `water temperature`）。 |
| `v700_clean/core/task_compiler.py` | **增强** | R2-1 / R2-2 | 在 `CompletenessEvidence` 中新增 `io_backprop_trace` 与 `granularity_audit` 审计字段，保证依赖回写轨迹与三项粒度指标全量可追溯。 |
| `v700_clean/core/plan_executor.py` | **新增** | R2-4 (E7) | 实现同构冻结 9B 驱动的真实环境计划引导闭环执行器 `execute_verified_plan_closed_loop`，强制 Module D 执行前门禁（未验证计划 0 步阻断）、逐事件看板、非终局安全护栏（AW AST 拦截 `complete_task`、SW 非 focus 阶段拦截误发 `focus on`）、确定性后置条件核验、受限局部回退/重规划及 10 类标准失败归因 `classify_failure_10cat`。 |
| `v700_clean/core/llm_client.py` | **增强** | R2-4 (E7) | 新增向后兼容的多轮对话接口 `Frozen9BClient.chat_messages`，支持同构冻结 9B 在真实模拟器中多轮执行并精确累计 Token 与耗时（零改 `chat_json`）。 |
| `v700_clean/core/security.py` | **缺陷修复** | 凭据零泄露 | 单元测试抓出 JSON 双引号键 `"password": "[REDACTED_SECRET]"` 类赋值漏脱敏漏洞（原正则未允许键名后的闭合引号 `['"]?`），已修复并通过单元测试及全量日志零泄露扫描验证。 |
| `v700_clean/envs/aw_env.py` | **缺陷修复** | E7 记分准确性 | 在全部冻结与盲测 E1–E6 完成后，通过 E7 实测日志审计发现自 Phase 1E 潜伏的键名缺陷：`AppWorld TestTracker.to_dict()` 的失败列表键名为 `"failures"` 而旧代码误写 `"fails"`，导致部分通过时 `fails=0` 虚报 `score=100.0`（所幸 `ev.success` / `won` 准确未受污染）；已隔离修复为优先读取 `"failures"` 并新增回归测试与重跑 E7 AppWorld 拿回 100% 精确得分（不影响任何编译器或 ONE-SHOT 盲测结果）。 |
| `v700_clean/tests/test_phase2a_r2_regression.py` | **新增** | 永久回归 | 新增 18 项离线永久回归测试（覆盖 R2-1×5、R2-2×5、R2-3×3、R2-4×5），在 SW Py3.10 与 AW Py3.11 双环境全部 18/18 PASS。 |

## 3. 代码冻结指纹摘要（盲测评估前锁定）

- 冻结时间戳（UTC）：`2026-12-09T16:01:42Z`
- 校验代码文件总数：`20`
- 校验数据集总数：`4`（全部逐字节匹配）
