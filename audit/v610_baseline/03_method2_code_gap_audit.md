# 03. 方法二代码差距与合规性逐项审计报告（Method 2 Gap Audit）

> **审计基准**：commit `0c7512e6ca39291314d3326f244b5021cd3901d4`（`code/v200_clean/agents/method2.py`, `agents/pipeline.py`, `meta_skills/03_method2_debugger.md`）
> **模块得分**：`M2` 共 **8 项**，实际得分 **4 / 16 (25.0%)**，其中 P0 项全部未达 PASS（**6 项**：`M2-01` PARTIAL、`M2-02` NOT IMPLEMENTED、`M2-03` NOT IMPLEMENTED、`M2-04` FAIL、`M2-06` FAIL、`M2-07` PARTIAL）。
> **核心结论**：当前 v610 的 `method2.py` 实质是“**1 次宏观阶段列出 + 1 次超 12 步区间收窄 + 1 次 LLM 全文逆向检查表 + 1 次存在默认放行和错位上下文漏洞的审校**”，尚未实现原方法二要求的**零 LLM 确定性事实提取器、Type A/B/AB 程序硬分类与切片门禁、真递归父子阶段细分树、以及自底向上父阶段重新验收**。

---

### [M2-01] [P0] 宏观阶段规划与完整性公理核验（Depth 0：$I_k \to O_k$）（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`、`code/v200_clean/meta_skills/03_method2_debugger.md`
2. **函数名称**：`run_method2_diagnosis`（Role 4.1 区块）
3. **代码行范围**：`method2.py [L180-L207]`、`03_method2_debugger.md [L12-L33]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2482-L2560]`（宏观阶段等价性公理：$I_1 \subseteq o_0, O_k \models I_{k+1}, O_b \models G_x$）；总指令 §2.2 M2-A & M2-B（每阶段明确子目标、输入、输出、前置、后置、验收标准、依赖关系）。
5. **当前实现行为**：实现了盲轨（不看失败轨迹）生成 `task_ground_truth_invariants` 与 `macro_phases`，并在 `macro_plan_sufficient == False` 时最多重修 1 轮（`L180-L204`）；但存在 4 处缺陷：(1) `macro_phases` Schema（`03_method2_debugger.md:L30`）**完全缺失前置输入状态 $I(\Phi_k)$ 与阶段间依赖关系**，只写 `expected_output` 和 `success_criteria`；(2) `L200` `macro_sufficient = bool(r1.get("macro_plan_sufficient", True))` 缺键默认 `True`；(3) `macro_phases` 为空时直接退化为单阶段（`L205-L206`）；(4) **仅盲轨 Role 4.1 有权设置 `plan_revision_needed`**，看见真实报错轨迹的 Role 4.3 无权触发重规划。
6. **运行日志**：`T01 (SW v610 grow-fruit-53)` 中 Stage 2 `activate-bee-hive` 在真实轨迹中明确报错 `"The bee hive is not something that can be activated"` 且 `INITIAL OBS` 提示 `door is closed`，但由于 Role 4.1 看不到轨迹、Role 4.3 无权设 `plan_revision_needed=True`，导致在同一死路 Stage 2 上空转 7 轮直至耗尽全部预算（`steps/3396/output.txt [L17-L18]`）。
7. **测试命令**：静态审计 `method2.py:L180-L207`、`03_method2_debugger.md:L21-L33` + `T01` 轨迹 `m2_diagnoses` 检查。
8. **真实结果**：宏观阶段缺失 $I(\Phi_k)$ 契约、`macro_plan_sufficient` 默认放行、且轨迹证伪物理不可达时无法触发 `plan_revision_needed`。
9. **根因**：把“不看轨迹防确认偏误”机械地与“计划可行性修订权”绑死在同一盲轨角色中，同时简化了宏观阶段 $I/O$ 契约数据结构。
10. **修改建议**：补全宏观阶段 Schema（`input_state_I`, `output_state_O`, `preconditions`, `postconditions`, `acceptance_criteria`, `dependencies`）；`macro_plan_sufficient` 改为 fail-closed（默认 `False`）并由程序检查 $O_k \to I_{k+1}$ 衔接；授予 Role 4.3（经事实核查器认证后）触发 `plan_revision_needed` 的权限。

