# 论文一（V9.4 隔离实证）端到端可审计实录一：ScienceWorld 纯 `train` 代表性复杂任务全链路

- **运行目录（100% 隔离于 `v90`/`v93`，0 触碰 `dev`/`test`）**：`exp_unified_scienceworld_v94/run_sw_v94_audit_pilot/`
- **合规指纹**：`G0-v94 PASS`（Swarm `#884`），`bfp_sha(unified_core_v94) = dbdfbc87...`，双 `P8` 0 字节漂移，206/206 单测全绿，`grep_self_check` `0` 违规。
- **对比旧基线**：同口径 5 家族 × 3 变体 = 15 道纯 `train` 题（`find-plant`, `find-living-thing`, `lifespan-longest-lived`, `mendelian-genetics-known-plant`, `boil`，`max_steps=45`）。

---

## 一、严格分列定量指标与三级无提示回放门禁总表

| 指标维度 | V9.4 小样本实测值 | 对照与口径说明 |
| :--- | :---: | :--- |
| **课程 15 题首轮成功率（Pass@1）** | **`6/15 (40.0%)`** | 高于同口径旧版 `SW R2` (`5/15 = 33.3%`)；绝不混入重试与救活 |
| **课程 15 题带反馈 M2 救活** | **`2/15`** | 首轮失败经 M2 归因与靶向重试救活（`mendelian::var_0`, `lifespan::var_24`） |
| **课程 15 题训练总通关** | **`8/15 (53.3%)`** | Pass@1 (`6`) + M2 救活 (`2`)，严格分列 |
| **含主动探索探针全集（26 题）分列** | Pass@1 **`8/26`** ｜ 带反馈重试 **`18 题 / 28 次`** ｜ 训练救活 **`4/26`** ｜ 总通关 **`12/26`** | 包含 Phase C 主动对抗变量探索探针（`adv_probes_run=13, passed=4`） |
| **技能命中 / 复用次数** | **`20` 次（覆盖 `18` 题）** | 执行期实际绑定并调用的原子子技能 / 工作流 |
| **Gate S（阶段无提示回放分母）** | **`7/9`（77.8%）** | 候选原子绑定阶段在 `repair_hints=None, T=0.0` 下公开观测确认 `span.achieved==True` |
| **Gate A（整链独立无提示回放分母）** | **`7/9`（77.8%）** | 屏蔽直系下层 `L0`，完整 45 步官方 `env.won==True` |
| **Gate B（受影响历史题回归分母）** | **`0/0`（路由+内容哈希最小影响域）** | 终局全库独立无提示全量回归：**`10/10 (100.0%, forgetting_rate=0.0%)`** |
| **全局半交叉率（`half_overlap_rate`）** | **`0.0%`（0/29 原子对，0/3 工作流对）** | 触发后验实证分裂 `empirical_split=1`、正交分裂 `orthogonal_split=2` |
| **交互与算力开销** | 累计 **`530` 环境步** ｜ M2 归因 **`16` 次 / `97` LLM 调用** ｜ 平均契约 **`77–303` tok** ｜ 总耗时 **`3673.0s`** | 注：`evolution_live` 未汇总单次原始 LLM token 计数（已列为微瑕 4 待补字段） |

---

## 二、主线实录 A：条件分支全链路（`mendelian-genetics-known-plant::var_0 → 3 条变体探针 → L1 条件分支归纳 → var_11 复用秒杀`）

### 1. 原任务与事件语义拆分（S0 + 六槽 + 显式条件分支 + I/O/J + 真守恒）
- **原任务（`sw::train::mendelian-genetics-known-plant::var_0`）**：
  > `"Your task is to determine whether tall plant height is a dominant or recessive trait in the pea plant. If the trait is dominant, focus on the red box. If the trait is recessive, focus on the green box."`
