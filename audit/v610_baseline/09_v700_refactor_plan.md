# 09. v700 分阶段重构工程实施方案（v700 Refactor Plan）

> **当前状态**：本方案为 Phase 0 产出的只读工程蓝图；**在科研负责人（用户）正式审定批准前，严禁开始 Phase 1 编码**。
> **最高原则**：`科研方法正确性 > 实现正确性 > 实验可复现性 > 执行速度`；严格保持同构 9B 冻结基座模型，严禁引入更强教师模型，严禁针对单题/单领域打硬编码补丁。

---

## 1. 基线保护与隔离开发策略（§4.4）

1. **只读冻结 v610 基线**：
   - `skill_evolution_review_repo` 的 commit `0c7512e6ca39291314d3326f244b5021cd3901d4` 保持不可变（打 tag `v610-baseline-frozen`）；
   - 工作区现有 `v200_clean/` 源码、历史技能库、运行日志与实验结果 **100% 原地保留不覆盖**。
2. **隔离目录与分支**：
   - 批准进入 Phase 1 后，在独立目录 `v700_clean/`（及 Git 分支 `feat/v700-refactor`）从零按模块构建 `v700`，仅通过只读夹具引用 v610 历史失败轨迹作为回归测试集。

---

## 2. 职责清晰边界矩阵：模型 vs 程序 vs 环境（§4.2）

| 核心阶段 | LLM（冻结同构 9B）负责 | 确定性程序（Python 硬门禁）负责 | 环境模拟器（SW / AW）负责 |
| :--- | :--- | :--- | :--- |
| **S1 表示与门禁** | 从任务/轨迹提取候选 `EventSemanticFrame`、候选工作流与风险假设 | Schema 必填完整性、闭世界 `SlotScope` 集合代数、`exclusions` 绝对优先拒绝、控制流 SCC 死循环与拓扑先后读写检查、AST 级参数与硬编码扫描 | 提供官方动作语法与状态观测 |
| **方法一规划与执行** | 生成自适应阶段计划、四类技能决策与每步动作推理 | 强制校验 `verified_chaining=True`（缺键即拒绝）、`task_requirements` 100% 覆盖、`O_i -> I_{i+1}` 接口守恒、`L0精确 -> L1 -> L2` 检索排序、非末阶段 AST 护栏 | 返回真实观测、报错信号与终局评分 |
| **方法二递归归因** | 宏观 $I_k \to O_k$ 规划、Type A/B/AB 分类假设、子阶段细分假设、逆向修复提案与事后审校 | **Role 1 零 LLM 客观事实提取器**（全轮次动作结果、循环、无效果动作、未探索集合）；**Type B 禁切片硬锁**；**Depth 2..3 递归树与状态快照**；**Role 4 严格 fail-closed 拦截 + 2 轮重修 + grounded fallback**；防震荡去重与明文密钥脱敏 | 执行探测动作并反馈真实状态变化 |
| **方法一双轨泛化** | 提出单维扩充候选、正/负/边界探针假设、共性流程与复合编排草案 | 锁定 `IMMUTABLE_ANCHOR_SLOTS`、严格单维 `L0->L1->L2` 状态机、0-LLM 动作 Jaccard `Empirical Split`、复合技能 `EnforceJointScopeBoundedByCallees`（W2-G1..W2-G4）与 `call_graph` 绑定校验 | 执行正向/负向/组合探针与多任务零提示独立回放 |
| **技能生命周期** | 仅提交候选技能与版本修订草案 | `PROVISIONAL` 与正式库物理分离、Copy-on-Write 不可变版本链、`ContentHash` 影响域分析、Gate B 历史全量回归回放、退化>0% 自动回滚 | 对全部受影响历史已验证任务提供确定性回归复现 |

---

## 3. 分阶段实施路线图与硬验收门禁（Phase 1 → Phase 7）

### Phase 1（S1）：事件语义、技能粒度与严格程序化静态门禁
- **解决缺陷**：`M1-01, M1-02, M1-03, M1-04, M1-05, M1-06` + `EX-01`（环境适配错误检测与 AST 护栏修复）。
- **核心交付模块**（`v700_clean/core/`）：
  1. `event_semantics.py`：`EventSemanticFrame`（`S0` 环境域 + `slot1_subject`..`slot6_instrument_dest_result` + 五元组 `{D_S, I, G, O, C, J}` + `stage_kind` + `conditional_branches`）与 `SlotScope`（`verified_members`, `verified_subcategories`, `unverified_subcategories`, `exclusions`, 保证 `verified ∩ unverified == ∅`）。
  2. `scope_algebra.py`：闭世界多维范围比对器（`EQUAL / SUBSUMES / SUBSUMED_BY / OVERLAP / DISJOINT`），绝对优先检查 `exclusions`、谓词兼容、语义角色兼容、参数交互约束，彻底删除 `typed_same -> SUBSUMES`。
  3. `workflow_ir.py`：严格拒绝式工作流解析器（零静默降级、零自动改图）+ 强静态信息流与控制流校验器（SCC 无出口死循环、`end_success` 可达、拓扑先写后读、`loop {body, done}` 结构、显式 `outputs` 覆盖，**全部升级为硬 `errors`**）+ 覆盖 `concrete` / `range.verified_values` / `gotchas` / 未声明环境常量的硬编码扫描器。
  4. 修复环境适配器：`aw_env` AST 级 `complete_task` 护栏 + `compact_replay_actions`；`sw_env` 完整错误观测识别 + 修正 `syntax_guide` 容器声明与终止契约。
