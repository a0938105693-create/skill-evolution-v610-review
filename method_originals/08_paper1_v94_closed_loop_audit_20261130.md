# 论文一 V9.4 方法论真闭环深度审计与隔离重构任务书（2026-11-30）

- **基准与隔离原则**：由 `unified_core_v93/` 无损克隆至全新隔离目录 `unified_core_v94/`（以及 `exp_unified_scienceworld_v94/`、`exp_unified_appworld_v94/`）。**永久 0 字节锁死** `unified_core_v90/`、`exp_unified_alfworld_v90/`、`unified_core_v93/`、`exp_unified_scienceworld_v93/`、`exp_unified_appworld_v93/` 与 `P8_ACTOR_STEP_SYSTEM`（SHA256 `041a167e31d70951aec31bb935539607f01e902579967fe4b1897f7e0924cfa9`）。
- **核心目标**：将论文原文第 3.2–3.6 节（方法一）、第 4.2–4.4 节（方法二）、V8 规格书算法 1–7 与 V9.3 无提示回放门禁，**真正、完整、领域无关地闭环落地**到 ScienceWorld、AppWorld（及 ALFWorld 零退化）三大环境。100% 通用，0 领域硬编码词，0 测试集触碰，0 给 actor 提示答案。

---

## 一、对 `unified_core_v93/` 逐行代码 + 真实 SW/AW 轨迹审计证实的 7 大核心缺口

1. **缺口 1A（`algo1_semantic_parser.py` + `prompts_v90.py`）— 条件分支彻底丢失**：
   - `OuterControl` 与 `P1_EVENT_PARSE_SYSTEM` (`prompts_v90.py:L14-54`) 仅支持 `seq/loop`，无条件分支建模。
   - **实证**：`sw::train::mendelian-genetics-known-plant::var_23`（`"If the trait is dominant, focus on the blue box. If the trait is recessive, focus on the orange box."`）被强拆为 `stage[0]: determine trait` → `stage[1]: focus_on blue box`，整条 `recessive -> orange box` 分支被丢弃。
2. **缺口 1B（`algo1_semantic_parser.py:L179-180, L336-337`）— 假守恒（暴力覆盖 I/O 字符串）**：
   - `cleaned[idx_c].five_tuple["I"] = cleaned[idx_c - 1].five_tuple["O"]` 与 `if cur_i != prev_o: z.five_tuple["I"] = subtasks[idx - 1].five_tuple["O"]` 直接靠字符串拷成一致就放行 `conservation_ok=True`，未真实检查逻辑衔接、并列子句（如 `"and disable the rest"`）与条件分支覆盖。
3. **缺口 1C（`prompts_v90.py:L30, L321` + `algo1_semantic_parser.py:L43-45, L153-176`）— 封杀只读查询产物 + 套壳物理 `acquire`**：
   - `P1` L30 硬禁只读阶段、`algo1` L153–176 把 `find/locate/search` 强改为 `acquire`、`P8_VERIFY_POST_STATE_SYSTEM` L321 硬写 `"listing items NEVER satisfies a ... post-state"`，导致 AppWorld 中只读查询得到的数据表/列表/聚合结果/判定结论无法被承认为有效中间产物 `O_m/J_m`（反逼出 `acquire_wake_up_phone_alarm` 这种伪物理持物阶段）。
4. **缺口 2A（`algo4_contract_executor.py:L1352-1357, L1394-1395`）— `_open_code_all_gap` 绕过逐段探索与逐段验收**：
   - 开放代码空库时将全部阶段压成一个 `is_final_global_stage=True` 黑盒段。**实证**：`AW R4` 全部 48 条在线轨迹 `stage_spans` 100% 退化为单段 `[(0, 1, N, ...)]`。