- **V9.4 `Algo 1` 事件语义拆分（摘自 `sw_v93_six_slot_index_runtime.json`）**：
  - **`S0` 环境作用域**：`scienceworld`；**外层控制**：`sequential (count=1)`；
  - **顶层 `task_frame`**：`subj=agent`, `pred=determine_trait_dominance`, `obj=pea_plant`, `obj_attr=tall`, `res=dominance_verdict`, `C="if_dominant_focus_red; if_recessive_focus_green"`；
  - **Stage 0（`stage_kind="info_query"`, `pred="determine_trait_dominance"`, `obj="pea_plant"`）**：
    - **显式保留双条件分支（彻底修复旧 V9.3 丢弃另一分支的缺陷！）**：
      - Branch 1: `cond="tall plant height is dominant"` → `target="focus on red box"` → `outcome="agent focuses on red box"`
      - Branch 2: `cond="tall plant height is recessive"` → `target="focus on green box"` → `outcome="agent focuses on green box"`
    - **入口条件 `I_0`**：`initial state`
    - **应完成结果 `O_0`**：`verdict: tall plant height is dominant OR recessive`
    - **可核查观测证据 `J_0`**：`public observation confirms the genetic trait classification`
    - **守恒说明**：单段内同时锚定判定对象（`pea_plant`）、判定属性（`tall`）与全部互斥条件终结动作（`red box / green box`），无分支丢失。

### 2. 首个失败段、公开观测与 M2 四角色归因 + 审校修复
- **首轮尝试（Pass@1，轨迹 `batch_p1_7868043290`，`won=False`, `steps=4`, `tier=GAP`）**：
  - **首个失败段**：`Stage 0 [steps 1..4]`；
  - **公开失败观测**：执行 `focus on flower pot 1` → 环境返回 `"You focus on the flower pot 1. [Room View] This room is called the greenhouse..."` 并立刻判负终止（聚焦了无关花盆而非判定对应颜色箱子）。
- **M2 诊断与 Role 4 独立审校**：
  - `failure_type="Type_A"`, `allow_binary_slicing=True`, `first_unachieved_stage=0`, `fault_slice=[1, 4]`；
  - **Role 1 多轮客观事实表**：`checked_vs_unchecked` = 已查 `4` 步 vs 未查 `137` 个公开合法动作；
  - **Role 4 独立审校**：检出诊断草案命中 **`fabricates_unknown_as_cause`**（`approved=False, revised=True`），2 次未过审后按论文 4.3 节安全退化为无幻觉客观事实表避重提醒（`[FACT_DEGRADED]`）。
- **靶向修复探索（轨迹 `batch_m2_e405516776`，`won=True`, `steps=5`）**：
  - 步序：`s1: open door to greenhouse` → `s2: go to greenhouse` → `s3: look around` → `s4: close door to hallway` → `s5: focus on red box`；
  - **公开达标证据**：`verification_evidence = "You focus on the red box.\n[Room View] This room is called the greenhouse..."`，官方 `env.won = True`。

### 3. 多轨迹主动变量探索 → 正交分裂 → 归纳带条件分支的 `L1` 技能 → 三级无提示回放 → 后题复用
1. **底层精确 `L0` 封装与三级门禁**：
   - 构建 `atom_L0:determine_trait_dominance_pea_plant_5`，保留双分支流程：
     `['locate the pea plant and the two colored boxes in the current room.', 'if tall plant height is dominant: focus on the red box.', 'if tall plant height is recessive: focus on the green box.']`；
   - **三级无提示回放**：**Gate S `1/1` PASS**、**Gate A `1/1` PASS**、**Gate B `0/0` PASS** → 原子提交入库。
2. **有计划的跨变量对抗探索（`P4b`）**：
   - 自动采样 3 条跨变体纯 `train` 正探针（`var_35`, `var_47`, `var_59`，覆盖 `pea_plant` 与 `pea_plant_trait` 两子类）与 2 条负边界探针；
   - 实机结果：**正探针 `3/3` 全胜**（`1st / 5st / 8st`），**负边界 `2/2` 全拒**；触发后验实证分裂与正交分裂（`empirical_split=1, orthogonal_split=2`），在保持 `half_overlap_rate=0.0%` 与 `alignment_rate=1.0` 下晋升泛化节点 `atom_L1:determine_trait_dominance_any__trait_7`（及正交同伴 `_10`）：
     - `procedure`: `['navigate to greenhouse', 'if tall plant height is dominant: focus on dominant trait box', 'if tall plant height is recessive: focus on recessive trait box']`
     - `case_guards`: 显式固化两条经 4 条成功轨迹实证（`verified_by=[var_0, var_35, var_47, var_59]`）的条件分支守卫。
