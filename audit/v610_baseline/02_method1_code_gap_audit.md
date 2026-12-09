# 02. 方法一代码差距与合规性逐项审计报告（Method 1 + Lifecycle Gap Audit）

> **审计基准**：commit `0c7512e6ca39291314d3326f244b5021cd3901d4`（`code/v200_clean/`）
> **覆盖模块**：`M1_S1`（6 项，2/12 = 16.7%）、`M1_PLAN`（6 项，2/12 = 16.7%）、`M1_GEN`（7 项，2/14 = 14.3%）、`LIFECYCLE`（5 项，0/10 = 0.0%）；共 **24 项**，合计得分 **6 / 48 (12.5%)**，P0 失败/未实现 **18 项**。
> **证据准则**：每条结论均严格包含第 6 章规定的全部 10 项字段（文件路径、函数名、行范围、原方法依据、当前行为、运行日志、测试命令、真实结果、根因、修改建议），并标注状态与 `VERIFIED / INFERRED / UNKNOWN` 认识论标签。

---

## 模块一：`M1_S1` — 事件语义与技能粒度表示（得分：2 / 12 = 16.7%）

### [M1-01] [P0] 事件语义与六大语法槽位 Schema（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`
2. **函数名称**：`class VariableSpec`, `class GranularitySignature`, `class SkillNode`
3. **代码行范围**：`L18-L101`, `L368-L504`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（`EventSemanticFrame`：`S0 env_domain` + 六大语法槽位 `slot1_subject..slot6_instrument_dest_result` + 五元组 `{D_S, I, G, O, C, J}` + `stage_kind` + `conditional_branches`）；`method_originals/13_method_alignment_checklist_20261121.md [L40-L52]`。
5. **当前实现行为**：`GranularitySignature` 仅有 `action_intent: str`、`env_domain: str`、`variables: Dict[str, VariableSpec]` 三项；`SkillNode` 虽有 `precondition_I / postcondition_O / verification_criteria_J`，但缺失约束边界 `C`、显式作用域 `D_S`、施事/宾语/工具/目的地/量词/结果补语语义角色、`stage_kind`、`conditional_branches`。
6. **运行日志**：`pilot10_sw_v610/skill_library.json` 中 `L1_plant-object-in-container_8252c3` 将 `banana seed -> flower pot 1` 与 `animal -> red box` 仅凭 `action_intent="move_object_to_container"` 强行合流。
7. **测试命令**：`python3 -c "import inspect; from v200_clean.core.schemas import GranularitySignature; print(GranularitySignature.__dataclass_fields__.keys())"`（已在 AST 清点脚本运行）。
8. **真实结果**：字段集仅 `{'action_intent', 'env_domain', 'variables'}`，缺少 6 大语法槽位、约束 `C`、排斥项与 `stage_kind`。
9. **根因**：上游表示将“完整事件语义框架”过度压缩为扁平 `action_intent` 字符串与无语义角色的键值对字典，导致后续匹配、蒸馏与泛化全部失真。
10. **修改建议**：在 Phase 1 (`S1`) 定义强类型 `EventSemanticFrame`（`S0` + `slot1..slot6` + `five_tuple {D_S, I, G, O, C, J}` + `stage_kind` + `conditional_branches`），由程序硬校验字段完整性并在 60 例黄金集上验收。

---

### [M1-02] [P0] 槽位适用范围集合代数与排斥条件（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`
2. **函数名称**：`compare_variable_slot`, `_canonical_type_group`
3. **代码行范围**：`L104-L169`（核心缺陷 `L143-L146, L151-L154`）
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（`SlotValue`：`verified_subcategories ∩ unverified_subcategories == ∅`，绝对优先 `exclusions`，不得将同大类误判为范围成员）；`method_originals/01_original_paper_full_text.txt [L2240-L2340]`。
5. **当前实现行为**：`typed_same = ta != "any" and tb != "any" and ta == tb`；只要 `a.level == "range"` 且与 `b` 同属 `_canonical_type_group`（`Object` 与 `Container` 同映射为 `"entity"`，`L110`），即直接返回 `"SUBSUMES"`，完全不核对 `domain_desc`、`verified_values` 成员资格，且数据结构中根本不存在 `exclusions` 与 `unverified_subcategories`。
6. **运行日志**：`frozen_pass1_sw_v525/frozen_pass1_summary.json` 中 `L1_locate-and-focus-entity-in-room_7407d1`（仅在 `metal pot` 上验证）错误匹配了 9/10 道 unseen 题（含 `thermometer`、`mercury`、`grow-fruit`），致 `use-thermometer-405` 3 步 0 分死亡。
7. **测试命令**：Probe 1A/1B（见 `07_test_and_experiment_reproduction.md` §2）：`compare_variable_slot(range[metals: metal pot, aluminum foil | Object], concrete[adult bee | Object])` 与 `concrete[blue box | Container]`。
8. **真实结果**：`PROBE_1A: SUBSUMES`、`PROBE_1B: SUBSUMES`（仅验证过两种金属的范围被判定涵盖“成年蜜蜂”和“蓝箱子”）。
9. **根因**：把粗粒度本体大类兼容（`entity == entity`）等价为已实证范围的集合成员资格，彻底违背“未验证范围不得声明覆盖”原则。
10. **修改建议**：引入 `SlotScope`（`verified_members`, `verified_subcategories`, `unverified_subcategories`, `exclusions`, `predicate_constraints`），默认闭世界（未验证子类一律不放行，`exclusions` 绝对优先拒绝），禁止用粗大类等价替代集合成员判定。

---

### [M1-03] [P1] 多维粒度比较与调用绑定（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`
2. **函数名称**：`compare_granularity`, `match_granularity_for_call`
3. **代码行范围**：`L172-L215`
4. **原始方法依据**：`method_originals/13_method_alignment_checklist_20261121.md [L44-L55]`（5 路范围比较、约束保留、禁止丢弃额外限定条件）。
5. **当前实现行为**：`compare_granularity` 要求 `env_domain` 与 `action_intent` 精确相等并逐槽位比对（通过 `test_granularity_comparison`）；但 `match_granularity_for_call`（`L203`）允许 `sk_keys.issubset(st_keys)`，即 1 槽位技能可匹配 2–3 槽位子任务，静默忽略子任务的额外约束/目的地/量词槽位，且无交互约束（参数联合约束）检查。
6. **运行日志**：`pilot10_sw_v600/traces/scienceworld-task-3-find-animal-0_ours.json` 与 `frozen_pass1_sw_v525` 显示低 arity 技能命中高 arity 子任务时丢失地点/容器约束。
7. **测试命令**：`PYTHONPATH=.../code python -m v200_clean.tests.test_v200_unit`（`test_granularity_comparison` 通过，但未测 `issubset` 丢参场景）。
8. **真实结果**：`test_granularity_comparison` PASS，但源码 `L203` 实证允许丢弃子任务多余槽位且不核查前置/后置/排斥条件。
9. **根因**：为缓解意图槽位不一致导致的 0 召回，v600 放松为 `issubset`，以牺牲语义精确度换取召回率。
10. **修改建议**：在 `S1` 基于完整事件语义槽位实现严格语义兼容比较（核心谓词 + 语义角色 + 约束条件 + 排斥条件 + 参数交互约束），额外硬约束不可被子集匹配静默丢弃。

