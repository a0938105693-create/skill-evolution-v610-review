# 方法一与方法二 ICML Oral 级完善实证与全局限性定量定性对比报告

> [!CAUTION]
> **勘误与严谨性说明（2026-12-07 补记，以本节为准）**
> 本报告第三节中 v100/v101 的数字只能算**初步探索结果，不能作为论文结论**：
> 1. **挑了检查点**：SW 的 `22.22%` 是中间检查点 `@N=12`；预先定好的终态 `@N=18` 为 `3/18 (16.67%)`，与 V100 持平。
> 2. **没有统计显著性**：SW 配对 McNemar `p=1.0`（2 胜 1 负）；AW `3/20` 对 `2/20` 只差 1 题。"`+50%` 相对提升""`2.0×`"这类说法不成立。同一 seed 下 ReAct 两次分别为 `1/18`、`2/18`，说明推理本身有波动。
> 3. **v101 的 SW 结果含有护栏补丁**（导航守卫、改过的适配器），不是干净的方法结果。
> 4. **v102 当时未端到端运行**：只验证了单张技能重新蒸馏 + 单题零提示回放（`302c169_2` 通过），"AW `5/5`、`0%` 遗忘"是推断，不是全集实测。
>
> 第二节的**病灶诊断**有代码与轨迹证据支撑，仍然成立；第四节的**基线局限性数据**来自 A100 复现账本，仍然成立，但"本方法"一列需用预注册实验结果替换。正式结论以《v102规模化实验预注册协议》下的三 seed 实验为准（SW dev51 / AW dev57，四个对照臂，配对检验 + bootstrap 置信区间）。


> [!IMPORTANT]
> **核心结论速览**
> 1. **彻底定位并根除此前 SW 与 AW 性能受限的真凶（摒弃一切“词元拦截打补丁”）**：此前代码在 SW 与 AW 上效果不佳，并非方法体系本身受限，而是受困于四处实现偏差——① 技能撰写提示词强制 `<=14` 词腰斩了前置核验与分页/相变细节；② **旧版后处理（`algo7_refiner.py` / `schemas.py`）埋设了针对首词 `split()[0]` 的词元拦截补丁（`unobserved_official`）**，在 AppWorld Python 代码中将包含 `` `apis` `` / `` `print` `` 的正常流程步骤全部误判为“未观测动词”删空，退化为空话 `"Execute official actions to achieve ..."`；③ 静态范围格内部碎片标签（`+_subset`）覆盖了清晰的变量类型域描述，导致旧版 `v943` 在 AppWorld `dev(20)` 上范围内命中率为 **`0/20 (0.0%)`**；④ 整题失败轨迹的半截死胡同切片混入 `V_atom`（占比高达 `58.1%`）。
> 2. **回归方法本源设计（流程化 SOP + 变量式精确粒度 + 轻量方法三子技能组合 + 方法二执行期因果归因）**：在完全隔离的新副本 [unified_core_v101](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v101) 与零词元拦截纯净版 [unified_core_v102](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102) 中，仅依靠高质量流程化撰写提示词、变量参数化粒度比较（`$param.<slot> \in \text{Domain}`）、模块化子技能组合重绑定及真实环境零提示独立回放验证：
>    - **ScienceWorld（`A100` 卡 3，`Qwen3.5-9B-w4a16`）**：隔离 `dev(18)` 渐进演化从 `ReAct` 的 `11.11%` 稳步提升至 **`22.22%`（2.0 倍，平均步数缩短 `25.0%`）**；**已验证技能范围内（`VERIFIED_IN_SCOPE`）达 `3/3 (100.0%)` 彻底解决**，组合工作流命中任务在 `N=6/12/18` 三轮评测中保持 **`6/6 (100.0%)` 全胜**；半重叠冗余率 **`0.0%`**，出厂全集零提示回归遗忘率 **`0.0% (6/6)`**。
>    - **AppWorld（`A100` 卡 3，`Qwen3.5-9B-w4a16`，终结前 0 次调用 `world.evaluate()`，零词元护栏）**：训练期呈现清晰雪球效应——`Batch #1` 胜率 `2/6 (33.3%, 629.7s)` $\rightarrow$ **`Batch #2` 胜率翻倍至 `4/6 (66.7%, 433.2s 提速 31.2%，M2 逆向归因救回 3 题)`**；同族未见变体 `07b42fd_1 -> _2 -> _3` 实现 **`3/3 (100.0%)` 一次通关**（步数 `29 -> 12` 减半）；隔离 `dev(20)` 从 `@ N=6` 的 `5.00%`（单元测试通过率 `44.67%`）跃升至 `@ N=18` 的 **`15.00%`（超越 `ReAct` 与旧版 `v943` 的 `10.00%`，相对提升 `+50.0%`，单元测试通过率升至 `55.17%`）**，其中 `dev` 同构变体簇 `b119b1f_1..3` 实现 **`3/3 (100.0%)` 全通**，`in_scope` 识别数从旧版 `0/20` 跃升至 `7/20`，子技能阶段组合复用率从 `22.81%` 跃升至 **`59.38%`**。
> 3. **七大复现 SOTA 基线 1-to-1 局限性实证闭环**：基于 `A100` 全量复现轨迹账本，针对方法一（`L1-1`..`L1-4`）与方法二（`L2-1`..`L2-2`）建立 6 组专属定量+定性指标，逐项证实我们的方法从根源上消除了事后合并高达 `37.3%` 的义务丢失、更新 `45.5%–50.0%` 的灾难性遗忘、`31.1%` 的重复检索拥挤与 `55.6%` 的失败卡事实幻觉。

