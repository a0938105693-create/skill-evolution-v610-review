# 方法三、四底层机理对齐审计与通用模块重构蓝图

- **文档版本**：v1.0（2026-11-23）
- **责任角色**：`@method-designer`（纯只读源码审计与通用架构设计，零代码改动、未干扰在途论文二 V4.0 与论文三 S5 运行）
- **核心依据**：
  1. 协调者逐行审计指令与用户方法论批评：看板 `#361`
  2. 方法三、四原文与事件语义补充方案：[paper.txt](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/pdf/paper.txt#L2869-L3300)、[media_1795143404414_c8f6d0d8.pdf](file:///home/jph/.gemini/antigravity/brain/5e897bf6-3c97-4236-bf6e-7ffc1bceba75/.user_uploaded/media_1795143404414_c8f6d0d8.pdf)、[四大核心方法高性能机理与实施总纲_20261120.md](file:///home/jph/W1/四大核心方法高性能机理与实施总纲_20261120.md)
  3. 逐行只读审计的两套核心源码（共 7 个活跃文件，零接触任何测试集题目）：
     - **论文二（工具篇）**：`research/paper_tools_m3m4_20261120/` 下 [event_schema.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/event_schema.py)、[task_event_parser.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/task_event_parser.py)、[m3_isomorphic_retriever.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/m3_isomorphic_retriever.py)、[m4_interface_composer.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/m4_interface_composer.py)
     - **论文三（技能篇）**：`research/paper_skills_m3m4_20261120/` 下 [skill_compiler.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/skill_compiler.py)、[skill_retriever_m3.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/skill_retriever_m3.py)、[skill_planner_m4.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/skill_planner_m4.py)

---

## 第一部分：方法三、四落实度全链路逐行体检表（论文二 vs 论文三双边审计）

遵照用户方法论准则——**“绝不看表面现象打补丁，先逐环节严格审计现有代码究竟在哪里背离了方法三、四原意”**——我们沿“① 事件语义化与初始规划预检 $\to$ ② 离线契约重述（M3.1）$\to$ ③ 多视图初筛漏斗（M3.2）$\to$ ④ 范围包含正交判别（M3.3）$\to$ ⑤ 检索后真多分支演进树与静态闭合剪枝（M4）”全链路，逐行核查论文二与论文三全部 7 个核心文件，确认并新挖出 **9 处实打实的底层实现脱节**：

| 全链路环节 | 方法三、四设计原意 | 论文二（工具篇 V4.0）脱节精确行号与实情 | 论文三（技能篇）脱节精确行号与实情 | 造成的共同底层病灶 |
| :--- | :--- | :--- | :--- | :--- |
| **环节 1**<br>事件语义化与初始规划预检 | 按新戴维森事件语义五元槽位 $\langle D_S, I, G, O, C, J\rangle$ 与跨事件接口状态见证 $S_{\text{mid}}$ 拆解任务；检索前须先检验初始规划 DAG 的**逻辑因果完备性、无环性、交付物可推导性及隐式先决状态** | **【脱节 P1】** `task_event_parser.py:L42` 显式限制只拆字面显式步骤（`explicitly requested`），抑制了基于 $S_{\text{mid}}$ 推演隐式先决状态事件；`L190–292` 解析出 `initial_dags` 后**零因果完备性/无环性/隐式先决状态预检**即直接检索；`L239` 放宽至 `8` 节点叠加 `Branch 2`（3 节点）与 `m4:L643` `global_direct` 槽，导致多达 12 节点冲爆下游评审配额 | **【脱节 S1】** `skill_planner_m4.py:L27–66, L564–573, L1033–1041` 同样在检索前**无初始规划预检**（连 Kahn 无环校验也延迟到 Round 1 静态初评才做，未先核验 $I_0 \to S_{\text{mid}} \to G$ 因果连贯与交付物覆盖）；`L585` 将 `__whole__` 整句槽直接混进子任务同一批评审抢占输出窗 | **源头规划未经守恒预检**，隐式先决状态在入口处就被盲目跳过，且多视角冗余节点直接压垮后续 M3 核验额度 |
| **环节 2**<br>离线标准化契约重述（M3.1） | 霍尔逻辑 $\{I \wedge C\}\; u\; \{O \wedge G\}$ 中，$I$ 既包含**显式数据入参**也包含**先决环境/会话/前置查询状态事件（`precondition_states`）**，$O$ 同样包含**显式数据输出**与**后置状态见证（`postcondition_states`）**；且全库应具备可索引的标准化去偏表征 | **【脱节 P2】** `event_schema.py:L70–72, L93–95, L131, L163–166` 仅结构化抽取了 `direct_user_inputs`、`required_upstream_inputs`、`fixed_outputs` 三类参数名，**完全漏抽 `precondition_states` 与 `postcondition_states`**；`L401–408` 确定性补全只补了 JSON Schema 必填参数名，令下游静态闭合器对文档自然语言里的隐式先决状态天生盲视 | **【脱节 S2】** `skill_compiler.py:L40–41, L329–332, L352–355` 仅抽 1–3 条粗糙自由文本 `fixed_inputs/fixed_outputs`，未分离“用户直供输入 / 上游产物 / 先决状态事件”；**【脱节 S2b】** `skill_retriever_m3.py:L544–550, L733–756` 对大库（`>600`，如 `SRA 26,262`）初始化时把 `vec_canon / vec_g_conc / vec_g_iso` 全部复制成裸 `vec_head`，第一阶段仅用裸头+裸 BM25 截到 `eff_cap=24` 才懒编译，跨域同构技能根本进不了前 24 | **静态闭合对隐式先决状态天生致盲**（BFCL/API-Bank 频繁漏前置只读/状态准备工具）；万级技能库在初筛漏斗首关就丢失了离线去偏重述优势 |
| **环节 3**<br>多视图初筛与去重（M3.2） | 三通道多视图（具体契约槽位 + 去偏抽象算子 `abstract_G` + 稀疏精确词法）各自保底进候选并集（防 RRF 稀释），配合公开规范签名去重（防克隆淹没） | **【部分到位，两处残缺 P3】** V4.0 已在 `m3_isomorphic_retriever.py:L658–660, L703–745` 补齐代表去重与三通道保底并集；但 ① `event_schema.py:L330–341` 签名硬截 `desc[:48]` 易受模板前缀影响；② `m4_interface_composer.py:L643–675` 无论请求是否多步都把 `#global_direct` 塞进同一批 `judge_batch`，与多步子节点抢配额 | **【脱节 S3】** `skill_retriever_m3.py:L739–752, L808–827` 仍用**纯加法 RRF 截断（大库 `eff_cap=24`）**，**缺失三通道各自保底名额进并集**（存在与论文二相同的 RRF 稀释风险），且**完全缺失公开文档近重复代表聚类去重** | 单通道高分真候选被 RRF 均摊稀释掉出 Top-24，或被同名/近似克隆副本占满评审窗口 |
| **环节 4A**<br>范围包含正交判别（M3.3 核心逻辑） | **功能范围包含** $\Omega_{\text{func}}(z) \subseteq \Omega_{\text{func}}(u)$ 与 **接口就绪/前置桥接需求** `bridge_status` 必须严格正交解耦：需要上游参数的精准核心工具仍是 `exact_match`，绝不应因缺上游参数而被降级到宽泛工具之后 | **【致命脱节 P4a — 逻辑反噬】** `m3_isomorphic_retriever.py:L118–125` 的 `map_counterexample_to_scope_relation` 把 **`if needs_bridge: return "partial_need_bridge"` 写在 `exact_match / contained_valid` 之前**！结合 `L54–61` 与 `L841` 严格词典序排序，导致多跳/多轮任务中**凡需要上游句柄的核心精准工具全部被系统性降级到 Tier 2**，反被无需参数的宽泛工具（Tier 3）挤出 Top-1/Top-8！ | **【镜像脱节 S4a — 桥接信号静默丢失】** `skill_retriever_m3.py:L79–87` 虽然先判 `exact_match / contained_valid`，却把结果压成了单标签，导致一个“功能完全包含（`exact_match`）但仍需前置转换（`needs_bridge=True`）”的技能被直接压成 `exact_match`；而 `skill_planner_m4.py:L396` 静态校验**只检查 `scope_relation == "partial_need_bridge"`**，使其 `missing_precondition` 被静态闭合器静默无视！ | 论文二因单标签耦合把**精准核心工具反噬降级**；论文三因单标签压缩把**精准工具的桥接缺口静默吞掉**——本质是同一个“功能包含 vs 接口就绪未正交解耦”根因 |
| **环节 4B**<br>批量范围核验配额挤压（M3.3 工程吞吐） | 拆解出的每个正交子任务均须获得充足的候选核验深度（至少 Top-8 去克隆候选），绝不能因为把所有子任务强塞进单次调用而导致真候选沦为未评审尾部沉底 | **【致命脱节 P4b — 2.75 候选挤压】** `m3_isomorphic_retriever.py:L341–351` & `m4_interface_composer.py:L678–688` 硬设 `capped_groups = merged_groups[:6]` 且 **`max_total_pairs = 24`**（V3.1.1 更是 22）：6–8 个子任务平均每节点仅审 **2.75～4 个候选**，第 7–8 节点直接不审！排第 4 位后的真工具全沦为 `unjudged_tail (Tier 0)`（`L806–809`），被前 3 位任一勉强过关的 `narrow_no_conflict (Tier 1)` 永久压死 | **【镜像脱节 S4b — 单次巨批隐式省略漏检】** `skill_planner_m4.py:L585–622` & `skill_retriever_m3.py:L355–368` 将 `__whole__`（18 候选）+ 最多 10+ 拆解子节点（各 10 候选，总计 80–120 对）强塞进**单次** `ask_json`（`max_tokens <= 4096`），依赖 `L471–492` 稀疏省略默认判 `disjoint_or_conflict`；子任务多时 27B 在后半段输出极易静默省略后排节点的真技能造成漏检 | **方法四的“先拆细消除 $O(1/\sqrt{M})$ 稀释”反过来撑爆了方法三的单次批评审窗**，拆得越细、每节点审得越浅，真目标被淹没在未审/省略尾部 |
| **环节 5A**<br>检索后真多分支演进树（M4 核心搜索） | 维护 $W = 2 \sim 3$ 条异质候选规划分支并行演进（`INSERT_PRE_BRIDGE / SPLIT / MERGE`），各分支独立完成二次定向检索绑定后，**并行进入闭合审计与剪枝**，仅在完整存活分支中择优 | **【致命脱节 P5a — 伪多分支提前砍单枝】** `m4_interface_composer.py:L1094` 在进入 `Closure Auditor` 与 `R_max=3` 递归扩展循环之前，执行 **`draft_pair = _pick_best_draft(...)` 把多路森林提前砍死成唯独 1 条草稿**！后续 `L1373–1374` 仅沿该单枝线性修补，其余分支永失审计与递归补检机会，彻底退化为**单路贪心搜索** | **【致命脱节 S5a — 演进/审计/终排因果倒置】** `skill_planner_m4.py:L69–100, L829–930` 把 **① 最终排序 `verified_relevant_ids`、② 提演进分支 `evolved_dags`、③ 静态闭合审计 `dag_closure_audits`** 揉进**同一次 Call 3**！此时新增桥接/拆细节点的二次 M3 检索（`L900–929`）**尚未执行**，模型在不知道新节点最终绑定了哪个真实技能、也不知道其 `fixed_inputs/outputs` 的情况下盲填 `dag_closure_audits`，且 `L701` 在二次检索前就提前锁死了 `Hit@1` 首位！且仅支持固定 `R_max=2` 无多跳递归 | **方法四核心“多分支检索反哺演进树 → 逐枝静态闭合 → 剪枝择优”沦为单枝贪心或盲猜闭合**，一旦初选单枝走偏便无力翻盘 |
| **环节 5B**<br>静态接口与状态双闭合剪枝（M4.3） | 依托固定数据契约 $(I_{\text{data}}, O_{\text{data}})$ 与先决状态契约 $(S_{\text{pre}}, S_{\text{post}})$ 在无环图上静态检验每一条边，彻底剪除成环、越权、显式/状态断链与交付物残缺分支，并将闭合核心+前置占满 Top-8 | **【脱节 P5b】** `m4_interface_composer.py:L185–418` 仅校验显式参数字符串对齐（`_keys_semantically_aligned`），缺失对 `precondition_states` 的确定性状态集合闭合；`L1711–1736` 被迫靠事后字符串打补丁从 `pre_pool_ranked` 捞只读伴随工具补位；`L1699–1704` 把 `primary_targets` 与 `selected_steps` 简单拼接，未按闭合 DAG 拓扑完备度做严格 Top-8 占位 | **【脱节 S5b】** `skill_planner_m4.py:L385–456` 静态输入校验只检查了节点级字符串 `"node:<id>"` 是否有任意非空 `fixed_outputs`，未核验**上游输出与下游输入/先决状态的实际契约匹配**；缺失独立的 `Closure Auditor` 角色与 2–3 跳输出驱动递归闭合 | 静态剪枝只能拦住粗糙语法断链，抓不住隐式先决状态断层，无法将全部必要前置依赖稳稳送入闭合集与 Top-8 |

> [!IMPORTANT]
> **体检核心结论**：两篇论文现有的瓶颈（例如 `ToolRet-Code/Web` 召回稀释与未审尾部沉底、`BFCL/API-Bank` 隐式前置被挤出 Top-8、`ToolHop` 多跳递归深度与单枝早敛、以及技能篇大库粗筛未用去偏契约与 Round-2 审计因果倒置），**几乎全部可直接追溯到上述 9 处“代码未严格落实方法三、四原意”的结构脱节**，而非需要给具体基准打特判补丁！


---

## 第二部分：严格落实方法三、四的统一协议与无超时工程架构

本部分针对第一部分定位出的全部 **9 处脱节（P1–P5b / S1–S5b）**，给出**100% 领域无关、跨工具与跨开放技能统一复用、严格控制单次延迟/token 与总预算、且与同预算强基线绝对公平对齐**的正式落地方案。

> [!CAUTION]
> **四项不可逾越的设计红线**：
> 1. **绝对领域无关**：禁止任何基准名称判断、领域专名白名单、接口前缀/后缀正则或人工修补词表；所有机制仅作用于抽象霍尔契约四元组、正交双轴判别关系与 DAG 拓扑结构。
> 2. **绝不超时与零静默截断**：面向远程 `Qwen3.6-27B`（并发 $\le 2$、`PromptBudgetManager <= 12,000 tok`），所有调用实控单次输入 $\le 8,000\text{ tok}$、输出 $\le 2,000\text{ tok}$，且必须具备显式覆盖完整性校验。
> 3. **严格调用硬封顶与绝对公平**：全链路严格封顶 **`max_llm_calls = 6`**（简单单步题 3–4 calls 早停，极难多跳 5–6 calls 封顶）；同实验全部强基线（论文二 `llm_rewrite_bge` / `bge_llm_rerank`、论文三 `equal_budget_iterative_rag_rerank`）严格同步放开至 `max_llm_calls = 6`、使用完全相同的嵌入模型与输入预算管理器。
> 4. **零浪费复用既有离线缓存**：严禁推倒重编 37,810 条工具缓存与 26,262 条技能索引，全面采用 v2 增量兼容与按需热补策略。

---

### 2.1 入口零额外调用的“事件解析 + 初始规划预检”与确定性图净化器（根治 P1 / S1）

#### 1. 升级事件解析数据结构与隐式先决推导
- **废除显式步骤限制**：移除 `task_event_parser.py:L42` 中压制隐式前置动作的限制表述，改为遵循新戴维森事件语义与中间状态见证 $S_{\text{mid}}$ 的前向-后向守恒拆解协议：
  - 每个初始规划子节点新增通用角色标签 `node_role ∈ {"core_action", "inferred_prereq"}` 与状态见证字段 `expected_witness: str`（描述该节点必须产出的数据实体或状态见证 $S_{\text{mid}}$）。
  - **因果守恒规则（领域无关）**：当某 `core_action` 依赖某个用户原始请求 $I_0$ 中**并未直接给出**的实体标识、外部上下文、或前置状态条件时，模型须显式在 DAG 上游补出 1 个抽象 `inferred_prereq` 节点并建立有向依赖边。
- **零额外调用的 `plan_precheck` 自检块**：在 Call 1 同一 JSON 输出末尾追加紧凑自检字段（约 80–110 tokens，不增加调用次数）：
  ```json
  "plan_precheck": {
    "acyclic": true,
    "all_deliverables_reachable": true,
    "constraint_inherited": true,
    "implicit_prereq_checked": true,
    "self_repair_note": ""
  }
  ```
- **节点粒度理性化与整句直通槽结构门控**：
  - 将初始单分支节点软上限收敛至 **$K_{\text{init}} \le 6$**（避免在初始拆解时过度碎片化冲爆评审配额；真正需要细分的复杂动作留待 M4 演进阶段由 `SPLIT` 算子按检索证据驱动展开）。
  - **纯结构门控直通槽**：论文二的 `#global_direct` 与论文三的 `__whole__` 整句槽，仅当主初始分支满足 **`len(core_action_nodes) <= 2`**（单步或极简两步任务）时，才并入 M3.3 核验批；当任务为多步组合（`>= 3` 个核心节点）时，整句槽仅作用于 M3.2 粗筛保底并集，**绝不挤占子任务的 M3.3 评审名额**。

#### 2. 零 LLM 开销的 `DeterministicPlanSanitizer`（确定性图净化器）
在 Call 1 返回后、进入 M3 检索前，论文二与论文三统一执行纯确定性图检验与净化（耗时 `< 1 ms`，0 LLM 调用）：
1. **无环性强制净化（Kahn 拓扑检验）**：检测全部初始分支 `initial_dags` 是否存在环路；若发现环路，依据依赖边方向确定性切断指向更早节点的回边并记录诊断标志 `plan_sanitized_cycle = True`；
2. **交付物汇节点可达性检查**：验证每条分支至少存在 1 个出度为 0 的汇节点且所有 `depends_on` 引用节点均存在，剔除悬空/重复边；
3. **全局副作用约束 $C$ 自动继承**：若解析出的全局约束 $C$ 含只读、不可修改或边界限制（来自请求自身的只读意图判定），确定性向下广播至全部子节点的 `local_constraints`，防止后续检索误选越权写操作；
4. **崩溃兜底**：仅当解析结果结构彻底为空（0 合法分支）时触发单次降级重解析（计入 6-call 预算）。

---

### 2.2 M3.1 双层霍尔状态-数据契约扩展、三通道保底与万级技能库轻量索引（根治 P2 / S2 / S2b / P3 / S3）

#### 1. 双层霍尔契约四元组（`DualLayerContract`，工具与技能统一 Schema）
把霍尔三元组 $\{I \wedge C\}\; u\; \{O \wedge G\}$ 中的前/后置条件从“平面参数名”升级为**显式数据流（Data Flow）与隐式状态流（State Flow）严格分离的双层契约**：

```json
{
  "contract_schema_version": 2,
  "abstract_G": "与领域无关的抽象操作本质（去品牌/专名）",
  "explicit_inputs": {
    "direct_user_inputs": ["可由用户请求直接提供的字面量/参数语义"],
    "required_upstream_inputs": ["必须由上游步骤产出的实体标识/结构化句柄"]
  },
  "precondition_states": [
    "调用前必须已确立的隐式环境/上下文/前置查询状态事件（0-3条极简短语，无则空列表）"
  ],
  "explicit_outputs": ["显式返回的数据字段/产物语义"],
  "postcondition_states": [
    "执行完成后确立或变更的环境/知识状态见证（0-3条极简短语，可满足下游 precondition_states）"
  ],
  "side_effect_level": "read_only | local_transform | external_mutation | destructive"
}
```

- **离线抽取铁律**：离线编译器仅基于该工具/技能自身的公开文档、参数 Schema 与说明段落客观抽取 `precondition_states` 与 `postcondition_states`；绝不注入任何基准列表或领域先验词典。
- **与旧永久缓存的零浪费增量兼容协议（Lazy Delta Enrichment）**：
  - 加载已生成的 v1 旧缓存（37,810 工具 / 26,262 技能）时，若缺失 `contract_schema_version >= 2`，将 `precondition_states` / `postcondition_states` 置为 `None`（语义为“尚未抽取”，区别于已确认无前置的 `[]`），绝不推倒全库重跑。
  - **两级无损补位**：
    1. **按需离线增量热补（可选）**：对每题进入 M3.2 候选池（仅约 15–30 个唯一候选）中状态字段为 `None` 的条目，可在离线预编译阶段或后台批量补抽 v2 状态字段并持久化写回磁盘缓存；
    2. **零额外调用运行时协同**：对于仍为 v1 缓存（字段为 `None`）的入池候选，在 Call 5 `Closure Auditor` 中附带其精简原文规格摘录（`raw_doc_excerpt <= 160 chars`，按字符截断不含任何关键词过滤），由独立审计员结合原文即时补足状态先决校验。

#### 2. 论文二/三初筛漏斗统一：规范签名去重 + 三通道保底并集（根治 P3 / S3）
- **升级规范签名去重（修复 `event_schema.py:L330–341` 并补齐论文三）**：
  - 废除易受固定前缀干扰的 `desc[:48]` 签名；改用公开元数据与规范契约生成领域无关指纹：
    $$\text{sig}(u) = \text{Hash}\big(\text{top6\_norm\_tokens}(\text{abstract\_G}(u)),\; \text{sorted\_norm}(\text{explicit\_inputs}(u)),\; \text{sorted\_norm}(\text{explicit\_outputs}(u))\big)$$
  - 在 M3.2 粗筛阶段按 $\text{sig}(u)$ 做近重复聚类，每簇仅选 1 个高分代表进入 M3.3 核验窗（其余同族项挂接至 `cluster_siblings` 字典），彻底消除克隆工具/重复技能挤爆评审窗。
- **三通道各自保底并集（论文三补齐）**：
  - 论文三 `skill_retriever_m3.py` 废除纯加法 RRF 截断，统一采用与论文二同构的三通道配额并集：
    $$\mathcal{P}(z) = \text{Top}_{q_1}(\text{ConcreteContract}) \;\cup\; \text{Top}_{q_2}(\text{AbstractIso\_G}) \;\cup\; \text{Top}_{q_3}(\text{LexicalBM25})$$
    其中每通道各自保底 $q_1 = q_2 = q_3 = 6$ 个去克隆独立代表，并集去重后按融合优先级截顶至 `pool_cap = 24`。

#### 3. 根治论文三大库初筛未用去偏重述（S2b 轻量离线双视图方案）
针对 `>600` 的超大规模技能库（如 `SRA 26,262`），彻底废除 `skill_retriever_m3.py:L544–550` 把 `vec_canon / vec_g_conc / vec_g_iso` 复制成裸 `vec_head` 的权宜做法，启用**两档零领域偏置的轻量索引机制**：
- **基础档（零 LLM 成本结构化去偏视图，离线耗时 < 30 秒）**：
  - 仅依赖通用文档结构解析（Markdown 标题、首段能力句、参数/输入输出列表块、动作-客体短语提取，剔除高频专名装饰与模板样板句），为全库每条技能确定性构造两份独立文本视图：`light_concrete_view`（聚焦能力+契约信号）与 `light_iso_view`（聚焦抽象动作算子结构），一次性用主编码器（`Qwen3-Embedding-0.6B`）编码落盘为真双视图矩阵。
- **进阶档（增量真编译回写索引）**：
  - 任何经 LLM 真编译过（v2 `DualLayerContract`）的技能，将其 `vec_g_conc` 与 `vec_g_iso` 持久化覆写进磁盘增量索引，使真实去偏契约在万级大库首关即永久生效。

---

### 2.3 M3.3 正交双轴判别代数 + 聚类极简矩阵微批核验（根治 P4a / S4a / P4b / S4b）

#### 1. 正交双轴判别代数（一箭双雕根治论文二降级反噬与论文三吞缺口）
对任意 `(子任务簇 z, 候选 u)`，彻底废除把“功能范围”与“是否需要桥接”揉在一起的单一 `scope_relation` 枚举，升级为严格正交的二元组判定：

$$\text{Judge}(z, u) = \big(\text{func\_scope\_rel} \in \mathcal{R}_{\text{func}},\quad \text{bridge\_status} \in \mathcal{B}_{\text{ready}},\quad \text{missing\_bridge\_spec}\big)$$

| 维度 | 取值集合与分档 | 严格语义定义（100% 领域无关） | 下游唯一消费方 |
| :--- | :--- | :--- | :--- |
| **轴 1：功能范围包含度**<br>`func_scope_rel` | `4: exact_match`<br>`3: contained_valid`<br>`2: partial_component`<br>`1: narrow_no_conflict`<br>`-1: disjoint_or_conflict` | 仅评估能力域包含关系 $\Omega_{\text{func}}(z)$ 与 $\Omega_{\text{func}}(u)$ 及副作用约束 $C$ 兼容性；**绝对禁止因缺少上游入参或先决状态而下调分档** | **主导 M3 候选排序与 Top-K 留存** |
| **轴 2：接口与状态就绪度**<br>`bridge_status` | `S: self_contained`<br>`I: needs_input_bridge`<br>`P: needs_state_prereq`<br>`B: needs_both` | 仅评估在当前已知供给 $(I_0, S_0)$ 下，调用 $u$ 前是否还缺失上游数据产出（`I`）、隐式先决状态事件（`P`）或两者皆缺（`B`） | **主导 M4 演进补桥与闭合缺口登记** |
| **缺口规格**<br>`missing_bridge_spec` | $\le 8$ 词极简短语（`S` 时为空串 `""`） | 点明所缺上游产物或先决状态的抽象语义，直接作为 M4 `INSERT_PRE_BRIDGE / INSERT_STATE_PREREQ` 的检索锚点 | **驱动 M4 二次定向 M3 检索** |

- **确定性双轴解耦消费规则**：
  1. **排序规则（彻底根治 P4a）**：M3 排序主键严格按 `func_scope_rel` 降序（`4 > 3 > 2 > 1 > -1`）；`bridge_status == "S"` 仅在**同一 `func_scope_rel` 档内**提供微弱平局加分（`+0.02`，绝不跨档）。因此，需要上游句柄的核心精准工具稳居 `Tier 4`，**绝不会被无需参数的宽泛工具（`Tier 3`）反超挤出 Top-1/Top-8**！
  2. **补桥触发规则（彻底根治 S4a）**：M4 演进器与闭合审计员不再检查旧标签 `"partial_need_bridge"`，而是**无论 `func_scope_rel` 是 `4`、`3` 还是 `2`，只要 `bridge_status != "S"`**，立即把 `missing_bridge_spec` 记为待闭合前置缺口并触发 M4 前置补桥！

#### 2. 打破“每节点 2.75 候选挤压”且 0 超时 / 0 静默省略的三步协同协议（根治 P4b / S4b）

```
初始 2 条分支 (6~12 原始节点)
  ──[Step 1: 跨分支向量语义归并 τ=0.88]──▶ 2~6 个正交功能簇 (每簇保底 8 个去克隆候选)
  ──[Step 2: 显式全覆盖紧凑矩阵协议]──▶ 48 对仅需 ~700 输出 tokens (零截断 + 100% 完整性校验)
  ──[Step 3: C>5 自动切 2 并发微批]────▶ 64 对分 2 批各 32 对并发跑 (零超时 + 零 unjudged_tail)
```

1. **Step 1：跨分支语义等价子任务归并（Semantic Node Clustering）**
   - 两条初始规划分支往往存在 50%–70% 语义高度等价的共享子任务；直接展开评审会白白消耗双倍配额。
   - 检索前对全部初始分支节点用同一主编码器计算 `subtask_emb` 余弦相似度：若两节点余弦相似度 $\ge \tau_{\text{merge}}$（建议 `0.88`）且副作用约束一致，归并进同一正交功能簇 `c_i`（同时对 `exact/contained` 语义无损）；原本 8–12 个原始节点压缩为 **$C \in [2, 6]$ 个正交功能簇**，核验结果再 1-to-$N$ 精准广播回映射的原分支节点。
2. **Step 2：单簇保底深度 + 显式全覆盖紧凑矩阵协议**
   - 保证**每个正交功能簇足额审查 `K_per_cluster = 8` 个去克隆候选**（彻底终结论文二 2.75 候选挤压与第 7–8 节点完全跳过）。
   - **紧凑矩阵 JSON 协议（输出省 ~68% Token，且消灭论文三稀疏省略盲区）**：
     - 每个候选 ID 必须显式落入 `"M"`（非冲突匹配列表）或 `"X"`（显式冲突/无关 ID 列表）之一，禁止模型自由跳过：
     ```json
     {
       "c1": {
         "M": [
           ["u12", 4, "I", "target entity handle"],
           ["u04", 3, "S", ""]
         ],
         "X": ["u01", "u07", "u19", "u22", "u31", "u45"]
       },
       "c2": {
         "M": [["u88", 4, "P", "active session state"]],
         "X": ["u03", "u09", "u14", "u25", "u33", "u41", "u52"]
       }
     }
     ```
     - **输出量精确核算**：单簇 8 候选仅耗 ~100–130 输出 tokens；4 簇（32 对）仅 ~480 tokens，5 簇（40 对）仅 ~600 tokens，远低于 `max_tokens = 1,800` 上限，27B 单次延迟 < 6 秒。
     - **显式完整性守护**：解析器自动计算每簇遗漏集合 $\Delta_c = U_c \setminus (M_c \cup X_c)$：若 $\Delta_c \neq \emptyset$，将遗漏项单独标记为 `omitted_unjudged`（绝不静默判为 `disjoint_or_conflict`）并记录诊断指标 `omitted_pair_rate`，若单簇遗漏过半则在余预算内对该单簇补核。
3. **Step 3：超长任务自适应双并发微批（Adaptive Micro-Batching）**
   - 当归并后 $C \le 5$（$\le 40$ 对）：单次 Call 2 完成全量核验（仅耗 1 次调用）；
   - 当极复杂任务 $C \in [6, 8]$（$48 \sim 64$ 对）：自动按每批 $\le 4$ 簇（$\le 32$ 对）拆为 2 个微批**并发**提交（满足远端并发 $\le 2$ 限制，墙钟耗时与单批相近，多计 1 次调用纳入 6-call 总额度），彻底消灭 `capped_groups[:6]` 与 `unjudged_tail` 沉底！

---

### 2.4 M4 真多分支演进树（$W = 2 \sim 3$）与森林级并行双层静态闭合剪枝（根治 P5a / S5a / P5b / S5b）

彻底废除论文二 `m4_interface_composer.py:L1094` 在审计前强砍单枝（`_pick_best_draft`）以及论文三 `skill_planner_m4.py:L829–930` 在二次检索前盲猜闭合审计的因果倒置。严格执行**“多分支并行演进 $\to$ 跨森林去重批量绑定 $\to$ 绑定后森林级并行双层闭合审计 $\to$ 静态剪枝与早停”**四阶段因果状态机：

```mermaid
flowchart TD
    S0["用户原始请求 + 全局约束 C"] --> C1["Call 1: 事件语义拆解 + 隐式先决推导 + plan_precheck (生成 W_init=2 异质初始分支)"]
    C1 --> SAN["零LLM 确定性图净化器 (Kahn无环 / 交付物可达 / 约束下传)"]
    SAN --> M32["M3.2 规范签名去重 + 三通道保底并集 + 跨分支等价节点聚类 (C=2..8簇)"]
    M32 --> C2["Call 2 [超长并发2b]: M3.3 正交双轴紧凑矩阵核验 (每簇保底 8 候选 -> func_scope_rel, bridge_status)"]
    C2 --> C3["Call 3: Multi-Branch Evolver (保持 W=2..3 异质分支, 施加桥接/拆并算子, 登记 new_subtasks)"]
    C3 --> GATE{"快路径判断: 全森林无 new_subtasks 且已有分支满足确定性双层闭合?"}
    GATE -- "是 (简单题省1~2 Calls)" --> C5
    GATE -- "否 (存在新增节点或未闭合缺口)" --> C4["Call 4: 跨全 W 条分支去重批量二次定向 M3 检索与正交核验 (真实绑定与双层契约完整回填)"]
    C4 --> C5["Call 5: Forest-Level Batch Closure Audit (独立审计员并列审查全森林: 数据闭合/状态闭合/副作用安全/交付物完备)"]
    C5 --> PRUNE{"是否 >=1 条分支实现双层 100% 闭合?"}
    PRUNE -- "是 (剪除全部残缺分支)" --> PICK["按组合效用 J_comp 择出最优闭合 DAG, 执行闭合驱动 Top-8 占位并早停输出 (4~5 Calls)"]
    PRUNE -- "否 且 calls_used < 6" --> C6["Call 6: Top-2 存活分支并行定点补桥 (池内零成本 prepend_prereqs + 跨2枝去重微批补检)"]
    C6 --> FINAL["最终双层闭合校验 + 静态剪枝 + 分离真拒选与软回退 -> 输出最优 DAG 与 Top-8 (6 Calls封顶)"]
    PRUNE -- "否 且 calls_used == 6" --> FINAL
```

#### 四个关键工程机制细则
1. **Call 3 多分支演进铁律（严禁单枝早敛）**：
   - 输入包含全部 $W_{\text{init}}=2$ 条初始分支、每个节点经 M3.3 正交核验后的 Top-3 候选及 `(func_scope_rel, bridge_status, missing_bridge_spec)`。
   - 模型必须输出 **$W \in [2, 3]$ 条结构异质的演进分支**（单步简单任务允许收敛至 1–2 条，多步或含 `bridge_status != "S"` 任务强制保留 $\ge 2$ 条异质分支，如“分支 A：精准核心 + 前置补桥”对照“分支 B：等价拆分组合或替代直达路径”）。
   - **禁止在 Call 3 内填写闭合审计结论或锁死最终排名**：Call 3 只负责结构演进与候选绑定提案，确保因果顺序绝对严密（根治论文三 S5a）。
2. **Call 4 跨全森林去重批量绑定（以 1 次调用喂饱全部 $W$ 条分支）**：
   - 收集全部 $W$ 条演进分支里新插入或待替换的 `new_subtasks`（例如分支 A 插入前置查询、分支 B 拆出 2 个子步骤），跨分支做等价去重（通常仅 2–5 个新节点），执行一次 M3.2 + M3.3 紧凑矩阵核验（仅耗 1 次调用），把真实命中的工具/技能 ID 及其 `DualLayerContract` 写回对应分支节点。
3. **Call 5 森林级并行双层闭合审计与剪枝（1 Call 并审全森林，彻底解决单枝早敛与伪闭合）**：
   - 先用确定性校验器对全部 $W$ 条已绑定分支做一次无环校验、参数名称集合对齐初检与先决状态初检，形成紧凑结构摘要（每条分支仅展示节点顺序、绑定 ID、`explicit_inputs/outputs`、`precondition_states/postcondition_states`、`raw_doc_excerpt`（仅 v1 缓存）与有向边，3 条分支合计输入 $\le 3,200\text{ tok}$）。
   - 独立 `Closure Auditor` 在 **同一次 Call 5** 中并行对全部 $W$ 条分支逐边给出布尔与缺口清单：
     - `data_closed: bool` + `unmet_data_inputs: [...]`
     - `state_closed: bool` + `unmet_precondition_states: [...]`
     - `constraint_safe: bool` + `violated_nodes: [...]`
     - `deliverable_complete: bool` + `missing_deliverables: [...]`
   - **硬剪枝与早停**：凡 `data_closed ∧ state_closed ∧ constraint_safe ∧ deliverable_complete == True` 的分支进入**闭合存活集 $\mathcal{F}_{\text{closed}}$**；只要 $\mathcal{F}_{\text{closed}} \neq \emptyset$，**立即剪除所有未闭合分支**，在 $\mathcal{F}_{\text{closed}}$ 中按组合效用函数
     $$J_{\text{comp}}(D) = \alpha \cdot \overline{\text{func\_scope}}(D) + \beta \cdot \text{Cov}_{\text{deliv}}(D) - \gamma \cdot \frac{|V(D)|}{K_{\max}}$$
     （其中 $\overline{\text{func\_scope}}(D)$ 为节点平均功能包含档位，$\alpha=1.0, \beta=0.35, \gamma=0.05$）择出唯一最优 DAG $D^*$ 并早停输出。
4. **Call 6 多跳并行补桥 + 闭合驱动 Top-8 严格占位协议**：
   - 仅当 $\mathcal{F}_{\text{closed}} = \emptyset$ 且尚有预算（`calls_used < 6`）时触发 Call 6：保留缺口数最少、平均 `func_scope_rel` 最高的 Top-$W_{\text{beam}}=2$ 条分支，先零成本检查既有高分候选池中是否存在某候选的 `explicit_outputs / postcondition_states` 能直接闭合当前缺口（直接施加 `prepend_prereqs`），仅对池内仍缺失的缺口跨 2 枝去重合并为 1 次微型 M3.2+M3.3 补检；回填后做确定性双层复验与最终剪枝。
   - **真拒选（Abstention）与软回退分离**：仅当全部 $W$ 条分支均无任何核心动作获得 `func_scope_rel >= 2` 且 `Closure Auditor` 明确标注 `domain_unsolvable = true` 时返回空集拒选；若核心能力命中仅存在轻微状态/命名不确定性，走最优软回退分支绝不误杀。
   - **闭合驱动 Top-8 占位顺序（废除 `L1711–1736` 字符串捞词补丁）**：
     1. **Rank 1（`Hit@1` 锚点）**：最优分支 $D^*$ 的**主目标核心汇节点**（单步任务即唯一核心单元；多步任务即承担主交付的核心动作单元，防止把低级前置工具误放第 1 位拖累 `Hit@1`）；
     2. **Rank 2 ~ $|V(D^*)|$（闭合完备区）**：按 `其他 core_action 节点 → 显式数据前置节点 → 先决状态前置节点` 顺序将 $D^*$ 的全部闭合节点无遗漏填入，确保整个闭合 DAG 的完整依赖链 100% 落在 Top-8 之内；
     3. **Rank $|V(D^*)|+1$ ~ 8（次优闭合保险区）**：先从次优闭合存活分支（或次优高分分支）补充尚未入选的高 `func_scope_rel` 独立代表，最后再按 M3.3 双轴排序补齐，且全程按规范签名去克隆。

---

### 2.5 6-Call 预算 / Token / 超时硬账本与强基线绝对公平对齐表

#### 1. 逐 Call 预算与延迟控制账本（面向 `Qwen3.6-27B`，`PromptBudgetManager = 12,000`）

| 调用序号 | 角色与职责 | 触发条件 | 输入预算上限 | 输出预算上限 | 预估耗时 | 简单题 | 常规多跳 | 极端3跳/超长 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Call 1** | 事件拆解 + 隐式先决 + `plan_precheck` ($W_{\text{init}}=2$) | 必选 | $\le 2,200$ tok | $\le 1,200$ tok | ~5s | 计 1 | 计 1 | 计 1 |
| **Call 2** | M3.3 正交双轴紧凑矩阵核验（$\le 5$ 簇，$\le 40$ 对） | 必选 | $\le 6,500$ tok | $\le 1,600$ tok | ~6s | 计 1 | 计 1 | 计 1 |
| **Call 2b** | 超长任务并发第 2 微批（仅当 $C \ge 6$ 簇） | 条件触发 | $\le 6,000$ tok | $\le 1,400$ tok | 并发 +1s | 跳过 | 跳过 | 计 1（可选） |
| **Call 3** | Multi-Branch Evolver（并行维护 $W=2\sim 3$ 异质分支） | 必选 | $\le 5,500$ tok | $\le 1,500$ tok | ~6s | 计 1 | 计 1 | 计 1 |
| **Call 4** | 跨全森林去重批量二次定向 M3.3 绑定 | 有新增节点或未闭合桥接 | $\le 5,000$ tok | $\le 1,200$ tok | ~5s | 跳过 | 计 1 | 计 1 |
| **Call 5** | Forest-Level Batch Closure Audit（并审全森林双层闭合） | 必选 | $\le 4,500$ tok | $\le 1,200$ tok | ~5s | 计 1 | 计 1 | 计 1 |
| **Call 6** | Top-2 存活分支并行定点补桥 + 最终静态剪枝 | 全未闭合且 `calls < 6` | $\le 4,500$ tok | $\le 1,200$ tok | ~5s | 跳过 | 早停跳过 | 计 1（封顶） |
| **合计** | **硬上限 `max_llm_calls = 6`** | **动态自适应早停** | 单次 $\le 6,500$（留 45% 安全裕度） | 单次 $\le 1,600$（0 截断） | **16–32s** | **4 calls** | **5 calls** | **6 calls** |

> [!TIP]
> **为什么彻底消灭了超时与截断？**
> 相比旧版把 80–120 对塞进单次 `4096 max_tokens` 导致生成拖垮/静默省略，本架构通过**节点聚类 + 紧凑矩阵编码 + 森林级一次批审**，把单次输入死死锁在 `6,500 tok` 以内、输出锁在 `1,600 tok` 以内，即便跑满 6 calls 也能做到 `timeout_rate = 0%`、`omitted_pair_rate ≈ 0%`。

#### 2. 与同预算强基线的六维绝对公平对齐证明

| 公平维度 | 我们的方法（论文二 V4.1/V5.0 & 论文三 v2） | 论文二双强基线（`llm_rewrite_bge` / `bge_llm_rerank`） | 论文三同预算强基线（`equal_budget_iterative_rag_rerank`） |
| :--- | :---: | :---: | :---: |
| **推理大模型** | `Qwen3.6-27B`（同 endpoint/温度/seed） | 完全相同 | 完全相同 |
| **主向量编码器** | `Qwen3-Embedding-0.6B` | 完全相同 | 完全相同 |
| **单题最大 LLM 调用数** | **`max_llm_calls = 6`** | **同步提升至 `max_llm_calls = 6`**（允许最多 3 轮改写 + 3 轮深重排/精筛） | **同步提升至 `max_llm_calls = 6`**（允许最多 3 轮迭代扩展 + 3 轮批重排） |
| **单次输入预算上限** | `PromptBudgetManager <= 12,000 tok` | 完全相同 | 完全相同 |
| **离线资产与数据隔离** | 仅读各基准公开工具/技能元数据，零测试集调参 | 完全相同 | 完全相同 |
| **领域特判/人工词表** | **0 条** | **0 条** | **0 条** |

---

## 第三部分：凝练三大通用底层科学问题与可复用理论模块（赋能论文二 & 论文三）

回到用户的核心要求——**“先把方法三、四真正修透，再把两篇论文面临的共同深层病灶抽象成领域无关的通用底层科学问题与理论模块，同源赋能两篇顶会论文”**。上述 9 处脱节背后，实则是开放世界工具与技能组合检索领域共同面临的 **3 个根本性底层科学问题**。

### 3.1 通用模块一览：问题 $\to$ 理论机理 $\to$ 双边复用矩阵

| 底层科学问题 | 共性病灶根因 | 凝练出的通用可复用理论模块 | 论文二（工具篇）收益点 | 论文三（技能篇）收益点 | 独立消融开关 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **问题 1：功能等价性与接口就绪性的耦合偏置** | 把“能不能干（能力范围包含）”和“现在缺不缺前置（接口就绪度）”压进一维单标签，导致降级反噬（P4a）或静默吞缺口（S4a） | **模块 1：`OCRJ`**<br>*Orthogonal Capability–Readiness Judge*<br>（正交双轴契约判别器） | 多跳/有参核心工具稳居 `exact_match`，不再被宽泛无参工具挤出 Top-1/Top-8 | `exact_match` 技能的隐式前置桥接需求不再被静默丢失，精准触发 M4 补桥 | `--disable-ocrj`（退化为单标签排序） |
| **问题 2：隐式状态先决条件引发的静态假闭合陷阱** | 传统静态闭合仅校验显式参数名（Data-Flow），对文档中的隐式环境/会话/查询前置状态（State-Flow）天生盲视 | **模块 2：`D-SCA`**<br>*Dual-Layer Data-and-State Closure Auditor*<br>（双层霍尔状态-数据闭合校验器） | 彻底消灭 BFCL/API-Bank 漏只读前置/状态准备工具现象，移除事后字符串捞词补丁 | 解决开放技能链中隐式前置依赖技能漏检，且严格在真实绑定完成后执行审计（根治 S5a 因果倒置） | `--disable-dsca-state`（退化为仅显式参数闭合） |
| **问题 3：预算受限下的评审配额稀释与单路早敛博弈** | 拆细消稀释却撑爆单次核验窗（P4b 2.75 挤压 / S4b 省略漏检）；检索前硬砍成单枝导致贪心早敛（P5a） | **模块 3：`CMB-FBS`**<br>*Clustered Micro-Batch & Forest-Level Beam Search*<br>（聚类微批核验与森林级并行束搜索状态机） | 消灭 `unjudged_tail` 沉底（ToolRet-Code/Web 大幅提 Recall）+ 多分支挽救多跳（ToolHop） | 消灭百对单批静默省略 + 万级库真双视图保底初筛 + 多轮多分支闭环（SRA/SkillBench） | `--beam-width=1`（单枝对照）<br>`--disable-cmb-matrix`（旧批核验对照） |

---

### 3.2 三大通用理论模块形式化定义（可直接入论文 Method 章节）

#### 模块 1：正交双轴契约判别器（OCRJ: Orthogonal Capability–Readiness Judge）
- **科学洞察**：在多步工具与技能检索中，子任务 $z$ 与候选单元 $u$ 之间存在两个物理上相互独立的维度——**能力包含关系（Capability Containment）**与**上下文就绪关系（Contextual Readiness）**。单标度打分或单标签分类必然在“保留需上游输入的高精准工具”与“显式标记需补桥缺口”之间产生结构性冲突。
- **形式化机制**：将判别器值域定义在正交乘积空间 $\mathcal{Y} = \mathcal{R}_{\text{func}} \times \mathcal{B}_{\text{ready}}$ 上，并通过两个解耦投影算子服务下游不同阶段：
  $$\Pi_{\text{rank}}(z, u) = \big(\mathcal{R}_{\text{func}}(z,u),\; \epsilon \cdot \mathbb{I}[\mathcal{B}_{\text{ready}}(z,u)=\text{self\_contained}]\big),\quad 0 < \epsilon \ll 1$$
  $$\Pi_{\text{evolve}}(z, u) = \mathbb{I}\big[\mathcal{R}_{\text{func}}(z,u) \ge 2 \;\wedge\; \mathcal{B}_{\text{ready}}(z,u) \neq \text{self\_contained}\big] \implies \text{EmitGap}\big(\text{missing\_bridge\_spec}\big)$$
- **理论保证**：任何具备精确核心能力但依赖上游句柄的单元，其排序秩严格主导所有能力更宽泛的弱匹配单元；同时其桥接缺口以概率 1 无损传递给组合演进层。

#### 模块 2：双层霍尔状态-数据闭合校验器（D-SCA: Dual-Layer Data-and-State Closure Auditor）
- **科学洞察**：仅基于显式签名 $(I_{\text{data}}, O_{\text{data}})$ 的静态类型检查在真实软件工具与开放技能生态中是不完备的——大量必要前置动作通过共享环境/会话/存在性状态传递约束而非函数参数。
- **形式化机制**：将每个候选单元 $u$ 离线规范化为扩展双层霍尔契约 $\mathcal{H}(u) = \langle I_{\text{data}}^{\text{user}}, I_{\text{data}}^{\text{up}}, S_{\text{pre}}, O_{\text{data}}, S_{\text{post}}, C_{\text{se}}\rangle$。给定已完成真实节点绑定的候选规划有向无环图 $D = (V, E)$，定义**双层强闭合判据** $\text{Closed}_{\text{dual}}(D)$：
  $$\text{Closed}_{\text{dual}}(D) \iff \text{DAG}(D) \;\wedge\; \forall v \in V:\Big( I_{\text{data}}^{\text{up}}(v) \subseteq I_0 \cup \bigcup_{p \in \text{Anc}_D(v)} O_{\text{data}}(p) \;\wedge\; S_{\text{pre}}(v) \models S_0 \cup \bigcup_{p \in \text{Anc}_D(v)} S_{\text{post}}(p) \;\wedge\; \text{Safe}(v, C) \Big) \;\wedge\; G_{\text{final}} \subseteq \bigcup_{v \in \text{Sink}(D)} \big(O_{\text{data}}(v) \cup S_{\text{post}}(v)\big)$$
- **工程与公平性**：严格在所有节点完成真实检索绑定之后由独立 `Closure Auditor` 执行（根治因果倒置），并对 v1 旧缓存具备零重编按需兼容能力。

#### 模块 3：聚类微批核验与森林级并行束搜索状态机（CMB-FBS: Clustered Micro-Batch & Forest-Level Beam Search）
- **科学洞察**：面向有限 LLM 调用预算 $B$（如 $B=6$）与有限单次生成窗，组合检索存在“分解粒度 $M$ 越大 $\to$ 语义稀释越小，但单次核验配额越被稀释”的内生博弈，以及“提前截枝降低开销 $\to$ 单路贪心早敛无法自救”的搜索陷阱。
- **形式化机制**：
  1. **语义簇压缩与显式全覆盖微批（CMB）**：在检索前通过跨分支节点聚类将有效核验任务数由 $\sum_{b=1}^W |V(D_b)|$ 压缩为正交簇数 $C$，配合显式全覆盖紧凑矩阵协议（每簇配额保底 $K=8$，冲突项仅列 ID 集合），在固定输出窗内将有效深度吞吐提升 2.5–3 倍并实现 100% 漏检可观测；
  2. **森林级并行束演进与一次批审剪枝（FBS）**：维持束宽 $W \in [2, 3]$ 的异质候选分支森林并行演进，利用“跨全森林去重一次绑定（Call 4）+ 全森林并列一次双层审计（Call 5）”的**批摊销（Batch Amortization）**设计，在仅消耗 5–6 次总调用的严格预算下，完整实现真多分支探索、静态闭合剪枝与早停。

---

### 3.3 双边精准落地施工清单与过程监控规格（下一代版本蓝图）

> [!IMPORTANT]
> **当前在途运行保护令**：本清单**严禁中断**正在运行的论文二 V4.0（`s2_v400_dev_fold_a`）与论文三 S5；待当前对照轮次跑出完整基线与诊断日志后，由 `@m3m4-a100`（落地论文二 **V4.1/V5.0**）与 `@m3m4-skills`（落地论文三 **v2**）按本清单施工，并交由独立 G0 源码审计后方可放行评测。

#### 1. 共享核心抽象 + 论文二 / 论文三逐文件改造清单

| 目标分支与文件 | 精确改造项 | 对应根治的脱节 |
| :--- | :--- | :--- |
| **共享通用模块（建议新建轻量化纯 Python 库，双边同源引用）**<br>`shared_m3m4_core/` | ① `ocrj_protocol.py`：正交双轴数据结构、紧凑矩阵 Prompt 模板、显式全覆盖解析器与确定性排序/触发投影算子；<br>② `plan_sanitizer.py`：零 LLM 确定性 Kahn 无环净化、交付物可达校验与副作用下传；<br>③ `dual_closure_schema.py`：双层霍尔契约 v2 Schema、规范签名哈希、v1 缓存增量兼容适配与森林级闭合评分函数 $J_{\text{comp}}$ | P1/S1、P2/S2、P4a/S4a、P4b/S4b、P5b/S5b |
| **论文二 — `task_event_parser.py`** | 放开 `L42` 隐式先决推导，新增 `node_role` / `expected_witness` / `plan_precheck`；单分支初始节点上限回理至 6；接入 `DeterministicPlanSanitizer`；对 `#global_direct` 加 `len(core_action_nodes) <= 2` 纯结构门控 | P1、P3 |
| **论文二 — `event_schema.py`** | 升级 `DualLayerContract`（增加 `precondition_states` / `postcondition_states` 与 `contract_schema_version=2`）；保留 v1 旧缓存零推倒增量兼容；升级规范签名去重（废除 `desc[:48]` 硬截断） | P2、P3 |
| **论文二 — `m3_isomorphic_retriever.py`** | 彻底删除 `L118–125` 将 `needs_bridge` 写在 `exact_match` 之前的降级反噬逻辑，接入 `OCRJ` 正交双轴判别与排序；接入跨分支节点聚类 + 紧凑矩阵微批核验（每簇保底 8 候选、超 5 簇自动双并发微批，彻底移除 `capped_groups[:6]` 与 `max_total_pairs=24`） | P4a、P4b |
| **论文二 — `m4_interface_composer.py`** | 彻底废除 `L1094` `_pick_best_draft` 提前砍单枝；升级为 `CMB-FBS` 四阶段状态机（$W=2\sim 3$ 并行演进 $\to$ Call 4 跨森林去重批绑定 $\to$ Call 5 森林级 `D-SCA` 并行批审剪枝 $\to$ 按需 Call 6 Top-2 并行定点补桥）；废除 `L1711–1736` 字符串补丁，改用闭合驱动 Top-8 严格占位；同步确认双强基线 `max_llm_calls = 6` | P5a、P5b |
| **论文三 — `skill_compiler.py`** | 升级 `DualLayerContract` v2 契约抽取（分离 `direct_user_inputs / required_upstream_inputs / precondition_states / postcondition_states`）；兼容旧缓存；提供零 LLM 成本结构化去偏摘要视图供万级技能库离线真双视图编码 | S2、S2b |
| **论文三 — `skill_retriever_m3.py`** | 废除 `L544–550` 大库裸头复制，接入结构化双视图矩阵 + 增量真编译回写索引；补齐三通道保底并集与规范签名去克隆；废除 `L79–87` 单标签压缩与 `L471–492` 稀疏省略默认冲突，接入 `OCRJ` + 紧凑矩阵微批核验（`__whole__` 加 `<=2` 核心节点结构门控） | S2b、S3、S4a、S4b |
| **论文三 — `skill_planner_m4.py`** | 接入 `plan_precheck` + `DeterministicPlanSanitizer`；**彻底拆开 Call 3 的因果倒置**（废除在二次检索前盲填 `dag_closure_audits` 与 `L701` 提前锁死首位）；接入 `CMB-FBS` 真多分支演进（$W=2\sim 3$）+ Call 4 跨森林绑定 + Call 5 独立 `D-SCA` 森林级批审剪枝 + 按需 Call 6 第二轮定点补桥；同步强基线 `max_llm_calls = 6` | S1、S4a、S5a、S5b |

#### 2. 必采诊断过程指标表（用于定量验收 9 处脱节彻底清零）

每次 dev 评测除主任务指标（`Recall@8 / Hit@1 / NDCG@8 / Exact-DAG`）外，必须在结果汇总 JSON 中自动落盘以下 **7 项机理验证指标**：

| 过程诊断指标 | 计算定义 | 预期健康阈值（验收标准） | 直接验证修复的脱节 |
| :--- | :--- | :---: | :---: |
| `unjudged_tail_rate` | 真目标工具/技能进入初筛池但落入未评审尾部（Tier 0）的比例 | **`< 1.0%`**（旧版论文二高发） | P4b（2.75 挤压） |
| `omitted_pair_rate` | M3.3 核验中被模型静默遗漏（既不在 `M` 也不在 `X`）的候选对占比 | **`< 0.5%`**（旧版论文三高发） | S4b（巨批省略） |
| `exact_match_bridge_demotion_rate` | 被判 `exact_match` 且 `bridge_status != S` 的真目标被 `contained_valid` 压在后面的比例 | **`= 0.0%`**（代数保证恒为 0） | P4a（反噬降级） |
| `bridge_signal_pass_rate` | `exact_match/contained_valid` 且需前置桥接的节点成功触发 M4 缺口登记的比例 | **`= 100.0%`** | S4a（信号丢失） |
| `multi_branch_audit_rate` | 多步任务中真正有 $\ge 2$ 条已绑定完整分支进入 Call 5 闭合审计的比例 | **`>= 85%`**（旧版论文二为 `0%`） | P5a、S5a |
| `binding_before_audit_rate` | Call 5 闭合审计时所有新增节点均已完成真实 M3 绑定与契约回填的比例 | **`= 100.0%`**（旧版论文三为 `0%`） | S5a（因果倒置） |
| `timeout_and_truncation_rate` | 任意 LLM 调用发生超时或 JSON 截断修复的比例 | **`< 0.5%`**，单题均调用 $\le 5.2$ | 2.5 预算硬账本 |

#### 3. 独立 G0 代码审计四项必查核对项
1. **红线零违规**：全局 `grep` 确认零 benchmark 名称分支、零领域/接口名词表、零字符串前缀/后缀特判捞词、零测试集路径引用；
2. **因果零倒置**：代码级确认 Call 4 二次绑定严格发生在 Call 5 `Closure Auditor` 之前，且 `_pick_best_draft` 提前砍单枝代码已彻底删除；
3. **双轴零耦合**：单元测试验证 `(exact_match, needs_input_bridge)` 排序严格高于 `(contained_valid, self_contained)`，且前者 100% 触发 M4 桥接缺口登记；
4. **强基线绝对公平**：主跑脚本核对实验组与同预算强基线的 `max_llm_calls = 6`、主编码器名称、推理模型地址、温度参数与 `PromptBudgetManager = 12,000` 完全一致。