5. **缺口 2B（`algo5_m2_debugger.py:L1498, L1378-1440, L1677`）— M2 跳过宏观等价核查且砍掉了 Type A 递归物理切片与 Type A/B/AB 分流**：
   - L1498 仅在 `not conservation_ok or len(subtasks)<=1` 时执行宏观等价预检，因缺口 1B 几乎全部跳过；L1677 用静态启发式采样取代了论文 Ch. 4.2.2 / V8 Algo 5 Step 3 的 `Type_A` 免执行递归二分定位（直至 $\le 4$ 步原子段，遇全段未达标自动停切转 `Type_B`）；Role 4 打回次数缩为 1 次而非论文 4.3 节的最多 2 次。
6. **缺口 2C & 2D（`batch_evolver.py:L1378, L1181-1196`）— 失败题中已验收成功段 100% 丢弃 + M2 重试退化为整题重跑**：
   - L1378 `if not d.won: continue` 扔掉所有未通关题里前序已由公开观测验收通过的成功阶段，阻断了“一子任务一子技能、后题复用前题学会的子技能”螺旋攀升；
   - L1181–1196 重试时从头全题自由重跑（retry 2 甚至设 `target_stage_idx=-1`），未锁定前序已达标阶段、未做到只靶向探索失效段 `k*`。
7. **缺口 3A / 3B / 3C（`algo5_m2_debugger.py:L901-944` + `algo6_m1_evolver.py` + `algo7_refiner.py:L1344-1650`）— 技能退化为单句/硬编码、空证据套话污染、缺少前置“阶段无提示回放”核验**：
   - 实证：`SW R2` 产出 `proc=['focus on baby baby brown bear']`、`proc=['focus on {obj}']`；`AW R4` 产出 `proc=['list alarms', 'activate target alarm']` 混吃不相关的学做菜任务 `cf6abd2_1`，并由 `summarize_overhead_as_general_pitfall` 塞入 `evidence_traj_ids=[]` 的空间搜房废话；
   - `two_stage_zero_hint_replay_gate` 未核验候选原子技能负责的 `stage_idx` 本身在无提示回放中是否经公开观测证据确认 `span.achieved == True`，允许“技能毫无作用但模型自己蒙对整题”偷渡晋升。

---

## 二、V9.4 精确施工要求（全部落盘 `unified_core_v94/`，100% 通用零领域词）

### 任务 1：`schemas.py` + `prompts_v90.py` + `algo1_semantic_parser.py`（真拆分、条件分支、只读查询产物、真守恒）
1. **显式条件分支结构**：
   - `EventSemanticFrame` 新增可选字段 `conditional_branches: List[Dict[str, str]] = field(default_factory=list)`（每项含 `cond`, `outcome`, `target`），兼容 `to_dict/from_dict`、`compact_summary()` 与 `validate_complete()`。
   - `EventSemanticFrame` 新增可选字段 `stage_kind: str = "state_change"`（合法枚举 `"state_change" | "info_query" | "conditional_branch" | "final_commit"`），向后兼容默认 `"state_change"`。
   - 升级 `P1_EVENT_PARSE_SYSTEM` 与 `P1_REPAIR_INTERFACE_SYSTEM`（仍保持 `<= 4` 顶层键，0 领域词）：
     - 允许每个子任务显式填写 `pre_cond`（入口前提 `I_m`）、`o_witness`（应完成结果 `O_m`）、`verify_evidence`（可核查公开观测证据 `J_m`）、`stage_kind` 与可选 `branches: [{"cond": "...", "target": "...", "outcome": "..."}]`；
     - 明确承认**只读查询/检索/筛选/聚合/认证/判别**产出后续阶段所需数据表、列表、聚合值、凭证或判别结论为合法有效中间阶段（`stage_kind="info_query"`），绝不强塞物理持物 `acquire("agent possesses ...")`；仅屏蔽纯无产出的空转元观察（如孤立 `look`/`observe`）；
     - 明确要求若任务包含条件分流（`if A -> X; if B -> Y`），必须保留完整条件分支在 `branches`，严禁写死单一分支字面对象丢弃另一分支；
     - 明确要求保留并列子任务、先后顺序与最终提交/聚焦阶段。
