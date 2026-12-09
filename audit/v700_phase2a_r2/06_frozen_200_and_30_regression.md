# 冻结回归基准复测报告：200 例事件与 30 道复杂任务（06_frozen_200_and_30_regression）

## 1. 数据集完整性与暴露历史（严禁隐瞒历史暴露！）

- `phase1f_a_independent_200.json` SHA-256：`4eb79456283efa46a85efc82a9cbadadc5a1136e29b4c11b236210d4aa8a3099`（**一致，0 标签修改**）
- `phase1f_c_complex_tasks_30.json` SHA-256：`509082b1d25d83d106f994f8e03ec2ffb622fe1a99020c7d97502d2e8005f8a9`（**一致，0 标签修改**）
- **暴露次数**：本轮为 `Run_5_Phase2A_R2`（此前经历 `Run_0_Phase1F`、`Run_1/2_Phase2A`、`Run_3/4_Phase2A_R`）。因此本节仅代表**冻结回归稳定性验证**，独立未见泛化能力请以 `07_independent_blind_test_results.md`（ONE-SHOT）为准！

## 2. 冻结 200 例事件语义回归（E1–E4）

### Frozen-200 事件语义回归（n=200，完整保留原始词面精确匹配与规范语义四口径）

| 对照臂 | 原始词面谓词 | 规范谓词(条件等价) | 原始角色 F1 | 十要素语义角色 F1 | 关键约束召回 | 量词准确 | 条件分支正类召回 | **原始词面完全匹配** | **完整事件语义匹配** | FA(词面)/FA(语义) | Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| E1_rule_only | 51.5% | 51.5% | 32.79% | 62.88% | 54.7% (128/234) | 75.5% | 43.33% (13/30) | **10.0%** (20/200) | **16.5%** (33/200) | 180/167 | 0 |
| E2_9b_direct | 77.0% | 78.5% | 74.88% | 84.03% | 88.03% (206/234) | 84.5% | 96.67% (29/30) | **35.0%** (70/200) | **42.0%** (84/200) | 130/116 | 723,381 |
| E3_9b_plus_verifier | 65.5% | 67.0% | 69.54% | 77.15% | 70.09% (164/234) | 78.0% | 76.67% (23/30) | **34.5%** (69/200) | **41.5%** (83/200) | 94/80 | 723,381 |
| E4_9b_plus_feedback | 76.5% | 78.0% | 74.72% | 83.89% | 91.03% (213/234) | 92.0% | 100.0% (30/30) | **40.0%** (80/200) | **49.0%** (98/200) | 119/101 | 762,412 |

## 3. 冻结 30 道复杂任务回归（Grounded-27 + 3 道环境冲突探针）

- **Grounded-27（E6 严格门禁）**：
  - `PLAN_VERIFIED`：`17/27`（`62.96%`）
  - 必要事件覆盖率：`59.85%`（`79/132`）
  - 关键事件遗漏率：`40.46%`（`53/131`）
  - 因果依赖 F1：`70.43%` | I/O 完整率：`65.71%` | 终局目标覆盖：`55.93%`
  - R2-2 三项粒度指标：`AtomicOperationCoverage = 97.5%`、`UnexpandedRequiredCompositeCount = 0`、`UnsupportedExtraEventCount = 0`
  - 非法循环：`0` | 未验证执行：`0`
- **3 道环境冲突探针（`CT10`, `CT19`, `CT20`）**：
  - 实测拦截：`{"CT10": {"final_status": "UNSUPPORTED_ENVIRONMENT", "env_grounding_status": "UNSUPPORTED_ENVIRONMENT", "blocked_as_unsupported": true}, "CT19": {"final_status": "UNSUPPORTED_ENVIRONMENT", "env_grounding_status": "UNSUPPORTED_ENVIRONMENT", "blocked_as_unsupported": true}, "CT20": {"final_status": "UNSUPPORTED_ENVIRONMENT", "env_grounding_status": "UNSUPPORTED_ENVIRONMENT", "blocked_as_unsupported": true}}`
  - 未经证实目标替换次数：**`0`**
- **历史长图重点回归任务**：
  - `CT25`：最终状态 `PLAN_VERIFIED`，事件数 `7`，修订 `2` 轮，并行组 `[['E2', 'E3']]`
  - `CT28`：最终状态 `PLAN_VERIFIED`，事件数 `6`，修订 `0` 轮，非法循环 `0`
