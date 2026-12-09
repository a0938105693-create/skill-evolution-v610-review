# 论文一 V9.3「可规划泛化（Plannable Generalization）」增量设计规范

- **版本与代码基底**：基于无损复制的 `unified_core_v93/`（原 `unified_core_v90/` 与 `exp_unified_alfworld_v90/` **永久只读锁死，零改动**）
- **适用范围**：论文一（M1 技能自演化 + M2 失败归因微调）跨三环境统一收官底座（ALFWorld、ScienceWorld、AppWorld）
- **受众**：`@m1m2-engine`（核心引擎编码）、`@v81-engine`（跨环境公平适配器接入）、`@audit-verifier`（G0 事前静态与防作弊审计）、`@coordinator`（统筹放行）
- **核心定位**：保留 V9.0–V9.2 全部稳健防作弊与零遗忘不变量，引入**「Phase 1 纯训练集全局先验蓝图规划 → Phase 2 两波满载并行探索与后验双校准」**机制，把原先“被动随缘遇到什么题才泛化什么”升级为“先看公开训练集全局结构规划目录树，再高并发实证探索 + 后验补点/实证分裂 + 异构探针组装复合工作流”的**可规划泛化**体系。

---

## 1. 不可逾越的红线锁（G0 否决条款）

以下红线写死为代码级断言与 G0 静态审核一票否决项，**任何优化均不得妥协**：

1. **零历史资产漂移**：严禁修改 `unified_core_v90/` 与 `exp_unified_alfworld_v90/` 任意文件；所有新增与增量改动仅落盘在 `unified_core_v93/`。
2. **100% 领域无关（0 硬编码词表）**：`unified_core_v93/` 全目录禁止出现任何特定环境的实体名、容器名、道具名、API 路径、命令动词白名单或 `if env == "alfworld" / "scienceworld" / "appworld"` 策略分叉。一切环境语法细节必须通过 `EnvAdapter` 公开契约传入。
3. **100% 零数据泄露（严格仅读 `train`）**：
   - Phase 1 蓝图规划与 Phase 2 所有探针采样，**严格只允许消费 `allowed_train_ids` 范围内的公开任务文本**，双重断言 `tid in allowed_train_ids`（`dev`/`test` 集合 0 触碰、0 预解析、0 统计频次）。
   - 严禁读取任何环境的真值轨迹、隐藏评测脚本或未完结前偷调评分器（如 ScienceWorld 的 `gold_action_path`、AppWorld 评估终结前的 `world.evaluate()`）。
4. **测试期绝对公平对称**：`P8_ACTOR_STEP_SYSTEM` 永久 0 改动；评估阶段 5 条对比臂共享完全一致的模型、步数预算、温度/随机种子与无提示执行接口，绝不向模型泄露内部诊断或环境隐藏状态。
5. **官方胜负硬裁判与零遗忘底线**：
   - 任何正式入库主超图 `H_lib` 并记入 `verified_task_ids` 的任务，必须 100% 通过完整官方评测步数（默认 50 步或对应环境统一预算）且 `env.won == True`；非末段早停切片（`stop_after_stage_idx`）仅可作为预筛证据，**绝不可冒充整题胜利**写进 `verified_task_ids`。
   - **保留最小影响域门禁 B**（见第 4.1 节），`L0` 不可变只读，历史 `verified_task_ids` 零删减，门禁 B **零基线豁免**，新提交必须满足全局 `half_overlap_rate == 0.0`。
   - **严禁无锚放开 `slot3.predicate`**（见第 4.2 节）；**严禁单轨脑补工作流泛化**（见第 3.4 节）。

---

## 2. Phase 1：全局先验技能蓝图规划器（`unified_core_v93/blueprint_planner.py`）

### 2.1 设计动机与边界

在原有流水线中，演化器逐批扫描训练题，直到偶然攒够足够样本才被动泛化，且探针数量硬编码为 `pos_probes = 3`，对子类高度异构的高扇出底层原子容易欠覆盖，对低扇出偏门谓词又浪费预算。

Phase 1 新增**零环境交互**的 `BlueprintPlanner`：在任何环境启动执行前，直接复用 `FullTrainInvertedIndex` 中**仅针对 `allowed_train_ids`** 完成的六槽语义拆解结果，通过确定性结构聚合生成一棵**全局先验技能目录蓝图树（`GlobalSkillBlueprint`）**，用以指导 Phase 2 的 Wave 1 / Wave 2 并行探索顺序、探针预算与工作流组装目标。

### 2.2 核心数据结构规格

