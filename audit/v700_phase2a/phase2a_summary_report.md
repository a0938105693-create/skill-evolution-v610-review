# v700 Phase 2A 阶段总结报告（严格按 9 项汇报规程）

> **当前分支**：`feat/v700-refactor` | **v610 冻结基线**：`v610-baseline-frozen` (`0c7512e6ca39291314d3326f244b5021cd3901d4`，零修改)
> **总体科研诚实结论**：**工程架构与安全硬门禁全部验证通过（PASS），但 200 例语义解析与 30 道复杂任务的多项严格准确率门槛尚未全部达标（FAIL/PARTIAL），不具备自动跃迁至技能生成阶段的条件，现按规程暂停并呈报科研负责人决策。**

---

## 1. 本阶段完成了什么？
- 在隔离目录 `v700_clean/core/` 构建了同构冻结 9B 混合式事件解析与复杂长程任务结构编译器全链路：
  - [`llm_client.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/llm_client.py)：线程安全同构冻结 9B 客户端与防截断 JSON 提取器；
  - [`task_planner.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_planner.py)：Module A（事件级 + 12 要素任务级候选生成与定点修订提示）；
  - [`task_compiler.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_compiler.py)：Module B（事件级 7 项确定性硬门禁 `E1–E7`）与 Module D（12 要素 `CompiledTaskStructure` + `is_executable()`）；
  - [`task_completeness_verifier.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_completeness_verifier.py)：Module B（任务级 8 项确定性硬门禁 `T1–T8`，含 Kahn DAG 无环校验、I/O 拓扑序校验与 SW/AW 环境可操作性硬拦截）；
  - [`plan_feedback.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/plan_feedback.py)：Module C（≤3 轮确定性反例反馈与字段级 diff 审计闭环）。
- 完成冻结测试集 SHA-256 核验、评测前环境可达性预检、完整 **E1–E4 对照实验**（200 例事件 + 30 道复杂任务）、**10 道真实双环境实时验证**（5 SW 含 `grow-fruit-53` 蜂巢专项 + 5 AW 实时 API 核验），并产出全部 10 份审计交付物。

## 2. 审计与评测覆盖了多少文件、函数、案例？
- **新增核心代码**：5 个核心模块 + 1 个离线单元测试文件（`test_phase2a_compiler_unit.py`），双环境（SW Py3.10 / AW Py3.11）均通过 `12/12` 离线测试。
- **回归保护**：Phase 1（1A–1E + Probe 1–8）与 Phase 1F-B（2,400/2,400 范围代数属性测试）全量重跑 `0` 回归。
- **冻结基准测试规模**：200 例独立事件语义样本 × 4 对照臂（E1–E4）+ 30 道独立复杂长程任务 × 4 对照臂（E1–E4，含 Grounded-27 主口径与 Full-30 双口径）+ 10 道真实模拟器任务（5 SW + 5 AW）。

## 3. 哪些测试通过、哪些失败？
- **通过（PASS）**：
  - 全部 12/12 离线编译器单元测试（SW/AW 双环境）与 Phase 1/1F 零回归；
  - 冻结集 SHA-256 100% 匹配，v610 基线零修改；
  - 任务级安全硬门禁：**非法依赖循环 = 0**、**未验证计划执行次数 = 0**、**零明文凭据泄露**；
  - 真实环境 `grow-fruit-53` 蜂巢专项验证 **100% PASS**（实时证实 `activate bee hive` 报错、`open bee hive` 成功释放蜜蜂，Gate T7 拦截对抗 `activate` 计划，E4 真实计划直接采用 `E1: open bee hive`）；
  - AppWorld 5 道真实任务引用的官方应用 100% 通过实时 `api_docs` 接口计数验证；
  - 复杂任务结构覆盖率诊断口径 `E4_all` 达到 `95.45%`（`126/132`），较 E1 (`6.06%`) 提升 `+89.39 pp`。
- **未达预设门槛（FAIL / PARTIAL）**：
  - **Phase 2A-A（200 例，E4 严门禁）**：核心谓词 `77.0%`（门槛 ≥95%）、角色 F1 `69.77%`（≥95%）、关键约束召回 `89.74%`（100%）、量词 `92.5%`（≥95%）、条件分支正类召回 `93.33%`（28/30，门槛 100%）、完全匹配 `31.5%`（≥90%）；
  - **Phase 2A-B（Grounded-27，E4 严门禁 25/27 放行）**：必要事件覆盖 `88.64%`（≥95%）、关键事件遗漏 `11.45%`（门槛 0%）、依赖因果 F1 `84.94%`（≥95%）、I/O 完整率 `95.00%`（100%；25 道放行题内部为 100%）、最终目标覆盖 `83.05%`（100%）；
  - **真实双环境放行率**：SW `4/5`（`use-thermometer-141` 因 9B 漏掉 `measure` 被 Gate T6 成功拦下）、AW `3/5`（`302c169_3` 因 `deactivate` vs `disable` 门禁敏感被拦，`6104387_2` 因长表头 JSON 截断被拦）。

## 4. 发现了哪些新的问题？
1. **冻结复杂任务中存在 3 道环境事实冲突样本**：`CT10`（SW 官方无 litmus paper 任务）、`CT19`（AW 无 `calendar` 应用）、`CT20`（AW 无 `bank` 应用）——已按指令登记暂停且零修改冻结标签。
2. **截断 JSON 提取陷阱**：当 9B 输出超长被 `max_tokens` 截断时，普通括号扫描会误把内层单个事件字典当作顶层返回；已在 `extract_json_object` 中根治，并在实时 `6104387_2` 证实了超长任务 JSON 截断风险。
3. **无真值确定性门禁的“低错拒、高错接”不对称性**：2A-A 中 `FR=0` 但 `FA=137`，证明静态门禁能确保结构/逻辑不变量，却无法替代语义等价判定。
4. **9B 图约束定点修改的长尾瓶颈**：`CT25`（并行组与有向边冲突）与 `CT28`（自环依赖）经 3 轮反例反馈仍未改净，被 Module D 安全阻断。

## 5. 哪些原有问题被证实？
- Phase 1F 暴露的纯规则解析器泛化崩溃（`10.0%` 完全匹配、`6.06%` 任务覆盖）与混合式 9B + 确定性编译器的必要性得到 E1–E4 全面证实；
- v610 `grow-fruit-53` 对闭合蜂巢误用 `activate` 的根因在实时模拟器中直接复现并被 Gate T7 彻底阻断；
- 同构 9B 直接输出（E2）确实会产生未验证结构错误（7/27 任务存在缺陷，且在实时 `use-thermometer-141` 漏掉 `measure`），证实 Module B+D 硬门禁不可或缺。

## 6. 哪些原有判断需要修正？
- 原以为单靠提示词即可让 9B 在 200 例开放域 107 谓词样本上达到 ≥90% 逐字符完全匹配；实测表明，由于冻结集存在复合名词头切分（`probe` vs `thermal probe`）、双宾语受事边界（`35 dollars` vs `Jordan`）及开放近义词（`delete` vs `remove`）等标注口径差异，叠加 9B 自身多从句误差，单靠当前单轮/3轮 9B 解析难以在无语义等价层下达到 90% 严格字面完全匹配。

## 7. 根因是什么？
1. **模型侧（冻结 9B 容量上限）**：在超长多约束指令上偶发遗漏子事件（如 `use-thermometer-141` 漏 `measure`）、图结构局部修订振荡（`CT25/CT28`）与超长 JSON 截断（`6104387_2`）；
2. **评测与语义对齐侧**：2A-A 冻结集采用单一字符串真值且横跨 107 个未归一谓词，导致大量语义正确但词形/修饰边界不同的输出计入失败；
3. **校验器侧**：Gate T6 部分词法信号对同义动词（如 `deactivate` vs `disable`）过于刚性，而对未显式列出动词的关键隐含步骤尚未做到全自动覆盖。

## 8. 下一步具体做什么？（待科研负责人批复后再动工）
- **暂停一切技能蒸馏、L0/L1/L2 泛化与方法二改动**；
- 建议科研负责人基于本报告二选一授权：
  - **选项 A（推荐：Phase 2A-R 定向补强）**：在不改动任何冻结标签的前提下，引入两阶段分解（先列事件骨架再填 I/O 契约，彻底解决长任务 JSON 截断与 `CT25/CT28` 图修复振荡）、升级事件解析的规范词形与双阶段校验、并将 2A-A 标注歧义案例独立归档后再复测；
  - **选项 B（有条件转入 Phase 2B）**：鉴于多事件任务编译器安全门禁（0 循环、0 未验证执行、`grow-fruit-53` 根治）与结构覆盖率（`95.45%` 诊断覆盖）已形成可用底座，允许在受控子集上启动 Phase 2B 具体 L0 技能生成，同时在后续阶段持续跟踪 9B 规划准确度。

## 9. 是否具备进入下一阶段（Phase 2B 技能生成）的条件？
- **结论：暂不具备自动放行条件（NO — 等待科研负责人审定）。**
- 尽管工程架构、安全硬门禁与 `grow-fruit-53` 真实环境验证全部通过，但 Phase 2A-A 与 Phase 2A-B 多项量化精度门槛未全部达标，严格遵守“未达门槛必须明确报告未通过、暂停等待复核”的最高科研原则。
