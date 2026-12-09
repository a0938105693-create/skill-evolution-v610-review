# Phase 2A 交付物 7：失败归因与典型案例完整解剖

> **完整失败样本 JSON（含原始 9B 输出、结构差异与全部反例修订轮次）**：
> - 2A-A E4 失败全集（137 例）：[`phase2a_a_failures_e4_strict.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/error_cases/phase2a_a_failures_e4_strict.json)
> - 2A-B Grounded-27 E4 差异全集（12 例）：[`phase2a_b_failures_grounded27_e4.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/error_cases/phase2a_b_failures_grounded27_e4.json)
> - 全部 200 例原始 9B 输出与轨迹：[`phase2a_a_all_200_outcomes.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/phase2a_a_all_200_outcomes.json)
> - 全部 30 道复杂任务 12 要素编译产物：[`phase2a_b_compiled_30_plans.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/phase2a_b_compiled_30_plans.json)

---

## 1. Phase 2A-A（200 例）失败归因分布（E4 严门禁，共 137 例非完全匹配）

### 1.1 按六大归因主类统计
| 归因类别 | 样本数 | 占比 |
|---|---:|---:|
| `event_role_identification_failure` | 74 | 54.0% |
| `lexical_syntactic_parse_failure` | 29 | 21.2% |
| `logical_constraint_loss` | 24 | 17.5% |
| `task_structure_omission` | 10 | 7.3% |

### 1.2 按具体差异槽位频次统计（单样本可有多槽位差异）
| 差异槽位 | 出现次数 | 根因诊断 |
|---|---:|---|
| `role.object` | 92 | — |
| `primary_predicate` | 46 | — |
| `role.destination` | 35 | — |
| `missing_constraints` | 24 | — |
| `quantifier` | 15 | — |
| `role.instrument` | 11 | — |
| `omitted_nested_events` | 10 | — |
| `role.obj_attrs` | 9 | — |
| `conditional_branch` | 3 | — |
| `role.subject` | 2 | — |

### 1.3 三大深层机理归因（科研复核核心发现）
1. **复合名词头切分与双宾语角色边界歧义（约占 2A-A 差异的 ~45%）**：
   - 如 `S003` (`client` vs `corporate client`)、`S004/S005` (`probe` vs `thermal probe`)、`S007/S008` (`spreadsheet` + `obj_attrs=['quarterly','audit']` vs `audit spreadsheet`)、`S018/S019` (`35 dollars` vs `Jordan`/`Priya` 双宾语直接受事选择)。冻结 9B 往往把限定性复合修饰词拆入 `obj_attrs`，在严格单字符串精确匹配口径下产生大量 `role.object` 失配。
2. **开放域 107 谓词近义选择差异（占 46 次 `primary_predicate` 差异主体）**：
   - 如 `delete` vs `remove`/`discard`、`send` vs `transfer`/`share`、`activate` vs `enable`、`pick_up` vs `select`。单靠冻结 9B 与无真值确定性门禁无法保证精确命中开放域单选词形。
3. **冻结 9B 真实语义能力边界（~20% 差异）**：
   - 嵌套多事件遗漏（`omitted_nested_events = 10`）、隐含对比过滤条件分支遗漏（`conditional_branch = 3`）、复杂从句约束丢失（`missing_constraints = 24`）及偶发量词误判（`quantifier = 15`）。

---

## 2. Phase 2A-A 典型失败原文与结构差异摘录（前 8 例）

#### 案例 `S001` (`appworld` | 现象: `['complex_svo']` | 归因: `logical_constraint_loss`)
- **输入**：`The billing department reimbursed Dr. Rivera for the duplicate charge`
- **差异 Diff**：`["role.object: got='charge' vs exp='Dr. Rivera'", "missing_constraints: ['for the duplicate charge']"]`
- **9B 最终候选**：`{"primary_predicate": "refund", "subject": "billing department", "object": "charge", "obj_attrs": ["duplicate"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": [], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["for Dr. Rivera"], "exclusions": [], "has_conditional_branch": false, "conditional_branches": [], "nested_predicates": ["`
- **参考真值**：`{"primary_predicate": "refund", "subject": "billing department", "object": "Dr. Rivera", "obj_attrs": [], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["for the duplicate charge"], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["refund"], "stage_kind": "state_change"}`

