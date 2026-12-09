# 两阶段 I/O 依赖回写闭环算法规格与实证（02_two_stage_io_backprop_algorithm）

## 1. 问题根源（R2-1）

在 Phase 2A-R 中，Stage 1 先生成骨架事件与初始 DAG 并锁定，Stage 2 再分批补全每个事件的 `inputs` / `outputs` 与前后置契约。由于模型在 Stage 1 尚未显式命名每个数据产物，容易漏写数据流依赖边（典型案例：实时 `grow-fruit-53` 漏写 `E1->E2` 与 `E2->E4`），导致 Stage 2 补齐 I/O 后被 Gate T5 阻断，而系统无法基于已证实的数据契约安全回写依赖边。

## 2. 九步确定性闭环算法（实现位于 `v700_clean/core/two_stage_compiler.py`）

严格遵循科研负责人 9 步规范，**零额外 LLM 消耗、零无据加边、零误串行化独立并行事件**：

1. **Stage 1 初始骨架与 DAG 生成**：生成事件骨架、初始 `dependencies`、`parallel_groups` 与 `conditional_branches`。
2. **Stage 2 拓扑分批补全 I/O 契约**：按 Kahn 拓扑序以 `batch_size=4` 补全全部事件的 `inputs`、`outputs`、十要素角色、前后置条件与可观察验收条件。
3. **确定性生产者-消费者核验（`derive_verified_io_backprop_edges`）**：
   - 过滤所有泛环境初始词（`env`, `start_room`, `kitchen`, `supervisor_account` 等 `_GENERIC_ENV_INITIAL_TOKENS`）；
   - 仅当某个产物 `a` **唯一**由事件 `E_u` 产出（多生产者歧义产物绝不自动推断！）且被 `E_v` (`u != v`) 显式消费、当前 DAG 中尚无 `E_u ~> E_v` 传递路径时，才判定 `(E_u, E_v, a)` 为确凿缺失数据依赖边。
4. **结构化反例生成**：为每条缺失依赖边产出标准 `ValidationCounterexample(gate_id="T5_io_contracts_complete", evidence="E_u.outputs -> a -> E_v.inputs")`。
5. **证据驱动试探回写（`apply_verified_io_edge_backpropagation`）**：仅基于第 3 步已证实 I/O 证据逐条提出新边，严禁对无共享 I/O 的独立事件加边。
6. **Kahn 无环硬检验**：每采纳一条新边前运行 `_kahn_topo_and_cycle_check(event_ids, trial_edges)`；若 `cycle_nodes` 非空，立即拒绝该边并将计划置为 `PLAN_UNVERIFIED`（`T2_dag_acyclic=False`），严格保证 0 非法循环。
7. **并行组与条件分支重验**：仅当某并行组内两事件因新采纳的真实数据依赖不再相互独立时，贪心保留最大互无传递依赖的独立子集并记录 `adjusted_parallel_groups`，绝不错误串行化真正独立的并行事件。
8. **受影响事件契约复核**：对所有新增边两端涉及的 `affected_events` 复检 `inputs / outputs / precondition / postcondition / intermediate_state` 完整性。
9. **全量门禁终审**：在回写后的完整计划上重新执行 T1–T10 全量硬门禁，全部通过才放行 `PLAN_VERIFIED`；且将更新后的 `dependencies` / `parallel_groups` 同步写回 Stage 1 视图并固化 `io_backprop_trace`。

## 3. 真实实证结果（冻结集 + 盲测集 + 实时 `grow-fruit-53`）

### 3.1 重点实时任务 `scienceworld-grow-fruit-53` 前后对比

| 指标 | E4（无回写基线） | E5（+ R2-1 确定性 I/O 回写） | E6（+ R2-1 回写 + R2-2 粒度门禁） |
| :--- | :---: | :---: | :---: |
| 初始合并状态 | `PLAN_UNVERIFIED` | `PLAN_UNVERIFIED` | `PLAN_UNVERIFIED` |
| 最终编译状态 | **`PLAN_UNVERIFIED`** | **`PLAN_VERIFIED`** | **`PLAN_VERIFIED`** |
| LLM 修订轮数 | `3` | `1` | `1` |
| 回写触发 / 采纳边数 | N/A | `True` / `4` | `True` / `1` |
| 采纳回写边明细 | — | `['E1->E2:banana_seed', 'E1->E3:banana_seed', 'E2->E5:banana_plant_1', 'E3->E6:banana_plant_2']` | `['E2->E6:seed_jar_with_banana_seed']` |
| 拒绝致环边数 | — | `0` | `0` |

### 3.2 批量基准回写统计（E5）

- **冻结 30 题（Grounded-27）**：触发回写任务数 `2`（`['CT07', 'CT29']`），累计安全采纳已证实 I/O 边 `2` 条，直接挽救转 `PLAN_VERIFIED` 任务 `['CT07']`，非法循环 `0`。
- **独立盲测 20 题（Grounded-19）**：触发回写任务数 `3`（`['BT09', 'BT11', 'BT12']`），累计安全采纳已证实 I/O 边 `4` 条，直接挽救转 `PLAN_VERIFIED` 任务 `['BT09', 'BT11', 'BT12']`，非法循环 `0`；且纯并行零依赖边任务 `BT15` 保持 0 误串行化！