---

### [M2-02] [P0] 零 LLM 确定性跨轮客观事实提取器（`DeterministicTrajectoryFactExtractor`）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`
2. **函数名称**：`_build_action_timeline`, `_dedup_consecutive_steps`（极简替代品）
3. **代码行范围**：`method2.py [L48-L77, L149-L162]`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（Role 1 `DeterministicTrajectoryFactExtractor` 零 LLM 客观事实表：`cross_trial_action_outcomes`, `repeated_cycles`, `no_effect_actions`, `state_transition_anchors`, `unexecuted_admissible` Round-Robin, `is_unexplored_search_bottleneck`, 3 类 `redundant_overhead_actions`, `checked_vs_unchecked`）；总指令 §2.2 M2-E & §3.6。
5. **当前实现行为**：全仓库不存在 `DeterministicTrajectoryFactExtractor`。`method2.py:L48-L66` 仅做动作首行截断与 `[ERROR]` 标签；`L149-L162` 仅保留最近 2 轮失败历史（`prior_traces[-2:]`），更早轮次已证伪的操作、跨轮动作结果汇总、重复循环检测、无效果动作集合、状态跃迁锚点、未探索候选动作差集全部缺失！且 `sw_env.py:L174` 的 `is_error_observation` 漏检大量 SW 报错，导致 `_build_action_timeline` 连 `[ERROR]` 标签都标不全。
6. **运行日志**：`T02 (SW v610 262)` 在 26 轮（452 步）中反复执行完全相同的报错动作 `connect unknown substance M to battery` 与 `use unknown substance M on battery`（见 `steps/3420/output.txt [L47-L58]`），正是因为 `prior_traces[-2:]` 丢弃了早期已证伪动作表，且无确定性 `no_effect_actions / repeated_cycles` 表约束后续归因。
7. **测试命令**：`grep -rn "cross_trial_action_outcomes\|repeated_cycles\|no_effect_actions\|unexecuted_admissible\|state_transition_anchors" code/v200_clean/`（结果为空）+ Probe 8（`sw_env.is_error_observation` 漏检验证）。
8. **真实结果**：原方法 Role 1 的 5+ 项确定性事实表指标代码量为 0；跨轮历史被截断为最近 2 轮。
9. **根因**：把本应由零 LLM 程序确定性计算的跨轮客观事实表全部扔给 9B 在有限上下文窗口里肉眼总结。
10. **修改建议**：在 Phase 3 实现纯程序、零 LLM 的 `DeterministicTrajectoryFactExtractor`，跨全部历史轮次计算并输出结构化 JSON 事实表（`cross_trial_action_outcomes`, `repeated_cycles`, `no_effect_actions`, `state_transition_anchors`, `unexecuted_admissible_summary`, `checked_vs_unchecked`），直接注入 Role 2/3/4 提示词并供硬门禁核验。

---

