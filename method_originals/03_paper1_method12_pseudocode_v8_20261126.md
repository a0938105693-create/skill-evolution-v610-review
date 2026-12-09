# 论文一（纯净方法一 + 方法二）V8.0 完整规范伪代码与智能体端到端纸上推演总纲

> **编写与升级日期**：2026-11-26（**V8.0 正式定稿**：在 V7.0-RC2~RC10 实战闭环与零作弊合规红线之上，严格落实用户最新总纲五大底层升级——① 显式环境作用域 `S0_env_context` + 完整主谓宾定状补强制补全与抽象语法 Few-Shot 示范；② 废除“一步笼统泛化到全部”，升级为**可枚举逐级抽象梯度 + 针对性对抗边界探索智能体（Adversarial Boundary Explorer）**与范围-内容诚实对齐；③ 保留 RC10 零净变化空转开销诊断 `redundant_overhead_actions` 反哺技能库（`P8` 永久 0 改动）+ `Algo 4` 高信噪比精简契约渲染；④ `N=60` 题均衡在线演化流 + `20/40/60` 检查点与 `--resume-from` 续训 + `evolution_live.jsonl` 实时监督指标；⑤ 新增第四章 5 大高风险机制场景智能体视角纸上推演 + V7→V8 核心差异对照表。原版 [论文一_方法一二_严格规范伪代码与20题全链路推演_20261125.md](file:///home/jph/W1/论文一_方法一二_严格规范伪代码与20题全链路推演_20261125.md) 保持一字不动留档对照）  
> **适用范围**：论文一《基于事件语义槽位、双轨可规划泛化与接口逆向回溯的智能体技能自演化》（纯净方法一 + 方法二，严守零环境词硬编码、零作弊、底层 Actor 对全部基线 100% 对称）  
> **核心依据**：
> 1. 原始理论设计稿：[media_1795143404414_c8f6d0d8.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1795143404414_c8f6d0d8.pdf)（新戴维森事件语义学、五元固定槽位 $\langle D_S, I, G, C, J\rangle$、接口状态 $S_{\text{mid}}$、可计量受控泛化 MCG、方法一 5.3.1 与方法二 5.3.2）
> 2. 原始局限性与机理证明稿：[media_1794703890447_f0e3ad89.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1794703890447_f0e3ad89.pdf)（4.3.1 局限性一 4 大表象与 4.3.2 局限性二长程归因死结）
> 3. 用户 2026-11-25 & 2026-11-26 方法论口述终版硬规范（显式环境作用域 `S0` + 完整主谓宾定状补零省略补全、轨迹与契约技能分离、可枚举逐级抽象梯度 + 针对性对抗边界探索智能体、双轨正交泛化全层级保留、范围内渐进补充完善 + 两段式 100% 全量回放、先纸上推演修透漏洞再编码验收）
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
| **警-09** | **【V8.0 新增】缺失显式环境作用域 `S0` + “一步笼统虚标覆盖全部” + 盲抽同质简单探针 + 冗余长契约稀释 9B 注意力**：V7.0 在跨环境时缺少 `S0` 硬隔离；`P4` 易一步盲目宣称 `any_*` 却只抽同质近邻简单探针导致跨子类（如食物 vs 非食物器皿）漏测或被去重误杀；长契约套话稀释小模型注意力诱发零净变化空转确认步。 | 事件语义必须显式补全 `S0` 环境上下文与完整主谓宾定状补（含多重定语/状语）；泛化必须遵循**可枚举逐级抽象梯度 + 针对性对抗边界探索**（仅经实证全通的子类写入已验证域，实质异流程走正交分裂，未测/失败诚实排除）；技能契约渲染必须精简高信噪比。 | **新增 `slot0_env_context` 与 `Algo 2 Gate 0` 跨域硬隔离；`P4` 强制枚举子类清单与对抗风险假设 + `AdversarialBoundaryExplorer` 专门点名挑战跨子类高风险边界；保留 RC10 `redundant_overhead_actions` 诊断反哺（`P8` 永久 0 改动）并强约束 `Algo 4` 契约渲染精简化。** |

---

## 第二章：方法一 + 方法二 端到端严格规范伪代码（V8.0 规格书）

### 2.1 形式化数据结构与严格 Schema 契约

在进入算法流程前，首先严格分离**原始轨迹（Trajectory）**与**标准契约技能（Skill）**，并以**显式环境作用域 `S0` + 完整主谓宾定状补六大语法槽位（零省略）**作为全系统唯一统一、跨域隔离的范围坐标系。

```text
================================================================================
SCHEMA 1: SlotValue（单个事件语义槽位的标准化取值与可枚举逐级抽象梯度刻画）
================================================================================
SlotValue := {
    raw_phrase              : str,          // 原句中对应词组（缺失则为空串 ""）
    canonical_value         : str,          // 标准化值；若原句省略必须显式补全为:
                                            //   - "agent" (施事主语默认)
                                            //   - "default_in_env" (修饰/方式/属性/环境前提默认)
                                            //   - "runtime_discovered" (仅初态搜索源等运行期未知位置)
    domain_type             : Enum("concrete", "domain_set", "default_in_env", "runtime_discovered"),
    domain_desc             : str,          // 若 domain_type="domain_set"，精准描述已验证覆盖域（绝不空口虚标“全部”！）
    verified_subcategories  : Set[str],     // [V8.0] 已通过针对性对抗探索 + 两段式 100% 回放认证的子类清单
    unverified_subcategories: Set[str],     // [V8.0] 已枚举但尚未测通/超出预算的待验子类清单（诚实留白，绝不虚标！）
    exclusions              : Set[str],     // 经实测校准排除的域外子类/实体/约束（绝对优先于 verified_instances！）
    verified_instances      : Set[str],     // 已通过 100% 实测回放验证的具体取值集合（绝不虚标！）
    is_task_arg             : bool          // True 当且仅当该槽位值显式来自任务指令并可作为函数形参
}

================================================================================
SCHEMA 2: EventSemanticFrame（S0 环境作用域 + 完整主谓宾定状补零省略补全帧）
================================================================================
EventSemanticFrame := {
    // ---- 第 0 维：显式环境上下文作用域（V8.0 新增，防跨环境/跨库误触发！） ----
    slot0_env_context       : {
        env_domain          : SlotValue,    // 由 env_adapter.env_domain_name 参数化注入（核心代码 0 硬编码！）
        default_precond_note: str           // 环境默认运行前提摘要（由官方 env_rules 概括，无则 "default_in_env"）
    },
    // ---- 六大语法槽位（支持多重定语/多重状语，省略项必须显式补全，零 null！） ----
    slot1_subject_with_attr : {
        subj_attrs          : List[SlotValue], // 1a. 主语多重定语（默认 ["default_in_env"]）
        subject             : SlotValue        // 1b. 施事主语 Agent(e, u)（省略则显式补全 "agent"）
    },
    slot2_adverbials        : List[SlotValue], // 2. 多重状语/副词 Advmod(e)（时间/方式/条件/默认环境前提，默认 ["default_in_env"]）
    slot3_predicate         : SlotValue,       // 3. 核心事件谓词 ActionType(e)（仅据 env_rules 与 H_lib 动态活跃谓词表，0 硬编码）
    slot4_object_modifier   : {
        obj_attrs           : List[SlotValue], // 4a. 宾语多重定语/修饰语（如状态/材质/属性修饰，默认 ["default_in_env"]）
        obj_attr_pred       : SlotValue,       // 4b. 核心目标状态表语/主属性（向后兼容快速检索键，由 obj_attrs 主修饰导出）
        quantifier          : Enum("exists_1", "exists_k", "forall"), // 4c. 量词 Q
        quant_count         : Optional[int]    // 若 exists_k 则记录具体个数 k（如 2），否则 null
    },
    slot5_object            : SlotValue,       // 5. 核心受事宾语 Patient(e, x)（去编号策略下沉 EnvAdapter）
    slot6_complement        : {
        instrument_or_tool    : SlotValue,     // 6a. 手段/装置/工具补语 Instrument(e, tool)（未显式出现填 "default_in_env"）
        target_or_destination : SlotValue,     // 6b. 目的地/目标容器/产出目标 Dest(e, dest)（与 6a 严格正交分离）
        result_predicative    : SlotValue,     // 6c. 结果补语/表语 Predicative(e, res)（如终态属性或目标状态描述，默认 "default_in_env"）
        extra_constraint      : SlotValue      // 6d. 附加硬约束 Constraint(e)（禁止项/保序项，默认 "default_in_env"）
    },
    // ---- 确定性映射的五元固定结构槽位 <D_S, I, G, O, C, J>（由 Python 根据 S0 + 六槽确定性编译，绝不让 9B 重复吐出！） ----
    five_tuple : {
        D_S : str,   // 环境域 S0 + 实体与状态域（由 slot0 + slot5 + slot6 导出）
        I   : str,   // 前置初始状态条件（t=0，含默认环境前提 + 上阶段接口 S_mid）
        G   : str,   // 核心功能目标意图（由 slot3 + slot4 + slot5 + slot6 导出）
        O   : str,   // 后置结果状态 / 接口状态见证 S_mid（严格可由公开观测验证）
        C   : str,   // 过程与硬约束（含 slot2_adverbials + extra_constraint + exclusions）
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

    // 6. 实测验证与覆盖计量元数据（MCG 逐级枚举 + 对抗边界探索 100% 对齐证据）
    verified_task_ids  : Set[str],     // 全量回归测试集（所有该技能声称覆盖且已通过 100% 独立回放的任务）
    mcg_audit          : {
        expanded_slot             : Optional[str], // 相对下层放开的语法槽位名
        abstraction_gradient_stage: Enum("L0_concrete", "L1_enumerated_subcats", "L2_cross_subcat_or_multislot"),
        verified_subcategories    : List[str],     // [V8.0] 经针对性对抗探针 + 两段式回放认证的子类清单
        unverified_subcategories  : List[str],     // [V8.0] 尚未测通或预算未覆盖的待验子类（诚实留白）
        adversarial_risk_hyps     : List[str],     // [V8.0] P4 提出的高风险边界/跨子类流程差异假设
        adv_probes_selected       : int,           // [V8.0] 对抗边界探索智能体挑出的针对性探针数
        pos_probes_pass           : int,
        neg_probes_rej            : int,
        alignment_rate            : float          // 必须严格 == 1.0 才允许入库/升级！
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

#### 算法 1：`EventSemanticParseAndDecompose`（`S0` 环境作用域注入 + 完整主谓宾定状补强制补全 + 接口守恒预检）

```text
ALGORITHM 1: EventSemanticParseAndDecompose
INPUT:
  - task_text      : str             // 自然语言任务描述（纯公开输入）
  - env_rules      : str             // 环境公开官方语法规则（公平对称，无领域策略泄露）
  - init_obs       : str             // t=0 公开初始观测（仅用于确认初始状态 I_0，禁止偷看隐藏物）
  - env_domain_name: str             // [V8.0] 由 env_adapter.env_domain_name 参数化注入的通用环境域标识（核心代码 0 硬编码！）
OUTPUT:
  - ParsedTaskPlan := {
      task_frame      : EventSemanticFrame,       // 整体任务 S0 + 六槽语义帧
      outer_control   : {type: "sequential"|"loop_quantifier", count: int, distinct_instance_guard: bool},
      subtasks        : List[EventSemanticFrame], // 有序原子子任务流 [z_1, ..., z_M]，长度 1 <= M <= 5
      s_mid_chain     : List[str],                // 步间接口状态见证链 [S_mid_1, ..., S_mid_M]
      conservation_ok : bool                      // 公式 5.5 阶段边界连接不变量检验结果
    }
PRECONDITION:
  - task_text 非空；env_domain_name 非空且来自 env_adapter；env_rules 仅含官方合法动作格式说明。
POSTCONDITION (刚性不变量，不满足不得返回):
  0. [S0 环境作用域必具] task_frame 与每个 z_m 的 `slot0_env_context.env_domain` 严格等于 `env_domain_name`；
  1. [主谓宾定状补零省略] task_frame 及每个 z_m 的 S0 + 6 大语法槽位（含多重定语 `subj_attrs / obj_attrs`、多重状语 `slot2_adverbials`、补语 `instrument / destination / result_predicative / extra_constraint`）均无 null/空值（省略项显式补全为 `"agent"` / `"default_in_env"` / `"runtime_discovered"`）；
  2. [无伪阶段] 每个 z_m 的 slot3_predicate 必须引起可观测状态净变化（O_m != I_m），严禁出现纯只读观察伪阶段；
  3. [无偶然容器污染] 任何未在 task_text 中显式要求的前置源位置必须标为 domain_type="runtime_discovered" 且 is_task_arg=False；
  4. [量词折叠律 C] 若 task_text 含定数量词 Q=exists_k (k>=2)，则 outer_control.type="loop_quantifier", count=k, distinct_instance_guard=True，而 subtasks 仅描述单实例的原子流程！
  5. [接口守恒公理 5.5] I_1 <= init_obs AND ∀m<M: (O_m == s_mid_chain[m] |= I_{m+1}) AND (O_M |= task_frame.G)。

PROCEDURE:
  1. [完整主谓宾定状补提取与量词识别（9B 扁平输出 + 领域无关抽象语法 Few-Shot 示范 + 动态活跃谓词表引导，0 硬编码！）]
     调用同构 LLM(P1: EVENT_PARSE, 4 顶层键, max_tokens=650)，提示词内置领域无关的抽象语法拆解示范（提醒模型先拎出“环境 S0 + 主语及其多重定语 + 多重状语/默认前提 + 谓词 + 宾语多重定语/量词 + 核心宾语 + 工具/目的地/表语/约束补语”再拆子任务），输入仅含 `env_domain_name`、`task_text`、`env_rules`、`init_obs` 及当前库动态活跃谓词表 `ActivePredicates(H_lib)`：
     a) 提取极简扁平 `raw_task_slots`（含 `subj_attrs / subj / advs / pred / obj_attrs / obj / tool / dest / res_pred / constr`）与 `outer_loop (mode, count)`；
     b) 依据三条数学拆解律规划有序原子子任务列表 `raw_events`：
        - 拆解律 A（时序偏序切分）：凡存在先后连接词，按结果状态 `S_mid` 纵向切分；
        - 拆解律 B（状态跃迁桥接，含前置获取跃迁）：① 若 `init_obs` 表明主体在 $t=0$ 尚未获取/持有目标实体，而后续操作以获取/持有该实体为前提，必先拆出独立前置获取阶段；② 若任务要求宾语具备特定属性/状态修饰语或经历中间状态变化，按每次正交净状态跃迁切分；
        - 拆解律 C（量词循环折叠）：若 `Q = exists_k (k >= 2)`，将重复控制流提至 `outer_control`（开启 `distinct_instance_guard=True`），内部原子事件流仅保留单实例操作。
  2. [Python 确定性编译完整 S0 + 六槽 `EventSemanticFrame` 与五元槽位（防 9B 嵌套截断！）]
     subtasks <- []
     FOR each raw e_m in raw_events:
       - 由 Python 确定性注入 `slot0_env_context = (env_domain_name, default_env_precond_from_rules)` 并补全 6 大语法槽位（多重定语/状语为空则补 `["default_in_env"]`、缺施事补 `"agent"`、缺工具/表语/约束补 `"default_in_env"`）：
         * **显式不丢槽 + 零先验臆造双铁律**：`instrument_or_tool`、`target_or_destination` 与 `result_predicative` 严格正交分离；凡 `task_text` 原文明确出现的目的地/工具/结果表语必须如实填入并上卷补全至 `task_frame`；原文未出现者诚实填 `"default_in_env"` 或 `"runtime_discovered"`；
         * 实体实例编号规范化下沉至 `EnvAdapter.normalize_entity_token(tok)` 声明策略；
       - 由 S0 + 六槽确定性装配 `five_tuple = <D_S, I_m, G_m, O_m, C_m, J_m>` 与 `polarity_tag`；
       - 校验 `O_m != I_m`（纯只读观察步合并丢弃，严禁建伪阶段）；
       - subtasks.append(frame_m)
  3. [接口状态守恒静态预检（免环境执行，最多修补 2 轮）]
     FOR round = 1 to 2:
       ok, defect_msg <- VerifyInterfaceConservation(init_obs, task_frame, subtasks, outer_control)
       IF ok: BREAK
       subtasks <- LLM_RepairPlanInterfaces(task_text, subtasks, defect_msg)
     ASSERT ok == True (否则抛 ParseConservationError 告警，绝不静默放行残缺计划)
  4. RETURN ParsedTaskPlan(task_frame, outer_control, subtasks, [z.five_tuple.O for z in subtasks], ok)
