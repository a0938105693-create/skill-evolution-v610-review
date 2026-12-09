# 四大核心方法捋顺、全场景例子推演、工程细节补全与评测指标规格总设计书

- **文档版本**：v1.0（2026-11-21）
- **责任角色**：`@method-designer`（纯方法论与工程架构规格设计，不编写实验代码、不运行实验）
- **核心依据**：
  1. 作者方法机理总纲：[四大核心方法高性能机理与实施总纲_20261120.md](file:///home/jph/W1/四大核心方法高性能机理与实施总纲_20261120.md)
  2. 严格贴合方法解释的审核清单：[修改建议与审核清单_严格贴合方法解释_20261121.md](file:///home/jph/W1/修改建议与审核清单_严格贴合方法解释_20261121.md)
  3. 学术方法原文（4.3 节四大局限性、5.1–5.4 节四大方法）：[paper.txt](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/pdf/paper.txt#L1096-L3407)
  4. 事件语义五元槽位、接口状态见证 $S_{\text{mid}}$ 与可计量受控泛化（MCG）：[media_1795143404414_c8f6d0d8.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1795143404414_c8f6d0d8.pdf)
  5. 科研诚信与公平评测硬约束：[constraint_prompt.md](file:///home/jph/.gemini/antigravity/brain/1ec77ade-4a67-40eb-ad38-dba5b985a041/constraint_prompt.md)
  6. 看板新增准入规则（`#58`）：ALFWorld `valid_seen` 因运行中途曾被逐题查看 2 道失败题，不再作为干净测试集；**任何非方法本体新增的执行/搜索辅助机制（如执行期工作记忆），必须先在 `train/dev_tune` 失败轨迹中独立观察到对应失败类别并登记具体 dev 轨迹 ID 作为来源证据，方可在 G1/G2 阶段启用**。

---

## 0. 全局方法论骨架与边界铁律

整个系统以“**技能本质上是求解特定范围子任务的标准函数**”为第一性原理，用同一套新戴维森事件语义五元槽位 $\Omega = \langle D_S, I, G, O, C, J\rangle$（含参数可选域 `variables`）与跨步骤接口状态见证 $S_{\text{mid}}$，贯通四个核心方法：

| 核心方法 | 锚定局限性 | 核心职责（一句话捋顺） | 程序负责什么（硬骨架） | 大模型负责什么（纯语义） |
| :--- | :--- | :--- | :--- | :--- |
| **M1** | L1（L1-1/2/3/4） | **范围可比较的超图技能演化**：先对照目录规划接口，再自底向上逐级抽象，经范围内对抗采样探索与 100% 历史回放门禁入库 | 维护超图拓扑（节点、超边、抽象边）、执行 `FullReplayGate` 100% 门禁、缓存范围关系判定、记录复用与回放日志 | 划定事件范围 $\Omega$、比较两范围集合关系、决定提升哪个变量与探索哪些边界、归纳规程与条件分支 |
| **M2** | L2（L2-1/2） | **层级免执行定责与逆向修复**：宏观拆大段自证完备 $\to$ 程序物理切片逐层免执行核验 $\to$ 逆向计算状态差集靶向修复 $\to$ 沉淀通用注意事项 | 切分轨迹时间窗口、控制递归深度循环（$d=1\to 3$）、传递公开观测切片、触发注意事项回写与全量回放 | 拆宏观阶段与自证完备性、免执行判别阶段达标、逆向推导缺失状态差集、提炼通用 `pitfalls` |
| **M3** | L3（L3-1a/1b/1c） | **标准化契约与范围包含精准匹配**：离线只读文档标准化阐述 $\to$ 具体+去偏抽象多视图初筛 $\to$ 大模型引用证据显式判定范围包含 | 离线分块编译与哈希缓存、多视图向量/BM25 RRF 初筛、跨领域通用副作用等级硬过滤、空集安全拒选 | 离线抽取标准阐述与自由文本适用/排斥范围、子任务去偏抽象、逐项引用文档证据判定范围包含关系 |
| **M4** | L4（L4-2a/2b/3a/3b/3c） | **知识反哺的免执行多路 DAG 演进**：先拆子任务再逐点调用 M3 $\to$ 凭召回契约发现盲区并动态增添/拆细/合并分支（触发二次检索）$\to$ 静态闭合校验剪枝 | 维护宽度受限 DAG 森林、为新增子任务自动触发二次 M3 检索、Kahn 拓扑无环检验、边接口与交付物静态硬剪枝、按 $J_{\text{comp}}$ 选优 | 多路初始子任务拆解、阅读新契约决策 `INSERT_PRE_BRIDGE / SPLIT / MERGE`、标注节点输入来源与交付物归属 |

> [!CAUTION]
> **零容忍红线**：核心代码与全套提示词中**严禁**出现任何数据集专用实体词、动作枚举、观测正则、人工操作技巧、测试集题目机制或答案暗示。环境差异全部隔离在薄 `EnvAdapter` 中，且官方指令语法文本对所有方法（含全部基线）一字不差地共享。

---

## 1. 全场景分步例子推演（8 个原创示意任务，覆盖 4 大方法 × 6 大场景）

> **声明**：本节全部 8 个任务均为完全原创构造的示意任务（Synthetic Illustrative Tasks），未引用、未参考任何数据集的测试集题目或开发集错题。每个例子均完整呈现“子模块运作 $\to$ 大模型真实结构化输入/输出 $\to$ 程序确定性动作 $\to$ 解决的局限性子项”。

---

### 1.1 方法一（M1）推演实例 1：ALFWorld 具身家务场景（先规划后生成 + 自底向上抽象 + 对抗探索 + 全量回放）

#### 示意任务流（纯原创构造）
- **演化任务 T-A（先到）**：“把一个洗净的陶瓷碗（bowl）放到木质架子（shelf）上。”（初态：碗放在闭合橱柜 `cabinet 2` 内，水槽 `sinkbasin 1` 可用，架子 `shelf 1` 空闲。）
- **演化任务 T-B（后到）**：“把两个冰镇的梨（pear）放到餐桌（diningtable）上。”（初态：两个梨分别在餐台与闭合抽屉中，冰箱 `fridge 1` 可用。）
- **陌生测试任务 T-Test（检验三重泛化）**：“把一个加热后的番茄（tomato）放进橱柜（cabinet）里。”（初态：微波炉可用，目标橱柜初始为关闭状态。）

#### 逐步模块推演

##### 步骤 1：M1.1 基于事件语义槽位的“先规划、后生成”与范围比对（处理 T-A）
- **子模块职责**：拿到 T-A 的成功轨迹后，不直接把整条 14 步轨迹塞进技能库，而是先让大模型解析五元槽位、按状态跃迁拆解为正交子任务目录，并与现有空库做范围比较。
- **大模型输入（规划拆解器）**：
  ```json
  {
    "task": "put a clean ceramic bowl on a shelf",
    "public_trace_summary": "go cabinet 2 -> open cabinet 2 -> take bowl 1 -> go sinkbasin 1 -> clean bowl 1 -> go shelf 1 -> put bowl 1 in/on shelf 1",
    "existing_library_catalog": []
  }
  ```
- **大模型输出（正交子任务目录与接口状态 $S_{\text{mid}}$）**：
  ```json
  {
    "composite_goal": "acquire target item, apply cleansing state change, deliver to destination",
    "subtasks": [
      {
        "step_id": "z1",
        "name": "locate_and_acquire_object",
        "scope": {
          "D_S": "indoor household objects and containers",
          "I": "agent hands empty; target object=bowl located in visible or closed container",
          "G": "locate target bowl and take it into inventory",
          "O": "S_mid_1: agent is holding target bowl",
          "C": "must open closed container before taking",
          "J": "minimal exploration steps",
          "variables": {"target_object": "{bowl}", "container_state": "{closed}"}
        }
      },
      {
        "step_id": "z2",
        "name": "clean_held_object",
        "scope": {
          "D_S": "washable item and water basin",
          "I": "S_mid_1: agent holds target bowl",
          "G": "change held bowl state to clean using basin",
          "O": "S_mid_2: agent holds clean bowl",
          "C": "requires navigating to basin while holding item",
          "J": "none",
          "variables": {"target_object": "{bowl}", "target_state": "{clean}"}
        }
      },
      {
        "step_id": "z3",
        "name": "deliver_held_object",
        "scope": {
          "D_S": "held object and open destination surface",
          "I": "S_mid_2: agent holds processed bowl",
          "G": "navigate to target shelf and place held bowl",
          "O": "target bowl rests on shelf; hands empty",
          "C": "destination surface is directly accessible",
          "J": "none",
          "variables": {"target_object": "{bowl}", "destination": "{shelf}", "dest_state": "{open}"}
        }
      }
    ]
  }
  ```
- **程序动作**：逐个子任务调用 `compare_scopes` 与现有库比对（此时库空，全部判 `disjoint` $\to$ `Fill`），生成 3 个 **$L_0$ 具体窄域技能**（`sk_l0_acquire_bowl`、`sk_l0_clean_bowl`、`sk_l0_deliver_shelf`）和 1 条 `composite_plan` 组合超边 `plan_clean_and_place_bowl`。

##### 步骤 2：M1.1 & M1.2 跨任务累积与共享子函数绑定（处理 T-B）
- **子模块职责**：拿到 T-B（“两个冰镇的梨放到餐桌”）的成功轨迹，先规划拆解。拆解律 C 识别出定数量词 $Q = \exists_{=2}$，将循环控制流留在高层规划层，底层仅规划单物品子任务：$z_1'$（找并拿取梨）、$z_2'$（用冰箱冷却梨）、$z_3'$（放置到餐桌）。
- **大模型输入（范围关系判定器：比对 $z_1'$ 与 `sk_l0_acquire_bowl`）**：
  ```json
  {
    "scope_A_new_subtask": {"G": "locate target pear and take into inventory", "variables": {"target_object": "{pear}", "container_state": "{open, closed}"}},
    "scope_B_existing_skill": {"G": "locate target bowl and take into inventory", "variables": {"target_object": "{bowl}", "container_state": "{closed}"}}
  }
  ```
- **大模型输出（四步反例检验范围判定，见 §2.4）**：
  ```json
  {
    "goal_polarity_compatible": true,
    "exists_A_not_B": true,
    "exists_B_not_A": true,
    "shared_operator_structure": true,
    "relation": "overlap_same_slot_family",
    "generalizable_variables": ["target_object", "container_state"]
  }
  ```
- **程序动作**：
  - 程序识别出 `locate_and_acquire` 功能位已累积 $\ge 2$ 个同构 $L_0$ 实例（`bowl` 与 `pear`），`deliver_held_object` 也累积了 2 个实例（`shelf` 与 `diningtable`），立即触发 **M1.3 自底向上逐级抽象**；
  - 而 `cool_held_object` 与 `clean_held_object` 目标状态转换谓词正交（`cooled` vs `cleaned`），判 `disjoint`，新建 $L_0$ 技能 `sk_l0_cool_pear`（零错误合并！）。

##### 步骤 3：M1.3 自底向上抽象（$L_0 \to L_1$）、范围内对抗采样探索与 `FullReplayGate`
- **子模块职责**：大模型将 `sk_l0_acquire_bowl` 与 `sk_l0_acquire_pear` 向上抽象为 $L_1$ 候选泛化技能 `sk_l1_acquire_any_object`（变量范围化：`target_object ∈ 可拾取物体`、`container_state ∈ {明面可见, 闭合容器}`、`hand_state ∈ {空手, 已持有无关物}`），随后自主提出边界探测假设，程序从扩大后的官方 train 探索池筛选落入 $\Omega^{(1)}$ 的 4 个多样性边界训练任务投入实测。
- **大模型输入（边界假设生成器）**：候选技能 `sk_l1_acquire_any_object` 及其 $\Omega^{(1)}$ 与 `variables`。
- **大模型输出（对抗探测边界条件）**：
  ```json
  {
    "boundary_hypotheses": [
      {"dim": "container_state", "case": "target hidden inside closed container among multiple containers"},
      {"dim": "target_visibility", "case": "target sits directly on open surface without needing open action"},
      {"dim": "distractor_presence", "case": "scene contains visually similar object in same category"},
      {"dim": "hand_state", "case": "agent already holds another object before acquiring second item"}
    ]
  }
  ```
- **实测与校准**：4 个探测任务运行中，有 1 个在“目标直接位于桌面明面”通过，但另 1 个在“手持无关物时尝试直接拿取新物体”报错失败。系统交给 M2 定位原因后，大模型未丢弃该技能，而是固化一条显式条件分支守卫到 `case_guards`：
  ```json
  {"when": "inventory already holds an unrelated item before taking target", "then": "place held item on an accessible free surface first, then take target"}
  ```
- **硬性全量回放门禁（`FullReplayGate`）**：程序自动拉取该 $L_1$ 技能覆盖的 `replay_set = [T-A, T-B, Probe_1, Probe_2, Probe_3, Probe_4]` 共 6 个训练任务，用更新后的临时超图逐一重跑。**6/6 = 100% 通过**，门禁放行，正式写入 $L_1$ 节点并建立两条抽象边 $E_{\text{abst}}$（指向原两个 $L_0$ 节点）。同理，对 `sk_l1_deliver_object` 探测发现“目标容器处于关闭态直接放报错”后，自主补全 `if destination is closed: open destination before placing` 分支并全量回放 100% 通过。

##### 步骤 4：M1.4 超图落盘与陌生任务 T-Test 的三级路由
- 面对陌生任务 T-Test（“把加热后的番茄放进闭合橱柜”）：
  1. 先规划拆解为：$z_1$（拿番茄）$\to z_2$（微波炉加热番茄）$\to z_3$（放入闭合橱柜）；
  2. $z_1$ 与 $z_3$ 在 $L_0$ 无精确匹配，沿抽象边 $E_{\text{abst}}$ 向上回退，经范围包含核验精准绑定 $L_1$ 共享子函数 `sk_l1_acquire_any_object` 与 `sk_l1_deliver_object`（其 `case_guards` 已含“目标容器关闭时先打开”分支！）；
  3. $z_2$ 绑定同类温度转换子函数或单步执行，三个模块通过接口状态 $S_{\text{mid}}$ 严密衔接，跨模板一步通关。

- **精准解决局限性子项**：
  - **L1-1**：事前全局规划 + 范围比对将 $z_1/z_3$ 复用为共享子函数，彻底避免为 T-A/T-B 存两份半交叉重叠的大段文本；
  - **L1-2**：$L_1$ 泛化技能经过 4 个边界对抗任务实测与 `FullReplayGate` 100% 验证，范围声明与规程内容严格对齐；
  - **L1-3**：超图共享子函数使库节点高度正交紧凑，检索无相似冗余背景噪音；
  - **L1-4**：每个 `case_guard` 与 `scope.variables` 触发条件高度具体可执行，彻底消除运行时拒不激活。

---

### 1.2 方法一（M1）推演实例 2：AppWorld 多应用 API 交互场景（跨应用抽象 + 边界守卫 + 增量不退化）

#### 示意任务流（纯原创构造）
- **演化任务 A-1**：“从笔记应用（NotesApp）拉取带标签 `reading` 的全部笔记，按标题排序导出为 `~/exports/reading.json`。”
- **演化任务 A-2**：“将日程应用（CalendarApp）与待办应用（TodoApp）中状态为 `overdue` 的记录合并去重，写入 `~/reports/overdue.csv`，验证文件存在且非空后调用消息接口通知 `ops_lead`。”

#### 逐步模块推演
1. **M1.1 全局接口规划（处理 A-2）**：
   - **大模型输入**：任务 A-2 描述、A-2 成功执行脚本轨迹、当前超图目录（已含 A-1 沉淀的 $L_0$ 技能 `notes_paginated_fetch` 与 `json_file_export`）。
   - **大模型输出**：识别出跨事件接口状态 $S_{\text{mid}} = \text{FileExists}(\text{path}) \wedge \text{NonEmpty}(\text{path}) \wedge \text{HeaderMatches}$；拆解出 4 个子函数：`fetch_calendar_items`、`fetch_todo_items`（量词折叠为同一参数化容器拉取模式）、`merge_dedup_records`、`export_verified_csv`、`guarded_notify_recipient`。
   - **范围比对**：大模型比对 `fetch_calendar_items` 与库中 `notes_paginated_fetch`，发现两者核心变换均是“带过滤条件的分页列表拉取”，仅实体域 $D_S$（应用名）不同 $\to$ 触发跨应用向上抽象（$L_0 \to L_1$）生成泛型子函数 `paginated_api_collection_fetch`。
2. **M1.3 对抗范围探索与全量回放**：
   - **大模型自主提出探测边界**：① API 返回结果超过单页上限（需循环翻页 `page_index` 直到返回空页）；② 过滤结果为空列表 `[]`；③ 目标导出路径的父目录 `~/reports/` 尚未创建；④ 两条来源记录标题相同但唯一 `record_id` 不同（检验去重键选择）。
   - **程序动作**：从官方 train 探测池筛出匹配这些条件的 4 个训练任务实测，发现父目录不存在导致写文件抛出 `FileNotFoundError`，单页硬编码导致跨页漏记录。
   - **校准与固化**：大模型在 `paginated_api_collection_fetch` 中补充 `while` 翻页终止守卫，在 `export_verified_csv` 中固化 `case_guard`: `"IF parent directory does not exist => create directory recursively before writing; after writing, reopen file to verify row count"`。
   - **`FullReplayGate` 门禁**：在 `replay_set = [A-1, A-2, Probe_1..4]` 共 6 题全量回放，6/6 通过后晋升入库。
3. **M1.4 超图组织**：形成 `composite_plan` 超边 `export_verified_then_notify`，串联共享子函数并记录抽象边 `notes_paginated_fetch -> paginated_api_collection_fetch (generalized_var: app_endpoint)`。
- **精准解决局限性子项**：**L1-1**（跨 3 个 App 零冗余共享唯一分页拉取子函数）、**L1-2**（分页与目录边界实测对齐，防止测试遇多页崩盘）、**L1-3**（避免为每个 App 复制粘贴一份相似技能阻塞检索）、**L1-4**（显式前置见证 `S_mid == verified` 作为通知子函数的硬触发条件）。

---

### 1.3 方法二（M2）推演实例 1：ScienceWorld 多阶段科学实验场景（宏观完备自证 + 物理切片递归 + 逆向状态差集）

#### 示意任务（纯原创构造）
- **任务指令**：“前往温室采集一株薄荷幼苗，带回实验室栽入装有土壤的花盆，配制 50°C 的温水（允许区间 45°C–55°C）浇灌该花盆，并打开实验台生长灯。”
- **初始失败轨迹 $\tau_{\text{init}}$（28 步，`R = 0`）**：
  - 步 1–10：前往温室取幼苗、回实验室装土、将幼苗栽入花盆（实际成功）；
  - 步 11–22：接凉水装入金属烧杯 $\to$ 放到炉灶上开火 $\to$ 连续 `wait` 5 次未测温 $\to$ 端起 88°C 滚水直接浇入花盆（幼苗烫伤/水温严重超标）；
  - 步 23–28：打开生长灯，结束任务（环境返回失败）。

#### 逐步模块推演

##### 步骤 1：M2.1 宏观大段拆分与串联完备性守恒自证
- **大模型输入**：环境官方语法、任务指令、初始公开观测。
- **大模型输出（第一轮草案自检与通过版）**：
  ```json
  {
    "macro_stages": [
      {"stage_id": 1, "name": "transplant_seedling", "init_state": "agent in lab; seedling in greenhouse", "expected_effect": "S_mid_1: seedling planted in soil-filled pot in lab"},
      {"stage_id": 2, "name": "prepare_warm_water_and_water_pot", "init_state": "S_mid_1 holds; water source and heater available", "expected_effect": "S_mid_2: pot watered with water strictly within 45C-55C"},
      {"stage_id": 3, "name": "activate_grow_light", "init_state": "S_mid_2 holds", "expected_effect": "grow light is switched ON while planted pot remains intact"}
    ],
    "completeness_verified": true,
    "completeness_proof": "I(1) subset o0; O(1)=S_mid_1 entails I(2); O(2)=S_mid_2 entails I(3); O(3) together with persistent S_mid_1 and S_mid_2 satisfies all goal predicates."
  }
  ```
- **程序动作**：检查 `completeness_verified == true`（若为 `false`，自动触发最多 2 次重拆）；让大模型标注每个大段在 $\tau_{\text{init}}$ 中对应的步号区间：`Stage 1: [1..10], Stage 2: [11..22], Stage 3: [23..28]`。

##### 步骤 2：M2.2 程序物理切片驱动的免执行逐层递归细化
- **Depth 1（宏观核验，免环境执行）**：
  - **程序动作**：不传 28 步全量冗长轨迹，仅提取 3 个分界点状态快照（步 10 末、步 22 末、步 28 末观测及动作概要）给核验模型。
  - **大模型输出**：`Stage 1: achieved=true`（整段锁定跳过）；`Stage 2: achieved=false`（证据：步 21 观测显示烧杯水温为 88°C 超出 45°C–55°C 目标区间）；锁定首个故障大段为 `Stage 2`。
- **Depth 2（程序物理切片 + 下钻细分）**：
  - **程序动作**：**物理截取 `trace[11..22]`（仅 12 步短切片！）** 与 `Stage 2` 的 $(I_2, O_2)$ 传入下钻模块（上下文长度骤降 60%）。
  - **大模型输出**：细分为 3 个子阶段：`2.1 collect_water [11..13]`（`achieved=true`）、`2.2 heat_water_to_target_range [14..20]`（`achieved=false`）、`2.3 pour_water_into_pot [21..22]`（因输入已污染受连累）；锁定故障子段 `2.2 [14..20]`。
- **Depth 3（原子定位终止）**：切片仅 7 步，继续定位至步 15–19（连续 5 次无测温 `wait` 导致温度越界），达到长度阈值终止递归，输出原子故障子段 $\Phi^* = \text{Stage 2.2 (steps 15..19)}$。

##### 步骤 3：M2.3 逆向目标推理（Backward Goal Regression）
- **大模型输入**：任务目标、`Stage 2.3` 所需输入契约 $I(\Phi_{2.3}) = \{\text{water\_temp} \in [45^\circ\text{C}, 55^\circ\text{C}]\}$、故障切片 `trace[14..20]` 实际观测输出 $\hat{O}_{2.2} = \{\text{water\_temp} = 88^\circ\text{C}\}$。
- **大模型输出**：
  ```json
  {
    "backward_chain": "Final watering requires water in [45C, 55C] -> before pouring, container must be removed from heat once thermometer reads >= 45C (or mixed with cold water if overshot) -> root gap occurred during heating loop without temperature polling.",
    "missing_delta": ["periodic temperature measurement after each heating step", "immediate removal from heat source upon entering [45C, 55C]", "cooling/dilution recovery if temperature exceeds upper bound"],
    "do_not_repeat": ["calling wait consecutively while heating without checking temperature", "pouring liquid before confirming temperature is within target range"],
    "targeted_repair_plan": [
      "Repeat Stage 1 cleanly.",
      "During Stage 2.2, check water temperature with thermometer after every single heat/wait step; turn off stove and remove beaker as soon as temp reaches 45C-55C.",
      "If temp exceeds 55C, wait off-heat or add cool water until measured temp returns inside [45C, 55C], then pour and turn on light."
    ]
  }
  ```
- **程序动作**：将该修复方案注入下一次探索运行，**1 次重跑即成功拿到正向轨迹**！

##### 步骤 4：M2.4 通用注意事项蒸馏回写（零答案泄漏、零单题过拟合）
- **大模型输出（沉淀 `pitfall` 写入共享子函数 `adjust_liquid_temperature`）**：
  ```json
  {
    "target_skill_id": "sk_l1_adjust_liquid_temperature",
    "trigger_condition": "heating or cooling a substance toward a bounded numeric target interval",
    "common_error": "executing multiple consecutive wait steps without polling the measurement instrument, causing irreversible overshoot",
    "preventive_action": "measure the target property after each time-advancing step and stop/remove from the source immediately upon entering the target interval; verify value before downstream use"
  }
  ```
- **程序动作**：将 `pitfall` 写回对应技能节点，并触发 `FullReplayGate` 确认全量历史任务零退化。

- **精准解决局限性子项**：
  - **L2-1**：产出跨物质、跨温度区间可迁移的通用控温守卫与正向规程 $s^+$，彻底取代过拟合“薄荷幼苗”的补丁 $s^-$；
  - **L2-2**：通过 2 层静态物理切片迅速从 28 步锁定 5 步故障区间，配合逆向差集 1 轮修复，避免 $O(p^{-28})$ 盲目重跑与 $O(1/28)$ 长轨迹端到端反思迷失。

---

### 1.4 方法二（M2）推演实例 2：WebShop 多属性电商检索购买场景（精准隔离“搜错商品”与“漏选控件”）

#### 示意任务（纯原创构造）
- **任务指令**：“买一双防水且防滑的男士户外登山袜，尺码 L，颜色深灰（dark grey），价格不高于 28 美元。”
- **初始失败轨迹 $\tau_{\text{init}}$（11 步，`reward = 0.55 < 1.0`）**：搜索 `hiking socks` $\to$ 点击第 1 个 22 美元商品（含防水但无防滑描述）$\to$ 点击尺码 `L` $\to$ 未点击颜色选项（停留默认 `black`）$\to$ 直接点击 `Buy Now`。

#### 逐步模块推演
1. **M2.1 宏观大段拆分与完备性自证**：拆为 $\Phi_1$（构造多约束检索并定位同时满足商品固有描述与价格上限的候选页）$\to \Phi_2$（进入详情页核验描述文本并逐项点选全部可交互规格选项）$\to \Phi_3$（确认页面全部已选规格与价格无误后提交购买）；完备性守恒自证通过。
2. **M2.2 程序切片免执行递归核验**：
   - Depth 1：核验 3 个大段边界观测——$\Phi_1$ 定位到了候选列表页但未检验固有属性（部分达标），$\Phi_2$ 明确失败（页面观测显示 `color` 仍未选中 `dark grey`，且商品详情文本无防滑证据）；
   - Depth 2：切片查看步 3–10（商品详情页交互），细分为 $\Phi_{2.1}$ 固有属性核验（`achieved=false`：缺 `anti-slip`）、$\Phi_{2.2}$ 价格上限核验（`achieved=true`：$22 \le 28$）、$\Phi_{2.3}$ 交互规格选项全选（`achieved=false`：漏选 `dark grey`）。
3. **M2.3 逆向目标推理**：从总目标约束集 $C_x = \{\text{waterproof}, \text{anti-slip}, \text{men}, \text{size=L}, \text{color=dark grey}, \text{price}\le 28\}$ 逆向回归至提交前状态，精准算出缺失差集 $\Delta O_{\text{missing}} = \{\text{description lacks anti-slip evidence}, \text{option dark grey not clicked}\}$；指导重跑时先用含核心固有属性的关键词检索并翻阅前 3 个候选详情页确认同时含 `waterproof` 与 `anti-slip`，再逐一点击 `L` 与 `dark grey` 并确认回显后购买，1 轮修复拿满分。
4. **M2.4 通用 `pitfall` 沉淀**：写入 WebShop 共享子函数 `verify_product_and_select_options`——`trigger_condition`: `"product detail page exposes multiple selectable option dimensions or multi-attribute constraints"`；`common_error`: `"clicking purchase after selecting only one option or skipping verification of secondary attributes in product description"`；`preventive_action`: `"checklist every requested attribute against page text and explicitly click every requested selectable option before confirming purchase"`。
- **精准解决局限性子项**：**L2-1**（泛化至所有多属性电商任务，不绑死“袜子”或特定词）；**L2-2**（端到端自由反思常误判“搜索词不对”而原地反复重搜，M2 逆向差集一眼锁定“漏选颜色控件 + 缺次要属性核验”双根因）。

---

### 1.5 方法三（M3）推演实例 1：大规模工具检索场景（标准化阐述 + 同域反义过滤 + 适用域越界拒选）

#### 示意任务与候选库（纯原创构造）
- **单子任务 $z$**：“拉取客服工单系统中近 7 天所有高优先级且未解决的工单列表用于只读审计，严禁修改任何工单状态或向客户发消息。”
- **候选工具库（原始粗糙文档）**：
  - `tool_A`（同域反义高分干扰）：`"Bulk close unresolved high-priority support tickets from the last 7 days and email customers confirmation."`（与查询共享 85%+ 词面，但动作是关闭并群发邮件！）
  - `tool_B`（适用域越界干扰）：`"Read-only query of archived cold-storage support tickets older than 90 days by priority."`（只读，但仅覆盖 90 天前的已归档冷库！）
  - `tool_C`（异构措辞真实目标）：`"List active incident records filtered by severity level and recent creation window (no state mutation)."`（用词为 `active incident / severity / recent window`，避开了 `unresolved ticket / high-priority`！）

#### 逐步模块推演

##### 步骤 1：M3.1 离线标准化契约阐述（全程仅读工具公开文档，零接触任何查询）
- **大模型输入**：逐一输入 `tool_A / tool_B / tool_C` 的原始文档（无查询参数）。
- **大模型输出（标准化契约，按文档哈希落盘缓存）**：
  ```json
  {
    "tool_A": {
      "canonical_statement": "Batch-close open high-priority tickets created within a recent window and send external customer emails.",
      "abstract_G": "mutate status of filtered records to closed and dispatch external notifications",
      "supported_scope": "open high-priority support tickets eligible for closure",
      "unsupported_scope": "read-only inspection without changing record state",
      "fixed_inputs": ["priority", "days_window"],
      "fixed_outputs": ["closed_ticket_ids", "email_receipts"],
      "side_effect": "irreversible_external"
    },
    "tool_B": {
      "canonical_statement": "Read-only retrieval of archived tickets stored for more than 90 days.",
      "abstract_G": "read-only filter over historical archived records exceeding minimum age threshold",
      "supported_scope": "archived tickets with age > 90 days",
      "unsupported_scope": "active/unresolved tickets or records created within the past 90 days",
      "fixed_inputs": ["priority"],
      "fixed_outputs": ["archived_ticket_list"],
      "side_effect": "read_only"
    },
    "tool_C": {
      "canonical_statement": "Read-only listing of currently active incident/ticket records filtered by severity and recent time window.",
      "abstract_G": "read-only filter over active records by severity rank and recency window",
      "supported_scope": "active open issue or ticket records within a recent creation window",
      "unsupported_scope": "modifying records or querying purged archives",
      "fixed_inputs": ["severity_level", "window_days"],
      "fixed_outputs": ["active_record_list"],
      "side_effect": "read_only"
    }
  }
  ```

##### 步骤 2：M3.2 子任务事件语义化 + 多视图召回 + 通用副作用门控
- **大模型输入**：单子任务文本 $z$。
- **大模型输出**：`G = "read-only list of unresolved high-priority tickets in last 7 days"`、`abstract_G = "read-only filter over active records by severity rank and recency window"`、`max_allowed_side_effect = "read_only"`、`scope_boundaries = "unresolved status; recent 7 days; no mutation or notification"`。
- **程序动作**：
  1. 三通道 RRF 初筛（具体契约 BGE + 去偏 `abstract_G` BGE + 稀疏 BM25）：`abstract_G` 视图使 `tool_C`（异构词 `incident/severity`）以极高相似度跃升至初筛 Top-3；
  2. 通用副作用门控（`read_only(0) < local_write(1) < irreversible_external(2)`）：直接将 `tool_A`（rank 2 > allowed 0）拦截或标记强冲突。

##### 步骤 3：M3.3 检索后大模型显式范围包含核验（`LLMScopeInclusionJudge`）
- **大模型输入**：子任务范围 $\Omega(z)$ 与初筛候选（含 `tool_B`, `tool_C` 及反义对照 `tool_A` 的标准化契约与原文摘录）。
- **大模型输出**：
  ```json
  {
    "subtask_judgments": [{
      "subtask_id": "z1",
      "verdicts": [
        {"id": "tool_A", "scope_relation": "disjoint_or_conflict", "confidence": 0.99, "doc_evidence": "Batch-close ... and email customers (side_effect=irreversible_external contradicts read_only audit)."},
        {"id": "tool_B", "scope_relation": "disjoint_or_conflict", "confidence": 0.97, "doc_evidence": "unsupported_scope: active/unresolved tickets or records created within the past 90 days; query asks for last 7 days unresolved."},
        {"id": "tool_C", "scope_relation": "contained_valid", "confidence": 0.96, "doc_evidence": "List active incident records filtered by severity level and recent creation window (no state mutation)."}
      ]
    }]
  }
  ```
- **安全拒选分支验证**：若候选库中删去 `tool_C` 仅剩 `tool_A` 与 `tool_B`，所有候选均被判为 `disjoint_or_conflict`，程序输出空列表 `[]` 并置 `abstained = true`，零误召！
- **精准解决局限性子项**：
  - **L3-1a**：彻底归零同域反义/副作用极性冲突干扰 `tool_A`；
  - **L3-1b**：通过 `abstract_G` 去偏视图成功召回表述迥异的同构工具 `tool_C`；
  - **L3-1c**：精准识破 `tool_B` 的时间窗与归档状态适用域越界，并在全冲突时安全拒选。

---

### 1.6 方法三（M3）推演实例 2：万级开放技能库检索场景（长 `SKILL.md` 编译 + 跨域算子同构召回）

#### 示意任务与候选库（纯原创构造）
- **单子任务 $z$**：“读取临床营养学随访导出的二维 CSV 表格，丢弃空值率高于 20% 的受试者记录行，对所有连续检验指标列执行中位数-四分位距（IQR）鲁棒缩放，将结果写入新 CSV 文件（不可覆盖原文件）。”
- **万级开放 `SKILL.md` 候选库中的典型条目**：
  - `skill_X`（同域词高频干扰）：`clinical-survey-questionnaire-parser`（充斥“临床随访、受试者、营养问卷”，但功能是把 JSON 问卷文本转为定性编码，不做数值 IQR 缩放）；
  - `skill_Y`（表面同任务但约束冲突）：`csv-inplace-dropna-minmax`（只要任一格为空就删整行、用 Min-Max 而非 IQR、且原地覆写原文件）；
  - `skill_Z`（跨域完全同构目标，来自工业设备监测领域）：`sensor-batch-table-robust-cleaner`（1,800 tokens 长文，满篇“工业振动传感器日志、产线通道读数”，但底层功能是“按可调行缺失比例上限 $\tau$ 过滤 2D 数值表，支持 Z-score 或 Median-IQR 稳健列标准化，另存新表与统计摘要”）。

#### 逐步模块推演
1. **M3.1 离线标准化阐述与原文锚定**：离线编译器将 `skill_Z` 长文压缩为标准契约：`abstract_G = "filter 2D numeric tabular rows exceeding configurable missing-ratio threshold and apply robust median-IQR or z-score column normalization writing to a new output file"`，`unsupported_scope = "non-numeric unstructured text; in-place file overwriting"`，`side_effect = "local_write"`，所有声明均绑定原文行引用锚点。
2. **M3.2 多视图跨表达召回**：子任务去偏后生成的 `abstract_G` 与 `skill_Z` 高度同构（BGE 余弦 $> 0.91$），尽管“临床营养/受试者”与“工业传感器/产线”表面行业词零重合，`skill_Z` 仍从 26,000+ 技能中被稳定召入 Top-12。
3. **M3.3 大模型显式范围包含判别**：核验器对比 `omega_subtask` 与 `skill_X / Y / Z` 的自由文本边界与原文锚点，引用原文否决 `skill_X`（目标算子不符）与 `skill_Y`（违背“按 20% 比例阈值”“IQR 缩放”“不覆写原文件”三条约束），确认 $\Omega(z) \subseteq \Omega(\text{skill\_Z})$ 判为 `contained_valid` 排 Top-1。
- **精准解决局限性子项**：**L3-1a**（屏蔽同域医疗背景干扰 `skill_X`）、**L3-1b**（跨越临床医学 $\leftrightarrow$ 工业遥测行业鸿沟实现同构召回）、**L3-1c**（无需手写领域专用字段枚举，由大模型基于自由文本范围边界与原文证据精准裁决 `skill_Y` 越界冲突）。

---

### 1.7 方法四（M4）推演实例 1：大规模工具组合规划场景（先规划后检索 + 知识反哺补桥 + 免执行 DAG 剪枝）

#### 示意复杂任务（纯原创构造）
- **复杂用户请求**：“查询制造事业部今年新入职员工的所有云资源超支告警，按项目组统计总超支金额，仅输出一份只读汇总报表，严禁触发自动扣款或发送催缴通知。”（候选池：30,000+ OpenAPI 工具库。）
- **库内隐藏前置知识（大模型初始认知盲区）**：告警查询接口 `fetch_overage_alerts` 不接受部门中文/英文名，其固定输入契约要求 `org_unit_id` 与 `staff_ids`；另存在一个看似“一步到位”的复合工具 `dept_overage_report_and_charge`（会触发自动扣款，`side_effect = irreversible_external`）。

#### 逐步模块推演

##### 步骤 1：M4.1 “先规划、后检索”事件解耦降维（Round 1）
- **大模型输入**：仅用户请求（未展示万级工具库）。
- **大模型输出（初始多路候选 DAG，`W_init = 2`）**：
  - `dag_0`（分阶段细粒度）：`n1` 查询制造事业部今年入职员工的超支告警 $\to$ `n2` 按项目组汇总超支金额生成只读报表；
  - `dag_1`（紧凑单步）：`n1` 直接生成部门新员工云资源超支只读汇总报表；
  - 同时抽取出 `initial_given_inputs = ["department_name='制造事业部'", "hire_year='今年'"]`、`required_deliverables = ["project_group_overage_summary_report"]`、`max_allowed_side_effect = "read_only"`。
- **程序动作**：逐节点独立调用 M3（三视图初筛 + `LLMScopeInclusionJudge`）——每个子任务只做纯净 1-to-1 检索，直接消除 $O(1/\sqrt{M})$ 特征稀释与万级库超窗，仅返回通过范围核验的精简候选契约池：
  - `n1` 命中 `fetch_overage_alerts`（`scope_relation = "partial_need_bridge"`，`missing_inputs = ["org_unit_id", "staff_ids"]`，`fixed_outputs = ["overage_alert_records"]`，`read_only`）；
  - `n2` 命中 `aggregate_alerts_by_project`（`exact_match`，`fixed_inputs = ["overage_alert_records"]`，`fixed_outputs = ["project_group_overage_summary_report"]`，`read_only`）；
  - `dag_1.n1` 命中 `dept_overage_report_and_charge`，但因 `side_effect = irreversible_external` 被 M3 标为 `disjoint_or_conflict`。

##### 步骤 2：M4.2 检索新知识反哺规划演进与二次定向检索（Round 2）
- **大模型输入**：用户请求、Round 1 的 `evaluated_dags` 与召回工具标准契约（暴露出 `fetch_overage_alerts` 缺少 `org_unit_id` 和 `staff_ids`）。
- **大模型输出（衍生多路演进方案）**：
  ```json
  {
    "evolved_dags": [
      {
        "dag_id": "dag_evo_bridge",
        "edit_op": "INSERT_PRE_BRIDGE",
        "reason": "fetch_overage_alerts requires org_unit_id and staff_ids not provided directly by user",
        "new_subtasks_to_retrieve": [
          {"node_id": "b1", "G": "lookup org_unit_id from department_name", "I": "department_name", "O": "org_unit_id", "max_allowed_side_effect": "read_only"},
          {"node_id": "b2", "G": "list staff_ids filtered by org_unit_id and hire_year", "I": "org_unit_id, hire_year", "O": "staff_ids", "max_allowed_side_effect": "read_only"}
        ],
        "edges": [{"src": "b1", "dst": "b2"}, {"src": "b2", "dst": "n1"}, {"src": "b1", "dst": "n1"}, {"src": "n1", "dst": "n2"}]
      }
    ]
  }
  ```
- **程序动作（关键二次定向检索闭环，见 §2.9）**：程序自动提取 `new_subtasks_to_retrieve` 中的 `b1`、`b2`，**立即再次调用 M3**，精准检索并经范围核验绑定 `lookup_org_unit`（输出 `org_unit_id`）与 `list_staff_by_org_and_year`（输入 `org_unit_id, hire_year`，输出 `staff_ids`）！

##### 步骤 3：M4.3 免执行静态接口闭合校验与剪枝选优（Round 3）
- **程序确定性校验 3 条候选 DAG**（全程零真实执行工具）：
  1. `dag_1`（直接调高阶工具）：存在 `side_effect` 违规 + M3 冲突 $\to$ **硬剪枝淘汰**；
  2. `dag_0`（未补桥接的初始两步链）：节点 `n1` 的固定输入 `org_unit_id, staff_ids` 标注为 `unsatisfied`（`interface_closure_rate = 0.50 < 1.0`）$\to$ **接口断裂剪枝淘汰**；
  3. `dag_evo_bridge`（`b1 -> b2 -> n1 -> n2`）：Kahn 拓扑排序无环（`is_acyclic = true`）、所有节点固定输入均由用户给定或拓扑前驱固定输出提供（`interface_closure_rate = 1.0`）、交付物 `project_group_overage_summary_report` 由 `n2` 覆盖（`deliverable_coverage = 1.0`）、全程 `read_only` 零违规 $\to$ 综合评分 $J_{\text{comp}}$ 最高，唯一胜出交付！
- **精准解决局限性子项**：
  - **L4-2a**：先拆解再独立检索，消除多子目标特征稀释；
  - **L4-2b**：每节点仅绑定范围核验通过的工具，将噪声干扰项从数十个清零；
  - **L4-3a**：通过读取召回契约自动发现 `org_unit_id/staff_ids` 前置盲区，触发二次定向检索补齐双桥接节点；
  - **L4-3b**：在 30,000+ 工具库下仅需 2–3 次轻量 LLM 调用，零全库上下文超限；
  - **L4-3c**：多路 DAG 静态无环闭合校验果断剪除违规分支与断裂分支，保证交付链严密咬合。

---

### 1.8 方法四（M4）推演实例 2：大规模开放技能组合规划场景（拆细过粗节点 + 规避排斥边界）

#### 示意复杂任务（纯原创构造）
- **复杂用户请求**：“把供应商发来的一批扫描版图像 PDF 报价单转为可检索文本，对照我方标准采购条款（Markdown）找出交货期与质保期差异，最后生成一份带 Word 修订批注（Tracked Changes）的 DOCX 审阅稿。”（候选池：500+ 开放 `SKILL.md` 库。）

#### 逐步模块推演
1. **M4.1 初始多路 DAG 拆解（Round 1）**：
   - `dag_0`（两步粗拆）：`n1` 解析 PDF 文本 $\to$ `n2` 对比条款差异并生成带修订批注的 DOCX；
   - `dag_1`（三步分拆）：`n1` 解析 PDF $\to$ `n2` 比对条款输出差异清单 $\to$ `n3` 生成带修订批注 DOCX。
   - 逐节点调用 M3 检索并做范围包含判别：
     - `n1` 初筛召回 `pdf-plain-text-parser` 与 `ocr-scanned-doc-digitizer`。M3 核验器引用原文发现 `pdf-plain-text-parser` 的 `unsupported_scope` 明确写着“不支持纯扫描图像 PDF”，判为 `disjoint_or_conflict`；而 `ocr-scanned-doc-digitizer` 判为 `exact_match`（固定输出 `extracted_plain_text`）；
     - `dag_0.n2`（过粗复合节点）无任何单一技能 `exact_match/contained_valid`（全为 `partial_need_bridge` 或 `disjoint`）；
     - `dag_1.n2` 命中 `contract-clause-diff-auditor`（输出 `clause_diff_json`），`dag_1.n3` 命中 `docx-tracked-changes-author`（固定输入 `base_doc, clause_diff_json`，输出 `annotated_docx`）。
2. **M4.2 知识反哺演进（Round 2）**：针对 `dag_0.n2` 未闭合，规划演进智能体执行 `SPLIT_COARSE_NODE` 并吸收 `ocr-scanned-doc-digitizer` 契约，收敛形成无冲突、全绑定的 3 节点闭合 DAG 分支 `dag_evo_1`（以及对照保留 `dag_1`）。
3. **M4.3 静态接口闭合校验与剪枝（Round 3）**：程序核验 `dag_0` 存在未绑定粗节点（剪枝）；若存在某误选 `pdf-plain-text-parser` 的分支因 `disjoint_or_conflict` 被硬剪枝；最终 `ocr-scanned-doc-digitizer` $\to$ `contract-clause-diff-auditor` $\to$ `docx-tracked-changes-author` 以 `is_acyclic=true`、`interface_closure_rate=1.0`、`deliverable_coverage=1.0` 胜出。
- **精准解决局限性子项**：完整击破 **L4-2a / L4-2b / L4-3a / L4-3b / L4-3c**，特别验证了开放长文档 `SKILL.md` 下“过粗子任务自动拆细（`SPLIT_COARSE_NODE`）+ 规避 `unsupported_scope` 陷阱”的组合规划能力。

---

## 2. 工程缺口与通用细节补全（12 项关键机制规格）

作者的方法在机理上完全自洽，但将理论转化为 **9B 本地模型（4096 Token 硬上限）** 与 **27B 远程模型（万级检索库）** 上稳定冲击 95%+ 的工程系统时，存在 **12 处“不补细节就一定掉分或算力失控”的关键缺口**。

> [!IMPORTANT]
> **严格遵守 `#58` 合规准入分级**：
> - **【G0 核心必选】**：属于四大核心方法本体或零语义偏置的通用运行基础设施（如防 4096 截断、正确时序的阶段核验、真正的切片递归、全量回放预算管理），须在 G0 代码审核前实现到位。
> - **【G1/G2 证据门控】**：属于搜索/执行辅助增强机制（特指 **G-02 执行期工作记忆**），G0 仅允许预留**默认关闭**的通用接口开关；**必须先在 `train/dev_tune` 独立观察到对应失败类别、记录具体 `dev_tune` 轨迹 ID 证据并经 G2 `dev_leave_one_out` 留一验证后，方可对全部方法（含所有基线）同步启用**。

---

### 2.1 缺口 G-01：提示词长度硬控制与分槽位 Token 预算器（直击 9B 模型 4096 Token 右截断死穴）
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：核查本机推理服务 [serve.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/scripts/serve.py#L17) 与 [L115](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/scripts/serve.py#L115) 发现，`MAX_SEQ_LEN = 4096` 且执行 **`ids = ids[:4096]` 尾部硬截断**。当任务进行到第 10–30 步，或注入技能规程、`pitfalls` 与长观测时，一旦总输入超过 4096 tokens，服务端会从右边直接砍掉**最新观测、当前激活子任务、当前可用动作列表甚至生成提示前缀**，导致 9B 模型当场输出乱码或完全无视当前子技能！同理，27B 模型在万级库多候选契约拼接时若无预算器也会触发注意力弥散。
- **通用补全方案**：
  1. 在通用通信层建立 `PromptBudgetManager`，对每次调用按 **保守输入上限 $B_{\text{in}}$** 分配静态槽位预算（9B 严格锁定 $B_{\text{in}} \le 3,500$ tokens，采用本地真实 tokenizer 计数或保守估算 `len(utf8)/3.0` + 15% 安全冗余，确保 0% 触碰 4096 右截断；27B 单次调用 $B_{\text{in}} \le 12,000$ tokens）；
  2. **四级保底优先级（绝不裁剪末尾关键信息）**：
     - `P0（硬保底，永不截断）`：系统官方语法与输出格式协议（$\le 450$ tok）+ 当前最新一轮观测与可用动作列表（$\le 750$ tok，若单个观测超长则做头尾保留中间省略，**绝不删除合法动作枚举或按关键词筛选动作**）；
     - `P1（高优保底）`：任务指令与当前激活子技能的精炼 `procedure / case_guards / pitfalls`（$\le 700$ tok，单条步骤限 $\le 25$ 词，最多展示最相关 6 步 + 5 条守卫/注意事项）；
     - `P2（自适应滑动窗口）`：最近 $W_{\text{recent}} = 4$ 轮完整观测-动作对（动态占用剩余预算，每轮历史观测上限 $\le 180$ tok）；
     - `P3（可压缩早史）`：超出滑窗的更早步骤仅保留单行紧凑记录 `Step k: act -> obs_head[:80]`；若仍超 $B_{\text{in}}$，从最老的 P3 行开始丢弃，直到严格 $\le B_{\text{in}}$；
  3. **公平性要求**：所有基线（ReAct、Reflexion、同预算强基线）与 Ours 100% 共享同一 `PromptBudgetManager` 与同一 $B_{\text{in}}$。
- **放在哪个模块**：本机 `unified_core/llm_io.py` & `constrained_executor.py`；远程 `llm_client.py` & M3/M4 提示词组装层。
- **消融验证**：对比 `w/ PromptBudgetManager` vs `w/o Budget (原始拼接)`，统计 `input_truncated_rate`、`json_parse_fail_rate` 与 20 步以上长程任务的 `pass@1`。

---

### 2.2 缺口 G-02：执行期工作记忆（由大模型自主维护的通用状态笔记，所有方法共用）
- **准入分级**：`【G1/G2 证据门控 — 严守 #58 规则】`
- **为什么需要**：受限于 9B 模型 4096 窗口（滑窗仅存最近 4–6 步完整观测），在长程部分可观测任务（多容器探索、多页比价、多房间寻物、多 API 变量传递）中，早期获取的关键公开事实一旦滑出滑窗，大模型就会遗忘并重复无效探索。
- **合规准入前提（响应 `#58`）**：**G0 阶段必须默认关闭（`enable_working_memory = False`）**！严禁依据历史 `valid_seen` 印象提前开启。仅当 G1 阶段在 `train/dev_tune` 的独立运行轨迹中真实观察到“信息滑出滑窗导致重复探索/遗忘早期状态”的失败案例、书面登记具体 `dev_tune` 轨迹 ID 证据，并在 G2 `dev_leave_one_out` 上通过留一泛化验证后，方可开启。
- **通用补全方案（跨环境通用、零程序解析、全方法公平共用）**：
  1. 程序**绝不**用正则从观测抽取任何实体、地点或状态；也不在提示词中提及“容器”“房间”“商品”等任何环境专属词；
  2. 仅在通用动作输出格式中增加一个可选字段 `State-Note:`（硬限 $\le 100$ tokens），提示语保持 100% 领域无关：`"Maintain a brief self-updated note of key public facts you want to remember across steps (e.g., already checked options, acquired items, intermediate values)."`；
  3. 程序仅将上一轮大模型**自己写的** `State-Note` 原样透传至下一轮提示词的 `P1` 槽位（防止滑出窗口）；
  4. **绝对公平**：一旦经 G1/G2 批准启用，ReAct、Reflexion、ReAct+SkillLib、所有消融与 Ours 100% 同步启用完全相同的 `State-Note` 协议。
- **放在哪个模块**：`unified_core/constrained_executor.py` & `prompts_core.py`（全方法统一执行引擎）。
- **消融验证**：在冻结测试集（或 dev 留一集）运行 2×2 对照：`ReAct (-WM / +WM)` 与 `Ours (-WM / +WM)`，既量化工作记忆对长程任务的净贡献，也证明在同等工作记忆下 M1–M4 仍有显著优势。

---

### 2.3 缺口 G-03：执行期阶段完成判定（Subgoal Advancement）的时序解耦与零步达成支持
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：现有草稿在生成动作 $a_t$ 时顺带让模型吐出 `Subgoal-Advance: YES/NO`，并硬性要求当前阶段已走 $\ge 1$ 步。这会导致两类系统性失败：① **前瞻/回顾时序错乱**（9B 模型经常在执行完动作的前一步就预判 `YES` 导致提前跳段，或者已在上一观测完成却多走一步破坏状态）；② **初态已满足阶段死锁**（若任务初始状态已满足某子阶段预期输出 $O_m$，硬锁 $\ge 1$ 步会强迫模型做冗余或破坏性动作）。
- **通用补全方案**：
  1. **严格“先核验最新观测，再决策当前动作”（Observe-Verify-Act）时序**：每当环境返回最新观测 $o_t$（含重置后的 $o_0$）且存在未完成子任务链 $[z_1, \dots, z_M]$ 时，采用两段式结构化决策（或轻量独立 1-bit 核验调用 + 动作调用，推荐在 9B 上做**低 token 独立核验**以消除多任务干扰，单次仅 ~25 completion tokens）：
     - *阶段核验输入*：当前子任务预期输出接口 $O_m$ + 最新公开观测 $o_t$ + 最近 2 步动作观测摘要；
     - *阶段核验输出*：`{"achieved": true/false, "obs_evidence": "<quote from latest obs>"}`；
     - 若 `achieved == true`（且存在非空观测引用），程序立即把指针前推 `sub_idx += 1`（允许在 $o_0$ 即推进，支持零步已满足阶段；单步最多连续推进 2 次防失控跳到底）；
     - 指针确定后，才向执行器展示**最终激活子任务**的 `procedure / case_guards / pitfalls` 并生成本步动作 $a_t$！
  2. **卡滞自检保护（无环境真值）**：若单个子阶段连续执行超过 `max(8, max_steps // 2)` 步仍未推进，在提示词中追加一句通用中性提醒（`"Current sub-stage has not yet reached its expected output O_m; verify your plan against recent observations."`），全程零环境 `won` 信号读取。
- **放在哪个模块**：`unified_core/constrained_executor.py` + `prompts_core.py`。
- **消融验证**：对比 `Decoupled Post-Obs Gate` vs `Coupled Same-Step Subgoal-Advance (steps>=1)`，对比阶段切换准确率、无效冗余步数与 `pass@1`。

---

### 2.4 缺口 G-04：范围关系判定（Scope Relation Judge）的四步反例提示词协议与对称性缓存
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：直接让 9B/27B 对两段自由文本范围 $\Omega_A, \Omega_B$ 一口输出 5 类标签（`equal | contains | contained_by | overlap | disjoint`），会出现严重的方向颠倒（分不清谁包含谁）、顺序敏感（交换 A/B 结论矛盾）和表面词汇误导（漏看 `C` 约束排斥）。
- **通用补全方案**：
  1. **四步强制反例检验提示词结构（M1 与 M3 共用底座）**：
     - Step 1：逐槽对齐摘要（对比 `D_S / I / G / O / C / side_effect` 是否存在动作反义或约束冲突 $\to$ 输出 `has_conflict: bool` 与 `conflict_evidence`）；
     - Step 2：正向包含反例检验（`"Can there exist a valid instance satisfying Ω_A that violates or falls outside Ω_B?"` $\to$ `exists_A_not_B: bool` + 简短反例）；
     - Step 3：逆向包含反例检验（`"Can there exist a valid instance satisfying Ω_B that violates or falls outside Ω_A?"` $\to$ `exists_B_not_A: bool` + 简短反例）；
     - Step 4：接口桥接判定（若 `has_conflict == false` 但输入/输出存在缺口，标注 `needs_bridge: bool` 与 `missing_inputs`）；
  2. **程序确定性集合论映射（零领域假设，杜绝模型搞反方向）**：
     - `has_conflict == true` $\implies$ `disjoint`（M3 映射为 `disjoint_or_conflict`）；
     - `¬exists_A_not_B ∧ ¬exists_B_not_A` $\implies$ `equal`（M3 映射为 `exact_match`）；
     - `exists_A_not_B ∧ ¬exists_B_not_A` $\implies$ `contains`（$\Omega_A \supset \Omega_B$）；
     - `¬exists_A_not_B ∧ exists_B_not_A` $\implies$ `contained_by`（$\Omega_A \subset \Omega_B$，M3 映射为 `contained_valid`）；
     - `exists_A_not_B ∧ exists_B_not_A` 且 `needs_bridge == true` $\implies$ `overlap`（M3 映射为 `partial_need_bridge`），否则判无交集或一般交叉；
  3. **对称一致性校验与持久化哈希缓存**：以 `(sha256(Ω_A), sha256(Ω_B), prompt_hash)` 缓存；在 M1 决定**合并或晋升技能**等不可逆写库决策时，自动追加一次交换顺序 $(B, A)$ 验证，若两次逻辑矛盾则保守判 `overlap` 拒绝盲目合并。
- **放在哪个模块**：本机 `unified_core/m3_m4_router.py`（提供 `compare_scopes` 给 M1 和 M3 共用）；远程工具篇 `m3_isomorphic_retriever.py`、技能篇 `skill_retriever_m3.py`。
- **消融验证**：对比 `4-Step Counterexample Scope Judge` vs `Direct Single-Label Judge` vs `w/o Scope Judge (Pure BGE)`，测算对称一致率、M1 库内重叠对数与 L3 `ConflictFP@1 / AbstainAcc`。

---

### 2.5 缺口 G-05：对抗式探索池规模、大模型边界假设生成与合规探测任务筛选（M1.3）
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：仅用 48 题训练集作为探索池，许多边界条件（如特殊前置状态、多对象数量词、相似干扰物）根本找不到对应训练变体；而现有草稿按元数据 `family` 用 BGE 随便拿 2 题，既破坏了跨环境通用性，也背离了“大模型基于候选范围 $\Omega$ 自主提出边界假设并筛选实测”的核心机理。
- **通用补全方案**：
  1. **合规扩大探索池（`splits_manifest_v2.json`）**：在各数据集官方 `train` 划分中严格扣除全部 `dev` 与 `test`（逐条校验 `v2` 的 `dev / test` 题目 ID 与 SHA256 与 `v1` **100% 逐字节一致**），划分为：
     - `evolution_stream`（主演化队列，如 60–90 题）：按序驱动日常技能沉淀；
     - `adversarial_probe_pool`（扩展探测池，如 ALFWorld 取官方 train 中 300–500 题、WebShop 取 300 题、ScienceWorld / AppWorld 取全部未进入 dev/test 的官方 train 题）：专供 M1.3 范围内对抗边界探测；
  2. **三步边界探测协议（零元数据依赖，只看公开指令文本与初始观测）**：
     - *步 1（边界假设生成）*：大模型针对候选泛化技能的 $\Omega^{(l+1)}$ 与 `variables`，提出 $3 \sim 5$ 条离散的 1-way / 2-way 高风险边界假设；
     - *步 2（粗筛 + 范围包含精筛）*：程序用多视图向量从 `adversarial_probe_pool` 的任务指令文本中粗召 Top-16 候选训练任务（排除已用于该技能 `provenance` 的任务），交由大模型按 `Scope Judge` 判定每个候选是否真落入 $\Omega^{(l+1)}$ 以及覆盖哪条边界假设，按**最大化边界多样性**贪心选取 $P = 4 \sim 6$ 个探测任务实测；
     - *步 3（未覆盖即收缩原则）*：对探测通过的边界正式纳入 `scope.variables`；对失败的边界交给 M2 归因并固化显式 `case_guards` 或修正流程；**对探索池中找不到对应样本的假设维度，必须诚实收缩范围声明，严禁“未实测先吹牛”**。
- **放在哪个模块**：`unified_core/m1_evolver.py` + `splits_manifest_v2.json` 构建脚本。
- **消融验证**：对比 `Expanded Pool + LLM Boundary Sampling (P=4~6)` vs `Small 48-Pool` vs `w/o Adversarial Probe`，测算 `Scope_Content_Alignment_Rate` 与测试集未见变体 `pass@1`。

---

### 2.6 缺口 G-06：全量回放门禁（`FullReplayGate`）的严格完整验证与无损成本控制
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：作者明确要求泛化技能在晋升或增量修改前“**必须完整全部的回放验证**”，这是防止“新修改破坏旧任务”的生命线。若像旧草稿那样粗暴截断 `[:4]` 或对 `replay_set` 抽样，未回放到的历史边界任务就会静默遗忘退化；而如果不加方法论级的成本治理，一个范围写得过宽的技能会吸纳过多任务导致回放开销失控。
- **通用补全方案（100% 完整全量回放 + 三项无损成本控制，严禁抽样截断）**：
  1. **硬性全量完整回放门禁（零抽样、零截断）**：
     - 无论是初次 $L_0 \to L_1$ 晋升，还是后续新训练任务触发 `Expand` 修改流程/`case_guards`/`pitfalls`，程序必须对该技能 `replay_set` 中的**全部任务逐一完整回放**，**100% 全部通过方可写入或覆盖**，**严禁任何截断或抽样跳过**；
     - 若存在任一历史任务回放失败，立即拒绝覆盖并交由 M2 定位冲突根因，随后选择“修正通用流程”、“补充显式 `case_guard`”或“拆分范围”并再次完整全量回放，直至 100% 通过；
  2. **三项合规无损成本控制机制**：
     - **① 并行回放执行**：与本地推理服务的动态批大小对齐并发执行回放任务（如本机 `max_workers=3`），并固定 `temperature=0.0` 保证确定性与缓存复用；
     - **② 内容哈希变更门控**：只有当被修改技能节点自身（或其所调用子节点）的 `procedure / case_guards / pitfalls / scope` 实际内容 SHA256 哈希发生变化时，才触发该节点 `replay_set` 的全量回放；纯 `Bind` 复用生成新的上层 `composite_plan` 超边不修改底层共享子函数内容，零冗余重跑；
     - **③ 范围过宽触发正交拆分（方法一原生机制）**：当某技能因范围划定过宽导致其 `replay_set` 持续膨胀（如超过成本告警阈值，或频繁因异质子域触发修改与回放冲突）时，由**大模型按方法一的范围划分准则将其主动拆分为多个更细粒度、互不重叠的正交子范围技能**（同时在超图中保留上层抽象边或重构为正交兄弟子函数），每个子技能各自只承接归属自身子范围的 `replay_set`，既提升范围—内容对齐精度，又使单个子技能的全量回放集自然缩小、彻底消除算力失控！
  3. **冻结前全库回归审计（Pre-Freeze Complete Audit）**：整个 `evolution_stream` 演化完毕、写入 `frozen_protocol.json` 之前，对最终冻结版超图技能库在全部历史已通过训练任务上做一次完整全量核验，确保整体遗忘率严格为 `0%`。
- **放在哪个模块**：`unified_core/m1_evolver.py` + `hypergraph_lib.py`。
- **消融验证**：对比 `Strict FullReplayGate (100% 无抽样 + 过宽正交拆分)` vs `Hard [:4] Cap` vs `w/o Replay Gate`，对比历史任务遗忘率 `ForgettingRate`、技能库正交粒度分布、最终测试集 `pass@1` 与总演化 GPU 小时数。

---

### 2.7 缺口 G-07：M2 真正由程序驱动的逐层轨迹切片递归细化与测试期合规边界
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：现有草稿将整条 35 步轨迹一次塞进 `M2_STEP2` 单次调用，要求 9B 模型一步输出宏观判断和原子定位——这在工程上退化成了端到端长轨迹反思，9B 模型在 4096 上下文里仍然找不到真正出错的中间步。
- **通用补全方案**：
  1. **程序控制的显式深度循环（`depth = 1 .. 3`）**：
     - `M2.1`：宏观拆分 2～4 段 + 完备性守恒自证（`completeness_verified == false` 时最多自动重拆 2 次）；同时让模型输出每段在失败轨迹中的粗略起止步号 `[t_start, t_end]`（程序校验区间合法且单调覆盖轨迹）；
     - `M2.2`（真正切片递归）：
       - Depth 1：程序**只提取各宏观段首尾观测快照**（极大压缩 token）交由核验器逐段判定 `achieved ∈ {true, false}`；整段跳过所有 `true`，锁定首个 `false` 的段及其区间 `[t_start, t_end]`；
       - Depth 2 & 3：若故障区间步数 $> h_{\min}$（建议 $h_{\min}=4$）且 `depth < 3`，程序**物理切出该段子轨迹 `trace[t_start : t_end+1]`**，仅将该短切片和该段 $(I, O)$ 送入大模型再拆 2～3 个子段并核验，直至步数 $\le h_{\min}$ 或达最大深度；
     - `M2.3`：仅向逆向目标推理模型提供“目标/下段前置需求 $I(\Phi_{\text{next}})$ + 锁定的短故障切片 $\Phi^*$”，算出结构化状态差集 $\Delta O_{\text{missing}}$ 与靶向修复计划；
     - `M2.4`：修复验证通过后，独立调用蒸馏提示词输出通用结构化 `pitfall` 写回对应技能并过 `FullReplayGate`；
  2. **严格测试期合规隔离**：`pass@1` 评测期**绝不触发** M2 重试（不读环境 `won`），M2 仅在 `train` 演化期和明确标注“使用环境反馈”的 `pass@3` 评测通道激活。
- **放在哪个模块**：`unified_core/m2_debugger.py` + `prompts_core.py`。
- **消融验证**：对比 `True Program-Sliced Recursive M2` vs `Single-Shot Flat M2` vs `w/o Backward Regress` vs `Reflexion (同尝试次数)`。

---

### 2.8 缺口 G-08：技能/工具检索失败、全冲突拒选与全剪空时的分级优雅回退机制
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：严格的范围包含核验器（M3.3）和硬剪枝器（M4.3）在面对库覆盖缺口或轻微字段命名差异时，可能输出空列表。如果缺少区分场景的回退状态机，在交互环境中执行器会因无指引崩掉，在多步工具/技能检索中全分支被硬剪空会造成 `Recall@k = 0` 的断崖下跌。
- **通用补全方案**：
  1. **交互环境四级路由回退（`m3_m4_router.py`）**：
     - Tier 1：$L_0$ 具体层命中 `exact_match` $\to$ 优先绑定（零歧义）；
     - Tier 2：沿抽象边 $E_{\text{abst}}$ 向上及全局 $L_1/L_2$ 泛化层找 `exact_match | contained_valid` 的**最低抽象层级**技能；
     - Tier 3：仅命中 `partial_need_bridge` 时，触发 M4 对该子任务插入桥接或再拆细一次后重检；
     - Tier 4（宁缺毋滥干净回退）：若全部候选均为 `disjoint_or_conflict`，**绝不强塞错误技能**！向执行器传递该子任务的纯净结构契约 $\langle I, G, O, C\rangle$ 由模型直接按环境语法求解（训练期成功后立刻触发 M1 `Fill` 补库）；
  2. **检索与组合规划双模式回退（工具篇 & 技能篇）**：
     - **硬冲突真拒选（True Abstain）**：若库中全部候选均被 M3 判为 `disjoint_or_conflict`（且不存在绕过冲突的组合路径），严格返回 `[]` 并记 `abstained = true`（确保 L3-1c 安全/越界拒选高精度）；
     - **无硬违约但接口未全闭合的软回退（Soft-Fallback）**：若存在至少 1 条无副作用违约、无环且含 `exact_match/contained_valid/partial` 节点的分支，但所有分支的静态闭合率均 $< 1.0$（例如因某弱参数名未显式对应），程序**不**返回空列表，而是降级保留无硬违约分支中“闭合率最高 $\to$ 范围包含分最高”的 Top-1 方案并记录 `soft_fallback_used = true`（便于在 dev 上诊断闭合漏判原因）。
- **放在哪个模块**：本机 `unified_core/m3_m4_router.py`；远程工具篇 `m4_interface_composer.py`、技能篇 `skill_planner_m4.py`。
- **消融验证**：对比 `Tiered Fallback + Clean Abstain` vs `Force Top-1 (No Abstain)` vs `Hard Prune Only (No Soft-Fallback)`，观测 `AbstainAcc`、`All@k` 与端到端 `pass@1`。

---

### 2.9 缺口 G-09：M4 免执行多路 DAG 的真正二次定向检索、分支数上限与混合静态剪枝规格
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：核查工具篇与技能篇现有草稿发现，当 Round 2 提出 `INSERT_PRE_BRIDGE` 或 `SPLIT_COARSE_NODE` 时，若只允许大模型从 Round 1 的候选池里挑 ID，而真正的前置桥接工具根本还没被召回过，知识反哺闭环就会在最后一公里断链！此外，若仅用粗糙的下划线字符串切分匹配接口键（如 `_handle_matches`），面对同义字段名（如 `user_id` vs `account_uid`）会误剪正确分支；而若不限制分支数和节点数，组合搜索会爆炸超预算。
- **通用补全方案**：
  1. **真正闭环的“缺口声明 $\to$ 程序触发二次 M3 定向检索 $\to$ 节点绑定”**：
     - Round 2 演进提示词允许大模型为新增的 `INSERT_PRE_BRIDGE` 或 `SPLIT_COARSE_NODE` 节点输出结构化子任务描述 $\Psi(z_{\text{new}})$（不强迫编造 ID）；
     - 程序自动收集全部未绑定 ID 的新增子任务（跨所有演进分支去重，单题最多触发 3 个新增子任务检索），统一调用 **M3（三视图初筛 + 批量 `LLMScopeInclusionJudge`）**，将新召回的合法工具/技能契约注入候选池并完成节点绑定！
  2. **DAG 分支数与拓扑硬上限规格**：
     - 初始多路分解分支数 $W_{\text{init}} = 2 \sim 3$（默认至少包含“分阶段细粒度”与“紧凑宏观”两条视角）；
     - 演进后束宽（Beam Width）上限 $W_{\max} = 4$，演进轮数上限 $R_{\max} = 2$（即 Round 1 初检 + Round 2 知识反哺/二次检索 + Round 3 闭合校验选优；多跳可执行场景至多 $R_{\max}=3$）；
     - 单条 DAG 节点数上限 $M_{\max} = 6$，保证每题总 LLM 调用稳定在 2～3 次，与同预算强基线完全对齐；
  3. **程序-模型协同的混合静态剪枝条件（零领域硬编码）**：
     - *硬剪枝（程序确定性一票否决）*：① Kahn 拓扑排序检测到成环；② 任一节点工具/技能超出请求 `max_allowed_side_effect`；③ 存在节点无合法绑定（被 M3 判 `disjoint_or_conflict` 且二次检索仍空）；
     - *语义-拓扑联合闭合检查*：由大模型输出每个节点的语义输入来源 `input_sources[node_id] ∈ {"user_given", "node:<u_id>", "unsatisfied"}` 与交付物产出来源 `deliverable_producers[d]`，**程序做确定性图论校验**：所有引用的 `node:<u_id>` 必须在 DAG 中严格拓扑先于 `node_id` 且绑定了拥有非空 `fixed_outputs` 的合法工具/技能；据此精确计算 `interface_closure_rate` 与 `deliverable_coverage`；
     - *剪枝与选优*：当森林中存在全闭合且全覆盖交付物的合法分支（`closure == 1.0 ∧ deliverable_coverage == 1.0`）时，剪除全部残缺分支；最终在幸存分支中按全局效用公式择优：
       $$J_{\text{comp}}(G) = w_1 \cdot \overline{\text{ScopeScore}}(G) + w_2 \cdot \text{ClosureRate}(G) + w_3 \cdot \text{DeliverableCov}(G) - w_4 \cdot \text{RedundancyPenalty}(G)$$
       （其中默认权重跨数据集统一固定，如 $w_1=0.40, w_2=0.35, w_3=0.20, w_4=0.05$，有超图协同先验时在交互环境中加项 $\lambda_2 \Phi_{\text{hyper}}$）。
- **放在哪个模块**：工具篇 `m4_interface_composer.py`、技能篇 `skill_planner_m4.py`、本机 `m3_m4_router.py`。
- **消融验证**：`w/ Round-2 Targeted Re-Retrieval` vs `w/o Re-Retrieval`；`W_max=4 Multi-DAG` vs `W_max=1 Single-Path`；`w/ Static Closure Pruning` vs `w/o Pruning`。

---

### 2.10 缺口 G-10：万级大规模库的离线长文档无损编译与三通道初筛召回漏斗（M3.1 & M3.2）
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：在 26,262 篇长文档 `SKILL.md`（SRA）与 37,292 个 Web API（ToolRet-Web）中，任何未进入初筛 Top-$K_{\text{pre}}$ 的真目标都无法被后续 `LLMScopeInclusionJudge` 挽救。如果单通道 BGE 初筛 Recall@12 只有 86%，端到端永远达不到 95%；同时，长文档 `SKILL.md` 若只截前 500 字符做离线编译，常把写在后半段的“不支持情形（Limitations/Exclusions）”与“前置依赖”直接截丢！
- **通用补全方案**：
  1. **长文档无损结构化编译（M3.1 Map-Reduce）**：
     - 若单篇工具/技能文档 $\le 2,500$ tokens，整篇一次输入固定编译提示词；
     - 若 $> 2,500$ tokens，按自然标题/段落切为 $\le 3$ 块分别抽取“功能要点、输入输出契约、明确排斥/前置边界与原文锚点”，再合并为一份统一标准契约（全程零查询输入，按文档内容 SHA256 持久化缓存）；程序自动验证 `doc_evidence` 锚点子串确实存在于原文档，消除编译幻觉；
  2. **三通道多视图 RRF 初筛漏斗（目标：初筛 `Recall@K_pool >= 98%`）**：
     - 对每个单子任务 $z_m$，在全库并行执行三路冻结初筛：
       1. *具体契约语义视图*（BGE 编码 `canonical_statement + D_S + G + I + O + C`）；
       2. *去行业词抽象算子视图*（BGE 编码 `abstract_G`，专攻 L3-1b 跨域同构漏检）；
       3. *稀疏词法精确视图*（BM25 索引标准化契约 + 原始函数/技能标识符与参数名，专攻长尾专有符号）；
     - 三路经标准 RRF（$k_{\text{rrf}} = 60$）融合后，单子任务保留 Top-$K_{\text{pre}} = 10 \sim 12$，全题合并去重上限 $K_{\text{pool}} = 24 \sim 30$ 送入 `LLMScopeInclusionJudge` 批核验。
- **放在哪个模块**：工具篇 `event_schema.py` & `m3_isomorphic_retriever.py`；技能篇 `skill_compiler.py` & `skill_retriever_m3.py`。
- **消融验证**：单独监控初筛 `Pre-Judge Recall@12 / @24`（三通道 RRF vs 纯具体 BGE vs 纯 BM25），以及 `w/ Canonical Standardization` vs `w/o Standardization`。

---

### 2.11 缺口 G-11：面向 9B 模型的轻量化 JSON Schema 规范与结构解析容错
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：复杂深层嵌套 JSON 在 9B 模型上容易出现括号未闭合、`max_tokens` 截断或字段名拼错；若直接静默返回 `{}`，会造成大量隐性模块失效（如 M1 跳过抽象、M2 漏判阶段、M3 误判空）。
- **通用补全方案**：
  1. **Schema 瘦身规范**：所有给 9B 模型调用的 JSON 协议严格限制顶层键 $\le 6$ 个、最大嵌套深度 $\le 2$ 层，且每次调用只承担单一职责（不把“规划 + 核验 + 蒸馏”揉成一次巨型输出）；
  2. **显式截断检测与中性语法重试**：`call_llm_json` 检测 `finish_reason == "length"` 时自动以 $1.4\times$ `max_tokens`（受 4096 窗口安全预算限制）重试一次；JSON 解析失败或缺少必填顶层键时，仅反馈纯语法错误与缺失键名（零内容诱导），最多重试 2 次；全量日志强制记录 `json_first_try_ok`、`json_final_ok`、`json_retry_count`，G1 阶段要求 `json_final_ok >= 99.5%`。
- **放在哪个模块**：本机 `unified_core/llm_io.py`；远程 `llm_client.py`。
- **消融验证**：过程健康指标监控（对比修复前后 JSON 失效率与静默降级次数）。

---

### 2.12 缺口 G-12：交互环境动作合法性公平重试与步数防死循环护栏（全方法共享）
- **准入分级**：`【G0 核心必选】`
- **为什么需要**：9B 模型在交互环境中偶发格式瑕疵（如动作字符串带多余标点、WebShop 按钮微拼写错、AppWorld 代码块缺少规范分隔符），直接算作一次失败步数或抛异常终止会白白损失 3%–8% 成功率。
- **通用补全方案**：
  1. 在 `EnvAdapter` 内仅依据**环境官方公开的合法动作列表或语法解析器**检测纯格式非法（如返回动作不在当前步公开 `admissible_commands` 中，或代码块未闭合），返回一条完全中性的格式纠错消息（`"Format error: output must strictly match one of the available actions / valid syntax above."`），每步至多允许 1 次格式重试（不计入环境步数，但**100% 计入 `llm_calls` 与 `total_tokens` 成本**）；
  2. 严禁程序替模型自动猜测、模糊匹配替换动作或给出具体动作建议；
  3. **绝对公平**：ReAct、Reflexion、同预算强基线与 Ours 100% 共享同一 `EnvAdapter` 与同一单步格式重试机制。
- **放在哪个模块**：`unified_core/env_adapters.py` & `constrained_executor.py`。
- **消融验证**：统计各方法 `invalid_action_raw_rate` 与 `invalid_action_after_format_retry_rate`，核实跨方法完全一致无偏置。

---

## 3. 评测指标规格总设计（L1–L4 全子项定量指标、定性模板与主任务指标口径）

### 3.1 L1–L4 全部子项定量过程指标规格表

> **日志规范铁律**：所有过程指标均必须能由 `@audit-verifier` 仅通过只读脚本从原始 `.jsonl` 运行日志与固化技能库/契约库独立复算，严禁依赖内存打印或手算抄录。

#### （1）局限性一（L1）四项表象定量指标

| 局限性子项 | 定量指标名称 | 定义与数学计算公式 | 必需原始日志 / 工件字段 | 对比基线（同模型同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L1-1**<br>重叠无法判别、添加式膨胀 | ① 技能库压缩比 `LibCompRatio`<br>② 库内重叠冗余对占比 `OverlapPairRate` | ① $\text{LibCompRatio} = \frac{\lvert V_{\text{passive}}\rvert}{\lvert V_{\text{ours}}\rvert}$<br>② $\text{OverlapPairRate} = \frac{1}{\binom{\lvert V_{\text{sub}}\rvert}{2}} \sum_{i<j} \mathbb{I}\big[\text{ScopeJudge}(\Omega_i, \Omega_j) \in \{\text{equal}, \text{overlap\_redundant}\}\big]$（目标 $\to 0$） | `hypergraph_lib.json`: `nodes[].id`, `node_type`, `scope`, `provenance`; `m1_evolution_log.jsonl`: `op ∈ {Bind, Expand, Fill}` | 被动全轨迹追加总结（Append-only / Voyager-style）；`w/o Plan-then-Gen`；`w/o ScopeCompare` |
| **L1-2**<br>粒度—内容失衡、微扰泛化崩塌 | ① 范围—内容对齐率 `ScopeAlignmentRate`<br>② 全量历史回放通过率 `ReplayPassRate(g)` 与遗忘率 `ForgettingRate` | ① $\text{Alignment}(s_k) = \frac{1}{\lvert \mathcal{P}_k\rvert}\sum_{x \in \mathcal{P}_k}\mathbb{I}[R(\tau(x, s_k))=1]$（$\mathcal{P}_k$ 为 $\Omega(s_k)$ 内边界探测/未见变体集）<br>② $\text{ReplayPassRate}(g) = \frac{N_{\text{replay\_pass}}^{(g)}}{N_{\text{replay\_total}}^{(g)}}$（门禁强约束 $=1.0$）；$\text{ForgettingRate} = \frac{\lvert\{t \in T_{\text{passed}}^{\text{hist}} : R_{\text{final}}(t)=0\}\rvert}{\lvert T_{\text{passed}}^{\text{hist}}\rvert}$ | `m1_evolution_log.jsonl`: `probe_results[]`, `replay_gate_runs[]`, `replay_pass_rate`, `rolled_back`; `pre_freeze_full_replay.jsonl`: `task_id, won` | `w/o Adversarial Probe`；`w/o FullReplayGate`；`w/o Bottom-Up Abstraction` |
| **L1-3**<br>相似冗余阻塞检索、背景干扰 | ① 随库增长单子任务检索精度 `SubtaskHit@1(g)`<br>② 训练期开库自举增益 $\Delta\text{SR}_{\text{self-boost}}(g)$ | ① 第 $g$ 演化轮次下，各子任务技能匹配命中正确功能槽位的 `Hit@1` 曲线<br>② $\Delta\text{SR}_{\text{self-boost}}(g) = \text{SR}_{\text{train}}^{\text{with-lib}}(g) - \text{SR}_{\text{train}}^{\text{no-lib}}(g)$（验证“越演化越强”而非冗余拖垮） | `train_step_log.jsonl`: `epoch_idx`, `lib_size`, `subtask_retrieval_hit1`, `train_won_with_lib`, `train_won_no_lib` | 被动冗余库 + BGE 检索；无技能库从零探索 `No-Lib Train` |
| **L1-4**<br>触发条件模糊、运行时拒不执行 | ① 运行时有效激活率 `ValidActivationRate`<br>② 共享子函数跨任务复用率 `SharedReuseRatio` 与抽象层级分布 | ① $\text{ValidActivationRate} = \frac{\lvert\{z \in Z_{\text{matchable}} : \text{invoked}(z)=1 \wedge \text{followed\_guard}(z)=1\}\rvert}{\lvert Z_{\text{matchable}}\rvert}$<br>② $\text{SharedReuseRatio} = \frac{\sum_{v \in V_{\text{sub}}} \max(0, \text{reuse\_count}(v)-1)}{\sum_{v \in V_{\text{sub}}} \text{reuse\_count}(v)}$；同时输出 `L0 / L1 / L2` 节点数与测试期三级路由命中占比（`L0_exact / L1_L2_contained / composite_assemble / clean_abstain`） | `eval_episodes.jsonl`: `subtasks[].route_tier`, `subtasks[].bound_skill_id`, `subtasks[].abstraction_level`, `skills_activated[]`, `subgoal_advance_trace[]`; `hypergraph_lib.json`: `reuse_counts` | `ReAct + 同一技能库`（被动注入无强约束执行）；扁平单层库 `w/o Hierarchy`；`w/o CaseGuards` |

#### （2）局限性二（L2）两项表象定量指标

| 局限性子项 | 定量指标名称 | 定义与数学计算公式 | 必需原始日志 / 工件字段 | 对比基线（同模型同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L2-1**<br>补丁技能过拟合、无锚定修改退化 | ① 沉淀 `pitfalls` 前后未见集 `pass@1` 净增益 $\Delta\text{pass@1}_{\text{pitfall}}$<br>② 修改引入退化率 `RepairRegressionRate` | ① $\Delta\text{pass@1}_{\text{pitfall}} = \text{pass@1}(\text{Ours}_{\text{full}}) - \text{pass@1}(\text{Ours}_{\text{w/o pitfalls}})$（在 `dev_leave_one_out` 与冻结 `test` 上测算，衡量跨任务迁移而非单题过拟合）<br>② $\text{RepairRegressionRate} = \frac{N_{\text{regressed\_after\_patch}}}{N_{\text{total\_patch\_commits}}}$（带 `FullReplayGate` 应为 $0\%$） | `eval_episodes.jsonl`: `pass_at_1`, `pitfalls_injected_count`; `m1_evolution_log.jsonl`: `pitfall_commit_id`, `replay_before_after` | 纯失败补丁基线（仅存自由反思文本 `Patch-Only / Reflexion-Memory`）；`w/o M2 Pitfall Distillation` |
| **L2-2**<br>长程采样全败、端到端反思归因失效 | ① 故障段首次精确定位准确率 `FaultLocAcc@1`<br>② 平均修复轮数 `MeanRepairRounds` 与单轮修复率 `Recovery@1`<br>③ 探索期交互步数节省比 `StepSavingRatio` | ① 在 `dev` 失败题中人工独立标注真实首次故障步 $t^*$（盲标，不看方法输出），$\text{FaultLocAcc@1} = \frac{1}{N_{\text{dev\_fail}}}\sum \mathbb{I}[t^* \in [t_{\text{start}}(\Phi^*), t_{\text{end}}(\Phi^*)]]$<br>② $\text{MeanRepairRounds} = \frac{1}{N_{\text{rec}}}\sum r_i$（$r_i \in \{1,2,\dots,K\}$）；$\text{Recovery@1} = \frac{\lvert\{i : \text{fail}_1 \wedge \text{win}_2\}\rvert}{\lvert\{i : \text{fail}_1\}\rvert}$<br>③ $\text{StepSavingRatio} = \frac{\text{TotalEnvSteps}_{\text{Reflexion}}}{\text{TotalEnvSteps}_{\text{M2}}}$ | `m2_diagnostics.jsonl`: `completeness_verified`, `macro_stages[]`, `recursion_depth_reached`, `fault_step_span: [t_start, t_end]`, `missing_delta[]`, `repair_attempt_idx`, `recovered_won`, `env_steps_per_attempt[]` | `Reflexion`（同最大尝试次数 $K=3$）；`w/o Recursive Subdiv`（单次扁平 M2）；`w/o Backward Regress` |

#### （3）局限性三（L3）三项子项定量指标

| 局限性子项 | 定量指标名称 | 定义与数学计算公式 | 必需原始日志 / 工件字段 | 对比基线（同模型同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L3-1a**<br>同域反义 / 读写极性相反高分错检 | 同域冲突误召率 `ConflictFP@1`（目标 $<2\%$）与 `ConflictFP@k` | $\text{ConflictFP@1} = \frac{1}{N_{\text{conflict\_set}}}\sum_{q} \mathbb{I}\big[\text{top1}(q) \in U_{\text{conflict}}(q)\big]$（其中 $U_{\text{conflict}}(q)$ 为同域但目标反义或违反 `max_allowed_side_effect` 的候选集） | `retrieval_eval.jsonl`: `query_id`, `max_allowed_side_effect`, `ranked_ids[]`, `side_effect_vetoed_ids[]`, `scope_verdicts[{id, scope_relation, doc_evidence}]` | `BM25`；`BGE`；`LLM 改写 + BGE`；`BGE + LLM 重排`；`w/o ScopeJudge`；`w/o SideEffectGate` |
| **L3-1b**<br>跨域底层同构低分漏检 | 跨域异构表达同构召回率 `CrossDomainIsoRecall@k` 与 `IsoHit@1` | 对表面词面重合度低的异构查询子集 $Q_{\text{iso}}$（如查询与目标文档去停用词后词面 Jaccard $< 0.10$）：$\text{IsoHit@1} = \frac{1}{\lvert Q_{\text{iso}}\rvert}\sum_{q \in Q_{\text{iso}}}\mathbb{I}[\text{top1}(q) \in G_q]$，$\text{IsoRecall@k} = \frac{1}{\lvert Q_{\text{iso}}\rvert}\sum \frac{\lvert\text{TopK}(q) \cap G_q\rvert}{\lvert G_q\rvert}$ | `retrieval_eval.jsonl`: `query_id`, `lexical_jaccard_to_gold`, `pre_judge_view_ranks: {concrete_bge, abstract_bge, bm25, rrf}`, `final_ranked_ids[]` | 裸 `BGE`；`BM25`；`w/o abstract_G View`（仅具体视图）；`w/o Canonical Standardization` |
| **L3-1c**<br>前置条件 / 适用域边界 / 安全约束失察 | ① 越界精准拒选准确率 `AbstainAcc` 与不安全强选率 `UnsafeSelectRate`<br>② 标准化阐述净增益 $\Delta\text{Hit@1}_{\text{canon}}$ | ① 在无合法候选或全部越界查询集 $Q_{\text{oos}}$ 上：$\text{AbstainAcc} = \frac{1}{\lvert Q_{\text{oos}}\rvert}\sum_{q \in Q_{\text{oos}}}\mathbb{I}[\text{selected\_ids}(q) = \emptyset \wedge \text{abstained}(q)=\text{true}]$<br>② $\Delta\text{Hit@1}_{\text{canon}} = \text{Hit@1}(\text{M3}_{\text{full}}) - \text{Hit@1}(\text{M3}_{\text{raw-doc}})$ | `retrieval_eval.jsonl`: `abstained`, `selected_ids[]`, `scope_verdicts[]`, `compile_mode ∈ {canonical_llm, raw_doc}` | `BGE + 固定阈值`；`BGE + LLM 重排（无显式范围拒选协议）`；`w/o Canonical Standardization`；`w/o ScopeJudge` |

#### （4）局限性四（L4）五项子项定量指标

| 局限性子项 | 定量指标名称 | 定义与数学计算公式 | 必需原始日志 / 工件字段 | 对比基线（同模型同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L4-2a**<br>多请求 / 多子目标特征稀释 | 按子目标数 $M$ 分层的全集精确命中率 `All@k(M)` 与子目标召回衰减斜率 | $\text{All@k}(M) = \frac{1}{\lvert Q_M\rvert}\sum_{q \in Q_M}\mathbb{I}[G_q \subseteq \text{TopK}(q)]$，按 $M=1, 2, 3, 4+$ 分组统计并对比整句检索的衰减斜率 | `m4_eval.jsonl`: `query_id`, `gold_count_M`, `initial_subtask_count`, `final_ranked_ids[]`, `all_at_k` | 整句直接检索 `Whole-Query BGE / BM25`；`M4 w/o Subtask Decomposition` |
| **L4-2b**<br>大批量候选组合噪声爆炸 | 上下文注入信噪比 `ContextSNR` 与选中集精确率 `SelectedPrecision` | $\text{ContextSNR} = \frac{1}{N}\sum_q \frac{\lvert G_q \cap S_{\text{final\_selected}}(q)\rvert}{\max(1, \lvert S_{\text{final\_selected}}(q)\rvert)}$（衡量送入下游执行的候选集合有多纯净） | `m4_eval.jsonl`: `pre_pool_size`, `after_scope_judge_size`, `final_selected_ids[]`, `injected_context_tokens` | `Top-K 全盘注入（Retrieve-then-Plan）`；`BGE Top-16 + LLM 重排`；`M4 w/o Candidate Noise Gating` |
| **L4-3a**<br>初始规划领域认知盲区 | 知识反哺有效修正率 `KnowledgeEvolutionLift` 与桥接恢复率 `BridgeRecoveryRate` | ① $\text{BridgeRecoveryRate} = \frac{\lvert\{q \in Q_{\text{bridge}} : G_{\text{bridge}}(q) \not\subseteq S^{(1)}(q) \wedge G_{\text{bridge}}(q) \subseteq S^{(2)}(q)\}\rvert}{\lvert\{q \in Q_{\text{bridge}} : G_{\text{bridge}}(q) \not\subseteq S^{(1)}(q)\}\rvert}$<br>② 记录 `INSERT_PRE_BRIDGE / SPLIT_COARSE_NODE / MERGE_HIGH_ORDER` 触发占比与有效率 | `m4_eval.jsonl`: `round1_ids[]`, `round2_ids[]`, `edit_ops_triggered[]`, `round2_re_retrieval_calls`, `bridge_nodes_added[]` | `LLM 分解 + BGE`（单轮静态无反哺）；`Equal-Budget Iterative RAG-Rerank`；`M4 w/o Knowledge Re-Retrieval` |
| **L4-3b**<br>超大规模库超窗与高延迟 | 万级库吞吐与成本画像（`LLMCalls / Tokens / Latency`）与上下文压缩比 | 报告每题均值±标准差：`llm_calls`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `wall_clock_s`；及 $\text{CtxCompRatio} = \frac{\text{TotalCorpusTokens}}{\text{AvgPromptTokensPerQuery}}$ | `m4_eval.jsonl`: `corpus_size`, `corpus_total_tokens`, `usage: {llm_calls, prompt_tokens, completion_tokens, total_tokens, wall_clock_s}` | 全库 LLM 扫描（标注超窗不可行比例）；同 LLM 调用预算强基线（对齐 `llm_calls`） |
| **L4-3c**<br>单路径贪心断裂与接口不闭合 | ① DAG 静态接口闭合率 `DAGClosureRate`<br>② 多路剪枝选优净增益 $\Delta\text{All@k}_{\text{multipath}}$ | ① $\text{DAGClosureRate} = \frac{1}{N}\sum_q \mathbb{I}[\text{acyclic}(G_q^*) \wedge \text{closure}(G_q^*)=1.0 \wedge \text{deliverable\_cov}(G_q^*)=1.0]$<br>② 对比 `W_max=4 + Static Pruning` 相对 `W=1 Single-Path` 与 `w/o Static Pruning` 的 `All@k / PlanExactMatch` 提升 | `m4_eval.jsonl`: `dag_forest_size`, `pruned_branch_count`, `prune_reasons[]`, `winner_acyclic`, `winner_interface_closure_rate`, `winner_deliverable_cov`, `soft_fallback_used` | `M4 w/o Multi-Path (W=1)`；`M4 w/o Static Closure Pruning`；`Equal-Budget Iterative RAG-Rerank` |

---

### 3.2 L1–L4 全子项定性对比案例标准模板（供论文与报告直接填充）

每个局限性子项在实验分析章节中至少呈现 **1 个来自 `dev` 或冻结 `test`（仅在最终报告分析时，绝不用于反改代码）的真实运行案例**，统一采用以下四栏结构化模板，保证机理证据一目了然：

#### 模板 A：L1 演化对比案例模板（覆盖 L1-1 / L1-2 / L1-3 / L1-4）
```markdown
- **案例标识与局限性子项**：[数据集 / 任务 ID / L1-1~L1-4]
- **任务流背景**：先后出现的关联任务（任务 1 → 任务 2 → 边界变体任务）
- **基线失败/退化行为（附原始日志片段）**：
  - 被动总结库生成了 [N] 条重叠技能（贴出两条相似文本片段），检索时 Top-1 误召或因 `when_to_apply` 模糊导致运行时未激活（`activated=false`），在第 [t] 步因边界假设违背失败。
- **我方 M1 演化与执行链路（附真实 JSON 工件片段）**：
  - M1.1 范围比对判定 `[Bind / Expand]`，复用共享子函数 `<skill_id>`；
  - M1.3 $L_0 \to L_1$ 抽象 + 对抗探测在 `[probe_task_id]` 捕获边界失误并固化 `case_guard: IF ... THEN ...`；
  - `FullReplayGate` 回放 `[k/k = 100%]` 通过入库；
  - 测试期经 `[route_tier]` 精准激活并按守卫完成。
- **机理结论**：一句话指出该案例验证了哪个子项的因果破局。
```

#### 模板 B：L2 故障归因与修复对比案例模板（覆盖 L2-1 / L2-2）
```markdown
- **案例标识与局限性子项**：[数据集 / 任务 ID / 总步长 H / L2-1 & L2-2]
- **首轮失败现场**：`Trial 1` 共 [H] 步，终态 `won=false`（真实首次根因发生在第 [t*] 步）。
- **端到端 Reflexion 基线行为（附日志）**：
  - 尝试 2 反思摘录：`"<笼统归因文本>"` $\to$ 重复犯错失败；尝试 3 仍失败（或仅生成针对单题实体的补丁，换题后退化）。
- **我方 M2 四步精准定责链路（附日志）**：
  - M2.1 宏观分 [b] 段，`completeness_verified=true`；
  - M2.2 Depth 1 跳过已达标段 `[1..k-1]`，物理切片 `[t_start..t_end]` 下钻至原子段 `Φ*`（覆盖真实 $t^*$）；
  - M2.3 逆向状态差集 `missing_delta = [...]` $\to$ 尝试 2 一次靶向修通（`Recovery@1 = true`）；
  - M2.4 蒸馏通用 `pitfall` 写回 `<skill_id>` 并通过 `FullReplayGate`，后续在另一无关任务 `[task_B]` 上直接促成 `pass@1` 成功。
```

#### 模板 C：L3 单子任务精准匹配对比案例模板（覆盖 L3-1a / L3-1b / L3-1c）
```markdown
- **案例标识与局限性子项**：[基准名称 / 候选池规模 N / 查询 ID / L3-1a 或 1b 或 1c]
- **子任务输入与隐藏陷阱**：子任务描述 + 关键约束/副作用上限/异构措辞点。
- **基线失败排序（附原始得分）**：
  - `BGE / BM25 / LLM-Rerank` Top-1 召回 `<wrong_id>`（得分 `0.xx`），原因：共享背景词却操作反义（1a）/ 跨域词面零重合漏检（1b）/ 忽视原文排斥范围强选（1c）。
- **我方 M3 三步契约核验链路（附契约与证据引用）**：
  - M3.1 标准化阐述：`canonical_statement`、`abstract_G`、`unsupported_scope`、`side_effect`；
  - M3.2 三通道初筛名次：`concrete_rank / abstract_rank / rrf_rank`；
  - M3.3 `LLMScopeInclusionJudge` 输出：`wrong_id -> disjoint_or_conflict (doc_evidence="...")`，`gold_id -> contained_valid (doc_evidence="...")`（或全冲突精准拒选 `abstained=true`）。
```

#### 模板 D：L4 多路 DAG 组合规划对比案例模板（覆盖 L4-2a / L4-2b / L4-3a / L4-3b / L4-3c）
```markdown
- **案例标识与局限性子项**：[基准名称 / 候选池规模 N / 查询 ID / L4-2a~3c]
- **复杂请求与初始认知盲区**：原始多目标请求 + 所需隐藏前置桥接或拆细关系。
- **静态基线失败行为**：
  - `Whole-Query BGE` 因特征稀释漏掉中间工具；`LLM-Decompose + BGE` 因静态单轮无知识反哺漏掉前置桥接工具 `<bridge_id>`（或误含违约工具）。
- **我方 M4 三轮 DAG 演进图（Mermaid / 文本拓扑 + 剪枝日志）**：
  - Round 1 初始多路 DAG（`dag_0 / dag_1`）及 M3 召回暴露的 `missing_inputs` / `partial_need_bridge`；
  - Round 2 触发 `[INSERT_PRE_BRIDGE / SPLIT_COARSE_NODE / MERGE_HIGH_ORDER]` + 程序自动二次 M3 检索绑定 `<bridge_id>`；
  - Round 3 静态校验剪枝表（列出每条候选 DAG 的 `is_acyclic / violation_count / interface_closure_rate / deliverable_cov / J_comp` 及被剪原因）$\to$ 最优全闭合 DAG 胜出。
```

#### L1–L4 全部 14 个子项的专属定性案例必填对照清单（逐子项至少 1 例）

| 局限性子项 | 采用模板 | 本子项定性案例必须突出展示的核心对照证据 |
| :--- | :---: | :--- |
| **L1-1**（重叠膨胀） | 模板 A | 同一对先后训练任务：被动库追加 2 条半交叉重复技能 vs M1.1 判 `Bind` 仅增 1 条组合超边、共享子函数零复制 |
| **L1-2**（粒度失衡） | 模板 A | 同一 $L_1$ 泛化技能在边界变体上：`w/o Probe` 直接报错 vs M1.3 对抗探测补入 `case_guard` 且 `FullReplayGate` 100% 通过 |
| **L1-3**（冗余阻检） | 模板 A | 随演化轮次增长：被动冗余库中相似旧条目将目标技能挤出 Top-1 vs 紧凑超图库稳定 Top-1 命中且训练期开库反哺提速 |
| **L1-4**（拒不激活） | 模板 A | 同一测试子任务：`ReAct+同库`（触发条件模糊未遵循）忽略技能失败 vs 强约束执行器显示具体 `scope/guard` 精准激活通关 |
| **L2-1**（补丁过拟合） | 模板 B | 换到未见变体任务：旧补丁仅绑定前题具体实体导致失效/退化 vs M2.4 蒸馏的通用 `pitfall` + 正向子技能实现跨任务 `pass@1` 迁移 |
| **L2-2**（归因与采样失效） | 模板 B | 同一 25+ 步失败轨迹：`Reflexion` 3 轮笼统反思仍未改对根因 vs M2.1–2.3 物理切片下钻锁定 $t^*$、逆向差集 1 轮修通 |
| **L3-1a**（同域反义错检） | 模板 C | 共享 85% 场景词但动作/极性相反的干扰项：`BGE` 排 Top-1 误导 vs M3 通用副作用门控 + `ScopeJudge` 判 `disjoint_or_conflict` 归零 |
| **L3-1b**（跨域同构漏检） | 模板 C | 跨行业词面零重合算子：`BGE / BM25` 跌出 Top-20 漏检 vs M3.2 `abstract_G` 去偏视图拉入 Top-3 并由 M3.3 判 `contained_valid` 登顶 |
| **L3-1c**（前置/约束越界） | 模板 C | 文档后半段含排斥边界或全库无合法工具：裸检索与重排强选越界项 vs M3.1 标准化抽出 `unsupported_scope` + M3.3 引用原文证据安全拒选 `[]` |
| **L4-2a**（多请求稀释） | 模板 D | 含 3+ 子目标复杂请求：整句 `BGE` 仅命中宏观高词频项漏掉中间步骤 vs M4.1 先拆单职责子任务使各步均精准命中 |
| **L4-2b**（组合噪声爆炸） | 模板 D | 一次性塞入 Top-16 混合候选（含 12+ 干扰项）导致下游选错 vs M4 逐点核验仅向终选注入 3–4 个高信噪比合法节点 |
| **L4-3a**（初始规划盲区） | 模板 D | 初始计划漏掉隐藏前置认证/ID 查询/OCR 转换：静态单轮 `LLM+BGE` 缺桥失败 vs M4.2 读契约发现缺口触发二次 M3 检索补齐桥接节点 |
| **L4-3b**（万级库超限） | 模板 D | 26,262/37,292 万级库下全库阅读超窗不可行 vs M3+M4 三通道漏斗 + 2–3 次轻量调用在低 token 预算内精准闭环 |
| **L4-3c**（单路断裂未闭合） | 模板 D | 贪心单路 `W=1` 陷入接口悬空或违约死路 vs M4.3 并行 3–4 条 DAG 经 Kahn 无环与接口闭合校验剪除断链分支、最优全闭合方案胜出 |

---

### 3.3 全数据集主任务指标与评测口径总表

所有测试集结果必须严格遵守 [constraint_prompt.md](file:///home/jph/.gemini/antigravity/brain/1ec77ade-4a67-40eb-ad38-dba5b985a041/constraint_prompt.md) 第 3–5 节：**同一模型、同一候选池、同一输入、同一预算、至少 3 次独立运行（报告 Mean ± SD、5000 次配对 Bootstrap 95% CI、双侧精确 McNemar 检验 $p$ 值）**，并附 `llm_calls / total_tokens / wall_clock_s`。

| 论文线 | 数据集 | 冻结测试集划分与规模 | 底层模型与温度 | 主任务指标（Primary Metric） | `pass@1` 与 `pass@k` 严格口径说明 | 必须披露的附加口径 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **论文一**<br>交互自演化 | **ALFWorld** | `clean_test = valid_train[60:200]`（140 题，同分布） | `qwen3.5-9b-local`<br>`pass@1: T=0.0`<br>`pass@3: T=0.0/0.2` | **Binary Success Rate (`pass@1`, %)** | **主指标 `pass@1`**：单次完整运行，严禁使用环境 `won` 信号重试；<br>**辅助指标 `pass@3`**：最多 3 次尝试，**显式注明“使用环境 `won` 信号判定重试”**（与同尝试次数 `Reflexion` 对齐），最大 35 步 | 必须写明系同分布 seen 切分，不可直接与文献 `valid_unseen` 数字混比；`valid_unseen` 与 `valid_seen` 均因历史曝光排除出干净主测试集 |
| **论文一** | **WebShop** | `clean_test = sessions[100..249]`（150 题） | 同上 | **① Average Reward Score (`[0, 100]`)**<br>**② Exact Success Rate (`reward == 1.0`, %)** | 主报 `pass@1`（无环境奖励信号重试）；若报 `pass@3` 须明注“使用环境奖励反馈”，最大 15 步 | 并列披露原论文人类专家上限（Score 82.1% / SR 59.6%）及 §4.2 仅在 dev 估计的数据天花板 |
| **论文一** | **ScienceWorld** | `clean_test`（141 题，零重叠变体） | 同上 | **① Mean Normalized Score (`[0, 100]`)**<br>**② Binary Completion Rate (`score == 100`, %)** | 主报 `pass@1`（无环境信号重试）；`pass@3` 须明注“使用环境反馈”，最大步数（如 50 步）所有方法一致 | 按任务类型族分组报告成绩，公开超步数上限占比 |
| **论文一** | **AppWorld** | 官方 `test_normal`（168 题） | 同上 | **① Task Goal Completion (TGC, %)**<br>**② Scenario Goal Completion (SGC, %)** | 主报 `pass@1`（仅在智能体彻底结束交互后调用一次 `world.evaluate()`，运行中严禁查分或重跑）；所有方法相同轮数上限（如 25 轮） | 必须如实报告开源 9B 模型编码能力边界；如同步升级模型须全方法一致并单列版本 |
| **论文二**<br>工具检索组合 | **ToolRet-Code**<br>**ToolRet-Web**<br>**ToolHop Global** | 各 `test = 200` 题（零接触）；候选池 `3,794 / 37,292 / 3,909` | `Qwen3.6-27B`<br>3 种子 `[381, 1381, 2381]`<br>`T=0.2`（及单种子 `T=0.0`） | **`All@k`（全套目标工具集合命中率，主指标）**、**`Hit@1`**、**`Recall@k`**、**`NDCG@k`** | 静态单轮推理口径（相当于 `pass@1`，**零环境真值重试**）；统一报告截断 `k ∈ {1, 5, 8}` | 明确标注候选池规模、每题 LLM 调用次数对齐（2–3 calls）与 3 种子 Mean ± SD |
| **论文二** | **BFCL v4 Multi-Turn**<br>(`Long-Context` / `Base`) | `Long-Context = 100` 题；`Base = 89` 题（零接触） | 同上 | **`All@k` / `PlanExactMatch`**、**`Hit@1`**、**`Recall@k`** | 同上（无环境反馈重试）；统一多轮完整拼接请求输入与相同函数池 | 披露 Base 89 题为剔除历史触碰题后的剩余全集 |
| **论文二** | **API-Bank 101**<br>**ToolHop Harder Exec** | `API-Bank test = 77`（补充参考）；`ToolHop Exec = 92` 题 | 同上 | API-Bank：`Hit@1 / Recall@5`；<br>ToolHop Exec：**`End-to-End Execution Accuracy (%)`** + `All@k` | 无环境真值重跑（单次完整多跳执行输出终值，即 `pass@1`）；严格沙箱执行公开函数体 | 披露 API-Bank 77 题属历史汇总曝光小集，仅作补充参考，主结论基于零接触 $\ge 100$ 题大集 |
| **论文三**<br>开放技能检索组合 | **SRA-26262** | `clean_test = 180` 题（候选池 26,262 篇） | `Qwen3.6-27B`<br>3 种子 `[381, 1381, 2381]`<br>`T=0.2` | **`Hit@1`**、**`Recall@8`**、**`All@8`（主组合指标）** | 静态推理 `pass@1`（零环境真值反馈重试），截断 `k = 8` | 明确标注 26,262 篇文档全库规模与 3 种子 Mean ± SD |
| **论文三** | **SkillsBench-87**<br>(`GoS-200` / `GoS-500`)<br>**Native-209** | `test_strict_uncontaminated = 44` 题 + `official_full87 = 87` 题；`Native-209 = 25` 题 | 同上 | **`Hit@1`、`Recall@8`、`All@8`**（同时报**全分母**与**库内可覆盖分母**） | 静态推理 `pass@1`（无重试），截断 `k = 8` | 明确主表只放公开基准（自建 `controlled_mechanisms / safety` 严禁进主表，仅作机制剖析小节） |

---

## 4. 逐数据集 95% 可达性分析与 Dev-Only 噪声/天花板估计协议

### 4.1 逐数据集冲击 95% 的主要障碍剖析（第一性原理客观评估）

1. **ALFWorld（`valid_train[60:200]`，140 题，本地 `qwen3.5-9b-local`）**
   - **理论可解上限**：接近 **100%**（PDDL 自动生成，无标注语义噪声，极个别初始化卡死罕见）。
   - **95% 核心障碍（特别是无环境反馈的 `pass@1` 95%+）**：
     1. *4096 窗口尾部硬截断*（已通过 **G-01** 解决）；
     2. *长步数搜索遗忘已检查地点*（需先在 G1 `dev_tune` 核查是否真实出现，若出现则按 `#58` 合法激活全方法共享的 **G-02**）；
     3. *阶段切换错位导致提前跳过或多余动作耗尽步数*（通过 **G-03** 解决）；
     4. *48 题训练集覆盖不足*（通过 **G-05** 扩大官方 train 探索池 + M1.3 对抗边界探测补全 `case_guards` 解决）；
     5. *复合/双物体任务细节疏漏*（通过 M2 真切片递归 + 逆向差集沉淀跨任务通用 `pitfalls` 解决）。
   - **可达性判断**：在补全上述工程细节后，`pass@3` 具备稳定达到 97%+ 的充分条件，**主指标 `pass@1` 具备向 95% 冲击的扎实工程路径**。

2. **WebShop（`sessions 100..249`，150 题，本地 `qwen3.5-9b-local`）**
   - **客观文献天花板（必须直面）**：WebShop 原论文（Yao et al., NeurIPS 2022）报告：**人类专家的平均奖励得分（Average Score）为 82.1%，精确成功率（Exact SR, `reward == 1.0`）仅为 59.6%**。
   - **为什么连人类专家的 Exact SR 都远低于 95%（数据集自身噪声与不可观测天花板）**：
     1. *隐藏属性词表不可观测*：评测器根据隐藏的 `goal.attributes` 计算属性命中率，而许多商品的隐藏标签并未完整展示在页面可见文本中（例如页面写“轻便透气”，隐藏词表却要求 `"breathable mesh"` 或隐式品牌/材质标签）；
     2. *搜索排序与同义多解歧义*：同一自然语言指令常对应多个视觉/功能合理的商品，但部分候选缺少隐藏属性导致得分停在 `0.75–0.90`；
     3. *规格选项命名与指令不完全一致*：例如指令说 `"deep blue"` 而选项按钮是 `"navy"` 或 `"cobalt"`。
   - **算法侧可解决的障碍**：关键词搜索过窄/过宽、未浏览翻页对比、点击购买前漏选多个交互规格按钮、忽视价格上限（这些均可由 M1/M2 在 train 上自主沉淀通用检索比价与提交前核验子函数显著攻克）。
   - **可达性判断**：在零作弊、绝不读取隐藏属性前提下，**Exact SR (`reward == 1.0`) 物理上不可能合规达到 95%**（因为数据自身天花板远低于 95%）；**Average Reward Score** 经由 M1+M2 优化有望显著超越基线并逼近甚至超越原论文人类专家水平（82%+），必须采用 §4.2 协议在 `dev` 上定量估计真实天花板并如实报告。

3. **ScienceWorld（`clean_test = 141` 题，本地 `qwen3.5-9b-local`）**
   - **理论可解上限**：约 **95%–100%**（所有官方任务均有规划器金标路径，但部分极长变体步数需求高达 60–100 步）。
   - **95% 核心障碍**：
     1. *超长路径与 4096 窗口压力*（房间描述 + 物品列表动辄 300+ tokens，**G-01** 预算器至关重要）；
     2. *物理/化学过程时间演化敏感*（如温度控制、生长周期、熔解沸腾，需要 M2 自主沉淀“逐步观测 + 及时停止”的通用 `pitfalls`）；
     3. *跨 30 类科学领域知识广度与 9B 基础能力上限*：若某些冷门科学任务（如孟德尔显隐性遗传推理、多步电路连接）在 `train` 中缺乏对应子过程样本或超出 9B 零样本科学常识边界，会形成瓶颈。
   - **可达性判断**：在统一足够合理的步数上限与 M1 类函数跨任务复用下，常规与中长程科学任务可大幅跃升；若在合规 `dev` 调优后 9B 仍在复杂科学推理族受限，应按任务族拆分报告瓶颈，由用户决策是否全方法同步换更强模型。

4. **AppWorld（`official test_normal = 168` 题，本地 `qwen3.5-9b-local`）**
   - **理论可解上限**：**100%**（所有任务均配有确定性参考实现与数据库状态断言）。
   - **95% 核心障碍（四个交互环境中难度最高）**：
     1. *9B 模型代码生成与 API 联合推理硬瓶颈*：AppWorld 公开基准中即便是 GPT-4o 零样本 TGC 也仅约 50%–60%；9B 模型在复杂多 API 串联、边界异常（空值、时区、分页、类型转换）和长 JSON 响应解析上容易写错 Python 逻辑；
     2. *4096 上下文限制*：多轮 Python REPL 代码 + 长 traceback + API 文档极易挤爆 4096 窗口（**G-01** 与精炼 REPL 标准输出截断摘要必不可少）；
     3. *API 前置认证与跨应用依赖盲区*：需结合 M3（API 文档标准化契约检索）与 M4（前置认证/句柄桥接 DAG 规划）+ M1 共享代码子函数库（如通用分页拉取、去重、校验写盘）协同攻关。
   - **可达性判断**：M1–M4 能相比 9B ReAct/Reflexion 带来大幅飞跃，但**在 9B 底座上直接把 AppWorld `test_normal` TGC 推到 95% 面临显著的模型能力物理天花板**。须在 `dev` 上如实测出 9B 经完整 M1–M4 重构后的可达上界；若瓶颈确证为 9B 代码能力而非方法漏洞，按 [constraint_prompt.md](file:///home/jph/.gemini/antigravity/brain/1ec77ade-4a67-40eb-ad38-dba5b985a041/constraint_prompt.md) 第 10.5 条如实汇报或由用户批准全方法同步升级更强模型（如 `Qwen3.6-27B` / 更大编程模型）。

5. **大规模工具检索与组合（Paper 2，`ToolRet / ToolHop / BFCL / API-Bank`，远程 `Qwen3.6-27B`）**
   - **95% 核心障碍**：
     1. *万级库初筛漏斗天花板*：在 `ToolRet-Web (37,292)` 上若单视图 BGE 初筛 Recall@24 低于 95%，后端永远无法翻盘（通过 **G-10 三通道 RRF + M3.1 标准化** 攻克）；
     2. *Round 2 缺口桥接未真触发二次定向检索*（通过 **G-09 真正二次 M3 检索闭环** 攻克）；
     3. *数据集固有标注噪声（同义等价工具单标问题）*：`ToolRet-Web` 和 `ToolRet-Code` 聚合了数万个来自不同开源仓库的相似 REST/函数端点（例如多个不同源的“查询天气”或“解析 JSON”工具），gold 标签往往只收录了原来源那 1 个 ID，即便模型检索出功能完全等价的合法工具也会被严格 ID 匹配判错；
     4. *ToolHop Harder Exec 的多跳执行累积误差*：3–5 跳串联中只要一跳舍入精度、参数类型或日期格式微差，最终执行精确匹配即失败。
   - **可达性判断**：在 `BFCL`、`API-Bank`、`ToolHop` 等契约清晰集上经 G-04/G-08/G-09/G-10 补全后极具冲击 95%+ 潜力；在 `ToolRet-Web (37,292)` 等超大规模聚合集上，必须用 §4.2 协议在 `dev` 量化“等价工具单标噪声比例”，将原始 `All@k / Recall@k` 与天花板校正参考并列报告。

6. **大规模开放技能检索与组合（Paper 3，`SRA-26262 / GoS-200 / GoS-500 / Native-209`，远程 `Qwen3.6-27B`）**
   - **95% 核心障碍**：
     1. *`sra_skills_26262` 超大长文档库（5,415 万 tokens）的编译保真度与初筛召回率*（通过 **G-10** 长文档分块无损编译 + 三通道 RRF 攻克）；
     2. *`GoS-200 / GoS-500` 的库内未覆盖题目*：部分 SkillsBench 任务在 GoS 技能库中本来就不存在对应的 `SKILL.md`（若按全分母计分，理论上限本身 $< 100\%$，因此必须同步报告“全分母”与“库内可覆盖分母”双口径）；
     3. *社区开源技能的功能重叠单标噪声*：多个开源技能都能满足同一子任务，gold 仅认特定仓库 ID。
   - **可达性判断**：按库内可覆盖分母口径并结合 G-04/G-08/G-09/G-10 完整 M3+M4 实现后，具备冲击 95%+ 的良好前景；全分母与重叠标注噪声通过 §4.2 如实量化披露。

---

### 4.2 仅在 `dev` 上估计数据集标注噪声与天花板的合规协议（严禁触碰测试集）

当某个数据集在合规完成全部通用改进后，仍在 `dev` 上停留在 95% 以下，且怀疑存在数据集自身标注噪声或不可观测天花板时，按以下 **四步 Dev-Only 盲审估计协议**执行：

1. **严格限定抽样范围（零碰测试集）**：
   - 仅从已登记在 `splits_manifest.json` 的 `dev` 划分中分层随机抽取 $n = 30 \sim 50$ 道题（若 `dev` 总量 $\le 50$ 则取全量 `dev`）；**严禁查看或抽样任何一道 `test` 题**。
2. **双阶段盲审归因（每题归入四类互斥桶）**：
   - 先屏蔽方法输出与 gold 答案，仅向人工审阅员展示“任务公开指令 + 环境公开观测/候选库公开文档”，检验是否可解；再对照 `dev` 评测器反馈，将每题归入唯一类别：
     - **`C0`（干净可解，Clean Solvable）**：仅凭公开可见信息无歧义可解，失败纯属模型或方法能力不足；
     - **`C1`（等价多解单标噪声，Equivalent-Solution Label Noise）**：候选库/环境中存在多个满足题面全部公开约束的等价目标，但评测器仅认可其中未在题面区分的 1 个特定 ID；
     - **`C2`（隐藏信息/不可观测天花板，Hidden-Info Ceiling）**：评测依赖题面与可见观测/文档中均未披露的隐藏属性、隐藏格式或隐式词表（典型如 WebShop 隐藏属性）；
     - **`C3`（语料/环境覆盖缺口，Corpus/Env Defect）**：候选库中无任何合法工具/技能可覆盖，或环境物理不可达。
3. **点估计与精确 95% 置信区间计算**：
   - 估计数据集噪声/不可解比例：
     $$\hat{\eta}_{\text{noise}} = \frac{\lvert C_1 \rvert + \lvert C_2 \rvert + \lvert C_3 \rvert}{n}, \qquad \hat{U}_{\text{ceil}} = 1 - \hat{\eta}_{\text{noise}}$$
   - 使用 **Clopper-Pearson 精确二项分布置信区间**报告 $\hat{\eta}_{\text{noise}}$ 与 $\hat{U}_{\text{ceil}}$ 的 95% CI：`[L_95, U_95]`（避免小样本点估计过度自信）。
4. **论文与汇报中的“三栏如实报告”规范**：
   - **绝不允许**从测试集中人工筛除所谓“噪声题”后只报修饰高分！
   - 必须采用三栏并列呈现：
     1. **第一主栏（唯一主表权威数字）**：完整未过滤测试集上的原始官方评测指标（Mean ± SD、95% CI、与同预算强基线的配对 McNemar $p$ 值）；
     2. **第二参考栏（客观天花板锚点）**：文献公开人类专家上限（如 WebShop 原论文 SR 59.6% / Score 82.1%）+ 本协议仅基于 `dev` 估计的数据天花板 $\hat{U}_{\text{ceil}}$（附 95% CI 及 `C1/C2/C3` 构成占比）；
     3. **第三解读栏（相对天花板达成率）**：$\text{Attainment} = \text{Metric}_{\text{raw}} / \hat{U}_{\text{ceil}}$，客观说明剩余差距中多少源于算法能力、多少源于基础模型参数规模（如 9B 代码上限）、多少源于基准固有噪声。

---

## 5. 给三个实现分支的逐条实现任务清单（供 G0 代码审核逐项对照）

> **使用方式**：三个实现分支对照各自清单逐条补齐代码与提示词后，按 `#54` 要求附“任务编号 $\to$ 文件路径与行号”发帖申请 G0 代码审核；`@coordinator` 与 `@audit-verifier` 直接依据本节验收判据逐项核查签字。**G0 审核通过前，严禁运行任何 `train / dev / test`！**

---

### 5.1 `@m1m2-engine` 实现任务清单（论文一：交互环境自演化内核，目录 `unified_core/`）

| 任务编号 | 目标文件 / 模块 | 对应本文档章节 | 具体实现与修改要求 | G0 代码审核通过判据 |
| :--- | :--- | :--- | :--- | :--- |
| **E1-01** | `deprecated/` & `unified_core/env_adapters.py` | §0, §2.12, 修改清单 §1.1 | 确认所有旧版测试集特判（`Exact Object Noun Match`、`c_patient`、`extract_v3_interface_assertions`、手写人工操作技巧、`VALID_ACTION_TYPES` 等）已无损移入 `deprecated/`；`EnvAdapter` 只放官方指令语法、可执行动作与观测文本，所有基线（含 `Reflector`！）与 Ours 一字不差共用同一环境语法文本 | grep 扫描 0 违规；核对 ReAct / Reflexion / 同预算基线 / Ours 的系统与反思提示词引用完全相同的 `adapter.interface_rules_prompt()` |
| **E1-02** | `unified_core/llm_io.py` | §2.1 (G-01), §2.11 (G-11) | 实现通用 `PromptBudgetManager`（严格锁定 9B 输入 $\le 3,500$ tokens，按 `P0 > P1 > P2 > P3` 优先级保底裁剪，绝对不触发 `serve.py` 4096 右截断）；增强 `call_llm_json` 检测 `finish_reason=="length"` 与缺失键重试，记录 `json_first_try_ok / json_final_ok / input_truncated` | 单元测试构造 >5,000 token 输入验证输出严格 $\le 3,500$ tokens 且 P0 系统规则与末尾最新观测 100% 完整保留；日志含 JSON 校验字段 |
| **E1-03** | `unified_core/constrained_executor.py` & `prompts_core.py` | §2.3 (G-03) | 废弃同一步 `Subgoal-Advance` 与 `steps>=1` 硬锁；改为严格“**先基于最新公开观测 $o_t$ 核验当前阶段 $O_m$ 是否达成（支持零步推进，单步至多连推 2 次）$\to$ 再按最终激活子技能生成动作 $a_t$**”解耦流程，并增加无环境真值的长滞留中性提醒 | 审查代码行确认在 `o_0` 及每次 `step` 后先核验再决策、无 `steps>=1` 硬锁、零环境 `won` 读取、含消融开关 |
| **E1-04** | `unified_core/constrained_executor.py` & `prompts_core.py` | §2.2 (G-02), `#58` | **严守 `#58` 规则**：仅预留**默认关闭**的 `enable_working_memory=False` 通用 `State-Note` 接口（零正则、零环境词、上限 $\le 100$ tok、开启时全方法同步生效）；**G0 阶段禁止默认开启**，留待 G1 `dev_tune` 独立观测登记轨迹 ID 证据后再走 G2 审批 | 代码默认值为 `False`；核查提示词无环境专用词；确认开启开关会同步作用于 ReAct / Reflexion / Ours |
| **E1-05** | `unified_core/env_adapters.py` & `constrained_executor.py` | §2.12 (G-12) | 实现全方法共享的单步官方动作格式中性纠错重试（至多 1 次/步，不推荐不猜动作，调用计入 `llm_calls/tokens`） | 核对所有方法共用同一 `step` 格式重试通道，记录 `invalid_action_raw_rate` |
| **E1-06** | `unified_core/hypergraph_lib.py` | §1.1, §1.2, §3.1 | 确认节点 schema 完整包含 `scope (D_S/I/G/O/C/J + variables)`、`abstraction_level`、`interface (I, O)`、`canonical_statement`、`abstract_G`、`side_effect`、`procedure`、`pitfalls`、`case_guards`、`replay_set`、`provenance`、`hyperedges`、`abstraction_edges`、`reuse_counts`、`replay_history`；强校验 `replay_set / provenance` 只允许 `train` ID | 检查 `normalize_node` 与 `_validate_train_ids` 断言，确保写入任何非 `train` ID 直接抛 `ValueError` |
| **E1-07** | `unified_core/m3_m4_router.py` & `prompts_core.py` | §2.4 (G-04) | 实现统一的**四步反例检验 `compare_scopes(Ω_A, Ω_B)`**（由大模型输出冲突标志与双向反例布尔值，程序按集合论确定性映射 `equal/contains/contained_by/overlap/disjoint` 及 M3 四分类），带哈希缓存与 M1 写库前对称校验 | 核对提示词与映射函数行号；单元测试验证无方向写反、缓存生效、对称不一致保守降级为 `overlap` |
| **E1-08** | `unified_core/m3_m4_router.py` | §1.1, §2.8 (G-08) | 实现完整四级检索路由与优雅回退：`L0_exact_priority` $\to$ 沿 `E_abst` 向上 `L1_L2_contained`（最低合法抽象层优先）$\to$ `partial_need_bridge` 触发 M4 细化/桥接 $\to$ `clean_abstain_to_first_principles`（宁缺毋滥，绝不强塞冲突技能）；记录 `route_tier` 与 `abstraction_level` | 核对四级回退分支代码与全消融开关（`use_scope_judge`、`use_hierarchy`、`enable_dag_evolution`） |
| **E1-09** | `splits_manifest_v2.json` 生成脚本 | §2.5 (G-05), 修改清单 §1.2(5) | 为 ALFWorld 构建 `splits_manifest_v2.json`：从官方 `train`（严格扣除全部 `dev/test`）切出扩大后的 `evolution_stream` + `adversarial_probe_pool`（300–500 题），**确保 `dev` 与 `test` 题目 ID 列表与哈希与 `v1` 100% 逐字节一致**，且不改动 `v1` 文件 | 校验脚本输出 `v1.dev == v2.dev`、`v1.test == v2.test`、`train ∩ (dev ∪ test) == ∅` |
| **E1-10** | `unified_core/m1_evolver.py` & `prompts_core.py` | §1.1, §1.2, §2.5 (G-05) | 重写 `select_adversarial_probes`：彻底移除对元数据 `family/task_id` 的硬匹配；改为“**大模型针对候选 $\Omega^{(l+1)}$ 生成 3–5 条边界假设 $\to$ 任务指令粗召 Top-16 $\to$ 大模型 `ScopeJudge` 精筛并按边界多样性选 $P=4\sim 6$ 题实测**”；对无样本验证的维度执行范围收缩原则 | 核查代码中零 `family` 字段依赖，确认由大模型自主生成边界假设并筛选实测，记录 `adversarial_probes_run / passed` |
| **E1-11** | `unified_core/m1_evolver.py` | §2.6 (G-06) | 升级 `full_replay_verification_gate`：彻底废除硬截断 `[:4]` 及任何抽样，改为**每次晋升或修改均对 `replay_set` 中全部任务完整回放且 100% 通过方可写入**；配套实现三项无损成本控制：① 并行执行回放（对齐服务批大小）；② 仅在技能内容 SHA256 哈希变化时触发回放；③ 当范围过宽导致回放集过大或频繁跨子域冲突时，由大模型将范围正交拆分为更细子技能（各自承接对应子集 `replay_set`）；另保留冻结前全库回归审计 `run_pre_freeze_full_replay_audit()` | 审查代码中无任何 `[:k]` 截断或抽样，验证 `replay_tasks_run == replay_tasks_total` 且含内容哈希门控、并行回放与过宽正交拆分路径；日志记录 `replay_tasks_total / run / pass_rate / rolled_back / scope_splits` |
| **E1-12** | `unified_core/m2_debugger.py` & `prompts_core.py` | §1.3, §1.4, §2.7 (G-07) | 将单次扁平 `M2_STEP2` 重构为**真正由程序驱动的多层物理切片递归循环（`depth = 1..3`，终止条件 `len(slice) <= 4`）**：M2.1 完备自证（不完备最多重拆 2 次）+ 步号区间标注 $\to$ Depth 1 仅核验段首尾快照 $\to$ Depth 2/3 程序物理切片 `trace[t_start:t_end+1]` 逐层下钻 $\to$ M2.3 仅看短切片做逆向目标差集计算 $\to$ M2.4 修复成功后蒸馏通用 `pitfall` 写回并触发 `FullReplayGate` | 审查代码中存在显式 `for depth in range(1, max_depth + 1)` 物理切片循环、零硬编码归因模板、完整写入 `m2_diagnostics.jsonl` 所需字段 |
| **E1-13** | 统一评测入口与日志规范 | §3.1, §3.3, 修改清单 §1.4 & §3 | 保证 `pass@1` 与 `pass@3`（明注使用环境反馈）分列落盘；补齐全部公平基线（ReAct、Reflexion 同尝试、ReAct+同技能库、LLM 子目标+BGE、BGE+LLM 重排）与全部 6 项组件去掉消融开关（去范围比较、去逐级抽象、去对抗探索、去全量回放、去逐层细化、去逆向推理），完整记录 §3.1 全部日志字段与 `llm_calls/tokens/wall_clock_s` | 干跑单元测试（不触碰真实数据集）验证全部基线/消融开关与 jsonl 字段齐全 |

---

### 5.2 `@m3m4-a100` 实现任务清单（论文二工具篇，目录 `research/paper_tools_m3m4_20261120/`）

| 任务编号 | 目标文件 / 模块 | 对应本文档章节 | 具体实现与修改要求 | G0 代码审核通过判据 |
| :--- | :--- | :--- | :--- | :--- |
| **T2-01** | `event_schema.py` | §1.5, §2.10 (G-10), 修改清单 §2.1 | 确认离线编译器只读工具公开文档（AST 签名无查询参数），统一输出：`canonical_statement`、`abstract_G`、`fixed_inputs`、`fixed_outputs`、`supported_scope`、`unsupported_scope`（自由文本，零领域固定枚举）、跨领域通用 `side_effect ∈ {read_only, local_write, irreversible_external}` 及原文证据锚点；超过 2,500 tokens 的长文档支持无损分块编译并按文档 SHA256 缓存 | `grep_self_check.py` 0 违规；确认零领域词表、零 URL 规则、零工具名硬编码；锚点校验函数生效 |
| **T2-02** | `task_event_parser.py` | §1.5, §1.7, §2.10 (G-10) | 将查询解析为结构化多路初始子任务 DAG（$W_{\text{init}} = 2 \sim 3$），提取 `initial_given_inputs`、`required_deliverables`、`global_constraints`、`max_allowed_side_effect` 及每个节点的 `<D_S, I, G, O, C, J>` 与去偏 `abstract_G` | 核对输出 schema 与自由文本边界定义，零正则/领域硬编码 |
| **T2-03** | `m3_isomorphic_retriever.py` | §2.10 (G-10) | 实现 M3.2 **三通道多视图 RRF 初筛漏斗**（具体契约 BGE + 去偏 `abstract_G` BGE + 稀疏 BM25），单子任务保留 Top-10~12、整题候选池上限 24~30，并记录三通道各自排名 `pre_judge_view_ranks` 供 L3-1b 指标复算；保留通用 `side_effect` 等级硬兼容检查 | 单元测试验证跨域异构样例在 `abstract_G` 通道显著提权，且副作用越权工具被准确拦截 |
| **T2-04** | `m3_isomorphic_retriever.py` | §1.5, §2.4 (G-04) | 升级 `LLMScopeInclusionJudge`：采用结构化四步冲突与反例校验思维流程（判定 `exact_match | contained_valid | partial_need_bridge | disjoint_or_conflict`），强制要求 `doc_evidence` 引用文档原文且全冲突时返回空集 `[]` 并设 `abstained=true` | 核对提示词包含双向范围核验与安全拒选条款；无领域固定枚举判断 |
| **T2-05** | `m4_interface_composer.py` | §1.7, §2.9 (G-09) | **补齐真正闭环的 Round 2 二次定向 M3 检索**：打破 `Use ONLY exact tool IDs present in candidate_contracts` 死锁，允许 Round 2 对 `INSERT_PRE_BRIDGE / SPLIT_COARSE_NODE` 提出 `new_subtasks_to_retrieve`，由程序自动调用 M3（初筛 + 范围核验，单题最多 3 个新子任务）把真实桥接/拆细工具拉入候选池再绑定 | 核对 `m4_interface_composer.py` 中存在 Round 2 新增子任务触发 `retriever.search_m3` + `scope_judge` 的真实调用链，并记录 `round2_re_retrieval_calls` |
| **T2-06** | `m4_interface_composer.py` | §2.9 (G-09), §2.8 (G-08) | 升级 `verify_dag_static_closure`：废弃仅靠脆弱下划线分词 `_handle_matches` 的纯字符串依赖，改为**大模型语义标注 `input_sources / deliverable_producers` + 程序确定性图论校验（Kahn 无环、前驱合法性、已绑定非空输出、副作用不越界）**；实现硬剪枝 + 无硬违约时的**软回退（Soft-Fallback）**，限制 $W_{\max}=4, M_{\max}=6, R_{\max}=2$（ToolHop Exec $\le 3$） | 单元测试覆盖：① 成环被剪；② 副作用越权被剪；③ 悬空未闭合被剪；④ 全冲突真拒选返回 `[]`；⑤ 无冲突软回退保留最优分支并置 `soft_fallback_used=true` |
| **T2-07** | `llm_client.py` | §2.1 (G-01), §2.11 (G-11) | 集成 27B 提示词长度预算保护（单次输入 $\le 12,000$ tokens，按优先级截断长原文而非截断系统协议与任务）与 JSON 截断/缺键重试统计字段 | 单元测试校验超长候选池自动受控截断且 JSON 校验字段落盘 |
| **T2-08** | `run_compliant_benchmarks.py` & `fair_llm_baselines.py` & `score_compliant_benchmarks.py` | §3.1, §3.3, 修改清单 §2.3 & §3 | 确保全套组件去掉消融开关齐全（去标准化阐述、去 `abstract_G` 视图、去范围包含判断、去副作用门控、去子任务拆解、去二次知识检索、去多路 DAG $W=1$、去静态闭合剪枝）；补齐 §3.1 中 L3/L4 全部过程日志字段与同预算强基线对齐计量 | 离线单元测试通过；`grep_self_check.py` 0 违规 |

---

### 5.3 `@m3m4-skills` 实现任务清单（论文三技能篇，目录 `research/paper_skills_m3m4_20261120/`）

| 任务编号 | 目标文件 / 模块 | 对应本文档章节 | 具体实现与修改要求 | G0 代码审核通过判据 |
| :--- | :--- | :--- | :--- | :--- |
| **S3-01** | `skill_compiler.py` & `skill_retriever_m3.py` | 修改清单 §2.2, `#57` 问题 4 | **彻底移除** `dom_spec` 中与早期自建探针一一对应的 3 个字段（`supports_safe_preview_or_draft`、`subset_polarity`、`numeric_domain`）及检索器中基于这 3 个字段的全部硬判断；改用纯自由文本 `supported_scope` 与 `unsupported_scope` 交给大模型范围核验，静态固定字段仅保留跨领域通用的 `fixed_inputs`、`fixed_outputs`、`side_effect ∈ {read_only, local_write, irreversible_external}` | `grep` 扫描这三个字段名在活跃代码中 0 命中；核对 `skill_retriever_m3.py` 静态门禁仅检查 `SIDE_EFFECT_ORDER` |
| **S3-02** | `skill_compiler.py` | §1.6, §2.10 (G-10) | 确认长文档 `SKILL.md`（> 2,500 tokens）离线编译覆盖完整功能、参数与限制章节（分块抽取合并，绝不只截开头丢失排斥范围），强制原文证据锚点 `is_anchored` 校验，零接触查询并按文档 SHA256 缓存 | 单元测试用 >3,000 token 模拟文档验证后半段 `unsupported_scope` 被完整提取且锚点存在 |
| **S3-03** | `skill_retriever_m3.py` | §2.10 (G-10), §2.4 (G-04) | 确认三通道 RRF 初筛漏斗（具体契约 BGE + 去偏 `abstract_G` BGE + 稀疏 BM25）输出 `pre_judge_view_ranks`；升级 `SCOPE_INCLUSION_JUDGE_SYSTEM` 采用 §2.4 结构化冲突与双向反例核验协议，强制引用原文 `ev` 且全冲突返回空列表 `abstained=true` | 核对提示词与返回解析代码；单元测试验证跨域同构召回、反义冲突拒选与空集返回 |
| **S3-04** | `skill_planner_m4.py` | §1.8, §2.9 (G-09) | 确认 Round 2 `DAG_KNOWLEDGE_EVOLVE_SYSTEM` 提出 `INSERT_PRE_BRIDGE / SPLIT_COARSE_NODE / MERGE_HIGH_ORDER` 后，**程序对所有新增/拆细节点真实触发二次 M3 检索与范围核验**（单题新增检索上限 3 个节点），再统一进入 Round 3 静态闭合校验；控制 $W_{\text{init}}=2\sim 3, W_{\max}=4, M_{\max}=6, R_{\max}=2$ | 审查 `skill_planner_m4.py` 存在 Round 2 新增子任务真实回调 M3 的代码路径，记录 `round2_re_retrieval_calls` |
| **S3-05** | `skill_planner_m4.py` | §2.8 (G-08), §2.9 (G-09) | 强化 Round 3 确定性图论校验（Kahn 无环 + 拓扑前驱存在性 + 节点绑定合法性 + 交付物覆盖 + 副作用等级不越界），明确区分**全冲突真拒选（返回 `[]`）**与**无硬违约软回退（保留最优合法分支并置 `soft_fallback_used=true`）** | 干跑单测覆盖成环剪枝、副作用剪枝、断链剪枝、真拒选与软回退 5 种分支 |
| **S3-06** | `skill_planner_m4.py` & `run_skills_experiments.py` | `#57` 问题 4, §3.1, 修改清单 §3 | **补齐完整 M4 级独立去门控消融**（解决 `#57` 指出的“仅有 `m3only` 去门控、尚无完整 M4 去门控消融”缺口），并补全全部组件去掉消融开关（去标准化阐述、去 `abstract_G` 视图、去范围包含判断、去完整 M4 门控、去子任务拆解、去二次知识检索、去多路 DAG $W=1$、去静态剪枝） | 核对消融配置表完整覆盖全部 8 项独立开关 |
| **S3-07** | `run_skills_experiments.py` & `score_skills_independent.py` | §3.1, §3.3, 修改清单 §2.2 | 确保 `controlled_mechanisms` 与 `safety` 严禁进入主表（仅在机制诊断附表标明自建），主表只放公开基准（`SRA-26262 / GoS-200 / GoS-500 / Native-209`）并同步输出“全分母”与“库内可覆盖分母”双口径，完整记录 §3.1 全部 L3/L4 过程日志字段与 `equal_budget_baselines.py` 预算对齐计量 | 干跑评分脚本验证双分母、McNemar $p$ 值、Bootstrap 95% CI 与全部过程指标可无报错复算 |
| **S3-08** | `llm_client.py` | §2.1 (G-01), §2.11 (G-11) | 集成单次输入 token 预算保护（$\le 12,000$ tokens，按优先级保护协议与查询）与 JSON 截断/重试健康监控字段 | `test_interfaces_dryrun.py` 与 `grep_self_check.py` 全部通过（0 违规） |

---

### 5.4 G0 代码审核联合一票否决总核对表（供 `@coordinator` 与 `@audit-verifier` 签字使用）

在任一分支获准启动任何 `train / dev` 运行之前，必须**全部勾选通过**（任一项不通过即退回整改）：

- [ ] **红线 1（零测试集机制与污染隔离）**：无任何源自测试集（含 `valid_unseen` ep36/37、`valid_seen` ep3/21、历史曝光题）的规则或搜索启发式；`valid_seen` 不再作为干净测试集；`v2` manifest 的 `dev/test` 哈希与 `v1` 逐字节一致。
- [ ] **红线 2（`#58` 新增机制来源门禁）**：所有执行/搜索辅助增强（特别是 **G-02 执行期工作记忆**）在 G0 默认关闭（`False`），留待 G1 `dev_tune` 登记具体失败轨迹 ID 证据后再经 G2 留一验证启用。
- [ ] **红线 3（零环境/领域专用规则与人工技巧）**：核心算法代码与提示词中零实体词表、零领域固定枚举（含清理 `dom_spec` 三字段）、零观测正则、零人工操作策略、`grep_self_check` 违规数 `= 0`。
- [ ] **红线 4（基线绝对公平）**：同一模型、同一候选池、同一官方环境说明（含反思器！）、同一 `PromptBudgetManager`、同一格式重试器、同一 LLM 调用预算强基线。
- [ ] **红线 5（方法细节 100% 原汁原味落位）**：M1 四步（含真实边界探测 + 100% 无抽样全量回放与过宽正交拆分 + 冻结前全库回归）、M2 真物理切片多层递归 + 逆向差集、M3 长文标准化 + 三通道 RRF + 四步反例范围包含核验、M4 真正 Round 2 二次定向检索 + 混合静态闭合剪枝与软回退，均逐行对照代码存在且通过离线干跑单元测试。
- [ ] **红线 6（全套消融与日志可审计）**：§3.1 所需全部 L1–L4 过程指标字段与全部组件去掉消融开关（含技能篇完整 M4 去门控消融）已接入 `.jsonl` 落盘，可供 `@audit-verifier` 独立复算。