#### 案例 `S003` (`appworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`The corporate client was refunded by the billing system`
- **差异 Diff**：`["role.object: got='client' vs exp='corporate client'"]`
- **9B 最终候选**：`{"primary_predicate": "refund", "subject": "billing system", "object": "client", "obj_attrs": ["corporate"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": [], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "conditional_branches": [], "nested_predicates": ["refund"], "stage_kin`
- **参考真值**：`{"primary_predicate": "refund", "subject": "billing system", "object": "corporate client", "obj_attrs": [], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["refund"], "stage_kind": "state_change"}`

#### 案例 `S004` (`scienceworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`Lab Technician Lin delivered the thermal probe to Professor Gomez`
- **差异 Diff**：`["role.object: got='probe' vs exp='thermal probe'"]`
- **9B 最终候选**：`{"primary_predicate": "deliver", "subject": "lab technician lin", "object": "probe", "obj_attrs": ["thermal"], "instrument": "default_in_env", "destination": "professor gomez", "adverbials": [], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "conditional_branches": [], "nested_predicates": ["deliver"], "stage`
- **参考真值**：`{"primary_predicate": "deliver", "subject": "Lab Technician Lin", "object": "thermal probe", "obj_attrs": [], "instrument": "default_in_env", "destination": "Professor Gomez", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["deliver"], "stage_kind": "state_change"}`

#### 案例 `S005` (`scienceworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`Professor Gomez received the thermal probe from Lab Technician Lin`
- **差异 Diff**：`["role.object: got='probe' vs exp='thermal probe'"]`
- **9B 最终候选**：`{"primary_predicate": "retrieve", "subject": "professor gomez", "object": "probe", "obj_attrs": ["thermal"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": ["from lab technician lin"], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["from lab technician lin"], "exclusions": [], "has_conditional_branch": false, "conditional_branches`
- **参考真值**：`{"primary_predicate": "retrieve", "subject": "Professor Gomez", "object": "thermal probe", "obj_attrs": [], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["from Lab Technician Lin"], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["retrieve"], "stage_kind": "state_change"}`

#### 案例 `S006` (`appworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`The security daemon locked Maya's Venmo wallet after three failed attempts`
- **差异 Diff**：`['role.object: got=\'wallet\' vs exp="Maya\'s Venmo wallet"']`
- **9B 最终候选**：`{"primary_predicate": "lock", "subject": "security daemon", "object": "wallet", "obj_attrs": ["Maya's", "Venmo"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": ["after three failed attempts"], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["after three failed attempts"], "exclusions": [], "has_conditional_branch": false, "conditi`
- **参考真值**：`{"primary_predicate": "lock", "subject": "security daemon", "object": "Maya's Venmo wallet", "obj_attrs": [], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["after three failed attempts"], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["lock"], "stage_kind": "state_change"}`

#### 案例 `S007` (`appworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`Clara forwarded the quarterly audit spreadsheet to the external reviewer`
- **差异 Diff**：`["role.object: got='spreadsheet' vs exp='audit spreadsheet'"]`
- **9B 最终候选**：`{"primary_predicate": "send", "subject": "Clara", "object": "spreadsheet", "obj_attrs": ["quarterly", "audit"], "instrument": "default_in_env", "destination": "external reviewer", "adverbials": [], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "conditional_branches": [], "nested_predicates": ["send"], "stage`
- **参考真值**：`{"primary_predicate": "send", "subject": "Clara", "object": "audit spreadsheet", "obj_attrs": ["quarterly"], "instrument": "default_in_env", "destination": "external reviewer", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["send"], "stage_kind": "state_change"}`

#### 案例 `S008` (`appworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`The external reviewer rejected the quarterly audit spreadsheet sent by Clara`
- **差异 Diff**：`["role.object: got='spreadsheet' vs exp='audit spreadsheet'"]`
- **9B 最终候选**：`{"primary_predicate": "reject", "subject": "external reviewer", "object": "spreadsheet", "obj_attrs": ["quarterly", "audit"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": ["sent by Clara"], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["sent by Clara"], "exclusions": [], "has_conditional_branch": false, "conditional_branches": `
- **参考真值**：`{"primary_predicate": "reject", "subject": "external reviewer", "object": "audit spreadsheet", "obj_attrs": ["quarterly"], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": [], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["reject"], "stage_kind": "state_change"}`

