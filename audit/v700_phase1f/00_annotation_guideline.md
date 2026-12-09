# Phase 1F 独立测试集人工标注规范（Annotation Guideline）

> **目的**：为 Phase 1F-A（200 例独立事件语义样本）与 Phase 1F-C（30 道复杂长程任务）建立客观、统一、可审计的人工参考答案标注口径，确保评测前测试集冻结且与 Phase 1 的 66 例黄金案例零重叠。

---

## 1. Phase 1F-A（200 例独立事件语义样本）标注规范

每条样本包含以下字段：
- `id`：`S001`–`S200`；
- `env_domain`：`scienceworld`、`appworld` 或 `general`；
- `phenomena`：显式标签列表，覆盖 12 类必测现象（`complex_svo`, `multi_attributive`, `multi_adverbial`, `multi_complement`, `numeric_quantifier`, `universal_quantifier`, `negative_condition`, `conditional_branch`, `multi_event_nesting`, `temporal_dependency`, `multi_param_interaction`, `state_vs_action_confusion`）；
- `text`：自然语言输入陈述（与 `golden_60_cases.py` 66 例严格零重叠）；
- `reference`：逐样本人工参考答案，包含：
  1. `primary_predicate`：主事件规范动作谓词（若为纯系表状态陈述句则为 `assert_state`；若为多事件嵌套句则标主动作谓词，并在 `nested_predicates` 列出全部必要谓词）；
  2. `subject`：真实施事主语（祈使句省略主语标 `"agent"`；被动语态如 `"X was disputed by Y"` 的真实施事是 `"Y"` 而非表层主语 `"X"`）；
  3. `object`：核心受事宾语（剥离前缀修饰定语与量词）；
  4. `obj_attrs`：宾语多重属性/状态定语列表（如 `["heated", "metallic"]`、`["cracked", "ceramic"]`）；
  5. `instrument`：显式工具/手段（无则 `"default_in_env"`）；
  6. `destination`：显式目的地/目标容器/接收者（无则 `"default_in_env"`）；
  7. `quantifier`：`exists_1 | exists_k | forall`（如 `exactly two` / `at least three` -> `exists_k`；`all` / `every` / `each` -> `forall`），若 `exists_k` 同时标 `quant_count`；
  8. `constraints`：关键逻辑/否定/数值/时序/交互约束短语清单（用于计算关键约束召回率，缺任一即记约束遗漏）；
  9. `exclusions`：显式排斥项列表（如 `except 'Family'` -> `["family"]`）；
  10. `has_conditional_branch`（布尔）与 `min_branches`（若含 `if/else`, `unless`, `otherwise`, `in case` 条件分支则为 `True` / `>=2`）；
  11. `nested_predicates`：若句子包含 ≥2 个串联/嵌套操作（如“先查找、再放入”），列出全部必要事件谓词；
  12. `stage_kind`：`state_change | info_query | conditional_branch | final_commit`。

### 严格评测判据
- **核心谓词准确率**：`norm(got_pred) == norm(ref.primary_predicate)`；
- **参数角色准确率**：对每条样本的 `{subject, object, instrument, destination, obj_attrs_primary}` 逐槽判分，报告宏/微 Precision、Recall、F1 与总体角色准确率；
- **关键约束召回率**：参考答案中每一条 `constraints` 与 `exclusions` 是否被解析器保留在 `five_tuple.C` / `extra_constraint` / `exclusions` 中（精确检出率 + 遗漏率）；
- **量词识别准确率**：`quantifier`（及 `exists_k` 时的 `quant_count`）完全匹配比例；
- **条件分支识别准确率**：在全部样本上对 `has_conditional_branch`（及分支数 `>=2`）的准确率与正类召回率；
- **完全事件结构匹配率（Exact Full-Structure Match）**：单条样本的**核心谓词 + 全部参数角色 + 量词 + 全部关键约束 + 条件分支 + 多事件无遗漏（`len(nested_predicates) <= 1` 或全部检出）**同时 100% 匹配才记为 1（极严格，真实反映短板！）。

---

## 2. Phase 1F-C（30 道复杂长程任务）标注规范

每道复杂任务（`CT01`–`CT30`）包含：
- `task_id`、`env_domain`、`instruction`（完整多步复杂任务指令）；
- `required_events`：人工标注的全部必要事件清单，每条含 `{event_id, predicate, object, tool, destination, critical: bool, inputs: [], outputs: [], precondition, postcondition, intermediate_state}`；
- `dependencies`：必要有向依赖边列表 `[[u, v], ...]`（表示 `u` 必须在 `v` 之前或为 `v` 提供输入）；
- `parallel_groups`：可并行执行的事件集合列表（如有）；
- `conditional_branches`：任务级显式条件分支结构（`{condition, true_event, false_event}`）；
- `final_acceptance_criteria`：最终端到端验收条件集合（必须全部被任务结构终态覆盖）。

### 严格评测判据
- **必要事件覆盖率**：被解析结构覆盖的 `required_events` 比例；
- **关键事件遗漏率**：标有 `critical=True` 的必要事件被遗漏的比例（**要求 0%**，未达标须诚实报告 FAIL 并归因！）；
- **依赖关系准确率**：输出 DAG 边集与参考 `dependencies` 的匹配准确率 / F1；
- **输入输出契约完整率**：已识别事件中 `I / O / inputs / outputs` 均非空且相邻接口可衔接的比例；
- **最终目标覆盖率**：参考 `final_acceptance_criteria` 被结构终态覆盖的比例。

---

## 3. Phase 1F-D 失败归因六分类标准

所有在 1F-A、1F-B、1F-C 中出现的失败样本必须归入以下 6 类之一，并完整保存 `{input, actual_output, intermediate_structure, expected_structure, diff, category, root_cause}`：
1. `lexical_syntactic_parse_failure`：词法表未收录动词/形容词、被动语态、从句、标点切分等句法解析失败；
2. `event_role_identification_failure`：主宾语倒置、工具与目的地混用、状态定语与核心谓词混淆、量词数错判；
3. `logical_constraint_loss`：否定条件（`not yet`, `unless`, `neither...nor`）、数值边界（`at most`, `between`）、排斥条件或条件分支丢失；
4. `scope_algebra_error`：范围代数违反反身性/反对称性/传递性/排斥继承/前置后置蕴含或交互约束等数学性质；
5. `task_structure_omission`：复杂多事件/长程任务遗漏必要子事件、并行块、条件分支或依赖边；
6. `reference_annotation_ambiguity`：自然语言本身存在多种合理等价切分导致的参考标注歧义。
