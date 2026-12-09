# v102 规模化实验预注册协议（运行前冻结）

> [!IMPORTANT]
> 本协议在启动任何 v102 规模化实验之前写定。主指标、检查点、统计检验方法事后不得更改；所有检查点结果全部报告，不挑最优。

## 1. 被测代码（冻结）
- 方法代码：`unified_core_v102`（已移除首词词元过滤、`_subset` 域名覆盖、导航守卫、变量存在性拦截、字面动作串过滤）。
- 环境适配器：ScienceWorld 使用 v943 原版 `sw_adapter.py`（仅改 import 路径）；AppWorld 使用 v101 `aw_adapter.py`（与 v943 行为一致，终止前 0 次 `world.evaluate()`）。
- 运行开始后不再改动方法代码；如发现 bug，需新开 `v103` 副本并从头重跑全部 seed。

## 2. 数据划分（与 v943 一致，便于直接对比）
| 环境 | 训练课程 | 隔离评测（开发集） | 冻结测试集 |
| :--- | :--- | :--- | :--- |
| ScienceWorld | 全 17 家族分层抽样 `N=51`（`batch=9`） | `dev` 全量 51 题 | `test_seen` 85 / `test_unseen` 64，**本轮不触碰** |
| AppWorld | 分层抽样 `N=45`（`batch=9`） | `dev` 全量 57 题 | `test_normal` / `test_challenge`，**本轮不触碰** |

## 3. 对照臂（共用同一执行器、同一 `Qwen3.5-9B-w4a16`、同一步数上限、同一 seed、同一事实护栏开关）
| 对照臂 | 作用 |
| :--- | :--- |
| `react` | 无技能下限 |
| `react_same_lib` | **同一个**演化出的技能库，用 BGE Top-2 平坦检索注入：单独度量“变量式粒度检索 + 组合绑定”的贡献 |
| `reflexion` | 允许 3 次环境反馈重试；其 `pass@3` 单列报告，不与 `pass@1` 混比 |
| `ours_full` | 本方法（测试期关闭 M2，严格单次 `pass@1`） |

## 4. 重复与随机性
- seed ∈ {42, 43, 44}；每个 seed 独立完成“演化 → 评测”全流程（课程抽样与 LLM 采样均随 seed 变化）。
- 步数上限：SW 45、AW 40（与 v943 相同）。

## 5. 主指标与检查点（预先指定）
- **主指标**：终态技能库（`N=51` / `N=45` 全部演化完成后）的 `dev` 零反馈 `pass@1`，`ours_full` 对 `react` 及 `react_same_lib`。
- 中间检查点（`N=18`、`N=36` 等）只用于画学习曲线，**不用于挑选主结果**。
- **统计检验**：三个 seed 合并成配对样本（SW 153 对、AW 171 对），报告 ① 精确 McNemar 检验（双侧）；② 以题目为簇、10,000 次的 bootstrap 95% 置信区间；③ 每个 seed 的单独结果。
- **次要指标**：范围内（VERIFIED / PROVISIONAL）`pass@1` 及其分母、半重叠冗余率、出厂全集零提示回归遗忘率、L0 自回放坍塌率、平均步数、LLM token 消耗（如实报告本方法额外的核验开销）、SW 官方连续分、AW 单元测试通过率。

## 6. 公平性检查清单
- [ ] 所有对照臂 `max_steps`、seed、底座模型、`enable_factual_guard` 完全一致
- [ ] 评测集与训练集 0 重叠（脚本内断言）
- [ ] AppWorld 终止前 0 次 `world.evaluate()`
- [ ] 适配器与提示词中没有任何任务答案或环境机制提示
- [ ] 报告 token 成本，不隐藏本方法额外的 LLM 调用

## 附录 A：运行偏差登记（不改变主指标与检验方法）
| 时间 | 偏差 | 处理 |
| :--- | :--- | :--- |
| 2026-12-07 04:56 | seed42 评测期间本地到 A100 的 BGE 隧道（8602）断开，`react_same_lib` 一臂 SW `51/51`、AW `57/57` 条记录报 `ConnectionRefusedError`（0 步执行）。经核查，`ours_full`、`react`、`reflexion` 0 条报错，且方法核心代码不调用 BGE。 | 改为自动重连隧道；用同一冻结技能库、同一 seed 仅补跑 `react_same_lib`（`*_same_lib_rerun.json`），其余三臂不重跑。统计脚本剔除所有带 `error` 的记录（不计为失败）并显式报告数量。 |
| 2026-12-07 06:30 | SW seed43 第 4 批崩溃：`ValueError: 泛化技能名 focus_box_default_in_env 残留旧单具体词 'box'`。根因是 v102 对 `batch_evolver.py` 的改动（标签碎片化时保留当前域描述），而工作流泛化时当前域描述仍是旧具体值。seed42 未触发该路径（终态库无 L1 工作流提交），结果不受影响。 | 按第 1 节规则：v102 冻结代码存在 bug，停止 v102 剩余 seed（SW 在 seed43 中止；AW 跑完 seed42 评测后停止）。v102 仅保留 seed42 作为单 seed 记录；修复与改进放入新副本 v103，重新预注册并跑满三个 seed。 |

## 附录 B：v102 seed42 记录（单 seed，不作结论）
- SW dev51：`react 8/51`、`react_same_lib 9/51`、`reflexion 6/51`、`ours_full 8/51`；ours vs react 配对差值 `+0.0pp`，95% CI `[-7.8, +7.8]`，McNemar `p=1.0`。
- 分层：VERIFIED 9 题中 react 6 / ours 6；PROVISIONAL 11 题中 react 1 / ours 2；GAP 31 题中 react 1 / ours 0。
- 逐族漏斗：11/17 家族训练期 0 胜（获取瓶颈）；2 个家族训练胜但零提示回放未过（入库瓶颈）；学到技能的 5 个家族上两臂持平。
