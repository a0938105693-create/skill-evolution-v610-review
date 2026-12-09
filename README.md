# Agent Skill Self-Evolution (`v200_clean` / `v610`) — Pro 模型深度审阅与诊断包

> 本仓库专门为网页端 Pro 模型整理，完整包含：**全部可运行源码 (`v200_clean`)、研究者原始方法提示词（逐字未改）、方法论完整原文与历次重构方案、SW/AW 全量实验日志与量化对比表、真实入库技能渲染全文、以及 5 个关键成败轨迹解剖与现存核心架构问题清单**。

---

## 一、项目目标与铁律约束

1. **核心研究目标（同构智能体技能自演化）**：
   - 仅使用单一本地量化小模型 **`Qwen3.5-9B-quantized.w4a16`**（单卡 A100，32K 上下文，无任何更强教师模型），在 **ScienceWorld (`SW`)** 与 **AppWorld (`AW`)** 两个长程交互基准上，从空技能库（From Scratch）出发，自主规划、攻克难题、提炼强类型控制流技能（`L0`）、向上范围抽象（`L0 -> L1`），并在**完全未见测试集上以冻结技能库单次 `pass@1` (`T=0.0`, 零方法二、零重试)** 显著超越裸 9B。
2. **四大核心研究贡献（不可妥协）**：
   - **变量参数化可核验层级规划 + 统一操作词表复用**（Agent 1 + Agent 2）；
   - **逐子任务隔离攻克 + 方法二四角色因果归因与渐进探索积累**（Agent 3 + Agent 4）；
   - **ICML NSI 风格强类型控制流技能 + 粒度与内容精确对齐 + 单阶段零提示回放认证**（Agent 5）；
   - **可比较变量组偏序（`L1 SUBSUMES L0`）的向上范围泛化抽象 + 精准零负迁移检索**（Agent 6）。
3. **三条不可违背的工程铁律**：
   - **严禁领域补丁 / 硬编码规则**：`core/`、`agents/`、`meta_skills/` 内严禁出现任何领域词、任务名、正则补丁或特定环境逻辑（环境自身交互协议严格隔离在 `envs/` 中；每次迭代经 `grep` 验证 `ZERO DOMAIN WORDS: CLEAN`）。
   - **严格对齐 Codex 官方评测协议**：SW `simplifications="easy", max_steps=30, score>=100.0`；AW 官方 `official_minimal.ipynb` 提示模板、`max_steps=50, world.evaluate().success`。
   - **测试期严格零泄漏与零提示**：冻结 `pass@1` 评测集与训练集及 L1 探索池 100% 互斥；测试与单阶段回放阶段通过 `assert` 硬禁止注入方法二提示、累积规则与任务发现。

---

## 二、仓库导航（建议 Pro 模型阅读顺序）

| 优先级 | 路径 | 内容说明 |
| :---: | :--- | :--- |
| **1** | `docs/00_user_original_prompts_verbatim.md` | **研究者原始全部 48 条方法提示词与迭代批评（逐字提取，最核心的原始意图真源）** |
| **1** | `method_originals/01_original_paper_full_text.txt` | **方法原文全文（50 页原始论文/PPT 推导稿：统一建模、四大局限性机理、方法一~四数学证明与破局设计）** |
| **2** | `method_originals/02_method_walkthrough_and_details_20261121.md` ~ `17_early_findings.md` | **全部原始补充材料**：例子推演与细节补全、方法一/二 V8 与 20 题完整规范伪代码、多智能体分工约束蓝图、V6 双轨泛化、V9.3/V9.4 可规划泛化闭环规范、方法三/四机理蓝图、全 11 节硬约束重审与预注册协议（共 19 份） |
| **2** | `docs/01_method_theory_and_system_framework.md` & `02_four_methods_core_mechanisms.md` | 方法论完整典藏版与四大核心方法实施总纲 |
| **3** | `docs/05_comprehensive_audit_v500.md` & `docs/06_complete_spec_and_acceptance_v510.md` | 此前全面代码审查、v500/v510 重构方案与各模块契约验收标准 |
| **3** | `docs/03_method1_method2_oral_report.md` & `docs/04_skill_writing_and_evolution_diagnosis.md` | 方法一/方法二深度实证报告与技能撰写链路诊断 |
| **4** | `code/v200_clean/meta_skills/01_*.md ~ 07_*.md` | **7 个核心智能体角色的系统提示词**（规划器、规划核验器、方法二四角色、阶段核验器、技能审校器、向上抽象器、检索适用性门禁） |
| **4** | `code/v200_clean/core/schemas.py` & `code/v200_clean/agents/*.py` | 完整干净源码：`schemas.py`, `planner.py`, `executor.py`, `method2.py`, `distiller.py`, `abstractor.py`, `pipeline.py` |
| **5** | `experiments/diagnostics/01_rendered_skill_libraries.md` | **真实演化入库的全部技能 `render_for_actor()` 全文 + 静态信息流/粒度对齐检查结果** |
| **5** | `experiments/diagnostics/02_*.md ~ 06_*.md` | **5 个最具代表性的真实轨迹解剖**（`SW grow-fruit-53`、`SW 262`、`AW 302c169_3`、`AW 60d0b5b_1`、`AW 07b42fd_1`） |
| **6** | `experiments/pilot10_*` & `experiments/frozen_pass1_*` | 各版本原始 `run.log`、`summary.json`、`live_compact_summary.json` 与 `skill_library.json` |