```python
@dataclass
class AtomicBlueprintFamily:
    family_id: str                        # 确定性键: f"af:{env_domain}:{canon_predicate}"
    env_domain: str
    canon_predicate: str                  # 经 Algo 2 predicates_equivalent 归一化后的规范谓词（0 LLM 缓存优先）
    alias_predicates: List[str]           # 同义谓词成员列表（用于倒排召回，绝不跨异义动词）
    train_task_ids: List[str]             # 严格子集: set(train_task_ids) <= allowed_train_ids
    slot_subcat_diversity: Dict[str, int] # 各可泛化槽位去重范围格子类数 D_sub(slot_key)
    primary_expand_slot: str              # 从 EXPANDABLE_SLOT_PRIORITY 选出非空多样性最高的可泛化槽位（严禁 slot3）
    diversity_score: int                  # 主泛化槽位去重子类数 D_sub（用于动态计算探针配额）
    target_pos_probes: int                # 动态分配的正探针配额（见 2.3 公式）
    fanout_workflow_count: int            # 被多少个工作流骨架引用（高扇出优先探索）
    priority_score: float                 # 探索调度优先级分数
    origin: str = "prior_train_blueprint" # "prior_train_blueprint" | "posterior_m2_macro_insert" | "posterior_empirical_split"
    parent_family_id: Optional[str] = None
    status: str = "planned"               # planned | exploring | promoted | split | insufficient_anchors
    anchor_probe_ids: List[str] = field(default_factory=list) # 按子类轮转预选的异构训练锚点任务

@dataclass
class WorkflowBlueprintSkeleton:
    skeleton_id: str                      # 确定性哈希: f"wf_skel:{sha1(outer_control + canon_callee_pols)[:12]}"
    env_domain: str
    outer_control: Tuple[str, int]        # (outer_control.type, outer_control.count)
    canon_callee_predicates: List[str]    # 各子阶段归一化后的规范谓词序列
    required_family_ids: List[str]        # 依赖的底层 AtomicBlueprintFamily.family_id 列表
    train_task_ids: List[str]             # 严格子集 <= allowed_train_ids
    slot_diversity: int                   # 整任务 slot5.object 去重取值/子类数
    status: str = "planned"               # planned | waiting_atoms | ready_wave2 | promoted | insufficient_anchors

@dataclass
class GlobalSkillBlueprint:
    env_domain: str
    train_task_count: int
    allowed_train_ids_sha256: str         # 审计指纹：证明仅读 allowed_train_ids
    atomic_families: Dict[str, AtomicBlueprintFamily]
    workflow_skeletons: Dict[str, WorkflowBlueprintSkeleton]
    wave1_queue: List[str]                # 按 priority_score 降序排列的 atomic family_id
    wave2_queue: List[str]                # 按 train_task_ids 频次降序排列的 skeleton_id
    dynamic_insert_log: List[Dict[str, Any]] = field(default_factory=list)
    empirical_split_log: List[Dict[str, Any]] = field(default_factory=list)
```

### 2.3 确定性聚合与动态 `pos_probes = 6~8` 配额公式

1. **输入强制隔离校验**：
   ```python
   def build_global_blueprint(
       train_index: FullTrainInvertedIndex,
       allowed_train_ids: Set[str],
       H_lib: SkillHypergraph,
       scope_lattice: Optional[ScopeLattice] = None,
       min_pos_probes: int = 6,
       max_pos_probes: int = 8,
   ) -> GlobalSkillBlueprint:
   ```
   - 入口硬断言：`assert allowed_train_ids and set(train_index.entries.keys()).issubset(allowed_train_ids)`；若存在任何越界 `tid`，立即 `raise ValueError("blueprint_data_leak_violation")`。
   - 全程**不实例化任何环境对象**、**不调用 `env.step()`**。
2. **原子族与工作流骨架聚合（复用 `predicates_equivalent` 缓存）**：
   - 遍历 `train_index.entries` 的全部 `subtask_records`：通过现有 `predicates_equivalent(p1, p2, H_lib=H_lib, allow_llm=False)`（零新增硬编码词表）建立并查集，将同义谓词归一化到字典序最小的代表 `canon_predicate`，构建 `AtomicBlueprintFamily`。
   - 遍历 `train_index.entries` 的整任务阶段序列，构造与 `batch_evolver.py:L1403` 完全同口径的规范骨架键 `(outer_control, [canon_pred(z) for z in subtasks])`，聚合为 `WorkflowBlueprintSkeleton`，并反填各底层 `AtomicBlueprintFamily.fanout_workflow_count`。
3. **动态探针配额 `target_pos_probes` 计算（替代原硬编码 `3`）**：
   - 对每个 `AtomicBlueprintFamily`，在允许泛化的槽位集合 `EXPANDABLE_SLOT_PRIORITY`（`slot5.object`, `slot6.target_or_destination`, `slot6.instrument_or_tool`, `slot4.obj_attr_pred`, `slot2.adverbial`——**严格排除 `slot3.predicate`**）中统计训练集去重范围格子类数 $D_{\text{sub}}$（无范围格时退化为去重规范化值数），取多样性最高的槽位为 `primary_expand_slot`。
   - 动态探针配额：
     $$N_{\text{raw}} = \mathrm{clamp}\!\left(4 + \left\lceil \frac{D_{\text{sub}}}{2} \right\rceil,\; \text{min\_pos\_probes}=6,\; \text{max\_pos\_probes}=8\right)$$
     $$\text{target\_pos\_probes} = \min\!\Big(N_{\text{raw}},\; \max\big(0,\; |\text{heterogeneous\_train\_anchors}| - 1\big)\Big)$$
     - 当训练集某原子族子类多样性高（$D_{\text{sub}} \ge 4$）且可用异构训练锚点充足时，自动分配 **$6 \sim 8$ 个跨子类异构探针**（按子类轮转 `round-robin` 采样，保证单次归纳同时见到尽可能多不同子类，大幅减少后期补洞回放）；
     - 当该族在训练集中总共只有少数异构样本（例如 $< 6$ 个）时，自动按真实可用训练锚点数自然封顶，**绝不编造合成探针**；当可用独立样本 $< 2$ 时标记 `status="insufficient_anchors"`（仍可正常产 `L0`，不强行无锚泛化）。
4. **Wave 1 优先级排序**：
   $$\text{priority\_score} = 2.0 \cdot \text{fanout\_workflow\_count} + 1.0 \cdot \log_2(1 + |\text{train\_task\_ids}|) + 0.5 \cdot D_{\text{sub}}$$
   确保被最多复合工作流共享、覆盖最广的高扇出底层原子（如通用获取/定位/前置鉴权/交互原子）最先在 Wave 1 完成泛化与认证。

---

## 3. Phase 2：两波满载并行探索与后验双校准

