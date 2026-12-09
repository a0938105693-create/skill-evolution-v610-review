# 事件粒度规范、三指标体系与独立盲测标注规范（03_granularity_spec_and_annotation_guideline）

## 1. 三类事件显式分类规范（`v700_clean/core/event_granularity.py`）

1. **`atomic_operation`（原子操作事件）**：对应环境中的单一可执行动作、单一资源集合查询或不可再分的原子状态改变（如 AppWorld 中分别 `list` 歌曲库、专辑库、播放列表；ScienceWorld 中分别 `pick_up` 种子、`plant` 种子、`water` 花盆、`open` 蜂巢）。
2. **`logical_composite`（逻辑复合事件）**：内部包含 ≥2 个必要独立子操作的高层聚合节点。**强制规则**：除非具备明确的 `env_atomic_justification`（证明环境原生提供单步原子 API 完成整个复合操作），否则 Gate T10 强制拒绝并要求展开为显式 `atomic_operation` 事件与 I/O 依赖！
3. **`verification`（验收/终局事件）**：执行后置状态检验、断言、ScienceWorld 终局 `focus_on` 或 AppWorld 终局 `complete_task()`。

## 2. 九要素事件粒度契约（`EventGranularitySpec`）

每个编译出的事件强制生成并核验 9 项字段：
1. `action_boundary`（明确作用边界：`pre -> pred(obj) -> post`）
2. `core_predicate`（规范核心谓词）
3. `participating_entities`（参与实体列表：受事、目标地、工具）
4. `inputs`（显式输入契约）
5. `outputs`（显式输出产物）
6. `precondition`（前置条件）
7. `postcondition`（后置条件）
8. `observable_acceptance`（可观察验收条件）
9. `contains_multiple_required_ops`（是否含多个必要操作，辅以 `env_atomic_justification`）

## 3. 三项独立质量指标（不以事件数量论质量！）

- **`AtomicOperationCoverage`**（必要原子操作覆盖率，目标 **100%**）：独立必要原子操作被正确覆盖的比例；
- **`UnexpandedRequiredCompositeCount`**（必要复合操作未展开数量，目标 **0**）：未提供原生原子证明的 `logical_composite` 数量 + 被粗粒度 `export/process` 吞并的多数据源检索数；
- **`UnsupportedExtraEventCount`**（无依据额外必要事件数量，目标 **0**）：指令与合法环境前置均无依据的副作用/破坏性操作数量（如在导出备份任务中捏造 `deactivate spotify`）。

## 4. 重点案例复盘：AppWorld `6104387_2`（E5 vs E6）

| 对比维度 | E5（无 Gate T10） | E6（启用 R2-2 Gate T10） |
| :--- | :--- | :--- |
| 最终编译状态 | `PLAN_VERIFIED` | `PLAN_VERIFIED` |
| 事件列表 | `['E1:list(songs)', 'E2:list(albums)', 'E3:list(playlists)', 'E4:configure(spotify_library.csv)', 'E5:export(spotify_library.csv)', 'E6:deactivate(spotify)']` | `['E1:list(songs)', 'E2:list(albums)', 'E3:list(playlists)', 'E4:configure(spotify_library.csv)', 'E5:export(spotify_library.csv)']` |
| `AtomicOperationCoverage` | — | **`100.0%`** (`4/4`) |
| `UnexpandedRequiredCompositeCount` | — | **`0`** |
| `UnsupportedExtraEventCount` | — | **`0`** |
| 是否包含无依据 `deactivate spotify` | `YES` | `NO` |

## 5. 独立盲测集构建与冻结标注规范

- **盲测文件与冻结哈希**（冻结时刻 `2026-12-09T15:48:58.966653+00:00`，严格早于代码冻结 `2026-12-09T16:01:42Z` 与所有盲测推理）：
  - `blind_events_100.json`：`100` 例未见复杂事件（`B001–B100`），SHA-256 `fd49263114ffada3ec506b9aa2b145bb1ecc45a7c0189bb16ca61a7da8dcc911`
  - `blind_tasks_20.json`：`20` 道未见复杂长程任务（`BT01–BT20`，含 `19` 道环境可达任务、`BT15` 合法零边并行 DAG 与 `BT20` AppWorld 不支持应用 `Slack` 探针），SHA-256 `da79cf4f2b7bafc67527fe7fe4d23d7495c8598b850d315ff0e9cd4b246cfdf8`
- **0 重叠隔离审计**：与历史全部 `296` 条样本（Phase 1 66 黄金案例 + Phase 1F 200 独立事件 + Phase 1F 30 复杂任务）逐字归一化比对，重叠数 = **`0/296`**。
- **独立原子操作标注**：每道盲测任务均带有独立人工标注的 `required_atomic_operations`（明确 `op_id`、`predicate`、`object`、`event_class`、`critical`），并与 `required_events`、`dependencies`、`parallel_groups`、`conditional_branches`、`final_acceptance_criteria` 一并冻结，评测期间严禁修改标签或基于盲测错误调参。
