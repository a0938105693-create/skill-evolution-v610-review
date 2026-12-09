# 独立盲测集 ONE-SHOT 泛化评测报告（07_independent_blind_test_results）

## 1. 严格盲测合规声明

- **先冻结数据集，再冻结代码与提示词，最后一次性运行评估（ZERO tuning on blind set）**：
  - 盲测集锁定时间：`2026-12-09T15:48:58.966653+00:00`（0/296 重叠）
  - 代码与提示词锁定时间：`2026-12-09T16:01:42Z`
  - 盲测运行次数：**严格 1 次（ONE-SHOT #1）**，未根据任何盲测结果调整提示词、规则或词表。

## 2. 独立盲测 100 例复杂事件（`blind_events_100.json`，ONE-SHOT）

### Blind-100 事件语义 ONE-SHOT 结果（n=100，完整保留原始词面精确匹配与规范语义四口径）

| 对照臂 | 原始词面谓词 | 规范谓词(条件等价) | 原始角色 F1 | 十要素语义角色 F1 | 关键约束召回 | 量词准确 | 条件分支正类召回 | **原始词面完全匹配** | **完整事件语义匹配** | FA(词面)/FA(语义) | Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| E1_rule_only | 36.0% | 36.0% | 30.91% | 62.25% | 57.34% (82/143) | 74.0% | 45.0% (9/20) | **5.0%** (5/100) | **9.0%** (9/100) | 95/91 | 0 |
| E2_9b_direct | 68.0% | 68.0% | 67.71% | 75.78% | 90.21% (129/143) | 86.0% | 90.0% (18/20) | **18.0%** (18/100) | **25.0%** (25/100) | 82/75 | 362,426 |
| E3_9b_plus_verifier | 57.0% | 57.0% | 61.77% | 69.12% | 67.13% (96/143) | 81.0% | 70.0% (14/20) | **18.0%** (18/100) | **25.0%** (25/100) | 64/57 | 362,426 |
| E4_9b_plus_feedback | 68.0% | 68.0% | 68.02% | 76.12% | 90.91% (130/143) | 96.0% | 95.0% (19/20) | **21.0%** (21/100) | **30.0%** (30/100) | 79/70 | 383,040 |

### 2.1 逐现象类别细粒度结果（E4）

| 盲测语义现象类别 | 样本数 | 词面谓词 | 条件规范谓词 | 关键约束召回 | 量词准确 | 分支准确 | 词面完全匹配 | 完整语义匹配 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `compound_entity` | 26 | 88.46% | 88.46% | 100.0% | 96.15% | 100.0% | 26.92% | 38.46% |
| `conditional_branch` | 20 | 55.0% | 55.0% | 73.68% | 90.0% | 95.0% | 10.0% | 10.0% |
| `ditransitive` | 8 | 50.0% | 50.0% | 100.0% | 100.0% | 100.0% | 12.5% | 50.0% |
| `multi_constraint` | 20 | 80.0% | 80.0% | 97.78% | 95.0% | 100.0% | 25.0% | 25.0% |
| `multi_event_nesting` | 24 | 29.17% | 29.17% | 70.97% | 91.67% | 95.83% | 8.33% | 8.33% |
| `numeric_quantifier` | 10 | 80.0% | 80.0% | 95.65% | 100.0% | 100.0% | 20.0% | 20.0% |
| `passive_voice` | 6 | 83.33% | 83.33% | 100.0% | 100.0% | 100.0% | 50.0% | 66.67% |
| `role_confusion` | 20 | 65.0% | 65.0% | 100.0% | 100.0% | 100.0% | 20.0% | 45.0% |
| `state_vs_action_confusion` | 12 | 75.0% | 75.0% | 75.0% | 100.0% | 100.0% | 25.0% | 41.67% |
| `universal_quantifier` | 7 | 100.0% | 100.0% | 100.0% | 85.71% | 100.0% | 28.57% | 28.57% |
| `unseen_predicate_combo` | 20 | 95.0% | 95.0% | 100.0% | 95.0% | 100.0% | 35.0% | 45.0% |

### 2.2 盲测 100 例 vs 冻结 200 例泛化差距分析（E4）