3. **后题真实命中复用（Batch #2 `sw::train::mendelian-genetics-known-plant::var_11`）**：
   - 路由以 **`tier=VERIFIED_IN_SCOPE`** 直接绑定并执行 `atom_L1:determine_trait_dominance_any__trait_7`（`avg_contract=173 tok`）；
   - **首轮 Pass@1 零反馈 5 步直接通关**：`open door to hallway` → `go to hallway` → `open door to greenhouse` → `go to greenhouse` → `focus on blue box`（对应新变体显性目标箱）！

---

## 三、主线实录 B：多阶段组合工作流 + 跨题子技能复用 + 递归物理切片救活（`find-plant::var_0 → var_119 → var_149` & 探针 `find-living-thing::var_29`）

1. **多阶段拆分与逐段公开证据验收（`sw::train::find-plant::var_0`）**：
   - 原任务：`"Your task is to find a(n) plant. First, focus on the thing. Then, move it to the red box in the kitchen."`
   - V9.4 拆分（2 段，前段输出满足后段入口）：
     - `Stage 0` (`info_query`, `focus(plant)`): `I="initial state"` → `O="agent has focused on the plant"` → `J="public obs confirms focus on plant"`；
     - `Stage 1` (`state_change`, `move(plant -> red box)`): `I="agent has focused on the plant"` → `O="plant is in the red box in the kitchen"` → `J="public obs confirms plant in red box"`；
   - 首轮 12 步 Pass@1 逐段验收：`Stage 0 [1..2] achieved=True` → `Stage 1 [3..12] achieved=True (ev="You move the pea plant to the red box.")`；
   - **入库与门禁**：
     - `atom_L0:focus_plant_1`（Gate S `1/1`, Gate A `1/1`）：`['if plant is not in current room: go to the room containing the plant', 'if plant is visible in current room: focus on the plant']`；
     - `atom_L0:move_plant_to_red_box_2`（Gate S `1/1`, Gate A `1/1`）；
     - 组合工作流 **`wf_L0:move_plant_red_box_9`**（显式串联 `Stage 1 [focus] -> return_spec feeds Stage 2 [move]`，附带轨迹证据 ID `['batch_p1_f2b14d2916']` 的跨阶段 `Pitfall`）。
2. **后续多题连续真复用**：
   - Batch #2 **`find-plant::var_119`**（换目标为 `purple box in the workshop`）：Stage 0 **直接命中复用 `atom_L0:focus_plant_1`**，**10 步 Pass@1 通关**；
   - Batch #3 **`find-plant::var_149`**（起始于 `foundry` 跨两房）：Stage 0 **再次命中复用 `atom_L0:focus_plant_1`**，**12 步 Pass@1 通关**！
3. **Depth 2→3→4 递归物理切片 + Role 4 审校救活（探针 `sw::train::find-living-thing::var_29`）**：
   - 首轮 (`probe_19741b2b71`, 45 步超时)：`Stage 0 [1..1]` 1 步达标（`ev="You focus on the blue jay egg."`），**首个失败段定位在 `Stage 1 [2..45]`**（在 workshop 乱拾 `green light bulb`）；
   - **M2 递归物理切片轨迹**：`Depth 2: [2,45]→[2,22]` → `Depth 3: [2,22]→[2,10]` → `Depth 4: [2,10]→[2,5]`（收敛至 4 步原子故障片！）；`checked_vs_unchecked` = `34` 已查 vs `313` 未查；Role 4 精准拦截 `contradicts_prior_completed`（防止要求重做已通的 Stage 0）；
   - **下轮靶向修复（`probe_m2_731a9ff13a`）**：**18 步精准救活通关**（`purple box (containing a blue jay egg)`）！

---

## 四、显微镜诚实亮底：SW V9.4 仍观察到的 2 处待精修微瑕
1. **M2 安全退化兜底未过滤致命终结动作前缀**：在 `boil::var_0` 与 `find-living-thing::var_0` 中，Role 4 二次打回退化至 `BuildGroundedFallbackFromFactTable` 时，避重候选里未剔除 `fatal_terminating_action.action_prefix`，导致兜底提示包含 `focus on art studio`，诱发下轮早死（几行通用过滤即可彻底根治）。
2. **部分泛化 `L1` 流程文本仍残留局部修饰词**：`atom_L1:determine_trait_dominance_any__trait_7` 虽已泛化 `dominant trait box / recessive trait box`，但条件句中仍残留首题具体性状短语 `tall plant height`；需在多轨迹归纳时加强修饰槽去具体化检查。