---

### [M1-04] [P0] 技能内容与粒度对齐静态门禁（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`
2. **函数名称**：`check_granularity_alignment`, `is_placeholder_slot_value`, `is_ungrounded_runtime_slot_value`
3. **代码行范围**：`L507-L606`（漏检点 `L579-L603`）
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2310-L2370]`（技能声明粒度与执行内容 $\text{Alignment} \to 1.0$）；总指令目标 B（不存在未处理的实例硬编码）。
5. **当前实现行为**：仅对 `vs.level == "concrete"` 检查 `val` 是否硬编码在 `workflow` 中（`L579-L590`）；对 `vs.level == "range"` **完全不检查** `verified_values` 是否硬编码在 `workflow` 里（`L591-L603`）；完全不扫描 `gotchas` 字段、也不检测未声明在 `variables` 中的单题房间/容器/常数硬编码（如 `kitchen`, `greenhouse`, `'classical'`, `22`）。
6. **运行日志**：`pilot10_sw_v610/skill_library.json` 中 `L1_focus-on-object-in-range_08ef8e` 在 `S1` 写死 `(e.g., kitchen for thermometer, outside/greenhouse for living things)` 仍通过门禁；`pilot10_aw_v610` 中 `L0_follow-qualified-artists_535800` 在 `S2` 写死 `'classical'` 和 `>= 22` 仍通过门禁。
7. **测试命令**：Probe 5（见 `07_test_and_experiment_reproduction.md` §2）：对含 `teleport to kitchen for thermometer then focus on $var.target_entity` 的 L1 调用 `check_granularity_alignment`。
8. **真实结果**：`PROBE_5: []`（返回空缺陷列表，完全放行！）。
9. **根因**：对齐检查只做 `concrete` 槽位文本匹配，未覆盖 `range` 槽位已验证取值、未覆盖 `gotchas`/前置条件，也未比对工作流中出现的环境实体常量与输入槽位集合的差集。
10. **修改建议**：将 `range.verified_values` 硬编码检测、未声明环境实体/数值/凭据常量扫描、`gotchas` 污染扫描、以及“缺失 Location 槽位时必须含探索分支/循环”纳入程序硬门禁。

---

### [M1-05] [P0] 类函数控制流解析与静态信息流门禁（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/distiller.py`、`code/v200_clean/core/schemas.py`
2. **函数名称**：`_parse_workflow`、`validate_skill_infoflow`
3. **代码行范围**：`distiller.py [L39-L62]`、`schemas.py [L609-L691]`
4. **原始方法依据**：总指令 §3.4（非法节点、悬空分支、无效引用、缺失必要连接必须明确拒绝，不允许静默改变程序）；`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（类函数可执行工作流契约）。
5. **当前实现行为**：
   - `_parse_workflow` 把非法 `kind` 静默降级为 `"action"`（`L50-L51`），并把任何 `next is None` 的非终结节点（**包括 `branch` 节点**）自动串行连向下一节点（`L59-L61`）；
   - `validate_skill_infoflow` 在 `workflow` 为空但 `procedure` 非空时直接返回 `valid=True`（`L622-L624`）；把 `no_explicit_end_success_node_reachable` 与 `undeclared_read` 仅记为 `warnings` 而非 `errors`（`L676-L689`），而全部调用方（`distiller.py:L159`, `executor.py:L79`）均**完全忽略 `warnings`**；不校验 `loop` 节点的 `{body, done}` 结构、不校验拓扑先写后读、也不检测不可退出的死循环（如 `S5 -> S5`）。
6. **运行日志**：实库 `pilot10_aw_v610/skill_library.json` 已正式入库的 `L0_follow-qualified-artists_535800` 存在 `S5 -> S5` 无限自环（`S5 [ACTION] ... -> writes: followed_artists -> S5`）且报 `undeclared_read:S5:current_artist_id`，却获 `replay_verified=True` 入库！`L0_retrieve-spotify-artists_999efa` 的 `S2 [LOOP body->S1]` 跳回硬编码 `page_index=0` 的 `S1`。
7. **测试命令**：Probe 3（`_parse_workflow` 传入 `parallel_fork` 和 `branch(next=None)`）与 Probe 4（对自环 + 无 `end_success` + `undeclared_read` 技能调用 `validate_skill_infoflow`）。
8. **真实结果**：`PROBE_3: [('S1', 'action', 'S2'), ('S2', 'branch', 'S3'), ('S3', 'action', None)]`；`PROBE_4: {'valid': True, 'errors': [], 'warnings': ['no_explicit_end_success_node_reachable', 'undeclared_read:S1:undeclared_var']}`。
9. **根因**：解析器采用容错静默修补，信息流检查器把致命控制流/数据流错误降级为无人读取的 `warnings`，未实施支配树/强连通分量（SCC）死循环检测。
10. **修改建议**：`_parse_workflow` 改为严格拒绝（返回结构化解析错误，零静默改图）；`validate_skill_infoflow` 将 `end_success` 不可达、未声明读、先读后写、无出口 SCC 死循环、非法 `loop` 边、未产出 `outputs` 全部升级为硬拒绝 `errors`。

---

### [M1-06] [P1] 符号参数化机制（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/distiller.py`
2. **函数名称**：`_auto_parameterize_slots`
3. **代码行范围**：`L163-L205`
4. **原始方法依据**：总指令 §3.3（禁止仅用表面字符串替换参数化；须验证变量来源、语义角色、真实引用及无隐藏常量）。
5. **当前实现行为**：对每个 `concrete` 槽位值做大小写不敏感的正则全文替换，且不解析代码 AST 或语法边界。当参数值为常见词（如 `"glass"`）或已位于模板语法内（如 `apis.${spotify}.search_artists`）时直接破坏语义与代码语法。
6. **运行日志**：真实入库的 `pilot10_aw_v610/skill_library.json` 中 `L0_retrieve-spotify-artists_999efa` 节点 `S1` 产生非法嵌套模板 ``apis.${$var.spotify_app}.search_artists(...)``。
7. **测试命令**：Probe 2（输入 `"pick up glass from glass table and put in blue box"`，槽位 `source_entity="glass"`, `destination_container="blue box"`）。
8. **真实结果**：`PROBE_2: pick up $var.source_entity from $var.source_entity table and put in $var.destination_container`（无关短语 `"glass table"` 被破坏为 `"$var.source_entity table"`）。
9. **根因**：企图用无语义正则后处理修补 9B 蒸馏器的硬编码，反而在正确模板和复合词上引入二次损坏。
10. **修改建议**：废除盲目正则覆盖式参数化；改为程序化 AST/Token 级引用核验 + 拒绝返工循环，强制要求作者在声明变量绑定的同时提供明确参数角色与来源检查。