### [M2-03] [P0] 失败类型分类器与 `Type_B` 物理切片硬门禁（`Agent-Classifier`）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`、`code/v200_clean/meta_skills/03_method2_debugger.md`
2. **函数名称**：`run_method2_diagnosis`
3. **代码行范围**：`method2.py [L209-L250]`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（Role 2 `Agent-Classifier` 识别 `Type_A` [状态/前置/规则/顺序错误]、`Type_B` [探索覆盖不足/重复循环/无效搜索]、`Type_AB` [混合]；程序硬门禁 `allow_binary_slicing = (failure_type in {"Type_A", "Type_AB"})`，**严格禁止对 `Type_B` 执行机械物理二分切片**）；总指令 §2.2 M2-E & §3.7 & Phase 3（`Type B` 错误物理切片 0 次）。
5. **当前实现行为**：完全没有实现 `Agent-Classifier` 与 `Type_A / Type_B / Type_AB` 分类字段，也没有 `allow_binary_slicing` 程序硬门禁。`method2.py:L231` 仅凭步数 `(s_end - s_start + 1) > 12` 就直接调用 `r2b` 对轨迹切片，只在散文里轻描淡写一句 `"if the whole slice was a search/loop failure keep the full span"`（`L239`）。
6. **运行日志**：`T01 (SW grow-fruit-53)` 与 `T04 (AW 60d0b5b_1)` 中多轮超过 12 步的搜索/分页遗漏型失败直接落入 `L231-L250` 步号收窄，未按 `Type_B` 路由到全局覆盖差集诊断。
7. **测试命令**：`grep -rn "Type_A\|Type_B\|Type_AB\|allow_binary_slicing\|failure_type" code/v200_clean/`（结果为空）。
8. **真实结果**：0 处分类器与程序硬门禁实现。
9. **根因**：跳过失败机制分类，试图用单一通用 Prompt 同时处理规则因果错误与搜索覆盖不足错误。
10. **修改建议**：在 Phase 3 实现独立的 `Agent-Classifier`（结合 Role 1 的 `repeated_cycles` 与 `is_unexplored_search_bottleneck` 特征），在程序层强制路由：`Type_A` 走递归因果细分树（Role 3A），`Type_B` 硬锁 `allow_binary_slicing=False` 走全局搜索覆盖差集诊断（Role 3B），`Type_AB` 按原方法规定先治阻断性 Type A 再补 Type B 覆盖。

---

### [M2-04] [P0] 真递归细分树（Depth 2..3 父子阶段 $I/O$ 契约与状态快照）（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`
2. **函数名称**：`run_method2_diagnosis`（Role 4.2 区块）
3. **代码行范围**：`method2.py [L209-L251]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2560-L2650]`（自顶向下无执行递归细分，$O(b \log_b H)$，逐层细化失败父阶段为带子 $I/O$ 契约的子阶段，通过的跳过、失败的下钻）；`method_originals/03_v8`（Depth 2..3 递归二分切片 + 无因果切分依据时自动回退为 `Type_B`）；总指令 §2.2 M2-C & §3.5。
5. **当前实现行为**：
   - 仅做 1 层宏观定位（`r2`）+ 条件性 1 次步号区间缩小（`if (s_end - s_start + 1) > 12: r2b`）；
   - **完全没有**把失败宏观阶段继续拆分为带 `(I_sub, O_sub, acceptance_criteria)` 的子阶段树，也没有维护真实阶段接口状态快照，没有最大递归深度循环（`Depth 2..3`），也没有无切分依据时回退 `Type_B` 的逻辑；
   - Role 4.2 产出的 `phase_verdicts` 列表（`03_method2_debugger.md:L45`）被代码直接丢弃，不校验其与 `first_unachieved_phase_idx` 是否自洽。
6. **运行日志**：在 `T01 (grow-fruit-53)`、`T02 (SW 262)`、`T04 (AW 60d0b5b_1)`、`T11 (AW e3d6c94_3)` 全部长轨迹（20–50 步）中，均只产出扁平单层 `target_phase` 与一个步号区间，从未形成多层父子归因树。
7. **测试命令**：静态审计 `method2.py:L209-L251` + 检查 12 条轨迹 JSON 的 `m2_diagnoses` 字段结构。
8. **真实结果**：不存在递归函数或深度循环，只有一次 `if > 12` 步号收窄；`phase_verdicts` 未读取。
9. **根因**：为了减少 LLM 调用次数，将原方法的树状递归阶段细化降级为扁平单步区间定位。
10. **修改建议**：在 Phase 3 实现真正的 `RecursiveStageTree`（显式维护节点 `depth`, `parent_id`, `input_state_snapshot`, `expected_output`, `actual_output`, `status`），在 `Type_A` 下逐层细分失败阶段（Depth 0 -> 1 -> 2 -> 3），并校验 `phase_verdicts` 与首个未达标接口一致；若某层无因果切分点则自动降级为 `Type_B` 覆盖诊断。