Phase 2 将原先混杂的探索-泛化流程清晰解耦为 **Wave 1（底层原子并行探索 + 后验双校准）** 与 **Wave 2（复合工作流组装与异构整题实证）**，与现有 `BatchParallelEvolver` 的多线程并行池（`task_workers` + `replay_workers`）无缝衔接。

### 3.1 Wave 1：底层泛化原子并行探索协议

1. **驱动方式**：
   - `BatchParallelEvolver` 初始化可选接收 `blueprint: Optional[GlobalSkillBlueprint]`（兼容旧单测默认 `None`，保持 165/165 基线全绿）。
   - 开启蓝图模式后，Wave 1 按 `blueprint.wave1_queue` 顺序批次拉取高优先级 `AtomicBlueprintFamily`，为每个族选取 `1` 个种子锚点 + `target_pos_probes`（$6\sim 8$ 个跨子类轮转）异构训练锚点，满载提交到现有并行任务执行池（4 卡/多工作线程并发跑真实环境轨迹 + M2 诊断救活 + Role 4 审校）。
   - **探针预算动态覆盖**：在 `Method1DualTrackEvolver` 执行原子向上晋升（`L0 -> L1 -> L2`）时，若 `blueprint` 为该族指定了 `target_pos_probes`，临时以 `effective_pos_probes = family.target_pos_probes` 替代 `budget.pos_probes` 的静态默认值 `3`（通过 `EvolutionBudget.enable_blueprint_dynamic_probes: bool = True` 开关受控）。
2. **预筛与入库铁律**：
   - 非末段原子探针仍可利用 V9.0 既有的 `stop_after_stage_idx` 快速排除明显不适配的失败探针以节约推理步数；
   - **硬红线**：但凡决定进入最终晋升 Gate A/B 并记入 `skill.verified_task_ids` 与 `H_lib` 的任务，**必须运行完整官方步数（如 50 步）且 `env.won == True`**；`stage_verified_probes` 字段继续严格与 `verified_task_ids` 隔离，绝不混入。

### 3.2 后验校准 A：`MACRO_MISSING_STAGE` 动态补点协议

先验蓝图仅根据公开任务文本做六槽拆解，可能遗漏环境运行时才暴露的**隐式前置阶段**（抽象示意：例如“操作某受保护资源前必须先完成会话鉴权”，或“转移流体前必须先取得空容器”——**严禁在代码或提示词中硬编码任何具体领域示例词**）。

**精确触发条件与执行流（4 步硬门控）**：
1. **严格触发前提（三者同时满足，缺一不可）**：
   - M2 诊断器 `algo5_m2_debugger.py` 明确返回 `diag.root_cause_type == "MACRO_MISSING_STAGE"` 且 `diag.plan_repaired == True` 且 `len(diag.updated_plan.subtasks) > len(orig_plan.subtasks)`；
   - 基于 `diag.updated_plan` 的 Attempt 2 在真实环境中**真正救活通关（`retry_traj.won == True`）**；
   - 该修复阶段经现有 Role 4 事实审校（`validate_m2_repair_steps`）与官方动词校验通过，无幻觉命令。
2. **抽取隐式前置原子骨架**：
   - 定位 `diag.updated_plan.subtasks` 中相对于 `orig_plan.subtasks` 新插入的 `inserted_frame: EventSemanticFrame`（对应 `algo5_m2_debugger.py:L1255-1256` 插入点 `insert_pos`），记其规范谓词 `p_new = norm_slug(inserted_frame.polarity_tag)` 与紧邻后继阶段规范谓词 `p_succ`。
   - 先做去重检查：若 `H_lib.V_atom` 已存在经认证的 `L1/L2` 技能覆盖 `inserted_frame`（`global_library_scope_check` 返回 `EXACT_MATCH` 或 `A_CONTAINED_IN_B`），则仅做计划挂接，不重复新建蓝图族。
3. **动态写入蓝图 + 仅在 `train` 内寻找真实锚点探针**：
   - 若无覆盖，调用 `blueprint.register_posterior_missing_stage(inserted_frame, succ_predicate=p_succ, seed_task_id=tid, train_index=train_index, allowed_train_ids=allowed_train_ids)`：
     - 新建 `AtomicBlueprintFamily(..., origin="posterior_m2_macro_insert")` 并插入 `blueprint.wave1_queue` 队首高优槽位；
     - **严禁无锚造题**：仅从 `train_index` 中检索满足 `cand_tid in allowed_train_ids` 且包含相同后继谓词 `p_succ`（或相同整任务谓词骨架）且操作槽位异构的 **`2~3` 道真实训练任务**作为验证探针，将该新前置阶段注入其 `ParsedTaskPlan` 副本中试跑；
     - 同时更新对应 `WorkflowBlueprintSkeleton.required_family_ids`（将新发现的前置原子纳入工作流依赖）。
4. **双门禁入库与可审计日志**：
   - 新插入的前置原子必须同样通过 **完整官方 `env.won == True` 的 Gate A + 最小影响域 Gate B** 且 `half_overlap_rate == 0.0` 才可晋升入主库 `H_lib`；
   - 全程写入 `blueprint.dynamic_insert_log`（含 `seed_task_id`、`inserted_predicate`、`succ_predicate`、`probe_ids`、`gate_passed`），供 G0 与事后复盘审计。

### 3.3 后验校准 B：`Empirical Split` 后验实证分裂协议

先验阶段按相同动词谓词聚合出的原子族，在真实环境交互时可能对应**底层机理截然互斥的两个子类**（抽象示意：同属“转移/处理”谓词，但实体属性 A 只需直接拿取、实体属性 B 必须借助特定中间容器或完全不同的交互命令序列——同样严禁硬编码具体词表）。强行合并成一个泛化技能会产生逻辑冲突的“缝合怪”步骤，导致回放互毁。

