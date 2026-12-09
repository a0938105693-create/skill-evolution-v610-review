# Phase 1F 独立验证、范围代数性质证明与失败归因总报告

> **执行原则**：先冻结独立测试集（SHA-256 锁定且与 66 例旧黄金集 **0 重叠**），再在**未修改的 `4f3d7c4` 代码**上运行真实评测；**仅针对 1F-B 属性测试实锤证明的 2 处确定性数学缺陷修复 `scope_algebra.py`**，对 `semantic_parser.py` 保持 100% 原样不刷规则、不伪造泛化结论；v610 基线零修改；未进入 Phase 2。

---

## 一、冻结测试集清单（先冻结、后测试）

| 独立测试集 | 样本规模 | 与 66 例黄金集重叠 | SHA-256（测试前锁定） | 文件路径 |
| :--- | :---: | :---: | :---: | :--- |
| **1F-A 独立复杂事件语义集** | **200 例**（覆盖全部 12 类语言/逻辑现象，每类 22–39 例） | **0** | `4eb79456...8a3099` | [phase1f_a_independent_200.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/phase1f_a_independent_200.json) |
| **1F-B 范围代数属性测试集** | **2,400 组**（10 项数学/语义性质，确定性种子 `20261209`） | N/A | 固定源码可复现 | [test_phase1f_b_scope_algebra_properties.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/property_tests/test_phase1f_b_scope_algebra_properties.py) |
| **1F-C 独立复杂长程任务集** | **30 道任务**（144 必要事件 / 143 关键事件 / 119 依赖边） | **0** | `509082b1...05f8a9` | [phase1f_c_complex_tasks_30.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/phase1f_c_complex_tasks_30.json) |
| 标注规范与冻结清单 | — | — | — | [00_annotation_guideline.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/00_annotation_guideline.md), [benchmark_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/benchmark_manifest.json) |

---

## 二、Phase 1F-A 结果：200 例独立复杂事件语义解析（诚实证实规则解析器泛化局限）

在**完全未修改**的 `v700_clean/core/semantic_parser.py`（`4f3d7c4`）上运行 SW/AW 双环境评测（日志：[phase1f_baseline_sw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/logs/phase1f_baseline_sw.log)、[phase1f_baseline_aw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/logs/phase1f_baseline_aw.log)）：

| 指标 | 实测值（200 例独立集） | 结论 |
| :--- | :---: | :--- |
| 核心谓词准确率 | **51.50% (103 / 200)** | 远低于 66 例自测的 100%，未收录动词（如 `reimburse`, `calibrate`, `dispute`）与被动语态导致高频失配 |
| 参数语义角色准确率 | **61.31% (542 / 884)** | 宏/微角色 **Precision = 34.66%、Recall = 31.12%、F1 = 32.79%** |
| 关键约束召回率 / 遗漏率 | **54.70% (128 / 234)** / **遗漏 45.30%** | 丢失 `"not yet"`, `"unless"`, `"at most"`, `"neither...nor"`, `"between X and Y"` 等复杂约束 |
| 量词识别准确率 | **75.50% (151 / 200)** | `both` / `a pair of` / `at most N` / 嵌套子句内量词失败较多 |
| 条件分支准确率 / 正类召回率 | **91.50%** / **正类召回 43.33% (13 / 30)** | `if...then...otherwise` 稳定，但 `unless`、`in case`、`when...if...` 未识别 |
| **完全事件结构匹配率（Exact Match）** | **10.00% (20 / 200)** | **多事件嵌套句 0.0% (0/25)、多参数交互 0.0% (0/24)、状态动作混淆 3.7% (1/27)** |

**科研结论（`VERIFIED`）**：彻底证实科研负责人判断——纯正则/词表驱动的 `semantic_parser.py` **不具备复杂未见自然语言的通用解析能力**。其准确定位应是“**确定性校验器与简单规范句快速解析器**”；面向复杂自然语言必须坚持“**冻结 9B LLM 生成结构化 `EventSemanticFrame` 候选 + Phase 1 程序硬校验与确定性五元组编译（`compile_and_validate_llm_frame_candidate`）**”。

---

## 三、Phase 1F-B 结果：范围代数 2,400 组自动化属性测试（捕获并修复 2 项真实数学 Bug！）

### 3.1 修复前（未修改 `4f3d7c4`）实锤捕获 214 个反例

在 2,000 组随机+对抗属性测试中，未修改的 `scope_algebra.py` 得分仅 **1,786 / 2,000 (89.30%)**，暴露出 **2 个确定性算法缺陷**：

