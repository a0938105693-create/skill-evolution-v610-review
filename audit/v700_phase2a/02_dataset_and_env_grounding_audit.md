# Phase 2A 交付物 2：冻结测试集 SHA-256 校验与评测前环境可达性预检审计

> **依据**：Phase 2A 授权指令 §五 —— *“必须验证 SHA-256 与冻结清单一致。禁止修改测试集以迎合模型输出。特别要求：先核验冻结参考答案的环境可达性与标注一致性。不得要求模型执行环境本身不支持的必要操作。发现参考答案存在歧义或环境事实冲突时，记录并暂停该案例，不得擅自修改冻结标签。”*

---

## 1. 冻结测试集 SHA-256 完整性校验

| 冻结数据集文件 | 样本规模 | 清单记录 SHA-256 (`benchmark_manifest.json`) | 实测 SHA-256 | 校验结论 |
|---|---|---|---|---|
| [`phase1f_a_independent_200.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/phase1f_a_independent_200.json) | 200 例事件语义 | `4eb79456283efa46a85efc82a9cbadadc5a1136e29b4c11b236210d4aa8a3099` | `4eb79456283efa46a85efc82a9cbadadc5a1136e29b4c11b236210d4aa8a3099` | **MATCH（零修改）** |
| [`phase1f_c_complex_tasks_30.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/phase1f_c_complex_tasks_30.json) | 30 道复杂任务 | `509082b1d25d83d106f994f8e03ec2ffb622fe1a99020c7d97502d2e8005f8a9` | `509082b1d25d83d106f994f8e03ec2ffb622fe1a99020c7d97502d2e8005f8a9` | **MATCH（零修改）** |

---

## 2. 真实模拟器能力核查（评测前直接实测）

### 2.1 ScienceWorld 真实模拟器实测
- **官方任务集核定**：共 30 类官方任务（含 `grow-fruit`, `test-conductivity-of-unknown-substances`, `use-thermometer`, `boil`, `mix-paint`, `lifespan`, `melt`, `find-animal` 等；**不包含** `litmus paper` / 酸碱 pH 试纸任务）。
- **`task-4-grow-fruit-53` 蜂巢交互实测（根治历史错误的核心依据）**：
  - 初始环境观测包含：`a bee hive (door is closed)`；
  - 实测 `activate bee hive` → 返回 `'The bee hive is not something that can be activated.'`（`is_err=True`）；
  - 实测 `open bee hive` → 返回 `'The bee hive is now open.'`（`is_err=False`），并成功释放 4 只 `adult bee` 用于授粉！
  - 因此，确定性验证器 Gate `T7_env_affordance_grounded` 将 `activate` 作用在 `bee hive` 等非电器闭合容器上作为硬拒绝规则，要求使用 `open`。

### 2.2 AppWorld 真实模拟器实测
- 直接从实时 AppWorld 环境 `apis.api_docs.show_app_descriptions()` 核定的**全部 11 个官方应用**：
  `amazon`, `api_docs`, `file_system`, `gmail`, `phone`, `simple_note`, `splitwise`, `spotify`, `supervisor`, `todoist`, `venmo`。
- 官方环境中**不存在** `calendar`、`bank`、`slack`、`paypal` 等外部虚构应用。

---

## 3. 30 道冻结复杂任务（`CT01–CT30`）逐题环境可达性与标注一致性审计

| 任务区间 / ID | 领域 | 对应官方环境能力 | 审计结论 | 处理方式（不改冻结 JSON） |
|---|---|---|---|---|
| `CT01` (`grow-fruit`) | `scienceworld` | 官方 `grow-fruit` 任务；参考标注 `E5: open bee hive` 与实测完全一致 | **GROUNDED (PASS)** | 计入主评测集（Grounded-27） |
| `CT02` (`test-conductivity`) | `scienceworld` | 官方 `test-conductivity-of-unknown-substances` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT03` (`use-thermometer`) | `scienceworld` | 官方 `use-thermometer` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT04` (`boil`) | `scienceworld` | 官方 `boil` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT05` (`mix-paint`) | `scienceworld` | 官方 `mix-paint` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT06` (`lifespan`) | `scienceworld` | 官方 `lifespan-(longest-lived-then-shortest-lived)` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT07`（多约束容器筛选） | `scienceworld` | 源自科研负责人复核例句的合成多约束物理规划任务（非 SW 30 类内置任务，但动作语义在 SW 物理模型内自洽无冲突） | **SYNTHETIC_VALID** | 保留在 Grounded-27 并单列说明 |
| `CT08` (`melt`) | `scienceworld` | 官方 `melt` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| `CT09` (`find-animal`) | `scienceworld` | 官方 `find-animal` 任务 | **GROUNDED (PASS)** | 计入主评测集 |
| **`CT10`（pH 试纸）** | `scienceworld` | **冲突**：ScienceWorld 官方 30 类任务中不存在 `litmus paper` / `acid box` / `base box` 任务 | **ENV_CONFLICT（暂停）** | **记录并暂停，不改冻结标签**；主口径使用 Grounded-27，同时透明报告 Full-30 |
| `CT11–CT18`（8 道 AW 任务） | `appworld` | 涉及 `phone`, `venmo`, `spotify`, `file_system`, `gmail`, `amazon`, `splitwise`（均属官方 11 应用） | **GROUNDED (PASS)** | 计入主评测集 |
| **`CT19`（日历会议）** | `appworld` | **冲突**：参考标注要求访问并删除 `calendar` 应用中的会议（`calendar_token`），而 AppWorld 官方无 `calendar` 应用 | **ENV_CONFLICT（暂停）** | **记录并暂停，不改冻结标签**；并在 Full-30 中实测验证 Gate T7 能主动拦截虚构 `calendar` 应用！ |
| **`CT20`（银行订阅审计）** | `appworld` | **冲突**：参考标注要求查询 `bank` 交易（`bank_token`），而 AppWorld 官方无 `bank` 应用 | **ENV_CONFLICT（暂停）** | **记录并暂停，不改冻结标签**；并在 Full-30 中实测验证 Gate T7 能主动拦截虚构 `bank` 应用！ |
| `CT21–CT30`（10 道通用任务） | `general` | 通用软件工程、数据管道与自演化研究编排任务，无特定模拟器冲突，DAG/IO/分支自洽 | **GROUNDED (PASS)** | 计入主评测集 |

### 预检汇总
- **有效可执行/无环境冲突主集（Grounded-27）**：`27/30` 题（8 道官方 SW + 1 道无冲突 SW 合成结构题 `CT07` + 8 道官方 AW + 10 道 General）。
- **已登记并暂停的环境事实冲突题（Paused-3）**：`CT10`, `CT19`, `CT20`（冻结 JSON 保持零修改；实验报告中严格分别给出 **Grounded-27** 与 **Full-30** 双口径结果，并检验 Gate T7 对 `CT19`/`CT20` 不存在应用的确定性拦截效果）。