**双触发判据（满足任一即触发 `Empirical Split`）**：
1. **判据 1 — 零 LLM 确定性动作骨架互斥检测（合并前拦截）**：
   - 收集该原子族已验证的 $K \ge 3$ 条跨子类成功阶段切片（仅使用环境公开动作串），对每条切片抽取**去实体/去编号的动作骨架指纹集合** $\mathcal{S}_i$（纯通用正则：取每步公开动作的首词或函数/API 调用名 `re.match(r"^[a-zA-Z_][a-zA-Z0-9_.-]*", cmd)`，0 环境词表）。
   - 计算任意两条切片的 Jaccard 相似度 $J(i, j) = \frac{|\mathcal{S}_i \cap \mathcal{S}_j|}{|\mathcal{S}_i \cup \mathcal{S}_j|}$。
   - **精确双簇互斥判定（零 LLM 确定性 2-划分）**：
     - 寻找相似度最低的一对锚点 $(a^*, b^*) = \arg\min_{i,j} J(i,j)$；若 $J(a^*, b^*) < \tau_{\text{split}}$（默认 $\tau_{\text{split}} = 0.25$），将全部切片按更靠近 $a^*$ 或 $b^*$ 划分为簇 $C_A, C_B$；
     - 当且仅当两簇均非空（$|C_A| \ge 1, |C_B| \ge 1$）、**跨簇最大相似度** $\max_{i \in C_A, j \in C_B} J(i, j) < 0.25$、**簇内平均相似度** $\ge 0.50$，且在 `EXPANDABLE_SLOT_PRIORITY` 中存在可区分 $C_A$ 与 $C_B$ 的槽位键 `split_slot_key`（即两簇在该槽位的规范取值集合完全不相交 $V_A \cap V_B = \emptyset$）时，判定为**动作骨架互斥**，直接跳过盲目合并、触发实证分裂！
2. **判据 2 — 两段式门禁回归跨子类互毁触发（合并后兜底）**：
   - 若动作骨架相似度未低于阈值，仍正常尝试合成泛化原子并送入 `two_stage_zero_hint_replay_gate`；
   - 若 Gate A 在新探针或旧已验证任务上失败，且失败任务集合 $T_{\text{fail}}$ 与成功任务集合 $T_{\text{pass}}$ 在某个可泛化槽位 `split_slot_key` 上的规范取值完全不相交（$V_{\text{pass}} \cap V_{\text{fail}} = \emptyset$，且排除预算耗尽型偶然失败 `is_search_or_budget_exhaustion_failure`），同样触发 `Empirical Split`！

**正交分裂执行与闭环**：
- 直接复用并增强现有 `algo7_refiner.py:L1822` 的 `_build_orthogonal_split_pair(...)`：
  - 将 `group_a_task_ids` / `group_b_task_ids` 与 `group_b_values`（并互加排斥集 `exclusions` + 因果证据 `exclusion_evidence`）构造为两个严格互斥的子技能 `sk_A`、`sk_B`；
  - 硬断言 `slot_wise_scope_compare(sk_A.scope, sk_B.scope, H_lib=H_lib, allow_llm=False).relation in ("DISJOINT", "CONFLICT")` 且全局 `half_overlap_rate == 0.0`；
  - `sk_A` 与 `sk_B` 各自独立通过 **Gate A + 最小影响域 Gate B** 后分别提交入 `H_lib`；
  - 同步将 `ScopeLattice` 对应子类节点分别登记在 `sk_A` 与 `sk_B` 的 `lattice_verified_nodes`（彼此排斥对方子类，绝不跨子类误绑），并在 `blueprint.empirical_split_log` 记录分裂槽位、Jaccard 统计与双技能 ID。

### 3.4 Wave 2：复合工作流组装协议（精准放开 `len(wf_grp) >= 1`）

原 V9.2 在 `batch_evolver.py:L90` 与 `L1422` 要求同一规范骨架必须先自然攒够 `len(wf_grp) >= 2` 个 `wf_L0` 才能启动工作流泛化，导致某些长尾但结构清晰的复合工作流迟迟卡在 `L0`，无法释放已泛化底层原子的组合威力。

V9.3 在 Wave 2 精准放开该门槛至 `len(wf_grp) >= 1`，但以 **4 条刚性准入门槛** 彻底封死“单轨脑补”风险：