1. **缺陷 B1（`P4` 失败 74 / 200 — 跨子类排斥域未继承导致语义集合包含失效）**：
   - 最小反例（见 [phase1f_b_counterexamples_baseline_unmodified_4f3d7c4.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/error_cases/phase1f_b_counterexamples_baseline_unmodified_4f3d7c4.json) `PROP_001`）：`A` 声明 `verified_subcategories=["cat_beta"], exclusions=[]`，`B` 声明 `verified_subcategories=["cat_beta"], exclusions=["item_c"]`（其中 `taxonomy["item_c"] = ["cat_beta"]`）。原代码只检查 `b_excl & (a_inst | a_sub)` 字符串交集为空，便误判 `A ⊆ B`；然而对成员 `x = item_c`，`x ∈ A` 成立，而 `B` 排斥 `x` 返回 `CONFLICT`，直接违反集合包含定义 $\forall x: x \in S(A) \Rightarrow x \in S(B)$！
2. **缺陷 B2（`P9` 失败 140 / 200 — 缺失必需交互约束与前后置条件逻辑冲突未校验）**：
   - `70/70` 失败：当 `B` 要求交互约束 `same_vendor` 而 `A` 未声明该约束时，原代码直接返回 `EXACT_MATCH`；
   - `70/70` 失败：当 `A` 前置条件为 `container_locked=true` 而 `B` 为 `container_locked=false` 时，原代码未做可判定 `key=value` 命题冲突校验，直接返回 `EXACT_MATCH`！

### 3.2 数学修复与适用条件界定（修复后 2,400 / 2,400 = 100.0% 零反例！）

依据 Phase 1F 规则 2（“除非新测试证明存在确定性缺陷”），对 [scope_algebra.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/scope_algebra.py) 实施严格集合论修复：
- 新增 `_exclusion_disjoint_from_domain()`：对双 `DOMAIN_SET` 强制校验排斥继承（覆盖直接实例、子类归属与多标签跨子类桥接实体如 `item_g ∈ [cat_alpha, cat_beta]`；在无 `taxonomy` 证明不相交时闭世界保守拒绝）；
- 新增 `_extract_explicit_kv_propositions()`、`_compare_prop_requirements()` 与 `_compare_interaction_constraints()`：将可判定的显式 `key=value` 前置/后置命题与多变量交互约束纳入笛卡尔积偏序合取（同键异值 -> `CONFLICT`，前提/约束更强方包含更弱方，不可比 -> `DISJOINT`）。

| 数学性质 | 修复前 (`4f3d7c4`) | 修复后 (`post_scope_algebra_fix`) | 状态 |
| :--- | :---: | :---: | :---: |
| `P1` 反身性 (`A == A`) | 200 / 200 (100%) | **200 / 200 (100.0%)** | **PASS** |
| `P2` 反对称性与对称性 | 300 / 300 (100%) | **300 / 300 (100.0%)** | **PASS** |
| `P3` 传递性 (`A<=B & B<=C => A<=C`) | 400 / 400 (100%) | **400 / 400 (100.0%)** | **PASS** |
| `P4` 方向一致性与语义集合包含可靠性 | **126 / 200 (63.0%, 74 失败)** | **200 / 200 (100.0%, 0 失败)** | **PASS (FIXED)** |
| `P5` 排斥优先（覆盖子类冲突） | 200 / 200 (100%) | **200 / 200 (100.0%)** | **PASS** |
| `P6` 未验证成员闭世界拒绝 | 200 / 200 (100%) | **200 / 200 (100.0%)** | **PASS** |
| `P7` 变量语义角色保持（主宾/工具目的地互换） | 150 / 150 (100%) | **150 / 150 (100.0%)** | **PASS** |
| `P8` 环境域 `S0` 隔离 | 150 / 150 (100%) | **150 / 150 (100.0%)** | **PASS** |
| `P9` 多变量交互约束与前置条件冲突 | **60 / 200 (30.0%, 140 失败)** | **200 / 200 (100.0%, 0 失败)** | **PASS (FIXED)** |
| `P10` 多标签桥接排斥继承 + 后置冲突 + 联合多维传递性 | （新增压力项） | **400 / 400 (100.0%, 0 失败)** | **PASS** |
| **合计** | **1,786 / 2,000 (89.30%)** | **2,400 / 2,400 (100.00%)** | **PASS** |

> **严格数学适用边界声明**：上述偏序性（精确到外延等价）严格限定在：**（a）受控闭世界分类表 `taxonomy` + 排斥继承；（b）显式可判定 `key=value` 前后置命题与集合型交互约束；（c）任意不可判定的复杂一阶逻辑公式（如嵌套 $\forall/\exists$ 或 $\land/\lor$ 蕴含）保守返回 `DISJOINT`/`CONFLICT`，绝不默认放行匹配**。修复后在 SW & AW 双环境全量重跑 Phase 1A–1E 与 Probe 1–8，**0 回归**（日志：[phase1_regression_after_fix_sw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/logs/phase1_regression_after_fix_sw.log)）。