---

### [M2-05] [P1] 目标逆向状态回归与量化连接检查器（$\Delta O_k^{\text{missing}}$, `Q_conn`）（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`、`code/v200_clean/meta_skills/03_method2_debugger.md`
2. **函数名称**：`run_method2_diagnosis`（Role 4.3 区块）
3. **代码行范围**：`method2.py [L252-L324]`、`03_method2_debugger.md [L55-L93]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2655-L2760]`（$\Delta O_k^{\text{missing}} = \text{Regress}(I_{k+1}, a_{\text{fail}}) \setminus \hat{O}_k$、量化连接检查器 $Q_{\text{conn}} \in [0,1]$）；总指令 §2.2 M2-D。
5. **当前实现行为**：Role 4.3 按锁定不变量输出 `backward_checklist`，具备 2 项程序自检（无 `VIOLATED/UNCHECKED` 或空 `repair_steps` 时追问 1 次 `L289-L304`；`upstream_stages_complete=False` 但缺有效整数时追问 1 次 `L306-L318`）；但：(1) 对 `before_observed / after_observed` **没有确定性原文引用校验**（模型可编造观测）；(2) `recovered_later` 字段在代码与 `render_for_retry()` 中均未读取；(3) `upstream_stages_complete` 缺键默认 `True`（`L281`）；(4) 不存在量化接口连接检查器 $Q_{\text{conn}}$，也没有显式计算 `expected_next_I \ actual_O` 状态差集对象。
6. **运行日志**：`T02 (SW 262)` 中 Role 4.3 多次声称已通过接线测试或给出未在观测出现的端子名，直到 Role 4.4 才标 `audit_ok=False`（且未阻断，见 `M2-06`）。
7. **测试命令**：静态审计 `method2.py:L252-L324` 与 `core/schemas.py:L772-L825`。
8. **真实结果**：具备半结构化检查表，但缺少原文引用确定性核验、`Q_conn` 量化连接评估及显式状态差集表示。
9. **根因**：证据核验完全寄望于下游 LLM Role 4.4，而未在程序层强制校验引用落地和接口差集。
10. **修改建议**：程序化校验 `backward_checklist` 中所有 `observed` 引用必须真实存在于轨迹观测（类似强化版 `_quote_in_observations`）；显式构建 `MissingStateDelta`（缺失前置/错误操作/未探索方向）与 `Q_conn` 评分器；将 `upstream_stages_complete` 改为必填校验。

---

### [M2-06] [P0] 独立事实核查审校与严格拒绝门禁（Role 4.4 `M2_AUDIT` / `P7`）（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/method2.py`、`code/v200_clean/meta_skills/03_method2_debugger.md`
2. **函数名称**：`run_method2_diagnosis`（Role 4.4 区块）
3. **代码行范围**：`method2.py [L321-L365]`（三大致命缺陷：`L321-L335`, `L346`, `L350-L353`）
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（Role 4 `P7_FACT_VERIFY_SYSTEM`：含 2 轮拒绝重写循环、第 7 条规则 `fabricates_unknown_as_cause`、两轮均失败则触发确定性 grounded fallback）；总指令 §3.7（必须修复为严格拒绝策略，禁止默认放行与保留被拒绝的原始修复步骤）。
5. **当前实现行为**：存在 **4 处实锤 P0 级 Bug**：
   - **Bug 1（默认放行，`L346`）**：`audit_ok = bool(r4.get("approved", True))`——字段缺失时默认审校通过！
   - **Bug 2（拒绝后仍保留原始污染修复，`L350-L353`）**：当 `audit_ok == False` 且 `cleaned_steps` 为空（或含被拒步骤）时，代码既不清空也不重修，而是直接**原样返回 Role 4.3 被否决的 `raw_repair[:5]`** 喂给下一轮执行！
   - **Bug 3（上游回滚上下文错位，`L321-L335`）**：当 Role 4.3 判定上游阶段 `raw_early < k_fail` 有缺陷并将 `k_fail = raw_early; z = plan.subtasks[k_fail]` 后，Role 4.4 的提示词 `p4` 把标题 `FAILED STAGE TO REPAIR` 换成了上游阶段 `z`，但 `THIS STAGE — DETAILED STEPS` 仍传的是**下游旧阶段**的 `stage_txt`！
   - **Bug 4**：`failed_checks` 字段（`03_method2_debugger.md:L108`）被代码完全丢弃；且无 2 轮拒绝重修循环与确定性 fallback。