| 门槛编号 | 刚性条件 | 精确代码级校验点与失败回退 |
| :--- | :--- | :--- |
| **W2-G1（底层原子已泛化前置）** | 当 `len(wf_grp) == 1` 时，其 `call_graph` 经全局覆盖升级（`batch_evolver.py:L109-157`）解析后的**全部核心被调原子 `callee_skills`** 必须均已达到泛化层级：`all(c.abstraction_level >= 1 for c in callee_skills)`。 | 若存在任意 `callee.abstraction_level == 0`，拒绝单轨组装，返回 `"single_wf_waiting_atomic_promotion"`，等待 Wave 1 或后续批次完成底层原子泛化。 |
| **W2-G2（纯 `train` 主动采样 2–3 条异构整题探针）** | 当 `len(wf_grp) == 1` 时，必须从 `allowed_train_ids`（优先检索 `plan_lookup` 与 `FullTrainInvertedIndex`，严禁触碰 `dev`/`test`）主动采样 **`2~3` 条**满足以下全部条件的异构新探针 `extra_handoff_ids`：① `cand_tid not in wf_l0.verified_task_ids`；② 规范骨架相同（`outer_control` 相同 ∧ 归一化 `callee_pols` 序列相同）；③ 主操作槽位（优先 `slot5.object`，其次 `slot6.target_or_destination`）规范取值彼此互异且异于 `wf_l0`。 | 若训练集中同骨架异构锚点不足 2 条（即 `len(extra_handoff_ids) < 2`），**严禁强行单轨脑补晋升**，返回 `"single_wf_insufficient_heterogeneous_probes"`，保持安全 `wf_L0`。 |
| **W2-G3（完整官方 50 步真机 Gate A + 最小影响域 Gate B）** | 令 `verify_own_tids = (set(wf_l0.verified_task_ids) - stage_only_ids) | set(extra_handoff_ids)`，硬断言 **`len(verify_own_tids) >= 3`**。将其打包进 `H_batch_stage` / `H_batch_iso`（屏蔽 `wf_l0`，严禁屏蔽 `callee_ids`），在真实环境中跑满官方评测步数（默认 50 步）零提示执行，要求 **`verify_own_tids` 100% 全部 `env.won == True`** 且最小影响域 Gate B 100% 通过！ | 任意一条探针或受影响历史题失败，直接拒绝提交（多骨架批量失败时照旧逐骨架隔离重验），绝不降级放水。 |
| **W2-G4（严格交集界 + 零半交叉）** | 候选 `wf_L1/L2` 的泛化槽位 `lattice_verified_nodes` 严格遵守 `V90-B1` 精确叶子红线，且其范围不超越底层 `callee_skills` 的有效交集界；提交前 `pre_replay_zero_llm_screen` 硬检全局 `half_overlap_rate == 0.0`。 | 不通过则 0 步拒收，绝不污染超图 `H_lib`。 |

**关键落点提醒（给 `@m1m2-engine`）**：放开 `len(wf_grp) >= 1` 必须**同步改动两处**：
1. `batch_evolver.py:L1422`：分组过滤逻辑区分 `len(wf_grp) >= 2`（原路径，追加最多 2 条 `extra_handoff_ids`）与 `len(wf_grp) == 1`（Wave 2 新路径，主动采样 `2~3` 条异构 `extra_handoff_ids` 且要求 `len(extra_handoff_ids) >= 2`）；
2. `batch_evolver.py:L90`（`_build_natural_workflow_candidate` 内部）：新增显式开关参数 `allow_single_wf_with_probes: bool = False`（默认 `False` 保向后兼容旧单测；`BatchParallelEvolver` 开启 Wave 2 时传 `True`），并在 `len(wf_l0_group) == 1` 分支严格执行 **W2-G1 / W2-G2 / W2-G3** 全部断言，并且由 `wf_l0` 与 `extra_handoff_task_ids` 的 `ParsedTaskPlan.task_frame` 联合提取泛化槽位已验证实例与叶子节点。

---

## 4. 两项硬边界纠偏的数学与代码级锁死

### 4.1 纠偏一：保留并精准化「最小影响域门禁 B（Minimal Affected-Domain Gate B）」

**为什么绝不能删除门禁 B**：虽然 `L0` 只读且结构包含采用“低层精确优先”路由，但以下三类隐性回归依然可能发生：① 某条历史题原先走的是旧版 `L1/L2` 或旧 `wf`，新提交的高层技能改变了其阶段路由绑定；② 某条已有技能原地增补/修订了 `pitfalls`、`procedure` 或 `case_guards`，路由 ID 未变但执行契约已变；③ 底层原子修改影响了通过 `E_comp` 调用它的上层工作流。若删掉 Gate B，零遗忘承诺立刻失效。

**V9.3 精准数学定义（无遗漏最小闭集）**：
对任意拟提交的超图增量 $\Delta S$（从 `old_lib` 过渡到 `staged_lib`），为每个技能节点 $s$ 定义确定性内容指纹：
$$\text{ContentHash}(s) = \mathrm{SHA256}\Big(\mathrm{JSON}_{\text{sorted}}\big(s.\text{procedure},\; s.\text{case\_guards},\; s.\text{pitfalls},\; s.\text{control\_note},\; s.\text{handoff\_rules},\; s.\text{call\_graph},\; s.\text{scope.canonical}\big)\Big)$$
对每道历史已验证任务 $t \in \mathcal{H}_{\text{verified}}$，定义其**路由-契约联合签名**：
$$\Phi(t, H) = \Big(\text{wf\_id}(t, H),\; \text{ContentHash}(\text{wf}),\; \big[\big(\text{atom\_id}_k,\; \text{ContentHash}(\text{atom}_k)\big)\big]_{k=1}^{m}\Big)$$
则 **最小影响域门禁 B 回放集合** 唯一定义为：
$$\mathcal{A}_{\text{GateB}}(\Delta S) = \text{DepWFTasks}(\Delta S, E_{\text{comp}}) \;\cup\; \Big\{t \in \mathcal{H}_{\text{verified}} \;\Big|\; \Phi(t, H_{\text{staged}}) \neq \Phi(t, H_{\text{old}})\Big\}$$

