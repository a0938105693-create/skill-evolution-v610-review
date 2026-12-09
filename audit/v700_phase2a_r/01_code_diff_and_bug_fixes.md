# Phase 2A-R 交付物 1：源码变更清单与核心缺陷修复说明

> **基线提交（Phase 2A）**：`f3bb9e4a7a63e52c386bcafab6cc168e887b1fb1`
> **冻结基线保护**：`v610-baseline-frozen` (`0c7512e6ca39291314d3326f244b5021cd3901d4`)、`audit/v700_phase1f/datasets/` 与 `audit/v700_phase2a/` 全程零修改。

---

## 1. 两个优先确定性代码缺陷修复（§二）

| 缺陷编号 | 涉及文件 | 原错误实现 | Phase 2A-R 修复实现 | 永久回归测试 |
|---|---|---|---|---|
| **Bug R1** | [`task_completeness_verifier.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_completeness_verifier.py) | `if len(events) >= 2 and not deps: gates["T2_dag_acyclic"] = False`（误杀所有无边独立/并行任务） | 移除该错误分支，允许合法零边 DAG（`E = ∅`）；保留 Kahn 无环、悬空边与自环硬拦截，并由 `T5_io_contracts_complete` 严格检查消费上游产出的必要数据依赖路径 | `BugR1_1`–`BugR1_5`（5/5 PASS） |
| **Bug R2** | [`task_completeness_verifier.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_completeness_verifier.py) | `crit_map[fc] = matched_eids or ([events[-1].event_id] if events else [])`（无支撑时兜底映射到最后一个事件，伪造终局覆盖） | 彻底删除兜底逻辑；实现 `_verify_final_acceptance_criterion_support`，要求每条终局条件有显式动作+实体双重支撑并保存完整 `criteria_evidence`，无支撑或仅通用词重叠时硬拒绝 | `BugR2_1`–`BugR2_4`（4/4 PASS） |

---

## 2. R1–R3 架构升级模块一览

| 模块 | 文件路径 | 核心职责与修复问题 |
|---|---|---|
| **R2 十要素语义角色与带条件动作等价层** | [`semantic_roles.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/semantic_roles.py)（新增） | 实现 10 要素 `StructuredEventRoles`（分离 `entity_head / identifying_modifiers / mutable_attributes / agent / patient / recipient / source / destination / instrument / quantity_or_measure`）与 `are_predicates_semantically_equivalent`（禁止无条件合并 `move/pour/transfer`、`locate/retrieve`、`inspect/measure` 及物理电器上的 `disable/deactivate`） |
| **R1 两阶段任务编译器** | [`two_stage_compiler.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/two_stage_compiler.py)（新增） | Stage 1 轻量骨架+`R_i`需求+无环 DAG（≤2 轮局部修订，根治 `CT25`/`CT28` 振荡）→ Stage 2 锁定骨架分批补齐十要素角色与 I/O 契约（每批 ≤4 事件，根治 `6104387_2` 超长截断）→ 确定性合并与 `event_id` 精确双射校验 |
| **R3 三态状态机与防目标替换门禁** | [`task_compiler.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_compiler.py), [`task_completeness_verifier.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_completeness_verifier.py) | 显式分离 `PlanStatus`（新增 `UNSUPPORTED_ENVIRONMENT`）、`EnvGroundingStatus`（`ENVIRONMENT_GROUNDED` / `UNSUPPORTED_ENVIRONMENT` / `UNKNOWN`）与 `ExecutionStatus`（`TASK_EXECUTION_SUCCESS` / `NOT_EXECUTED_PLAN_ONLY` / `BLOCKED_UNVERIFIED`）；新增 `audit_instruction_env_grounding` + Gate `T9_no_unverified_goal_substitution` 与 `R_i -> E_j` 独立覆盖交叉核验 |
| **R2 十要素提示词与反馈短接** | [`task_planner.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_planner.py), [`plan_feedback.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/plan_feedback.py) | 升级事件解析为 10 角色结构并保留通用条件分支范例；遇到 `UNSUPPORTED_ENVIRONMENT` 时立即短接退出反馈循环，禁止诱导模型静默替换用户目标 |
| **永久回归测试套件** | [`test_phase2a_r_regression.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/tests/test_phase2a_r_regression.py)（新增） | 23 项永久回归测试覆盖 Bug R1（5）、Bug R2（4）、R2（5）、R3（5）、R1 两阶段与 `CT25/CT28/6104387_2`（4） |

---

## 3. Git Diff 统计（相对于 Phase 2A 基线 `f3bb9e4`）

```text
v700_clean/core/plan_feedback.py              |   2 +-
 v700_clean/core/task_compiler.py              | 333 +++++++-----
 v700_clean/core/task_completeness_verifier.py | 729 ++++++++++++++++++++++----
 v700_clean/core/task_planner.py               |  92 ++--
 4 files changed, 882 insertions(+), 274 deletions(-)
```