---

## 模块二：`M1_PLAN` — 方法一先规划后生成与技能检索（得分：2 / 12 = 16.7%）

### [M1-07] [P0] Plan-then-Generate 初始长程规划与子任务数量自适应（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/planner.py`、`code/v200_clean/meta_skills/01_task_flow_planner.md`
2. **函数名称**：`build_and_verify_task_plan`, `_parse_subtasks`
3. **代码行范围**：`planner.py [L36-L107, L266-L335]`；`01_task_flow_planner.md [L4, L8-L26]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2213-L2285]`（Plan-then-Generate 正交规划、$O_{m_j} \equiv I_{m_{j+1}}$）；`method_originals/07_paper1_v93_plannable_generalization_spec_20261130.md`（`GlobalSkillBlueprint` 四类决策：`Bind / Reuse / Expand / Create`）；总指令 §3.8。
5. **当前实现行为**：实现了先规划后执行骨架与阶段 `I/O/J` 声明，但 Prompt 硬限子任务数为 `"2..3 (at most 4)"`（`01_task_flow_planner.md:L4,L8`，`planner.py:L322` `"2 to 4"`）；`task_requirements` 检查必填键后即丢弃（从未存入 `TaskPlan` 也不传给 `PLAN_VERIFIER`）；未输出四类技能决策表（复用/扩展/新建/组合）。
6. **运行日志**：`T01 (SW v610 grow-fruit-53)` 复杂多阶段种植任务（取种子→找土→放土→种植→浇水→等待生长→focus 成熟香蕉）被压缩错拆，第 2 次重规划甚至丢掉 `focus` 终局且臆造 `activate-bee-hive`。
7. **测试命令**：`grep -n "2\.\.3\|at most 4\|2 to 4" code/v200_clean/meta_skills/01_task_flow_planner.md code/v200_clean/agents/planner.py`（已通读验证）。
8. **真实结果**：`01_task_flow_planner.md:L4,L8` 与 `planner.py:L322` 硬写死 2–4 子任务上限；`TaskPlan` 结构体无 `task_requirements` 与 `skill_decisions` 字段。
9. **根因**：为减少 9B 拆出冗余微步骤而拍脑袋写死 2–4 阶段上限，同时把 `GlobalSkillBlueprint` 简化为扁平列表。
10. **修改建议**：取消人为 2–4 硬上限，改为按因果里程碑与状态跃迁数自适应规划；在 `TaskPlan` 中持久化 `task_requirements` 与四类技能决策清单（`REUSE / ADAPT / EXPAND / CREATE`），并由程序校验 100% 需求覆盖。

---

### [M1-08] [P0] 规划器真值核验与未验证计划拦截（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/planner.py`、`code/v200_clean/agents/pipeline.py`、`code/v200_clean/meta_skills/01_task_flow_planner.md`
2. **函数名称**：`build_and_verify_task_plan`, `run_ours_on_task`
3. **代码行范围**：`planner.py [L355-L430]`、`pipeline.py [L78-L82, L268-L286, L319-L336]`、`01_task_flow_planner.md [L60, L75]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2250-L2295]`（$O_{m_j} \equiv I_{m_{j+1}}$ 守恒强制验证）；总指令 §3.8。
5. **当前实现行为**：
   - `planner.py:L418-L430` 在 `max_revisions` 耗尽后直接返回 `verified_chaining=False` 的破损计划，`pipeline.py:L78, L270, L319` **从不检查 `plan.verified_chaining`**，直接投入执行！
   - `planner.py:L373, L380` 用 `is False` 判定 `chaining_ok` 与 5 项 `stage_checks`，键缺失时默认通过；
   - `01_task_flow_planner.md:L75` 仅写 `"missed_reuse": []` 却未定义字典结构，而 `planner.py:L390` 要求 `isinstance(x, dict) and x.get("should_reuse_intent") in catalog_by_intent`，形成 Schema 失配死代码。
6. **运行日志**：Phase 0 审计的 12 条真实轨迹中，**8/12（66.7%）在 `plan.verified_chaining == False` 状态下直接执行**（`T01, T04, T05, T06, T08, T09, T11, T12`）！例如 `T05 (AW v610 60d0b5b_1)` 明知 `stage 1 slot 'refund_amount'` 是非法运行时占位 `'last_request_amount'` 仍放行，导致通关 100 分却 `L0+=0`；`T06 (AW 07b42fd_1)` 明知 `artist_list=artist_list` 违规仍放行，导致脏槽位污染入库 L0 和 L1。
7. **测试命令**：见 `06_failure_trace_analysis.md` 12 条轨迹 `plan.verified_chaining` 统计脚本（`steps/3396/output.txt`）。
8. **真实结果**：8/12 轨迹 `plan_verified=False` 仍直接执行并继续蒸馏入库。
9. **根因**：把规划核验器做成了“最多尝试 2 轮、不过也照跑”的软建议而非结构硬门禁。
10. **修改建议**：将结构性硬错误（空变量、运行时占位、槽位名/意图名违规、需求未覆盖、`O->I` 断裂）设为不可绕过的硬阻塞门禁（fail-closed，缺键判 `False`）；修复 `missed_reuse` Schema 并把 `reuse_intent` 显式传入 Verifier。

---