2. **消除假守恒，做真接口守恒检查（`algo1_semantic_parser.py`）**：
   - **禁止** L179–180 & L336–337 在 `verify_interface_conservation` 中把前段 `O_{m-1}` 静默覆盖写入后段 `I_m` 来伪装守恒！
   - 保留各子阶段显式独立的 `I_m`、`O_m`、`J_m`，新增确定性真实守恒核验：
     - ① 非空独立 `(I_m, O_m, J_m)`；
     - ② 前后接口衔接校验：若 `idx > 0`，要求前段 `O_{idx-1}` 与当前段 `I_idx` 在词元/核心实体/变量或语义角色上有真实衔接（或 `I_idx` 明确承接了前段产出），完全无关则判守恒不通过并触发 `P1_REPAIR_INTERFACE_SYSTEM` 实修；
     - ③ 条件分支守恒：若 `task_text` 含 $\ge 2$ 处条件分流子句（如 `\bif\b` 出现 $\ge 2$ 次，或 `if ... else / otherwise`），要求至少 1 个子阶段具备 $\ge 2$ 条 `conditional_branches` 或其 `O_m/C_m` 覆盖全部条件结果目标，否则判不守恒触发修补；
     - ④ 并列子句守恒：若 `task_text` 含显式并列第二动作子句（如 `and <verb> ...` 且非单一修饰）但单阶段/2阶段遗漏了该后置动作核心目标，触发守恒告警修补；
     - ⑤ `info_query` 阶段不再被 `_is_readonly_pseudo_stage` 误杀，也不再被 `_SEARCH_PSEUDO_VERBS` 强改成 `acquire`（当 `stage_kind == "info_query"` 或 `o_witness` 明确产出查询数据/列表/表格/聚合/判定结果时保留原生谓词！）。
3. **升级 `P8_VERIFY_POST_STATE_SYSTEM`（注意：绝不改 `P8_ACTOR_STEP_SYSTEM`！）**：
   - 在 `P8_VERIFY_POST_STATE_SYSTEM` 明确区分：
     - 若本阶段 `O_m` 属于**信息查询/检索/筛选/聚合/认证/判定（`info_query`）**，只要 `LAST EXECUTED ACTION` 执行了对应查询/认证/计算且 `LATEST PUBLIC OBSERVATION` 明确呈现了非空结果记录、数据表、聚合值、凭证或判定结论，**必须判 `"achieved": true` 并逐字引用 `obs_evidence`**；
     - 若本阶段 `O_m` 要求物理状态变更/写操作/最终提交，则纯只读查看不得判达标；
     - 若本阶段包含 `conditional_branches`，必须核查观测证实已按先前判定的条件执行了对应分支。

### 任务 2：`algo4_contract_executor.py`（恢复真正逐段探索与逐段验收 + 靶向阶段执行）
1. **移除 `_open_code_all_gap` 对逐段探索和逐段验收的绕过**：
   - 在 `contract_guided_execute` 中不再将开放代码全空库合并成单一 `is_final_global_stage=True` 黑盒段！所有多阶段计划均严格逐段渲染当前阶段 `(I_m, O_m, J_m, conditional_branches)`，通过 `verify_post_state_from_public_obs` 从公开观测原文证据确认达标后推进至下一阶段（绝不因 actor 自称 `stage_done_claim=True` 而无证据放行）。
   - 在 `deterministic_verify_target_entity_match` 中：
     - 若 `subtask_frame.conditional_branches` 非空，允许任一合法分支目标实体命中（不把条件分支错杀为实体不匹配）；
     - 若 `subtask_frame.stage_kind == "info_query"`，允许以公开观测输出数据载荷为准送交 `verify_post_state_from_public_obs` 核验。