---

## 三、截至目前全版本量化实验总览

### 1. ScienceWorld (`SW`) 训练期 10 题（Codex `train[:10]`）

| 方法 / 版本 | 训练期通过数 (`solved_all`) | 平均最高分 (`avg_score`) | 关键说明 |
| :--- | :---: | :---: | :--- |
| `raw_9b` (Pass@1) | `2/10 (20.0%)` | `37.0` | 同随机种子基线 |
| `error_pattern` (`K=4`) | `3/10 (30.0%)` | `60.9` | 同随机种子基线 |
| `reflexion` (`K=4`) | `4/10 (40.0%)` | `58.4` | 同随机种子基线 |
| `pass_at_n` (`K=4`) | `5/10 (50.0%)` | `67.2` | 同随机种子基线 |
| `ours_v200 (v525)` | `8/10 (80.0%)` | `88.7` | 仅 `grow-fruit-53 (18.0)` 与 `262 (69.0)` 未过；`L0=10, L1=4` |
| **`ours_v200 (v610, 已跑完 7/10 题)`** | **`6/7 (85.7%)`** | **`89.0`** | **此前反复失败的硬骨头 `262` 已爬坡至 `100.0`（26 轮）**，`use-thermometer-141` `4` 轮 `100.0`；仅 `grow-fruit-53` 卡在 `23.0`；当前库 `L0=8, L1=3` |

### 2. ScienceWorld (`SW`) 严格未见测试集 冻结 `pass@1` (`T=0.0`, 零方法二/零重试)

| 评测实验 | `raw_9b_pass1` | `ours_frozen_pass1` | 核心发现 |
| :--- | :---: | :---: | :--- |
| **v525 未控检索（原未见 10 题）** | `3/10 (30.0%, avg=57.2)` | `4/10 (40.0%, avg=58.2)` | 命中 `9/10` 含大量伪命中（`L1_locate-and-focus-entity-in-room` 因 `compare_variable_slot(range, None)=SUBSUMES` 留出未绑定 `$var.target_location`，直接炸掉 3 题至 `0.0`） |
| **Exp 1：三层受控检索（同 `v525` 库，原未见 10 题）** | `3/10 (30.0%, avg=48.9)` | `3/10 (30.0%, avg=50.7)` | 伪命中降为 **`0`**；命中干净 `L1_move-object-to-container` 的 `find-animal-225/226` 均从 `25.0 → 100.0`；其余题因旧库覆盖面不足未命中 |
| **Exp 2：精确粒度匹配未见 10 题（既有干净技能 + 受控检索）** | `1/10 (10.0%, avg=36.9)` | **`4/10 (40.0%, 4x) / avg=77.4 (+40.5)`** | `test-conductivity-417`: `10→100` (12 步)；`lifespan-94`: `0→100` (7 步)；`use-thermometer-214`: `76→100`；并定位修复了局部 `writes` 变量 `$var.measured_temperature` 被误拒的 Bug |

### 3. AppWorld (`AW`) 训练期（Codex `train_order[:10]`）

| 方法 / 版本 | 前 3 题同题对比 | 全 10 题基线 | 关键说明 |
| :--- | :---: | :---: | :--- |
| `raw_9b` (Pass@1) | `0/3 (0.0%, avg=55.8)` | `0/10 (0.0%, avg=57.9)` | 全 4 基线在前 3 题全军覆没 |
| `pass_at_n` (`K=4`) | `0/3 (0.0%, avg=84.4)` | `2/10 (20.0%, avg=81.5)` | — |
| `reflexion` (`K=4`) | `0/3 (0.0%, avg=84.4)` | `0/10 (0.0%, avg=70.0)` | — |
| `error_pattern` (`K=4`) | `0/3 (0.0%, avg=84.4)` | `1/10 (10.0%, avg=74.0)` | — |
| `ours_v200 (v525, 止于第 5 题)` | `1/3 (33.3%)` | 前 5 题 `1/5`（4 题卡在 `80–89`） | 暴露出非末阶段提前交卷与上游漏分页未回滚 |
| **`ours_v200 (v610, 已完前 3 题)`** | **`3/3 (100.0%, avg=100.0)`** | 第 4 题 `6104387_2` 耗时过长（>2 小时） | `302c169_3` 上游回滚 `100.0`；`60d0b5b_1` 引入防震荡账本后从 15 轮 `85.7` 降至 **4 轮 `100.0`**；`07b42fd_1` `100.0` + 3 条 L0 + 1 条 L1 |

