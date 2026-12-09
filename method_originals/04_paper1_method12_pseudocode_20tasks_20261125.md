# 论文一（纯净方法一 + 方法二）严格规范伪代码（V7.0-RC2 双审定稿）与 20 题全链路推演总纲

> **编写与修订日期**：2026-11-25（**V7.0-RC2**：已完整吸收 `@audit-verifier` 事前零作弊合规审查 [V7_0_伪代码事前合规与零作弊审查报告_20261125.md](file:///home/jph/W1/V7_0_伪代码事前合规与零作弊审查报告_20261125.md) 3 项红线 + `@method-designer` 6 项 9B 形式化工程加固与 8 套扁平 JSON Schema 规格）  
> **适用范围**：论文一《基于事件语义槽位、双轨可规划泛化与接口逆向回溯的智能体技能自演化》（纯净方法一 + 方法二，新建物理隔离包 `unified_core_v7/`，零改动旧 `unified_core/`，暂不掺入方法三跨域去偏投影与方法四多路搜索）  
> **核心依据**：
> 1. 原始理论设计稿：[media_1795143404414_c8f6d0d8.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1795143404414_c8f6d0d8.pdf)（新戴维森事件语义学、五元固定槽位 $\langle D_S, I, G, C, J\rangle$、接口状态 $S_{\text{mid}}$、可计量受控泛化 MCG、方法一 5.3.1 与方法二 5.3.2）
> 2. 原始局限性与机理证明稿：[media_1794703890447_f0e3ad89.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1794703890447_f0e3ad89.pdf)（4.3.1 局限性一 4 大表象与 4.3.2 局限性二长程归因死结）
> 3. 用户 2026-11-25 方法论口述终版硬规范（事件语义六大语法槽位显式补全、轨迹与契约技能分离、双轨正交泛化全层级保留、范围内主动多任务探索后综合多轨迹归纳 + 失败注意事项沉淀、后续范围内新任务渐进补充完善 + 100% 全量回放、严格先伪代码后推演再编码验收）
> 4. 零作弊学术诚信铁律：[constraint_prompt.md](file:///home/jph/.gemini/antigravity/brain/1ec77ade-4a67-40eb-ad38-dba5b985a041/constraint_prompt.md)（零 `test` 泄漏、零环境专用词硬编码、零答案暗示、100% 公平对称、全过程可经外部独立逐行审计）

---

## 第一章：高频偏离与硬约束警示录（置顶铁律，编码前必读）

通过对 `V6.0–V6.5` 现行代码（[m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py)）及 `V6.5` 真实运行产物（[alf_v65_equiv_hypergraph.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_v65_equiv/library/alf_v65_equiv_hypergraph.json)、[m2_train_diagnostics.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_v65_equiv/m2_train_diagnostics.jsonl)）的逐行复盘，沉淀以下 **8 条反复偏离原方法论的致命错误与永久红线**，今后每一轮实现与实验验收必须逐条对账：

| 编号 | 过往 `V6.0–V6.5` 反复踩坑的偏离表现（带实证铁证） | 违背的原方法核心机理 | V7.0 铁律约束（不可违背） |
| :--- | :--- | :--- | :--- |
| **警-01** | **跳过“事件语义六大语法槽位显式补全”，直接写自由文本 `scope`**：导致 `V6.5` 把纯观察动作 `look` 错切成独立原子技能（`establish_initial_room_context_1`），把运行期偶然找到物品的容器 `dresser` 污染为显式参数 `source_container`，甚至把容器乱命名为 `extra_entity`、`unique_identifier_of_desklamp`。 | 事件语义化必须先把每段子任务的**六大语法槽位（定语+主语、副词/状语、核心谓词、宾语修饰语[定语/表语/量词]、受事宾语、补语[目标位置/工具/约束]）**显式补全（缺失填 `default_in_env`），再确定性映射到五元固定槽位 $\langle D_S, I, G, C, J\rangle$ 与 $S_{\text{mid}}$，才能实现全局可比。 | **所有任务解析与技能范围声明必须强制绑定标准 `EventSemanticFrame`（六大语法槽位）**；缺失项显式标注 `default_in_env`，运行期偶然发现的初态位置标为 `runtime_discovered`，严禁混入显式适用范围参数；禁止将无状态跃迁的纯观察步单独建技能。 |
| **警-02** | **混淆“原始轨迹（Trajectory）”与“标准契约技能（Skill）”**：`V6.5` 没有独立轨迹库，直接把单条成功轨迹转译为 `L0` 技能，且所有技能均无标准示例字段（实测 `has_exemplars=False` 占 18/18）。 | 单次交互记录只叫**轨迹**，不是技能！标准技能必须拥有清晰的六要素契约结构：**适用范围（按六槽事件语义定义）、标准输入输出接口（I/O & $S_{\text{mid}}$）、结构化流程内容（`procedure`/`call_graph` + `case_guards`）、代表性示例（`exemplars`）、常见失败注意事项（`pitfalls`）、全量验证集（`verified_task_ids`）**。 | 建立独立 `TrajectoryStore` 保存所有原始成功/失败轨迹；`SkillContract` 严格按六要素 Schema 构造，缺任一必需字段禁止入库。 |
| **警-03** | **泛化顺序彻底颠倒（“单轨迹拍脑袋猜泛化流程 → 再跑 1–2 个探针验收”）**：`V6.5` 的 `plan_and_execute_var_expansion` 先凭单条 `L0` 臆想写出 `L1` 流程，探索完拿到多条新成功轨迹却不综合重总结，导致 `L1/L2` 的 `value` 仍残留旧具体词（如 `workflow_L1:cool_and_place_object_on_dinin_17` 中 `target_entity.value='pan'`），或一失败就割裂成碎片 `_split_8`。 | 泛化技能必须按**“规划放开哪 1 个槽位及范围 $\to$ 在该范围内主动采样/合成多个任务探索执行（失败用方法二救活得成功轨迹并记失败归因）$\to$ 综合多条成功轨迹提炼与范围 100% 对齐的通用流程 + 条件守卫 + 示例 + 注意事项 $\to$ 范围内全部任务 100% 回放校验”**！单条轨迹总结不出真泛化！ | **强制“先规划范围 → 再主动多任务探索收集 $\ge 2$ 条异构成功轨迹 + 失败归因 → 再综合多轨迹归纳技能体 → 最后全量回放校准”**；严禁仅凭单条轨迹改写字符串即宣称晋升泛化层！ |
| **警-04** | **类 PyTorch 流程组合未真正绑定共享子函数与超边**：实测 `V6.5` 产出 `composite_hyperedges = 0`；且 `cool` 任务没有复用已学好的 `acquire` 和 `place` 原子子函数，而是硬造新怪胎 `acquire_and_cool_object`，更未将双物品任务用外层量词循环 `Loop(Q=∃=2)` 零冗余复用单物品子函数。 | 流程层级泛化应如 PyTorch 库函数架构：复杂任务拆为有序原子子函数调用图 + 接口契约 $O_k \models I_{k+1}$ + 量词循环控制流，不同复杂任务 **100% 共享共用同一套原子子函数**；复合流程自身再向上做抽象泛化，构成真正的双边超图 $(E_{\text{comp}}, E_{\text{abst}})$。 | 强制复合工作流 `call_graph` 只能调用已验证的原子子技能并显式注册有向超边 $e_{\text{comp}} \in E_{\text{comp}}$；遇到定数量词 $Q=\exists_{=m}$ 必须由工作流控制流循环调用单对象原子子函数，严禁复制双份底层原子技能。 |
| **警-05** | **既不保留低层具体通道，又一刀切禁止后续补充完善泛化技能**：`V6.5` 为防遗忘强行禁止更新已入库泛化技能（迫使生成大量 `_split` 补丁碎片），同时检索端未能严格做到“先精确匹配最具体低层、无则逐层向上找最小包含泛化层”。 | 一方面**所有抽象层级必须保留**（底层轨迹、具体 `L0`、泛化 `L1/L2` 并存），调用时**优先低层精确匹配，无则逐层向上找包含范围的泛化技能**；另一方面因探索预算有限，泛化技能**允许在后续遇到范围内未达预期新任务时补充完善（增补守卫/细化流程/沉淀注意事项），但必须对覆盖的全部任务执行 100% 全量回放验证**（Copy-on-Write 事务提交，绝不允许退化遗忘）。 | 检索强制 `L0 → L1 → L2` 严格由具体到抽象、同层取最小覆盖域；范围补充完善采用 **Copy-on-Write + 100% 全量回放门禁**，通过即原子升级版本，冲突不可调和才正交分裂或收缩边界。 |
| **警-06** | **方法二在长程探索失败题上被 `Type_B` 短路失灵**：`V6.5` 日志显示 Seed 3（`clean Spoon`）与 Seed 5（`heat Plate`）连续 6 次诊断均输出 `first_unachieved_stage_id=None`，落入兜底退化、45 步超时全败。 | 方法二必须先做**大段串联逻辑完备性预检（公式 5.5）** $\to$ 免执行核验各阶段分界快照 $\hat{s}_{t_k} \models S_{\text{mid}}^{(k)}$ 锁定首个未达标大段 $\to$ 逐层细化 + 逆向目标回溯 $\Delta O_k = \text{Regress}(I_{k+1}) \setminus \hat{O}_k$ 一次精准定位根因并修改得成功轨迹，效率远超盲目反思。 | **严禁 `first_unachieved_stage_id=None` 跳过阶段定位！** 任何失败轨迹必定位首个未满足 $S_{\text{mid}}^{(k)}$ 的大段：若为状态变换/前置约束类故障，执行物理切片递归细分 + 逆向状态差集计算；若为部分可观测搜索未达标大段，直接基于公开观测做**探索覆盖差集逆向回溯**（列出已查空源 vs 未查/未打开源），1 次定位直击缺口！ |
| **警-07** | **小打小闹式补丁迭代，未在推演与伪代码层面彻底对齐就盲目开跑实验**：导致改一个 Bug 冒三个新 Bug，且实验日志从未逐环节核对智能体每一步的输出是否严格贴合预期 Schema 与理论机理。 | 必须遵循“**理论建模与形式化校验 $\to$ 严格限定每步 `INPUT/OUTPUT` 的完整伪代码 $\to$ 用 20 道真实任务严格对照伪代码手动全推演并修透所有细节漏洞 $\to$ 严格逐行对照伪代码重构代码 $\to$ 小规模等效数据集逐环节核验输出与理论完全一致 $\to$ 逐步扩大至全量测试集冲 95%–98%+**”。 | 本规范文档签字确认且 20 题全推演零漏洞前，绝不启动新编码与大跑；编码后每一阶段必做逐模块输入输出断言验收。 |
| **警-08** | **把领域/环境特例写死进通用内核或偷看测试集调参**：任何为 ALFWorld 硬编码词表、动作映射、容器列表或偷看 `clean_test` 的行为都会直接被外部审查判定作弊。 | 同构自演化框架必须完全域无关（Domain-Agnostic），只使用环境公开的官方规则 `env_rules`、公开观测 `obs` 和纯 `train` 集。 | 所有事件语义槽位、MCG 范围变量、方法二回溯算子、探索状态去重均仅依赖通用结构逻辑与运行时公开观测文本，**零环境硬编码词、零 `test` 接触**。 |

---

## 第二章：方法一 + 方法二 端到端严格规范伪代码（V7.0 规格书）

### 2.1 形式化数据结构与严格 Schema 契约

在进入算法流程前，首先严格分离**原始轨迹（Trajectory）**与**标准契约技能（Skill）**，并用**六大事件语义语法槽位**作为全系统唯一统一的范围坐标系。

```text
================================================================================
SCHEMA 1: SlotValue（单个事件语义槽位的标准化取值与范围刻画）
================================================================================
SlotValue := {
    raw_phrase         : str,          // 原句中对应词组（缺失则为空串 ""）
    canonical_value    : str,          // 标准化值；若原句省略必须显式补全为:
                                       //   - "agent" (施事主语默认)
                                       //   - "default_in_env" (修饰/方式/属性默认)
                                       //   - "runtime_discovered" (仅初态搜索源等运行期未知位置)
    domain_type        : Enum("concrete", "domain_set", "default_in_env", "runtime_discovered"),
    domain_desc        : str,          // 若 domain_type="domain_set"，明确可判定范围描述（如 "any_portable_item"）
    exclusions         : Set[str],     // 经实测校准排除的域外子类型/约束（默认 ∅）
    verified_instances : Set[str],     // 已通过 100% 实测回放验证的具体取值集合（绝不虚标！）
    is_task_arg        : bool          // True 当且仅当该槽位值显式来自任务指令并可作为函数形参
}

================================================================================
SCHEMA 2: EventSemanticFrame（新戴维森事件语义六大语法槽位显式补全帧）
================================================================================
EventSemanticFrame := {
    // ---- 六大语法槽位（逐项显式补全，绝不省略！） ----
    slot1_subject_with_attr : {
        subj_attr : SlotValue,         // 1a. 主语定语（默认 "default_in_env"）
        subject   : SlotValue          // 1b. 施事主语 Agent(e, u)（默认 "agent"）
    },
    slot2_adverbial         : SlotValue, // 2. 状语/副词 Advmod(e)（方式/时序/条件，默认 "default_in_env"）
    slot3_predicate         : SlotValue, // 3. 核心事件谓词 ActionType(e)（纯由 LLM 依据 env_rules 与 H_lib 已有活跃谓词表自由归纳，零硬编码词表！）
    slot4_object_modifier   : {
        obj_attr_pred : SlotValue,     // 4a. 宾语定语/表语 Attr(x)（无则 "default_in_env"，零领域枚举）
        quantifier    : Enum("exists_1", "exists_k", "forall"), // 4b. 量词 Q
        quant_count   : Optional[int]  // 若 exists_k 则记录具体个数 k（如 2），否则 null
    },
    slot5_object            : SlotValue, // 5. 受事宾语 Patient(e, x)（实体实例序号规范化策略下沉至 EnvAdapter，防误伤 AppWorld/WebShop 订单/SKU）
    slot6_complement        : {
        instrument_or_tool    : SlotValue, // 6a. 手段/装置/工具补语 Instrument(e, tool)（题面未显式指明时诚实填 "default_in_env"，绝不臆造！）
        target_or_destination : SlotValue, // 6b. 目的地/目标容器/产出目标 Dest(e, dest)（无则 "default_in_env"，与 6a 严格正交分离）
        extra_constraint      : SlotValue  // 6c. 附加硬约束 Constraint(e)（如禁止项/保序项，无则 "default_in_env"）
    },
    // ---- 确定性映射的五元固定结构槽位 <D_S, I, G, O, C, J>（由 Python 根据上述六槽确定性编译，绝不让 9B 重复吐出 280 叶子字段！） ----
    five_tuple : {
        D_S : str,   // 实体与状态域（由 slot5_object + slot6_complement 导出）
        I   : str,   // 前置初始状态条件（t=0，含上一阶段交接接口 S_mid）
        G   : str,   // 核心功能目标意图（由 slot3_predicate + slot4 + slot5 + slot6 导出）
        O   : str,   // 后置结果状态 / 接口状态见证 S_mid（严格可由公开观测验证）
        C   : str,   // 过程与硬约束（含 slot2_adverbial + extra_constraint + exclusions）
        J   : str    // 阶段完成判定断言（可执行/可核验的状态见证准则）
    },
    polarity_tag : str // 动态规范化的核心操作极性标签（零环境词硬编码，由 Algo 2 持久化谓词关系缓存保障等价/互斥对齐）
}

================================================================================
SCHEMA 3: RawTrajectory（原始轨迹档案 —— 严格区别于“技能”！）
================================================================================
RawTrajectory := {
    traj_id            : str,
    task_id            : str,          // 底层强制校验 task_id ∈ allowed_train_ids（物理剔除 dev_tune/dev_loo/clean_test）
    task_text          : str,
    steps              : List[{step_idx: int, obs_before: str, admissible_brief: str, action: str, obs_after: str}],
    stage_spans        : List[{iter_idx: int, subtask_idx: int, t_start: int, t_end: int, s_mid_observed: str, achieved: bool}],
    won                : bool,
    total_steps        : int,
    used_skill_ids     : List[str],
    m2_attributions    : List[FailureAttribution] // 若经历失败与方法二定位，完整留档
}

================================================================================
SCHEMA 4: SkillContract（标准契约技能 —— 唯一可入超图技能库的知识单元）
================================================================================
SkillContract := {
    skill_id           : str,          // 如 "atom_L0:acquire_book_1", "atom_L1:acquire_item_2", "wf_L2:heat_and_place_11"
    name               : str,          // 简洁语义化函数名（泛化层严禁残留单个具体实例词！）
    kind               : Enum("atomic_skill", "composite_workflow"),
    abstraction_level  : int,          // 0 (最具体技能) < 1 (单维泛化) < 2 (多维泛化) ... 全层级永久保留！
    version            : int,          // 初始 1；经 Algo 7 范围内渐进补充并通过 100% 回放后 +1

    // 1. 适用范围（必须严格按事件语义六槽 + 五元槽位定义，确保全局可逐槽精确对比）
    scope              : EventSemanticFrame,

    // 2. 标准输入输出接口契约（类 PyTorch 函数签名）
    io_interface       : {
        formal_params  : Dict[str, SlotValue],  // 仅包含 is_task_arg=True 的显式形参
        pre_state_I    : str,                   // 入口前置状态契约
        post_state_O   : str,                   // 出口接口状态见证 S_mid
        verify_rule    : str                    // 基于公开观测的确定性/事实完成判定准则
    },

    // 3. 流程化技能内容（二选一，职责绝对分离）
    procedure          : List[str],    // 仅 atomic_skill 使用：严格基于实测成功轨迹归纳的标准执行规程
    case_guards        : List[{        // 经主动探索/渐进完善固化的显式 if-else 边界分支守卫
        condition      : str,          //   如 "if target receptacle is observed closed"
        branch_action  : str,          //   如 "open receptacle before moving object into it"
        verified_by    : List[str]     //   触发并验证该守卫的真实训练任务 ID 列表
    }],
    call_graph         : List[{        // 仅 composite_workflow 使用（类 PyTorch 主控函数体）
        step_idx               : int,
        control_flow           : Enum("sequential", "loop_quantifier"), // 支持量词循环 Q=exists_k
        loop_var               : Optional[str],// 若 loop_quantifier，绑定循环变量及已处理实例排除约束
        callee_skill_id        : str,          // 必须指向 H_lib 中已验证的 atomic_skill（或下层 workflow）
        subtask_frame_template : Dict[str, str], // 模板化六槽签名（Algo 7 分裂旧节点时供 Algo 3 动态重查，彻底杜绝悬空指针！）
        arg_bindings           : Dict[str, str], // 形参映射，如 {"object": "$param.target_object"}
        expected_s_mid         : str,          // 本步出口接口状态断言 O_k（必须蕴含下一步入口 I_{k+1}）
        s_mid_check            : str
    }],

    // 4. 成功示例（源自 TrajectoryStore 的精炼实测代表案例，展示“如何调用/执行”）
    exemplars          : List[{
        traj_id        : str,
        concrete_args  : Dict[str, str],
        key_action_seq : List[str],    // 脱敏编号或保留代表性的精炼成功动作链（<=10步）
        outcome_note   : str
    }],

    // 5. 失败注意事项（源自探索与方法二归因提炼的通用避坑条款，零具体实例编号）
    pitfalls           : List[{
        trigger_cond   : str,          // 何种一般条件下易犯错
        common_error   : str,          // 智能体高频错误行为
        preventive_rule: str           // 严格符合官方语法的通用预防准则
    }],

    // 6. 实测验证与覆盖计量元数据（MCG 100% 对齐证据）
    verified_task_ids  : Set[str],     // 全量回归测试集（所有该技能声称覆盖且已通过 100% 独立回放的任务）
    mcg_audit          : {
        expanded_slot  : Optional[str],// 相对父/子底层放开的语法槽位名
        pos_probes_pass: int,
        neg_probes_rej : int,
        alignment_rate : float         // 必须严格 == 1.0 才允许入库/升级！
    }
}

================================================================================
SCHEMA 5: SkillHypergraph（有向多层级双边超图技能库）
================================================================================
SkillHypergraph H_lib := {
    V_atom     : Dict[skill_id, SkillContract],  // 全部抽象层级的原子技能（L0, L1, L2... 全保留）
    V_wf       : Dict[skill_id, SkillContract],  // 全部抽象层级的复合流程技能（L0, L1, L2... 全保留）
    E_abst     : Set[(child_id, parent_id, relaxed_slot_name)], // 抽象包含有向边（L_k -> L_{k+1}）
    E_comp     : Set[(wf_id, Tuple[callee_id, ...], Tuple[S_mid, ...])], // 流程组合超边
    TrajStore  : Dict[traj_id, RawTrajectory]    // 独立原始轨迹库（明确非技能）
}
```

---

### 2.2 七大核心算法严格规范伪代码

以下 7 个算法共同构成**纯净方法一 + 方法二**的完整闭环。每个算法均严格限定了 **`INPUT`、`OUTPUT`、`PRECONDITION`、`POSTCONDITION` 与 `FAILURE_CONSTRAINTS`**，任何一步不满足后置约束都必须当场拦截修正，严禁误差向下游传播。

---

#### 算法 1：`EventSemanticParseAndDecompose`（复杂任务拆解 + 六大语法槽位显式补全 + 接口守恒预检）

```text
ALGORITHM 1: EventSemanticParseAndDecompose
INPUT:
  - task_text : str             // 自然语言任务描述（纯公开输入）
  - env_rules : str             // 环境公开官方语法规则（公平对称，无领域策略泄露）
  - init_obs  : str             // t=0 公开初始观测（仅用于确认初始状态 I_0，禁止偷看隐藏物）
OUTPUT:
  - ParsedTaskPlan := {
      task_frame      : EventSemanticFrame,       // 整体任务六槽语义帧
      outer_control   : {type: "sequential"|"loop_quantifier", count: int, distinct_instance_guard: bool},
      subtasks        : List[EventSemanticFrame], // 有序原子子任务流 [z_1, ..., z_M]，长度 1 <= M <= 5
      s_mid_chain     : List[str],                // 步间接口状态见证链 [S_mid_1, ..., S_mid_M]
      conservation_ok : bool                      // 公式 5.5 阶段边界连接不变量检验结果
    }
PRECONDITION:
  - task_text 非空；env_rules 仅含官方合法动作格式说明。
POSTCONDITION (刚性不变量，不满足不得返回):
  1. [六槽全补全] task_frame 及每个 z_m 的 6 个语法槽位均无 null/空值（省略项显式补全为 "agent" / "default_in_env" / "runtime_discovered"）；
  2. [无伪阶段] 每个 z_m 的 slot3_predicate 必须引起可观测状态净变化（O_m != I_m），严禁出现纯只读观察伪阶段（如独立 look 阶段）；
  3. [无偶然容器污染] 任何未在 task_text 中显式要求的前置源位置必须标为 domain_type="runtime_discovered" 且 is_task_arg=False；
  4. [量词折叠律 C] 若 task_text 含定数量词 Q=exists_k (k>=2)，则 outer_control.type="loop_quantifier", count=k, distinct_instance_guard=True，而 subtasks 仅描述单实例的原子流程！
  5. [接口守恒公理 5.5] I_1 <= init_obs AND ∀m<M: (O_m == s_mid_chain[m] |= I_{m+1}) AND (O_M |= task_frame.G)。

PROCEDURE:
  1. [事件与量词识别（9B 扁平输出 + 动态活跃谓词表引导，零硬编码！）]
     调用同构 LLM(P1: EVENT_PARSE, 4 顶层键, max_tokens=650)，输入仅含 `task_text`、`env_rules`、`init_obs` 及当前库动态生长的活跃谓词表 `ActivePredicates(H_lib)`（绝不硬编码任何环境动词/设备词表！）：
     a) 提取极简扁平 6 槽短串 -> `raw_task_slots` 与 `outer_loop (mode, count)`；
     b) 依据三条数学拆解律规划有序原子子任务列表 `raw_events`（每项仅输出极简短串 `{pred, obj_attr, obj, tool, dest, constr, o_witness}`）：
        - 拆解律 A（时序偏序切分）：凡存在先后连接词，按结果状态 `S_mid` 纵向切分；
        - 拆解律 B（状态跃迁桥接，含前置获取跃迁）：① 若 `init_obs` 表明主体在 $t=0$ 尚未获取/持有目标实体，而后续操作（改性、放置、检视等）以获取/持有该实体为前提，必须先拆出独立的前置获取原子阶段（$I_0 \to \text{acquired}$）；② 若任务要求宾语具备特定属性/状态修饰语或经历中间状态变化，按每次正交净状态跃迁切分；
        - 拆解律 C（量词循环折叠）：若 `Q = exists_k (k >= 2)`，将重复控制流提至 `outer_control`（并强制开启 `distinct_instance_guard=True`，要求迭代间不得重选已完成实体实例），内部原子事件流仅保留单实例操作。
  2. [Python 确定性编译完整六槽 `EventSemanticFrame` 与五元槽位（防 9B 嵌套截断！）]
     subtasks <- []
     FOR each raw e_m in raw_events:
       - 由 Python 确定性补全 6 大语法槽位并编译为 `SlotValue`：
         * 缺施事主语 -> `subject=("agent", concrete)`; `subj_attr=("default_in_env", default_in_env)`
         * 缺副词/定语/约束 -> `"default_in_env"`
         * **显式不丢槽 + 零先验臆造双铁律**：`slot6.instrument_or_tool` 与 `slot6.target_or_destination` 严格正交分离；**凡在 `task_text` 原文中明确出现的目的地或工具必须如实填入（并由 Python 确定性将末段显式目的地/工具同步上卷补全至 `task_frame`，防顶层漏槽！）**；**仅当**某设备或来源在 `task_text` 原文中完全未出现时，才诚实填 `"default_in_env"` 或 `"runtime_discovered"`！
         * 实体实例编号规范化下沉至 `EnvAdapter.normalize_entity_token(tok)` 声明策略（防止跨环境误伤 AppWorld/WebShop 的订单号/日期/SKU 参数！）
       - 由六槽确定性装配 `five_tuple = <D_S, I_m, G_m, O_m, C_m, J_m>` 与 `polarity_tag`
       - 校验 `O_m != I_m`（纯只读观察步合并丢弃，严禁建伪阶段）
       - subtasks.append(frame_m)
  3. [接口状态守恒静态预检（免环境执行，最多修补 2 轮）]
     FOR round = 1 to 2:
       ok, defect_msg <- VerifyInterfaceConservation(init_obs, task_frame, subtasks, outer_control)
       IF ok: BREAK
       subtasks <- LLM_RepairPlanInterfaces(task_text, subtasks, defect_msg) // 补齐缺失过渡阶段或对齐 I_{m+1}
     ASSERT ok == True (否则抛 ParseConservationError 告警，绝不静默放行残缺计划)
  4. RETURN ParsedTaskPlan(task_frame, outer_control, subtasks, [z.five_tuple.O for z in subtasks], ok)
```

---

#### 算法 2：`SlotWiseScopeCompare`（纯净方法一：六大事件语义槽位逐槽精确集合比较引擎）

> **设计目的**：彻底替代自由文本余弦/模糊比较，让**技能库入库前的全局关联约束**与**执行期的低层优先逐层匹配**都建立在精确、可解释、对称一致的逐槽集合代数之上。

```text
ALGORITHM 2: SlotWiseScopeCompare
INPUT:
  - scope_A : EventSemanticFrame   // 查询子任务（或待入库候选技能）的六槽语义范围
  - scope_B : EventSemanticFrame   // 库中已有技能的六槽语义范围
OUTPUT:
  - ScopeRelationResult := {
      relation        : Enum("EXACT_MATCH", "A_CONTAINED_IN_B", "B_CONTAINED_IN_A",
                             "HALF_OVERLAP_SPLIT", "DISJOINT", "CONFLICT"),
      slot_diffs      : Dict[slot_name, Enum("EQ", "A_SUB_B", "B_SUB_A", "DISJOINT", "CONFLICT")],
      single_gap_slot : Optional[str],  // 若仅 1 个语法槽位 DISJOINT 且其余全兼容，返回该槽位名（提示可规划泛化！）
      domain_tightness: int,            // scope_B 处于 domain_set 的槽位数（越小越具体，同层检索排序依据）
      evidence        : str
    }
PRECONDITION:
  - scope_A, scope_B 均已通过 Schema 2 六槽全补全校验。
POSTCONDITION:
  - 严格满足反对称性：Compare(A, B) == A_CONTAINED_IN_B  <==>  Compare(B, A) == B_CONTAINED_IN_A；
  - 极性相反或命中 exclusions 必返回 CONFLICT（零同域反义错检！）。

PROCEDURE:
  1. [Gate 1: 核心谓词极性与操作族门控（字符串等价短路 + 持久化 3 态语义缓存，防 9B 同义漂移！）]
     IF Norm(scope_A.polarity_tag) != Norm(scope_B.polarity_tag):
       // 按字典序规范双键查持久化缓存 pred_rel_cache[(min(pA,pB), max(pA,pB))]，未命中则调轻量 P2(3键) 判定三态：
       //   EQUIVALENT（如 examine_with_light vs look_under_lamp）-> 放行进入 Gate 2
       //   OPPOSITE_CONFLICT（同域反义/状态极性冲突）-> 一票否决返回 CONFLICT
       //   UNRELATED -> 若呈串联半交叉则返回 HALF_OVERLAP_SPLIT，否则返回 DISJOINT
       pred_rel <- CachedPredicateRelation(scope_A.polarity_tag, scope_B.polarity_tag)
       IF pred_rel == "OPPOSITE_CONFLICT":
         RETURN {relation: "CONFLICT", evidence: "opposite predicate polarity"}
       IF pred_rel == "UNRELATED":
         IF IsSequentialHalfOverlap(scope_A.five_tuple, scope_B.five_tuple):
           RETURN {relation: "HALF_OVERLAP_SPLIT", ...}
         RETURN {relation: "DISJOINT", evidence: "unrelated core operator"}

  2. [Gate 2: 硬约束与显式排斥域一票否决（exclusions 严格优先于 verified_instances！）]
     IF ViolatesExclusions(scope_A, scope_B.exclusions) OR HardConstraintContradict(scope_A.C, scope_B.C):
       RETURN {relation: "CONFLICT", evidence: "hard constraint or exclusion violation"}

  3. [Gate 3: 逐槽集合比较（对 6 大槽位的关键子项分别执行 SlotSubsetCheck）]
     KEYS = [slot1.subject, slot2.adverbial, slot3.predicate,
             slot4.obj_attr_pred, slot4.quantifier,
             slot5.object, slot6.instrument_or_tool, slot6.target_or_destination, slot6.extra_constraint]
     slot_diffs <- {}
     FOR k in KEYS:
       vA, vB <- GetSlot(scope_A, k), GetSlot(scope_B, k)
       // 规则 (a) 严守边界：仅当“二者均非显式任务形参 (not is_task_arg) 且至少一方为 runtime_discovered”时豁免；
       // 显式目标槽（is_task_arg=True）绝不允许被 runtime_discovered 或 default_in_env 越权通配！
       IF (not vA.is_task_arg) AND (not vB.is_task_arg) AND ("runtime_discovered" IN (vA.domain_type, vB.domain_type)):
         slot_diffs[k] = "EQ"; CONTINUE
       // 规则 (b): 两者均为 concrete 或 default_in_env -> 标准化字符串等价即 EQ，否则 DISJOINT
       IF vA.domain_type != "domain_set" AND vB.domain_type != "domain_set":
         slot_diffs[k] = "EQ" IF Norm(vA.canonical_value) == Norm(vB.canonical_value) ELSE "DISJOINT"
       // 规则 (c): B 为泛化域 domain_set，A 为 concrete -> 四级短路成员判定：
       //   ① in B.exclusions -> False（排斥域绝对优先！）
       //   ② in B.verified_instances -> True（O(1) 零 LLM 命中）
       //   ③ 持久化缓存 memb_cache[(Norm(val), Norm(desc), Hash(excl))] -> 返回缓存
       //   ④ 轻量 3 键 LLM P2 判定并落盘缓存
       ELSE IF vA.domain_type != "domain_set" AND vB.domain_type == "domain_set":
         in_dom <- CachedMembershipCheck(vA.canonical_value, vB.domain_desc, vB.exclusions, vB.verified_instances)
         slot_diffs[k] = "A_SUB_B" IF in_dom ELSE "DISJOINT"
       // 规则 (d): A 为泛化域，B 为 concrete -> 对称反推
       ELSE IF vA.domain_type == "domain_set" AND vB.domain_type != "domain_set":
         in_dom <- CachedMembershipCheck(vB.canonical_value, vA.domain_desc, vA.exclusions, vA.verified_instances)
         slot_diffs[k] = "B_SUB_A" IF in_dom ELSE "DISJOINT"
       // 规则 (e): 两者均为泛化域 -> 按字典序规范入参后执行双向反例判定，数学保证 Compare(A,B) 与 Compare(B,A) 严格反对称！
       ELSE:
         slot_diffs[k] = SymmetricDomainSetRelationCheck(vA, vB)

  4. [Gate 4: 笛卡尔积确定性合取映射]
     disjoint_keys <- [k for k, r in slot_diffs.items() if r == "DISJOINT"]
     IF len(disjoint_keys) > 0:
       single_gap <- disjoint_keys[0] IF (len(disjoint_keys) == 1 AND AllOthersCompatible(slot_diffs)) ELSE None
       RETURN {relation: "DISJOINT", slot_diffs, single_gap_slot: single_gap, ...}
     has_a_sub_b <- any(r == "A_SUB_B" for r in slot_diffs.values())
     has_b_sub_a <- any(r == "B_SUB_A" for r in slot_diffs.values())
     IF (not has_a_sub_b) AND (not has_b_sub_a):
       rel <- "EXACT_MATCH"
     ELSE IF has_a_sub_b AND (not has_b_sub_a):
       rel <- "A_CONTAINED_IN_B"
     ELSE IF has_b_sub_a AND (not has_a_sub_b):
       rel <- "B_CONTAINED_IN_A"
     ELSE:
       rel <- "DISJOINT" // 互不真包含（交叉不可直接复用）
     tightness <- count(k in KEYS where GetSlot(scope_B, k).domain_type == "domain_set")
     RETURN {relation: rel, slot_diffs, single_gap_slot: None, domain_tightness: tightness, ...}
```

---

#### 算法 3：`BottomUpHierarchicalRetrieveAndBind`（纯净 M1 检索：先精确低层 → 再逐层向上泛化 + 流程/子函数双轨复用）

```text
ALGORITHM 3: BottomUpHierarchicalRetrieveAndBind
INPUT:
  - plan  : ParsedTaskPlan      // 算法 1 输出的标准化事件语义计划
  - H_lib : SkillHypergraph     // 当前演化出的超图技能库（可为空）
OUTPUT:
  - BoundExecutionPlan := {
      matched_wf_id      : Optional[str],        // 若命中复合流程技能则记录 ID
      wf_arg_bindings    : Dict[str, str],       // 绑定到当前任务的显式实参
      stage_bindings     : List[{
          stage_idx      : int,
          subtask_frame  : EventSemanticFrame,
          bound_skill    : Optional[SkillContract], // 最终分配执行的原子技能（低层具体优先！）
          match_status   : Enum("EXACT_L0", "CONTAINED_GEN", "GAP_EXPANDABLE", "GAP_NEW"),
          expand_hint    : Optional[{base_skill_id: str, gap_slot: str}]
      }]
    }
PRECONDITION:
  - plan.conservation_ok == True。
POSTCONDITION:
  1. [低层优先原则] 若某子任务同时被 L0 精确技能与 L1/L2 泛化技能覆盖，必返回 L0；同层多个泛化技能覆盖时，必返回 domain_tightness 最小（最紧覆盖）且 verified_task_ids 最多的技能；
  2. [零越权绑定] 任何返回 bound_skill 必满足 SlotWiseScopeCompare(subtask, bound_skill.scope) ∈ {EXACT_MATCH, A_CONTAINED_IN_B}；
  3. [跨任务部分复用] 即使整任务未命中任何 Workflow，只要中间任一子任务命中库中原子子技能，即可立即绑定复用（实现跨任务知识迁移！）。

PROCEDURE:
  // ---- Phase 1: 尝试整任务匹配复合工作流 V_wf（严格按抽象层级 L=0 -> 1 -> 2 从低到高！）----
  matched_wf <- None
  FOR level in sorted(distinct_levels(H_lib.V_wf)):   // 0, 1, 2...
    cands <- []
    FOR wf in H_lib.V_wf.values() where wf.abstraction_level == level:
      IF wf.outer_control != plan.outer_control: CONTINUE
      cmp <- SlotWiseScopeCompare(plan.task_frame, wf.scope)
      IF cmp.relation IN ("EXACT_MATCH", "A_CONTAINED_IN_B"):
        args_ok, actual_args <- BindFormalParams(plan.task_frame, wf.io_interface.formal_params)
        IF args_ok:
          cands.append((cmp.domain_tightness, -len(wf.verified_task_ids), wf, actual_args))
    IF cands 非空:
      matched_wf, wf_args <- min(cands)[2], min(cands)[3]
      BREAK // 低层命中立即停止向上搜索！

  // ---- Phase 2: 展开每个子任务并按“具体优先”绑定最优原子子技能 ----
  // 说明：即使命中了 L2 泛化工作流（如 Place_Any_Object_On_Any_Receptacle），
  // 展开具体参数后，若库中恰好有针对当前具体物体/容器的 L0 精确子技能，依然优先选用更精准的 L0！
  stage_bindings <- []
  target_subtasks <- InstantiateFromWorkflow(matched_wf, wf_args, plan) IF matched_wf ELSE plan.subtasks
  FOR idx, z_m in enumerate(target_subtasks):
    best_skill, best_status, expand_hint <- None, "GAP_NEW", None
    FOR level in sorted(distinct_levels(H_lib.V_atom)):   // 严格 L0 -> L1 -> L2
      level_hits <- []
      FOR sk in H_lib.V_atom.values() where sk.abstraction_level == level:
        cmp <- SlotWiseScopeCompare(z_m, sk.scope)
        IF cmp.relation == "EXACT_MATCH":
          level_hits.append((0, 0, -len(sk.verified_task_ids), sk, "EXACT_L0" if level==0 else "CONTAINED_GEN"))
        ELSE IF cmp.relation == "A_CONTAINED_IN_B":
          level_hits.append((1, cmp.domain_tightness, -len(sk.verified_task_ids), sk, "CONTAINED_GEN"))
        ELSE IF cmp.relation == "DISJOINT" AND cmp.single_gap_slot is not None AND expand_hint is None:
          expand_hint <- {base_skill_id: sk.skill_id, gap_slot: cmp.single_gap_slot}
      IF level_hits 非空:
        _, _, _, best_skill, best_status <- min(level_hits)
        BREAK // 严格低抽象层优先！
    stage_bindings.append({
      stage_idx: idx, subtask_frame: z_m, bound_skill: best_skill,
      match_status: best_status if best_skill else ("GAP_EXPANDABLE" if expand_hint else "GAP_NEW"),
      expand_hint: None if best_skill else expand_hint
    })

  RETURN BoundExecutionPlan(matched_wf.skill_id if matched_wf else None, wf_args, stage_bindings)
```

---

#### 算法 4：`ContractGuidedExecute`（受技能契约、接口状态检查与探索去重护栏约束的执行器）

```text
ALGORITHM 4: ContractGuidedExecute
INPUT:
  - env           : EnvAdapter
  - bound_plan    : BoundExecutionPlan
  - max_steps     : int
  - repair_hints  : Optional[M2RepairGuidance]  // 仅训练期方法二修复重跑时非空；测试期及回放期强制为 None！
OUTPUT:
  - raw_traj      : RawTrajectory               // 含完整步序列、每阶段物理起止步号与边界观测快照
PRECONDITION:
  1. [零提示铁律] 测试期与 100% 回放门禁调用时，必须强制 ASSERT(repair_hints is None)；
  2. [基线 100% 公平对称铁律（红线 1）] 任何不依赖绑定技能的通用轨迹状态摘要（`SummarizePublicActionHistory`：仅输出重复 `(action, obs)` 环、无观测变化的无效动作等纯语法无关统计）必须在全基线（ReAct/Reflexion/ReAct+lib）与 Ours 上一字不差对称开启或同时关闭，严禁 Ours 独享外部记忆外挂！
  3. [零环境句式正则禁令] 严禁编写任何匹配特定环境观测模板的正则（如 `"you see nothing"` / `"is closed"`）；`completed_instance_ids` 仅在绑定 `loop_quantifier` 工作流时生效，按当前任务 `slot5.object` 动态词元匹配公开实体实例 token（完全域无关），并设独立消融 `wo_loop_instance_guard` 与 `wo_factual_guard`！
POSTCONDITION:
  - 每个阶段推进前必有公开观测事实证据验证 O_m 达成；
  - `FactualGuardCheck` 坚持 0-LLM 纯确定性校验（零额外推理算力偏差）；`VerifyPostStateFromPublicObs` 仅在 Actor 声明 `stage_done_claim=True` 或公开观测出现显著状态跃迁时按需触发（避免每步双调 LLM 拖慢 3×）。

PROCEDURE:
  obs, info <- env.reset()
  step_idx <- 0; trace <- []; stage_spans <- []
  iterations <- bound_plan.outer_control.count (默认 1)
  loop_guard_active <- (bound_plan.matched_wf_id is not None) AND (bound_plan.outer_control.type == "loop_quantifier") AND bound_plan.outer_control.distinct_instance_guard
  completed_instance_ids <- set()

  FOR iter_i = 1 to iterations:
    FOR each st in bound_plan.stage_bindings:
      t_start <- step_idx + 1
      // [零步门控（严格防循环新迭代误跳过！）]
      // 仅允许在 (iter_i == 1) 或 (本轮已推进到后续阶段 s_pos > 0) 时检验自然满足；
      // 当开启新一轮实例迭代的首阶段 (iter_i >= 2 且 s_pos == 0) 时，严禁拿上一轮旧观测 0 步跳过！
      IF (iter_i == 1 OR st.stage_idx > 0) AND VerifyPostStateFromPublicObs(st.subtask_frame.five_tuple.O, obs, completed_instance_ids):
        stage_spans.append({iter_idx: iter_i, subtask_idx: st.stage_idx, t_start: step_idx, t_end: step_idx,
                            s_mid_observed: obs, achieved: True})
        CONTINUE

      // 组装本阶段清晰、具体的技能上下文（若命中技能，则带入标准六要素：范围+I/O+流程+守卫+示例+注意事项）
      skill_prompt_block <- RenderSkillContractBlock(
          skill=st.bound_skill,
          concrete_subtask=st.subtask_frame,
          completed_instance_ids=completed_instance_ids if loop_guard_active else set(),
          repair_hints=repair_hints
      )
      WHILE step_idx < max_steps:
        // 纯语法无关公开轨迹摘要（与所有基线 100% 公平对称！）
        sym_history_brief <- SummarizePublicActionHistory(trace)
        // 单次轻量 P8 调用（3 键：{thought, action, stage_done_claim}），零额外步间 LLM 负担
        action, stage_done_claim <- ActorLLM_NextAction(env.rules, skill_prompt_block, sym_history_brief, obs, admissible_actions)
        // 0-LLM 纯确定性事实门控：合法动作集校验 + 连续无效重复动作拦截 + (仅绑定 loop 工作流时) 跳过已完成实例
        action <- DeterministicFactualGuard(action, obs, admissible_actions, completed_instance_ids if loop_guard_active else set(), trace)
        next_obs, reward, done, info <- env.step(action)
        step_idx += 1
        trace.append({step_idx, obs_before: obs, admissible_actions: list(admissible_actions), action, obs_after: next_obs})
        obs <- next_obs
        IF done:
          stage_spans.append({iter_idx: iter_i, subtask_idx: st.stage_idx, t_start, t_end: step_idx,
                              s_mid_observed: obs, achieved: (reward > 0)})
          RETURN BuildRawTrajectory(trace, stage_spans, won=(reward > 0))
        // 仅在非末阶段（需切往下一阶段）且 (Actor 声明 stage_done_claim=True 或目标实体词首次出现) 时按需触发 2 键后置核验！
        // [末阶段反幻觉早退铁律] 当处于全任务最终完结阶段 (iter_i == iterations 且 is_last_stage) 时，严禁在环境公开 done==False 时靠 LLM 幻觉提前退出！
        // 若末阶段 Actor 声明 stage_done_claim=True 但 done==False，仅向对话追加通用公开提示并继续执行直至 done 或 max_steps。
        IF (iter_i == iterations AND is_last_stage):
          IF stage_done_claim: AppendPublicNotDoneNotice(recent_turns)
        ELSE IF stage_done_claim OR TargetObjectMentionedInNewObs(trace[-1], st.subtask_frame.slot5_object):
          IF VerifyPostStateFromPublicObs(st.subtask_frame.five_tuple.O, obs, completed_instance_ids):
            stage_spans.append({iter_idx: iter_i, subtask_idx: st.stage_idx, t_start, t_end: step_idx,
                                s_mid_observed: obs, achieved: True})
            IF loop_guard_active: UpdateCompletedInstancesDynamic(st, obs, completed_instance_ids)
            BREAK
      IF step_idx >= max_steps:
        stage_spans.append({iter_idx: iter_i, subtask_idx: st.stage_idx, t_start, t_end: step_idx,
                            s_mid_observed: obs, achieved: False})
        RETURN BuildRawTrajectory(trace, stage_spans, won=False)

  RETURN BuildRawTrajectory(trace, stage_spans, won=env.is_won())
```

---

#### 算法 5：`Method2_HierarchicalDebugAndBackwardRegress`（方法二：大段完备性预检 + 免执行 $S_{\text{mid}}$ 定位 + 递归细化与逆向目标回溯）

> **核心升级（彻底根治 `V6.5` 中 `unach=None` 的致命缺陷）**：无论失败原因是**前置约束/状态漏步**还是**部分可观测搜索覆蓋不足**，都必须先由免执行 $S_{\text{mid}}$ 校验精确锚定到**首个未达成预期的大段 $\Phi_{k^*}$**，再针对该故障大段做逆向目标回溯差集计算，绝不允许返回空定位！

```text
ALGORITHM 5: Method2_HierarchicalDebugAndBackwardRegress
INPUT:
  - plan         : ParsedTaskPlan   // 当前任务的宏观事件阶段规划与接口状态链 S_mid
  - failed_traj  : RawTrajectory    // 试跑失败的完整轨迹（won == False）
  - prior_trajs  : List[RawTrajectory] // 同一任务之前已失败的轨迹（用于累计覆盖审计，防二次踩同坑）
  - env_rules    : str
OUTPUT:
  - M2Diagnosis := {
      plan_repaired           : bool,                   // 宏观规划本身是否有逻辑缺漏并被修正
      updated_plan            : ParsedTaskPlan,
      first_unachieved_stage  : int,                    // 必定非空！首个未满足 S_mid 的阶段索引 k*
      fault_slice_range       : Tuple[int, int],        // 递归细化锁定的短故障切片 [t_a, t_b]
      missing_delta           : List[str],              // 逆向回溯算子算出的缺失状态/条件差集 ΔO_k*
      q_conn_score            : float,                  // 阶段连接满足度 Q_conn ∈ [0, 1)
      failure_cause           : str,                    // 严格有公开观测证据支撑的根因
      repair_guidance         : M2RepairGuidance        // 下一次靶向重跑的精准修正指令（仅用于训练期救活！）
    }
PRECONDITION:
  - failed_traj.won == False。
POSTCONDITION:
  1. [绝不空定位] first_unachieved_stage 必须严格落在 [0, len(updated_plan.subtasks)-1]；
  2. [事实验证门控] missing_delta 与 repair_guidance 中引用的每个状态与命令必须严格经过公开观测与 env_rules 核验（零幻觉命令、零编造事实）；
  3. [单次精准收敛] 对探索未覆蓋故障，missing_delta 必显式给出“已查空候选集合 vs 尚未检查/尚未打开候选集合”。

PROCEDURE:
  // ---- Step 1: 宏观大段等价完备性预检（公式 5.5，免环境执行） ----
  // 验证：若大段 [z_1, ..., z_M] 逐段完成各自的 S_mid，逻辑上是否 100% 必然解决整体任务？
  plan_ok, missing_macro_stage <- CheckMacroEquivalence(plan, failed_traj.task_text, env_rules)
  IF not plan_ok:
    updated_plan <- InsertOrFixMacroStage(plan, missing_macro_stage)
    RETURN BuildPlanDefectDiagnosis(updated_plan, missing_macro_stage)

  // ---- Step 2: Depth 1 免环境执行大段分界快照核验（支持 loop_quantifier 多轮迭代与 0-step 跳过段复核！） ----
  // 只看各阶段分界点观测快照 s_hat_{t_k}，按 span.subtask_idx 精准索引（防 pick_two 循环 IndexError！）
  bad_span_idx <- None; k_star <- None; iter_star <- 1
  FOR s_idx, span in enumerate(failed_traj.stage_spans):
    z_sub <- plan.subtasks[span.subtask_idx]
    verdict <- VerifyStageSnapshotExecutionFree(
        expected_O = z_sub.five_tuple.O,
        expected_J = z_sub.five_tuple.J,
        snapshot_obs = span.s_mid_observed,
        stage_actions = SliceActions(failed_traj, span.t_start, span.t_end),
        was_zero_step_skipped = (span.t_start == span.t_end)
    )
    IF not verdict.achieved:
      bad_span_idx <- s_idx; k_star <- span.subtask_idx; iter_star <- span.iter_idx
      BREAK
  IF bad_span_idx is None:
    // 若所有宏观大段表面看似达标但环境仍未判胜 -> 必然是末段遗漏隐式终止条件/实体属性不符，锁定最后一个 span！
    bad_span_idx <- len(failed_traj.stage_spans) - 1
    k_star <- failed_traj.stage_spans[bad_span_idx].subtask_idx
    iter_star <- failed_traj.stage_spans[bad_span_idx].iter_idx

  // ---- Step 3: 对故障大段 Φ_{k*} 分类执行“递归物理切片细分”或“纯公开覆盖差集审计（零环境词！）” ----
  span_star <- failed_traj.stage_spans[bad_span_idx]
  fault_slice <- SliceTraj(failed_traj, span_star.t_start, span_star.t_end)
  // 100% 纯公开数据确定性统计（零环境词正则！仅基于公开 admissible_actions 与历史执行序列）：
  //   unexecuted_admissible = seen_admissible_across_trials \ executed_actions_across_trials
  //   repeated_cycles       = 重复 (action, obs) 环次数
  fact_table <- ExtractDeterministicFactTable(fault_slice, prior_trajs)

  IF fact_table.is_unexplored_search_bottleneck AND (len(fact_table.unexecuted_admissible) > 0):
    // 针对部分可观测搜寻瓶颈：不盲目切碎搜索步，直接以当前大段为原子故障单元，由公开未执行合法动作差集精准锁定漏查点！
    atomic_slice <- fault_slice
  ELSE:
    // 针对状态跃迁/前置违背/语法错误：自顶向下物理切片递归二分细分（Depth 2..3，直至步长 <= 4）
    atomic_slice <- fault_slice
    FOR depth = 2 to 3:
      IF len(atomic_slice) <= 4: BREAK
      sub_stages, sub_k <- SubdivideSliceExecutionFree(plan.subtasks[k_star], atomic_slice)
      IF sub_k is None: BREAK
      atomic_slice <- SliceByRange(atomic_slice, sub_stages[sub_k].step_range)

  // ---- Step 4: 目标逆向回溯差集计算（公式 5.6） ----
  // 确定逆向锚点：若 k* < M-1，锚点为下一阶段入口契约 I_{k*+1}；若 k* == M-1，锚点为总目标 G_task
  target_anchor <- plan.subtasks[k_star + 1].five_tuple.I IF k_star + 1 < len(plan.subtasks) ELSE plan.task_frame.five_tuple.G
  missing_delta, q_conn, cause, repair_plan <- BackwardRegress(
      target_anchor = target_anchor,
      expected_O_k  = plan.subtasks[k_star].five_tuple.O,
      observed_O_k  = span_star.s_mid_observed,
      atomic_slice  = atomic_slice,
      fact_table    = fact_table,
      env_rules     = env_rules
  )

  // ---- Step 5: 独立事实验证门控（防方法二产生幻觉指令） ----
  ok_verify, repaired_guidance <- VerifyDiagnosisAgainstFacts(missing_delta, cause, repair_plan, fact_table, env_rules)
  IF not ok_verify:
    repaired_guidance <- BuildGroundedFallbackFromFactTable(fact_table, target_anchor, span_star)

  RETURN M2Diagnosis(plan_repaired=False, updated_plan=plan, first_unachieved_stage=k_star,
                     fault_slice_range=(atomic_slice[0].step_idx, atomic_slice[-1].step_idx),
                     missing_delta=missing_delta, q_conn_score=q_conn,
                     failure_cause=cause, repair_guidance=repaired_guidance)

// 辅助过程：当靶向重跑成功后，提炼通用避坑注意事项（零任务特化词、零实例编号）
FUNCTION DistillGeneralPitfall(failed_diag, win_traj, env_rules) -> Pitfall:
  diff_summary <- CompareFaultSliceWithWinningSlice(failed_diag, win_traj)
  pitfall <- LLM_ExtractGeneralPitfall(diff_summary, env_rules) // 输出 {trigger_cond, common_error, preventive_rule}
  ASSERT ContainsNoInstanceNumbers(pitfall) AND AllMentionedVerbsValidIn(pitfall, env_rules)
  RETURN pitfall
```

---

#### 算法 6：`Method1_DualTrackPlannableEvolution`（方法一主循环：轨迹留存 + 全局关联约束 + 双轨正交泛化 + 多轨迹综合归纳 + 全量回放）

```text
ALGORITHM 6: Method1_DualTrackPlannableEvolution
INPUT:
  - task_item  : {task_id, env_spec}     // 来自纯 train 集
  - H_lib      : SkillHypergraph         // 当前超图技能库
  - TrainPool  : List[TrainTaskMeta]     // 官方纯 train 探索池（绝不含任何 dev/test 样本！）
  - budget     : {max_m2_retries: 2, pos_probes: 3, neg_probes: 2, max_abst_level: 2}
OUTPUT:
  - Updated H_lib（满足 100% 全量回放零遗忘不变量）
  - EvolutionReport（含新增/升级/复用记录与量化指标）
PRECONDITION:
  - [零泄露红线 3] `TrainPool` 已物理排除 `dev_tune`、`dev_loo` 与官方 `clean_test (140)`；`HypergraphLibrary` 与 `TrajectoryStore` 底层双重校验 `task_id ∈ allowed_train_ids`；
  - [零隐藏标签采样红线] 探索池仅允许基于纯公开 `task_text` 预构建的离线轻量 6 槽索引缓存（0 碰 dev/test、严禁读取 ALFWorld 文件路径 `family` 目录名或隐藏标签！）进行 100% 确定性 0-LLM 1-way 控制变量集合过滤；
  - [节奏可控约束] 单题最多即时执行 `budget.max_promotions_per_task = 2` 轮泛化探索（防止首题连跑 5 轮探索超时），其余未升级项自动入批末整理队列。
POSTCONDITION:
  1. [轨迹与技能严格分离] 原始执行轨迹均归档入 H_lib.TrajStore，绝不充当技能；
  2. [全局正交无冗余] 每次新建/升级技能前必经 SlotWiseScopeCompare 全局关联判定，禁止产生半交叉重叠与重复添加；
  3. [先探索后总结 + 防爆窗] 任何 L_{k+1} (k>=0) 泛化技能必须基于“规划范围 -> 主动多任务探索拿到 >=2 条异构成功轨迹 + 失败归因 -> 综合压缩阶段切片（<=10 步/条，总计 <=500 tok）归纳流程/守卫/示例/注意事项”生成；
  4. [两段式 100% 零遗忘硬门禁] (A) 屏蔽底层 `cur_node` 隔离验证新泛化技能本体 `Alignment == 1.0`；(B) 完整未屏蔽全库静态扫描路由变动影响域 $\mathcal{A}_{\text{interfered}}$ 与 `E_comp` 反向依赖工作流并 100% 零提示回归（遗忘率 == 0.00%）；
  5. [全层级保留] 派生 L_{k+1} 时永久保留底层 L_k 技能与抽象边 E_abst(L_k -> L_{k+1})。

PROCEDURE:
  // =========================================================================
  // PHASE 0: 事件语义解析 -> 检索已有技能库增强执行 -> 失败则触发方法二救活
  // =========================================================================
  plan <- EventSemanticParseAndDecompose(task_text, env_rules, init_obs)
  bound_plan <- BottomUpHierarchicalRetrieveAndBind(plan, H_lib)
  traj <- ContractGuidedExecute(env, bound_plan, max_steps, repair_hints=None)
  pass_at_1 <- traj.won
  prior_failed_trajs <- []; new_pitfalls_by_stage <- {}

  IF not traj.won:
    FOR retry = 1 to budget.max_m2_retries:
      diag <- Method2_HierarchicalDebugAndBackwardRegress(plan, traj, prior_failed_trajs, env_rules)
      prior_failed_trajs.append(traj)
      IF diag.plan_repaired:
        plan <- diag.updated_plan
        bound_plan <- BottomUpHierarchicalRetrieveAndBind(plan, H_lib)
      traj <- ContractGuidedExecute(env, bound_plan, max_steps, repair_hints=diag.repair_guidance)
      IF traj.won:
        pit <- DistillGeneralPitfall(diag, traj, env_rules)
        new_pitfalls_by_stage[diag.first_unachieved_stage] <- pit
        BREAK

  // =========================================================================
  // PHASE A: 留存原始轨迹档案（TrajectoryStore，明确非技能！）
  // =========================================================================
  H_lib.TrajStore.save(traj)
  FOR ft in prior_failed_trajs: H_lib.TrajStore.save(ft)
  IF not traj.won:
    RETURN H_lib, Report(won=False, queued_for_spiral_climbing=True) // 留待后续底层技能完善后再螺旋攀登攻克！

  // =========================================================================
  // PHASE B: 原子子任务全局关联约束判定 + 底层具体 L0 封装 / 范围内渐进补充完善
  // =========================================================================
  aligned_stages <- AlignWinningTrajectoryToCausalStages(plan, traj)
  used_atomic_ids <- []
  newly_created_l0_ids <- []

  FOR idx, st in enumerate(aligned_stages):
    z_m <- st.subtask_frame
    global_rel, matched_sk <- GlobalLibraryScopeCheck(z_m, H_lib.V_atom)

    CASE global_rel OF:
      "EXACT_MATCH":
        // 库中已有完全同范围技能（通常为 L0）
        IF idx in new_pitfalls_by_stage: // 若在范围内仍出了错，补充完善注意事项 + 全量回放
          Algo7_IncrementalRefineAndFullReplay(matched_sk, task_item, traj, new_pitfalls_by_stage[idx], H_lib)
        used_atomic_ids.append(matched_sk.skill_id)

      "A_CONTAINED_IN_B":
        // 已被库中更高层泛化技能 matched_sk (L1/L2) 覆盖
        IF pass_at_1 AND (idx not in new_pitfalls_by_stage):
          // 泛化技能范围与内容对齐良好！直接零冗余复用并追加实测验证记录
          matched_sk.verified_task_ids.add(task_item.task_id)
          used_atomic_ids.append(matched_sk.skill_id)
        ELSE:
          // [用户核心设计：预算有限时泛化技能未尽完备 -> 遇到范围内新任务立刻补充完善 + 全量回放！]
          refined_sk <- Algo7_IncrementalRefineAndFullReplay(
              matched_sk, task_item, traj, new_pitfalls_by_stage.get(idx), H_lib
          )
          used_atomic_ids.append(refined_sk.skill_id)

      "HALF_OVERLAP_SPLIT":
        // 拆解律防半交叉重叠：以接口状态 S_mid 切分为“绑定已有子技能 + 仅建残差正交新 L0”
        sub_existing, sub_residual <- OrthogonalSplitBySmid(z_m, matched_sk.scope)
        used_atomic_ids.append(matched_sk.skill_id)
        l0_res <- BuildAndVerifyConcreteL0(sub_residual, SliceFor(traj, sub_residual), new_pitfalls_by_stage.get(idx), H_lib)
        IF l0_res.verified:
          H_lib.V_atom[l0_res.skill_id] <- l0_res
          used_atomic_ids.append(l0_res.skill_id)
          newly_created_l0_ids.append(l0_res.skill_id)

      "DISJOINT" (或新原子能力):
        // 封装最底层最具体 L0 技能（保留原具体六槽取值 + 标准 I/O + 流程 + 1 条 exemplar + M2 pitfalls）
        l0_sk <- BuildAndVerifyConcreteL0(z_m, st.traj_slice, new_pitfalls_by_stage.get(idx), H_lib)
        // [零提示单任务独立回放门禁] 去掉全部 M2 提示重跑本题，必须 100% 独立通过！
        ASSERT StandaloneZeroHintReplay(l0_sk, task_item, H_lib) == True (失败则用轨迹 Diff 修正 1 次，仍败则拒入库)
        H_lib.V_atom[l0_sk.skill_id] <- l0_sk
        used_atomic_ids.append(l0_sk.skill_id)
        newly_created_l0_ids.append(l0_sk.skill_id)

  // =========================================================================
  // PHASE C: 轨道 ① —— 原子技能的可规划逐槽抽象泛化 (L0 -> L1 -> L2，全层级保留！)
  // =========================================================================
  FOR base_id in newly_created_l0_ids:
    cur_node <- H_lib.V_atom[base_id]
    WHILE cur_node.abstraction_level < budget.max_abst_level:
      // 1. 规划下一放开槽位（按 MCG 1-way 原则：每次精准放开 1 个 concrete 显式语法槽位，其余槽位严格冻结！）
      plan_slot <- PickNextConcreteTaskArgSlot(cur_node.scope)  // 优先宾语 slot5.object -> 目标容器 slot6.dest
      IF plan_slot is None: BREAK
      planned_domain, planned_exclusions <- PlanSlotGeneralizationRange(cur_node.scope, plan_slot, env_rules)
      // 检查是否已有同构且范围等价的高层技能在库中（防重复向上抽象！）
      IF ExistsEquivalentGeneralizedSkill(cur_node.scope, plan_slot, planned_domain, H_lib.V_atom): BREAK

      // 2. [核心：先在规划范围内主动采样/合成多个任务探索执行，绝不单轨迹拍脑袋总结！]
      pos_probe_tasks <- SampleControlledPositiveProbes(
          TrainPool,
          fixed_slots    = AllOtherSlots(cur_node.scope, except=plan_slot),
          varied_slot    = plan_slot,
          target_domain  = planned_domain,
          exclude_value  = cur_node.scope[plan_slot].canonical_value,
          k              = budget.pos_probes
      )
      neg_probe_tasks <- SampleNearMissNegativeProbes(
          TrainPool,
          base_scope     = cur_node.scope,
          violated_slot  = PickFrozenSlotOrOppositePolarity(cur_node.scope, except=plan_slot),
          k              = budget.neg_probes
      )
      IF len(pos_probe_tasks) == 0: BREAK // 无可实测异构样本则诚实停留当前层级，绝不虚标范围！

      // 3. 沙盒实际探索执行 + 方法二保底救活（收集多条异构成功轨迹与全部失败归因！）
      exploration_win_trajs <- [GetOriginTraj(cur_node)]
      exploration_fail_pitfalls <- list(cur_node.pitfalls)
      verified_vals <- set(cur_node.scope[plan_slot].verified_instances)
      failed_out_of_scope_vals <- set()

      FOR pt in pos_probe_tasks:
        pt_traj, pt_pitfalls, pt_fail_stage <- ExploreProbeTaskWithM2Recovery(pt, cur_node_as_draft_hint, H_lib, budget.max_m2_retries)
        H_lib.TrajStore.save(pt_traj)
        IF pt_traj.won:
          exploration_win_trajs.append(ExtractCompressedStageSlice(pt_traj, cur_node.scope, max_steps=10))
          verified_vals.add(ExtractSlotConcreteValue(pt, plan_slot))
          exploration_fail_pitfalls.extend(pt_pitfalls)
        ELSE:
          // [局部归因防护] 仅当 pt 确实死在 cur_node 对应阶段且前置已满足时才纳入 exclusions；死在无关前序阶段标为 inconclusive_other_stage！
          IF IsFailureLocatedInTargetStage(pt_fail_stage, cur_node.scope):
            failed_out_of_scope_vals.add(ExtractSlotConcreteValue(pt, plan_slot))

      IF len(exploration_win_trajs) < 2: BREAK // 严格要求至少 >=2 条异构成功轨迹才能归纳泛化技能！

      // 4. [综合多条压缩阶段成功轨迹（总计 <=500 tok，永不爆 4096！）+ 失败归因归纳新泛化技能 L_{k+1}]
      cand_gen <- SynthesizeSkillFromMultiTrajectories(
          base_node          = cur_node,
          relaxed_slot       = plan_slot,
          planned_domain     = planned_domain,
          exclusions         = planned_exclusions ∪ failed_out_of_scope_vals,
          win_stage_slices   = exploration_win_trajs,    // 压缩子阶段切片，抽共性流程与 if-else 守卫！
          fail_pitfalls      = exploration_fail_pitfalls,// 失败归因全部沉淀为注意事项！
          verified_instances = verified_vals
      )
      // 强制命名与文本自检：不得残留旧单具体词！
      ASSERT NoStaleConcreteLeak(cand_gen, old_val=cur_node.scope[plan_slot].canonical_value)

      // 5. [两段式硬门禁验收：负边界 0 误绑 + (A)屏蔽底层隔离验本体 + (B)全库路由影响域回归]
      neg_false_binds <- CheckNegativeProbesNotMatched(cand_gen, neg_probe_tasks)
      IF neg_false_binds 非空:
        cand_gen <- TightenScopeExclusions(cand_gen, neg_false_binds)
        ASSERT CheckNegativeProbesNotMatched(cand_gen, neg_probe_tasks) == ∅

      own_replay_ids <- cur_node.verified_task_ids ∪ {t.task_id for t in exploration_win_trajs}
      // 门禁 (A)：临时屏蔽底层 cur_node，强制由新 cand_gen 本体独立零提示通关 own_replay_ids（实证 Alignment == 1.0！）
      ok_iso, failed_iso <- FullZeroHintReplayGate(cand_gen, own_replay_ids, MaskOut(H_lib_with_cand_staged, cur_node.skill_id))
      // 门禁 (B)：完整未屏蔽全库静态路由扫描，找出所有路由改变的历史已验证任务 A_interfered 并 100% 回归（遗忘率 == 0.00%！）
      interfered_ids <- ComputeRouteInterferedHistoryIds(H_lib, H_lib_with_cand_staged)
      ok_glob, failed_glob <- FullZeroHintReplayGate(cand_gen, interfered_ids, H_lib_with_cand_staged) IF ok_iso ELSE (False, failed_iso)
      replay_ok, failed_r <- (ok_iso AND ok_glob), (failed_iso ∪ failed_glob)
      IF not replay_ok:
        cand_gen, replay_ok <- Algo7_RefineCandidateToPass100(cand_gen, failed_r, own_replay_ids ∪ interfered_ids, H_lib)
      // [实证正例保留与诚实收缩公理 (Verified-Positive Preservation)]
      // 若仅部分新探针未过零提示回放，但母集 cur_node.verified_task_ids 100% 全通且仍有 >=1 个异构新探针 100% 整题全通（合计 >=2 异构正例）：
      // 绝不因单条未学他段/高方差新探针一刀切连坐抹杀整个 L_{k+1}，而是诚实剔除未过新探针（不虚标 verified_task_ids，死在目标阶段者写入 exclusions），
      // 对保留正例子集重验两段式门禁 A+B 达到 100% Alignment 与 0.00% 遗忘后提交！
      IF (not replay_ok) AND (failed_iso ∩ cur_node.verified_task_ids == ∅):
        retained_ids <- own_replay_ids \ failed_iso
        IF len(retained_ids) >= max(2, len(cur_node.verified_task_ids) + 1):
          cand_gen <- PruneUnverifiedProbeValuesAndExclusions(cand_gen, failed_iso, plan_slot)
          replay_ok <- ReverifyTwoStageGateOnRetained(cand_gen, retained_ids, H_lib)
          IF replay_ok: own_replay_ids <- retained_ids
      IF not replay_ok:
        BREAK // 达不到 100% 实测对齐与 0% 遗忘则宁缺毋滥，绝不把坏泛化放进库中！

      // 6. [原子提交 L_{k+1} 并永久保留底层 L_k + 建立抽象边 E_abst]
      cand_gen.verified_task_ids <- own_replay_ids
      cand_gen.mcg_audit.alignment_rate <- 1.0
      H_lib.V_atom[cand_gen.skill_id] <- cand_gen
      H_lib.E_abst.add((cur_node.skill_id, cand_gen.skill_id, plan_slot))
      cur_node <- cand_gen  // 继续向上规划放开下一个可泛化语法槽位（L1 -> L2）

  // =========================================================================
  // PHASE D: 轨道 ② —— 类 PyTorch 流程组合泛化 (Workflow L0 -> L1 -> L2) + 超边注册
  // =========================================================================
  IF (len(used_atomic_ids) >= 2 OR plan.outer_control.type == "loop_quantifier") AND (bound_plan.matched_wf_id is None):
    wf_rel, matched_wf <- GlobalLibraryScopeCheck(plan.task_frame, H_lib.V_wf, match_control=plan.outer_control)
    IF wf_rel == "DISJOINT":
      // 1. 归纳最具体 Workflow L0（仅编排子函数调用图 + 控制流 + S_mid 断言，零底层冗余复制！）
      wf_l0 <- BuildCompositeWorkflowL0(plan, used_atomic_ids, traj, H_lib)
      ASSERT StandaloneZeroHintReplay(wf_l0, task_item, H_lib) == True
      H_lib.V_wf[wf_l0.skill_id] <- wf_l0
      H_lib.E_comp.add((wf_l0.skill_id, tuple(used_atomic_ids), tuple(plan.s_mid_chain)))

      // 2. [复合流程自身再做轨道 ① 抽象层级泛化：Workflow L0 -> L1 -> L2！]
      //    每放开一个工作流形参槽位，自动将 call_graph 中对应子调用升级绑定至已验证的泛化原子子函数，
      //    同样执行“范围内多任务主动探索 -> 综合多轨迹校准 -> 100% 全量回放 -> 注册 E_abst & E_comp”！
      PromoteWorkflowUpwardWithMultiProbeAndReplay(wf_l0, H_lib, TrainPool, budget)

  RETURN H_lib, EvolutionReport(...)
```

---

#### 算法 7：`IncrementalSkillRefinementAndFullReplay`（预算受限下的范围内渐进补充完善 + 100% 全量回放零遗忘事务）

```text
ALGORITHM 7: IncrementalSkillRefinementAndFullReplay
INPUT:
  - old_skill   : SkillContract         // 已入库的泛化技能（探索预算有限导致覆盖域内某新边界尚未完备）
  - new_task    : {task_id, task_text}  // 严格落入 old_skill.scope 内、但首次执行未达预期的新任务
  - new_win_traj: RawTrajectory         // 经方法二救活得到的本任务成功轨迹
  - new_pitfall : Optional[Pitfall]     // 方法二归因提炼的通用避坑条款
  - H_lib       : SkillHypergraph
OUTPUT:
  - final_skill : SkillContract         // 升级通过 100% 回放的新版技能（或正交分裂后的对应子技能）
PRECONDITION:
  - SlotWiseScopeCompare(new_task_subframe, old_skill.scope) == A_CONTAINED_IN_B。
POSTCONDITION:
  - [零遗忘铁律（含 `E_comp` 反向依赖与全库路由影响域）] `old_skill.verified_task_ids ∪ {new_task.task_id} ∪ DependentWorkflowTaskIds(old_skill, E_comp) ∪ RouteInterferedHistoryIds` 中全部任务 100% 通过零提示独立回放（遗忘率 == 0.00%）；
  - 绝不原地破坏未验证的旧节点（严格 Copy-on-Write 事务提交）；若触发正交分裂，上层 `call_graph` 凭借 `subtask_frame_template` 在 `Algo 3 Phase 2` 动态重查，杜绝悬空指针！

PROCEDURE:
  1. [Copy-on-Write 构造候选升级版]
     cand <- DeepCopy(old_skill)
     cand.version <- old_skill.version + 1
     // 对比旧成功轨迹与本次新边界成功轨迹 + new_pitfall，增量补齐条件守卫 case_guards、细化 procedure、补充 exemplar & pitfall
     cand <- PatchSkillWithNewBoundaryEvidence(cand, new_win_traj, new_pitfall)
     dep_wf_ids <- CollectDependentWorkflowTaskIds(old_skill.skill_id, H_lib.E_comp)
     all_replay_ids <- old_skill.verified_task_ids ∪ {new_task.task_id} ∪ dep_wf_ids

  2. [两段式 100% 全量零提示回放验证（覆盖本节点全集 + E_comp 反向依赖工作流 + 全库路由影响域！）]
     H_stage <- CopyWithReplacedNode(H_lib, old_skill.skill_id -> cand)
     interfered_ids <- ComputeRouteInterferedHistoryIds(H_lib, H_stage)
     // 门禁 (A)：屏蔽下层直系子技能，验证 cand 本体在自身全集上 Alignment == 1.0
     ok_iso, fail_iso <- FullZeroHintReplayGate(cand, old_skill.verified_task_ids ∪ {new_task.task_id}, MaskDirectChildren(H_stage, old_skill.skill_id))
     // 门禁 (B)：完整未屏蔽主库，验证反向依赖工作流与全库路由受影响任务 100% 零遗忘
     ok_glob, fail_glob <- FullZeroHintReplayGate(cand, dep_wf_ids ∪ interfered_ids, H_stage) IF ok_iso ELSE (False, fail_iso)
     replay_ok, failed_ids <- (ok_iso AND ok_glob), (fail_iso ∪ fail_glob)
     IF replay_ok:
       cand.verified_task_ids <- old_skill.verified_task_ids ∪ {new_task.task_id}
       H_lib.replace(old_skill.skill_id, cand) // 原子提交升级，历史零遗忘！
       RETURN cand

  3. [若出现新旧边界无法在同一规程下共存 -> 正交细化分裂，拒绝粗暴强合]
     // 依据失败任务与通过任务在六大语法槽位上的实质差异，采用两步单节点构建分裂为互斥正交子域技能 sk_A, sk_B
     sk_A, sk_B <- OrthogonalPartitionBySlotDiff(old_skill, new_win_traj, failed_ids)
     ASSERT SlotWiseScopeCompare(sk_A.scope, sk_B.scope).relation IN ("DISJOINT", "CONFLICT")
     ok_A <- FullZeroHintReplayGate(sk_A, sk_A.verified_task_ids ∪ dep_wf_ids_for(sk_A), H_stage_split)
     ok_B <- FullZeroHintReplayGate(sk_B, sk_B.verified_task_ids ∪ dep_wf_ids_for(sk_B), H_stage_split)
     IF ok_A AND ok_B:
       CommitOrthogonalSplit(H_lib, old_skill, sk_A, sk_B) // 上层工作流借 subtask_frame_template 动态绑定，无悬空指针！
       RETURN sk_B // 对应覆盖 new_task 的正交子技能
     ELSE:
       // 最坏兜底：保持 old_skill 原样零退化，收紧其 exclusions 排除该特异边界，为 new_task 独立建洁净 L0
       H_lib.tighten_exclusions(old_skill.skill_id, ExtractBoundaryFeature(new_task))
       RETURN BuildAndVerifyConcreteL0ForBoundary(new_task, new_win_traj, new_pitfall, H_lib)
```

---

#### 2.2.8 面向 9B 同构模型的 8 套轻量化扁平 JSON Schema 规格（全部顶层键 $\le 6$、嵌套 $\le 2$ 层，防 4096 窗口截断）

为彻底避免 9B 同构模型在深层嵌套 JSON 上截断、漏字段或漂移，所有调用 LLM 的接口严格限制为以下 8 套扁平轻量 Schema（完整 `SlotValue`、五元固定槽位 $\langle D_S, I, G, O, C, J\rangle$ 与超边结构均由 Python 确定性编译装配）：

| 编号 | 对应算法 | Prompt 标识 | `max_tokens` | 极简扁平 JSON 输出 Schema（全部 $\le 6$ 顶层键，0 环境硬编码词） |
| :--- | :--- | :--- | :---: | :--- |
| **P1** | `Algo 1` | `EVENT_PARSE` | `650` | `{"outer_loop":{"mode":"seq\|loop","count":1}, "task_slots":{"subj","adv","pred","obj_attr","obj","tool","dest","constr"}, "subtasks":[{"pred","obj_attr","obj","tool","dest","constr","o_witness"}], "conservation_ok":true}` |
| **P2** | `Algo 2` | `PRED_OR_MEMB` | `160` | 谓词对：`{"relation":"EQUIVALENT\|OPPOSITE_CONFLICT\|UNRELATED","reason":"..."}`；<br>成员判定：`{"in_domain":bool,"conflicts_exclusion":bool,"reason":"..."}`（均落盘持久化双键对称缓存） |
| **P3** | `Algo 6B` | `BUILD_L0` | `550` | `{"name":"...", "pre_state":"...", "post_state":"...", "procedure":[...], "exemplar_steps":[...]}`（`scope` 由 `Algo 1` 确定性继承，绝不让 9B 重写六槽） |
| **P4** | `Algo 6C-1` | `PLAN_SLOT_RANGE` | `260` | `{"relaxed_slot":"...", "domain_desc":"...", "planned_exclusions":[...], "rationale":"..."}`（仅规划范围与排斥域，绝不提前凭单轨迹猜流程！） |
| **P5** | `Algo 6C-4` | `SYNTH_MULTI_TRAJ` | `650` | `{"name":"...", "pre_state":"...", "procedure":[...], "case_guards":[{"cond","act"}], "pitfalls":[{"trigger","error","rule"}], "exemplar_notes":[...]}`（严格 $\le 6$ 顶层键；基于多条 $\le 10$ 步/条的压缩轨迹严格 Grounded 归纳并重写无房间偏置 `pre_state`） |
| **P6** | `Algo 7` | `REFINE_OR_SPLIT` | `550` | `{"action":"patch_guard\|orthogonal_split\|tighten_excl", "procedure":[...], "new_case_guard":{...}, "split_slot_diff":{...}, "reason":"..."}`（分裂时两步单节点独立构建防截断） |
| **P7** | `Algo 5` | `M2_BACKWARD` | `420` | `{"missing_delta":[...], "q_conn":0.0, "failure_cause":"...", "repair_steps":[...], "general_pitfall_draft":{"trigger","error","rule"}}`（再过 4 键事实核验器 + 反数字编号拦截） |
| **P8** | `Algo 4` | `ACTOR_STEP` | `180` | `{"thought":"...", "action":"...", "stage_done_claim":false}` + 条件触发 2 键 `VerifyPostState` (`{"achieved":bool,"obs_evidence":"..."}`) |

---

### 2.3 局限性根治机理映射 & 定量/定性双轨验证指标体系

本节直接响应“**从伪代码流程中能明确看出每条局限性如何从机理上被根治，并产出严格可复算的定量 + 定性分析指标**”的要求：

| 目标局限性与具体表象（对照原始研究稿 4.3.1 & 4.3.2） | 伪代码中负责根治的精确机制与数学不变量 | 定量验证指标（实验必报，零水分） | 定性审计判据（逐例核验清单） |
| :--- | :--- | :--- | :--- |
| **局限性 1 · 表象 1**：被动添加式总结，新旧技能半交叉重叠，库膨胀 25× 以上 | `Algo 1`（六槽补全+拆解律 A/B/C）+ `Algo 2`（逐槽集合代数）+ `Algo 6 Phase B/D`（`EXACT_MATCH`/`A_CONTAINED_IN_B` 零新增复用、`HALF_OVERLAP_SPLIT` 事前正交切分、类 PyTorch 共享子函数 + 量词循环复用） | ① **库体积压缩率** $= 1 - \frac{\|V_{\text{ours}}\|}{\|V_{\text{append-only}}\|}$；<br>② **半交叉重叠率** $= \frac{\|\text{HalfOverlapPairs}\|}{\binom{\|V\|}{2}}$（目标 `= 0.00%`）；<br>③ **跨任务原子子函数复用率**（每步复用已有子技能占比） | 人工/独立脚本抽检全库任意两同层技能对，验证其六槽范围两两互不半交叉；核验复合工作流 `call_graph` 100% 指向共享原子技能且 `E_comp` 非空。 |
| **局限性 1 · 表象 2**：粒度与内容对齐失衡，声明范围宽泛但内部写死单一路径，泛化崩塌/负迁移 | `Algo 6 Phase C`（MCG 逐槽放开 + **先范围内主动多任务探索收集 $\ge 2$ 条异构成功轨迹 → 再综合多轨迹归纳流程与 `case_guards`** + 100% 全量回放）+ `Algo 7`（后续新边界补充完善 + 全量回放） | ① **粒度-内容实测对齐度** $\text{Alignment} = \frac{1}{\|\mathcal{D}_{\text{in}}\|}\sum_{x\in\mathcal{D}_{\text{in}}}\mathbb{I}[R(x)=1]$（公式 5.4，目标 $\ge 95\%$）；<br>② **全量历史遗忘率**（目标严格 `0.00%`）；<br>③ **未见测试集 & 边界扩充集 `pass@1`**（ALFWorld 目标 `95%–98%+`） | 对比每个 `L1/L2` 技能的 `scope` 声明与 `procedure`/`case_guards`/`exemplars`，确认无残留旧单一实体名、存在显式边界守卫（如容器关闭先开）且每条泛化技能均有 $\ge 2$ 条真实异构轨迹溯源。 |
| **局限性 1 · 表象 3**：冗余相似技能干扰检索，或同域反义错检（如 `heat` 误检 `cool`） | `Algo 2`（Gate 1 极性谓词一票否决 + Gate 2 硬约束与 `exclusions` 一票否决 + 六槽逐槽精确包含）+ `Algo 3`（`L0→L1→L2` 低层优先 + 最小覆盖域排序） | ① **同域反义/域外负例误绑率**（目标 `= 0.00%`）；<br>② **低层精确命中率 & 正确技能召回精度 Precision@1**；<br>③ **平均检索候选噪声数** | 对反直觉/同域反义任务（如 `cool potato -> put in microwave`）检查检索日志，验证 `heat` 技能在 Gate 1 即被一票否决，精确绑定 `cool` 与 `place`。 |
| **局限性 1 · 表象 4**：触发条件模糊导致运行时“拒不执行”或盲目误用 | `Algo 1` 显式 $S_{\text{mid}}$ 链 + `Algo 4` 阶段级契约注入（每次仅向 Actor 注入当前活跃阶段的具体绑定技能 + 标准 I/O + 流程 + 示例 + 注意事项 + 0步后置校验） | ① **技能运行时激活依从率**（被绑定技能的步骤中真实遵循规程的比例）；<br>② **平均交互步数降幅**（对比无技能 ReAct / 传统反思 Reflexion） | 逐条检查执行日志：当前阶段 $S_{\text{mid}}$ 满足时是否立即零步/当步推进下一阶段；未命中时是否干净退回探索而非瞎套错误技能。 |
| **局限性 2 · 痛点 1–3**：长程任务多次盲目采样全败 $O(p^{-H})$、端到端反思归因失效 $O(1/H)$、补丁技能过拟合 | `Algo 5`（宏观大段完备性预检 + 免执行分界快照 $S_{\text{mid}}$ 定位首个故障大段 + 递归物理切片/公开覆盖差集 + 逆向目标回溯 $\Delta O_k$ + 剥离编号的通用 `pitfall` 提炼） | ① **方法二 1-shot 救活率**（首次失败后经 1 次 M2 定位即成功的比例，对比 Reflexion）；<br>② **救活平均环境交互步数加速比**（公式 5.7）；<br>③ **故障大段精准定位率**（`first_unachieved_stage != None` 且命中真实断点比例） | 抽查全部失败-救活对照轨迹：验证 M2 是否跳过已成功大段、准确点出缺失条件 $\Delta O_k$（如“未开关闭容器”或“漏查未检抽屉”），且提炼的 `pitfall` 零编号、可迁移至同类新题。 |

---

## 第三章：严格对照 V7.0 伪代码手动推演 20 道真实 ALFWorld 纯训练任务（`T01–T20`）

为验证上述伪代码在真实复杂环境中是否完全闭环、能否以零作弊方式生长出一个**结构紧凑、双轨正交、零冗余、可泛化至未见测试集 `95%–98%+`** 的高质量超图技能库，我们严格从官方纯 `train` 公开描述缓存（`exp_unified_alfworld_shared_train_desc_cache.json`）选取覆盖全部 6 大任务族、涵盖多样物体与容器的 **20 道真实训练任务**，从**空技能库 $H_{\text{lib}} = \emptyset$** 起步逐任务严格代入 `Algo 1–7` 手动全链路推演！

### 3.1 20 道真实官方纯 `train` 推演任务总表

| 序号 | 任务族 | 真实官方 `task_id`（简写） | 原始自然语言任务指令 | 推演核心检验点 |
| :--- | :--- | :--- | :--- | :--- |
| `T01` | `simple` | `Book → ArmChair-318` | `put some book on armchair.` | 冷启动建 `L0` 原子 (`acquire`, `place`) + 首次轨道 ① 多任务探索泛化 `L0→L1→L2` + 轨道 ② `Workflow L0→L1→L2` |
| `T02` | `simple` | `CD → Dresser-318` | `put some cd on dresser.` | 检验已泛化的 `Workflow L2` 与原子 `L2` 零新增 1-shot 直接通关复用 |
| `T03` | `simple` | `CellPhone → Safe-323` | `put a cellphone in safe.` | **硬边界检验**：目标容器 `safe` 初始关闭！触发 `Algo 5` 逆向回溯 + `Algo 7` 范围内补充 `if isClosed(dest): open(dest)` + 全量回放 |
| `T04` | `look_at` | `TissueBox + DeskLamp-328` | `examine the tissuebox with the desklamp.` | **跨族共享复用**：第 1 步 100% 复用已有 `Acquire_Object (L2)`，仅新建 1 个正交原子技能 `Examine_With_Light` 并泛化 + 建 `Workflow` |
| `T05` | `look_at` | `Statue + DeskLamp-218` | `look at statue under the desklamp.` | 检验不同句式（`look at...under` vs `examine...with`）经事件语义六槽统一映射后 100% 精准复用 |
| `T06` | `look_at` | `Laptop + DeskLamp-324` | `examine the laptop with the desklamp.` | 检验部分可观测搜索超时场景下 `Algo 5` 探索覆盖差集定位 1 次救活 + 补充搜寻 `pitfall` |
| `T07` | `clean` | `Bowl → Fridge-4` | `clean some bowl and put it in fridge.` | **三段串联复用**：首尾 100% 复用 `Acquire(L2)` 与 `Place(L2)`（且 `fridge` 为关闭容器，直接享用 `T03` 守卫！），仅新建中间原子 `Clean_Object` 并探索泛化 |
| `T08` | `clean` | `Lettuce → SideTable-21` | `put a clean lettuce in sidetable.` | 检验前置定语句式（`a clean lettuce` 省略显式动词 `clean`！）如何通过 `Algo 1` 六槽 `obj_attr_pred=clean` 自动推导出清洗桥接阶段（拆解律 B） |
| `T09` | `clean` | `Egg → DiningTable-24` | `put a clean egg in diningtable.` | 检验 `Workflow_Clean_And_Place (L2)` 零新增一次通关 |
| `T10` | `clean` | `Kettle → StoveBurner-1` | `put a clean kettle in stoveburner.` | 检验易混淆目标容器（`stoveburner` 看似与加热相关，但六槽 `obj_attr_pred=clean` + `dest=stoveburner` 精准分流，绝不误调 `heat`） |
| `T11` | `cool` | `Egg → CounterTop-14` | `cool some egg and put it in countertop.` | **三段串联复用**：首尾 100% 复用 `Acquire(L2)` 与 `Place(L2)`，仅新建中间原子 `Cool_Object` 并主动多任务探索泛化 |
| `T12` | `cool` | `Tomato → DiningTable-11` | `put a cool tomato in diningtable.` | 检验前置属性句式 `a cool tomato` 经六槽映射直接复用 `Workflow_Cool_And_Place (L2)` |
| `T13` | `cool` | `Potato → Microwave-25` | `put a cool potato in microwave.` | **王牌同域反义对抗检验**：`obj_attr_pred=cool` + `dest=microwave`！检验六槽分离 `instrument_tool` 与 `destination_loc`，零误调 `Heat`，且因 `microwave` 初始关闭直接享用 `Place(L2)` 守卫！ |
| `T14` | `heat` | `Apple → SideTable-21` | `put a hot apple in sidetable.` | 首尾 100% 复用，仅新建最后一块原子拼图 `Heat_Object`，主动多任务探索泛化至 `L1` 与 `Workflow_Heat_And_Place (L2)` |
| `T15` | `heat` | `Bread → CounterTop-15` | `put a hot bread in countertop.` | 检验极性隔离（`heat` 绝不被 `cool` 抢占）与 1-shot 复用 |
| `T16` | `heat` | `Cup → Cabinet-15` | `put a hot cup in cabinet.` | 检验多关闭容器场景（柜子内寻物 + 微波炉加热 + 另一关闭柜子放置）的全链路守卫协同 |
| `T17` | `heat` | `Potato → CounterTop-25` | `heat some potato and put it in countertop.` | 检验显式两动语句式（`heat...and put...`）与属性句式（`put a hot...`）完全同构零新增 |
| `T18` | `pick_two` | `two Pencil → Drawer-327` | `find two pencil and put them in drawer.` | **王牌量词折叠与零冗余检验（拆解律 C）**：零新增任何原子技能！直接由 `Workflow` 外包 `Loop(Q=∃=2, distinct_instance_guard=True)` 循环调用已有 `Acquire(L2)` 与 `Place(L2)`！ |
| `T19` | `pick_two` | `two WineBottle → Cabinet-3` | `find two winebottle and put them in cabinet.` | 检验 `Workflow_PickTwo_And_Place (L2)` 面对关闭容器 + 双实例防重拿守卫的 1-shot 泛化 |
| `T20` | `pick_two` | `two RemoteControl → CoffeeTable-227` | `find two remotecontrol and put them in coffeetable.` | 检验跨房间类型/大空间双物体检索的稳健性，终局超图定型盘点 |

---

### 3.2 逐任务严格推演实录

#### 阶段一：单物搬运族（`T01–T03`）—— 奠基底层通用原子树 + 首次遭遇关闭容器边界完善

##### ▶ 任务 `T01`: `"put some book on armchair."`（初始空库 $H_{\text{lib}} = \emptyset$）
1. **`Algo 1` 事件语义拆解与六槽显式补全**：
   - 拆解律 B（状态跃迁：“未持有书 $\to$ 手持书 $\to$ 书在扶手椅上”）切为 2 个正交原子子任务（绝不切出纯只读 `look` 伪阶段！）：
     * **$z_1$（寻取阶段）**：
       - `slot1`: `subj_attr=default_in_env`, `subject=agent`
       - `slot2`: `adverbial=default_in_env`
       - `slot3`: `predicate=acquire` (`polarity_tag="acquire"`)
       - `slot4`: `obj_attr_pred=default_in_env`, `Q=exists_1`
       - `slot5`: `object=book (concrete, is_task_arg=True)`
       - `slot6`: `instrument=default_in_env`, `dest=runtime_discovered (is_task_arg=False!)`, `constraint=hands_empty_or_single_hold`
       - 五元映射：$I_1 = \text{not\_holding}(\text{book}),\; O_1 = S_{\text{mid}}^{(1)} = \text{holding}(\text{book})$。
     * **$z_2$（放置阶段）**：
       - `slot1`: `agent`; `slot2`: `default_in_env`; `slot3`: `predicate=place` (`polarity_tag="place"`)
       - `slot4`: `obj_attr_pred=default_in_env`, `Q=exists_1`
       - `slot5`: `object=book (concrete, is_task_arg=True)`
       - `slot6`: `instrument=default_in_env`, `dest=armchair (concrete, is_task_arg=True)`, `constraint=default_in_env`
       - 五元映射：$I_2 = \text{holding}(\text{book}),\; O_2 = \text{on\_or\_in}(\text{book}, \text{armchair})$。
   - **接口守恒校验**：$I_1 \subseteq s_0 \land (O_1 \models I_2) \land (O_2 \models G_{\text{task}})$ ✅ 通过！
2. **`Algo 3 & 4` 检索与执行**：库空 $\to$ 均标 `GAP_NEW` $\to$ 执行拿到成功轨迹 `traj_T01`（例如 `go to shelf 2 → take book 1 from shelf 2 → go to armchair 1 → move book 1 to armchair 1`）。
3. **`Algo 6 Phase A` 留存原始轨迹**：`traj_T01` 存入 `H_lib.TrajStore`（明确这是轨迹，不是技能！）。
4. **`Algo 6 Phase B` 建最底层具体 `L0` 原子技能并独立零提示回放通过**：
   - `atom_L0:acquire_book_1`（具体范围：`object=book`，含流程、1 条 exemplar、0 pitfalls，零提示回放 `T01` 100% 通过）；
   - `atom_L0:place_book_on_armchair_2`（具体范围：`object=book, dest=armchair`，零提示回放 `T01` 100% 通过）。
5. **`Algo 6 Phase C` 轨道 ① 可规划泛化（先规划范围 $\to$ 主动多任务探索 $\to$ 综合多轨迹归纳 $\to$ 全量回放）**：
   - **针对 `atom_L0:acquire_book_1`（仅 1 个显式具体槽 `slot5.object=book`）**：
     * 规划放开 `slot5.object: book → any_portable_object`；
     * 从纯 `train` 探索池按 1-way 控制变量主动采样 3 个异构正探索任务（如含 `mug`, `creditcard`, `pencil` 的任务）+ 2 个负例（如不需要拿取或已持有后改性的子任务）；
     * **实际运行这 3 个探索任务**（假设 `pencil` 在闭合抽屉中首次探索未找到 $\to$ 触发 `Algo 5` 覆盖差集回溯，1 次定位“抽屉闭合需先 `open`”救活并提炼 `pitfall`！）；
     * **综合全部 4 条成功轨迹（`book` + `mug` + `creditcard` + `pencil`）与探索中暴露的失败注意事项**，归纳出高质量、高度对齐的 `atom_L1:acquire_any_object_3`：
       - `procedure`: “1. 浏览初始观测列出的可达容器；2. 优先前往可能存放 `$param.object` 的未检查容器（跳过已查空容器）；3. 若容器显示关闭则先执行 `open` 查看内部；4. 一旦观测到目标实例即刻执行 `take` 获取。”
       - `case_guards`: `[if receptacle is closed -> open receptacle to inspect]`
       - `exemplars`: `[book@shelf 简例, pencil@closed_drawer 简例]`
       - `pitfalls`: `[避免反复前往已检查且无目标的同一容器；切勿忽略关闭状态容器]`
     * 负例 0 误绑 + 全部 4 题 100% 零提示回放通过 $\to$ 入库并连边 `E_abst(atom_L0:acquire_book_1 → atom_L1:acquire_any_object_3, slot5.object)`（**保留 `L0`！**）。
   - **针对 `atom_L0:place_book_on_armchair_2`（有 2 个显式具体槽 `slot5.object=book` 和 `slot6.dest=armchair`）**：
     * **第 1 步向上（`L0 → L1`）**：规划放开 `slot5.object: book → any_portable_object`（冻结 `slot6.dest=armchair`）$\to$ 主动采样 2 个“放不同物品到 `armchair`”的正探针探索 $\to$ 综合 3 条成功轨迹归纳 `atom_L1:place_any_object_on_armchair_4` $\to$ 100% 全量回放入库并连边 `E_abst`；
     * **第 2 步向上（`L1 → L2`）**：规划放开 `slot6.dest: armchair → any_receptacle`（此时 `object` 已泛化）$\to$ 主动采样 3 个不同目标容器（如 `desk`, `shelf`, `sidetable`）的正探针 + 2 个负例（如 `examine` 不放置的任务）$\to$ 综合多条成功轨迹归纳 `atom_L2:place_any_object_on_receptacle_5` $\to$ 100% 全量回放通过入库并连边 `E_abst`（**保留 `L0` 与 `L1`！**）。
6. **`Algo 6 Phase D` 轨道 ② 类 PyTorch 流程组合泛化 + 超边注册**：
   - 归纳 `wf_L0:simple_place_book_on_armchair_6`，`call_graph = [Step 1: acquire_book_1, Step 2: place_book_on_armchair_2]`，写入组合超边 `E_comp`；
   - 对工作流自身按轨道 ① 逐槽放开 `object` (`wf_L1`) $\to$ `dest` (`wf_L2:simple_place_any_object_on_receptacle_8`)，调用图自动升级指向共享子函数 `[atom_L1:acquire_any_object_3, atom_L2:place_any_object_on_receptacle_5]`，多任务探索 + 100% 全量回放通过并注册 `E_abst` 与 `E_comp`！

##### ▶ 任务 `T02`: `"put some cd on dresser."`
- **`Algo 1`**：解析出 `task_frame(predicate=place, object=cd, dest=dresser)` 及 2 个子任务 $[z_1(\text{acquire cd}), z_2(\text{place cd on dresser})]$。
- **`Algo 3` 检索**：在 `V_wf` 中从低到高查找，`L0/L1` 不匹配（`cd != book`, `dresser != armchair`），升至 `L2` 立即精确包含命中 **`wf_L2:simple_place_any_object_on_receptacle_8`**！展开调用 `[atom_L1:acquire_any_object_3(object="cd"), atom_L2:place_any_object_on_receptacle_5(object="cd", dest="dresser")]`。
- **`Algo 4` 执行**：零提示一次通关（`pass@1 = True`，约 6–10 步）！
- **`Algo 6` 演化**：`traj_T02` 存入 `TrajStore`；全局关联判定为 `A_CONTAINED_IN_B` 且 `pass@1=True` $\to$ **零冗余不新建重复技能**，直接追加 `T02` 至复用技能的 `verified_task_ids`！

##### ▶ 任务 `T03`: `"put a cellphone in safe."`（★ 关键边界案例：目标容器 `safe` 初始关闭！）
- **`Algo 1 & 3`**：同样命中 `wf_L2:simple_place_any_object_on_receptacle_8` 及其子函数 `atom_L1:acquire_any_object_3` 与 `atom_L2:place_any_object_on_receptacle_5`。
- **`Algo 4` 首次试跑（假设在 `T01` 探索中碰巧采到的目标容器都是敞开的 `desk/shelf/sidetable`，尚未遇到闭合目标容器！）**：
  - Stage 1 (`acquire cellphone`)：因 `atom_L1:acquire_any_object_3` 已在 `T01` 探索中固化了寻物开柜守卫，顺利找到并拿起 `cellphone 1`（$S_{\text{mid}}^{(1)} = \text{holding}(\text{cellphone})$ **达成！**）；
  - Stage 2 (`place cellphone in safe`)：智能体走到 `safe 1`，发现 `safe 1 is closed`，因 `place` 流程里还未写明闭合目标容器守卫，反复尝试 `move cellphone 1 to safe 1` 失败或盲目游走直至失败！
- **`Algo 5` 方法二层级分解与逆向目标回溯（一次精准定位！）**：
  - Step 1：大段完备性预检通过（`acquire → place` 必然完成任务）；
  - Step 2：Depth 1 免执行核验分界快照 $\to$ Stage 1 快照观测 `You pick up the cellphone 1` 满足 $S_{\text{mid}}^{(1)}$（**整枝跳过！**）；Stage 2 末态仍手持 `cellphone 1` 未放入 `safe 1` $\to$ **锁定 `first_unachieved_stage = 1` (`Stage 2: place`)**；
  - Step 3–4：物理切片聚焦到到达 `safe 1` 的 3 步，逆向目标回溯：
    $$\Delta O_2^{\text{missing}} = \text{Regress}(\text{in}(\text{cellphone}, \text{safe}),\, \text{move\_failed}) \setminus \hat{O}_2 = \{\text{isOpen}(\text{safe 1})\}$$
    精确产出修复计划：`["go to safe 1", "open safe 1", "move cellphone 1 to safe 1"]`！
  - 重跑 **1 次即成功通关**，并提炼零编号通用 `pitfall`：`{trigger: "placing object into a closeable receptacle", error: "attempting to move object into a closed receptacle", preventive_rule: "if destination receptacle is closed, execute open <receptacle> before move <object> to/in <receptacle>"}`。
- **`Algo 7` 范围内渐进补充完善 + 100% 全量回放（体现用户“预算有限允许后续完善+全量回放”核心设计！）**：
  - 因为 `T03` 严格落入 `atom_L2:place_any_object_on_receptacle_5` 的声明范围但首次未达预期，触发 `Algo 7` Copy-on-Write 升级为 `v2`：
    * 增加显式 `case_guard`: `if destination receptacle is closed -> open receptacle before move`；
    * 追加通用 `pitfall` 与 `safe` 示例 `exemplar`；
  - 对 `atom_L2:place_any_object_on_receptacle_5` 覆盖的全部历史任务（`T01`, `T02`, 探针题）+ `T03` 执行 **100% 零提示全量回放** $\to$ 全通过 $\to$ 原子提交 `v2`（**零遗忘、能力严格单调增强，且此后 `fridge`/`cabinet`/`drawer`/`microwave` 全部自动受益！**）。

---

#### 阶段二：灯下检视族（`T04–T06`）—— 验证跨族原子子函数共享复用与同义句式统一

##### ▶ 任务 `T04`: `"examine the tissuebox with the desklamp."`
- **`Algo 1` 六槽拆解**：
  - $z_1$: `acquire(object=tissuebox)` $\to$ $S_{\text{mid}}^{(1)} = \text{holding}(\text{tissuebox})$；
  - $z_2$: `predicate=examine_with_light`, `object=tissuebox`, `instrument_tool=desklamp`, `dest=default_in_env` $\to$ $I_2 = \text{holding}(\text{tissuebox}),\; O_2 = \text{examined\_under\_lit}(\text{tissuebox}, \text{desklamp})$。
- **`Algo 3` 检索（跨族零冗余共享！）**：
  - `V_wf` 无 `examine_with_light` 工作流；
  - 子任务 $z_1$ 立即匹配并复用已有 **`atom_L1:acquire_any_object_3`**（跨族 100% 共享，零重新学习寻物！）；
  - 子任务 $z_2$ 标 `GAP_NEW`。
- **`Algo 4 & 6` 演化**：
  - 执行通关（拿纸巾盒 $\to$ 走到 `desklamp 1` $\to$ `use desklamp 1`），留存原始轨迹 `traj_T04`；
  - 仅新建 1 个正交底层原子 `atom_L0:examine_tissuebox_with_desklamp_9`；
  - 轨道 ① 放开 `slot5.object: tissuebox → any_portable_object`，主动在纯 `train` 池采样 3 个异构物体灯检任务（如 `cd`, `keychain`, `pen`）探索执行，综合 4 条成功轨迹归纳出 `atom_L1:examine_any_object_with_desklamp_10`（固化关键规程：“持目标物体前往 `desklamp`，**必须持有物体在手时执行 `use desklamp`，切勿提前放下物体**！”），100% 全量回放入库；
  - 轨道 ② 归纳复合工作流 `wf_L0` 并泛化为 **`wf_L1:acquire_and_examine_any_object_with_desklamp_12`**，其 `call_graph = [atom_L1:acquire_any_object_3, atom_L1:examine_any_object_with_desklamp_10]`，注册 `E_comp` 与 `E_abst`！

##### ▶ 任务 `T05`: `"look at statue under the desklamp."`
- **`Algo 1`**：尽管自然语言从 `examine ... with` 变为 `look at ... under`，但新戴维森事件语义六槽将其标准化为完全相同的 `polarity_tag="examine_with_light"`, `object=statue`, `instrument_tool=desklamp`！
- **`Algo 3 & 4`**：立即命中 `wf_L1:acquire_and_examine_any_object_with_desklamp_12`，零新增、1-shot 直接通关！

##### ▶ 任务 `T06`: `"examine the laptop with the desklamp."`
- **演示方法二处理部分可观测搜寻瓶颈**：假设 `laptop` 位于房间角落某未检家具上，首次执行因步数浪费在重复查柜子而未在 Stage 1 找到 `laptop`（$S_{\text{mid}}^{(1)}$ 未达成）。
- **`Algo 5`**：
  - Depth 1 快照校验立刻锁定 **`first_unachieved_stage = 0`（Stage 1: `acquire laptop`）**（绝不再出现 `V6.5` 的 `unach=None`！）；
  - 确定性事实表列出：`checked_empty = {desk 1, dresser 1, shelf 1..3}`, `unchecked_locs = {bed 1, armchair 1, sidetable 2}`；
  - 逆向回溯给出缺失差集 $\Delta O_1 = \{\text{inspect\_unchecked\_surfaces}(\text{bed 1, armchair 1, sidetable 2})\}$，重跑 **1 次精准直达 `bed 1` 找到 `laptop` 并点亮台灯通关！**
- **`Algo 7`**：检查 `atom_L1:acquire_any_object_3` 是否已覆盖“优先全面遍历未查敞开台面再逐一排查闭合容器、严禁回访已查空位”的 `pitfall`；若不足则补充完善并通过全量回放升级。

---

#### 阶段三：清洗安放族（`T07–T10`）—— 验证三段串联复用 + 隐式定语句式拆解 + 抗混淆能力

##### ▶ 任务 `T07`: `"clean some bowl and put it in fridge."`
- **`Algo 1` 六槽拆解（3 个正交原子阶段，严格零先验设备臆造！）**：
  - $z_1$: `acquire(object=bowl)` $\to$ $S_{\text{mid}}^{(1)} = \text{holding}(\text{bowl})$；
  - $z_2$: `predicate=clean` (`polarity_tag="transform:clean"`), `object=bowl`, `instrument_or_tool=default_in_env`（因题面未显式点名装置，诚实填默认，具体交互设备由真实通关轨迹沉淀入 `procedure`！）, `target_or_destination=default_in_env` $\to$ $I_2 = \text{holding}(\text{bowl}),\; O_2 = \text{holding}(\text{clean bowl})$；
  - $z_3$: `predicate=place`, `object=bowl (attr=clean)`, `target_or_destination=fridge` $\to$ $I_3 = \text{holding}(\text{clean bowl}),\; O_3 = \text{in}(\text{clean bowl}, \text{fridge})$。
- **`Algo 3` 检索（高度零冗余共享！）**：
  - $z_1$ 100% 复用 **`atom_L1:acquire_any_object_3`**；
  - $z_3$ 100% 复用 **`atom_L2:place_any_object_on_receptacle_5 (v2)`**（因为 `v2` 在 `T03` 已学会“闭合目标容器先 `open`”，所以面对闭合的 `fridge` **一次直接 `open fridge → move bowl to fridge` 通关，零试错！**）；
  - 仅中间段 $z_2$ 为 `GAP_NEW`！
- **`Algo 6` 演化**：
  - 仅新建 1 个正交底层原子 `atom_L0:clean_bowl_13`（在真实通关轨迹中自然学会使用场景中可清洗装置并写入 `procedure`，`instrument_or_tool` 保持 `default_in_env` 以兼容不同房间/环境）；
  - 轨道 ① 放开 `slot5.object: bowl → any_cleanable_object`，主动在纯 `train` 池采样 3 个异构清洗任务（如 `plate`, `fork`, `mug`）探索，综合 4 条成功轨迹与失败归因（如“必须走到清洗池旁且手持物体直接执行 `clean` 命令，无需先放下物体！”）归纳出 **`atom_L1:clean_any_object_14`**，负例（`heat`/`cool` 任务）0 误绑 + 100% 全量回放入库；
  - 轨道 ② 归纳工作流 `wf_L0 → wf_L1 (泛化 object) → wf_L2:clean_and_place_any_object_on_receptacle_17`，其 `call_graph = [acquire_any_object_3, clean_any_object_14, place_any_object_on_receptacle_5]`，注册 `E_comp` 与 `E_abst`！

##### ▶ 任务 `T08`: `"put a clean lettuce in sidetable."`（★ 隐式定语 `clean` 自动桥接检验）
- **`Algo 1`**：句面只有一个动词 `put`，但六大语法槽位补全将 `clean` 识别为 `slot4.obj_attr_pred = clean (concrete)`，而初始状态 `init_obs` 中生菜未具 `clean` 状态！拆解律 B（状态跨度桥接）自动展开为 3 段标准事件流：`acquire(lettuce) → transform:clean(lettuce, tool=default_in_env) → place(lettuce, dest=sidetable)`（与 `T07` 六槽完全一致，零错配！）；
- **`Algo 3 & 4`**：100% 命中 `wf_L2:clean_and_place_any_object_on_receptacle_17`，零新增、1-shot 直接通关！

##### ▶ 任务 `T09`: `"put a clean egg in diningtable."` & `T10`: `"put a clean kettle in stoveburner."`
- **`T09`**：100% 命中 `wf_L2:clean_and_place_any_object_on_receptacle_17`，零新增 1-shot 通关。
- **`T10`（抗词汇混淆检验）**：尽管目的地是 `stoveburner`（传统语义检索极易联想到加热！），但在六槽表示中 `slot4.obj_attr_pred = clean`（驱动中段为 `transform:clean`）与 `slot6.target_or_destination = stoveburner`（仅作为终段 `place` 的参数）严格正交解耦！直接命中 `wf_L2:clean_and_place_any_object_on_receptacle_17`，零混淆 1-shot 通关！

---

#### 阶段四：冷却安放族（`T11–T13`）—— 验证同域反义隔离与 `cool potato -> microwave` 王牌对抗

##### ▶ 任务 `T11`: `"cool some egg and put it in countertop."`
- **`Algo 1`**：3 段正交拆解 `acquire(egg) → transform:cool(egg, tool=default_in_env) → place(egg, dest=countertop)`。
- **`Algo 3`**：$z_1, z_3$ 100% 复用已有 `Acquire` 与 `Place`，仅 $z_2$ 标 `GAP_NEW`（`Algo 2 Gate 1` 判定 `polarity_tag="transform:cool"` 与 `"transform:clean"` 为 `UNRELATED/CONFLICT`，精准一票否决 `clean` 技能！）。
- **`Algo 6`**：
  - 建 `atom_L0:cool_egg_18` $\to$ 轨道 ① 放开 `slot5.object`，主动探索 3 个异构冷却任务（如 `apple`, `mug`, `lettuce`），综合 4 条成功轨迹归纳出 **`atom_L1:cool_any_object_19`**（从真实轨迹自然固化关键规程与 `pitfall`：“走到可用冷却装置前，手持目标物体直接执行 `cool` 动作；无需且不应先将物体放进冷却装置再拿出，否则浪费步数甚至遗失手持状态！”），负例（`clean`/`heat`）0 误绑 + 100% 全量回放入库；
  - 轨道 ② 归纳并两步泛化出 **`wf_L2:cool_and_place_any_object_on_receptacle_22`**，复用 `[acquire_any_object_3, cool_any_object_19, place_any_object_on_receptacle_5]`，注册 `E_comp` 与 `E_abst`！

##### ▶ 任务 `T12`: `"put a cool tomato in diningtable."`
- **`Algo 1 & 3 & 4`**：前置定语 `cool` 经六槽 `obj_attr_pred=cool` 自动补全中段冷却，100% 命中 `wf_L2:cool_and_place_any_object_on_receptacle_22`，1-shot 直接通关！

##### ▶ 任务 `T13`: `"put a cool potato in microwave."`（★ 王牌同域反义 + 关闭容器双重对抗测试！）
- **`Algo 1` 六槽正交解耦**：
  - `slot4.obj_attr_pred = cool` $\implies$ 中段 $z_2$：`polarity_tag="transform:cool"`, `instrument_or_tool=default_in_env`；
  - `slot6.target_or_destination = microwave` $\implies$ 终段 $z_3$：`polarity_tag="place"`, `target_or_destination=microwave`！
- **`Algo 3 & 4`**：
  - 即使未来库里已经存在 `Heat_Any_Object`，`z_2` 的 `polarity_tag="transform:cool"` 在 `Algo 2 Gate 1` 也会瞬间将 `Heat` 判为 `OPPOSITE_CONFLICT` 归零排除！
  - 100% 精准命中 `wf_L2:cool_and_place_any_object_on_receptacle_22(object="potato", dest="microwave")`；
  - 终段到达闭合的 `microwave` 时，直接触发 `atom_L2:place_any_object_on_receptacle_5 (v2)` 的 `case_guard`（先 `open microwave 1`，再 `move potato 1 to microwave 1`），**一次零失误通关！**

---

#### 阶段五：加热安放族（`T14–T17`）—— 补齐最后一块原子拼图

##### ▶ 任务 `T14`: `"put a hot apple in sidetable."`
- **`Algo 1`**：`slot4.obj_attr_pred = hot` $\implies$ 3 段：`acquire(apple) → transform:heat(apple, tool=default_in_env) → place(apple, dest=sidetable)`。
- **`Algo 3`**：$z_1, z_3$ 100% 复用已有通用原子，仅中段 $z_2$ (`transform:heat`) 标 `GAP_NEW`（`clean`/`cool` 全部被 Gate 1 一票否决）。
- **`Algo 6`**：
  - 建 `atom_L0:heat_apple_23` $\to$ 轨道 ① 放开 `slot5.object`，主动探索 3 个异构加热任务（如 `tomato`, `mug`, `egg`），综合 4 条成功轨迹归纳出 **`atom_L1:heat_any_object_24`**（从真实轨迹自然固化规程与 `pitfall`：“持目标物体走到可用加热装置前直接执行 `heat` 动作，确保动作前后物体仍在手中再进入放置阶段！”），负例（`cool`/`clean`）0 误绑 + 100% 全量回放入库；
  - 轨道 ② 归纳并泛化出 **`wf_L2:heat_and_place_any_object_on_receptacle_27`**，复用 `[acquire_any_object_3, heat_any_object_24, place_any_object_on_receptacle_5]`，注册 `E_comp` 与 `E_abst`！

##### ▶ 任务 `T15–T17`: `Bread→CounterTop`, `Cup→Cabinet`, `Potato→CounterTop`
- 三题全部 100% 精准命中 `wf_L2:heat_and_place_any_object_on_receptacle_27`（其中 `T16` 目标为闭合 `cabinet`，由 `Place v2` 守卫自动先 `open cabinet`；`T17` 虽换为显式动词句式 `heat some potato and put it in countertop`，六槽映射完全等价于 `T14`！），**零新增原子、全部 1-shot 直接通关！**

---

#### 阶段六：双物品搬运族（`T18–T20`）—— 王牌检验：类 PyTorch 量词循环零冗余封装 + 暴露并根治双物重拿死循环

##### ▶ 任务 `T18`: `"find two pencil and put them in drawer."`
- **`Algo 1` 六槽拆解（拆解律 C：量词循环折叠！）**：
  - `task_frame`: `slot3.predicate=place`, `slot4.quantifier=exists_k (quant_count=2)`, `slot5.object=pencil`, `slot6.dest=drawer`；
  - `outer_control = {type: "loop_quantifier", count: 2, distinct_instance_guard: True}`；
  - 内部原子子任务流仅保留**单实例 2 步**：$[z_1: \text{acquire}(\text{pencil}),\; z_2: \text{place}(\text{pencil}, \text{drawer})]$！
- **`Algo 3` 检索（★ 零新增任何底层原子技能！）**：
  - `V_wf` 中尚无 `loop_quantifier (count=2)` 的工作流（单物工作流因 `outer_control` 与 `slot4.quantifier` 不等被精确拦截，绝不误把双物任务当成单物做一半就停！）；
  - 内部子任务 $z_1, z_2$ **100% 直接绑定复用**早已泛化成熟的 `atom_L1:acquire_any_object_3` 与 `atom_L2:place_any_object_on_receptacle_5 (v2)`！
- **`Algo 4` 执行（★ 推演中发现的核心边界陷阱并已反写进伪代码！）**：
  - 第 1 轮迭代：找到 `pencil 1` $\to$ `open drawer 1` $\to$ `move pencil 1 to drawer 1` $\to$ `completed_instance_ids.add("pencil 1")`；
  - **关键防坑**：进入第 2 轮迭代找第 2 支铅笔时，若没有 `completed_instance_ids` 排除守卫，9B 智能体走到 `drawer 1` 看到 `pencil 1` 会把它重新 `take` 出来反复原地打转！有了 `distinct_instance_guard=True`（已写入 `Algo 1` 与 `Algo 4`），执行器严格跳过已安置实例 `pencil 1` 及目标容器，干净找到 `pencil 2` 并放入 `drawer 1` 一次通关！
- **`Algo 6 Phase D` 轨道 ② 零冗余封装复合工作流 + 泛化**：
  - 底层新增原子技能数 `= 0`！
  - 直接新建 `wf_L0:pick_two_pencil_to_drawer_28`（`call_graph` 为 `Loop(2, distinct_guard=True): [acquire_any_object_3, place_any_object_on_receptacle_5]`），注册 `E_comp`；
  - 按轨道 ① 对工作流自身逐槽放开 `object` (`wf_L1`) $\to$ `dest` (`wf_L2:pick_two_any_object_to_receptacle_30`)，在纯 `train` 池主动探索 3 个异构双物任务（如 `two pillow → sofa`, `two key → safe`, `two saltshaker → cabinet`），综合多轨迹 + 100% 全量回放入库并注册 `E_abst` 与 `E_comp`！

##### ▶ 任务 `T19`: `"find two winebottle and put them in cabinet."` & `T20`: `"find two remotecontrol and put them in coffeetable."`
- 两题均 100% 精准命中 **`wf_L2:pick_two_any_object_to_receptacle_30`**，且 `T19` 的闭合 `cabinet` 由 `Place v2` 守卫自动开启、`distinct_instance_guard` 杜绝重拿第 1 瓶酒，**两题全部零新增、1-shot 直接通关！**

---

### 3.3 20 题全推演终局超图技能库盘点 & 未见测试集 `95%–98%+` 覆盖证明

走完这 20 道纯训练任务后，系统零人工编写、零硬编码地演化出如下**极致紧凑、双轨正交、全层级保留的有向超图技能库**：

1. **原子技能层 $V_{\text{atom}}$（仅 6 棵互不重叠的正交原子能力树！）**：
   | 原子能力树 | 保留的低层具体通道 (`L0/L1`) | 顶层泛化技能 (`L1/L2`) | 经多轨迹实测固化的核心 `case_guards` & `pitfalls` | 被复用工作流数 |
   | :--- | :--- | :--- | :--- | :---: |
   | **Tree 1: 寻取** | `L0: acquire_book` | `L1: acquire_any_object` | 去重不回访已查空位；遇闭合容器先 `open`；双物循环跳过已安置实例 | **6 / 6 (100% 全族共享!)** |
   | **Tree 2: 放置** | `L0: place_book_armchair`, `L1: place_any_armchair` | `L2: place_any_object_on_receptacle (v2)` | 经 `T03` 渐进补充：`if dest is closed -> open dest before move` | **5 / 6 (83% 跨族共享!)** |
   | **Tree 3: 灯检** | `L0: examine_tissuebox_lamp` | `L1: examine_any_object_with_desklamp` | 必须持物体在手执行 `use desklamp`，切勿先放下物体 | 1 / 6 |
   | **Tree 4: 清洗** | `L0: clean_bowl_sink` | `L1: clean_any_object_at_sink` | 手持物体至 `sinkbasin` 直接 `clean <obj> with sinkbasin` | 1 / 6 |
   | **Tree 5: 冷却** | `L0: cool_egg_fridge` | `L1: cool_any_object_in_fridge` | 手持物体至 `fridge` 直接 `cool <obj> with fridge`（无需放进再拿） | 1 / 6 |
   | **Tree 6: 加热** | `L0: heat_apple_microwave` | `L1: heat_any_object_in_microwave` | 手持物体至 `microwave` 直接 `heat <obj> with microwave` | 1 / 6 |

2. **复合流程层 $V_{\text{wf}}$（6 棵与底层共享超边 $E_{\text{comp}}$ 绑定的工作流树）**：
   - `wf_L2: simple_place_any_object_on_receptacle` $\xrightarrow{E_{\text{comp}}} [\text{Tree 1}, \text{Tree 2}]$
   - `wf_L1: acquire_and_examine_any_object_with_desklamp` $\xrightarrow{E_{\text{comp}}} [\text{Tree 1}, \text{Tree 3}]$
   - `wf_L2: clean_and_place_any_object_on_receptacle` $\xrightarrow{E_{\text{comp}}} [\text{Tree 1}, \text{Tree 4}, \text{Tree 2}]$
   - `wf_L2: cool_and_place_any_object_on_receptacle` $\xrightarrow{E_{\text{comp}}} [\text{Tree 1}, \text{Tree 5}, \text{Tree 2}]$
   - `wf_L2: heat_and_place_any_object_on_receptacle` $\xrightarrow{E_{\text{comp}}} [\text{Tree 1}, \text{Tree 6}, \text{Tree 2}]$
   - `wf_L2: pick_two_any_object_to_receptacle` $\xrightarrow{E_{\text{comp}}} \text{Loop}(2, \text{distinct}): [\text{Tree 1}, \text{Tree 2}]$

3. **未见测试集（含 140 题官方 `clean_test` 及更复杂未见组合）达到 `95%–98%+` 的理论覆盖假设与待实测验证目标**：
   - **结构全覆盖设计假设**：对于任意未见新任务（例如全新物体 `SoapBar`/`Vase`/`Fork`/`CreditCard` + 全新目标容器 `GarbageCan`/`Safe`/`Shelf`/`Cabinet` + 任意句式变体），预期经 `Algo 1` 六槽标准化后，`Algo 3` 可在 `O(|V|)` 内精准命中对应顶层工作流与经多轨迹校准的共享原子子函数（目标同域反义误绑率趋近 `0%`）；
   - **长程复合任务零样本组合设计假设**：即使测试时遇到训练集从未出现过的组合（例如“清洗两个苹果再加热后放到抽屉里”），虽无整任务工作流，`Algo 1` 拆解出 `Loop(2): [acquire → clean → heat → place]` 后，`Algo 3` 仍可对各中间子阶段逐一复用已有原子子函数 Tree 1/4/6/2，实现跨任务组合迁移；
   - **理论性能上界与实测验证目标**：在技能路由精准、边界守卫完备的理论前提下，主要剩余风险为极端大空间（25+ 闭合容器）在 `max_steps=45` 下的部分可观测搜寻物理步数约束，因此将未见测试集单次 `pass@1` 设定为冲击 **`95%–98%+`** 的待实测验证目标（一切最终结论均以冻结后真机实测为准，绝不提前断言）。

---

### 3.4 推演与事前双审中主动暴露的 12 处细节漏洞与当场加固记录

严格按照用户“推演发现不严谨立刻反修伪代码”的科学闭环，结合 20 题推演与 `@audit-verifier` (`#603`) + `@method-designer` (`#604`) 事前同行严苛审稿，共抓出并已全部反写进第二章伪代码的 **12 处核心加固**：

1. **加固 1（工具补语 vs 目标容器正交分离 & 零先验设备臆造）**：`Schema 2` 泛化为 `instrument_or_tool` 与 `target_or_destination`；题面未显式指明设备时诚实填 `default_in_env`，绝不硬编码环境设备词表或属性→设备映射。
2. **加固 2（9B 轻量扁平 JSON 编译防截断）**：新增 2.2.8 节 P1–P8 共 8 套 $\le 6$ 顶层键扁平 Schema，完整 `SlotValue` 与 `five_tuple` 由 Python 确定性编译；`Algo 1` 注入动态 `H_lib` 活跃谓词表 + `Algo 2` 增加持久化 `(pred_A, pred_B)` 3 态语义缓存，消除 9B 同义漂移与截断风险。
3. **加固 3（`Algo 2` 代数反对称 + 排斥域绝对优先 + `runtime_discovered` 边界收紧）**：规则 (a) 仅豁免非 `is_task_arg` 隐式槽；`MembershipCheck` 四级短路且 `exclusions` 绝对优先于 `verified_instances`；`DomainSetRelationCheck` 按字典序规范入参保障反对称性。
4. **加固 4（`Algo 4` 基线 100% 公平对称 & 0-LLM 事实门控 & 条件触发核验）**：通用轨迹去重摘要对全部基线与 Ours 一字不差对称开启（零环境观测正则）；`completed_instance_ids` 仅在绑定 `loop_quantifier` 工作流时按动态 `slot5.object` 词元激活并单列消融；`ActorLLM_NextAction` 同次输出 `stage_done_claim` 按需触发 2 键后置核验（消除每步双调 LLM 的 3× 延迟与算力偏差）。
5. **加固 5（`Algo 5` 循环防越界 + 0-step 复核 + 纯公开覆盖差集）**：`stage_spans` 显式带 `(iter_idx, subtask_idx)` 杜绝 `pick_two` `IndexError`；Depth 1 复核 0-step 跳过段且硬断言 `first_unachieved_stage != None`；搜寻瓶颈纯用 `unexecuted_admissible = seen_admissible \ executed_all_trials` 与 `repeated_cycles`（零环境词正则）。
6. **加固 6（`Algo 6` 零隐藏标签 1-way 采样 + 局部失败防误排 + 压缩切片防爆窗 + 限流）**：离线对纯 `train` 公开 `task_text` 建 6 槽预索引缓存（严禁读取 ALFWorld `family` 目录名，物理剔除 dev/test）实现 0-LLM 确定性 1-way 采样；他段失败标 `inconclusive_other_stage` 绝不误加 `exclusions`；多轨迹综合仅喂 $\le 10$ 步/条的压缩阶段切片（$\le 500$ tok）；单题 `max_promotions_per_task = 2` 防冷启动超时。
7. **加固 7（`Algo 6/7` 两段式 100% 零遗忘硬门禁 + 分裂防悬空指针）**：(A) 隔离屏蔽下层直系子技能实证新节点本体 `Alignment == 1.0`；(B) 完整未屏蔽主库扫描 `E_comp` 反向依赖工作流与全库路由受影响任务 $\mathcal{A}_{\text{interfered}}$ 实证 `forgetting_rate == 0.00%`；`call_graph` 双存 `callee_skill_id + subtask_frame_template` 防止分裂悬空指针。
8. **加固 8（跨环境数字编号规范化下沉 `EnvAdapter`）**：防止核心代码写死去编号正则误伤 AppWorld/WebShop 订单号/SKU 参数。
9. **加固 9（省略动词的前置定语句式拆解律 B 自动桥接）**：如 `T08/T12/T14` 自动由 `slot4.obj_attr_pred` 相对初态差派生改性子阶段。
10. **加固 10（预算有限时范围内渐进补充完善闭环 `Algo 7`）**：如 `T03 (Safe)` Copy-on-Write 补 `open` 守卫 + 全量两段式回放升级，淘汰 `V6.5` 碎片 `_split` 补丁。
11. **加固 11（多轨迹探索门槛与诚实停级）**：严格校验异构成功轨迹 $\ge 2$ 条且两段式回放 100% 通过，否则诚实停留低层绝不虚标适用域。
12. **加固 12（物理隔离独立包 `unified_core_v7/`）**：零改动原 `unified_core/` 保全 V6 全部历史产物与 `code_tree_sha256` 零漂移。

### 3.5 V7.0-RC3 至 V7.0-RC10 显微镜实测暴露共性机理与反修伪代码定稿记录

在严格遵守“小规模真机显微镜逐环节核验 → 发现共性底层机理偏离即先反修伪代码与实现、绝不带病盲扩”闭环下，RC2–RC6 四轮显微镜共暴露并反写定稿如下 **通用底层机理（100% 领域无关、0 环境词、0 测试集触碰）**：

1. **RC3–RC4（拆解显式上卷、循环防 0-step 跳过、末段禁早退、M2 全局穿透）**：`Algo 1` 增加拆解律 B1 前置获取规则与显式槽上卷；`Algo 4` 禁止 `iter_i>=2, s_pos=0` 0-step 跳过与末段 `VerifyPostState` 幻觉早退；`Algo 5` 训练期第 2 次重试强制全局穿透（`target_stage_idx=-1`）且测试/回放严守零温度零提示。
2. **RC5–RC6（正交域描述与命名、实证正例保留与诚实收缩公理）**：`P4/P5` 确立正交域描述与正交命名铁律（禁止把冻结槽语义混入放开槽或提前泛化冻结槽名）；`Algo 6 Phase C` 落地 `Verified-Positive Preservation` 公理——当门禁 A 中偶发高方差探针未过零提示回放、但母集 100% 零退化且保留集含母集 + $\ge 1$ 个异构新实证时，在 CoW 沙盒诚实剔除未过探针并重跑完整门禁 A+B（绝不虚标、绝不连坐误杀）。
3. **RC7（Stage 1–2 显微镜 7 项共性底层根治）**：
   - **Fix 1（`Algo 1` 三重纯语法守恒）**：全前置阶段 `subtasks[:-1]` 均禁拆 `acquire(tool)`（堵住非首段 `subtasks[1]` 漏网）；纯英语介词短语 `with/under/using/via <noun>` 信息守恒防丢 `tool`（不误伤已入 `constr` 跨环境句式）；真实 `init_obs` 下含显式 `tool/dest/obj_attr` 的单段操作强制核验拆解律 B1 前置 `acquire(obj)`。
   - **Fix 2（`P8 VerifyPostState` 因果事实铁律）**：显式传入 `LAST EXECUTED ACTION`，写死“被动移动/观察（看到物体）绝不满足持有/状态跃迁后置条件”。
   - **Fix 3（`P3/P5/Algo 6/Algo 7` 轨迹严格 Grounding 与全字段防漏词）**：`P5` 6 键升级引入跨环境泛化 `pre_state`（彻底清除单条 L0 房间/单一容器偏置）；`procedure` 严格忠实于多条真实成功轨迹的终结动作模式；继承 `case_guards` 同步参数化清洗旧具体词并过滤 `exclude_from_skill` 元指令幻觉。
   - **Fix 4（`Algo 4` 状态级周期无进展动作对称拦截）**：`deterministic_factual_guard` 对称升级，拦截近 16 步内 $\ge 2$ 次零信息增益（`obs_after == obs_before` 或 `obs_after ⊂ obs_before`）动作的周期振荡，绝不误杀合法跨状态往返，Ours 与全部公平基线一字不差共享。
   - **Fix 5（`Algo 6 Phase B` + `Algo 7` 局部故障阶段精准归因）**：仅对 M2 定位的故障阶段触发 `Algo 7`（无辜上游阶段绝不连坐）；`Algo 7` Step 4 仅在目标阶段实证失败或显式 `tighten_excl` 时才允许收紧 `exclusions`，杜绝误排正常合法实体。
   - **Fix 6–7（全透明 `[V7-Algo7]` 日志 & `eval_runner.py` 线程安全并发计量）**：`eval_runner` 接入线程隔离 `track_episode_usage()` 并支持保序 `max_workers` 并发。
4. **RC8（全 6 阶段 20 题终局显微镜 5 项收官加固，直指 `forgetting_rate == 0.00%` 与 6 原子树 + 6 工作流树极简收敛）**：
   - **Fix 1（`Algo 6 Phase C` 假设检验式主动探索沙盒 `H_probe`）**：训练期探索正探针时，临时将母技能按拟放开槽位参数化为探索假设草案挂入隔离沙盒 `H_probe`（绝不写入主库，正式门禁 A+B 与测试期严禁使用），直接检验母技能规程迁移到异构新实体的有效性并暴露真实边界差异（彻底消除跨设备/特异操作白板探针盲撞超时）。
   - **Fix 2（`Algo 1` 三段式复合工作流规范化 & 已完成改性属性解耦律）**：对通过守恒校验的 $\ge 3$ 段链 `[acquire, mid_transform, final_op]`，将末段已完成的前置属性 `slot4.obj_attr_pred` 归位 `default_in_env`（100% 跨族共享唯一泛化放置原子树），并将顶层工作流谓词确定性规约为 `{mid_pred}_{final_pred}`，使显式双动语句式与隐式前置定语句式 100% 归一到同一棵工作流树且不误触发半交叉检测。
   - **Fix 3（同构高层泛化骨架去重 & 防探针词混名 & 线程安全 `RLock` 缓存）**：`_exists_equivalent_generalized_skill` 拦截已存在同极性同控制流同全开放槽位集合的重复 `L2` 建树；`P5` 与合成器拦截探针具体词残留进泛化名；`SkillHypergraph` 三大语义缓存升级 `RLock` 线程安全读写。
   - **Fix 4（`P8` 精确实体名硬规则 + `P5` 广度多样化搜索原则 + `Algo 4` `loop_quantifier` 同目标容器一致记忆）**：杜绝近似实体名误放行与单类名闭合容器穷举超时，并在绑定的 `loop_quantifier` 工作流下动态保持多实例交付至同一目标容器（归属 `enable_loop_instance_guard` 消融开关）。
   - **Fix 5（Step 4 物理隔离平衡验证集并发评测脚本 `run_v7_step4_isolated_eval.py`）**：严格仅从 `reserved_120` 抽取 6 族平衡验证集，双重硬断言与 `allowed_train_ids` / `H_lib` / `dev` / `test` 全部 0 重叠，一键跑齐 `ours_full`、5 基线与消融并自动生成 2.3 节双轨局限性审计报告。
5. **RC9（Step 4 物理隔离 30 题全 6 臂实测 + 全部 7 道 `pass@1` 失败题逐步骤 X 光解剖后落地的 6 项 100% 领域无关工程细节收官加固）**：
   - **Fix 1（决胜末尾 `Exemplar` 提取 & L1/L2 洁净去编号呈现，`algo6_m1_evolver.py` / `algo7_refiner.py` / `algo4_contract_executor.py`）**：彻底修复此前 `Exemplar.key_action_seq` 截取前 8 步空摸索前缀（如连开 4 个空抽屉）反向误导新环境穷举 19 个同类闭合容器的根因；统一改为提取成功切片末尾决胜动作 `[-5:]`，并在 `render_skill_contract_block` 对 L1/L2 泛化技能仅展示剥离旧房间实例编号的末尾 $\le 4$ 步决胜模式。
   - **Fix 2（`Algo 1` 三段式首/中/末 `obj_attr` 统一解耦 & 双意图吞并末段守恒校验，`algo1_semantic_parser.py` / `prompts_v7.py`）**：对 $\ge 3$ 段链 `[acquire, mid_transform, final_op]`，同步将首段 `acquire` 及中段与自身谓词同词根的 `obj_attr_pred` 归位 `default_in_env`（保留独立外部属性无损）；并在接口守恒校验中新增通用英语放置动词双意图检查，拦截将显式 `dest` 塞进 2 段状态变换而吞掉末段放置的拆解缺陷。
   - **Fix 3（单阶段职责边界隔离 + 全匹配元排除守卫过滤 + 轨迹观测动词接地校验，`prompts_v7.py` / `algo6_m1_evolver.py` / `algo7_refiner.py`）**：在 P3/P5/P6 强制要求原子技能止步于本阶段后置状态 $O$（杜绝向中间变换原子泄露后续放置步骤）；代码层全匹配拦截任何形式伪元排除守卫（含空格版 `exclude from this skill` / `do not use`）；并用输入成功切片真实观测动作动词集拦截凭直觉编造的未执行放置/放下幻觉守卫。
   - **Fix 4（工作流泛化域下界对齐底层原子子函数域 + `expected_s_mid` 清零实例编号，`algo6_m1_evolver.py`）**：顶层工作流放宽槽位时自动与调用链中核心非 `acquire` 已验证原子子函数的 `domain_desc` 对齐（杜绝顶层工作流把底层已验证通用域缩窄为窄子集），并同步对 `expected_s_mid / s_mid_check` 执行实例数字清理。
   - **Fix 5（`Algo 7` 搜索步数耗尽防护，`algo7_refiner.py`）**：区分大环境搜索超时与实体物理功能不兼容；对搜索空间耗尽/步数超时及无功能冲突的通用前置获取失败，禁止在兜底分支将正常高频实体永久写入通用技能 `exclusions`。
   - **Fix 6（`Algo 5 M2` 保护已守恒多阶段宏计划 & 公开未执行合法动作按词法模板类别 Round-Robin 轮询排序，`algo5_m2_debugger.py` / `prompts_v7.py`）**：禁止因导航/寻路描述向已通过守恒校验的多阶段计划误插无效 `bridge_prerequisite`；对纯公开 `unexecuted_admissible` 剥离实例编号按动作模板分桶、历史探索次数最少优先跨桶 Round-Robin 轮询，彻底消除单一高频编号类霸屏 M2 提示窗口。
6. **RC10（Step 4A `dev_tune_30` 达到 `pass@1=83.33% / pass@3=93.33%` 后，针对全部 5 道剩余失败题与独立审计 `#665` 结构备注落地的 3 项 100% 领域无关底层闭环加固）**：
   - **Fix 1（动作承载域命名 + `_exists_equivalent_generalized_skill` 真正包含校验 + 窄域高层节点真机域拓宽，`prompts_v7.py` / `algo6_m1_evolver.py` / `hypergraph_store.py`）**：
     * `P4_PLAN_SLOT_RANGE_SYSTEM` 增补 `ACTION-AFFORDANCE BREADTH RULE`（按动作承载的一般语义范畴命名放开槽域描述，切忌凭单个具体种子过早缩窄至窄子类）；
     * `_exists_equivalent_generalized_skill` 同构骨架去重分支增加强包含前提：仅当同骨架高层节点 `sk` 真正包含 `base_scope`（`EXACT_MATCH` 或 `A_CONTAINED_IN_B` 且 `base_scope` 具体值不在 `sk.exclusions` 中）才允许短路跳过；
     * 若存在同骨架但范围过窄不包含 `base_scope` 的兄弟高层节点 `narrow_peer`，自动触发 CoW 域拓宽合并闭环：合并双方实证轨迹与已验任务集 + 可选新探针探索 → 在沙盒中用更宽新节点取代 `narrow_peer` 并强制通过完整两段式零提示回放门禁 A+B（母集硬保护双方历史全集零退化）→ 原子调用 `replace_narrow_peer_with_broadened` 重挂 `E_abst` 与工作流 `call_graph`/`E_comp`，严格维持 `half_overlap_rate == 0.00%`。
   - **Fix 2（`Algo 5` 纯公开 MDP 状态差分 `redundant_overhead_actions` 检测与方法一避坑知识沉淀，`algo5_m2_debugger.py` / `algo6_m1_evolver.py` / `prompts_v7.py`）**：
     * 严守底线绝不改动 `P8_ACTOR_STEP_SYSTEM`（对全部基线保持 100% 对称）；
     * 在 `extract_v7_deterministic_fact_table`（别名 `build_deterministic_fact_table`）中新增 0 环境词、0 动词白名单的纯状态机差分统计 `redundant_overhead_actions`，精准检出三类零净状态变化空转：① 对刚交互的同一实体紧接着执行零动作集变化且无新实体发现的只读检查；② 对刚变更状态的同一实体无中间操作立刻执行逆操作复原原状；③ 重复执行零状态变化自检查询且观测完全一致；
     * 将该确定性客观事实接入 M2 诊断及 `Algo 6` Phase C 失败探索轨回收，由 `P5` 综合提炼为零实例编号通用 `pitfall` 与精简 `procedure` 准则，经两段式真机回放验证后自然沉淀入技能库。
   - **Fix 3（`Algo 7` 严格本阶段示例切片隔离 + 工作流静态 `callee_skill_id` 全路径自动同步刷新与零悬挂出厂校验，`algo7_refiner.py` / `hypergraph_store.py` / `algo6_m1_evolver.py`）**：
     * `Algo 7` 补丁升级与正交分裂对原子技能统一使用共享 `extract_compressed_stage_slice(..., max_steps=5/10)`，彻底杜绝下游阶段动作混入中间变换原子示例；
     * 在 `commit_orthogonal_split`、`replace_narrow_peer_with_broadened` 及更高层 `L1/L2` 原子提交时自动同步刷新同库工作流 `call_graph` 与 `E_comp` 中陈旧或已移除的静态 `callee_skill_id`，并在 `run_factory_union_regression` 出厂总检中硬核验 `dangling_callee_count == 0`。

---

## 第四章：现行 `unified_core/` (V6.5) 差距审计与新建物理隔离包 `unified_core_v7/` 施工蓝图

逐行对照 `V6.5` 现行代码（[unified_core/](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/)，11,289 行）与本 V7.0-RC2 规范伪代码，采用 **“零改动封存旧 `unified_core/` + 新建洁净物理隔离包 `unified_core_v7/`（11 文件，~2,600–3,200 行）”** 方案，仅只读复用已过审基础设施（`llm_io`、`env_adapters`、`m2_fact_extractor`），彻底物理斩断 M3/M4 与旧补丁债务：

| V6.5 旧文件核心偏离（带实证行号） | 新建 `unified_core_v7/` 洁净模块映射 | 核心重构约束与零作弊红线 |
| :--- | :--- | :--- |
| [prompts_core.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/prompts_core.py) (`L51–73, L187–203`) 缺六槽补全、单轨迹猜泛化流程 | `schemas.py` + `prompts_v7.py` + `algo1_semantic_parser.py` | 严格落盘 2.2.8 节 P1–P8 轻量扁平 Schema（顶层键 $\le 6$、0 环境词）；Python 确定性编译 `SlotValue/five_tuple`；未明文工具填 `default_in_env`；纯只读 `O_m==I_m` 伪阶段自动丢弃。 |
| [hypergraph_lib.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/hypergraph_lib.py) 缺 `TrajStore`、缺 `exemplars`、`composite_hyperedges=0` | `hypergraph_store.py` | 物理分离 `trajectories.jsonl` 与 `V_atom/V_wf/E_abst/E_comp`；双重校验 `allowed_train_ids`；支持 CoW 事务升级、持久化语义缓存、自动输出 2.3 节量化指标。 |
| [scope_comparator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/scope_comparator.py) 自由文本比较易漂移/错方向 | `algo2_scope_comparator.py` | Gate 1 谓词持久 3 态缓存 + Gate 2 `exclusions` 优先一票否决 + Gate 3 四级短路与字典序对称集合代数 + Gate 4 `domain_tightness`/`single_gap_slot`。 |
| [m3_m4_router.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m3_m4_router.py) 混杂 BGE/M4 残余 | `algo3_hierarchical_retriever.py` | 100% 纯净 M1 检索：`V_wf` (`L0→L1→L2` + `outer_control`) $\to$ 实例化 $\to$ `V_atom` (`L0→L1→L2` 最小 `domain_tightness` 优先 + 跨任务原子复用)。 |
| [constrained_executor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/constrained_executor.py) 缺量词循环与 `exemplars` 呈现 | `algo4_contract_executor.py` | `is_eval_or_replay` 强断言 `repair_hints is None`；0-LLM 确定性门控 + 条件触发 `VerifyPostState`；纯轨迹统计摘要基线/Ours 100% 对称；`completed_instance_ids` 仅绑 `loop_quantifier` 激活并独立消融。 |
| [m2_debugger.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m2_debugger.py) `Type_B` 致 6/6 次 `unach=None` | `algo5_m2_debugger.py` | 大段完备性预检 + Depth 1 支持循环索引与 0-step 复核（硬断言 `first_unachieved_stage != None`）+ 纯公开 `unexecuted_admissible` 覆盖差集 vs 递归物理切片 + 逆向回溯 + 通用 `pitfall` 提炼。 |
| [m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py) (`L1124–1330, L2251–2263`) & [m1_consolidator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_consolidator.py) 泛化颠倒、锁死旧节点生碎片 | `algo6_m1_evolver.py` + `algo7_refiner.py` | 纯 `train` 离线 6 槽缓存确定性 1-way 采样（严禁 `family` 路径）；先多任务探索（$\ge 2$ 异构成功切片）再综合归纳；两段式 100% 零遗忘回放门禁（含 `E_comp` 反向依赖与全库影响域）；CoW 渐进补充与正交分裂防悬空指针。 |
| 评测基线与离线测试 | `baselines_v7.py` + `eval_runner.py` + `test_v7_unit.py` | 5 套等预算公平基线、6 组独立消融、双口径分离（`pass@1` vs `pass@3 (using env feedback)`）、3 种子 Mean±SD / 95% Bootstrap CI / McNemar p + 18 组离线反向单元测试矩阵。 |

---

## 第五章：V7.0-RC2 落地执行、逐环节验收与严格公平评测路线图

为彻底杜绝“一跑就是几小时、跑完才发现环节偏离”的时间浪费，V7.0 采用**五步逐环节硬门禁推进**：

1. **Step 1（伪代码与双审定稿确认）**：本 V7.0-RC2 规范文档（已完整合入 `@audit-verifier` 3 项合规红线 + `@method-designer` 6 项 9B 工程加固与 8 套扁平 Schema + `@m1m2-engine` 11 模块与 18 组单测清单）获用户确认无任何理解偏离；
2. **Step 2（新建 `unified_core_v7/` 按图施工 + 18 组离线单测全绿 + G0 逐行复审签字）**：
   - 在独立目录 `unified_core_v7/` 严格逐行对照本规范实现 11 个模块与 18 组离线反向单测（`test_v7_unit.py`，覆盖全部红线与前后置不变量）；
   - 全部单测 18/18 PASS 后，提交 `@audit-verifier` 执行完整 **G0 零作弊逐行代码审核**（含 `grep_self_check` 与零环境词/零正则/零泄露复检），0 阻塞签字方准开跑；
3. **Step 3（20 题等效小规模“逐环节显微镜式”验证）**：
   - 先核验 20 道纯训练题与 `dev_tune / dev_loo / clean_test` 严格零重叠，再在 20 题纯训练集上实跑，**每跑完 1 个族立刻核验**：
     * `Algo 1` 输出的六槽与 $S_{\text{mid}}$ 是否与第 3 章推演一致？有无伪阶段或偶然容器污染？
     * `TrajStore` 与 `SkillContract` 是否物理分离且 `exemplars` / `pitfalls` 完整？
     * 泛化 `L1/L2` 是否真正执行了多任务主动探索（$\ge 2$ 异构成功切片）+ 综合多轨迹归纳 + 两段式 100% 回放？
     * 最终超图是否收敛到 ~6 棵正交原子树 + 6 棵工作流树且 `E_comp > 0`、`E_abst > 0`、半交叉重叠率 `= 0.00%`？
     * 方法二在失败题上的 `first_unachieved_stage` 非空精准定位率与 1-shot 救活率是否显著超越等预算 `Reflexion`？
   - **只要任意一环节输出不贴合伪代码预期，立刻回溯修补伪代码与对应模块，绝不带病扩大规模！**
4. **Step 4（扩大规模与严格隔离验证 + 全套消融与公平基线对账）**：
   - 在 6 族平衡纯训练集（30–60 题）演化并完成**出厂 100% 历史并集零缓存真机总检（`forgetting_rate == 0.00%`）**；
   - 在严格隔离的 6 族平衡验证集上完成完整对称评测：主指标严格分列单次零反馈 **`pass@1`（M2 关闭）** 与测试期恢复 **`pass@3 (using env feedback)`**；对称跑齐 5 套等预算强基线（`ReAct`、`Reflexion`、`ReAct + 同一技能库`、`LLM 子目标分解 + BGE`、`BGE + LLM 重排`）与 6 组独立消融（`wo_six_slot_parse`、`wo_multi_traj_synthesis`、`wo_workflow_hierarchy`、`wo_incremental_refine_algo7`、`wo_m2_backward_regress`、`wo_loop_instance_guard / wo_factual_guard`），全部报告 **3 种子 Mean ± SD + 95% Bootstrap CI + 双尾 McNemar p 值 + LLM calls / tokens / wall-clock** 及 2.3 节定量+定性局限性解决对账；
5. **Step 5（S4 冻结协议 → 官方 `clean_test 140` 一次性终考 → S6 独立逐行复算签字 → 扩展 WebShop / ScienceWorld）**：
   - S4 先落盘 `frozen_protocol.json`（锁定代码树 SHA256、Prompt SHA256、技能库 SHA256、模型与超参）经 `@audit-verifier` 验签，再一次性无干预运行官方 `clean_test (140)`，最终由独立审计脱离计分器全量逐条复算并交付三件套！