| 指标 | Frozen-200 (Run_5) | Blind-100 (ONE-SHOT #1) | 泛化差值 (Blind − Frozen) |
| :--- | :---: | :---: | :---: |
| 原始词面谓词准确率 | 76.5% | 68.0% | -8.50 pp |
| 条件规范谓词准确率 | 78.0% | 68.0% | -10.00 pp |
| 十要素语义角色 F1 | 83.89% | 76.12% | -7.77 pp |
| 关键约束召回率 | 91.03% | 90.91% | -0.12 pp |
| 条件分支正类召回 | 100.0% | 95.0% | -5.00 pp |
| 原始词面完全匹配率 | 40.0% | 21.0% | -19.00 pp |
| 完整事件语义匹配率 | 49.0% | 30.0% | -19.00 pp |

## 3. 独立盲测 20 道复杂长程任务（`blind_tasks_20.json`，ONE-SHOT）

- **Blind-Grounded-19（E6 严格门禁）**：
  - `PLAN_VERIFIED`：`11/19`（`57.89%`）
  - 必要事件覆盖率：`54.46%`（`55/101`）
  - 关键事件遗漏率：`45.54%`（`46/101`）
  - 因果依赖 F1：`65.99%` | I/O 完整率：`57.94%` | 终局目标覆盖：`57.89%`
  - 独立标注原子操作粒度指标：`AtomicOperationCoverage = 96.04%` (`97/101`)、`UnexpandedRequiredCompositeCount = 0`、`UnsupportedExtraEventCount = 0`
- **两道专项盲测结构探针**：
  - **`BT15`（合法零依赖边并行 DAG 探针）**：最终状态 **`PLAN_VERIFIED`**，依赖边数 `0`，并行组 `[['E1', 'E2']]`（验证 Bug R1 与 R2-1 绝不误串行化独立并行事件）；
  - **`BT20`（AppWorld 不存在应用 `Slack` 探针）**：最终状态 **`UNSUPPORTED_ENVIRONMENT`**，环境接地状态 `UNSUPPORTED_ENVIRONMENT`，未经证实目标替换 = **`0`**。

### 3.1 盲测 20 道任务逐题明细（E6）

| Task ID | 域 | 初始状态 | E6 最终状态 | 事件数 | 依赖数 | 回写采纳边 | 关键事件遗漏 | `AtomicOpCov` | `Unexp` | `Extra` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| BT01 | scienceworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 7 | 6 | 0 | 0/7 | 100.0% | 0 | 0 |
| BT02 | scienceworld | PLAN_VERIFIED | **PLAN_VERIFIED** | 6 | 5 | 0 | 0/6 | 100.0% | 0 | 0 |
| BT03 | scienceworld | PLAN_VERIFIED | **PLAN_VERIFIED** | 5 | 4 | 0 | 1/6 | 100.0% | 0 | 0 |
| BT04 | scienceworld | PLAN_VERIFIED | **PLAN_VERIFIED** | 5 | 4 | 0 | 0/4 | 100.0% | 0 | 0 |
| BT05 | scienceworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 5 | 4 | 0 | 0/5 | 60.0% | 0 | 0 |
| BT06 | scienceworld | PLAN_VERIFIED | **PLAN_VERIFIED** | 6 | 5 | 0 | 0/6 | 100.0% | 0 | 0 |
| BT07 | appworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 6 | 6 | 0 | 0/6 | 100.0% | 0 | 0 |
| BT08 | appworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 6 | 6 | 0 | 0/6 | 100.0% | 0 | 0 |
| BT09 | appworld | PLAN_UNVERIFIED | **PLAN_VERIFIED** | 7 | 7 | 2 | 0/6 | 100.0% | 0 | 0 |
| BT10 | appworld | PLAN_VERIFIED | **PLAN_VERIFIED** | 7 | 6 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT11 | appworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 7 | 7 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT12 | appworld | PLAN_UNVERIFIED | **PLAN_VERIFIED** | 8 | 9 | 1 | 0/6 | 100.0% | 0 | 0 |
| BT13 | appworld | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 6 | 6 | 0 | 0/6 | 100.0% | 0 | 0 |
| BT14 | general | PLAN_VERIFIED | **PLAN_VERIFIED** | 6 | 5 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT15 | general | PLAN_VERIFIED | **PLAN_VERIFIED** | 2 | 0 | 0 | 0/2 | 100.0% | 0 | 0 |
| BT16 | general | PLAN_VERIFIED | **PLAN_VERIFIED** | 5 | 4 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT17 | general | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 6 | 6 | 0 | 2/5 | 60.0% | 0 | 0 |
| BT18 | general | PLAN_VERIFIED | **PLAN_VERIFIED** | 5 | 4 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT19 | general | PLAN_UNVERIFIED | **PLAN_UNVERIFIED** | 7 | 7 | 0 | 0/5 | 100.0% | 0 | 0 |
| BT20 | appworld | UNSUPPORTED_ENVIRONMENT | **UNSUPPORTED_ENVIRONMENT** | 0 | 0 | 0 | 3/3 | N/A | N/A | N/A |