### [M1-09] [P0] 阶段完成核验器（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/executor.py`、`code/v200_clean/meta_skills/02_stage_verifier.md`
2. **函数名称**：`verify_stage_with_anchor`, `_quote_in_observations`
3. **代码行范围**：`executor.py [L238-L353, L678-L700]`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（真实阶段状态验收、防错误/文档伪证）；`02_stage_verifier.md [L6-L30]`。
5. **当前实现行为**：
   - **默认放行 Bug**：`executor.py:L306` 要求 `required_keys=["checks", "target_fabricated", "verified"]`，但 **`L311-L352` 全程从未读取 `res.get("verified")`**！即便 LLM 明确返回 `"verified": false` 并写出 `gap`，只要每条 check 标 `met=True` 且引用在文本中出现，即强制判 PASS；
   - `_quote_in_observations` 不排除 `env.is_error_observation` 和 `show_api_doc` 文档输出；
   - `executor.py:L680, L699` 将**含前序阶段的整条 `steps`** 以 `anchor_from_step=0` 传入，前序观测可跨阶段作证；
   - 缺少分页拉满（返回 `[]`）等检索完备性校验字段。
6. **运行日志**：`T03 (AW 302c169_3)`、`T04 (AW 60d0b5b_1)` 与 `T11 (AW e3d6c94_3)` 均发生 Stage 0/1 仅拉取第 0 页即被阶段核验器误判完成并冻结前缀，随后在下游阶段反复失败触发回滚。
7. **测试命令**：静态源码审计 `executor.py:L295-L353`（直接验证无 `res.get("verified")` 引用）。
8. **真实结果**：`verified` 字段完全未使用；错误/文档观测未过滤；跨阶段旧观测未隔离。
9. **根因**：过度依赖 LLM 自行拆 `checks`，却漏检顶层布尔否决权、未隔离步骤窗口和错误观测、未做程序化分页/状态检查。
10. **修改建议**：硬逻辑 `and bool(res.get("verified", False))`；将证据匹配严格限定在**当前阶段非报错、非文档步**；为 `value` 类检查分离 `original_quote`/`final_quote` 与步骤序校验；加入分页/容器检索完备性显式检查项。

---

### [M1-10] [P0] 技能检索优先级与语义适用性门禁（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/executor.py`、`code/v200_clean/meta_skills/07_retrieval_verifier.md`
2. **函数名称**：`SkillLibrary.match_for_subtask`
3. **代码行范围**：`executor.py [L54-L134]`（反转排序 `L91-L100`）
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2395-L2460]` & `docs/02_four_methods_core_mechanisms.md §1.2(5)`（**低抽象优先精确命中，不完全匹配时再沿抽象边向上回退**）；`method_originals/13_method_alignment_checklist_20261121.md [L78-L83]`。
5. **当前实现行为**：`executor.py:L91-L100` 给 `L1` 赋分 `340 + 15*level + ... >= 355`，而给精确匹配 `L0` 仅赋分 `335 + 5 <= 340`——**高抽象 L1 永远压过精确匹配的 L0**！前置召回硬依赖 `action_intent` 字符串精确相等；LLM 适用性门禁仅检查排序前 2 个候选且将 4 项检查压成单一布尔 `applicable`。
6. **运行日志**：`frozen_pass1_sw_v525` 与 `frozen_pass1_sw_matched10` 几乎全部命中宽泛的 L1 技能而非具体 L0，在 `use-thermometer-405` 与 `find-plant-225` 上引发负向迁移（raw 82/25 分 -> ours 0/0 分）。
7. **测试命令**：Probe 6（在库中同时放入精确匹配 `L0_exact` 与覆盖它的 `L1_broad`，调用 `lib.match_for_subtask(sub_q, llm=None)`）。
8. **真实结果**：`PROBE_6: L1_broad`（精准匹配的 L0 被更宽泛的 L1 覆盖！）。
9. **根因**：打分公式人为偏向高 `level`，直接颠倒了论文的“精确优先、逐级上溯”检索序。
10. **修改建议**：严格按 `L0 精确匹配 -> L1 成员验证匹配 -> L2 成员验证匹配` 排序；基于 `EventSemanticFrame` 结构化检索替代裸字符串 `action_intent`；将 `07_retrieval_verifier` 升级为逐项布尔核验表（前置兼容、无未声明硬编码、范围成员成立、副作用一致）。

---

### [M1-11] [P0] 技能审校门禁与回放准入（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/distiller.py`、`code/v200_clean/meta_skills/05_skill_reviewer.md`
2. **函数名称**：`review_skill_quality`, `finalize_skill_quality`, `verify_and_admit_skill_by_replay`
3. **代码行范围**：`distiller.py [L125-L160, L243-L260, L368-L475]`
4. **原始方法依据**：总指令目标 B（未通过验证的技能不得入正式库）；`method_originals/08_paper1_v94_closed_loop_audit_20261130.md`（Gate S / Gate A）。
5. **当前实现行为**：
   - **双重默认放行 Bug（`distiller.py:L153-L160`）**：(a) 若模型设 `approved: true` 但同时填了 `blocking_issues`，代码直接跳过 `blocking_issues` 返回 PASS；(b) 若模型设 `approved: false` 但 `blocking_issues` 为空或字典未用 `"detail"` 键，则 `issues == []`，函数依然返回 `(True, [])` = PASS！
   - `05_skill_reviewer.md:L10` 把单题硬编码房间/容器藏在名为 `hardcoded_secret` 的类别中，导致 9B 持续漏放 `HARDCODED_TELEPORT_ROOM` 技能；
   - 回放仅验证单次原题通关/阶段过关，未检验关键因果动作（如 `T12 SW 99` 没测温直接猜 `blue box` 满分、`T02 SW 262` 没接线直接猜 `blue box` 满分）。
6. **运行日志**：实库统计显示 6 个库中 51 条正式入库技能里有 **26 条 (51.0%)** 存在硬编码、死循环、假槽位、占位符或语义错乱等明确缺陷（见 `05_skill_library_audit.md`）。
7. **测试命令**：静态审计 `distiller.py:L152-L160` + 全库静态扫描脚本（`steps/3393/output.txt`）。
8. **真实结果**：`review_skill_quality` 存在 `approved=False` 仍返回 `True` 的逻辑漏洞；实库存在带无限自环、硬编码房间与错位范围值的已入库技能。
9. **根因**：审校逻辑把 `approved` 标志当成是否解析 `blocking_issues` 的开关而非独立否决门，且缺失确定性常量/因果覆盖校验。
10. **修改建议**：硬规则 `ok = bool(res.get("approved", False)) and not blocking and not static_errors`（任一不成立即拒绝）；拆分 `hardcoded_instance_context` 与 `hardcoded_secret` 为独立程序检测+审校类别；回放准入增加因果前置动作检查。

---

