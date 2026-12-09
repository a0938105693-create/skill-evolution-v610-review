# 论文一多智能体分工约束与零遗忘自演化升级蓝图（S2-V5）

- **文档版本**：S2-V5 架构蓝图 v1.0（2026-11-23）
- **责任角色**：`@method-designer`（纯架构设计与协议规格，不修改现行代码、不中断当前 `task-5618` S2-V4 运行）
- **实证依据（仅限官方 `train` 演化日志与代码审查，零接触任何 `dev/test` 逐题）**：
  1. 协调者日志诊断与专项设计指令：看板 `#348`、`#350`
  2. 现行内核源码：[m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py)、[m2_debugger.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m2_debugger.py)、[constrained_executor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/constrained_executor.py)、[prompts_core.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/prompts_core.py)、[m3_m4_router.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m3_m4_router.py)、[factual_guard.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/factual_guard.py)
  3. S2-V3 训练演化原始日志：[pre_freeze_full_replay_s2_v3.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_s2_v3/pre_freeze_full_replay_s2_v3.jsonl)、[train_step_log.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_s2_v3/train_step_log.jsonl)、[m2_train_diagnostics.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_s2_v3/m2_train_diagnostics.jsonl)
  4. 合规与方法基线：[四大核心方法高性能机理与实施总纲_20261120.md](file:///home/jph/W1/四大核心方法高性能机理与实施总纲_20261120.md)、[方法捋顺_例子推演与细节补全_20261121.md](file:///home/jph/W1/方法捋顺_例子推演与细节补全_20261121.md)、[constraint_prompt.md](file:///home/jph/.gemini/antigravity/brain/1ec77ade-4a67-40eb-ad38-dba5b985a041/constraint_prompt.md)

---

## 1. 实证根因总透视：为何 S2-V3/V4 出现 25% 遗忘与归因漂移（100% 程序架构硬伤）

逐行比对现行 `unified_core/` 代码与 `S2-V3 / S2-V4` 训练日志后，压制单次 `pass@1` 冲破 `95%+` 的根源绝非方法论问题，而是 **6 处高度确凿的工程实现与单智能体过载硬伤**：

| 编号 | 实证日志与代码精确位置 | 暴露的工程硬伤 | 造成的连锁后果 | S2-V5 根治机制 |
| :---: | :--- | :--- | :--- | :--- |
| **D1** | [m1_evolver.py L803–804, L924, L947](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py#L803-L804)；`train_step_log.jsonl` `epoch 9, 18`；`#350` S2-V4 第 4 题 | **未验独立 `pass@1` 即入库**：靠 `m2_repair_hints` 修复通关（`pass_at_1=False`）的任务，直接加入 `passed_history_ids` 与新建 `L0` 的 `replay_set` 并写入主库，从未检验“去掉 M2 提示、仅靠新技能自己单次 `pass@1` 能否独立复现” | ① 冻结前回放直接挂掉造成“假性遗忘”；② `#350` 印证的**“回放连坐”**：半成品历史题拖垮后续所有 `L0→L1` 合并（拉成 `66.67%` 反复回滚），全库长不出 `L1/L2` | **门禁一**：事务化沙盒暂存 + 去 M2 提示独立 `pass@1` 复现门禁 + 轨迹 Diff 靶向精炼（§2.1） |
| **D2** | [m1_evolver.py L205, L943, L947](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py#L205)；`train_step_log.jsonl` `epoch 5, 6, 8, 11`；[m3_m4_router.py L223–225](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m3_m4_router.py#L223-L225) | **局部回放盲区与跨边界误抢占**：回放门禁只测新技能自己的 `replay_set`，`fill_L0` / `dedup_merged` 直接跳过门禁；且 `L0` 技能未封死跨实体抢占（`epoch 5/6/8/11` 误激活无关 `L0`） | 原本 `lib=11` 能过的 `epoch 6`，后期被新技能跨边界误抢带偏，产生**真实遗忘** | **门禁二**：零抽样**全局路由变动影响域回放门禁** $\mathcal{A}(s_{\text{new}})$ + 负边界排斥收紧 + `L0` 严格精确匹配约束（§2.2） |
| **D3** | [m1_evolver.py L229–248, L332–366](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py#L332-L366)；`replay_gate_split_accepted = 0` | **单次巨型 JSON 超载致拆分瘫痪**：要求 9B 在单次 `max_tokens=900` 调用里同时吐出两个完整嵌套技能节点（`primary_skill` + `split_off_skill`），必然截断或缺键静默走 `abort_update` | 边界冲突永远拆不开，只能反复回滚或带病凑合 | **两步轻量正交拆分协议**（先决策分区方案，再分两次独立构建子技能体）（§2.2.3） |
| **D4** | [m1_evolver.py L444–471](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py#L444-L471)；[prompts_core.py L153–165](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/prompts_core.py#L153-L165)；`#350` 实跑 | **局部子技能的对抗探测空筛**：拿“单步局部子技能范围”直接比对“整任务描述”，9B 频判整任务越界输出 `selected_tasks=[]`，进而触发 `SCOPE_CALIBRATION` 过度收缩；同时单题小窗口（L954）限制抽象吞吐 | `L1/L2` 技能在探测环节被误杀，45 节点里仅剩 1 个 `L1` | **双阶段“探索+整理”架构**：专职 `Skill Consolidator` + `Boundary Explorer`（区分整任务/子阶段命中 + 正/负双轨探测）（§2.3） |
| **D5** | [m2_debugger.py L117, L228–282](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m2_debugger.py#L228-L282)；`m2_train_diagnostics.jsonl` 第 1、2、4、5、8、9、10 条 | **对探索覆盖缺口强行机械断头切片 + 忽略 `prior_traces`**：宏观寻物段全未达成时，二分递归一路切到 `[Step 1, Step 2]` 砍光 `Step 3–45` 全部已观测事实，且未传前序尝试轨迹 | 9B 失去全局事实锚点，Attempt 2 编造与 Attempt 1 观测矛盾的幻觉 `missing_delta`，反复下发重复搜寻计划，3 次全败 | **M2 四角色分工约束流水线**：程序客观事实提取器 + A/B 失败分流裁判 + 双分支逆向归因员 + 独立约束审核员（§3） |
| **D6** | [constrained_executor.py L100, L282–326](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/constrained_executor.py#L282-L326) | **推理期增益归因需绝对洁净**：须确保单次 `pass@1` 提升明确来自“零遗忘高完备技能库与纯通用技能契约”，绝不引入仅对我方开放的推理期非对称外挂 | 避免顶会审稿质疑性能来自额外 Critic 而非 M1+M2 技能自演化 | **严守演化期 vs 推理期公平性边界**：把多智能体分工约束收束于演化期与技能契约本体，推理底座 100% 与 5 基线对称（§4） |

**S2-V5 升级验收硬目标**：
1. 出厂全量回归审计（`verified_passed_history ∪ union(replay_set)`）：**`100.00%` 通过、`forgetting_rate == 0.00%`**；
2. 抽象完备度：全任务族自然演化出经正/负边界探测与 100% 回放认证的 `L1/L2` 共享子函数，`replay_gate_split_accepted > 0`；
3. M2 质量：跨尝试幻觉矛盾率 **`0%`**，B 类错误零 `[1, 2]` 断头切片，探索期 1–2 次 rollout 修复率大幅跃升；
4. 性能目标：在 100% 领域无关、零环境词、与 5 基线公平对称条件下，驱动 `dev_tune` 与 `dev_leave_one_out` 单次 `pass@1` 向 **`95%+`** 突破。

---

## 2. M1 零遗忘“探索 + 整理”硬闭环架构（根治 L1 假性遗忘、连坐与误抢占）

将现行 `UnifiedM1Evolver` 中“跑完一题就草率直写主库”的单轨模式，升级为**“两道事务化写库硬门禁 + 探索/整理双阶段双专职 Agent”**架构。整个超图技能库 `H_lib` 维护一条**不可打破的零遗忘系统不变量（Zero-Forgetting Invariant）**：

$$\forall t \in \mathcal{H}_{\text{verified}}, \quad \text{Run}_{\text{pass@1}}\big(t;\; H_{\text{lib}}, \; T=0.0,\; \text{no M2 hints}\big) = 1$$

任何可能破坏该不变量的写入操作（无论是 `Fill L0`、`Expand`、`Dedup Merge`、`L0→L1` 还是 `L1→L2`）一律由事务门禁拦截修复、拆分或回滚。

```mermaid
flowchart TD
    T["官方 train 训练任务 t"] --> P1["用当前主库 H_lib 执行单次 pass@1 (T=0)"]
    P1 -->|"pass@1 成功"| DIRECT["直接进入整理/入库暂存 (temp_lib)"]
    P1 -->|"pass@1 失败"| M2["启动 M2 四角色分工归因流水线 (§3)<br/>1~2 次 rollout 靶向修复"]
    M2 -->|"修复失败"| Q["记入 pending_hard_queue<br/>绝不污染主库与历史集"]
    M2 -->|"修复成功 + 蒸馏通用 pitfall"| STAGE["【事务暂存 temp_lib】<br/>生成/更新候选技能节点"]
    DIRECT --> STAGE
    STAGE --> G1{"门禁一：去 M2 提示<br/>独立 pass@1 复现门禁"}
    G1 -->|"未通过"| DIFF["Skill Consolidator 轨迹 Diff 精炼<br/>(最多 1 次) -> 复跑独立 pass@1"]
    DIFF -->|"仍未通过"| ROLL1["事务回滚：拒绝半成品入库<br/>任务入 pending_hard_queue"]
    G1 -->|"通过"| G2["计算精确受影响全集 A(s_new)<br/>= replay_set(s_new) ∪ 路由变动历史任务"]
    DIFF -->|"复跑通过"| G2
    G2 --> R100{"门禁二：对 A(s_new) 全集<br/>100% 并行全量回放 (零抽样!)"}
    R100 -->|"100% 全通过"| COMMIT["原子提交 H_lib<br/>t 加入 verified_passed_history<br/>刷新 last_bound_sig"]
    R100 -->|"存在跨边界误抢占"| NEG["将误抢任务作为负边界反例<br/>强制收紧 scope/exclusions -> 重验"]
    R100 -->|"存在同域内冲突"| SPLIT["M2 四角色归因 + 两步轻量拆分<br/>(Step A 分区 -> Step B 独立构节点) -> 重验"]
    NEG -->|"仍未 100%"| ROLL2["事务回滚：维持主库 100% 零遗忘"]
    SPLIT -->|"仍未 100%"| ROLL2
    COMMIT -->|"每累计 B=6 题触发整理轮"| CONS["专职整理轮：Skill Consolidator<br/>+ Boundary Explorer (正/负双轨探测)<br/>推进全库 L0->L1->L2 均须过门禁二"]
```

---

### 2.1 门禁一：新技能入库前“去 M2 提示独立 `pass@1` 复现门禁”（彻底消灭假性遗忘与回放连坐）

- **为什么必须加**：当任务 $t$ 是靠 `m2_repair_hints` 在 Attempt 2/3 过关时，真正起作用的是临时的 `m2_repair_hints`，而不是刚蒸馏出来的技能文本。若不验“去掉 M2 提示仅靠新技能能否独立 `pass@1` 通关”，就把半成品写进 `replay_set`，既制造冻结前的“假性遗忘”，又在后续 `L0→L1` 合并时把所有正常兄弟节点一起拖下水（`#350` 回放连坐）。
- **严格流程（100% 领域无关）**：
  1. **跳过条件**：若任务 $t$ 在本轮原本就 `pass_at_1 == True` 且本次为纯 `Bind`（技能内容哈希 `skill_content_hash` 未发生变化），直接视同通过门禁一（零额外算力开销）；
  2. **暂存与独立复现**：只要本次涉及 `recovered_by_m2 == True` 或产生任何新/改技能节点（`Fill L0` / `Expand` / `Dedup Pitfall Merge`），先把候选节点写入浅拷贝沙盒 `temp_lib`，调用 `_run_task_single_try(t, temp_lib)`（**`m2_repair_hints=None`、`temperature=0.0`**），同时记录其激活路由指纹 `route_sig_temp(t)`；
  3. **单次轨迹 Diff 靶向补全（给半成品一次自救机会）**：
     - 若独立复现失败，不盲目重跑，而是把 **`winning_trace`（原 M2 成功轨迹）** 与 **`failed_standalone_trace`（刚失败的独立轨迹）** 同时交给 `Skill Consolidator`（轻量 JSON 调用，顶层键 $\le 5$），比对两条轨迹的首个因果分歧步，把遗漏的关键规程步、前置检查或 `case_guard / pitfall` 精准补回候选技能，再执行 1 次独立 `pass@1` 复现；
  4. **严格准入与隔离**：
     - 独立复现 `won == True` $\implies$ 候选技能晋级进入**门禁二**，且 $t$ 才获得资格写入 `replay_set` 与 `verified_passed_history`；
     - 独立复现仍为 `False` $\implies$ **坚决回滚**！半成品不入主库，$t$ 不入 `verified_passed_history`（放入 `pending_hard_train_queue`，留待整理轮形成更强 `L1/L2` 技能后再回头复测）。

---

### 2.2 门禁二：全局“防跨边界误抢占”精确影响域 100% 回放门禁（彻底消灭真实遗忘）

#### 2.2.1 精确受影响全集 $\mathcal{A}(s_{\text{new}})$ 计算（零抽样且免重复跑无关旧题）
维护持久字典 `last_verified_route_sig[tid]`，记录每个已入 `verified_passed_history` 的历史任务在上次 100% 验证通过时，各子任务绑定的 `(subtask_idx, bound_skill_id, skill_content_hash)` 签名序列。当沙盒 `temp_lib` 准备提交候选节点集合 $\Delta S$（新增或修改的技能）时：
1. **静态免执行路由扫描（Zero Env Steps）**：对全体 $t' \in \text{verified\_passed\_history}$，用 `temp_lib` 运行免执行的 `plan_and_route_dag`（依赖 `ScopeComparator` 磁盘缓存与纯 BGE 初筛，耗时极短且零环境步数）；
2. **精确并集构造**：
   $$\mathcal{A}(\Delta S) = \Big(\bigcup_{s \in \Delta S} \text{replay\_set}(s)\Big) \;\cup\; \Big\{ t' \in \text{verified\_passed\_history} \;\Big|\; \text{route\_sig}_{\text{temp}}(t') \neq \text{last\_verified\_route\_sig}[t'] \Big\}$$
   - **完备性保证**：任何未进入 $\mathcal{A}(\Delta S)$ 的历史任务，其在 `temp_lib` 下的绑定技能集合与技能文本哈希 100% 未发生丝毫变化（因确定性解码 `T=0.0`，其行为严格不变）；而**所有本体关联任务 + 所有因新技能入库而路由改道/被新技能抢占的历史任务**，全部落入 $\mathcal{A}(\Delta S)$ 并接受 **100% 并行全量回放（严禁抽样、严禁截断，严格遵守 `#60` 裁决）**！
3. **`L0` 检索端源头防乱抢硬约束（修复 `m3_m4_router.py` 跨实体串台）**：
   - 在 `m3_m4_router.py` 中收紧 `L0` 路由规则：**`L0` 具体窄域技能（`abstraction_level == 0`）只允许在 `exact_match` 时命中（Tier 1），取消 L223 的 `l0_contained_fallback`！** 凡未抽象升维到 `L1/L2`（即未经过边界探索与全量回放认证）的 `L0` 技能，绝不允许以 `contained_valid` 跨实体去抢占别的任务；跨实体泛化匹配必须且只能由经过正/负边界验证的 `L1/L2` 技能承担！

#### 2.2.2 跨边界误抢占与同域冲突的分类处置
当 $\mathcal{A}(\Delta S)$ 的 100% 并行回放出现任一失败任务 $t_{\text{fail}}$ 时，程序确定性区分两类故障并靶向处置：
- **分支 1（跨边界误抢占：$t_{\text{fail}} \notin \bigcup_{s \in \Delta S}\text{replay\_set}(s)$）**：
  - 根因明晰：新技能范围写得过宽，越权抢占了原本由旧技能（或无技能首性原理）正确解出的 $t_{\text{fail}}$；
  - 处置动作：将 $t_{\text{fail}}$ 被误抢子任务的范围 $\Omega(z_{\text{fail}})$ 作为**显式负边界反例**喂给 `Skill Consolidator`，要求其在候选技能的 `scope.C / unsupported_exclusions / variables` 中收紧适用域边界（严禁写死题号，必须写成通用特征边界），随后重跑静态路由扫描确认不再误抢 $t_{\text{fail}}$ 并对更新后的 $\mathcal{A}$ 执行 100% 全量回放！
- **分支 2（本体范围冲突：$t_{\text{fail}} \in \bigcup_{s \in \Delta S}\text{replay\_set}(s)$）**：
  - 将失败轨迹交给 **M2 四角色归因流水线（§3）**获取经 `Agent-Verifier` 审核的无幻觉归因，再进入下述**两步轻量正交拆分/修复协议**。

#### 2.2.3 两步轻量正交拆分协议（彻底根治 `replay_gate_split_accepted = 0`）
废除原代码让 9B 单次 `max_tokens=900` 吐出两个完整嵌套大 JSON 节点的做法，严格遵循 G-11 单一职责原则拆为两步轻量调用：
- **Step A（决策与分区规划员，`max_tokens=450`，顶层键 4 个）**：
  - 仅输出：`{"resolution": "refine_guard|split_scope|abort_update", "reason": "...", "partition_A": {"focus": "...", "task_ids": [...]}, "partition_B": {"focus": "...", "task_ids": [...]}}`；
  - 程序确定性校验：`partition_A.task_ids ∪ partition_B.task_ids == replay_ids` 且两分区均非空、严格小于原集合；
- **Step B（独立单节点构建员，分别调用 2 次，每次 `max_tokens=600`）**：
  - 仅当 `resolution == "split_scope"` 时，分别按 `partition_A` 与 `partition_B` 的专属范围焦点与 M2 归因，各自独立生成 1 个完整且紧凑的子技能节点（零截断风险！）；
  - 合并安装至 `temp_lib`，对完整 $\mathcal{A}$ 重跑 **100% 全量回放**，全通过则原子提交并将 `replay_gate_split_accepted += 1`，否则事务回滚。

---

### 2.3 双专职整理与边界探索智能体（根治抽象稀疏与 `#350` 局部子技能探测空筛）

演化过程采用**“探索批（每完成 $B=6$ 道 `evolution_stream` 训练任务）$\to$ 专职整理轮（Consolidation Pass）$\to$ `pending_hard_train_queue` 重试”**的螺旋演进节奏，并在全流结束时执行一次**终局整理 + 冻结前 100% 全库回归审计**：

#### （1）专职角色 A：`Skill Consolidator（技能整理员）`
- **职责 1（全库同构簇系统归并 `L0 → L1 → L2`）**：整理轮中扫描全库全部未被抽象边覆盖的自由 $L_0$ 节点，按跨不同训练任务（`prov_a ∩ prov_b == ∅`）的去偏抽象功能 `abstract_G` 聚类（阈值 `sim_g >= 0.60`），**不再受“单题至多触发 2 次/成功 1 次即停”的人为限制**，对每个规模 $\ge 2$ 的同构簇依次发起 `L0→L1` 抽象提案，并对规模 $\ge 2$ 且经 `compare_scopes` 确认算子同构的 `L1` 簇发起 `L1→L2` 抽象；
- **职责 2（过宽范围主动正交拆分，贴合 `#60`）**：对 `len(replay_set) > scope_split_hint_size`（如 12）的活跃泛化技能，主动触发 §2.2.3 两步轻量拆分协议；
- **职责 3（困难积压队列回捞）**：每轮整理新沉淀出 `L1/L2` 技能后，自动从 `pending_hard_train_queue` 取出至多 2 道之前未通关/未过独立复现的训练题重新尝试，验证“技能库自举反哺攻克难题”的螺旋攀升效应。

#### （2）专职角色 B：`Boundary Explorer（正/负双轨边界探索员 — 专治 `#350` 局部子技能空筛）`
针对 `#350` 暴露的“用整任务描述比对局部子技能导致频繁空筛 `selected_tasks=[]`”问题，升级为三步机制（100% 领域无关）：
1. **步 1（显式粒度模式标注 + 3~5 条正边界假设 + 2 条负边界假设）**：
   - 自动标注候选技能粒度模式：`granularity_mode = "sub_stage_operator"`（当 `node_type in ("sub_function", "atomic")`）或 `"whole_task_workflow"`（当 `node_type == "composite_plan"`）；
   - 大模型除提出 3~5 条**正边界假设（In-Scope Edge Cases）**外，同步提出 2 条**负边界假设（Near-Miss Out-of-Scope Cases：表面相近但目标操作/前置条件/约束不兼容的情形）**。
2. **步 2（子阶段包含筛选协议 — 根治局部空筛）**：
   - 从扩大探索池抽取公开任务描述时，在 `PROBE_TASK_SELECTION_SYSTEM` 中明确区分两种合法命中标准：
     - **`whole_task_match`**：整个任务的功能完全落在候选技能范围内；
     - **`sub_stage_inclusion`（专用于 `sub_stage_operator`）**：候选任务的端到端求解过程中**必然经过该局部子技能所负责的状态转换子阶段**（即便整任务还包含其他前置或后置阶段，只要该子阶段落在 $\Omega$ 内并能测试对应边界假设，即为合法正边界探针！）；
   - 同时让模型从同一 Top-16 公开候选中挑出至多 2 道匹配**负边界假设**的邻近任务作为 `negative_probe_tasks`；
   - **粗召增强**：对 `sub_stage_operator`，粗召不仅用候选技能的完整 `scope` 匹配，还联合 `cand_node.abstract_G` 与探索池公开指令的语义最大匹配（多视图 Max-Pool），并允许扩大粗召候选窗至 Top-20，防止局部子技能漏召。
3. **步 3（正轨实测校准 + 负轨免执行防误抢检验）**：
   - **正轨实测（$P_+ \le 4$ 题）**：在 `temp_lib` 上并行实测正边界探针，失败项送入 **M2 四角色归因流水线**获取无幻觉根因，补全 `case_guards/pitfalls` 或温和收缩未实测维度；
   - **负轨免执行防误抢门禁（$P_- \le 2$ 题，零环境步数！）**：仅对 `negative_probe_tasks` 调用免执行的 `plan_and_route_dag(temp_lib)`；若候选新技能被错误绑定到了某个负边界任务（`neg_false_bind == True`），立刻在 `SCOPE_CALIBRATION` 中强行将该负边界特征写入 `unsupported_exclusions` 并复检直至零误绑！
   - 经正/负双轨校准后的候选技能，**统一进入门禁二（全局影响域 100% 全量回放）**方准晋升提交！

---

## 3. M2 四角色分工约束归因流水线（根治 L2 机械断头切片与 9B 幻觉）

针对 `m2_train_diagnostics.jsonl` 第 1、2、4、5、8、9、10 条暴露的“机械切到 `[1, 2]` 砍光全轨事实 + 忽略 `prior_traces` 编造矛盾幻觉”两大硬伤，废除“9B 单智能体一路蛮干二分切片”的旧流程，构建 **1 个纯确定性无领域词程序模块 + 3 个单一职责轻量 Agent** 的四角色流水线（全程跨 4 环境通用，零环境词，输入严格受 `PromptBudgetManager` 约束 $\le 3,500$ tokens）。

```mermaid
flowchart LR
    TR["全轮失败轨迹<br/>prior_traces + latest_trace"] --> R1["角色 1：程序客观事实提取器<br/>(确定性/零LLM/零领域词)<br/>产出 ObjectiveFactTable"]
    R1 --> R2["角色 2：Agent-Classifier<br/>失败类型分流裁判<br/>(Type A / Type B / Type AB)"]
    R2 -->|"Type A: 前置/规则/状态/对象错"| DA["角色 3A：Agent-Debugger (分支A)<br/>M2.1 宏拆自证 -> 物理切片递归<br/>-> 逆向状态差集 ΔO"]
    R2 -->|"Type B: 探索缺口/死循环<br/>(硬禁止 [1,2] 断头切片!)"| DB["角色 3B：Agent-Debugger (分支B)<br/>跨全轮客观事实表<br/>-> 排除已查分支 + 破循环拐点"]
    R2 -->|"Type AB: 混合型"| DAB["先 B 后 A 联合归因"]
    DA --> R4{"角色 4：程序硬核查 +<br/>独立 Agent-Verifier 审校"}
    DB --> R4
    DAB --> R4
    R4 -->|"存在事实矛盾/幻觉/硬编码实例号<br/>(最多打回 2 次)"| R2
    R4 -->|"审核通过"| OUT["下发无幻觉 repair_plan -> 靶向重跑<br/>成功后经 Verifier 复核蒸馏通用 pitfall"]
```

---

### 3.1 角色 1：`DeterministicTrajectoryFactExtractor`（程序客观事实提取器 — 确定性、零领域词）

**设计红线**：绝不写任何针对 ALFWorld/WebShop/ScienceWorld/AppWorld 的关键词、动词白名单或观测正则！只对任意 `EnvAdapter` 产出的标准轨迹字典列表 `all_traces = list(prior_traces or []) + [latest_trace]` 执行纯结构与字符串集合运算，产出压缩紧凑（$\le 650$ tokens）的 **`ObjectiveFactTable`**：

| 客观事实字段 | 确定性提取算法（100% 领域无关） | 解决的核心痛点 |
| :--- | :--- | :--- |
| `cross_trial_action_outcomes` | 跨 **Trial 1..K** 汇总去重后的 `(action_norm -> latest_obs_brief, trial_ids, count)`；对完全相同的 `(action, obs)` 折叠频次，按时间保留全部不重复信息 | **彻底修复旧代码忽略 `prior_traces` 的大 bug**，使 Attempt 2/3 绝不会忘记 Attempt 1 查过的事实（直接消灭 `Spoon-8` Attempt 2 矛盾幻觉） |
| `repeated_cycles` | 在 `latest_trace` 的 `(action_norm, obs_norm)` 序列上用滑动窗口检测周期 $L \in \{1, 2, 3, 4\}$ 的连续重复子串（重复次数 $\ge 2$ 且期间观测集合无新增文本），输出 `loop_onset_step`、`cycle_len`、`repeated_actions[]` 与浪费步数 `wasted_steps` | 精准锚定死循环拐点与步数浪费源 |
| `no_effect_actions` | 识别所有执行后 `obs_norm(t) == obs_norm(t-1)`（观测与前步完全一致）或同动作被连续重复且观测无新词元出现的 `(step, action, obs_head)` | 快速暴露无效动作、前置未满足被拒动作与格式/权限卡点 |
| `state_transition_anchors` | 计算相邻步观测文本的词元 Jaccard 相似度，筛出 `Jaccard(obs_t, obs_{t-1}) < 0.50` 或触发阶段切换的步号，输出至多 10 个关键状态跃迁快照 | 为宏观分段与 A 类下钻提供客观锚点，防止随手乱划步号区间 |
| `unexecuted_admissible_summary` | 若环境公开轨迹记录了每步 `admissible_commands`（完全公开，不碰隐藏状态），计算纯集合差 `union(seen_admissible) \ union(executed_actions_all_trials)`，按首次出现顺序给出压缩摘要（最多 15 条，绝不按领域语义排序筛选） | 向 B 类归因员客观呈现“公开选项中尚未探索过的行动空间”，杜绝瞎编不存在的动作 |

---

### 3.2 角色 2：`Agent-Classifier`（失败类型分流裁判 — 硬性禁止对 B 类做机械断头切片）

- **职责**：先执行 M2.1 宏观阶段划分与 Depth 1 边界快照核验（锁定首个未达成宏观段 `first_unachieved_stage`），再结合 `ObjectiveFactTable` 输出结构化分流裁决（顶层键 5 个，`max_tokens=260`）：
  ```json
  {
    "failure_type": "Type_A_Precondition_Or_Rule | Type_B_Exploration_Or_Loop | Type_AB_Mixed",
    "first_unachieved_stage_id": "1",
    "evidence_from_fact_table": "factual quote strictly from ObjectiveFactTable",
    "allow_binary_slicing": true,
    "routing_rationale": "concise reason why A, B, or AB"
  }
  ```
- **程序确定性硬约束（严禁 9B 绕过）**：
  - 只要 `failure_type == "Type_B_Exploration_Or_Loop"`，**程序强制覆盖 `allow_binary_slicing = False`**，彻底阻断进入 `for depth in range(2, ...)` 物理二分切片循环！
  - 此外增加一条纯结构兜底保护（跨环境通用）：在分支 A 的 Depth 2 切片核验中，若某一层拆出的**全部子段都返回 `achieved == False`** 且它们都在重复同质探索（即不存在“前段达标、后段失败”的因果拐点，而是整体未找到目标），程序**自动中止机械下钻并动态切换至分支 B**，从根源上保证 `[Step 1, Step 2]` 断头切片永不再现！

---

### 3.3 角色 3：`Agent-Debugger`（双分支精准逆向归因员）

1. **分支 A（`Type_A`：物理切片递归 + 逆向状态回归）**：
   - 适用于前置缺失、顺序错误、状态转换遗漏、实体混淆、规则违背类故障；
   - 执行 Depth 2–3 程序物理切片递归（仅在存在明确状态跃迁或前通后断时下钻至 $\le 4$ 步），再向逆向推理模型同时提供：`TARGET ANCHOR` + `short_fault_slice` + `ObjectiveFactTable.no_effect_actions`；
   - 输出精准的最小缺失状态差集 `missing_delta`、根因 `failure_cause` 与针对性修复步骤 `repair_plan`。
2. **分支 B（`Type_B`：全轮事实驱动的覆盖缺口与破循环归因）**：
   - 适用于目标尚未找到、步数耗尽、陷入重复动作循环类故障；
   - 输入**绝不截断为前两步**，而是输入跨越 Trial 1..K 的完整压缩版 `ObjectiveFactTable`（`cross_trial_action_outcomes`、`repeated_cycles`、`unexecuted_admissible_summary`）；
   - 输出结构化 JSON（顶层键 5 个，`max_tokens=500`）：
     - `exhausted_already_checked`：明确列出全轮已查过且确认不含目标/无效果的动作，作为下一轮的硬避坑清单；
     - `loop_pattern_to_break`：指出循环拐点步号与导致空转的重复模式；
     - `unexplored_directions`：从 `unexecuted_admissible_summary` 与未覆盖状态空间中归纳下一步应优先探索的**未检查方向**（**强制禁令：严禁宣称“目标一定在某未检查位置”，只能陈述“以下区域尚未排查，须系统覆盖”**！）；
     - `failure_cause` 与 `repair_plan`（简洁可执行，严格遵守官方语法）。
3. **分支 AB（`Type_AB`：混合型）**：先提取分支 B 的避重复/破循环约束，再对故障跃迁片段执行分支 A 的逆向前置推导，合并输出。

---

### 3.4 角色 4：`Agent-Verifier` + 程序硬核查门禁（独立约束审核员 — 消灭幻觉与实例过拟合）

在 `repair_plan` 注入下一次 rollout 前，以及在 M2.4 蒸馏出 `pitfall` 准备写入技能库前，**必须通过两道独立审核**（不通过则将驳回理由回传给 `Agent-Debugger` 或 M2.4 重写，最多打回 2 次；2 次均未过则退化为仅注入客观事实表中的“已查过无效果动作避重提醒”，绝不下发带幻觉的错误指令！）：

1. **程序确定性硬审核（`programmatic_fact_check`，零 LLM、零领域词）**：
   - **反矛盾核查（专治重复探索幻觉）**：若 `repair_plan` 中出现与 `ObjectiveFactTable` 中“已执行且观测未包含目标/无效果”的完全相同动作字符串，且该动作并非达成后继状态的必经前置操作，立刻标记 `CONTRADICTS_EXECUTED_FACT` 并打回；
   - **反实例硬编码核查（专用于 M2.4 `pitfall` 审校）**：检测 `pitfall` 的 `trigger_condition / common_error / preventive_action` 中是否包含带具体实例数字编号的实体引用（正则匹配 `\b[a-zA-Z_]+\s+\d+\b`，排除纯时间/数量量词如 `2 steps`、`1 item`），凡写死具体编号实例的立即标记 `INSTANCE_ID_OVERFIT` 打回重写，彻底杜绝过拟合单题的补丁技能 $s^-$！
2. **独立语义审核员（`Agent-Verifier` LLM 审校，顶层键 5 个，`max_tokens=300`）**：
   - 输入：`TASK`、官方语法 `env_rules`、`ObjectiveFactTable`、待审的 `debugger_output`（或待审 `pitfall`）；
   - 核验三项硬标准并输出 `{"approved": bool, "contradictions": [], "hallucinations": [], "generalizability_ok": bool, "revision_instruction": "..."}`：
     1. **事实一致性**：是否存在任何与 `ObjectiveFactTable` 跨全轮观测直接矛盾的论断？
     2. **反无据幻觉**：是否凭空断言了尚未观测到的物体位置、隐藏属性或官方语法不支持的命令？
     3. **通用泛化性（M2.4 模式）**：`pitfall` 是否剥离了单题具体实体与房间编号，能够在同类别其他陌生任务上安全复用？

---

## 4. 公平性边界与跨四环境通用性证明（回应 `#348` 第 3 点）

顶会评审对“方法提升究竟来自技能自演化还是推理期作弊/额外算力外挂”极其敏感。S2-V5 严格按**“演化期深度打磨资产、推理期极简公平对称”**原则划清如下红线：

### 4.1 演化期专属 vs 推理期全方法对称对照表

| 阶段与机制 | 所属阶段 | 适用范围 | 公平性与合规性论证 |
| :--- | :---: | :--- | :--- |
| **M1 探索+整理双阶段**（`Skill Consolidator`、`Boundary Explorer`、门禁一独立 `pass@1` 复现、门禁二全局影响域 100% 全量回放、两步轻量 `split_scope`） | **仅训练/演化期**（`train`） | M1 技能库构建本体 | 完全对应训练期离线知识构建（仅接触官方 `train` 集，零接触 `dev/test`）；产物是静态冻结的 `H_lib` JSON 资产，推理期不消耗额外探索试错 |
| **M2 四角色分工归因流水线**（程序客观事实表 + A/B 分流 + 双分支归因 + 独立 `Agent-Verifier`） | **训练演化期**；及明确标注“使用环境反馈”的 **`pass@3` 通道** | M2 归因与修复本体 | 主指标 **`pass@1` 推理期 100% 关闭 M2**（零环境 `won` 反馈、零重试）；M2 对测试期 `pass@1` 的全部增益 100% 来源于训练期沉淀进 `H_lib` 的高质量正向子技能与通用 `pitfalls`；`pass@3` 与同尝试次数 `Reflexion` 对齐并明注“使用环境反馈” |
| **底层执行基座**（`EnvAdapter` 官方语法、`PromptBudgetManager` 3500 tok 硬控、单步中性格式重试、循环折叠与 `[Progress Notice]`、若经 `dev_tune` 证据批准的 `State-Note`） | **全阶段** | **Ours + 全部 5 基线 + 全部消融 100% 一字不差共享** | 杜绝任何底层基础设施偏置（连 `Reflexion` 的反思提示词也共享同一官方语法与预算器） |
| **推理期结构化执行骨架**（M4 先拆子任务 DAG $\to$ M3 四步反例三级路由 $\to$ 绑定 `H_lib` 激活技能的 `Procedure / Case Guards / Pitfalls` $\to$ G-03 Post-Obs 阶段推进核验） | **推理测试期** | Ours 方法论本体（每项配独立消融开关） | 严格属于 M1+M3+M4 方法论本体；其中 `FactualConsistencyGuard` **严禁在无绑定技能时充当通用 Critic**，必须严格收束于 `bound_skill is not None` 的技能契约核验，且在冻结测试集必跑 `wo_factual_guard` 消融，实证即使关闭它，纯靠零遗忘完备技能库 `pass@1` 仍大幅碾压全部 5 基线 |

### 4.2 跨四环境（ALFWorld / WebShop / ScienceWorld / AppWorld）100% 领域无关性验证

S2-V5 全部新增机制均不依赖任何特定环境词表、实体类型或观测正则，同一份 `unified_core/` 代码可直接零改动跑通四个环境：

| 交互环境 | S2-V5 门禁一 & 门禁二（零遗忘）的通用效用 | S2-V5 `ObjectiveFactTable` + M2 A/B 分流的通用效用 |
| :--- | :--- | :--- |
| **ALFWorld** | 杜绝靠 M2 提示侥幸过的家务题污染 `replay_set`，防止 `L0` 跨物体误抢，批量沉淀 6 类家务共享 `L1/L2` 子函数 | `Type B` 识别多容器未覆盖/来回开关死循环并跳过已查空容器；`Type A` 精准切片锁定漏加热/漏清洗/拿错实体 |
| **WebShop** | 防止“只靠单次提示猜中商品”的半成品入库，边界探测覆盖“多规格按钮/翻页比价/价格上限”正负边界 | `Type B` 识别反复点击同一页/重复同关键词搜不到商品的循环；`Type A` 逆向差集精准定位漏点颜色/尺码选项即买 |
| **ScienceWorld** | 防止长程科学实验子技能互相误抢，通过 `sub_stage_inclusion` 正常探测“测温/转移/连接”等局部共享子函数 | `Type B` 识别多房间迷路未找到仪器/标本的覆盖缺口；`Type A` 精准锁定加热超调、漏开电源或步骤顺序颠倒 |
| **AppWorld** | 防止仅靠单题 M2 代码修复片段过拟合某账号/路径，经门禁一与影响域回放沉淀零退化的分页拉取/去重/校验导出子函数 | `Type B` 识别反复调用报错 API 或分页未翻完的循环；`Type A` 逆向回溯锁定漏鉴权、漏建父目录或字段名拼错 |

---

## 5. S2-V5 工程施工任务清单、日志指标与 G0 复审标准

> **执行纪律（严守 `#348`）**：**当前严禁中断正在稳跑的 `task-5618`（S2-V4）！** 本清单供 S2-V4 跑完并拿到完整实测数据后，由协调者拍板启动 S2-V5 合入，并须**先通过 `@audit-verifier` G0 代码审计**后方可启动 S2-V5 的 `train / dev_tune` 运行。

### 5.1 `@m1m2-engine` 逐项施工清单（S2-V5 增量改造，均在 `unified_core/` 内）

| 任务编号 | 目标文件（拟改/新增） | 对应本文档章节 | 具体实现要求 | G0 审计通过判据 |
| :--- | :--- | :--- | :--- | :--- |
| **V5-01** | `unified_core/m1_evolver.py` | §2.1 | 实现**门禁一（去 M2 提示独立 `pass@1` 复现门禁）**：所有 `recovered_by_m2==True` 或新增/修改技能先写入 `temp_lib`，在 `m2_repair_hints=None, T=0.0` 下独立复跑 `pass@1`；失败时执行最多 1 次“成功轨迹 vs 独立失败轨迹”Diff 精炼并复测；仍败则坚决回滚且任务入 `pending_hard_train_queue`，不入 `verified_passed_history` 与 `replay_set` | 审查代码行确认 `evolve_single_train_task` 不再于 L803/L947 未经独立复现即写主库或进 `passed_history_ids`；单测覆盖“通过/Diff 自救/回滚”三路径 |
| **V5-02** | `unified_core/m1_evolver.py` & `m3_m4_router.py` | §2.2.1, §2.2.2 | 实现**门禁二（全局影响域 100% 回放门禁）**：持久化 `last_verified_route_sig[tid]`；提交前免执行扫描全部 `verified_passed_history`，构造精确受影响全集 $\mathcal{A}(\Delta S) = \text{replay\_set} \cup \{\text{路由变动历史题}\}$，对其执行 **100% 并行全量回放（零抽样）**；跨边界误抢占自动转为负边界反例收紧 `scope/unsupported_exclusions`；同步在 `m3_m4_router.py` 移除 `L0` 的 `l0_contained_fallback`（L223–225），锁定 `L0` 仅限 `exact_match` | 单元测试构造“新技能抢占旧任务路由”场景，验证自动捕获进 $\mathcal{A}$ 并触发负边界收紧或回滚；核查 `L0` 不再跨实体 `contained_valid` 抢占 |
| **V5-03** | `unified_core/m1_evolver.py` & `prompts_core.py` | §2.2.3 | 将 `REPLAY_REPAIR_OR_SPLIT_SYSTEM` 拆为**两步轻量正交拆分协议**（Step A 仅输出 `resolution + partition_A/B` 顶层键 $\le 5$；Step B 分两次独立构建子技能体并合入门禁二 100% 复验） | 单元测试验证 `split_scope` 在 9B 长度预算内零截断成功分裂两个正交子技能并累加 `replay_gate_split_accepted` |
| **V5-04** | `unified_core/m1_consolidator.py`（新增）& `prompts_core.py` | §2.3 | 实现双专职整理模块：**`Skill Consolidator`**（每 $B=6$ 题及终局全量扫描自由 $L_0$ 同构簇推进 `L0→L1→L2`、过宽拆分、回捞 `pending_hard_train_queue`）与 **`Boundary Explorer`**（显式区分 `whole_task_match` vs `sub_stage_inclusion` 根治 `#350` 空筛；新增正/负双轨探测，负边界免执行验零误绑） | 单元测试模拟“局部子技能面对完整端到端任务”验证不再空筛；验证负边界误绑被拦截写入 `unsupported_exclusions` |
| **V5-05** | `unified_core/m2_fact_extractor.py`（新增） | §3.1 | 实现纯确定性、零 LLM、零领域词的 `extract_objective_fact_table(all_traces)`：跨 `prior_traces + latest_trace` 输出去重动作-观测索引、周期 1–4 重复环与拐点步号、无效果动作、Jaccard 状态跃迁锚点、未执行公开可选动作差集（总长硬控 $\le 650$ tok） | grep 零环境词；单元测试传入跨两轮合成轨迹验证 Attempt 1 事实完整保留、循环与无效果步精确检出 |
| **V5-06** | `unified_core/m2_debugger.py` & `prompts_core.py` | §3.2, §3.3, §3.4 | 重构 M2 为四角色分工流水线：**① 事实表提取 $\to$ ② `Agent-Classifier`（`Type A / B / AB`，B 类程序硬禁物理二分切片 + Depth 2 全未达成自动转 B 类保护）$\to$ ③ 双分支 `Agent-Debugger` $\to$ ④ 程序反矛盾/反实例号硬检查 + 独立 `Agent-Verifier` 审校（最多打回 2 次，同步用于 M2.4 `pitfall` 蒸馏审校）** | 单元测试模拟“45 步全未找到目标”轨迹验证进入 Type B、零 `[1, 2]` 断头切片；模拟“编造已查过位置”输出验证被 `programmatic_fact_check` 与 `Agent-Verifier` 拦截打回 |
| **V5-07** | `unified_core/run_unified_experiment.py` & 日志规范 | §4.1, §5.2 | 新增 4 项独立消融开关（`wo_standalone_gate`、`wo_cross_interference_gate`、`wo_m2_ab_routing`、`wo_m2_verifier`，外加推理期 `wo_factual_guard`）及 §5.2 全部过程监控字段落盘；核对 5 基线与 Ours 共享同一执行底座 | 离线干跑单测 + `grep_self_check.py` 0 违规 |

### 5.2 S2-V5 新增专属过程监控指标（直接支撑 L1/L2 定量与定性论证）

所有字段写入 `m1_evolution_log.jsonl`、`m2_train_diagnostics.jsonl` 与 `pre_freeze_full_replay.jsonl`，供 `@audit-verifier` 独立复算：
1. `standalone_pass1_accept_rate`（门禁一首次与 Diff 自救后的独立复现通过率，量化拦截半成品的比例）；
2. `cross_task_interference_caught`（门禁二捕获的跨边界路由变动与误抢占拦截次数）；
3. `neg_boundary_blocks` & `sub_stage_probe_hit_rate`（负边界免执行拦误绑次数 & 局部子技能对抗探测非空命中率）；
4. `pre_freeze_forgetting_rate`（冻结前全量回归遗忘率，**出厂验收硬要求 `0.00%`**）；
5. `m2_type_distribution`（`Type A / B / AB` 分布及 B 类断头切片归零确认：`type_b_sliced_count == 0`）；
6. `m2_verifier_reject_and_fix_rate`（`Agent-Verifier` + 程序硬检查拦下矛盾/幻觉/实例硬编码的次数与修正通过率，直接对应 L2-1/L2-2 证据）。

### 5.3 G0 复审红线速查（供 `@audit-verifier` 签字放行）
- [ ] **零领域硬编码**：新增 `m2_fact_extractor.py`、`m1_consolidator.py` 及全部新提示词 `grep_self_check` 0 命中，零实体名、零观测正则、零人工策略；
- [ ] **零测试集接触**：全部演进、边界探测、回放门禁仅读官方 `train` 集（`splits_manifest_v2.json` 校验 `dev/test` 哈希不变）；
- [ ] **100% 完整无抽样回放**：门禁二对 $\mathcal{A}(\Delta S)$ 全集及冻结前对 `verified_passed_history` 全集均无任何 `[:k]` 截断或抽样；
- [ ] **推理期公平对称**：测试 `pass@1` 完全关闭 M2 四角色流水线；5 基线与 Ours 一字不差共用官方语法、3500 tok 预算器、格式重试与循环折叠；`factual_guard` 严禁在无绑定技能时触发且具备独立 `wo_factual_guard` 消融开关。