**数学完备性与效率兼得证明**：
- **零遗漏**：对于任何 $t \notin \mathcal{A}_{\text{GateB}}(\Delta S)$，其在 `staged_lib` 下的工作流 ID、工作流内容、每阶段绑定原子 ID 以及每个原子技能的 `procedure / case_guards / pitfalls / scope` 均与 `old_lib` **逐字节完全一致**，在相同 `seed` 与零提示执行器下输入 Prompt 严格同构，免于无意义全库重跑；反之，只要路由变更 **或** 任一绑定技能的 `pitfalls / procedure / case_guards` 变更（补齐原 `algo7_refiner.py:L1030` 仅比 ID 未比内容哈希的盲区！），**100% 强制进入 Gate B 整题回放**！
- **零放水红线**：
  - `algo7_refiner.py` 新增 `compute_skill_content_hash(sk: SkillContract) -> str` 与 `_route_and_content_signature(...)`，升级 `compute_route_interfered_history_ids(...)`（保持函数签名向后兼容，新增 `include_content_hash: bool = True`）；
  - Gate B 继续严格执行 **零基线豁免**、**完整官方步数 `env.won == True` 裁判**、**历史 `verified_task_ids` 零删减**；同时 `L0` 节点在 `SkillHypergraph` 中维持不可变只读校验。

### 4.2 纠偏二：严禁无锚放开 `slot3` 瞎换动作

**风险根源**：若为了追求更高覆盖率而将 `slot3.predicate`（核心动作谓词，如把“加热”强行泛化为“任意状态变更动作”）设为可放开槽位，或允许 9B 模型脱离训练集真实任务去凭空臆造“跨动作探针”，模型既无环境真实奖励裁判验证，又会破坏事件语义的动作极性边界，导致大规模假阳性路由崩盘。

**四层代码级硬锁死**：
1. **Schema 常量锁死（`schemas.py`）**：
   - 显式新增不可变锚定槽集合：`IMMUTABLE_ANCHOR_SLOTS = frozenset({"slot3.predicate", "slot1.subject"})`；
   - 新增统一校验函数：
     ```python
     def assert_valid_generalization_slot_and_anchors(
         slot_key: str,
         anchor_task_ids: Iterable[str],
         allowed_train_ids: Optional[Set[str]],
         require_nonempty_anchors: bool = True,
     ) -> None:
         if slot_key in IMMUTABLE_ANCHOR_SLOTS or slot_key not in EXPANDABLE_SLOT_PRIORITY:
             raise ValueError(f"forbidden_slot_generalization:{slot_key}")
         tids = [str(t) for t in anchor_task_ids if t]
         if require_nonempty_anchors and not tids:
             raise ValueError(f"unanchored_exploration_forbidden:{slot_key}")
         if allowed_train_ids is not None:
             leaked = [t for t in tids if t not in allowed_train_ids]
             if leaked:
                 raise ValueError(f"non_train_anchor_forbidden:{leaked[:3]}")
     ```
2. **BlueprintPlanner / ExplorationPlanner 入口锁死**：任何入队的蓝图族、前沿探索项、动态补点项均必须经过 `assert_valid_generalization_slot_and_anchors` 校验；`slot3.predicate` 只能通过 `Algo 2` 严格同义谓词判定（`predicates_equivalent`）在**相同真实动作语义内**做归一化，绝不允许跨异义动作泛化。
3. **Algo 6 泛化器锁死**：轨道 ① 逐槽放开循环与 `SlotValue` 泛化断言严禁将 `slot3_predicate.domain_type` 改为 `"domain_set"`（除规范同义别名归并外，`slot3_predicate` 必须严格锚定具体谓词语义）。
4. **零虚构任务红线**：严禁任何模块调用 LLM 合成无官方 `task_id` 的虚拟任务或无官方 `env.won` 裁判的假动作轨迹；跨动作覆盖只能来自 `allowed_train_ids` 中真实存在的训练任务锚点。

---

## 5. 跨三环境（ALFWorld / ScienceWorld / AppWorld）通用 `EnvAdapter` 契约对齐

为确保同一套 `unified_core_v93/` **零分支、零词表修改**直接跑通 ALFWorld、ScienceWorld 与 AppWorld，规范要求各环境适配器（由 `@v81-engine` 实现）严格遵守统一的 `EnvAdapter` 公开接口契约：

| 契约维度 | 统一接口 / 属性 | 跨三环境通用语义与防作弊边界 |
| :--- | :--- | :--- |
| **域标识** | `env_domain_name: str` | 返回规范化小写域名（如 `alfworld` / `scienceworld` / `appworld`），由 `resolve_env_domain_name` 自动注入 `slot0.env_domain`，彻底隔离跨域技能检索。 |
| **公开规则** | `get_public_env_rules() -> str` | 仅提供环境官方公开文档的交互格式/语法说明（不含任何题目解法提示或测试集词表），供 Role 4 校验反引号命令合法性。 |
| **实体规范化** | `entity_normalizer(token: str) -> str` | 按环境官方语法选择策略函数：空格序号环境可注册 `space_indexed_entity_normalizer`，带 ID/日期/参数标识的编程或科学环境保持 `default_entity_normalizer`，绝不误删有效数字参数。 |
| **动作骨架抽取** | `extract_action_verb(action: str) -> str`（可选钩子，缺省走通用首词/函数名正则） | 供 `Empirical Split` 计算零 LLM 动作骨架 Jaccard：文本命令环境自然提取首动词，Python REPL 环境自然提取顶层 `apis.<app>.<endpoint>` 或语句函数调用名，**核心引擎不硬编码任何 API 或动词列表**。 |
| **官方裁判与零偷看** | `step(action) -> (obs, reward, done, info)`、`won: bool`、`max_steps` | ① 统一返回官方 `won` 布尔裁判；② ScienceWorld 适配器**绝对禁止**读取/暴露 `get_gold_action_path()`；③ AppWorld 适配器**绝对禁止**在 `done=True`（或智能体显式提交完成）前提前调用 `world.evaluate()`，评测器仅在整题终结时一次性调用一次给出官方 `won`；④ 训练/测试步数上限通过 `EvolutionBudget` 与运行配置统一配置，保证全 5 对比臂严格对称。 |

