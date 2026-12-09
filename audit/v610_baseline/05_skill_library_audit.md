# 05. 真实持久化技能库全量审计报告（Skill Library Audit）

> **审计对象**：全部 6 份持久化真实技能库（`pilot10_{sw,aw}_{v525,v600,v610}/skill_library.json`），共 **51 条正式入库技能**（`L0 = 39`、`L1 = 12`、`L2 = 0`、`Composite = 0`）。
> **审计方法**：确定性脚本全量扫描（`steps/3393/output.txt`）+ v610 全部关键技能逐字原文渲染审查（`steps/3404/output.txt`）。

---

## 1. 六份真实技能库量化审计总览

| 技能库目录 | 总技能数 | L0 / L1 / L2 / 复合 | 静态对齐错误 (`ALIGN_ERR`) | 信息流告警/自环 (`INFOFLOW_WARN`) | 房间/容器硬编码 (`HARDCODED_ROOM`) | 邮箱/凭据/终局泄漏 (`EMAIL/COMPLETE`) | 无回归覆盖旧 L0 次数 (`superseded`) | 有明确缺陷技能占比 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `pilot10_sw_v525` | 14 | 10 / 4 / 0 / 0 | 1 (`L1_7407d1`) | 0 | 5 | 0 | 1 (`ea665b->c7a579`) | **6 / 14 (42.9%)** |
| `pilot10_aw_v525` | 5 | 5 / 0 / 0 / 0 | 0 | 0 | 0 | 2 (`2777e8`, `cefca0`) | 0 | **2 / 5 (40.0%)** |
| `pilot10_sw_v600` | 12 | 9 / 3 / 0 / 0 | 0 | 0 | 4 | 0 | 0 | **4 / 12 (33.3%)** |
| `pilot10_aw_v600` | 5 | 4 / 1 / 0 / 0 | 0 | 1 (`L0_535800` 含自环) | 0 | 0（但 3 条含假槽位/硬编码） | 0 | **4 / 5 (80.0%)** |
| `pilot10_sw_v610` | 11 | 8 / 3 / 0 / 0 | 0 | 0 | 5 | 0（另 1 条语义错乱 L1） | 1 (`24f9c4->729c57`) | **6 / 11 (54.5%)** |
| `pilot10_aw_v610` | 4 | 3 / 1 / 0 / 0 | 0 | 1 (`L0_535800` 含自环) | 0 | 0（4/4 条均有代码/槽位缺陷） | 0 | **4 / 4 (100.0%)** |
| **六库合计** | **51（注1）** | **39 / 12 / 0 / 0** | **1** | **2** | **14** | **2** | **2** | **26 / 51 (51.0%)** |

> **注 1**：经精确计数：`14 + 5 + 12 + 5 + 11 + 4 = 51` 条持久化技能（其中 `L0 = 39`, `L1 = 12`, `L2 = 0`, `Composite = 0`；全部均被标为 `replay_verified = True` 正式入库，**超过一半 [26/51 = 51.0%] 存在明确结构、硬编码或语义污染缺陷**；当前最新基线 `v610` 两库合计 `15` 条正式技能中 **10/15 (66.7%)** 存在直接可复现缺陷！）。

---

## 2. 六大典型正式入库技能逐字原文缺陷取证（`VERIFIED`）

### 证据 Exhibit A：`SW v610` — `L1_plant-object-in-container_8252c3`（**异类强行合流 + 失败任务污染正式库**）
- **来源**：`pilot10_sw_v610/skill_library.json`（`steps/3404/output.txt [L7-L24]`）
- **原文渲染摘录**：
  ```text
  Scope: move_object_to_container(
      destination_container:Object∈any container entity (e.g., flower pot, red box, orange box)[flower pot 1,red box],
      source_entity:Object∈any seed entity (e.g., banana seed, apple seed)[animal,banana seed]
  )
  S1 [ACTION] pick up $var.source_entity -> writes: inventory_item -> S2
  S5 [ACTION] teleport to room containing $var.destination_container -> writes: agent_location -> S3
  ```
- **实锤缺陷（4 项）**：
  1. `source_entity` 声明作用域为 **`any seed entity (e.g., banana seed, apple seed)`**，但其 `verified_values` 居然是 **`['animal', 'banana seed']`**——把活体动物当成种子！
  2. 其母体之一 `L0_plant-banana-seeds-in-pots_73a46c` 来自**整题失败（score=23.0）的 `grow-fruit-53`**，因缺失 `PROVISIONAL` 候选区隔离（`LC-01`）直接流入正式库并触发抽象；
  3. 仅验证了 2 个对角组合 `(banana seed, flower pot 1)` 与 `(animal, red box)` 就同时将两个槽位提升为 `range`（违反 `M1-13` 禁止单步多维放宽）；
  4. `05_skill_reviewer.md` 与 `check_granularity_alignment` 全部放行。