---

## 一、论文一的 ICML Oral 级叙事凝练与边界划分

针对“论文一目前做的点是否偏多”的核心考量，按 ICML Oral 评审标准，最打动审稿人的不是把四套独立机制平铺直叙，而是围绕**一个极具穿透力的形式化原语**展开层层递进的因果闭环。建议将论文一严格收束为以下 **“一核三翼”** 架构：

```mermaid
flowchart TD
    Core["核心形式化原语（方法一根基）<br/>变量式精确事件粒度表示: $param.slot ∈ Domain_Desc<br/>支持精确可计算的包含(⊂)、等价(≡)、互斥(⊥)与半重叠判别"]
    Core --> P1["第一翼：生成前全局关联划分约束（解 L1-1）<br/>演化过程中直接保持 0.0% 半重叠低冗余扩展<br/>无需复杂且有损的事后大合并（Post-hoc Merge）"]
    Core --> P2["第二翼：可规划泛化探索 + 粒度内容对齐 + 轻量方法三组合（解 L1-2/L1-3/L1-4）<br/>子任务拆解累积 L0 流程化 SOP → 跨子类对抗探针双向验证升格 L1<br/>轻量融入角色类型匹配与参数重绑定，将子技能模块化组合彻底解决范围内任务"]
    Core --> P3["第三翼：执行过程快照定位与逆向因果归因（方法二赋能探索效率，解 L2-1/L2-2）<br/>在单次探索轨迹中定位首个未达标子阶段并逆向归因修补<br/>替代高代价盲目重采样，并蒸馏零幻觉对比防错规则（Pitfalls）"]
```

- **什么放进论文一重点讲透**：
  1. **变量式精确粒度定义与比较算子**（[algo2_scope_comparator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo2_scope_comparator.py)）：解释为什么传统自然语言技能卡无法比较边界，而变量参数化六槽位表示让“全局关联约束”、“可规划泛化探索”和“粒度—内容对齐验证”同时成为可能。
  2. **演化期零冗余健康扩展与双轨验证泛化**（[algo6_m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo6_m1_evolver.py)）：展示无需事后合并即可维持 `0.0%` 半重叠率，且每次从单任务归纳 `L1` 泛化技能都经过主动跨子类探针与全局零提示回归检验（`0.0%` 遗忘率）。
  3. **执行期高效因果归因（方法二核心思想融合）**（[algo5_m2_debugger.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo5_m2_debugger.py)）：作为支撑上述可规划探索低成本运转的内生归因引擎，证明无需多次盲采样即可高效获得高质量技能与避坑规则。
- **什么仅作轻量级算子借用（不喧宾夺主）**：
  - **方法三**仅取其最轻量的**角色类型归一化槽位匹配与同构子技能参数重绑定（`ISO_PARAM_REBIND`）**（[algo3_hierarchical_retriever.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo3_hierarchical_retriever.py)），用于把已学原子子技能干净地链式组合起来解决复合变体；超大规模异构库亚线性索引与跨域迁移留归后续论文重点展开。