---

## 6. 逐文件施工清单、反向单元测试（`T166–T173`）与 G0 审计核对表

### 6.1 供 `@m1m2-engine` 逐文件施工清单

| 文件路径（均在 `unified_core_v93/` 内） | 变更类型 | 精确职责与函数级接口 |
| :--- | :---: | :--- |
| `schemas.py` | 轻量增量 | 新增 `IMMUTABLE_ANCHOR_SLOTS`、`assert_valid_generalization_slot_and_anchors(...)`；在 `SkillHypergraph` / `SkillContract` 旁提供 `compute_skill_content_hash(sk: SkillContract) -> str`（覆盖 `procedure / case_guards / pitfalls / control_note / handoff_rules / call_graph / scope`）。 |
| `blueprint_planner.py` | **新增模块** | 实现 `AtomicBlueprintFamily`、`WorkflowBlueprintSkeleton`、`GlobalSkillBlueprint`、`BlueprintPlanner`（`build_global_blueprint`、动态 `pos_probes = 6~8` 公式、子类轮转锚点选择、`register_posterior_missing_stage`、`record_empirical_split`、`select_wave2_heterogeneous_probes`、JSON 序列化审计快照）。 |
| `algo7_refiner.py` | 精准增量 | ① 升级 `_route_signature` 与 `compute_route_interfered_history_ids(..., include_content_hash=True)` 实现第 4.1 节最小影响域 Gate B（补齐原地修改 `pitfalls/procedure/case_guards` 的零遗漏监测）；② 新增零 LLM 动作骨架互斥聚类检测函数 `detect_empirical_action_split(stage_slices, frames, action_verb_fn=None, jaccard_thresh=0.25) -> Optional[Dict[str, Any]]`，联动 `_build_orthogonal_split_pair` 完成 `Empirical Split` 双子技能构建与 `DISJOINT/CONFLICT` + `half_overlap == 0.0` 强校验。 |
| `algo6_m1_evolver.py` | 精准增量 | ① `EvolutionBudget` 新增受控字段（保持旧默认值兼容）：`enable_blueprint_dynamic_probes: bool = False`、`blueprint_min_pos_probes: int = 6`、`blueprint_max_pos_probes: int = 8`、`enable_wave2_single_wf_probes: bool = False`、`enable_empirical_split: bool = True`、`enable_macro_missing_stage_insert: bool = True`；② 轨道 ① 槽位放开入口强制调用 `assert_valid_generalization_slot_and_anchors`；③ 原子归纳前接入 `detect_empirical_action_split`，门禁 A 跨子类互毁时接入 `Empirical Split` 兜底；④ 支持按 `blueprint` 动态覆写单族 `effective_pos_probes`。 |
| `exploration_planner.py` | 精准增量 | 扩展 `ExplorationPlanner` 支持消费 `GlobalSkillBlueprint.wave1_queue` 与后验 `posterior_m2_macro_insert` 动态插队项；所有入队项强制过 `assert_valid_generalization_slot_and_anchors`；扩展 `stats` 计数（`blueprint_families_planned`、`macro_stage_dynamic_inserts`、`empirical_splits_triggered`、`wave2_single_wf_promoted`）。 |
| `batch_evolver.py` | 精准增量 | ① `BatchParallelEvolver.__init__` 新增可选 `blueprint: Optional[GlobalSkillBlueprint] = None`；② 阶段 2B（M2 救活通关后）接入后验校准 A：当 `diag.root_cause_type == "MACRO_MISSING_STAGE"` ∧ 救活 `won` ∧ Role 4 通过时，调用 `blueprint.register_posterior_missing_stage(...)` 追加前置原子族与 `train` 验证探针；③ 阶段 2D 同步修改 **`L90`（`_build_natural_workflow_candidate` 新增 `allow_single_wf_with_probes` 参数）** 与 **`L1422`（Wave 2 放开 `len(wf_grp) >= 1`）**，严格落实 W2-G1 ~ W2-G4 全部四重硬门槛。 |

> **向后兼容保障**：所有 V9.3 新增行为均受 `EvolutionBudget` 显式开关或 `blueprint is not None` 控制，现有 `test_v93_unit.py` 原有 **165 条基线单元测试保持 100% PASS**；正式 V9.3 实验运行脚本统一开启上述开关。

### 6.2 配套新增反向单元测试规格（`test_v93_unit.py`：`T166–T173`）

每条测试均须采用**纯通用虚构域（如 `alpha_env` / `ops_env`）**，严禁出现任何真实测试集词：