---

## 四、Phase 1F-C 结果：30 道独立复杂长程任务结构完整性（诚实报告未达标）

在冻结的 30 道复杂任务（144 必要事件 / 143 关键事件 / 119 依赖边 / 65 项终局验收）上评测当前 Phase 1 模块（日志：[phase1f_post_fix_sw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/logs/phase1f_post_fix_sw.log)）：

| 指标 | 要求门槛 | 实测结果 | 状态 |
| :--- | :---: | :---: | :---: |
| 必要事件覆盖率 | 高覆盖 | **6.25% (9 / 144)** | **FAIL** |
| **关键事件遗漏率** | **0%** | **93.71% (134 / 143)** | **FAIL** |
| 依赖关系准确率 | 高准确 | **0.00% (0 / 119)** | **FAIL** |
| 输入输出契约完整率 | 高完整 | **6.25% (9 / 144)** | **FAIL** |
| 最终目标覆盖率 | 高覆盖 | **1.54% (1 / 65)** | **FAIL** |

**根因说明**：当前 Phase 1 仅包含单事件语义帧结构与单句规则解析器，**尚未实现多事件长程任务 DAG/IO/并行/分支结构编译器**。这一诚实量化结果直接证明：**在启动具体技能蒸馏前，必须先独立构建并验收“任务级多事件结构编译器（LLM 提候选规划 + 程序校验必要事件覆盖、DAG 依赖、I/O 衔接与终态完备性）”，并在本 30 道冻结任务集上将关键事件遗漏率压至 0%。**

---

## 五、Phase 1F-D 失败归因六分类总表

全部错误案例已保存至 `audit/v700_phase1f/error_cases/`（含完整 `input`, `actual_output`, `intermediate_structure`, `expected_structure`, `diff`, `category`）：

| 失败归因类别 | 修复前计数 | 修复后计数 | 典型根因与案例 |
| :--- | :---: | :---: | :--- |
| 1. `lexical_syntactic_parse_failure` | 37 | 37 | 词表未收录动词（`S001 reimbursed`）、被动语态误判为 `assert_state`（`S002 was disputed by`） |
| 2. `event_role_identification_failure` | 33 | 33 | 多重定语/从句切分失误（`S008`）、方式状语误入 `destination`（`S043 in chronological order`） |
| 3. `logical_constraint_loss` | 69 | 69 | `unless` / `in case` 条件分支漏检（`S122, S123`）、`not yet` / `neither...nor` / `at most` 否定与数值边界丢失（`S141, S105`） |
| 4. `scope_algebra_error` | **20 (代表反例；总计 214 失败)** | **0** | `P4` 排斥继承漏洞与 `P9` 交互/前置条件漏检 —— **已确定性修复并经 2,400 组属性测试清零** |
| 5. `task_structure_omission` | 71 (1F-A 41 + 1F-C 30) | 71 | 单事件帧无法表达多事件嵌套链（`S141–S160`）与 30 道长程任务 DAG（`CT01–CT30`） |
| 6. `reference_annotation_ambiguity` | 0 | 0 | 抽检未见标注自相矛盾，所有 200+30 例参考答案均可唯一定位 |

---

## 六、Phase 1F 最终科研结论与下一步建议

1. **已通过科研级验证的部分**：`EventSemanticFrame`、`SlotScope`、51 条 `LEGACY_UNVERIFIED` 隔离、Probe 1–8、环境适配器修复、以及**经 2,400 组属性测试闭环修复后的 `scope_algebra.py`**（在明确声明的闭世界 + 可判定命题边界下满足全部偏序与排斥继承性质）。
2. **明确尚未通过、不得直接跳过进入技能生成的部分**：
   - 复杂未见自然语言的通用事件语义解析（纯规则仅 10.0% 完全匹配）；
   - 复杂长程任务的结构完整性编译（关键事件遗漏率 93.71%，未达 0% 门槛）。
3. **下一步建议（暂停等待科研负责人审批）**：
   - 不直接跳入大规模技能蒸馏；建议下一阶段（**Phase 2A**）采用 **同构 9B LLM 候选解析/规划 + Phase 1 确定性程序校验编译** 架构，直接在上述已冻结的 **1F-A（200 例）** 与 **1F-C（30 道复杂任务）** 独立集上迭代验收，直至关键事件遗漏率降至 0% 与复杂语义解析达标后，再启动具体技能生成与回放准入。