---

## 四、现存 6 大核心瓶颈（亟需 Pro 模型从架构根源会诊！）

我们在 `v600 -> v610` 中已经修复了：双轨持久记忆（`verified_task_rules` + `verified_discoveries`）、已证伪假设防震荡账本（`PRIOR FALSIFIED REPAIR HYPOTHESES`）、强制上游完整性审计与回滚（`upstream_stages_complete` + `earliest_defective_stage_idx`）、非末阶段提前交卷隔离、以及三层精准检索门禁。**但实跑暴露出以下 6 个更深层的根源问题，诚请 Pro 模型给出通用、零补丁的系统级重构方案：**

### 问题 1：高层级规划与核验（Agent 1 + Agent 2）的“因果 I/O 充分性”与“对象属性接地”失效
- **实证案例**：见 `experiments/diagnostics/02_sw_grow_fruit_53_v610_failure_anatomy.md`。
- **现象**：`INITIAL OBS` 明确给出了 `flower pot 1/2/3 (containing nothing)`、`shovel`、`jug`、`sink (turned off)`、`bee hive (door is closed)`、`door to outside`；任务要求 `grow a banana ... growing several plants ... focus on the grown banana`。但规划器：
  1. 只把种子放进空花盆（完全遗漏取土 `soil`、浇水 `water` 与多盆 `several plants`），Agent 2 仅做了字面 `O_i -> I_{i+1}` 衔接检查就判 `chaining_ok=True`，未做**因果前置充分性反证**；
  2. 把 `door is closed` 的容器 `bee hive` 臆造为需要 `activate` 的设备（`activate-bee-hive`），且即便环境反复返回 `not something that can be activated`，由于只有 Trace-Blind 的 Role 4.1 有权设置 `plan_revision_needed=True`，看过报错的 Role 4.3 **无权宣告“该阶段后置条件在物理上不可达”并立刻触发重规划**，反而把错误认知写入记忆污染了 Replan #2；
  3. Replan #2 竟把末阶段退化为 `examine_obj(flower pot 1)`，彻底弄丢了任务原文的 `focus on the grown banana`，且 `verified_chaining=False` 时仍回退强行执行了破损计划。
- **核心问题**：如何设计通用的、适合 9B 的 **Agent 1 + Agent 2 因果 I/O 完备性 + 对象可操作性（Affordance）核验闭环**，以及 **方法二对“不可达阶段目标”的即时证伪重规划机制**？

### 问题 2：大预算爬坡效率与耗时失控（从 26 轮 / 2 小时 → 如何在 4–8 轮内收敛？）
- **实证案例**：见 `03_sw_262_v610_26attempt_win_anatomy.md` 与 `AW 6104387_2`（>120 分钟）。
- **现象**：放宽预算到 `per_stage=6, total=28, replan=2` 后，虽然硬骨头 `SW 262` 成功从 `64.0` 爬到了 `100.0`，但耗时 **62 分钟 / 26 轮 / 452 步**；`AW 6104387_2` 单题耗时超过 **2 小时**。
- **根因推测**：
  1. 每次重试几乎从头摸索长阶段，方法二（4 次 LLM 调用/轮）在 9B 上容易陷入细节局部修补，缺乏对“当前仍未探明的未知机制”的**主动信息探测（Information-Gathering Probe）**策略；
  2. 失败阶段内如果每轮只试 1 个点子并跑满 20–50 步，大量 LLM 调用浪费在重复试错和长上下文重复核验（每 2 步调一次 `SUBTASK_VERIFIER_SYSTEM`）。
- **核心问题**：在仅用 9B 且零领域补丁的前提下，如何重构方法二与阶段执行器，让复杂多约束任务在 **4–8 轮内高效收敛**，同时兼顾高通过率与合理耗时？

### 问题 3：已满分通关的任务却“沉淀不出 L0 技能”（`L0+=0` 失血严重）
- **实证案例**：见 `03_sw_262`, `04_aw_302c169_3`, `05_aw_60d0b5b_1` 三个解剖报告！
  - `AW 302c169_3`（`100.0` 通关）→ **`L0+=0`**（Stage 0 因 9B 蒸馏时未在 workflow 里写出 `$var.target_alarm_name` / `$var.time_offset_minutes` 被对齐检查拦截；Stage 1 单阶段零提示回放得了 `87.5` 未达 `100.0` 被拒）；
  - `AW 60d0b5b_1`（4 轮 `100.0` 通关）→ **`L0+=0`**；
  - `SW 262`（26 轮 `100.0` 通关）→ **`L0+=0`**！