### [M1-12] [P1] 四类技能决策与操作目录契约对齐（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/planner.py`、`code/v200_clean/agents/executor.py`
2. **函数名称**：`SkillLibrary.operation_catalog`, `_conform_to_catalog`
3. **代码行范围**：`executor.py [L136-L189]`、`planner.py [L241-L263]`
4. **原始方法依据**：`method_originals/07_paper1_v93_plannable_generalization_spec_20261130.md`（`GlobalSkillBlueprint` 四类决策：`Bind / Expand / Refine / Create`）；总指令 Phase 2（四类技能决策输出完整率 100%）。
5. **当前实现行为**：`operation_catalog` 向规划器提供现有技能的 `action_intent` 与槽位名，`_conform_to_catalog` 按 `reuse_intent` 对齐槽位，但随后 `reuse_intent` 被丢弃（不入 `SubtaskSpec`），`PLAN_VERIFIER` 无法检查；系统未输出显式的四类决策（直接复用/参数扩展/新建原子/组合流程）。
6. **运行日志**：`pilot10_sw_v600/skill_library.json` 与 `pilot10_sw_v610/skill_library.json` 中同类操作出现多套同义碎片意图：`locate_and_focus_object`、`focus_on_object`、`pick_up_seed`、`pick_up_object`、`measure_temperature_and_conditionally_place`、`conditional_place_object`。
7. **测试命令**：`PYTHONPATH=.../code python -m v200_clean.tests.test_v200_unit`（`test_operation_catalog_reuse_and_retract` PASS）+ 6 份技能库 `action_intent` 统计。
8. **真实结果**：基础目录查询通过单测，但跨任务同构操作意图碎片化，且缺失四类决策结构字段。
9. **根因**：仅靠 `action_intent` 字符串规范目录，未将四类技能决策一等公民化并纳入计划 Schema 与核验门禁。
10. **修改建议**：在 `SubtaskSpec` 中显式增加 `skill_decision ∈ {REUSE, EXPAND, REFINE, CREATE, COMPOSE}` 及 `target_skill_id`，由程序校验每个子任务的决策合法性与契约一致性。

---

## 模块三：`M1_GEN` — 方法一双轨泛化：抽象层级 + 流程层级（得分：2 / 14 = 14.3%）

### [M1-13] [P0] 单维递进可规划泛化路径（`L0 -> L1 -> L2` & `IMMUTABLE_ANCHOR_SLOTS`）（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/abstractor.py`、`code/v200_clean/agents/pipeline.py`
2. **函数名称**：`explore_and_abstract_skill_l0_to_l1`, `run_ours_on_task`
3. **代码行范围**：`abstractor.py [L65-L173, L493-L519]`、`pipeline.py [L422-L447]`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（严格 `L0 -> L1 -> L2` 单维递进、`IMMUTABLE_ANCHOR_SLOTS = {"slot3.predicate", "slot1.subject"}`、`EXPANDABLE_SLOT_PRIORITY`、禁止同时放宽多维或由两个单独验证维度推断任意组合有效）；总指令 §2.1 M1-A。
5. **当前实现行为**：
   - `abstractor.py:L120` 明确提示 `"Propose relaxing all existing concrete variable slots that vary across tasks"`——**一次性同时放宽全部槽位**（如 `L1_locate-and-focus-object-in-scienceworld_877752` 同时将 `target_entity` 与 `target_location` 提升为 `range`，仅在 2 个点 `(metal pot, kitchen)` 与 `(aluminum foil, living room)` 上验证就宣称覆盖笛卡尔积！）；
   - 硬编码产出 `level=1`（`L496`），`pipeline.py:L427` 对 `library.is_covered_by_l1(l0_sk)` 直接 `continue`——**完全没有 `L1 -> L2` 路径**；
   - 无 `IMMUTABLE_ANCHOR_SLOTS` 锚点槽位锁。
6. **运行日志**：全部 6 份技能库（51 条技能）中 `L2` 技能数恒为 **0**；`L1_plant-object-in-container_8252c3` 同时放宽 `source_entity` 和 `destination_container`，且仅靠 2 个对角点 `(banana seed, flower pot 1)` 与 `(animal, red box)` 就宣称覆盖。
7. **测试命令**：`grep -rn "level=2\|l1_to_l2\|IMMUTABLE_ANCHOR" code/v200_clean/`（结果为空）。
8. **真实结果**：0 处 `L1 -> L2` 实现，0 处锚点槽位锁，所有多槽位 L1 均为单步多维放宽且无组合验证。
9. **根因**：把“多步逐维规划泛化 (`L0->L1->L2`)”简化为单函数 `explore_and_abstract_skill_l0_to_l1` 的一次性放宽。
10. **修改建议**：在 Phase 4 实现独立规划状态机：`L0 -> L1` 严格只选 1 个可变维度（按 `EXPANDABLE_SLOT_PRIORITY` 锁定锚点槽位）；`L1 -> L2` 仅在已有 `L1` 上选择第 2 个正交维度并显式构造跨维组合测试网格。

---

### [M1-14] [P0] 正向探针 + 负向/对抗边界探针与范围收缩（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/abstractor.py`、`code/v200_clean/meta_skills/06_range_abstractor.md`
2. **函数名称**：`explore_and_abstract_skill_l0_to_l1`
3. **代码行范围**：`abstractor.py [L115-L186, L200-L380]`、`06_range_abstractor.md [L8-L28]`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（步骤 4–6：提出风险假设、构造正向探针 + 对抗探针 `P4b` + 负向边界探针 `neg_probes=2`；失败时自动更新 `exclusions` 收缩范围）；总指令 §2.1 M1-A & Phase 4。
5. **当前实现行为**：只从 `pool_filtered[:80]` 选最多 `max_probe_tasks=2` 个正向探针，且 `L144` 扣减 `len(lib_sibs)`（库内有 2 个兄弟时直接 **0 主动探索**）；全程 **0 负向探针、0 对抗边界探针、0 风险假设枚举、0 范围收缩逻辑**（探针失败仅跳过，不记录 `exclusions`）。
6. **运行日志**：`T08 (SW v600 find-animal-0)` 抽象日志显示 `multi_task_replay_failed(base=False, siblings=2/2)` 直接放弃；`T06 (AW 07b42fd_1)` `L1_filter-artists-by-min-followers-range_6c2357` 仅在相邻整数 `[22, 23]` 做 1 个正向探针即晋升，0 负向/边界探针。
7. **测试命令**：`grep -rn "neg_probe\|negative_probe\|adversarial\|exclusion\|contraction" code/v200_clean/`（结果为空）。
8. **真实结果**：负向/对抗探针与范围收缩机制代码量为 0。
9. **根因**：v610 将泛化简化为“找到 1 个相似题跑通就行”的乐观归纳，缺失证伪驱动的边界探索。
10. **修改建议**：在 Phase 4 为每个候选泛化维度强制生成：潜在风险假设列表 + ≥5 正向变体探针 + ≥5 负向/边界探针，正负探针均须经过真实环境执行，任何负向误放行或边界失败自动写入 `exclusions` 收缩声明范围。