6. **运行日志**：实测 12 条轨迹中，Role 4.4 明确判 `audit_ok == False` 的案例高频发生（`T02 SW 262` 出现 **4 次**、`T09 SW 52` **3 次**、`T04 AW 60d0b5b_1` **1 次**、`T06 AW 07b42fd_1` **1 次**、`T10 SW 141` **1 次**，合计 **10 次**！）。在 `T10` 中，Role 4.4 明确批注 `"The proposed repair steps are invalid..."`，但返回结果仍携带 `rep=['teleport to kitchen', 'look around', 'focus on thermometer']`（`steps/3420/output.txt [L71-L73]`）并直接注入下一轮！
7. **测试命令**：`steps/3396/output.txt` 统计全部 12 条轨迹的 `audit_ok` 标记 + `steps/3420/output.txt [L70-L73]` 原文核验 + `method2.py:L321-L364` 源码审查。
8. **真实结果**：10 次真实线上 `audit_ok=False` 均未被拦截重修，而是直接把修复步骤放行注入下一轮执行！
9. **根因**：Role 4.4 被写成了“尽力顺手润色文本”的软后处理，缺失严格 fail-closed 拦截、重修循环与回滚后上下文同步刷新。
10. **修改建议**：(1) `audit_ok = bool(r4.get("approved", False))` 且 `not failed_checks`；(2) `audit_ok == False` 时严禁使用 `raw_repair`，强制带 `failed_checks` 打回 Role 3 重修（最多 2 轮），2 轮仍不过则仅返回由 Role 1 确定性事实表生成的安全探测指令（grounded fallback）；(3) 上游回滚后必须同步重取上游阶段 `stage_txt` 再送审；(4) 加入程序化“无证据事实拦截器”（第 7 条规则 `fabricates_unknown_as_cause`）。

---