```

---

#### 算法 2：`SlotWiseScopeCompare`（纯净方法一：`S0` 跨域硬隔离 + 六大事件语义槽位逐槽精确集合比较引擎）

> **设计目的**：彻底替代自由文本余弦/模糊比较，先经 **`Gate 0` 环境域硬隔离**彻底阻断跨环境误触发，再让**技能库入库前的全局关联约束**、**逐级子类枚举包含验证**与**执行期的低层优先逐层匹配**全部建立在精确、对称、可解释的逐槽集合代数之上。

```text
ALGORITHM 2: SlotWiseScopeCompare
INPUT:
  - scope_A : EventSemanticFrame   // 查询子任务（或待入库候选技能）的 S0 + 六槽语义范围
  - scope_B : EventSemanticFrame   // 库中已有技能的 S0 + 六槽语义范围
OUTPUT:
  - ScopeRelationResult := {
      relation        : Enum("EXACT_MATCH", "A_CONTAINED_IN_B", "B_CONTAINED_IN_A",
                             "HALF_OVERLAP_SPLIT", "DISJOINT", "CONFLICT"),
      slot_diffs      : Dict[slot_name, Enum("EQ", "A_SUB_B", "B_SUB_A", "DISJOINT", "CONFLICT")],
      single_gap_slot : Optional[str],  // 若仅 1 个语法槽位 DISJOINT 且其余全兼容，返回该槽位名（提示可规划泛化或域拓宽！）
      domain_tightness: int,            // scope_B 处于 domain_set 的槽位数（越小越具体，同层检索排序依据）
      evidence        : str
    }
PRECONDITION:
  - scope_A, scope_B 均已通过 Schema 2 的 S0 + 六槽全补全校验。
POSTCONDITION:
  - 严格满足跨环境零串台：Norm(A.slot0.env_domain) != Norm(B.slot0.env_domain) ==> DISJOINT；
  - 严格满足反对称性：Compare(A, B) == A_CONTAINED_IN_B  <==>  Compare(B, A) == B_CONTAINED_IN_A；
  - 极性相反或命中 exclusions 必返回 CONFLICT（零同域反义错检！）。

PROCEDURE:
  0. [Gate 0 (V8.0 新增): 环境作用域 S0_env_context 硬隔离门控（O(1) 零 LLM 一票否决跨环境误触发！）]
     IF Norm(scope_A.slot0_env_context.env_domain.canonical_value) != Norm(scope_B.slot0_env_context.env_domain.canonical_value):
       RETURN {relation: "DISJOINT", slot_diffs: {"slot0_env_context": "DISJOINT"},
               single_gap_slot: None, domain_tightness: 99, evidence: "env_context_mismatch"}

  1. [Gate 1: 核心谓词极性与操作族门控（字符串等价短路 + 持久化 3 态语义缓存，防 9B 同义漂移！）]
     IF Norm(scope_A.polarity_tag) != Norm(scope_B.polarity_tag):
       pred_rel <- CachedPredicateRelation(scope_A.polarity_tag, scope_B.polarity_tag)
       IF pred_rel == "OPPOSITE_CONFLICT":
         RETURN {relation: "CONFLICT", evidence: "opposite predicate polarity"}
       IF pred_rel == "UNRELATED":
         IF IsSequentialHalfOverlap(scope_A.five_tuple, scope_B.five_tuple):
           RETURN {relation: "HALF_OVERLAP_SPLIT", ...}
         RETURN {relation: "DISJOINT", evidence: "unrelated core operator"}

  2. [Gate 2: 硬约束与显式排斥域一票否决（exclusions 严格优先于 verified_instances 与 verified_subcategories！）]
     IF ViolatesExclusions(scope_A, scope_B.exclusions) OR HardConstraintContradict(scope_A.C, scope_B.C):
       RETURN {relation: "CONFLICT", evidence: "hard constraint or exclusion violation"}

  3. [Gate 3: 逐槽集合比较（对 6 大槽位的关键子项分别执行 SlotSubsetCheck）]
     KEYS = [slot1.subject, slot2.adverbials, slot3.predicate,
             slot4.obj_attr_pred, slot4.quantifier,
             slot5.object, slot6.instrument_or_tool, slot6.target_or_destination,
             slot6.result_predicative, slot6.extra_constraint]
     slot_diffs <- {}
     FOR k in KEYS:
       vA, vB <- GetSlot(scope_A, k), GetSlot(scope_B, k)
       // 规则 (a) 严守边界：仅当“二者均非显式任务形参 (not is_task_arg) 且至少一方为 runtime_discovered”时豁免；
       IF (not vA.is_task_arg) AND (not vB.is_task_arg) AND ("runtime_discovered" IN (vA.domain_type, vB.domain_type)):
         slot_diffs[k] = "EQ"; CONTINUE
       // 规则 (b): 两者均为 concrete 或 default_in_env -> 标准化集合/字符串等价即 EQ，否则 DISJOINT
       IF vA.domain_type != "domain_set" AND vB.domain_type != "domain_set":
         slot_diffs[k] = "EQ" IF NormSlotComparable(vA) == NormSlotComparable(vB) ELSE "DISJOINT"
       // 规则 (c): B 为泛化域 domain_set，A 为 concrete -> V8.0 四级诚实成员判定：
       //   ① in B.exclusions OR in B.unverified_subcategories -> False（排斥域与未验子类绝不放行！）
       //   ② in B.verified_instances -> True（O(1) 零 LLM 命中）
       //   ③ 持久化缓存 memb_cache[(Norm(val), Norm(desc), Hash(verified_subcats), Hash(excl))] -> 返回缓存
       //   ④ 轻量 3 键 LLM P2 判定（严格对照 verified_subcategories + domain_desc，禁止把明显超出已验子类的实体乱判为 True）并落盘缓存
       ELSE IF vA.domain_type != "domain_set" AND vB.domain_type == "domain_set":
         in_dom <- CachedMembershipCheck(vA.canonical_value, vB.domain_desc, vB.verified_subcategories, vB.exclusions, vB.verified_instances)
         slot_diffs[k] = "A_SUB_B" IF in_dom ELSE "DISJOINT"
       // 规则 (d): A 为泛化域，B 为 concrete -> 对称反推
       ELSE IF vA.domain_type == "domain_set" AND vB.domain_type != "domain_set":
         in_dom <- CachedMembershipCheck(vB.canonical_value, vA.domain_desc, vA.verified_subcategories, vA.exclusions, vA.verified_instances)
         slot_diffs[k] = "B_SUB_A" IF in_dom ELSE "DISJOINT"
       // 规则 (e): 两者均为泛化域 -> 按字典序规范入参后执行双向反例判定，数学保证严格反对称！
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