---

### [M1-15] [P0] 多轨迹归纳、共性规程与多任务零提示回放认证（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/abstractor.py`
2. **函数名称**：`explore_and_abstract_skill_l0_to_l1`
3. **代码行范围**：`L224-L250, L410-L639`
4. **原始方法依据**：`method_originals/03_paper1_method12_pseudocode_v8_20261126.md`（多条异质成功轨迹综合归纳 `P4` 聚类、条件分支显式化、严格多任务独立回放门禁）。
5. **当前实现行为**：具备 `>=2` 个不同实证值提升准则（`L430-L455`）、`SUBSUMES` 校验（`L514`）及多任务零提示回放（`L542-L635`）；但存在 4 处缺陷：(1) `same_intent` 命中直接绕过 `SIBLING_MATCHER`（`L225-L232`）且不检 `var_type`/语义同构，致 `banana seed` 与 `animal` 合流成畸形 `L1_plant-object-in-container_8252c3`（`domain_desc="any seed entity"` 却含 `verified_values=['animal', 'banana seed']`）；(2) `lib_replay_targets` 重建兄弟计划异常被 `except Exception: pass` 静默吞掉（`L420-L421`）；(3) 多题回放失败在兄弟题上时，Diff 精炼（`L593-L600`）未传入该兄弟题成功切片；(4) 未校验 L1 流程不包含单个实例硬编码（见 `M1-04`）。
6. **运行日志**：`T01 (SW v610 grow-fruit-53)` 的失败任务 Stage 1 产出的 `L0_plant-banana-seeds-in-pots_73a46c` 与 `find-animal-0` 合流产出了带 `animal` 的 `"any seed entity"` L1（`steps/3404/output.txt [L7-L24]`）。
7. **测试命令**：`steps/3404/output.txt` 原文渲染检查 + `abstractor.py` 源码审计。
8. **真实结果**：多任务回放框架存在，但语义聚类、异常吞没与硬编码泄漏导致已认证 L1 语义严重错乱。
9. **根因**：仅凭 `action_intent` 字符串与 `Object == Object` 做兄弟合并，缺乏事件语义同构门禁与失败可观测性。
10. **修改建议**：移除 `except Exception: pass` 静默吞错；以 `EventSemanticFrame` 语义核验替代 `same_intent` 短路；Diff 精炼必须同时传入全部失败兄弟题的成功/失败切片；结合 `M1-04` 封杀 L1 内硬编码。

---

### [M1-16] [P1] 后验校准闭环（V9.3 校准 A `MACRO_MISSING_STAGE` & 校准 B `Empirical Split`）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/abstractor.py`、`code/v200_clean/agents/pipeline.py`
2. **函数名称**：（缺失）
3. **代码行范围**：无对应实现
4. **原始方法依据**：`method_originals/07_paper1_v93_plannable_generalization_spec_20261130.md`（后验校准 A：当全局缺失阶段导致失败时触发 `MACRO_MISSING_STAGE` 规划修订；后验校准 B：0-LLM 动作序列 Jaccard 相似度 `<0.25` 强制拆分、`>=0.50` 合并，`Empirical Split` 在 Gate-A 后自动分裂不兼容子类）。
5. **当前实现行为**：代码中完全没有实现 `MACRO_MISSING_STAGE` 或基于轨迹动作集 Jaccard 相似度的 `Empirical Split`。
6. **运行日志**：`L1_plant-object-in-container_8252c3`（种香蕉籽 vs 搬运活体动物）因无 Jaccard 轨迹差异拆分而被强行合并进同一 L1。
7. **测试命令**：`grep -rn "jaccard\|EmpiricalSplit\|empirical_split\|MACRO_MISSING_STAGE" code/v200_clean/`（结果为空）。
8. **真实结果**：0 处实现。
9. **根因**：v200_clean 重写时遗漏了 V9.3 规格中的两大后验校准机制。
10. **修改建议**：在 Phase 4 实现 0-LLM 轨迹动作 Jaccard 门禁（`<0.25` 强制拒绝合并并分裂为独立子类，`>=0.50` 才允许共性归纳）以及 `MACRO_MISSING_STAGE` 规划回调通道。

---

### [M1-17] [P0] 流程层级组合泛化（`composite_workflow`, `call_graph`, `E_comp`, 参数绑定与 `S_mid`）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`、`code/v200_clean/agents/abstractor.py`、`code/v200_clean/agents/pipeline.py`
2. **函数名称**：（缺失）
3. **代码行范围**：无对应实现
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2285-L2430]`（$s^{\text{plan}}$ 复合规划超边技能与类 PyTorch 层次调用）；`method_originals/03_paper1_method12_pseudocode_v8_20261126.md` & `04_paper1_method12_pseudocode_20tasks_20261125.md`（`SkillContract` 严格区分 `atomic_skill` 与 `composite_workflow`，含显式 `call_graph`、`param_bindings`、`S_mid`、`skeleton_sig`、`return_spec`）；总指令 §2.1 M1-B & Phase 5。
5. **当前实现行为**：整个 `v200_clean/` 中只存在原子级 `SkillNode`（`L0/L1`），**0% 实现流程层级组合泛化**；既没有复合技能数据 Schema（`call_graph`、子技能显式调用、参数绑定、中间状态 `S_mid`、并行/条件/回退），也没有复合流程识别器、合成器与执行器。
6. **运行日志**：全部 6 份历史技能库（51 条技能）中复合流程技能数为 **0**；跨任务重复出现的组合流程（如 `locate_and_focus -> measure_temperature_and_conditionally_place`、`list_artists -> filter_artists -> follow_artist`）始终停留在割裂的单阶段 L0/L1。
7. **测试命令**：`grep -rn "composite_workflow\|call_graph\|skeleton_sig\|E_comp\|S_mid" code/v200_clean/`（结果为空）。
8. **真实结果**：0 处实现（0%）。
9. **根因**：工程迭代聚焦在单阶段 L0/L1 调通，从未开发方法一的第二轨道（M1-B 流程层级组合泛化）。
10. **修改建议**：在 Phase 5 实现完整 `CompositeSkill` Schema（显式 `callee_skill_ids`, `call_graph`, `param_bindings`, `intermediate_states S_mid`, `control_flow {seq/branch/loop/fallback}`, `termination_criteria`）、共性流程挖掘器与复合执行回放引擎。

---

### [M1-18] [P0] 复合技能联合作用域约束（`EnforceJointScopeBoundedByCallees` & Wave 2 门禁）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/core/schemas.py`、`code/v200_clean/agents/abstractor.py`
2. **函数名称**：（缺失）
3. **代码行范围**：无对应实现
4. **原始方法依据**：`method_originals/04_paper1_method12_pseudocode_20tasks_20261125.md` & `08_paper1_v94_closed_loop_audit_20261130.md`（`EnforceJointScopeBoundedByCallees`：复合技能声明作用域严禁超越被调子技能作用域交集；Wave 2 门禁 W2-G1..W2-G4：`dangling_callee_count == 0`、`half_overlap_rate == 0.00%`）。
5. **当前实现行为**：因 `M1-17` 缺失，本项为 0% 未实现。
6. **运行日志**：无复合技能可执行校验。
7. **测试命令**：`grep -rn "EnforceJointScope\|dangling_callee\|W2-G" code/v200_clean/`（结果为空）。
8. **真实结果**：0 处实现。
9. **根因**：依赖 `M1-17` 流程级复合技能轨道。
10. **修改建议**：在 Phase 5 与 `M1-17` 同步实现确定性作用域交集校验器与悬空引用检查器（W2-G1..W2-G4），确保复合技能永不声明超出子技能能力的范围，且未满足前置条件的子技能调用率为 0。