### [M2-07] [P0] 自底向上修复、父阶段向上重新验收与探索状态持久化（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`、`code/v200_clean/agents/executor.py`
2. **函数名称**：`run_ours_on_task`, `_record_verified_rule`, `_absorb_verified`
3. **代码行范围**：`pipeline.py [L100-L144, L210-L234, L338-L413]`
4. **原始方法依据**：总指令 §2.2 M2-F（制定修复→执行→验收当前子阶段→向上重新验收父阶段→逐级回溯→直到子任务完成；不得把单题临时修复提示或凭据写入通用技能）。
5. **当前实现行为**：实现了逐阶段前缀重放（`prefix_actions`）、上游回滚（`L338-L351`）及跨重试持久化记忆（`verified_task_rules`, `verified_discoveries`, `tried_hypotheses`）；但存在 3 处关键缺陷：(1) 因 `M2-04` 缺少递归子阶段树，**不存在“子阶段修复后逐级向上重新验收父阶段”的树状回溯闭环**；(2) **明文凭据泄露安全缺陷**：`verified_discoveries` 无脱敏检查，在 `T05 (AW v610 60d0b5b_1)` 中把 supervisor 的 Venmo 明文密码 `The Venmo password for the supervisor account is ]^JbJnD.` 原文写入跨重试账本（`steps/3420/output.txt [L64]`）；(3) `distiller.py:L352-L357` 把整题 `verified_task_rules` 盲目追加到阶段技能 `gotchas`，可能把单题临时修补混入通用技能。
6. **运行日志**：`T05 (AW 60d0b5b_1)` `M2 #1` 明确输出明文密码进入 `verified_discoveries`；`T06 (AW 07b42fd_1)` 的 `L0_follow-qualified-artists_535800` `gotchas` 混入了 Stage 0 的规则。
7. **测试命令**：`steps/3420/output.txt [L63-L68]` + `pipeline.py:L106-L130` & `distiller.py:L352-L357` 源码审查。
8. **真实结果**：仅有顶层阶段前进/回滚，缺少多层级父阶段向上复验，且存在明文密码记录与跨阶段规则串台。
9. **根因**：未区分“单题运行时会话事实（含凭据禁止落盘）”与“阶段级可复用程序知识”，且缺少父子阶段验证栈。
10. **修改建议**：建立 `BottomUpVerificationStack`（子阶段修复验收通过后必须沿递归树逐级重新核验父阶段 $O_{\text{parent}}$ 直到当前子任务完全达标）；增加程序化密钥/凭据/实例 ID 脱敏过滤器拦截 `verified_discoveries` 与 `gotchas`；严格按阶段归属隔离经验规则，禁止整题广播写入通用技能。

---

### [M2-08] [P1] 多角色分工与跨轮经验去重防震荡（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`、`code/v200_clean/agents/method2.py`
2. **函数名称**：`run_ours_on_task`, `run_method2_diagnosis`
3. **代码行范围**：`pipeline.py [L102, L298-L315, L402-L403]`、`method2.py [L170-L178]`
4. **原始方法依据**：`method_originals/03_v8`（防重复探索、跨轮动作去重、探索效率显著优于盲目重试与自由反思）；总指令 §3.11 & Phase 3。
5. **当前实现行为**：实现了 4 个 LLM 角色分工与 `tried_hypotheses` 文本展示（`method2.py:L170-L178`），在 `T05 (AW v610 60d0b5b_1)` 上使尝试次数从 v600 的 15 轮失败降至 4 轮通关；但 `tried_hypotheses` **完全是纯文本提示词软约束，没有任何程序级相似度/动作序列去重阻断**，且仅靠 `verified_task_rules` 前 40 字符做极粗糙去重（`pipeline.py:L117`）。
6. **运行日志**：`T02 (SW v610 262)` 依然耗费 **26 轮 / 452 步 / 62 分钟**（且最终第 26 轮是未接线的蒙对通关）；`T01 (SW v610 grow-fruit-53)` 依然耗费 **32 轮 / 365 步 / 42 分钟**，最终 23.0 分失败；SW v610 平均步数飙升至 **167.6 步/题**（远高于 `pass_at_n` 的 56.0 步和 `reflexion` 的 51.2 步）。
7. **测试命令**：`07_test_and_experiment_reproduction.md` 全量实验步数与轮次复算结果。
8. **真实结果**：无程序级防震荡门禁时，难题依然陷入 19–32 轮高成本循环探索。
9. **根因**：缺少 Role 1 确定性 `cross_trial_action_outcomes` 与 `repeated_cycles` 硬拦截，模型在无硬约束下反复提出高度雷同的无效修复假设。
10. **修改建议**：在 Phase 3 实现确定性修复方案查重与死路动作黑名单校验：若 Role 3 提出的 `repair_steps` 与已证伪假设高度重复或包含已证明 `no_effect / error` 动作，程序直接打回要求基于 `unexecuted_admissible` 提出新探索方向。