- **验收测试与门禁**：
  - 构建 **≥60 例黄金测试集**（覆盖同谓词不同对象、同对象不同操作、主宾语角色混淆、状态与动作混淆、工具与目的地混淆、量词与多重约束，外加 Probe 1–8 全部固化回归测试）。
  - **硬门槛**：核心谓词准确率 ≥95%、参数角色准确率 ≥95%、关键约束保留率 100%、跨域误匹配 0、已知排斥条件误放行 0、Schema 完整性 100%。

### Phase 2（S2-Part 1）：方法一具体技能生成（Plan-then-Generate + L0 精准提炼与准入）
- **解决缺陷**：`M1-07, M1-08, M1-09, M1-10, M1-11, M1-12`。
- **核心交付模块**（`v700_clean/agents/planner.py, verifier.py, distiller.py, retriever.py`）：
  1. 自适应阶段规划器（取消 2–4 硬上限）+ 持久化 `task_requirements` + 四类技能决策表（`REUSE / EXPAND / REFINE / CREATE`）+ `verified_chaining=True` 强制阻塞门禁（修复 `missed_reuse` Schema 并把 `reuse_intent` 传给 Verifier）。
  2. 修复阶段完成核验器：`and bool(res.get("verified", False))`；严格限定在当前阶段非报错、非文档步；分离 `original_quote/final_quote`；增加分页/检索完备性校验字段。
  3. 修正技能检索序：**`L0 精确匹配 -> L1 已验证成员匹配 -> L2 已验证成员匹配`**，结合逐项布尔核验表 `RetrievalVerifier`。
  4. 修复技能审校门禁：`ok = approved and not blocking and not static_errors`；独立拆分 `hardcoded_instance_context` 与 `hardcoded_secret`；因果前置动作回放检验（拦截 `SW 262 / SW 99` 类未测试蒙对伪成功）。
- **验收测试与门禁**：≥20 个不同任务；先规划后生成符合率 100%、四类技能决策完整率 100%、接口契约完整率 100%、未验证技能入库率 0%、实例硬编码入库率 0%。

### Phase 3（S3）：方法二完整重构（确定性事实底座 + Type A/B/AB + 真递归细分 + 严格审校）
- **解决缺陷**：`M2-01`..`M2-08`。
- **核心交付模块**（`v700_clean/agents/method2/`）：
  1. `fact_extractor.py`（**零 LLM**）：跨全部历史轮次提取 `cross_trial_action_outcomes`, `repeated_cycles`, `no_effect_actions`, `state_transition_anchors`, `unexecuted_admissible_summary`（Round-Robin）、`is_unexplored_search_bottleneck`, 3 类 `redundant_overhead_actions`, `checked_vs_unchecked`。
  2. `classifier.py`：独立 `Agent-Classifier` 输出 `Type_A / Type_B / Type_AB` + 程序硬锁 `allow_binary_slicing`（`Type_B` 严格禁止物理切片，保证误切片 0 次）。
  3. `recursive_debugger.py`：补全宏观阶段 $I(\Phi_k) \to O(\Phi_k)$ 契约；`Type_A` 执行 `Depth 0 -> 1 -> 2 -> 3` 真父子阶段递归树（附状态快照、首个未达标接口、无切分依据回退 `Type_B`）；`Type_B` 执行全局覆盖差集诊断；目标逆向状态回归 $\Delta O_k^{\text{missing}}$ + 量化 $Q_{\text{conn}}$；授予 Role 4.3（经审校确认后）触发 `plan_revision_needed` 的权限。
  4. `grounding_auditor.py`：`approved` 默认 `False`；校验所有引用原文落地 + 第 7 条 `fabricates_unknown_as_cause`；上游回滚同步刷新上游阶段上下文；拒修时强制打回重修最多 2 轮，仍失败走 Role 1 确定性 grounded fallback；明文密码/凭据程序级脱敏过滤器；自底向上父阶段重新验收栈。
- **验收测试与门禁**：**≥40 例明确根因案例**（Type A ≥12、Type B ≥12、Type AB ≥12、特殊循环/异常 ≥4）+ 对比盲目重试与自由反思探索成本；分类准确率 ≥90%、根因定位 ≥85%、证据支持率 ≥95%、修复对应率 ≥90%、Type B 误切片 0 次、无依据事实进入修复建议 0 次。