#### 算法 3：`BottomUpHierarchicalRetrieveAndBind`（纯净 M1 检索：先精确低层 → 再逐层向上泛化 + 事前子函数缺口规划 `pre_exec_skill_plan`）

```text
ALGORITHM 3: BottomUpHierarchicalRetrieveAndBind
INPUT:
  - plan  : ParsedTaskPlan      // 算法 1 输出的分段事件语义计划（每小段均已补全 S0 + 主谓宾定状补）
  - H_lib : SkillHypergraph     // 当前演化出的超图技能库（可为空）
OUTPUT:
  - BoundExecutionPlan := {
      matched_wf_id      : Optional[str],        // 若命中复合流程技能则记录 ID
      wf_arg_bindings    : Dict[str, str],       // 绑定到当前任务的显式实参
      pre_exec_skill_plan: {                     // [V8.0 新增] 显式事前子函数覆盖与缺口规划（执行前即落盘可审计！）
          covered_stages : List[{stage_idx: int, skill_id: str, match_status: str}],
          gap_stages     : List[{stage_idx: int, gap_type: "GAP_EXPANDABLE"|"GAP_NEW", expand_hint: Optional[dict]}],
          reuse_ratio    : float                 // len(covered_stages) / max(1, len(stage_bindings))
      },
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
  2. [零越权绑定] 任何返回 bound_skill 必满足 SlotWiseScopeCompare(subtask, bound_skill.scope) ∈ {EXACT_MATCH, A_CONTAINED_IN_B}（含 Gate 0 S0 环境硬隔离）；
  3. [跨任务部分复用 + 事前缺口显式化] 即使整任务未命中任何 Workflow，只要中间任一子段命中已有原子子函数即刻复用，并由 `pre_exec_skill_plan` 明确标出哪几段已覆盖、哪几段需本轮探索沉淀为新原子子函数！

PROCEDURE:
  // ---- Phase 1: 尝试整任务匹配复合工作流 V_wf（严格按抽象层级 L=0 -> 1 -> 2 从低到高 + 骨架与联合六槽作用域校验！）----
  matched_wf <- None; wf_args <- {}
  FOR level in sorted(distinct_levels(H_lib.V_wf)):   // 0, 1, 2...
    cands <- []
    FOR wf in H_lib.V_wf.values() where wf.abstraction_level == level:
      IF wf.outer_control != plan.outer_control: CONTINUE
      cmp <- SlotWiseScopeCompare(plan.task_frame, wf.scope) // 经 Gate 0 S0 + 联合六槽作用域严格判定！
      IF cmp.relation IN ("EXACT_MATCH", "A_CONTAINED_IN_B"):
        args_ok, actual_args <- BindFormalParams(plan.task_frame, wf.io_interface.formal_params)
        IF args_ok:
          cands.append((cmp.domain_tightness, -len(wf.verified_task_ids), wf, actual_args))
    IF cands 非空:
      matched_wf, wf_args <- min(cands)[2], min(cands)[3]
      BREAK // 低层命中立即停止向上搜索！

  // ---- Phase 2: 逐段展开每个子任务，按“具体优先”绑定最优原子子技能并构建 `pre_exec_skill_plan` ----
  // 说明：即使命中了 L2 泛化工作流，展开具体参数后，若库中恰好有针对当前具体实体的 L0 精确子技能，依然优先选用 L0！
  stage_bindings <- []; covered <- []; gaps <- []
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
    st_status <- best_status if best_skill else ("GAP_EXPANDABLE" if expand_hint else "GAP_NEW")
    stage_bindings.append({
      stage_idx: idx, subtask_frame: z_m, bound_skill: best_skill,
      match_status: st_status, expand_hint: None if best_skill else expand_hint
    })
    IF best_skill is not None:
      covered.append({stage_idx: idx, skill_id: best_skill.skill_id, match_status: st_status})
    ELSE:
      gaps.append({stage_idx: idx, gap_type: st_status, expand_hint: expand_hint})

  pre_plan <- {covered_stages: covered, gap_stages: gaps, reuse_ratio: len(covered) / max(1, len(stage_bindings))}
  RETURN BoundExecutionPlan(matched_wf.skill_id if matched_wf else None, wf_args, pre_plan, stage_bindings)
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
  2. [基线 100% 公平对称铁律（红线 1）] 底层 `P8_ACTOR_STEP_SYSTEM` 永久 0 改动（Ours 与全部基线一字不差共享）；任何不依赖绑定技能的通用轨迹状态摘要（`SummarizePublicActionHistory`：仅输出重复 `(action, obs)` 环、无观测变化的无效动作等纯语法无关统计）必须在全基线与 Ours 上对称开启或同时关闭；
  3. [零环境句式正则禁令] 严禁编写任何匹配特定环境观测模板的正则；`completed_instance_ids` 仅在绑定 `loop_quantifier` 工作流时生效，按当前任务 `slot5.object` 动态词元匹配公开实体实例 token，并设独立消融；
  4. [V8.0 高信噪比精简契约渲染规范] `RenderSkillContractBlock` 必须严格执行去重去套话硬限额（`procedure <= 5` 条、每条 $\le 18$ 词；`case_guards <= 3` 条；`pitfalls <= 3` 条且按语义词元 Jaccard $\ge 0.65$ 去重；L1/L2 `exemplars` 仅呈现剥离实例数字编号的决胜末尾 $\le 4$ 步；整个注入块硬控 $\le 320$ tokens），严防冗长套话稀释 9B 小模型注意力引发搜索冗余确认步！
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

  // ---- Step 3: 对故障大段 Φ_{k*} 分类执行“递归物理切片细分”或“纯公开覆盖差集与零净变化空转开销审计（零环境词！）” ----
  span_star <- failed_traj.stage_spans[bad_span_idx]
  fault_slice <- SliceTraj(failed_traj, span_star.t_start, span_star.t_end)
  // 100% 纯公开数据确定性统计（零环境词正则、零动词白名单！仅基于公开 admissible_actions 与状态差分）：
  //   unexecuted_admissible      = seen_admissible_across_trials \ executed_actions_across_trials（按剥离编号动作模板跨桶 Round-Robin）
  //   repeated_cycles            = 重复 (action, obs) 环次数
  //   redundant_overhead_actions = [V8.0/RC10] 纯 MDP 状态差分三类零净变化空转步清单：
  //       (i)   对刚交互同实体紧接执行零动作集变化且无新实体发现的只读检查；
  //       (ii)  对刚变更状态同实体无中间操作立刻执行逆操作复原原状；
  //       (iii) 重复执行零状态变化自检查询且观测完全一致。
  //   -> 该诊断事实既指导 M2 立即消除空转步救活，又通过 DistillGeneralPitfall 自然沉淀入技能库 pitfalls（P8 永久 0 改动！）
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
  // PHASE C: [V8.0 升级] 轨道 ① —— 可枚举逐级抽象梯度 + 针对性对抗边界探索智能体 (L0 -> L1 -> L2，全层级保留！)
  // 铁律：严禁“一步笼统泛化到全部”！必须枚举子类清单 + 对抗假设 -> 专职对抗智能体点名挑战高风险跨子类探针 -> 范围与内容诚实对齐！
  // =========================================================================
  FOR base_id in newly_created_l0_ids:
    cur_node <- H_lib.V_atom[base_id]
    WHILE cur_node.abstraction_level < budget.max_abst_level:
      // 1. [C-1: P4 可枚举逐级范围规划器 + 真正包含校验与窄域 CoW 拓宽]
      plan_slot <- PickNextConcreteTaskArgSlot(cur_node.scope)  // 按 MCG 1-way：每次精准放开 1 个 concrete 显式槽，其余槽严格冻结！
      IF plan_slot is None: BREAK
      // P4 输出梯度阶段 + 候选可枚举子类清单 enumerated_subcategories + 易翻车对抗风险假设 adversarial_risk_hypotheses
      range_plan <- PlanEnumeratedSlotGradient(cur_node.scope, plan_slot, env_rules)
      // [RC10/V8.0 真正包含去重] 仅当已有同骨架高层技能 sk 真正包含 cur_node.scope（EXACT_MATCH/A_CONTAINED_IN_B 且非 exclusions）才跳过；
      // 若存在同骨架但范围过窄不包含 cur_node 的兄弟高层节点 narrow_peer -> 转入 CoW 域拓宽合并闭环（全通则原子升级，零半交叉）！
      equiv_status, peer_sk <- CheckEquivalentOrNarrowPeer(cur_node.scope, plan_slot, range_plan.domain_desc, H_lib.V_atom)
      IF equiv_status == "TRULY_CONTAINED_SKIP": BREAK
      broaden_peer <- peer_sk IF equiv_status == "NARROW_PEER_BROADEN" ELSE None

      // 2. [C-2: V8.0 核心新增 —— 预算受控的“针对性对抗边界探索智能体” (AdversarialBoundaryExplorer)]
      //    从纯 train 离线 6 槽池中先确定性过滤出所有严格遵守冻结槽位的未测异构候选池（按 plan_slot 取值去重）
      raw_cand_pool <- DeterministicFilterControlledCandidates(
          TrainPool,
          env_domain    = cur_node.scope.slot0_env_context.env_domain,
          fixed_slots   = AllOtherSlots(cur_node.scope, except=plan_slot),
          varied_slot   = plan_slot,
          exclude_vals  = cur_node.scope[plan_slot].verified_instances ∪ cur_node.scope[plan_slot].exclusions
      )
      IF len(raw_cand_pool) == 0: BREAK // 无可实测异构样本则诚实停留当前层级，绝不虚标范围！

      // 调用专职轻量对抗采样智能体 P4b（4 顶层键，零测试集词）：
      // 专门优先挑选“跨子类异构、语义距离远、最可能暴露流程差异或翻车”的对抗探针（替代盲抽同质简单样本！）
      pos_probe_tasks <- AdversarialBoundaryExplorer.SelectTargetedProbes(
          cand_pool            = raw_cand_pool,
          base_node            = cur_node,
          plan_slot            = plan_slot,
          enumerated_subcats   = range_plan.enumerated_subcategories,
          adversarial_hyps     = range_plan.adversarial_risk_hypotheses,
          k                    = budget.pos_probes
      )
      neg_probe_tasks <- SampleNearMissNegativeProbes(
          TrainPool,
          base_scope    = cur_node.scope,
          violated_slot = PickFrozenSlotOrOppositePolarity(cur_node.scope, except=plan_slot),
          k             = budget.neg_probes
      )

      // 3. [C-3: 沙盒假设检验实机对抗探索 + M2 救活 + 零净变化空转开销回收]
      exploration_win_trajs <- [GetOriginTraj(cur_node)] + ([GetOriginTrajs(broaden_peer)] IF broaden_peer ELSE [])
      exploration_fail_pitfalls <- list(cur_node.pitfalls)
      verified_vals <- set(cur_node.scope[plan_slot].verified_instances)
      verified_subcats <- set([range_plan.seed_subcategory])
      failed_out_of_scope_vals <- set(); divergent_proc_trajs <- []

      FOR pt in pos_probe_tasks:
        pt_traj, pt_pitfalls, pt_fail_stage <- ExploreProbeTaskWithM2Recovery(pt, H_probe_draft(cur_node), H_lib, budget.max_m2_retries)
        H_lib.TrajStore.save(pt_traj)
        IF pt_traj.won:
          sl <- ExtractCompressedStageSlice(pt_traj, cur_node.scope, max_steps=10)
          exploration_win_trajs.append(sl)
          verified_vals.add(ExtractSlotConcreteValue(pt, plan_slot))
          verified_subcats.add(pt.assigned_subcategory)
          exploration_fail_pitfalls.extend(pt_pitfalls)   // 含 M2 捕获的 redundant_overhead_actions 防坑要点！
        ELSE:
          // [局部归因防护] 仅当 pt 死在 cur_node 对应阶段且前置满足时才纳入 exclusions；他段超时标 inconclusive_other_stage！
          IF IsFailureLocatedInTargetStage(pt_fail_stage, cur_node.scope):
            failed_out_of_scope_vals.add(ExtractSlotConcreteValue(pt, plan_slot))

      IF len(exploration_win_trajs) < 2: BREAK // 严格要求 >=2 条异构成功轨迹才能归纳泛化技能！

      // 4. [C-4: 综合多条压缩阶段切片归纳候选 L_{k+1}，仅将实证通过的子类写入 verified_subcategories / domain_desc！]
      unverified_subcats <- set(range_plan.enumerated_subcategories) \ verified_subcats \ failed_out_of_scope_vals
      cand_gen <- SynthesizeSkillFromMultiTrajectories(
          base_node               = cur_node,
          relaxed_slot            = plan_slot,
          verified_subcategories  = verified_subcats,        // 强约束：domain_desc 仅覆盖已验证子类，严禁虚标全部！
          unverified_subcategories= unverified_subcats,
          exclusions              = range_plan.planned_exclusions ∪ failed_out_of_scope_vals,
          win_stage_slices        = exploration_win_trajs,
          fail_pitfalls           = exploration_fail_pitfalls,
          verified_instances      = verified_vals
      )
      ASSERT NoStaleConcreteLeak(cand_gen, old_val=cur_node.scope[plan_slot].canonical_value)

      // 5. [C-5: 三态严格对齐分流 —— 负边界 0 误绑 + 两段式回放 A/B + 本质异流程走 Algo 7 正交分裂]
      neg_false_binds <- CheckNegativeProbesNotMatched(cand_gen, neg_probe_tasks)
      IF neg_false_binds 非空:
        cand_gen <- TightenScopeExclusions(cand_gen, neg_false_binds)
        ASSERT CheckNegativeProbesNotMatched(cand_gen, neg_probe_tasks) == ∅

      own_replay_ids <- cur_node.verified_task_ids ∪ (broaden_peer.verified_task_ids IF broaden_peer ELSE ∅) ∪ {t.task_id for t in exploration_win_trajs}
      H_stage <- StageCandidateOrReplacePeer(H_lib, cand_gen, replace_peer=broaden_peer)
      // 门禁 (A)：临时屏蔽底层 cur_node，强制由新 cand_gen 本体独立零提示通关 own_replay_ids（Alignment == 1.0）
      ok_iso, failed_iso <- FullZeroHintReplayGate(cand_gen, own_replay_ids, MaskOut(H_stage, cur_node.skill_id))
      // 门禁 (B)：完整未屏蔽全库静态路由扫描，验证 E_comp 反向依赖与全部受影响历史任务 100% 零遗忘
      interfered_ids <- ComputeRouteInterferedHistoryIds(H_lib, H_stage)
      ok_glob, failed_glob <- FullZeroHintReplayGate(cand_gen, interfered_ids, H_stage) IF ok_iso ELSE (False, failed_iso)
      replay_ok, failed_r <- (ok_iso AND ok_glob), (failed_iso ∪ failed_glob)

      // 若两类子类在同一规程下冲突（暴露本质不同流程）-> 走 Algo 7 正交分裂（half_overlap == 0.00%！）
      IF not replay_ok:
        cand_gen, replay_ok, split_pair <- Algo7_RefineOrOrthogonalSplit(cand_gen, failed_r, own_replay_ids ∪ interfered_ids, H_lib)
        IF split_pair is not None:
          CommitOrthogonalSplitAndSyncCallees(H_lib, cur_node, split_pair[0], split_pair[1], plan_slot)
          BREAK // 正交分裂各司其职，严禁强合！
      // [实证正例保留与诚实收缩公理] 仅未过新探针出局、母集 100% 零退化且余 >=2 异构正例 -> 诚实剔除未通子类/值并重验门禁 A+B
      IF (not replay_ok) AND (failed_iso ∩ (cur_node.verified_task_ids ∪ (broaden_peer.verified_task_ids IF broaden_peer ELSE ∅)) == ∅):
        retained_ids <- own_replay_ids \ failed_iso
        IF len(retained_ids) >= max(2, len(cur_node.verified_task_ids) + 1):
          cand_gen <- PruneUnverifiedProbeSubcatsAndExclusions(cand_gen, failed_iso, plan_slot)
          replay_ok <- ReverifyTwoStageGateOnRetained(cand_gen, retained_ids, H_lib, replace_peer=broaden_peer)
          IF replay_ok: own_replay_ids <- retained_ids
      IF not replay_ok:
        BREAK // 达不到 100% 对齐与 0% 遗忘则诚实停级，绝不放行虚标技能！

      // 6. [C-6: 原子提交 L_{k+1}（若为窄域拓宽则原子替换 narrow_peer 并同步刷新工作流 callee）+ 永久保留底层 L_k + 建立 E_abst]
      cand_gen.verified_task_ids <- own_replay_ids
      cand_gen.mcg_audit.alignment_rate <- 1.0
      IF broaden_peer is not None:
        H_lib.replace_narrow_peer_with_broadened(broaden_peer.skill_id, cand_gen, cur_node.skill_id, plan_slot)
      ELSE:
        H_lib.V_atom[cand_gen.skill_id] <- cand_gen
        H_lib.E_abst.add((cur_node.skill_id, cand_gen.skill_id, plan_slot))
      cur_node <- cand_gen  // 继续向上推进下一梯度（L1 已枚举子类 -> L2 跨子类/多槽泛化）

  // =========================================================================
  // PHASE D: [V8.0 升级] 轨道 ② —— 类 PyTorch 流程组合泛化 + 可计算粒度与全局关联约束对比 (Workflow L0 -> L1 -> L2)
  // =========================================================================
  IF (len(used_atomic_ids) >= 2 OR plan.outer_control.type == "loop_quantifier") AND (bound_plan.matched_wf_id is None):
    // [V8.0 流程粒度严格可计算] 每个工作流明确声明：
    //   1) 调用图骨架 skeleton_sig = (outer_control, Tuple[callee.polarity_tag, ...])
    //   2) 联合事件语义作用域 wf_joint_scope：每个形参槽域受制于所有绑定该形参的底层子函数对应槽域之交集
    //      Dom_wf(p) ⊆ ⋂_{(c, s) ∈ Bind(p)} Dom_c(s)（绝不允许工作流虚标超出底层已验子函数域！）
    cand_skeleton <- BuildWorkflowSkeletonSig(plan.outer_control, used_atomic_ids, H_lib)
    // 与 H_lib.V_wf 全部已有工作流执行严格的“骨架 + 联合六槽作用域 (Algo 2)”全局关联约束对比：
    //   - EXACT_MATCH / A_CONTAINED_IN_B -> 零冗余复用，禁止重复建工作流；
    //   - NARROW_PEER_BROADEN (同骨架但旧高层工作流未真包含当前任务) -> 触发 CoW 联合拓宽与两段式回放替换；
    //   - HALF_OVERLAP_SPLIT (异骨架首尾半交叉) -> 严禁入库产生半交叉工作流，仅按共享原子子函数动态组装；
    //   - DISJOINT -> 新建洁净 Workflow L0，再按轨道 ① 可枚举梯度 + 对抗边界探索升维至 L1/L2！
    wf_rel, matched_wf <- GlobalWorkflowRelationCheck(cand_skeleton, plan.task_frame, H_lib.V_wf)
    IF wf_rel == "DISJOINT":
      wf_l0 <- BuildCompositeWorkflowL0(plan, used_atomic_ids, traj, H_lib, skeleton_sig=cand_skeleton)
      EnforceJointScopeBoundedByCallees(wf_l0, H_lib.V_atom) // 强制形参域 ⊆ 底层子函数交集域
      ASSERT StandaloneZeroHintReplay(wf_l0, task_item, H_lib) == True
      H_lib.V_wf[wf_l0.skill_id] <- wf_l0
      H_lib.E_comp.add((wf_l0.skill_id, tuple(used_atomic_ids), tuple(plan.s_mid_chain)))
      // 复合流程自身再做轨道 ① 可枚举抽象梯度 + P4b 对抗探索 + 两段式回放 + 骨架+联合六槽全局去重/拓宽！
      PromoteWorkflowUpwardWithAdversarialProbeAndReplay(wf_l0, H_lib, TrainPool, budget)
    ELSE IF wf_rel == "NARROW_PEER_BROADEN":
      BroadenWorkflowPeerCoWAndVerify(matched_wf, plan, used_atomic_ids, traj, H_lib, TrainPool, budget)

  RETURN H_lib, EvolutionReport(pre_exec_skill_plan=bound_plan.pre_exec_skill_plan, ...)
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

#### 2.2.8 面向 9B 同构模型的 9 套轻量化扁平 JSON Schema 规格与领域无关抽象语法 Few-Shot 示范（全部顶层键 $\le 6$、嵌套 $\le 2$ 层）

为彻底避免 9B 同构模型在深层嵌套 JSON 上截断、漏字段或遗漏隐含语法成分，所有调用 LLM 的接口严格限制为以下 **9 套扁平轻量 Schema**（完整 `SlotValue`、`slot0_env_context` 与五元固定槽位 $\langle D_S, I, G, O, C, J\rangle$ 均由 Python 确定性编译装配）：

| 编号 | 对应算法 | Prompt 标识 | `max_tokens` | 极简扁平 JSON 输出 Schema（全部 $\le 6$ 顶层键，0 环境硬编码词） |
| :--- | :--- | :--- | :---: | :--- |
| **P1** | `Algo 1` | `EVENT_PARSE` | `680` | `{"outer_loop":{"mode":"seq\|loop","count":1}, "task_slots":{"subj_attrs":[], "subj":"agent", "advs":[], "pred":"...", "obj_attrs":[], "obj":"...", "tool":"default_in_env", "dest":"default_in_env", "res_pred":"default_in_env", "constr":"default_in_env"}, "subtasks":[{"pred","obj_attrs","obj","tool","dest","res_pred","constr","o_witness"}], "conservation_ok":true}`（`S0` 由 Python 按 `env_adapter.env_domain_name` 自动注入） |
| **P2** | `Algo 2` | `PRED_OR_MEMB` | `160` | 谓词对：`{"relation":"EQUIVALENT\|OPPOSITE_CONFLICT\|UNRELATED","reason":"..."}`；<br>成员判定：`{"in_domain":bool,"conflicts_exclusion":bool,"reason":"..."}`（对照 `verified_subcategories + domain_desc` 持久化双键缓存） |
| **P3** | `Algo 6B` | `BUILD_L0` | `550` | `{"name":"...", "pre_state":"...", "post_state":"...", "procedure":[...], "exemplar_steps":[...]}`（`S0 + 六槽 scope` 由 `Algo 1` 确定性继承） |
| **P4** | `Algo 6C-1` | `PLAN_ENUM_GRADIENT` | `320` | `{"relaxed_slot":"...", "gradient_stage":"L1_enumerated_subcats\|L2_cross_subcat", "seed_subcategory":"...", "enumerated_subcategories":["sub1","sub2",...], "adversarial_risk_hypotheses":["..."], "planned_exclusions":[]}`（**禁止笼统喊“全部”！必须列出可枚举子类与易错风险假设**） |
| **P4b** | `Algo 6C-2` | `ADV_PROBE_SELECT` | `260` | `{"selected_candidate_ids":["C3","C7","C12"], "targeted_subcategories":["sub1","sub2","sub3"], "challenge_rationale":["why C3 tests risk hyp 1", "..."], "dropped_easy_duplicates":["C1","C2"]}`（专职对抗边界探索智能体，优先跨子类高风险异构样本！） |
| **P5** | `Algo 6C-4` | `SYNTH_MULTI_TRAJ` | `650` | `{"name":"...", "domain_desc":"only_verified_subcats_scope", "pre_state":"...", "procedure":[...], "case_guards":[{"cond","act"}], "pitfalls":[{"trigger","error","rule"}]}`（严格 $\le 6$ 顶层键；基于 $\le 10$ 步/条压缩切片，仅概括实证通过子类，诚实收缩边界；`exemplars` 由代码确定性抽取末尾决胜动作！） |
| **P6** | `Algo 7` | `REFINE_OR_SPLIT` | `550` | `{"action":"patch_guard\|orthogonal_split\|tighten_excl", "procedure":[...], "new_case_guard":{...}, "split_slot_diff":{...}, "reason":"..."}`（分裂时两步单节点独立构建防截断） |
| **P7** | `Algo 5` | `M2_BACKWARD` | `420` | `{"missing_delta":[...], "q_conn":0.0, "failure_cause":"...", "repair_steps":[...], "general_pitfall_draft":{"trigger","error","rule"}}`（融合 `redundant_overhead_actions` 零净变化空转事实 + 4 键事实核验器） |
| **P8** | `Algo 4` | `ACTOR_STEP` | `180` | `{"thought":"...", "action":"...", "stage_done_claim":false}`（**永久 0 改动，对全部基线 100% 对称！**）+ 条件触发 2 键 `VerifyPostState` |

**【V8.0 领域无关抽象语法 Few-Shot 拆解与补全示范（零测试集词、零具体环境词，直接内置于 `P1 / P4 / P5` 提示词）】**：
- **`P1` 省略句主谓宾多重定状补示范**：给定抽象祈使句 `"deliver two verified reports to archive_folder using secure_channel before cutoff"`（省略了施事主语与环境上下文），智能体须先显式拎出全部成分：`S0 = <env_adapter.env_domain_name>`、`S1(subj_attrs=["default_in_env"], subj="agent")`、`S2(advs=["before cutoff"])`、`S3(pred="deliver")`、`S4(obj_attrs=["verified"], Q="exists_k(2)")`、`S5(obj="report")`、`S6(tool="secure_channel", dest="archive_folder", res_pred="archived", constr="before cutoff")`，再按拆解律 B+C 折叠为 `outer_loop(mode="loop", count=2)` + 单实例子链 `[acquire(report) -> verify(report) -> deliver(report, tool=secure_channel, dest=archive_folder)]`（未明文提及源目录则填 `runtime_discovered`，绝不凭空编造）。
- **`P4` 逐级枚举抽象梯度与对抗假设示范**：给定单具体种子 `L0: archive(obj="csv_file")`，**严禁**一步宣称 `any_entity_in_universe`！应输出：`gradient_stage="L1_enumerated_subcats"`、`seed_subcategory="plain_text_tabular_files"`、`enumerated_subcategories=["plain_text_tabular_files", "binary_document_files", "nested_directory_archives"]`、`adversarial_risk_hypotheses=["binary or nested directory items may require recursive flag or different compression step"]`，引导 `P4b` 专门点名挑战 `binary` 与 `nested_directory` 高风险边界！
- **`P5` 诚实对齐收缩示范**：若 `plain_text` 与 `binary_document` 通过同一规程+回放，而 `nested_directory` 需要截然不同的递归命令失败或分裂，则 `P5` 的 `domain_desc` 必须诚实落笔为 `single_flat_files_text_or_binary`（`verified_subcategories=["plain_text_tabular_files", "binary_document_files"]`），将 `nested_directory_archives` 移入 `exclusions` 或走 `Algo 7` 建独立正交技能！

---

### 2.3 原文四大局限性根治机理映射 & 定量/定性双轨对账指标体系（V8.0 完整版）

本节严格对齐原始论文稿第 4.3.1–4.3.2 节，给出**局限性 1 四表象 + 局限性 2 两困境 + 抽象/流程双泛化拆解 + 与公平基线对照暴露局限性**的全景定量指标与定性审计判据：

| 目标局限性与具体表象（对照原始研究稿 4.3.1 & 4.3.2） | V8.0 伪代码中负责根治的精确机制与数学不变量 | 定量验证指标（实验必报，零水分，含基线对比） | 定性审计判据（逐例核验清单） |
| :--- | :--- | :--- | :--- |
| **局限性 1 · 表象 1（重叠膨胀）**：被动添加式总结，新旧技能半交叉重叠，库膨胀 25× 以上 | `Algo 1`（`S0` + 主谓宾定状补 + 拆解律 A/B/C）+ `Algo 2`（Gate 0–4 逐槽代数）+ `Algo 6`（零冗余复用、`HALF_OVERLAP_SPLIT`、类 PyTorch 共享子函数 + 量词循环复用 + CoW 窄域合并） | ① **库体积压缩率** $= 1 - \frac{\|V_{\text{ours}}\|}{\|V_{\text{append-only}}\|}$；<br>② **半交叉重叠率** `half_overlap_rate`（目标 `= 0.00%`）；<br>③ **原子子函数跨族复用率** `atomic_cross_family_reuse_rate`（拆解为“流程组合复用”贡献） | 抽检全库任意两同层技能对，验证六槽范围互不半交叉；核验工作流 `call_graph` 100% 指向共享原子且 `E_comp > 0`、`dangling_callee == 0`。 |
| **局限性 1 · 表象 2（粒度-内容失衡与虚标崩塌）**：声明范围宽泛但内部写死单一路径，未见边界崩塌/遗忘 | `Algo 6 Phase C`（**废除一步虚标全部 $\to$ 可枚举逐级梯度 `P4` + 对抗边界探索智能体 `P4b` 专挑跨子类高风险样本 $\to$ 多轨迹压缩切片综合归纳 $\to$ 仅已验子类入 `verified_subcategories` + 两段式回放 A/B**）+ `Algo 7`（范围内渐进补充 / 正交分裂） | ① **技能范围内实时/隔离 `pass@1` 对齐度** $\text{Alignment}_{\text{in-scope}}$（目标 $\ge 95\%$）；<br>② **对抗探针通过率 / 域拓宽与分裂事件数**；<br>③ **出厂 100% 无抽样并集遗忘率** `forgetting_rate`（目标 `0.00%`）；<br>④ **抽象泛化 vs 流程泛化双轨贡献拆解**（`wf_hit`、`L0/L1/L2` 命中占比、未见组合部分迁移成功率） | 核对每个 `L1/L2` 的 `verified_subcategories / unverified_subcategories / exclusions` 与 `procedure / case_guards / exemplars` 一一实证对齐，零空口虚标“全部”、零残留旧单一实体词。 |
| **局限性 1 · 表象 3（冗余阻检、同域反义与跨域误触发）**：相似技能干扰检索、同域反义错检、跨环境串台 | `Algo 2`（**Gate 0 `S0_env_context` 跨域硬隔离** + Gate 1 极性谓词一票否决 + Gate 2 `exclusions` 绝对优先一票否决）+ `Algo 3`（`L0→L1→L2` 低层优先 + 最小 `domain_tightness`） | ① **跨环境误触发率**（目标 `= 0.00%`）；<br>② **同域反义/域外负例误绑率**（目标 `= 0.00%`）；<br>③ **低层精确命中率 & Precision@1**（对比 BGE/LLM-Rerank 基线暴露纯语义检索失灵） | 对跨环境库（如 ALFWorld + WebShop 混载）核验 Gate 0 毫秒隔离；对同域反义任务核验 Gate 1 归零拦截。 |
| **局限性 1 · 表象 4（触发模糊拒不激活 / 长契约稀释注意力）**：触发条件模糊致运行时拒调，或长契约诱发空转 | `Algo 1` 显式 $S_{\text{mid}}$ 链 + `Algo 4` **精简高信噪比契约渲染**（$\le 320$ tok，去重去套话，L1/L2 仅呈末尾决胜 $\le 4$ 步模式）+ 条件触发后置校验 | ① **运行时技能激活与依从率**（对比 `ReAct + 同技能库` 基线）；<br>② **平均交互步数与零净变化空转步降幅**（对比无技能 `ReAct` 与长契约旧版） | 逐条检查执行日志：当前阶段 $S_{\text{mid}}$ 满足即刻推进，无冗余确认空转；未命中时洁净退回首性原理。 |
| **局限性 2 · 困境 1（补丁式技能过拟合）**：单题局部补丁绑定特定实例编号或特定模型缺陷，换题即退化 | `Algo 5`（反数字实例号硬拦截 + 4 键事实核验）+ `Algo 6/7`（通用 `pitfall` 沉淀须经两段式全量零提示回放检验无退化） | ① **沉淀 `pitfall` 相对 `w/o pitfalls` 在未见隔离集的 `pass@1` 净增益**（对比纯补丁反思基线 `Reflexion-Memory`）；<br>② **修改引入退化率**（目标 `= 0.00%`） | 审计全部 `pitfalls` 确认零数字实例编号、零房间硬编码，且在异构新题上可复现正向防坑效果。 |
| **局限性 2 · 困境 2（长程采样壁垒 $O(p^{-H})$ 与端到端归因失效 $O(1/H)$）**：盲目多轮试错全败、无法定位具体断点与空转源 | `Algo 5`（大段完备预检 + Depth 1 免执行 $S_{\text{mid}}$ 快照硬锁定非空 `first_unachieved_stage` + 状态故障递归物理切片 vs 搜寻瓶颈纯公开 `unexecuted_admissible` 覆盖差集 + **`redundant_overhead_actions` 零净变化空转状态差分** + 逆向差集 $\Delta O_k$） | ① **M2 1-shot 救活率 & `pass@3 (env_fb)` 提升**（直比同重试次数 `Reflexion` 暴露端到端反思局限）；<br>② **救活平均步数加速比**（公式 5.7）；<br>③ **非空精准定位率** & **空转开销诊断命中与沉淀率** | 抽查失败-救活对照日志：验证 M2 跳过已达标大段、精准指出 $\Delta O_k$ 或零净变化空转动作，且反哺入技能后同类新题 `pass@1` 步数显著下降。 |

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

## 第四章：V8.0 智能体视角端到端纸上推演（5 个高风险机制场景逐步骤模拟）

本章节以“**亲自代入被操纵的 9B 同构智能体 + 程序门控状态机**”的第一视角，严格按第二章 V8.0 伪代码与 P1–P8 扁平 Schema，逐步骤推演 5 个最容易出错的真实机制高风险场景（全程零测试集词、零环境硬编码，真实模拟每一步 LLM 实际 JSON 输入输出与确定性校验分支）。

---

### 场景 (a)：隐含主语与默认环境省略句的 `S0 + 主谓宾定状补` 零省略补全

- **原始输入**：`env_adapter.env_domain_name = "embodied_household_text"`；`task_text = "put a warm mug on desk."`（典型祈使省略句：省略了环境域、施事主语、主语定语、方式状语、初始源容器及显式动作动词“加热”，仅剩隐含表语定语 `warm` 与目的地 `desk`）；`init_obs` 表明智能体空手立于房间中央。
- **Step 1（智能体执行 `P1: EVENT_PARSE`，受内置领域无关 Few-Shot 示范引导）**：
  - 智能体先拎出完整主谓宾定状补，输出极简扁平 JSON（4 顶层键，约 160 tokens，绝不截断）：
    ```json
    {
      "outer_loop": {"mode": "seq", "count": 1},
      "task_slots": {
        "subj_attrs": ["default_in_env"], "subj": "agent", "advs": ["default_in_env"],
        "pred": "heat_put", "obj_attrs": ["warm"], "obj": "mug",
        "tool": "default_in_env", "dest": "desk", "res_pred": "warm_on_desk", "constr": "default_in_env"
      },
      "subtasks": [
        {"pred": "acquire", "obj_attrs": ["default_in_env"], "obj": "mug", "tool": "default_in_env", "dest": "runtime_discovered", "res_pred": "holding_mug", "constr": "default_in_env", "o_witness": "holding mug"},
        {"pred": "heat", "obj_attrs": ["default_in_env"], "obj": "mug", "tool": "default_in_env", "dest": "default_in_env", "res_pred": "warm", "constr": "default_in_env", "o_witness": "mug is heated while held"},
        {"pred": "put", "obj_attrs": ["default_in_env"], "obj": "mug", "tool": "default_in_env", "dest": "desk", "res_pred": "on_desk", "constr": "default_in_env", "o_witness": "mug is placed on desk"}
      ],
      "conservation_ok": true
    }
    ```
- **Step 2（Python 确定性编译器装配完整 `EventSemanticFrame`）**：
  - 自动向顶层 `task_frame` 与 3 个子任务全部注入 **`slot0_env_context = {env_domain: "embodied_household_text", default_precond_note: "rules_from_env_adapter"}`**；
  - 核查零省略：`subj` 显式为 `"agent"`、缺失多重定状补均显式为 `"default_in_env"`、未在题面出现的寻物起点标为 `domain_type="runtime_discovered", is_task_arg=False`、未在题面显式点名的加热工具诚实留为 `"default_in_env"`（绝不臆造 `microwave` 导致跨句式错配），同时把末段显式目的地 `desk` 锁定为 `is_task_arg=True` 并核验已上卷至 `task_frame`；
  - 确定性编译 3 段五元槽位与 `s_mid_chain = ["holding mug", "mug is heated while held", "mug is placed on desk"]`，`VerifyInterfaceConservation` 一次性通过！
- **推演核验结论**：即使高度省略的祈使句，也 100% 补齐了 `S0 + S1~S6` 全部成分且零幻觉臆造，且 3 段之间接口无缝咬合。

---

### 场景 (b)：跨子类对抗边界探索全闭环（“单食物加热” $\to$ 逐级枚举 $\to$ 对抗点名挑战“非食物器皿加热” $\to$ 三态对齐分流）

- **初始状态**：库中已有 `atom_L0:heat_potato_14`（`slot5.object = "potato" (concrete)`），并曾由早期任务演化出窄域泛化节点 `atom_L1:heat_food_item_15`（`verified_subcategories = ["edible_produce_food"]`, `unverified_subcategories = ["non_food_vessels", "metal_utensils"]`, `exclusions = []`）。现在训练流遇到 `T_new: "heat some mug and put it on shelf."`，`Algo 2` 判定 `mug` 既不在 `verified_instances` 也不属于 `edible_produce_food`，因此不会误绑窄域 `heat_food_item_15`；执行通关后新建洁净 `atom_L0:heat_mug_21`。
- **Step 1（`Algo 6 C-1`：`P4` 可枚举逐级范围规划 + 真正包含去重识别窄域兄弟）**：
  - 轮到 `atom_L0:heat_mug_21` 规划放开 `slot5.object`；
  - 调用 **`P4: PLAN_ENUM_GRADIENT`**，智能体**绝不一步瞎喊 `any_object_in_world`**，而是输出可枚举梯度：
    ```json
    {
      "relaxed_slot": "slot5.object",
      "gradient_stage": "L2_cross_subcat",
      "seed_subcategory": "ceramic_or_glass_vessels",
      "enumerated_subcategories": ["ceramic_or_glass_vessels", "edible_produce_food", "non_vessel_solid_items"],
      "adversarial_risk_hypotheses": [
        "non_food_vessels may require emptying or different appliance interaction than produce_food",
        "non_vessel_solid_items may be rejected by heating appliance in environment"
      ],
      "planned_exclusions": []
    }
    ```
  - 进入 **`CheckEquivalentOrNarrowPeer`**：找到同骨架兄弟 `atom_L1:heat_food_item_15`；执行 **`Algo 2`** 真正包含校验，发现 `heat_food_item_15` **不包含** `mug`（`DISJOINT`）！因此**绝不重演 RC9b 的误 `PromoSkip`**，而是准确判定 `equiv_status = "NARROW_PEER_BROADEN"`，触发 CoW 跨子类域拓宽闭环！
- **Step 2（`Algo 6 C-2`：针对性对抗边界探索智能体 `P4b` 点名挑战高风险跨子类探针）**：
  - 确定性过滤纯 `train` 6 槽池，得到 9 个符合冻结槽位的未测候选：`C1(apple), C2(tomato), C3(cup), C4(plate), C5(bread), C6(bowl), C7(knife), ...`；
  - 若盲抽前 3 个（`apple, tomato, bread`），全是已测过的同类食物，零边界信息！
  - **`P4b: ADV_PROBE_SELECT`** 专门对照 `adversarial_risk_hypotheses` 输出：
    ```json
    {
      "selected_candidate_ids": ["C3", "C4", "C7"],
      "targeted_subcategories": ["ceramic_or_glass_vessels", "ceramic_or_glass_vessels", "non_vessel_solid_items"],
      "challenge_rationale": [
        "C3(cup) verifies vessel-class transfer beyond mug",
        "C4(plate) tests flat tableware vessel shape",
        "C7(knife) adversarially probes whether non-vessel metal item is rejected or needs different steps"
      ],
      "dropped_easy_duplicates": ["C1", "C2", "C5"]
    }
    ```
- **Step 3（`Algo 6 C-3 ~ C-6`：真机实测 + 三态诚实对齐分流）**：
  - 沙盒 `H_probe` 实跑 `C3(cup)`、`C4(plate)` 均以与 `potato/mug` 相同规程一次通关；而 `C7(knife)` 在 `heat` 阶段被环境规则拒绝（目标阶段实证失败，非前序寻物超时）$\implies$ `failed_out_of_scope_vals.add("knife")`；
  - **分支 1（同规程跨子类全通 — 域拓宽提交）**：`P5` 综合 `potato + mug + cup + plate` 压缩切片归纳出 `atom_L2:heat_food_or_tableware_vessel_22`，**诚实写入**：
    * `verified_subcategories = ["edible_produce_food", "ceramic_or_glass_vessels"]`；
    * `domain_desc = "heatable_food_or_tableware_vessels"`（**绝不虚标为“全部物品”**）；
    * `exclusions = {"knife", "non_vessel_metal_items"}`；
    * 两段式零提示回放（门禁 A 屏蔽底层 L0 验本体 `Alignment == 1.0`，门禁 B 验全库受影响历史任务 + `E_comp` 工作流 `forgetting == 0.00%`）全绿 $\implies$ 原子替换旧窄域兄弟 `heat_food_item_15`，自动同步刷新全部工作流 `callee_skill_id`，`half_overlap == 0.00%`！
  - **分支 2（假设实测发现 `vessels` 必须额外先执行某种前置步骤、与 `food` 在同一精简规程下互毁回放）**：门禁 A/B 暴露冲突 $\implies$ 自动进入 `Algo 7` **正交分裂**为 `atom_L1:heat_edible_food` 与 `atom_L1:heat_tableware_vessel`（两技能在 `Algo 2` 严格 `DISJOINT`，`half_overlap == 0.00%`），绝不强合妥协！
- **推演核验结论**：彻底根治“一步虚标全部”、“盲抽简单同质样本”与“同骨架误跳过导致 `heat` 缺口”三大顽疾。

---

### 场景 (c)：大厨房盲搜遇零净变化空转开销时，M2 纯状态差分诊断与反哺沉淀（`P8` 永久 0 改动）

- **失败现场**：在拥有 20+ 容器的大空间任务 `T_big: "put a clean spoon on countertop."` 中，`Algo 4` 在 Stage 1 (`acquire spoon`) 耗时 45 步超时失败。日志显示智能体反复出现以下三类空转开销：
  - Step 4：`go to cabinet 2`（观测已列出 `On cabinet 2, you see nothing.`）$\to$ Step 5：`examine cabinet 2`（零新实体、合法动作集零变化！白耗 1 步）；
  - Step 9：`open drawer 3`（观测已列出 `You open the drawer 3. The drawer 3 is open. In it, you see nothing.`）$\to$ Step 10：`close drawer 3`（无中间操作立刻复原原状！白耗 1 步）；
  - Step 18：`inventory`（返回 `You are not carrying anything.`）$\to$ Step 21：`inventory`（观测与前置状态完全一致的重复自检！白耗 1 步）。
- **Step 1（`Algo 5 Step 2–3`：确定性纯 MDP 状态差分诊断，0 环境词、0 动词白名单！）**：
  - Depth 1 快照校验立刻锁定 `first_unachieved_stage = 0`（Stage 1 `acquire`）；
  - `ExtractDeterministicFactTable` 不看任何单词含义，仅比较前后步 `(action_entity, obs_new_tokens, admissible_delta)`，确定性抽出：
    * `unexecuted_admissible`（跨模板 Round-Robin 列出未访问过的 5 个容器选项）；
    * `redundant_overhead_actions`（共浪费 11 步！精确列出类型 `(i)` 同实体零增益只读检查 5 次、类型 `(ii)` 刚改状态无中间操作立刻逆复原 4 次、类型 `(iii)` 零变化重复自检 2 次）。
- **Step 2（`Algo 5 Step 4–5`：`P7` 逆向回溯 + 1-shot 救活 + 提炼零编号通用 `pitfall`）**：
  - `P7` 结合 `unexecuted_admissible` 与 `redundant_overhead_actions` 输出精准修复指令，Attempt 2 省掉全部 11 步空转，仅 26 步直达未检容器找到 `spoon` 并清洗安放通关！
  - `DistillGeneralPitfall` 对比失败切片与成功切片，产出零数字编号通用 `pitfall`：
    `{"trigger_cond": "searching across many candidate locations under a step budget", "common_error": "issuing redundant inspect/re-close/self-check actions that add zero new entities or state changes", "preventive_rule": "once a location's contents are already visible after arriving or opening, immediately move to the next unchecked location without re-examining or closing empty containers"}`。
- **Step 3（`Algo 7` 沉淀与 `Algo 4` 精简渲染闭环）**：
  - 通过 Copy-on-Write 写入 `atom_L1:acquire_any_object`（并经两段式 100% 全量回放升级至 `v2`）；
  - 后续执行新大厨房任务时，**底层 `P8_ACTOR_STEP_SYSTEM` 仍保持 0 改动（对所有基线 100% 公平对称）**，`Algo 4` 的 `RenderSkillContractBlock` 将该条精简 `pitfall` 压缩在 $\le 320$ tokens 的高信噪比技能块内注入 Stage 1，9B 模型零空转一次 `pass@1` 通关！

---

### 场景 (d)：陌生复合测试题与训练工作流整体不同时的部分泛化迁移（共享原子子函数复用）

- **测试输入**：测试任务为训练集从未出现过的跨模板四步复合请求：`"clean a potato, heat it, and put it on diningtable."`（库中仅有 `wf_L2:clean_and_place`、`wf_L2:heat_and_place`，**不存在** `clean_heat_and_place` 整体工作流！）。
- **Step 1（`Algo 1` 解析）**：拆解律 A + B 准确拆出 4 个单职责正交子任务：
  `[z1: acquire(potato), z2: clean(potato), z3: heat(potato), z4: put(potato, dest=diningtable)]`，接口链 `holding -> clean_held -> clean_and_warm_held -> placed_on_diningtable` 守恒通过。
- **Step 2（`Algo 3 Phase 1` 工作流层匹配）**：扫描 `H_lib.V_wf` 全层级，`task_frame.polarity_tag = "clean_heat_put"` 与现有 6 棵工作流树均不匹配 $\implies$ `matched_wf_id = None`（**绝不强行误绑残缺工作流！**）。
- **Step 3（`Algo 3 Phase 2` 共享原子子函数层逐阶段精准绑定 — 类 PyTorch 部分泛化迁移！）**：
  - `z1 (acquire potato)` $\to$ 命中共享原子 **`atom_L1:acquire_any_object`** (`CONTAINED_GEN`)；
  - `z2 (clean potato)` $\to$ 命中共享原子 **`atom_L1:clean_any_object`** (`CONTAINED_GEN`)；
  - `z3 (heat potato)` $\to$ 命中经场景 (b) 域拓宽后的 **`atom_L2:heat_food_or_tableware_vessels`** (`CONTAINED_GEN`)；
  - `z4 (put potato, diningtable)` $\to$ 命中共享原子 **`atom_L2:place_any_object_on_receptacle (v2)`** (`CONTAINED_GEN`)；
  - 4/4 子阶段实现 **100% 跨模板共享原子复用**！
- **Step 4（`Algo 4` 执行）**：逐阶段注入精简契约并校验 $S_{\text{mid}}$ 推进，零样本一次 `pass@1` 攻克从未见过的四步复合任务！

---

### 场景 (e)：多环境共享超图库下 `S0_env_context` 硬隔离防跨环境误触发

- **场景设定**：同一持久化超图技能库 `H_lib` 中同时沉淀了来自 `embodied_household_text`（具身家务）的 `atom_L1:acquire_any_object`（`S0 = "embodied_household_text"`, `pred = "acquire"`, `obj = any_portable_item`）与来自 `ecommerce_web_navigation`（Web 电商购物，如 WebShop）的技能；现在智能体在 `ecommerce_web_navigation` 环境下接到子任务 `z_web`：`S0 = "ecommerce_web_navigation"`, `pred = "acquire"`, `obj = "wireless_mouse"`, `constr = "price < 30"`。
- **如果没有 `S0_env_context`（V7 旧版风险）**：两个技能的 `pred` 同为 `"acquire"`，`wireless_mouse` 在常识上也属于 `"portable_item"`，一旦跨环境共库就会触发语义误绑，把具身房间的 `go to / open / take` 规程错误注入到电商网页搜索点击环境中导致瞬间崩溃！
- **V8.0 `Algo 2 Gate 0` 执行过程**：
  - `SlotWiseScopeCompare(z_web, atom_L1:acquire_any_object)` 在**第 0 行（0 LLM、耗时 `< 0.01 ms`）**执行：
    `Norm("ecommerce_web_navigation") != Norm("embodied_household_text")` $\implies$ **直接返回 `DISJOINT (evidence="env_context_mismatch")`**！
  - `Algo 3` 零误绑、零额外 LLM 开销地跳过全部异域技能，仅在 `ecommerce_web_navigation` 域内检索或触发新域冷启动演化！

---

## 第五章：V7.0 → V8.0 核心差异逐条对照表 & 增量施工/单测清单

### 5.1 V7.0-RC10 与 V8.0 核心差异逐条对照表

| 对比维度 | V7.0（RC2–RC10）实现状态 | V8.0 正式规范升级 | 解决的核心科学/工程痛点 |
| :--- | :--- | :--- | :--- |
| **1. 环境作用域隔离** | 无 `S0` 显式环境域字段，默认单环境运行 | `Schema 2` 新增 **`slot0_env_context`**（由 `env_adapter.env_domain_name` 参数化注入）+ `Algo 2` **Gate 0 硬隔离** | 彻底防跨环境/多域共库误触发，核心代码 0 环境硬编码 |
| **2. 主谓宾定状补完整性** | 6 槽仅支持单定语/单状语，无结果表语子槽，缺抽象语法示范 | 完整支持**多重定语 (`subj_attrs/obj_attrs`) + 多重状语 (`slot2_adverbials`) + 结果表语 (`result_predicative`)**，省略必补全；`P1/P4/P5` 内置**领域无关 Few-Shot 抽象语法示范** | 根治 9B 在祈使省略句与多修饰句上漏槽、混槽 |
| **3. 泛化规划粒度 (`P4`)** | 易直接喊出一步笼统 `any_*` 宽泛域描述 | **禁止一步笼统泛化到全部**！强制输出抽象梯度 + **`enumerated_subcategories`** + **`adversarial_risk_hypotheses`** | 建立可枚举、可审计、可计量的逐级抽象梯度 |
| **4. 边界探索采样策略** | 确定性过滤后按顺序/简单启发式挑探针，易抽同质简单样本 | 新增专职轻量智能体 **`AdversarialBoundaryExplorer` (`P4b`)**，优先点名挑战跨子类、远距离、高风险对抗探针 | 极大提升单次探索信息量，主动暴露跨子类流程差异 |
| **5. 范围-内容诚实对齐** | 仅记录 `verified_instances` 与 `exclusions` | 新增 **`verified_subcategories / unverified_subcategories`**；全通子类写入并界定 `domain_desc`，异流程走 `Algo 7` 正交分裂，未通/未测诚实排除或留白 | 杜绝空口虚标“覆盖全部”，实现真正高对齐度与零半交叉 |
| **6. 窄域去重与域拓宽** | RC10 刚补丁接入真正包含校验与 CoW 拓宽 | 正式固化进 `Algo 6 C-1/C-6` 主干协议，配合逐级子类枚举自然完成 `L1 (单子类) → L2 (跨子类)` 拓宽 | 彻底解决 `heat_food` 误屏蔽 `heat_mug` 类窄域死锁 |
| **7. M2 空转开销反哺** | RC10 外挂补丁级接入 `redundant_overhead_actions` | 正式固化入 `Algo 5 Step 3` 纯 MDP 状态差分与 `Algo 6/7` 避坑沉淀闭环，硬锁 **`P8_ACTOR_STEP_SYSTEM` 永久 0 改动** | 100% 公平前提下消除大空间搜索零净变化空转步 |
| **8. 执行期契约信噪比** | `RenderSkillContractBlock` 未限长度与去重，长契约易稀释 9B 注意力 | `Algo 4` 强制 **$\le 320$ tokens 高信噪比精简渲染**（去重套话、`procedure <= 5`、`guards <= 3`、`pitfalls <= 3`、末尾决胜 $\le 4$ 步） | 显著降低 9B 注意力弥散与搜索冗余确认步 |
| **9. 事前缺口规划与流程全局粒度对比** | 无显式 `pre_exec_skill_plan` 落盘；工作流层缺少骨架+联合六槽全局关联校验与底层交集界约束 | `Algo 3` 执行前显式产出 **`pre_exec_skill_plan`**（逐段标明已覆盖 vs `GAP`）；`Algo 6 Phase D` 强制工作流声明 **`skeleton_sig` + 受底层子函数域交集约束的联合六槽作用域**，并执行 **`GlobalWorkflowRelationCheck`**（`0` 半交叉、`0` 冗余冲突） | 长任务分段清晰沉淀子函数，流程层级与原子层级享有同等严格的可计算粒度与全局正交性 |
| **10. 演化规模与实时监控** | 20 题静态显微镜脚本，无断点续训与实时流监控 | 独立目录 `exp_unified_alfworld_v8_scale/`：**`N = 60` 均衡课程 + `20/40/60` 检查点 + `--resume-from` 续训至 `90/120` + `evolution_live.jsonl` 实时指标** | 实时观测“范围内 `pass@1`”与双轨泛化增长曲线，高效冲顶 |
| **11. 纸上推演验证** | 仅覆盖单环境 20 道顺行训练题 | 新增**第四章 5 大高风险机制场景智能体视角纸上推演**（省略句 / 跨子类对抗 / 空转差分 / 跨模板部分迁移 / 跨环境 `S0` 隔离） | 编码前把全部边界逻辑歧义彻底清零 |

---

### 5.2 `unified_core_v7/` → V8.0 增量施工与新增反向单元测试清单（供 `@m1m2-engine` 精准施工）

在严格零改动旧 `unified_core/`（V6.5 留档）前提下，基于已通过 G0 审签的 `unified_core_v7/`（锁定全新 V8.0 Merkle SHA256），精准落齐以下 **7 处模块升级 + 1 个独立 V8 规模化演化入口 + 10 组新增反向单测（`T47–T56`）**：

| 目标文件 | V8.0 精确改造点 | 配套新增反向单测 (`test_v7_unit.py`) |
| :--- | :--- | :--- |
| `env_adapters` & `schemas.py` | 各 `EnvAdapter` 暴露只读属性 `env_domain_name`；`SlotValue` 增 `verified_subcategories / unverified_subcategories`（向后兼容）；`EventSemanticFrame` 增 `slot0_env_context`、`subj_attrs / slot2_adverbials / obj_attrs / result_predicative`；`SkillContract` 增 `skeleton_sig` 与 `mcg_audit` 梯度/对抗探针计数 | **`T47`**：`S0_env_context` 参数化注入与多重定状补零省略编译校验；旧快照字段向后兼容反序列化 |
| `prompts_v7.py` | `P1 / P4 / P5` 增补领域无关抽象语法 Few-Shot 示范（零测试集/环境词）；`P4` 升级为 `P4_PLAN_ENUM_GRADIENT_SYSTEM`（禁笼统喊全部）；新增 4 键 **`P4b_ADV_PROBE_SELECT_SYSTEM`**；**硬锁 `P8_ACTOR_STEP_SYSTEM` 逐字节不变！** | **`T48`**：静态断言 `P8_ACTOR_STEP_SYSTEM` SHA256 与 RC9b/RC10 一字不差，且全部新 Prompt `grep` 0 环境词/0 测试集词 |
| `algo1_semantic_parser.py` | 接收 `env_domain_name` 写入 `slot0_env_context`；每小段均完整补全 `S0 + 主谓宾定状补` 与 `result_predicative`；保持 3 段式属性解耦与显式槽上卷 | **`T49`**：祈使省略句与长任务逐段完整补全 `S0 + S1~S6` 且 `O_m != I_m` 无伪阶段 |
| `algo2_scope_comparator.py` & `algo3_hierarchical_retriever.py` | `Algo 2` 新增 **Gate 0 `slot0_env_context` 跨域一票否决 `DISJOINT`**，`CachedMembershipCheck` 纳入 `verified_subcategories` 与 `unverified_subcategories`；`Algo 3` 执行前显式生成并落盘 **`pre_exec_skill_plan`**（标明每段已覆盖子函数 vs `GAP` 与复用率） | **`T50`**：异域同谓词技能 Gate 0 0-LLM 毫秒返回 `DISJOINT`；未验证子类与 `exclusions` 严格拦截；<br>**`T55`**：长任务事前生成完整 `pre_exec_skill_plan`（精确区分 `covered_stages` 与 `gap_stages`） |
| `algo4_contract_executor.py` | `render_skill_contract_block` 落地 V8.0 **精简高信噪比规范**（去重套话、条数上限与总长 $\le 320$ tokens 硬控） | **`T51`**：超长带重复套话技能渲染后严格满足条数上限、去重及 token 上限且保留全部关键守卫 |
| `algo5_m2_debugger.py` & `algo6_m1_evolver.py` & `algo7_refiner.py` | 完整保持 RC10 `redundant_overhead_actions` 诊断反哺与 `callee_skill_id` 全路径同步；`Algo 6 Phase C` 接入 `P4` 逐级子类枚举 + `P4b` 对抗边界探索智能体 + 三态对齐分流；`Algo 6 Phase D` 落地 **`skeleton_sig` + 底层交集约束联合六槽域 + `GlobalWorkflowRelationCheck`**（`0` 半交叉、`0` 冗余冲突） | **`T52`**：`P4b` 对抗采样跳过同质近邻、优先选中跨子类高风险候选；<br>**`T53`**：跨子类通则拓宽写入 `verified_subcategories`（不被窄域误跳过）、异流程走 `Algo 7` 分裂保持 `half_overlap == 0%`、失败进 `exclusions`；<br>**`T56`**：工作流 `GlobalWorkflowRelationCheck` 精确判重/拓宽/拦截半交叉，且联合形参域严格受底层子函数域交集约束 |
| `exp_unified_alfworld_v8_scale/run_v8_scale_evolution.py`（新建） | `N = 60` 题 6 族均衡纯 `train` 在线演化流 + `20 / 40 / 60` 检查点自动存盘与隔离 `dev_tune_30` 体检 + `--resume-from` 断点续训至 `90/120` + 逐题实时落盘 `evolution_live.jsonl` | **`T54`**：离线干跑验证 `N=60` 均衡划分与 `reserved_120 / dev / test` 全部 `0` 重叠、`evolution_live.jsonl` 全字段完整、检查点保存与 `--resume-from` 状态恢复无损一致 |
| `V8.0-RC2/RC3 运行期健壮性与槽位返回值升级`（`schemas.py` / `prompts_v7.py` / `algo2` / `algo3` / `algo4` / `algo6` / `run_v8_scale_evolution.py`） | RC2 补齐 `V8-B1~B4`（非阻断 `result_predicative` + 幻觉状语清洗、先原子后工作流延后、探索缓存物理隔离 + S0 必落盘 + 未来课程屏蔽 + 自包含恢复、未验子类破 `PromoSkip` 死锁）；RC3 修复顺行顺序 BUG（**先过滤纯 train 探索池真实候选再调 `P4` 接地聚类、`P4b` 真实类别对齐、零目标阶段失败守动作承载域/有失败诚实收束子类双模式、`SlotValue` 与工作流强守 `verified ∩ unverified == ∅`**），并新增**槽位化结构化输出返回值签名 `return_spec`**（`build_structured_return_spec` 自动入库校验 + 复合工作流端到端 `chain_outputs` 聚合 + `Algo 3` `pre_exec_skill_plan` 跨阶段 `bound_return_spec / interface_chain_ok` + `Algo 4` `Return Signature` 精简渲染，0 额外 LLM、100% 领域无关） | **`T57–T60`**：`V8-B1~B4` 全覆盖回归；<br>**`T61–T62`**：RC3 先池后 `P4` 接地聚类、零失败守动作承载域、有失败收束 + `Algo 2` 严格拦截 + 集合不变量硬守卫；<br>**`T63`**：原子与复合工作流自动槽位化 `return_spec`、`chain_outputs` 聚合、`validate_before_commit` 强守卫、`Algo 3` 跨阶段接口连线与 `Algo 4` 精简注入（`<= 320 tok`） |

---

## 第六章：V8.0 稍大规模纯 `train` 在线演化流（`N = 60`）与实时监督指标规范

为在有限时间窗口内高效验证 V8.0 全部核心机理并冲击未见集 **`95%+`**，确立独立实验目录 `exp_unified_alfworld_v8_scale/` 下的在线演化与阶梯验收协议：

### 6.1 均衡课程划分与检查点续训规范（绝对零泄露）
- **数据源与物理隔离**：严格仅从 `allowed_train_ids`（剔除 `reserved_120`、`dev_tune`、`dev_loo` 与 `clean_test (140)` 后的纯 `train` 集）按 6 大任务族均衡分层抽取 **`N = 60` 题在线演化流**（每族 10 题，以 6 族轮转交错排布构成 10 轮均衡课程，防止单族扎堆过拟合），并预留独立续训段支持 `--resume-from <ckpt_dir>` 无缝扩跑至 **`90` 或 `120` 题**；
- **三大自动检查点（`ckpt_20` / `ckpt_40` / `ckpt_60`）**：
  - 每跑满 20 题自动执行：① 批末整理队列 `flush_deferred_promotions`；② 完整保存不可变检查点目录（超图库 JSON + 轨迹库 + 语义缓存 + 演化状态 + SHA256 清单）；③ 执行**出厂全量并集零缓存真机回归总检**核验 `forgetting_rate`；④ 触发严格隔离的 `dev_tune_30`（`ours_full`）阶段性体检，客观追踪性能随演化规模单调跃升曲线！

### 6.2 每题实时监督日志 `evolution_live.jsonl` 必备字段规范
每完成 1 道纯 `train` 演化任务立即原子追加 1 行 JSON 至 `evolution_live.jsonl`，实时暴露全局健康度：
```json
{
  "task_idx": 24,
  "task_id": "...",
  "won": true,
  "pass_at_1": true,
  "cum_pass1_rate": 0.875,
  "in_scope_matched": true,
  "in_scope_live_pass1_rate": 0.944,
  "wf_hit": true,
  "cum_wf_hit_rate": 0.792,
  "atomic_cross_family_reuse_rate": 0.917,
  "half_overlap_rate": 0.0,
  "adv_probes_run_cum": 38,
  "adv_probe_pass_rate": 0.842,
  "domain_broadened_count": 3,
  "orthogonal_split_count": 2,
  "m2_redundant_overhead_detected_cum": 5,
  "v_atom_counts": {"L0": 11, "L1": 7, "L2": 2},
  "v_wf_counts": {"L0": 12, "L1": 6, "L2": 5},
  "e_abst_count": 20,
  "e_comp_count": 23,
  "dangling_callee_count": 0,
  "wall_clock_s": 42.6
}
```
> **关键实时预警阈值**：若任意检查点出现 `half_overlap_rate > 0.0`、`dangling_callee_count > 0`、`in_scope_live_pass1_rate < 0.85` 或 `forgetting_rate > 0.05`，立即中止扩量、逐题解剖日志反修根因，绝不带病盲跑！

### 6.3 冲顶验收与严格公平终考闭环
1. **G0 审签放行**：`@m1m2-engine` 完成 5.2 节全部升级与 `T01–T54` 全绿后，提交 `@audit-verifier` 逐行核验零硬编码、零正则、`P8` 零改动、零测试集接触并锁定 V8.0 Merkle SHA256；
2. **`N = 60` 演化与 `20/40/60` 阶梯体检**：观察 `ckpt_20 → ckpt_40 → ckpt_60` 在隔离 `dev_tune_30` 上 `pass@1` 与双轨泛化指标持续稳健攀升（若 `ckpt_60` 仍具上升势头，通过 `--resume-from` 平滑续训至 `90`）；
3. **隔离验证集全基线公平对账**：在严格隔离的 `dev_tune_30` + `dev_loo_30`（共 60 题）上对称跑齐 `ours_full`、5 套等预算基线与核心消融，自动生成 2.3 节全套局限性 1/2 定量+定性对账报告（含 `pass@1` vs `pass@3 (env_fb)` 分列、3 种子 Mean ± SD、95% Bootstrap CI、McNemar $p$ 值及 LLM calls/tokens/wall-clock）；
4. **S4 冻结 → 官方 `clean_test (140)` 一次性无拼接终考 → S6 脱离计分器独立复算签字**，随后无缝按 `S0_env_context` 参数化扩展至 WebShop / ScienceWorld！
