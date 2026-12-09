# Phase 2A-R 交付物 7：失败归因与完整差异案例

> **完整失败样本 JSON（含原始候选、十要素角色、每轮修订轨迹与双口径差异）**：
> - 2A-R-A E4 失败全集（原始词面 121 例 / 语义口径 103 例）：[`phase2a_r_a_failures_e4_strict.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a_r/error_cases/phase2a_r_a_failures_e4_strict.json)
> - 2A-R-B Grounded-27 E4 差异全集（14 例）：[`phase2a_r_b_failures_grounded27_e4.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a_r/error_cases/phase2a_r_b_failures_grounded27_e4.json)

---

## 1. Phase 2A-R-A（200 例）差异槽位对比（原始词面 vs 十要素语义口径）

| 差异槽位（原始词面） | 词面频次 | 对应语义口径频次 | 根因解读 |
|---|---:|---:|---|
| `role.object` | 59 | 31 | — |
| `primary_predicate` | 46 | 43 | — |
| `role.destination` | 38 | 36 | — |
| `missing_constraints` | 21 | 21 | — |
| `role.obj_attrs` | 16 | 9 | — |
| `quantifier` | 15 | 15 | — |
| `role.instrument` | 13 | 13 | — |
| `omitted_nested_events` | 6 | 0 | — |
| `role.subject` | 4 | 4 | — |
| `conditional_branch` | 2 | 2 | — |
| `json_parse_or_compile_failed` | 1 | 1 | — |

- **核心定量洞察**：引入十要素角色层后，`role.object` 失配在词面口径从 Phase 2A 的 `92` 次降为 `59` 次，在十要素语义口径进一步降为 `31` 次；但剩余的 **43 次带条件语义谓词失配**、**21 次约束遗漏**、**16 次量词误判** 与 **10 次嵌套子事件遗漏** 确证为当前冻结 9B 模型的真实语义理解边界与高 FA 瓶颈。

---

## 2. Phase 2A-R-B（Grounded-27）全部 14 例差异任务明细

- **`CT05`** (`PLAN_VERIFIED`, rev=0): diffs=`['causal_deps=3/4']`
- **`CT06`** (`PLAN_VERIFIED`, rev=0): diffs=`['causal_deps=3/4']`
- **`CT07`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E2']", 'causal_deps=2/4']`
- **`CT11`** (`PLAN_VERIFIED`, rev=1): diffs=`["missing_final_criteria=['complete_task() invoked cleanly']"]`
- **`CT12`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['complete_task() called without answer']"]`
- **`CT15`** (`PLAN_VERIFIED`, rev=1): diffs=`["omitted_critical_events=['E2']", 'causal_deps=3/4']`
- **`CT17`** (`PLAN_VERIFIED`, rev=1): diffs=`['causal_deps=4/5']`
- **`CT22`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E4']", 'causal_deps=2/4', "missing_final_criteria=['verified backup exists']"]`
- **`CT23`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['zero unredacted secrets loaded']"]`
- **`CT24`** (`PLAN_UNVERIFIED`, rev=3): diffs=`['empty_or_blocked_plan']` | hard_errors=`["T6_completeness_and_final_goal: Final acceptance criterion 'Static workflow and scope audits completed on every skill' lacks verified event support (insufficient_entity_support(cov=0.20, missing=['static', 'workflow', 'scope', 'audit']))."]`
- **`CT25`** (`PLAN_VERIFIED`, rev=1): diffs=`["missing_final_criteria=['conditional alert evaluated']"]`
- **`CT28`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['0% regression enforced']"]`
- **`CT29`** (`PLAN_UNVERIFIED`, rev=3): diffs=`['empty_or_blocked_plan']` | hard_errors=`["T6_completeness_and_final_goal: Final acceptance criterion 'Audit trail archived and verified' lacks verified event support (missing_required_action_events=['test_replay'])."]`
- **`CT30`** (`PLAN_UNVERIFIED`, rev=3): diffs=`['empty_or_blocked_plan']` | hard_errors=`["T6_completeness_and_final_goal: Final acceptance criterion 'Promotion to L1 completed only if metrics meet thresholds' lacks verified event support (missing_required_action_events=['release_commit']; insufficient_entity_support(cov=0.00, missing=['promotion']))."]`