#### 案例 `S011` (`appworld` | 现象: `['complex_svo']` | 归因: `event_role_identification_failure`)
- **输入**：`Daniela borrowed a DSLR camera from Kevin until Monday`
- **差异 Diff**：`["role.object: got='camera' vs exp='DSLR camera'"]`
- **9B 最终候选**：`{"primary_predicate": "borrow", "subject": "Daniela", "object": "camera", "obj_attrs": ["dslr"], "instrument": "default_in_env", "destination": "default_in_env", "adverbials": ["from kevin", "until monday"], "result_predicative": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["from kevin", "until monday"], "exclusions": [], "has_conditional_branch": false, "conditional_branches": [],`
- **参考真值**：`{"primary_predicate": "borrow", "subject": "Daniela", "object": "DSLR camera", "obj_attrs": [], "instrument": "default_in_env", "destination": "default_in_env", "quantifier": "exists_1", "quant_count": null, "constraints": ["from Kevin", "until Monday"], "exclusions": [], "has_conditional_branch": false, "min_branches": 0, "nested_predicates": ["borrow"], "stage_kind": "state_change"}`


---

## 3. Phase 2A-B（Grounded-27）全部 12 例非满分任务明细

- **`CT06`** (`PLAN_VERIFIED`, rev=0): diffs=`['causal_deps=3/4']`
- **`CT07`** (`PLAN_VERIFIED`, rev=2): diffs=`["omitted_critical_events=['E2']", 'causal_deps=2/4']`
- **`CT11`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['complete_task() invoked cleanly']"]`
- **`CT12`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['complete_task() called without answer']"]`
- **`CT15`** (`PLAN_VERIFIED`, rev=0): diffs=`["missing_final_criteria=['CSV verified on disk']"]`
- **`CT18`** (`PLAN_VERIFIED`, rev=1): diffs=`['causal_deps=2/3']`
- **`CT23`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E3']", 'causal_deps=1/4', "missing_final_criteria=['zero unredacted secrets loaded']"]`
- **`CT24`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E1', 'E3']", 'causal_deps=1/3']`
- **`CT25`** (`PLAN_UNVERIFIED`, rev=3): diffs=`['empty_or_unparsed_plan']` | hard_errors=`["T3_parallel_groups_valid: Events ('E1', 'E2') declared parallel have a directed dependency between them."]`
- **`CT28`** (`PLAN_UNVERIFIED`, rev=3): diffs=`['empty_or_unparsed_plan']` | hard_errors=`['T2_dag_acyclic: Self-loop dependency on E1.', 'T2_dag_acyclic: Self-loop dependency on E2.']`
- **`CT29`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E1']", 'causal_deps=2/4']`
- **`CT30`** (`PLAN_VERIFIED`, rev=0): diffs=`["omitted_critical_events=['E2']", 'causal_deps=2/5', "missing_final_criteria=['strict promotion gate applied']"]`

### 2A-B 失败机理解剖
1. **2 道被 Module D 拦截未执行（`CT25`, `CT28`）**：冻结 9B 在 3 轮反例反馈后仍未消除自环（`CT28`）或并行组与依赖边矛盾（`CT25`）——证明 Module B+D 成功防止非法计划进入执行，同时也表明 9B 在图约束定点修改上仍有失败长尾。
2. **已验证但与参考图存在细粒度差异（`CT06, CT07, CT11, CT12, CT15, CT18, CT23, CT24, CT29, CT30`）**：
   - **代码标识符式终态描述失配**：`CT11/CT12` 参考标准写为 `complete_task() invoked cleanly`，9B 写为自然语言 `task completed`；
   - **颗粒度合并或重命名**：`CT07` 将 `filter` 合并进 `locate heated uncooled metallic containers`；`CT24` 用 `run static workflow audit` / `run scope audit` 替代 `read` + `verify`。
