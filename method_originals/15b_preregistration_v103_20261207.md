# v103 规模化实验预注册协议（运行前冻结）

> [!IMPORTANT]
> 本协议在启动任何 `v103` 规模化实验之前写定。主指标、检查点、统计检验方法事后不得更改；任何负面、零提升或偏差结果均如实报告，绝不挑选检查点或单独汇报无基线对照的子集成功率。

## 1. 被测代码（冻结）与相对 v102 的精确变更
- **冻结代码包**：`unified_core_v103`、`exp_unified_scienceworld_v103`、`exp_unified_appworld_v103`（`sw_adapter.py` 与 `v943` 原版逐行一致；`aw_adapter.py` 终结前 0 次 `world.evaluate()`；零词元拦截补丁）。
- **相对 v102 的 3 项架构升级 + 1 项缺陷修复**：
  1. **子任务逐步累积技能（Stage-Certified Incremental Accumulation）**：对失败训练题中拥有明确公开观测证据（`verification_evidence` 非空）的前序已达标子阶段，经 0-LLM 预筛 + `Gate S` 单阶段零提示独立回放 + `0.0%` 半重叠检查 + `Gate B` 受影响历史整题 0 遗忘回归后，以 `stage_certified_only=True` 入库（只记 `stage_verified_probes`，绝不混入整题 `verified_task_ids`；检索时诚实归类为 `PROVISIONAL`，待后续整题通关复用证实后再毕业升级为整题认证）。
  2. **方法二因果修复内化入技能（M2 Repair Knowledge Integration）**：对靠方法二救活赢下的轨迹，向 `P3` 蒸馏器结构化注入 `M2 RECOVERY CONTEXT`（`failure_cause`、`missing_delta`、`repaired_steps_hint`、失败轨迹证据 ID），要求将修复步骤内化为流程化 SOP 并同步蒸馏参数化 `recovery_pitfall`，最终仍由零提示独立回放门禁公平验收。
  3. **有规划地重访难家族（Planned Skill-Driven Revisit）**：每批若产生新技能增量，仅在 `allowed_train_ids` 的历史失败任务池中，通过 0-LLM 绑定挑选覆盖阶段数严格净增长或命中新技能谓词的未通关家族代表题（每批至多 `revisit_per_batch=2` 题，每家族每轮至多 1 题，每题至多重访 `1` 次），重访开销全额计入总训练成本且单列 `revisit_history` 账本，不混入首次课程 `cum_pass1_rate`。
  4. **工程修复**：修复 `batch_evolver.py` 工作流泛化时将旧具体词残留为域名的 Bug A（已通过真实 `sw_scope_lattice` 单元测试回归），并改为 AppWorld 每 seed 独立启停 4 个干净环境服务防止长跑中断。
- 运行期间不再修改 `v103` 代码；如发现影响有效性的 bug，登记偏差并新开版本从头重跑。

## 2. 数据划分与公平性约束
| 环境 | 训练课程（仅限 `train`） | 隔离开发集评测 | 冻结测试集 |
| :--- | :--- | :--- | :--- |
| ScienceWorld | 全 17 家族分层抽样 `N=51`（`batch=9`，`revisit_per_batch=2`） | `dev` 全量 51 题 | `test_seen` 85 / `test_unseen` 64，**本轮不触碰** |
| AppWorld | 分层抽样 `N=45`（`batch=9`，`revisit_per_batch=2`） | `dev` 全量 57 题 | `test_normal` / `test_challenge`，**本轮不触碰** |

- **算力隔离**：严格仅使用 `A100` GPU 3（`Qwen3.5-9B-w4a16`，`127.0.0.1:8614`）与 A100 CPU 上的 BGE 服务（自动重连隧道 `127.0.0.1:8602`），绝不触碰 GPU 0/1/2。
- **四臂完全对称**：`react`、`react_same_lib`（同一演化库 + BGE 平坦检索）、`reflexion`（`pass@3` 单列，不混入 `pass@1`）、`ours_full`（评测期关闭 M2，严格单次 `pass@1`）。共享同一执行器、同一底座、同一步数上限（SW 45 / AW 40）、同一 seed。

## 3. 主指标、分层对照与统计检验（预先锁定）
- **重复 seed**：`seed ∈ {42, 43, 44}`，每 seed 独立完成演化与全量 `dev` 评测。
- **主指标**：终态技能库在全量 `dev` 上的零反馈 `pass@1`，`ours_full` 对比 `react` 及 `react_same_lib`。
- **统计检验**：三 seed 合并配对（SW 153 对 / AW 171 对），报告双侧精确 McNemar `p` 值、按题聚类 10,000 次 bootstrap 95% CI 以及逐 seed 明细。
- **分层透明原则**：汇报 `VERIFIED_IN_SCOPE` / `PROVISIONAL_IN_SCOPE` / `GAP` 时，**强制并列展示 `react` 与 `react_same_lib` 在完全相同子集上的通过数**，并如实报告训练与评测双端总 token 开销、半重叠率、出厂全集回归遗忘率与规划重访转化率。