---

### [M1-19] [P1] 技能超图结构与层次抽象边（`PARTIAL` | `1/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/executor.py`、`code/v200_clean/core/schemas.py`
2. **函数名称**：`class SkillLibrary`, `SkillNode.parent_or_children_ids`
3. **代码行范围**：`executor.py [L42-L235]`、`schemas.py [L387]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2395-L2455]` & `03_v8`（正式技能超图 $H_{\text{lib}} = (V_{\text{skill}}, E_{\text{hyper}}, E_{\text{abst}})$，有向无环抽象边 + 复合超边 + 引用完整性约束）。
5. **当前实现行为**：`SkillLibrary` 仅是扁平字典 `Dict[str, SkillNode]`，仅用单一字符串列表 `parent_or_children_ids` 混存父子 ID；无类型化的 `E_abst` 与 `E_hyper` 边表、无 DAG 无环性检验、无悬空边校验。
6. **运行日志**：`pipeline.py:L186-L187` 在覆盖 L0 时通过遍历字符串列表原地替换 `parent_or_children_ids`，若子技能被 `retract` 则可能留下悬空引用。
7. **测试命令**：静态审计 `executor.py:L42-L235` 与 `schemas.py:L368-L390`。
8. **真实结果**：仅实现扁平容器 + 弱引用字符串列表，未实现超图数据结构与图不变式校验。
9. **根因**：早期原型采用最简 `dict` 存储技能，未按论文超图模型抽象图存储层。
10. **修改建议**：在 Phase 6 (`S4`) 将 `SkillLibrary` 升级为强类型 `SkillHypergraph`（显式维护 `nodes`, `abst_edges`, `comp_hyperedges`, 版本索引与图不变式验证器）。

---

## 模块五：`LIFECYCLE` — 技能生命周期、版本隔离与零退化（得分：0 / 10 = 0.0%）

### [LC-01] [P0] 候选区与正式技能库隔离（`PROVISIONAL` / `stage_verified_probes`）（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`、`code/v200_clean/agents/executor.py`
2. **函数名称**：`_admit_stage`, `SkillLibrary.add`
3. **代码行范围**：`pipeline.py [L153-L208]`、`executor.py [L48-L49]`
4. **原始方法依据**：`method_originals/15b_preregistration_v103_20261207.md [L1-L28]`（阶段认证技能必须隔离在 `PROVISIONAL` 候选区，`stage_verified_probes` 与全题认证 `verified_task_ids` 严格分离）；总指令目标 B & Phase 6。
5. **当前实现行为**：`SkillLibrary` 只有一个 `self.skills` 正式库字典；即使整题失败（如 `T01 grow-fruit-53`, `won=False, best_score=23.0`），其 Stage 0/1 通过单阶段回放后直接写入 `library.skills` 且记入 `verified_task_ids`，并立刻被 `abstractor.py` 用于合并生成正式 `L1`！
6. **运行日志**：`pilot10_sw_v610/skill_library.json` 中来自失败任务 `grow-fruit-53` 的 `L0_retrieve-banana-seeds_4f7ce1` 与 `L0_plant-banana-seeds-in-pots_73a46c` 直接进入正式库，且后者立刻催生出畸形 `L1_plant-object-in-container_8252c3`。
7. **测试命令**：`steps/3393/output.txt [L122-L129]` 技能库审计结果核验。
8. **真实结果**：无候选区隔离，失败任务的中间阶段技能直接污染正式库与泛化库。
9. **根因**：阶段级准入与正式库发布合二为一，未实现 `CANDIDATE / PROVISIONAL / VERIFIED / DEPRECATED` 生命周期状态机。
10. **修改建议**：在 Phase 6 实现候选区（`candidate_store`）与正式库（`formal_registry`）物理分离；单阶段通过但整题未验证的技能仅进 `PROVISIONAL` 且分离 `stage_verified_probes` 与 `verified_task_ids`，严禁未达标候选进入正式检索或触发 L1 晋升。

---

### [LC-02] [P0] Copy-on-Write 不可变版本与 L0 不可变保护（`FAIL` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`
2. **函数名称**：`_admit_stage`
3. **代码行范围**：`L169-L190`
4. **原始方法依据**：`method_originals/08_paper1_v94_closed_loop_audit_20261130.md`（Copy-on-Write、L0 不可变、全版本可追溯）；总指令 §3.10 & Phase 6。
5. **当前实现行为**：当新题靠方法二修复通过且存在同粒度旧 `L0` (`prev`) 时，`pipeline.py:L185` 直接 `library.skills.pop(prev.skill_id, None)` **永久删除旧 L0**，无版本号、无旧版快照留存、无只读不可变保护。
6. **运行日志**：`T10 (SW v610 use-thermometer-141)` 的 `live.jsonl` 记录 `superseded=[{'old': 'L0_focus-on-thermometer_24f9c4', 'new': 'L0_focus-on-thermometer_729c57'}]`；`pilot10_sw_v525` 同样发生 `L0_locate-and-focus-thermometer_ea665b -> L0_locate-and-focus-thermometer_c7a579` 原地删除。
7. **测试命令**：`steps/3456`（`SUPERSEDED CHECK IN LIVE.JSONL`）与 `pipeline.py:L169-L190` 源码检查。
8. **真实结果**：两轮实验各发生 1 次无备份原地覆盖删除旧 L0；且 `T10` 新写入的 `L0_focus-on-thermometer_729c57` 反而硬编码了 `Precondition (I): Agent is in the bedroom.` 与 `kitchen`。
9. **根因**：为避免“同粒度双份 L0 冗余”而采用了粗暴的 `pop + overwrite`，违背 Copy-on-Write 不可变原则。
10. **修改建议**：引入不可变版本记录（`skill_family_id`, `version`, `content_hash`, `parent_version_id`, `status`），更新永远写入新版本副本（Copy-on-Write），旧版本转为 `ARCHIVED` 可随时一键回滚，严禁物理删除历史已验证版本。

