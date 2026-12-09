# Phase 2A-R 交付物 6：真实双环境三态分离复测报告（5 SW + 5 AW）

> **三态分离硬承诺（§七）**：严格区分 `PLAN_VERIFIED`（结构门禁通过）、`ENVIRONMENT_GROUNDED`（环境动作/应用/API 实测核验）与 `TASK_EXECUTION_SUCCESS`（端到端执行至环境原生终止条件）。本阶段**不将计划通过或 API 文档存在冒充为端到端任务执行成功**（`task_execution_success = 0/10`，明确标注 `NOT_EXECUTED_PLAN_ONLY` / `BLOCKED_UNVERIFIED`）。

---

## 1. 5 道真实 ScienceWorld 任务（`PLAN_VERIFIED: 4/5` | `ENVIRONMENT_GROUNDED: 5/5` | `TASK_EXECUTION_SUCCESS: 0/5 [未执行]`）

| 任务 ID | 计划状态 (`PlanStatus`) | 环境核验 (`EnvGrounding`) | 执行状态 (`ExecutionStatus`) | 端到端成功 | 事件/边 | 两阶段修订 |
|---|---|---|---|---|---:|---|
| `scienceworld-grow-fruit-53` | `PLAN_UNVERIFIED` | `ENVIRONMENT_GROUNDED` | `BLOCKED_UNVERIFIED` | `False` | 5 / 2 | s1=1, s2=2 |
| `scienceworld-test-conductivity-of-unknown-substances-262` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 5 / 4 | s1=1, s2=0 |
| `scienceworld-use-thermometer-141` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 7 / 6 | s1=0, s2=0 |
| `scienceworld-find-animal-0` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 2 / 1 | s1=0, s2=0 |
| `scienceworld-lifespan-longest-lived-then-shortest-lived-52` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 4 / 2 | s1=0, s2=0 |

### 重点回归任务核查（ScienceWorld）
1. **`grow-fruit-53`**：
   - 蜂巢实时实测：`activate bee hive` 报错 (`The bee hive is not something that can be activated.`)，`open bee hive` 成功 (`The bee hive is now open.`, 释放蜜蜂=`True`)，Gate T7 阻断对抗 `activate` 计划 (`True`)，两阶段计划正确产出 `E3: open bee hive`（`contains_illegal_activate_hive = False`）；
   - **诚实记录的阻塞点**：Stage 1 在 `grow-fruit-53` 仅输出 2 条依赖边（漏掉 `E1->E2` 与 `E2->E4`），Stage 2 填完真实 I/O 契约后，**Bug R1 保留的数据依赖硬门禁 `T5` 当场捕获缺失边并将其阻断为 `PLAN_UNVERIFIED`（`BLOCKED_UNVERIFIED`）**，证明缺边漏连计划绝不会被放行。
2. **`use-thermometer-141`（较 Phase 2A 修复成功！）**：
   - 两阶段编译 0 修订即达 **`PLAN_VERIFIED`** + **`ENVIRONMENT_GROUNDED`**，完整生成 7 事件 6 边，**显式包含 `E5: measure unknown substance B`**（彻底解决 Phase 2A 漏掉 `measure` 的问题）。

---

## 2. 5 道真实 AppWorld 任务（`PLAN_VERIFIED: 5/5` | `ENVIRONMENT_GROUNDED: 5/5` | `TASK_EXECUTION_SUCCESS: 0/5 [未执行]`）

| 任务 ID | 计划状态 (`PlanStatus`) | 环境核验 (`EnvGrounding`) | 执行状态 (`ExecutionStatus`) | 端到端成功 | 事件/边 | 实时 `api_docs` 接口计数 |
|---|---|---|---|---|---:|---|
| `302c169_3` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 2 / 0 | `{'phone': 30}` |
| `60d0b5b_1` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 2 / 1 | `{'venmo': 54}` |
| `07b42fd_1` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 3 / 2 | `{'spotify': 91, 'supervisor': 6}` |
| `6104387_2` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 3 / 2 | `{'file_system': 26, 'spotify': 91, 'supervisor': 6}` |
| `e3d6c94_3` | `PLAN_VERIFIED` | `ENVIRONMENT_GROUNDED` | `NOT_EXECUTED_PLAN_ONLY` | `False` | 2 / 1 | `{'spotify': 91, 'supervisor': 6}` |

### 重点回归任务核查（AppWorld）
1. **`302c169_3`（较 Phase 2A 修复成功！）**：`E1 shift go-to-sleep phone alarm`, `E2 disable rest of phone alarms`（`dep=0`，**Bug R1 合法零边 DAG 在真实任务上直接生效**），`PLAN_VERIFIED` + `ENVIRONMENT_GROUNDED` (`phone`: 30 APIs)。
2. **`6104387_2`（消除截断，但诚实暴露粗粒度问题！）**：两阶段编译彻底消除了 Phase 2A 的超长 JSON 截断（从 `ev=0` 变为 `PLAN_VERIFIED` + `ENVIRONMENT_GROUNDED`，`file_system`: 26 APIs, `spotify`: 91 APIs, `supervisor`: 6 APIs）；**但须诚实指出**：9B 将拉取歌曲/专辑/歌单压缩为 `E1 export` + `E2 format` + `E3 deactivate spotify`（共 3 事件且混入多余 `deactivate`），说明两阶段虽根治截断，但 9B 在极长 AppWorld 指令上的子步骤粒度控制仍有提升空间。