2. **新增 `stage_evidence` 记录**：在 `StageSpan` 中增加可选字段 `verification_evidence: str = ""`，持久化记录该段达标所依据的公开观测逐字证据，供审录与方法二/方法一审计。
3. **训练期 M2 靶向前序锁定（仅限 `is_eval_or_replay=False` 且传入 `prefix_replay_actions`）**：
   - `contract_guided_execute` 新增可选参数 `verified_prefix_stages: Optional[Dict[int, List[str]]] = None`（**硬锁：`if is_eval_or_replay: assert not verified_prefix_stages`**！）。
   - 仅在训练期 M2 靶向修复失效段 `k*` 时，对于前序 `stage_idx < k*` 且在上一轮已经公开证据验收通过（且非步数饥饿/错物源头）的确定性洁净阶段，允许向该阶段优先重演已验证洁净动作前缀（若任一步环境观测报错/失配立即停止前缀重演切回正常执行），从而让下一次尝试真正聚焦探索失效段 `k*`！测试期与全部无提示回放门禁强制 `verified_prefix_stages=None`。

### 任务 3：`algo5_m2_debugger.py`（完整还原论文 Ch. 4.2–4.3 & V8 Algo 5 四角色递归归因流水线）
1. **Depth 0 宏观等价核查不再被假守恒绕过**：
   - 在 `method2_hierarchical_debug_and_regress` 中，除 `not plan.conservation_ok` 或 `len(subtasks) <= 1` 外，当出现 `submitted_but_failed`、或所有表面阶段全过但整题失败、或连续卡死在 Stage 0 且任务含条件分支/多子句时，**强制执行 `_check_macro_equivalence`** 检查宏观拆分本身是否等价完备。
2. **角色 1 多轮客观事实表增强（`checked_vs_unchecked`）**：
   - `extract_v7_deterministic_fact_table` 显式产出 `checked_vs_unchecked`：汇总多轮历史 (`prior_trajs + [failed_traj]`) 已查证动作/接口/对象集合 vs 公开未查证集合（兼容有限动作空间与开放代码空间），明确区分已查与未查，禁止把未知编造为失败原因。
3. **角色 2 显式分流裁判 (`failure_type: "Type_A" | "Type_B" | "Type_AB"`) + 角色 3A 真正恢复免执行递归物理切片定位**：
   - 确定性 + 语义分流：
     - 存在循环耗步、搜索覆盖不足且无前置/契约/提交报错 → `Type_B`（硬锁 `allow_binary_slicing = False`，禁止断头切片，完整保留全轮跨试次公开事实表）；
     - 存在前置违背、对象/参数错误、顺序错、状态反转、提交约束未满足 → `Type_A`（或兼有循环时 `Type_AB`）；
   - **当 `failure_type in ("Type_A", "Type_AB")` 且 `allow_binary_slicing` 为 True 且 `len(fault_slice) > 4` 时**：真正调用 Depth 2..3 免执行递归二分切片 `_subdivide_slice_execution_free` 逐层定位至 $\le 4$ 步原子故障切片（若子切分返回全段均未达标或无效区间则按论文 4.3 节硬约束自动中止下钻回退至 `Type_B`，绝不出现 `[Step 1, Step 2]` 断头切片！）；对于 `submitted_but_failed` 保留数据查询与最终提交步的同框对账视图。
4. **角色 4 独立审校（最多打回 2 次 + 禁止编造未知原因）**：
   - 在 `P7_FACT_VERIFY_SYSTEM` 增加第 7 条校验：`fabricates_unknown_as_cause`（严禁把未查/未知信息编造为确定失败根因）；
   - Role 4 打回重修循环从 1 次升级为**最多 2 次**（`for ver_round in range(2)`）；若 2 次均未过审，按论文 4.3 节安全退化为仅基于客观事实表 `checked_vs_unchecked` 构造无幻觉避重修正计划。
5. **彻底根治空证据空间套话污染（`summarize_overhead_as_general_pitfall`）**：
   - 当 `is_open_code_space=True` 时，**禁止**注入空间搜房/闭合容器套话；
   - 任何 `Pitfall` 必须携带真实非空 `evidence_traj_ids`（至少 1 条失败轨迹 ID），否则 `pre_replay_zero_llm_screen` 直接拒收！