### Phase 4（S2-Part 2）：方法一抽象层级泛化（`L0 -> L1 -> L2` + 正负边界探索 + 后验校准）
- **解决缺陷**：`M1-13, M1-14, M1-15, M1-16`。
- **核心交付模块**（`v700_clean/agents/abstractor.py`）：
  1. 锁定 `IMMUTABLE_ANCHOR_SLOTS`，严格单维递进规划：`L0 -> L1` 仅放宽 1 维；`L1 -> L2` 在已认证 L1 上放宽第 2 正交维并显式构造组合测试网格。
  2. 强制生成风险假设 + 正向探针 + 对抗/负向边界探针；负向/边界失败自动写入 `exclusions` 收缩范围。
  3. V9.3 后验校准 A（`MACRO_MISSING_STAGE`）与校准 B（0-LLM 轨迹动作 Jaccard `<0.25` 强制拆分 / `>=0.50` 合并，`Empirical Split`）。
- **验收测试与门禁**：≥10 个 L0 技能 ×（≥5 正向 + ≥5 负向/边界 + ≥5 多变量组合）≥ **150 测试实例**；正向范围内成功率 ≥95%、负向误接受率 ≤5%、低层技能保留率 100%、未验证范围错误声明率 0%。

### Phase 5（S2-Part 3）：方法一流程层级组合泛化（复合技能与联合作用域约束）
- **解决缺陷**：`M1-17, M1-18`。
- **核心交付模块**（`v700_clean/agents/composer.py`）：
  1. `CompositeSkill` 数据契约：显式 `callee_skill_ids`, `call_graph`, `param_bindings`, `intermediate_states (S_mid)`, `control_flow (seq/parallel/branch/fallback)`, `termination_criteria`, `skeleton_sig`, `return_spec`。
  2. 共同流程挖掘器 + `EnforceJointScopeBoundedByCallees` 确定性作用域交集校验 + Wave 2 门禁（W2-G1..W2-G4：`dangling_callee_count == 0`, `half_overlap_rate == 0.00%`）+ 复合技能独立执行与参数传递引擎。
- **验收测试与门禁**：≥10 组原子技能组合、≥50 个流程变体测试；参数绑定完整率 100%、接口连接正确率 100%、复合技能独立执行成功率 ≥95%、流程变体成功率 ≥95%、未满足前置条件错误调用率 0%。

### Phase 6（S4）：技能超图、版本隔离与零退化生命周期管理
- **解决缺陷**：`M1-19, LC-01, LC-02, LC-03, LC-04, LC-05`。
- **核心交付模块**（`v700_clean/core/hypergraph.py, lifecycle.py`）：
  1. 强类型 `SkillHypergraph`（`V_skill`, `E_abst`, `E_comp`）+ `PROVISIONAL` 候选区与正式库物理分离（`stage_verified_probes` 严格独立于 `verified_task_ids`）。
  2. Copy-on-Write 不可变版本链（L0 永久不可变、全版本 `ContentHash` 可追溯）+ 事务提交 `SkillRegistryTransaction`。
  3. 影响域分析器 + Gate B 全量受影响历史任务回归回放 + 任一退化自动回滚（确保 `forgetting_rate == 0.00%`）+ L1 复用反馈增量扩充/范围收缩闭环。
- **验收测试与门禁**：历史受影响任务回放覆盖率 100%，回归退化率 **0%**。

### Phase 7（S5）：正式多数据集实验与统计验收（仅在 Phase 1–6 P0 门禁全过时启动）
- **解决缺陷**：`EX-02, EX-03, EX-04`。
- **实验协议**：
  1. 同步修复 `baselines/runners.py` 公平性与统计口径（与我方共享统一底层 length 重试/压缩与完整统计）。
  2. 每个可运行数据集（ScienceWorld、AppWorld 等）：冻结 **20 道不同复杂任务** 探索集，独立技能库从零演化，全量记录初始成功 / 重试成功 / 方法二修复成功 / 技能复用成功，目标 **20/20 (100%)**。
  3. 构造独立于探索集的 **≥100 道泛化测试实例**，评估冻结技能库独立泛化能力，报告观测成功率与 Wilson 95% CI（目标 ≥95%）、历史任务 0% 退化报告及消融对照。

---

## 4. 下一阶段（Phase 1）准入检查清单

- [x] Phase 0 全部 10 项交付物已齐备并存放在 `audit/v610_baseline/`；
- [x] `v610` 源码、技能库、历史运行目录 0 修改、0 覆盖；
- [ ] **待科研负责人（用户）审核批准 Phase 0 审计报告并授权启动 Phase 1 (`S1`) 编码**。