---

### [LC-03] [P0] 影响域分析与历史已验证任务全量回归回放（Gate B & `ContentHash`）（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`、`code/v200_clean/agents/abstractor.py`
2. **函数名称**：`_admit_stage`, `explore_and_abstract_skill_l0_to_l1`
3. **代码行范围**：`pipeline.py [L184-L190]`、`abstractor.py [L540-L635]`
4. **原始方法依据**：`method_originals/08_paper1_v94_closed_loop_audit_20261130.md`（Gate B：基于 `ContentHash` 计算受影响历史任务最小影响域并 100% 回归回放，`forgetting_rate == 0.00%`）；总指令目标 F & §3.10。
5. **当前实现行为**：
   - 覆盖旧 L0 时，`pipeline.py:L188` 直接把 `prev.verified_task_ids` 拼接到 `final_sk.verified_task_ids`（`list(dict.fromkeys(prev.verified_task_ids + final_sk.verified_task_ids))`），**对旧 L0 的全部历史任务（如 `use-thermometer-45`）执行了 0 次回归回放**！
   - 新增 L1 后，只回放当前 `targets_to_replay`（`base` + 本次探测兄弟），不对库中可能被新 L1 路由抢占（尤其因 `M1-10` L1 压过 L0）的全部历史已验证任务做影响域回归。
6. **运行日志**：`T10 (SW v610 use-thermometer-141)` 中 `L0_focus-on-thermometer_729c57` 宣称 `ver=['scienceworld-task-10-use-thermometer-45', 'scienceworld-task-10-use-thermometer-141']`，但日志证明 `use-thermometer-45` 从未用 `729c57` 回放过！
7. **测试命令**：检查 `T10` 原始轨迹 `scienceworld-task-10-use-thermometer-141_ours.json` 与 `pipeline.py:L184-L190`。
8. **真实结果**：历史已验证任务回归回放覆盖率 **0%**；虚假继承 `verified_task_ids`。
9. **根因**：缺失任务影响域分析器与 Gate B 回归测试执行器，用字符串列表拼接冒充历史任务已验证。
10. **修改建议**：在 Phase 6 实现 `ImpactAnalyzer`（基于路由匹配集与调用超边图计算受影响历史任务集合）与 Gate B 强制全量回放门禁；任何一条历史已验证任务退化即拒绝发布并保持旧版本。

---

### [LC-04] [P0] 自动回滚与原子提交事务（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/executor.py`、`code/v200_clean/agents/pipeline.py`
2. **函数名称**：`SkillLibrary.retract`（仅单题内阶段撤回）
3. **代码行范围**：`executor.py [L212-L220]`
4. **原始方法依据**：`method_originals/08_paper1_v94_closed_loop_audit_20261130.md` & 总指令 Phase 6（原子提交与回归自动回滚）。
5. **当前实现行为**：只有单题运行期内用于上游失败回滚的 `library.retract(task_id, from_stage_idx)`；技能库演化操作（新增 L0/L1/复合技能、替换、拆分）没有任何事务快照（`begin / verify / commit / rollback`），且 `retract` 不还原之前被 `_admit_stage` 删掉的 `prev` 旧 L0！
6. **运行日志**：一旦 `_admit_stage` 在某阶段覆盖了跨题旧 L0，即使后续阶段失败触发 `retract`，旧 L0 也已永久丢失（`VERIFIED` 于源码 `pipeline.py:L185` 与 `executor.py:L212-L220`）。
7. **测试命令**：静态审计 `executor.py:L212-L220` 与 `pipeline.py:L184-L190, L338-L343`。
8. **真实结果**：无事务隔离，无跨题回滚，被覆盖旧 L0 无法恢复。
9. **根因**：直接操作可变全局 `library.skills` 字典，无快照/事务层。
10. **修改建议**：在 Phase 6 引入事务型 `SkillRegistryTransaction`（在克隆快照上执行变更与 Gate A/B 回归，全过才原子切换指针，任一失败自动丢弃快照并记录审计日志）。

---

### [LC-05] [P1] L1 增量演化与失败范围收缩（`NOT IMPLEMENTED` | `0/2` | `VERIFIED`）
1. **文件路径**：`code/v200_clean/agents/pipeline.py`、`code/v200_clean/agents/abstractor.py`
2. **函数名称**：`run_ours_on_task`, `SkillLibrary.is_covered_by_l1`
3. **代码行范围**：`pipeline.py [L427-L431]`、`executor.py [L206-L210]`
4. **原始方法依据**：`method_originals/01_original_paper_full_text.txt [L2360-L2410]`（持续演化、边界发现与收缩）；`method_originals/03_v8`（增量扩充 `verified_subcategories` 或收缩 `exclusions`）。
5. **当前实现行为**：一旦某意图生成了任意一条 L1，`library.is_covered_by_l1(l0_sk)` 返回 `True`（因 `M1-02` 的同类型无条件 `SUBSUMES`），`pipeline.py:L427` 永远 `continue` 跳过，该 L1 既不会吸收新实证值、也不会在复用失败时收缩范围或拆分。
6. **运行日志**：`pilot10_sw_v610` 中 `L1_locate-and-focus-object-in-scienceworld_877752` 自第 1 题生成后，`verified_values` 永久冻结在 `['aluminum foil', 'metal pot']`，后续 6 题再未更新或收缩。
7. **测试命令**：静态审计 `pipeline.py:L422-L447` 与 `pilot10_sw_v610/skill_library.json` 演化过程。
8. **真实结果**：L1 一经创建即僵化，0 增量完善与 0 范围收缩逻辑。
9. **根因**：用 `is_covered_by_l1` + `abstracted_intents` 集合做一次性的“已抽象跳过”截断。
10. **修改建议**：实现 L1 复用反馈闭环：复用成功且落在未验证子类时按 CoW 扩充 `verified_members`；复用失败经 M2 归因为边界不适时自动写入 `exclusions` 收缩范围或触发 `Empirical Split`。