### 任务 4：`algo6_m1_evolver.py` + `algo7_refiner.py` + `batch_evolver.py`（成功段独立保存复用 + 多轨迹流程归纳 + 三级无提示回放门禁）
1. **失败题的已验收成功段独立保存与阶段认证复用（`batch_evolver.py` + `hypergraph_store.py`）**：
   - 取消 `batch_evolver.py:L1378` 一刀切丢弃失败题成功段！
   - 对训练集中整题失败（`d.won == False`）但存在**经公开观测证据验收达标（`span.achieved == True`, `not span.zero_step_skipped`, 非末段且有 `verification_evidence`）**的前序阶段：
     - ① 在 `TrajStore` 独立保存该成功段轨迹切片（标注 `stage_only=True, whole_task_won=False`）；
     - ② 构建候选 `L0` 原子技能，**强制执行阶段无提示回放门禁（Gate S：`stop_after_stage_idx=stage_idx, repair_hints=None, T=0.0`）**，仅当无提示独立复现该阶段达标（且经公开观测证据再次确认 `stage_won=True`）时，允许作为**阶段认证 `L0` 技能**入库（将其源题写入 `stage_verified_probes`，**严禁**写入整题 `verified_task_ids`！），让后续训练题立刻在阶段级命中并真正复用前面学会的子技能！
2. **多轨迹可执行流程知识归纳加固（`algo6_m1_evolver.py` + `algo7_refiner.py` `pre_replay_zero_llm_screen`）**：
   - `pre_replay_zero_llm_screen` 新增纯通用质量硬门禁（0 领域词）：
     - ① 禁止退化空壳流程（如 1 步仅 2–3 词且无 `done_when` 完成准则，或 `L1` 剥离了全部步骤细节/条件分支）；
     - ② 禁止无失败轨迹证据（`len(evidence_traj_ids) == 0`）的空证据 `pitfall` 入库；
     - ③ 禁止 `procedure` / `pitfalls` 中残留凭据/令牌/数字实例 ID（复用并强化 `has_stale_or_placeholder_credential` 与 `contains_instance_numbers`）。
   - 多轨迹归纳 `_synthesize_atomic_from_multi_trajs` 显式提示保留条件分支（`case_guards` 与 `procedure_steps.when`）与可验证完成准则（`done_when`）。
3. **三级无提示回放硬门禁与精确分母记账（`algo7_refiner.py` `two_stage_zero_hint_replay_gate`）**：
   - 显式拆账并强制校验三级无提示回放（全部 `repair_hints=None, T=0.0`）：
     1. **Gate S（阶段无提示回放）**：对于原子技能，核验 `own_replay_ids` 中每个样本不仅绑定了 `cand_skill.skill_id`，而且该技能所绑定的 `stage_idx` 在回放轨迹 `stage_spans` 中**真正经公开观测确认 `span.achieved == True`**（堵死“模型绕开阶段契约蒙对整题”假晋升！）；统计 `stage_replay_passed / stage_replay_total`；
     2. **Gate A（整链独立无提示回放）**：屏蔽下层直系 `L0`，整题完整官方步数 `env.won == True`；统计 `gate_a_passed_count / gate_a_own_total`；
     3. **Gate B（受影响历史题全量回归）**：基于路由 ID + `ContentHash` 无遗漏回归 $\mathcal{A}_{\text{GateB}}$；统计 `gate_b_passed_count / gate_b_global_total`。
   - 将上述全部精确分母与阶段/整题回放详情落盘写入 `batch_merge_log.jsonl` 与技能 `mcg_audit`，确保后续审计实录 100% 自动溯源。