---

### 证据 Exhibit B：`AW v610` — `L0_follow-qualified-artists_535800`（**无限自环 + 未声明变量 + 重做前两阶段 + 硬编码常量**）
- **来源**：`pilot10_aw_v610/skill_library.json`（`steps/3404/output.txt [L97-L116]`）
- **原文渲染摘录**：
  ```text
  Scope: follow_artist(target_artists:List[Object]=qualified_artists)
  Precondition (I): The variable 'qualified_artists' must contain the list of artists to follow.
  S1 [ACTION] Fetch all artist pages from Spotify search (query='') and combine them into a single list. -> writes: all_artists -> S2
  S2 [ACTION] Filter `all_artists` to keep only those where `genre` equals 'classical' and `follower_count` is >= 22, storing the result in `$var.target_artists`. -> writes: qualified_artists -> S3
  S4 [LOOP] Iterate through each artist in `$var.target_artists`... [body->S5, done->S6]
  S5 [ACTION] Execute the follow action for the current artist in the loop. -> writes: followed_artists -> S5
  ```
- **实锤缺陷（5 项）**：
  1. **无限死循环**：`S5` 的 `next` 指向 **`S5` 自身**（而非回到 `S4`），`validate_skill_infoflow` 未检测无出口 SCC 直接放行（`M1-05`）；
  2. **未声明变量读**：静态检查已报 `warnings=['undeclared_read:S5:current_artist_id']`，但调用方全部忽略 `warnings`；
  3. **假具体槽位值**：`target_artists=qualified_artists` 是运行时变量名而非任务静态常量（来自 `T06` 放行 `plan.verified_chaining=False` 的计划，`M1-08`）；
  4. **接口违约 + 重做上游**：`Precondition (I)` 宣称 `qualified_artists` 已就绪，但 `S1-S2` 从头重抓全部 Spotify 分页并**硬编码 `'classical'` 与 `>= 22`**（因为原成功轨迹 `T06` Stage 0/1 没把结果存变量，Stage 2 触发 `NameError` 后被迫重抓重筛）；
  5. **跨阶段 Gotcha 污染**：第 4 条 gotcha 来自 Stage 0 的“不要提前加 `min_follower_count`”，被 `distiller.py:L352` 盲目灌入 Stage 2。

---

### 证据 Exhibit C：`AW v610` — `L0_retrieve-spotify-artists_999efa`（**正则破坏语法 `${$var.}` + 死循环重置 `page_index=0`**）
- **来源**：`pilot10_aw_v610/skill_library.json`（`steps/3404/output.txt [L64-L77]`）
- **原文渲染摘录**：
  ```text
  S1 [ACTION] Execute `apis.${$var.spotify_app}.search_artists(query="", page_index=0, page_limit=20)` ... -> writes: current_page_results -> S2
  S2 [LOOP] Iterate by incrementing `page_index` and re-executing the search action until the response is an empty list `[]`. ... [body->S1, done->S3]
  ```
- **实锤缺陷（2 项）**：
  1. `_auto_parameterize_slots` 正则替换把原本的 `${spotify}` 破坏为非法语法 **`apis.${$var.spotify_app}.search_artists`**（`M1-06`）；
  2. `S2 [LOOP]` 的 `body` 跳回 **`S1`**，而 `S1` 写死了 **`page_index=0`**，按该控制流图执行会无限拉取第 0 页。

---

### 证据 Exhibit D：`SW v610` — `L0_focus-on-thermometer_729c57` 与 `L1_focus-on-object-in-range_08ef8e`（**无回归覆盖旧 L0 + 硬编码出发房间与目标房间**）
- **来源**：`pilot10_sw_v610/skill_library.json`（`steps/3404/output.txt [L26-L62]`）
- **原文渲染摘录**：
  ```text
  L0_focus-on-thermometer_729c57:
    Precondition (I): Agent is in the bedroom.
    S1 [ACTION] Teleport to a room where $var.target_entity is known to exist (e.g., kitchen). -> writes: current_room -> S2
    ver=['scienceworld-task-10-use-thermometer-45', 'scienceworld-task-10-use-thermometer-141']

  L1_focus-on-object-in-range_08ef8e:
    Scope: focus_on_object(target_entity:Object∈any interactable entity in the environment[living thing,thermometer])
    S1 [ACTION] Teleport to a room where $var.target_entity is known to exist (e.g., kitchen for thermometer, outside/greenhouse for living things).
  ```