- **核心问题**：辛辛苦苦攻克的高难度题目（恰恰是最有价值的技能来源！），在蒸馏阶段因为：(a) 9B 蒸馏器偶发遗漏槽位引用或把局部细节写漏，(b) 单阶段零提示回放只在 `T=0.0` 测一次 + 1 次 Diff 精炼，导致高价值技能大面积流失。**如何在不放松严谨门禁（零假技能）的前提下，大幅提高“已通关难阶段 → 高质量 L0 技能”的提炼成功率与零提示回放稳定度？**

### 问题 4：技能质量尾巴——1 槽位 L0 仍可能把单题特定房间/容器写死在 `workflow` 里
- **实证案例**：见 `01_rendered_skill_libraries.md` 中的 `L0_locate-and-focus-animal_1791f0`（虽然声明槽位只有 `target_entity=animal`，但 `workflow` 直接写死了 `S1: teleport to greenhouse`, `S2: open bee hive`！）。
- **根因**：因为 `greenhouse` 和 `bee hive` 不在 `granularity.variables` 中，确定性检查 `check_granularity_alignment` 检测不到，9B 担任的 `05_skill_reviewer.md` 也漏放了它（目前靠检索期 `07_retrieval_verifier.md` 兜底不让它误命中，但本身污染了技能库纯净度并阻碍了向上抽象）。
- **核心问题**：如何在蒸馏（`distiller.py`）和审校（`05_skill_reviewer.md`）源头，把“单题特定路径（去 greenhouse 开 bee hive）”彻底提纯为**通用搜索/探索控制流**（`loop` 遍历房间与容器定位 `$var.target_entity`），并稳定通过零提示回放？

### 问题 5：操作意图碎片化与向上抽象（`L0 -> L1`）覆盖率偏低
- **现象**：虽然引入了统一 `operation_catalog`，但在不同任务或新场景下，9B 规划器仍容易为同一类操作起不同 `action_intent` 名或不同槽位集合（导致 `same_intent_l0` 匹配不到，只能走训练池 `ABSTRACTION_PLANNER`）；此外，当前每题只允许抽象/探测 1 个意图（`break`），且 AW 许多高价值技能因为问题 3 连 L0 都没入库，直接阻塞了 L1 形成。
- **核心问题**：如何设计更紧凑、规范、低冗余的**技能图谱/意图聚类与向上范围泛化机制**，让 10 题训练就能产出覆盖面广、复用率高的高纯度 L1 核心技能簇？

### 问题 6：冻结 `pass@1` 泛化上限与小模型（9B）指令遵循能力适配
- **现象**：在精确粒度匹配的 10 道严格未见 SW 题上（Exp 2），`ours_controlled_pass1` 将裸 9B 从 `1/10 (avg=36.9)` 提升到了 **`4/10 (avg=77.4)`**（显著正迁移，4 倍通过率），但仍有 6 道题停在 `55–89` 分而非 `100.0`（例如 `use-thermometer-61/171/132` 分别拿了 `76 / 89 / 85`）。
- **核心问题**：面向 9B 参数量的执行器，**NSI 控制流技能应采用怎样的表达形式、粒度切分与绑定注入方式**，才能让 9B 在冻结 `pass@1`（零重试、零反思）下把 `76–89` 分的准满分题稳定推到 `100.0`？

---

## 五、给 Pro 模型的具体审阅请求

请 Pro 模型结合 `docs/00_user_original_prompts_verbatim.md`（研究者原始提示词）、`code/v200_clean/`（全部源码与 7 个 `meta_skills`）以及 `experiments/diagnostics/`（真实技能与成败轨迹解剖），重点给出：
1. **逐模块深度体检**：对照研究者原始提示词，指出哪些关键设计在当前 `v200_clean` 实现中跑偏、弱化或存在结构性 Bug；
2. **针对上述 6 大瓶颈的源头级重构方案**（严禁任何领域补丁/硬编码，全部为通用多智能体架构、算法或 Meta-Skill 设计，且充分考虑 **Qwen3.5-9B** 的推理与格式遵循边界）；
3. **具体可落地的改动优先级清单**（精确到文件、函数、数据结构与 Prompt 协议），目标是在 SW 与 AW 上实现**训练期高收敛效率（接近 100% 且耗时可控）+ 高技能沉淀率 + 冻结 `pass@1` 相比裸 9B 的大幅稳定领先**。