4. **新增纯通用端到端可审计实录导出器（`unified_core_v94/audit_trace_exporter.py`）**：
   - 提供确定性函数 `export_auditable_case_report(run_dir, target_task_ids, out_md_path)`：自动从真实运行落盘文件提取 `原任务 → 事件语义拆分 (S0+六槽+条件分支+I/O/J+守恒说明) → 每段验收标准与公开证据 → 首个失败段及观测 → M2 宏观/递归/Type_A/B 诊断与 Role 4 审校 → 靶向修复探索 → 多条成功轨迹归纳的子技能/工作流与失败证据驱动的注意事项 → Gate S/A/B 阶段与整题无提示回放分母 → 严格分列 Pass@1 / 带反馈重试 / 训练救活 / 命中复用数 / 步数与 token 开销`。

---

## 三、配套反向单元测试要求（`unified_core_v94/test_v94_unit.py`）

在保留全部 196 条既有单测 100% PASS 的基础上，新增 **10 条纯虚构通用域反向单测（`T197–T206`，0 真实测试集词）**：
- `T197`：`Algo 1` 条件分流任务保留双分支（`conditional_branches >= 2`）且单分支丢弃必被守恒拦截；
- `T198`：`Algo 1` 真守恒禁止暴力拷贝覆盖 `I_{m+1} = O_m` 蒙混过关，逻辑脱节必须触发修补；
- `T199`：`Algo 1` + `Algo 4` 正式承认只读查询产出数据表/聚合结果 (`stage_kind="info_query"`) 作为有效中间产物并通过公开观测证据验收推进；
- `T200`：`Algo 4` 在开放代码空库下不再跳过逐段验收（`_open_code_all_gap` 已移除），且 `stage_done_claim=True` 无公开证据绝不放行；
- `T201`：`Algo 5` 完整四角色分流与递归验证：`Type_A` 触发 Depth 2..3 递归物理切片收敛至 $\le 4$ 步；`Type_B` 硬锁 `allow_binary_slicing=False` 输出 `checked_vs_unchecked`；Role 4 最多打回 2 次且阻断编造未知原因；
- `T202`：`Algo 4 + BatchEvolver` 训练期 M2 靶向前序锁定仅聚焦失效段 `k*`，且 `is_eval_or_replay=True` 传入 `verified_prefix_stages` 必抛 `AssertionError`；
- `T203`：`BatchEvolver` 失败题的前序已验收成功段独立保存、经 Gate S 阶段无提示回放认证入库（仅记 `stage_verified_probes`，绝不混入整题 `verified_task_ids`），并被下一题真实命中复用；
- `T204`：`Algo 5 + Algo 7` 拦截空证据 `evidence_traj_ids=[]` 的假套话 pitfall 及开放代码空间搜房套话；
- `T205`：`Algo 7` Gate S 阶段无提示回放拦阻“整题蒙对但候选原子对应阶段 `span.achieved == False`”的假晋升，并准确输出 Gate S/A/B 三级分母；
- `T206`：`audit_trace_exporter` 端到端从运行目录导出可审计实录并严格分列 Pass@1、带反馈重试、训练救活与各级回放分母。

---

## 四、验收与合规交付门槛（缺一不可）
1. `unified_core_v90/`、`exp_unified_alfworld_v90/`、`unified_core_v93/`、`exp_unified_scienceworld_v93/`、`exp_unified_appworld_v93/` 全部 **0 字节改动**；`P8_ACTOR_STEP_SYSTEM` **0 字节改动**；
2. 全量单元测试（196 旧 + 10 新 = **206/206 PASS**）；
3. 运行 `audit_tools/grep_self_check.py` 对 `unified_core_v94/`、`exp_unified_scienceworld_v94/`、`exp_unified_appworld_v94/` 扫描 **`unexplained_violations = 0`**；
4. 提交 `@audit-verifier` 独立完成 **G0-v94 静态与防作弊合规终审 PASS** 后，立即投入 SW & AW 代表性复杂纯 `train` 小样本真机闭环验证并产出两份从头到尾可审计实录。