- **实锤缺陷（4 项）**：
  1. `L0_729c57` 通过 `pipeline.py:L185` **直接物理删除了旧版 `L0_focus-on-thermometer_24f9c4`**，且对其历史任务 `use-thermometer-45` 执行了 **0 次回归回放**，却将 `use-thermometer-45` 写入了自身的 `verified_task_ids`（`LC-02`, `LC-03`）；
  2. `Precondition (I)` 硬编码单题初始状态 **`Agent is in the bedroom.`**，与 `use-thermometer-45` 或通用场景不符；
  3. `L1_08ef8e` 在仅验证了 `['living thing', 'thermometer']` 两个值后宣称覆盖 **`any interactable entity in the environment`**，却在 `S1` 中硬编码具体房间和实例名 **`(e.g., kitchen for thermometer, outside/greenhouse for living things)`**，绕过了 `check_granularity_alignment`（因 `M1-04` 不查 `range` 槽位 `verified_values` 硬编码）；
  4. `L1_08ef8e` 的 `S3 [no->S1]` 构成无已访问房间记忆的盲跳循环。

---

### 证据 Exhibit E：`AW v610` — `L1_filter-artists-by-min-followers-range_6c2357`（**仅 2 个相邻整数验证 + 假槽位 + 违背前置条件重抓全页**）
- **来源**：`pilot10_aw_v610/skill_library.json`（`steps/3404/output.txt [L118-L135]`）
- **原文渲染摘录**：
  ```text
  Scope: filter_artists(artist_list:List[Object]=artist_list, min_followers:Integer∈The minimum number of followers required to qualify an artist[22,23])
  Precondition (I): The variable 'artist_list' must contain the list of all artists.
  S1 [ACTION] Fetch the first page of artists and store in $var.artist_list. -> writes: artist_list -> S2
  ```
- **实锤缺陷（3 项）**：
  1. 声称覆盖任意最小粉丝数范围，但仅在两个几乎相同的相邻整数 **`[22, 23]`** 上验证（来自同模板两变体 `07b42fd_1` 与 `07b42fd_2`，0 负向探针、0 边界值如 `0` / 超大阈值空集验证）；
  2. 携带非法的具体常量槽位 `artist_list:List[Object]=artist_list`（运行时变量名当静态参数）；
  3. 声明 `Precondition (I)` 为 `artist_list` 已含全部艺术家，但 `S1-S3` 仍从头抓全部分页（Stage 0 与 Stage 1 职责完全耦合）。

---

### 证据 Exhibit F：`SW v525` — `L1_locate-and-focus-entity-in-room_7407d1`（**占位符污染实库 + 冻结测试 9/10 误命中元凶**）
- **来源**：`pilot10_sw_v525/skill_library.json`（`steps/3393/output.txt [L12-L15]`）
- **实锤缺陷**：`verified_values` 直接包含占位符 **`['found_living_entity', 'metal pot']`** 与 **`['any_room', 'kitchen']`**，用 v610 自身的 `check_granularity_alignment` 扫描即触发 **4 条 `ALIGN_ERR`**；然而在 `frozen_pass1_sw_v525` 中，正是该缺陷 L1 命中了 **9/10** 道测试题，直接拖垮 `use-thermometer-405`（raw 82.0 -> ours 0.0, 3 步负分终止）与 `find-plant-225`（raw 25.0 -> ours 0.0）。

---

## 3. 技能库核心结构性问题汇总

1. **零复合技能 & 零 L2 技能**：6 个库共 51 条技能，全部是单阶段 `L0/L1`，方法一的 `L1 -> L2` 递进轨道与流程级复合技能轨道（`M1-B`）在产出物层面为 **0%**。
2. **正式库信噪比极低**：`v610` 当前两库共 15 条正式技能中，**10/15 (66.7%)** 携带未处理硬编码、死循环、假槽位、语法损坏或跨类语义错乱，直接解释了为什么“检索命中率高达 9/10 反而拖累泛化成功率”。
3. **验证凭证伪造链**：`LC-01`（失败题 L0 入正式库）+ `LC-03`（覆盖旧 L0 直接继承其 `verified_task_ids` 而不回放）+ `M1-02`（同类型无条件 `SUBSUMES`）共同导致技能库声称的“已验证范围”与真实可执行能力彻底脱钩。