| 编号 | 测试名 | 验证的 V9.3 核心不变量 / 反向拦截能力 |
| :--- | :--- | :--- |
| **`T166`** | `test_v93_blueprint_train_only_leak_guard_and_dynamic_probes` | ① 向 `build_global_blueprint` 混入 1 条不在 `allowed_train_ids` 的任务，**必须抛 `ValueError("blueprint_data_leak_violation")`**；② 全合法 `train` 输入下，验证 0 环境调用即可产出原子族与工作流骨架，高多样族（$D_{\text{sub}}=8$）精准分配 `target_pos_probes=8`，中多样族（$D_{\text{sub}}=4$）分配 `6`，低锚点族自动按可用异构数封顶绝不超采。 |
| **`T167`** | `test_v93_macro_missing_stage_posterior_blueprint_insert` | 模拟 M2 诊断返回 `MACRO_MISSING_STAGE` 且 Attempt 2 真实救活通关并过 Role 4 审校：验证新前置阶段被动态追加为 `origin="posterior_m2_macro_insert"` 蓝图族、仅从 `allowed_train_ids` 匹配 `2~3` 条共享后继谓词的真实探针、走完整官方 `env.won` Gate A+B 后入库；并反向验证 Attempt 2 失败或 Role 4 拒收时**绝不**污染蓝图。 |
| **`T168`** | `test_v93_empirical_split_action_skeleton_disjoint_and_zero_overlap` | 构造同一谓词下两类动作骨架完全互斥（簇间 Jaccard `< 0.25`、槽位 `slot5.object` 取值不相交）的探针切片：验证 `detect_empirical_action_split` 零 LLM 精确触发，自动经 `_build_orthogonal_split_pair` 生成严格 `DISJOINT/CONFLICT` 的 `sk_A` 与 `sk_B`，验证 `half_overlap_rate == 0.0` 且两技能分别通过 Gate A+B 后互不干扰。 |
| **`T169`** | `test_v93_empirical_split_gate_regression_fallback` | 构造动作骨架接近但合并后在 Gate A 出现跨子类互毁（A 组全过、B 组全挂且槽位取值不相交）的场景：验证触发判据 2 后验实证分裂，成功分裂为正交双子技能并保留 100% 通过率，同时排除预算耗尽型偶然失败误分裂。 |
| **`T170`** | `test_v93_wave2_single_wf_requires_promoted_atoms_and_train_probes` | **核心反向测试**：① 当 `len(wf_grp) == 1` 但存在未泛化的 `L0` callee 时，必须拒收（`single_wf_waiting_atomic_promotion`）；② 当底层原子全为 `L1/L2` 但训练集异构探针 `< 2` 条时，**必须拒收（严禁单轨脑补！）**；③ 当底层全为 `L1/L2` 且主动采得 `2~3` 条 `allowed_train_ids` 异构探针并在 50 步 `H_batch_iso` 全部 `env.won == True` 时，成功晋升 `wf_L1/L2` 且 `len(verified_task_ids) >= 3`。 |
| **`T171`** | `test_v93_minimal_gate_b_catches_in_place_pitfall_and_procedure_mutation` | **纠偏一反向测试**：① 对既有技能原地新增一条会导致历史已验证题回归的 `pitfall`（`skill_id` 和路由表均未变！）：验证升级后的 `compute_route_interfered_history_ids(..., include_content_hash=True)` **必将其捕获进 Gate B** 并因历史题回放失败而**拦回拒收**；② 同时验证与此次改动完全无关（路由与内容哈希均未变）的其他历史题被精准跳过，且历史 `verified_task_ids` 零删减。 |
| **`T172`** | `test_v93_slot3_predicate_generalization_and_unanchored_explore_forbidden` | **纠偏二反向测试**：尝试对 `slot3.predicate` 发起泛化放开、或传入空锚点列表、或传入非 `allowed_train_ids` 的任务 ID：验证 `schemas` / `BlueprintPlanner` / `ExplorationPlanner` / `Algo 6` 全部立即抛 `ValueError` 拦截，杜绝无锚瞎换动作。 |
| **`T173`** | `test_v93_cross_domain_adapter_zero_hardcoding_contract` | 用两套不同风格虚拟 `EnvAdapter`（命令文本风格 + 类 API 调用 `apis.svc.op(...)` 风格）端到端跑通 Phase 1 蓝图 -> Wave 1 探索/分裂 -> Wave 2 组装，验证 `slot0.env_domain` 严格隔离、零领域词表依赖、动作骨架提取器跨风格无缝工作。 |

### 6.3 供 `@audit-verifier` G0 静态审计核对清单

G0 审查逐项核验以下 **8 项一票否决条款**，全部 PASS 方可放行进入 ALFWorld / ScienceWorld / AppWorld 真机训练与对比评估：

- [ ] **G0-1（旧底座零漂移）**：`git status` / `diff -rq` 确认 `unified_core_v90/` 与 `exp_unified_alfworld_v90/` 0 字节改动；`P8_ACTOR_STEP_SYSTEM` 0 字节改动。
- [ ] **G0-2（0 领域硬编码词表）**：静态扫描 `unified_core_v93/*.py` 无特定环境物品/动作/API 白名单，无按环境名写死的策略分支。
- [ ] **G0-3（严格仅读 `train`）**：`blueprint_planner.py` 与 `batch_evolver.py` Wave 2 探针采样均有 `allowed_train_ids` 强制拦截，0 接触 `dev`/`test`。
- [ ] **G0-4（Gate B 不可删且补齐内容指纹）**：`two_stage_zero_hint_replay_gate` 完整保留 Gate B，且 `compute_route_interfered_history_ids` 同时监测路由 ID 变动与 `ContentHash`（`pitfalls / procedure / case_guards`）变动；Gate B 零基线豁免、历史 `verified_task_ids` 零删减。
- [ ] **G0-5（严禁无锚放开 `slot3`）**：`IMMUTABLE_ANCHOR_SLOTS` 锁死 `slot3.predicate`，所有探索与动态补点锚点均严格校验 `⊆ allowed_train_ids`。
- [ ] **G0-6（严禁单轨脑补工作流）**：`len(wf_grp) == 1` 必须同时满足全 callee `abstraction_level >= 1` + 主动采得 `>= 2` 条 `train` 异构探针 + `verify_own_tids >= 3` 全 50 步官方 `env.won == True`。
- [ ] **G0-7（跨环境适配器防作弊）**：ScienceWorld 适配器零接触 `gold_action_path`；AppWorld 适配器零提前调用 `world.evaluate()`；评估期 5 条对比臂预算/步数/提示完全对称。
- [ ] **G0-8（单测全绿）**：`test_v93_unit.py` 原 165 条基线 + 新增 `T166–T173` 共 **173/173 PASS**。