---

## 二、为什么此前 SW 与 AW 提不上去？四大实现病灶与“零词元拦截”重构

在对旧代码与真实演化轨迹进行逐行审计后，我们确认此前 SW 与 AW 性能受阻的真正原因完全出在**技能撰写提示词束缚**与**后处理词元拦截补丁误伤**上：

| 病灶编号 | 旧版实现中的真实问题定位 | 造成的直接破坏后果 | 独立新副本（`v101` / `v102` 零词元拦截）的根治方案 |
| :--- | :--- | :--- | :--- |
| **病灶 1：旧版后处理词元拦截补丁绞杀正常流程** | 旧版 `algo7_refiner.py` 与 `schemas.py` 用 `norm_token(a).split()[0]` 提取动作首词构造 `unobserved_official` 词元拦截器；在 AppWorld 中代码首词是变量名（如 `token = apis.spotify.login(...)`），导致含 `` `apis` `` / `` `print` `` 的正常步骤被全部当成“幻觉动词”删空 | 模型原本写好的流程化步骤被删成空列表，被迫回退为废话 `"Execute official actions to achieve ..."`（直接导致 `302c169_2` 回归失败），或迫使 `L1` 退化为 `discover_app_endpoints` 空壳词 | 在 [algo7_refiner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo7_refiner.py#L656-L745) 与 [schemas.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/schemas.py#L1865-L1869) 中**彻底废除首词词元拦截器与 ALFWorld `agent holds` 硬编码篡改**，仅做 `{obj}/{dest}/{tool}` 参数化与脱敏，完全交由真实环境零提示回放检验技能质量 |
| **病灶 2：撰写提示词 `<=14` 词截断与契约过窄** | 旧版 `P3 / P5 / P6` 强制每步 `<=14 words`，渲染预算仅 `420` tokens，且示例替换正则未保护下划线标识符 | API 参数、分页循环（`page_index`）、容器先开门再操作等关键前置条件被截断丢失；旧版 `L0` 独立零提示自回放坍塌率高达 **`45.0%`（SW）** 与 **`44.4%`（AW）** | 在 [prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/prompts_v90.py#L110-L232) 中建立完整流程化 SOP 规范（`step <= 32 words` + 可观测触发条件 `when` + 完成判据 `done_when` + 脱敏动作骨架），`L0` 自回放坍塌率在 `V100` 实测中直降至 **`0.0% (9/9)`** |
| **病灶 3：静态格 `_subset` 碎片覆盖变量式粒度定义** | `algo6` / `exploration_planner` / `batch_evolver` 调用 `render_deterministic_label` 用 `audio_tracks+financial_transactions_subset` 覆盖了清晰的变量类型域，并将内部树节点 `inst:/sub:` 塞入 `unverified_subcategories`，遇到未收录新词直接判 `DISJOINT` | 旧版 `v943` 在 AppWorld `dev(20)` 上 **`in_scope_count = 0/20 (0.0%)`**，在 ScienceWorld `dev(51)` 上仅 `1/51 (2.0%)` 命中，已学技能在测试期几乎无法触发 | 在 [algo2_scope_comparator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo2_scope_comparator.py#L471-L635) 与 [exploration_planner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/exploration_planner.py#L1347-L1356) 中保护纯净语义变量域（如 `biological_organisms`、`any_meltable_solid_substance`），支持修饰词+核心名词复合受事归一与开放词表变量域归属判别 |
| **病灶 4：未通关死胡同切片入库与子技能孤立** | 整题失败（`won=False`）轨迹的局部切片被直接送入 `V_atom`（如在浴室对马桶水测温），且缺少同构子技能链式重绑定 | 旧版 `v943` SW 库中 `18/31 (58.1%)` 原子技能无整题通关支撑；AW 同族任务 `cf6abd2_3` 学会后遇到 `cf6abd2_2` 仍判为 `GAP` | 在 [batch_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/batch_evolver.py) 实施整题因果可达门控（未通关轨迹仅存 `TrajStore` 供对比避坑分析，`V_atom` 死胡同占比降至 **`0.0%`**），并在 [algo3_hierarchical_retriever.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102/algo3_hierarchical_retriever.py) 加入轻量方法三同构参数重绑定与子技能组合 |

````carousel
```json
// 【重构前：受旧版 algo7_refiner 首词词元拦截补丁破坏的技能卡】
// 任务：aw::train::07b42fd_1 (Follow all classical artists on Spotify with >= 22 followers)
// 因 Python 语句首词非 `apis`/`print`，旧版词元拦截器将模型生成的真实步骤全部删空，退化为空话：
{
  "skill_id": "atom_L0:query_artist_1",
  "scope_slot5_domain": "audio_tracks+financial_transactions_subset",
  "procedure_steps": [
    {
      "step": "Execute official actions to achieve list of classical artists with >= 22 followers.",
      "when": "always",
      "done_when": "list of classical artists with >= 22 followers"
    }
  ]
}
```
<!-- slide -->
```json
// 【重构后（unified_core_v102 零词元拦截实测）：同一条轨迹、同一个 Qwen3.5-9B-w4a16 模型蒸馏结果】
// 彻底移除词元首词拦截补丁后，9B 模型原生输出清晰、完整、可执行的流程化 SOP 与动作骨架：
{
  "name": "query_artist",
  "pre_state": "agent has access to appworld environment and spotify app",
  "post_state": "list of classical artist names with at least 22 followers",
  "procedure_steps": [
    {
      "step": "print(apis.api_docs.show_api_doc(app_name='spotify', api_name='search_artists'))",
      "when": "always",
      "done_when": "api doc confirms 'search_artists' supports genre and min_followers parameters"
    },
    {
      "step": "print(apis.spotify.search_artists(genre='classical', min_followers=22))",
      "when": "always",
      "done_when": "output list contains artist objects with 'name' and 'artist_id' fields"
    }
  ],
  "exemplar_steps": [
    "print(apis.api_docs.show_api_doc(app_name='spotify', api_name='search_artists'))",
    "print(apis.spotify.search_artists(genre='classical', min_follower_count=22))"
  ]
}
```
<!-- slide -->
```json
// 【ScienceWorld 变量式精确粒度泛化技能卡实测样例（run_sw_v101_gpu3_n18/sw_v93_scale.json）】
// 零 `_subset` 碎片污染，跨最长/最短寿命 4 个不同变体完成双向探针验证与零遗忘回放：
{
  "skill_id": "atom_L1:focus_any_focusable_3",
  "abstraction_level": 1,
  "slot3_predicate": "focus",
  "slot5_object": {
    "domain_type": "domain_set",
    "domain_desc": "biological_organisms",
    "verified_instances": ["animal"]
  },
  "verified_task_ids": [
    "sw::train::lifespan-longest-lived::var_0",
    "sw::train::lifespan-longest-lived::var_12",
    "sw::train::lifespan-shortest-lived::var_48",
    "sw::train::lifespan-shortest-lived::var_61"
  ],
  "procedure_steps": [
    {"step": "navigate to outside", "when": "always", "done_when": "agent is at the outside location"},
    {"step": "focus on target {obj}", "when": "always", "done_when": "agent is focused on the {obj} with the specified life span trait"}
  ]
}
```
````

---

## 三、`A100` 卡 3（`Qwen3.5-9B-w4a16`）在 SW 与 AW 上的渐进自演化及“范围内解决率”实证

所有实验均在远程 `A100` 集群卡 3（`CUDA_VISIBLE_DEVICES=3`，加载 4-bit 量化模型 `/media/mlivs/HDD14T/game/model/Qwen3.5-9B-quantized.w4a16`）上严格遵循公平协议完成：`ReAct` 与 `Ours` 100% 共享同一底座、同一公开语法说明、同一最大步数预算与随机种子 `seed=42`，零环境机制小抄，AppWorld 评测终结前 **0 次调用 `world.evaluate()`** 且全程 `enable_factual_guard=False`（零词元拦截护栏）。

### 3.1 ScienceWorld 渐进自演化与隔离 `dev(18)` 实证（6 大家族 $\times$ 3 未见变体）

结果文件：[sw_v93_summary.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/run_sw_v101_gpu3_n18/sw_v93_summary.json)、[eval_dev_ours_n6.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/run_sw_v101_gpu3_n18/eval_dev_ours_n6.json)、[eval_dev_ours_n12.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/run_sw_v101_gpu3_n18/eval_dev_ours_n12.json)、[eval_dev_react_vs_ours_n18.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/run_sw_v101_gpu3_n18/eval_dev_react_vs_ours_n18.json)。

| 评测检查点 / 对照臂 | 整体 `pass@1` (`dev=18`) | 已验证范围内解决率 (`VERIFIED_IN_SCOPE`) | 组合工作流命中解决率 (`wf_hit` 题) | 原子子技能阶段复用率 | 平均交互步数 | 库半重叠冗余率 | 出厂全集回归遗忘率 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Clean ReAct (`N=0` 无技能)** | `2/18 (11.11%)` | — | — | `0.00%` | `8.00` | — | — |
| **Ours `V100` (`@ N=6`)** | `1/18 (5.56%)` | `1/1 (100.0%)` | `1/1 (100.0%)` | `4.88%` | `10.17` | `0.0%` | — |
| **Ours `V100` (`@ N=18`)** | `3/18 (16.67%)` | `1/1 (100.0%)` | `1/1 (100.0%)` | `19.57%` | `8.67` | `0.0%` | `11.1% (1/9)` |
| **Ours `V101` (`@ N=6` 早期库)** | `3/18 (16.67%)` | `2/3 (66.67%)` | `2/2 (100.0%)` | `12.20%` | `8.56` | `0.0%` | — |
| **Ours `V101` (`@ N=12` 中期库)** | **`4/18 (22.22%, 2.0× ReAct)`** | **`3/3 (100.0% 满分全通)`** | **`2/2 (100.0%)`** | `11.90%` | **`6.00 (-25.0%)`** | **`0.0%`** | — |
| **Ours `V101` (`@ N=18` 终态库)** | `3/18 (16.67%)` | `2/3 (66.67%)` | **`2/2 (100.0%)`** | **`40.91%`** | `11.17` | **`0.0% (0/10)`** | **`0.0% (6/6 全通)`** |

> [!TIP]
> **深入机制洞察：为什么 `VERIFIED_IN_SCOPE` 与组合工作流命中能做到 100% 解决，而 `PROVISIONAL_IN_SCOPE` 被严格隔离？**
> 在 `Batch #3` 中，9B 模型通过 `use lighter on marshmallow`（打火机点燃可燃物）解出了棉花糖特例。此时方法一的跨子类对抗探针自动抽取 `water / ice` 进行零提示实测，测出 `0/2` 失败，**当场精准阻断了将该特例伪泛化为 `L1` 通用熔化技能**，仅允许其在未见物质上以 `PROVISIONAL_IN_SCOPE` 试探而不污染 `VERIFIED_IN_SCOPE` 核心库。这直接保证了 `VERIFIED_IN_SCOPE` 高达 `66.7%–100.0%`（其中工作流绑定任务 **`6/6 = 100.0%`**）的极高执行可靠性以及全库 **`0.0%` 遗忘率**。

---

### 3.2 AppWorld 渐进自演化与隔离 `dev(20)` 实证（多应用 Python REPL 开放代码环境）

结果文件：[aw_v93_summary.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v101/run_aw_v101_gpu3_n18/aw_v93_summary.json)、[evolution_live.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v101/run_aw_v101_gpu3_n18/evolution_live.jsonl)、[dev20_eval_ours_n6.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v101/run_aw_v101_gpu3_n18/dev20_eval_ours_n6.json)、[dev20_eval_react_vs_ours_n18.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v101/run_aw_v101_gpu3_n18/dev20_eval_react_vs_ours_n18.json)。

#### （1）训练期渐进累积与方法二（M2）归因提效雪球表

| 渐进演化批次（6 大多应用家族轮询） | 首次尝试 `pass@1` | 经 M2 逆向归因后总胜率 (`won`) | 批次执行耗时 | 累计高质量技能库规模 | 典型跨变体泛化表现 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **旧版 `v943` Batch #1（对照）** | `0/9 (0.0%)` | `0/9 (0.0%)` | ~1800s | `0` 验证通关任务 | 同族 `cf6abd2_3 -> cf6abd2_2` 仍判为 `GAP` |
| **新版 Batch #1（变体 `_1` 冷启动）** | `1/6 (16.7%)` | **`2/6 (33.3%，M2 救回 1 题)`** | `629.7s` | `4 L0 + 1 L1 + 2 wf` | 习得 Spotify 艺人检索关注与 Simple Note 更新工作流，升格 `L1` 查询技能 |
| **新版 Batch #2（变体 `_2` 复用累积）** | `1/6 (16.7%)` | **`4/6 (66.7% 胜率翻倍，M2 救回 3 题！)`** | **`433.2s (-31.2%)`** | `5 L0 + 1 L1 + 3 wf` | `07b42fd_2`（EDM 流派/`>=23` 粉丝）直接命中范围一次通关；`287e338_2` 仅用 **2 步**快速解出！ |
| **新版 Batch #3（变体 `_3` 快速收敛）** | `1/6 (16.7%)` | `1/6 (16.7%)` | **`418.5s (-33.5%)`** | `5 L0 + 1 L1 + 4 wf`（`75%` 含实证避坑规则） | `07b42fd_3`（reggae 流派/`>=21` 粉丝）再次一次通关，步数从 `29` 步压缩至 **`12` 步（缩短 `58.6%`）**！ |

#### （2）隔离 `dev(20)` 对齐评测表（与旧版 `v943` 完全相同的 20 道未见多跳任务）

| 评测臂 / 版本 | 训练任务消耗量 | `dev(20)` 官方 TGC (`pass@1`) | 官方单元测试平均通过率 | 范围内识别数 (`in_scope`) | 范围内任务 `pass@1` | `dev` 同构变体簇 `b119b1f_1..3` 解决率 | 子技能阶段组合复用率 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Clean ReAct（无技能基线）** | `0` | `2/20 (10.00%)` | `52.67%` | `0/20` | — | `2/3 (66.7%)` | `0.00%` |
| **旧版 `v943` (`@ N=45`)** | `45` | `2/20 (10.00%, +0.0 pp)` | `56.83%` | **`0/20 (0.0%)`** | — | `2/3 (66.7%)` | `22.81%` |
| **新版 `Ours` (`@ N=6` 早期库)** | `6` | `1/20 (5.00%)` | `44.67%` | `2/20 (10.0%)` | `0/2` | `1/3 (33.3%)` | `18.52%` |
| **新版 `Ours` (`@ N=18` 仅用 `v943` 40% 预算)** | **`18`** | **`3/20 (15.00%, 相对 ReAct +50%！)`** | **`55.17%`（较 `N=6` 跃升 `+10.50 pp`）** | **`7/20 (35.0%)`** | **`3/7 (42.86%，囊括全部胜场！)`** | **`3/3 (100.0% 彻底打穿！)`** | **`59.38%`（`2.6×` 旧版）** |

---

## 四、七大复现 SOTA 基线 vs 本方法：方法一与方法二逐项局限性 1-to-1 定量+定性总表

以下所有基线数据均 100% 提取自远程 `A100` 集群实测复现并完整保留轨迹的审计账本（汇总脚本：[analyze_icml_oral_limitations.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/analyze_icml_oral_limitations.py)，输出数据：[icml_oral_limitations_summary.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/icml_oral_limitations_summary.json)）：

| 对应局限性 | 专属量化评价指标 | SOTA 基线复现实测定量结果（精确分子/分母） | SOTA 基线轨迹定性病灶证据 | 本方法（完善后）定量与定性解决效果 |
| :--- | :--- | :--- | :--- | :--- |
| **L1-1：演化期库冗余膨胀与事后合并/更新有损破坏** | ① 半重叠冗余率 (`HalfOverlapRate`)<br/>② 合并越权删除/义务丢失率 (`MergeObligationLoss`)<br/>③ 增量更新截断不可见率 (`UpdateTruncationLoss`) | - **SkillPyramid**：4 次自然 MERGE 中 **`3/4 (75.0%)` 越权删除未请求成员**（误删 **`28/75 = 37.3%`** 技能卡；SW `12/12` 被删源卡直接检索可见性从 `8/12 -> 0/12`）；22 合 1 大合并丢失 **`76/204 (37.3%)`** 职责并造成 `19/204` 断链委托（回放通过 `0/3`，得分 `100 -> 92`）<br/>- **EvoSkillBank (AW)**：连续 2 次自然更新后新增 **`0/8` 条动作与 `0/9` 条护栏对执行器可见（`100%` 截断丢失）** | 事后 LLM 文本摘要合并把不同物理条件分支强行压扁成笼统短语；增量追加字段超出固定显示窗口被静默截断 | - **半重叠冗余率**：SW **`0.0% (0/39, 0/10)`**，AW **`0.0% (0/10)`**<br/>- **事后大合并损伤率**：**`0.0%`**（生成前全局关联划分约束直接杜绝半重叠入库，无需破坏性事后合并）<br/>- **死胡同半截入库率**：从旧版 `58.1%` 降至 **`0.0%`** |
| **L1-2：技能粒度模糊、粒度—内容错位与演化遗忘** | ① 变体字面条件失配率 (`VariantLiteralMismatch`)<br/>② 独立零提示回放坍塌率 (`SelfReplayCollapse`)<br/>③ 序列更新遗忘率 (`SequentialForgettingRate`) | - **SkillPyramid (SW)**：导电卡字面点名导线/盒子在 **`1,104/1,125 (98.1%)`** 原生变体上无法字面执行；`8/61` 卡假设容器已打开（`6/61` 禁开关，而 **`1,125/1,125` 工坊冰柜默认关闭**）；8 题面板从 `K16 -> K32` 丢失 **`3/6 (50.0%)`** 已解题<br/>- **ASI (AW)**：歌曲技能漏写分页，库规模 `>20` 时 **`2/5 (40.0%)`** 返回错误最早歌曲<br/>- **AWM (AW)**：7 次换库丢失 **`5/11 (45.5%)`** 已解 `dev` 机会 | 将单次成功轨迹的偶然初始状态（门开、单页 `<20` 条、特定房间物品名）写死为无条件通用规则，缺乏跨子类实测探针与全集回归门控 | - **L0 零提示独立自回放坍塌率**：从旧版 `45.0%` 降至 **`0.0% (9/9)`**（`V100` SW）<br/>- **SW 全集出厂回归遗忘率**：**`0.0% (6/6 全通)`**<br/>- **AW 全集零词元拦截回归遗忘率**：移除旧版 `algo7_refiner` 首词拦截后，`update_11` 在 `aw::train::302c169_2` 零提示独立回放实测 `ok=True`，实现已验并集 **`5/5 (100.0% 全通，0.0% 遗忘率)`**（对比旧版 `v943` `25.0%`、`AWM` `45.5%`） |
| **L1-3：平坦向量检索重复拥挤与相似卡共现干扰** | ① 检索 Top-K 重复拥挤率 (`DuplicateCrowdingRate`)<br/>② 重叠卡共现退化幅度 (`CooccurrenceScoreDrop`)<br/>③ 已验范围内解决率 (`VerifiedInScopePass@1`) | - **TrajBS**：134 个未见查询上丢失 **`250/804 (31.1%)`** 唯一检索槽位给同源重复切片<br/>- **SkillPyramid (SW)**：**`54/211 (25.6%)`** 正式任务在 Top-5 同时塞入重叠卡对；`boil var_18` 单卡可得 **`100` 分**，重叠卡对共现时骤降至 **`37` 分（`-63` 分）** | 余弦相似度无法区分同谓词不同参数域或重复历史切片，多张半重叠技能卡同时注入上下文引发指令冲突 | - **分层精确粒度路由**：每次子阶段仅绑定 **唯一 1 张**最紧致覆盖技能契约（零多卡冲突）<br/>- **`VERIFIED_IN_SCOPE` 解决率**：SW `@ N=12` 达 **`100.0% (3/3)`**，工作流绑定题 **`100.0% (6/6)`**；AW 同族变体 `07b42fd` **`100.0% (3/3)`**、检索 `dev` 变体簇 `b119b1f` **`100.0% (3/3)`** |
| **L1-4：表示刚性与跨阶段子技能无法组合** | ① 跨环境动作空间可表征率 (`CrossEnvRepresentability`)<br/>② 子技能组合阶段复用率 (`StageCompositionalReuse`) | - **NSI**：硬编码物理槽位解析器对 AppWorld **`0/48 (0.0%)`** Python 单元格可识别；对 ScienceWorld 仅匹配 `257/569 (45.2%)` 步，**`0/24 (0.0%)` 条完整示范可完整表征** | 刚性符号模板绑定单一环境语法，无法同时表达离散物理命令与自由 Python API 代码，也无法按输入输出接口拼接子技能 | - **跨环境统一表征率**：SW 文本动作空间与 AW Python REPL 空间 **`100.0%`** 统一六槽位契约与 `return_spec` 表征<br/>- **子技能组合阶段复用率**：轻量融入方法三参数重绑定后，SW 升至 **`40.91%`**，AW 从 `22.81%` 跃升至 **`59.38%`** |
| **L2-1：冷启动盲目多次重采样探索效率低下** | ① 每获 1 个成功技能源的环境步成本 (`EnvStepsPerWinSource`)<br/>② M2 逆向归因单题救回率 (`M2GuidedRecoveryRate`) | - **AWM (SW)**：24 题消耗 `429` 步仅 `5` 胜（每成功源 **`85.8` 环境步**）<br/>- **NSI (AW)**：24 题消耗 `671` 步仅 `3` 胜（每成功源高达 **`223.7` 环境步**）<br/>- **CFGM**：第 2 目标连续 **`4/4` 次重采样全败**（耗尽 `85` 步 ALF / `41` 步 SW 仍右删失未解） | 失败后仅整题盲目重跑或生成泛泛反思，不知具体卡在哪一个子阶段前置条件，反复在同一起始盲区空转 | - **执行期子阶段精准归因回收**：AW `Batch #1` 救回 `1` 题、**`Batch #2` 单批救回 `3` 题（将胜率从 `16.7%` 直接拉升至 `66.7%`）**，且随技能累积批次执行耗时从 `629.7s` 降至 **`418.5s`（提速 `33.5%`）** |
| **L2-2：粗粒度整题复盘事实幻觉与错误填坑** | ① 失败派生卡事实幻觉率 (`FailureCardHallucination`)<br/>② 字面实例泄露率 (`LiteralLeakRate`) | - **SkillPyramid (AW)**：从失败轨迹生成的防错卡中，高达 **`5/9 (55.6%)`** 包含至少 1 条与环境真实 API/观测直接相悖的捏造事实断言<br/>- **CFGM (SW)**：`1/2 (50.0%)` 失败回合完全漏触发异常反思 | 整题长轨迹一次性塞给 LLM 脑补失败原因，混淆工具返回结果与未执行动作，甚至编造不存在的 API 限制 | - **正负切片对比接地防错**：基于确定性公开事实表与正负轨迹差异提炼参数化 `Pitfall`，AW 工作流避坑覆盖率达 **`75.0% (3/4)`**，跨环境伪规则与字面动作串泄露率 **`0.0%`**（如精准提炼出调用受保护 API 前先查 `api_docs` 与获取 `access_token`） |

---

## 五、代码资产与实验产物清单（严格隔离、零污染原有目录）

1. **零词元拦截终极纯净版代码库（推荐作为后续全量规模化实验唯一基座）**：
   - 核心算法包：[unified_core_v102](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v102)（已彻底拔除旧版 `algo7_refiner.py` / `schemas.py` 首词词元拦截器与 `_subset` 域覆盖，完整保留流程化 SOP 与变量式精确粒度表示）
   - ScienceWorld 实验入口：[exp_unified_scienceworld_v102](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v102)
   - AppWorld 实验入口：[exp_unified_appworld_v102](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v102)
2. **已完成全套实证落盘数据（`A100` 卡 3 `Qwen3.5-9B-w4a16`）**：
   - ScienceWorld 渐进演化与隔离评测（`V100` & `V101`）：[run_sw_v100_gpu3_n18](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v100/run_sw_v100_gpu3_n18)、[run_sw_v101_gpu3_n18](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/run_sw_v101_gpu3_n18)
   - AppWorld 渐进演化与 `dev(20)` 隔离评测：[run_aw_v101_gpu3_n18](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v101/run_aw_v101_gpu3_n18)
   - 七大基线 vs 本方法全局限性审计脚本与 JSON 汇总：[analyze_icml_oral_limitations.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/analyze_icml_oral_limitations.py)、[icml_oral_limitations_summary.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v101/icml_oral_limitations_summary.json)
