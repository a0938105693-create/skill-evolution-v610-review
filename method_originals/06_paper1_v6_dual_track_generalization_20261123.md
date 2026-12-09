# 论文一方法一 + 方法二完整重构施工方案（V6.0 双轨泛化与可规划演化）

- **日期**：2026-11-23
- **负责节点**：`@m1m2-engine`
- **停机留档确认**：`task-5780`（S2-V5）已干净终止，`exp_unified_alfworld_s2_v5/` 已有 14 题实跑日志完整保留未删改；本地 `8601`（LLM）与 `8602`（BGE）常驻服务在线完好。
- **核心依据**：严格对照 `#386` 指出之 5 项方法论缺口与 S2-V5 14 题实跑日志铁证（如伪 `plan:composite_*` 写死单题物体且无法抽象泛化、`activate_desklamp` 错绑 `move_object_to_location_12`、被动靠余弦凑对导致 13 题零新 L1 长出），100% 领域无关、零环境词、零答案提示、严守 `#224` 纯净论文一边界（单路规划，绝不掺入 M3 三通道 RRF 与 M4 多路 DAG 束搜索）。

---

## 一、超图节点、双轨超边与类 PyTorch 显式接口数据结构

彻底废除 `replay_set=1`、写死单题实例词且无法抽象的伪 `plan:composite_*`，在 [hypergraph_lib.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/hypergraph_lib.py) 中建立统一的一等公民技能模型：

### 1.1 两类一等公民技能节点（均支持沿 $E_{\text{abst}}$ 从 `L0 → L1 → L2` 抽象泛化）

| 字段 | 原子子函数（`node_type = "atomic_subskill"`） | 类 PyTorch 流程组合技能（`node_type = "composite_workflow"`） |
| :--- | :--- | :--- |
| **抽象层级** | `abstraction_level ∈ {0, 1, 2}`：`0`=全变量绑定具体值；`1`=放开 1 个变量维度；`2`=放开 $\ge 2$ 个变量维度 | **同上（一等公民支持 `L0 → L1 → L2` 抽象泛化！）** |
| **显式函数签名 `signature`** | `params`: `[{"name", "role", "domain_type": "concrete"\|"generalized", "domain_desc"}]`；`input_contract` ($I$)；`output_contract` ($O / S_{\text{mid}}$)；`verify_criterion` ($J_{\text{obs}}$) | 显式对外形参列表 `params`（如 `(target_obj, dest_loc)`）、入口契约 `input_contract`、终态契约 `output_contract` |
| **结构化作用域 `scope`** | `<D_S, I, G, O, C, J>` + **`core_operator`**（显式核心算子锚点，程序级严防跨算子错绑）+ **`variables`**（逐变量标明 `concrete/generalized` 与已实证值集 `verified_values`）+ **`unsupported_exclusions`** | 同左（完整事件语义六元组 + `core_operator` + 显式变量槽位 + 负边界排斥表） |
| **可执行函数体** | `procedure[]`（通用规程步）+ `case_guards[]` + `pitfalls[]` | **`call_graph[]`（类 PyTorch `forward()` 调用链）**：每步声明 `callee_skill_id`、`arg_bindings`（将外层 `$param.*` 绑定至子函数形参）、`expected_s_mid` 与 `s_mid_verify_rule`；另含流程级 `case_guards[]` 与 `pitfalls[]` |
| **实证元数据** | `replay_set[]`（100% 仅限官方 `train`）、`provenance[]` | 同左（含经主动变量拓展探索通过的全部 `train` 任务） |

### 1.2 双轨超图边与运行时实参实例化（类 PyTorch 调用复用）
1. **抽象边 $E_{\text{abst}}$（轨道 ① 抽象层级泛化）**：
   `{"low_skill_id", "high_skill_id", "generalized_var_name", "from_domain", "to_domain", "delta_level": 1}`
   - 严格计量**哪一个具体变量维度**被放开；**严守低层优先保留公理**：永远完整保留底层精确 `L0`，绝不覆写或删除。
2. **组合超边 $E_{\text{comp}}$（轨道 ② 流程层级组合泛化）**：
   `{"workflow_node_id", "callee_skill_ids": [...], "arg_mappings": [...], "s_mid_contracts": [...]}`
   - **动态实参展开 `instantiate_workflow(wf_node, actual_args)`**：推理/执行时将 `$param.*` 替换为当前任务实参，实时读取每个 `callee_skill` 最新版本的 `procedure / case_guards / pitfalls`（底层子函数经 M2 升级注意事项后，所有引用它的上层流程技能自动同步受益！），并将每步 `expected_s_mid` 直接注入 G-03 阶段核验器与 M2 接口诊断器；
   - **全局反向依赖索引**：底层子函数被修改时，门禁二自动顺着 $E_{\text{comp}}$ 把依赖它的上层 `composite_workflow` 关联任务一并纳入精确受影响全集 $\mathcal{A}(\Delta S)$ 执行 100% 回归验证。

---

## 二、“先规划所需技能 + 全局关联约束 + 双轨可规划主动演化”完整闭环

### 2.1 任务入口：先规划所需技能 + 全局超图关联约束查表（`m3_m4_router.py`）
严格保持 `#224` 纯净论文一边界（单路规划，无 M3 RRF、无 M4 多路束搜索），分两步落实全局关联约束与低层优先公理：

1. **Step 1（流程组合技能优先查表 — 严守低层 `L0` 精确优先 $\to$ 沿 $E_{\text{abst}}$ 逐级上溯 `L1 → L2`）**：
   - 先用任务事件语义检索 `composite_workflow` 节点：`L0` 仅限 `exact_match` $\to$ 未中则沿 $E_{\text{abst}}$ 及全局泛化层按 `L1 → L2` 查 `contained_valid`（必须同时满足 `core_operator` 匹配 + 四步反例包含 + 零 `unsupported_exclusions` 命中）；
   - 命中则抽取任务实参 `actual_args`，调用 `instantiate_workflow(wf_node, actual_args)` 直接产出带显式子函数与 `expected_s_mid` 契约的执行计划。
2. **Step 2（无整流程命中 $\to$ 先规划所需子技能接口蓝图 `RequiredSkillPlan` + 全局关联三分类）**：
   - 规划器按任务事件结构产出有序子技能需求链，每步声明 `core_operator`、`params`、`I_interface` 与 `O_interface (S_mid)`（保证相邻步接口闭合 $O_{k-1} \Rightarrow I_k$）；
   - 对每个子技能需求查阅全局超图（严守 **`L0` 精确优先 $\to$ `L1` 包含 $\to$ `L2` 包含**，并强制 **`core_operator` 同构前置过滤**彻底根治 `activate_desklamp` 错绑 `move_object`），产出**三类显式关联决策**：
     - **`CALL_DIRECT`**：命中精确 `L0`（优先）或已验证 `L1/L2` 包含技能 $\to$ 直接实参绑定调用；
     - **`PLANNABLE_VAR_GAP`**：存在同 `core_operator`、同 `I→O` 接口的已有低层技能，且仅在**恰好 1 个具体变量槽位**超出当前域 $\to$ 标记为明确可规划变量拓展目标 `(base_skill_id, var_name, target_value)`（执行期不强行跨界误绑，通关后定向沿该变量维度规划泛化！）；
     - **`NEW_ATOMIC_GAP`**：库中无同算子技能 $\to$ 标记为新建 `L0` 原子子函数目标。

### 2.2 双轨可规划主动泛化引擎（`m1_evolver.py` + `m1_consolidator.py`）

彻底告别“等两道题瞎撞靠余弦凑对”的被动模式，升级为**单题起手即可按变量维度可规划拓展**的双轨引擎：

```mermaid
flowchart TD
    T["官方纯 train 任务 t"] --> PLAN["Step 1-2: 先规划所需技能 + 全局超图关联查表<br/>(L0精确优先 -> E_abst逐级上溯 L1->L2)"]
    PLAN --> EXEC["单次 pass@1 执行 (逐段核验显式 S_mid)"]
    EXEC -->|"失败"| M2["M2 显式 S_mid 接口核验 + 四角色分工归因<br/>(保留 V5 Type A/B 分流 + 客观事实表 + Verifier)"]
    M2 -->|"修复失败"| HQ["入 pending_hard_queue (不污染主库)"]
    M2 -->|"1~2次修通 + 蒸馏通用 pitfall"| STAGE["事务暂存 temp_lib:<br/>① 封装新建原子子函数 L0 (显式签名 I->O)<br/>② 自动归纳类 PyTorch 流程组合技能 composite_workflow L0"]
    EXEC -->|"成功"| STAGE
    STAGE --> G12["门禁一(去M2独立pass@1+Diff自救) +<br/>门禁二(全局路由指纹+E_comp反向依赖影响域100%全量回放)"]
    G12 -->|"未过"| ROLL["原子回滚保 0% 遗忘"]
    G12 -->|"100%通过提交"| DUAL["【双轨可规划主动泛化】<br/>对新 L0 原子子函数 & 新 L0 流程组合技能 & PLANNABLE_VAR_GAP:<br/>1. 选 1 个具体变量维度 v 规划目标范围 Ω_target (L0->L1, 再放开下一变量 L1->L2)<br/>2. BoundaryExplorer 定向采官方 train 正探针(P+=2~3) + 负探针(P-<=2免执行)<br/>3. 实测验证 + M2 校准 case_guards/pitfalls + 门禁二 100% 全量回放<br/>4. 建立 E_abst(var=v) 边，完整保留原 L0 优先公理！"]
```

核心突破说明：
1. **轨道 ①（抽象层级可规划泛化）**：不再等待偶发两题撞车！一旦某原子子函数或流程组合技能 `L0` 通过门禁一+门禁二提交，即读取其 `scope.variables` 中尚未泛化的具体变量维度（先放开 1 个主对象变量 $\to$ `L1`；下轮放开第 2 个目标/工具变量 $\to$ `L2`），显式规划目标范围 $\Omega_{\text{target}}$，交由双轨 `BoundaryExplorer` 从官方纯 `train` 探索池（零 `family` 字段、仅凭公开 `reset()` 文本多视图粗召）主动采样正边界探针实测 + 负边界近邻免执行防误绑检验，通过全量历史回放门禁二后晋升并挂接显式变量抽象边 $E_{\text{abst}}$，原 `L0` 完好保留。
2. **轨道 ②（类 PyTorch 流程层级组合泛化）**：每次由 $\ge 2$ 个原子子函数成功完成的任务，自动归纳出带显式形参 `params`、`call_graph`（`callee_skill_id + arg_bindings + expected_s_mid`）的 `composite_workflow`；紧接着该 `composite_workflow` **自身也进入轨道 ① 按变量维度主动规划泛化为 `L1/L2` 通用流程函数**！因此仅需极少种子题（每类结构 1 题），即可通过主动变量探索完整孵化出“通用流程骨架 + 通用原子子函数”的双轨超图技能库。
3. **打通 M2 与显式 `S_mid` 接口状态（`m2_debugger.py`）**：
   - 保留 V5 已实测大获成功的四角色分工流水线（确定性 `ObjectiveFactTable` + `Agent-Classifier` 硬禁 Type B 断头切片 + 双分支 Debugger + 程序/LLM 双重 `Agent-Verifier`，此前已实测 3/4 Attempt 2 一枪修通）；
   - 新增直通接口：当失败轨迹附带显式阶段计划（`subtasks` 含每步 `I_interface / expected_s_mid`）时，M2.1 直接以阶段链的真实步号跨度与 `expected_s_mid` 作为客观宏观阶段锚点（免去盲猜分段漂移！），快速锁定首个 `expected_s_mid` 未达成的故障子阶段，定位后将经 `Agent-Verifier` 审核的通用 `pitfall` 精准写回对应的原子子函数（或组合技能）并经门禁二（含 $E_{\text{comp}}$ 反向依赖影响域）100% 回归验收！

---

## 三、施工文件清单与公平性守则

| 模块 | 拟改文件 | 核心改动（100% 领域无关，零环境词） |
| :--- | :--- | :--- |
| **V6-01 超图双轨数据模型** | `unified_core/hypergraph_lib.py`<br>`unified_core/scope_comparator.py` | 统一 `atomic_subskill` / `composite_workflow` 显式签名（`params`, `I/O/S_mid`, `core_operator`, `variables`, `call_graph`）；实现 `instantiate_workflow()` 类 PyTorch 实参展开与 $E_{\text{comp}}$ 反向依赖索引；`ScopeComparator` 强化 `core_operator` 互斥校验 |
| **V6-02 全局关联约束路由** | `unified_core/m3_m4_router.py`<br>`unified_core/prompts_core.py` | 实现“整流程 `composite_workflow` 优先查表（`L0` 精确 $\to$ `L1/L2` 包含）$\to$ 所需子技能接口蓝图 + 三分类关联约束（`CALL_DIRECT` / `PLANNABLE_VAR_GAP` / `NEW_ATOMIC_GAP`）”；严守低层 `L0` 精确优先保留公理 |
| **V6-03 双轨可规划演化器** | `unified_core/m1_evolver.py`<br>`unified_core/m1_consolidator.py` | 实现按单个具体变量维度可规划拓展（`plan_variable_axis_generalization`）+ 双轨主动正/负对抗探索 + 流程组合技能诱导与泛化；保留 V5 门禁一/门禁二零遗忘双闭环并接入 $E_{\text{comp}}$ 反向依赖影响域 |
| **V6-04 M2 显式 `S_mid` 对接** | `unified_core/m2_debugger.py`<br>`unified_core/constrained_executor.py` | M2 直接消费计划阶段链的显式 `(I_k -> expected_s_mid)` 锚定宏观段并沿用 V5 四角色约束审校；执行期按实例化 `call_graph` 清晰呈现绑定实参与子技能契约；推理期公平对称（主指标 `pass@1` 100% 关闭 M2，`factual_guard` 严守方案 A 且保留 `wo_factual_guard` 消融） |
| **V6-05 消融与离线单测** | `unified_core/run_unified_experiment.py`<br>`unified_core/test_unified_dryrun.py` | 补注册 `wo_procedural_composition` 与 `wo_plannable_var_expansion` 消融开关（保留全部已有基线与消融）；新增 Test 15 全覆盖双轨泛化、类 PyTorch 实参调用、低层 `L0` 优先、显式 `S_mid` M2 对接与零遗忘反抢占；跑过 `grep_self_check`（0 违规）与核心文件零环境词扫描（0 hits） |

---

## 四、极小规模快验计划（严守“先小规模验证稳定达标，再扩全量”铁律）

待本方案获 `@coordinator` 拍板、落地代码并通过 `@audit-verifier` G0 只读复审签字后，**严禁直接跑全量 24 题演化或 30 题评测**，先跑轻量闭环 **`exp_unified_alfworld_v6_pilot/`**（预计总计仅 ~45–60 分钟）：

1. **极小规模纯 `train` 演化（仅 6 题种子，6 大官方 `train` 结构各 1 题，`seed=42`，其余 3,547 题纯 `train` 作不交探索池）**：
   - 验证点 ①：是否仅凭 6 道种子题 + 按变量维度主动规划探索，就自然沉淀出覆盖 **6/6** 结构的**原子子函数 `L1/L2` + 类 PyTorch 流程组合技能 `L1/L2` 双轨技能库**，且全部底层 `L0` 完好保留；
   - 验证点 ②：出厂全量并集回放（`verified_passed_history ∪ union(replay_set)`）通过率 **`100.00%`（`forgetting_rate == 0.00%`）**；
   - 验证点 ③：日志确认 `core_operator` 跨算子错绑次数 **`= 0`**，`type_b_sliced_count == 0`。
2. **固定 12 题 `dev_tune` 快测（从 `splits_manifest_v2.dev_tune_ids` 6 类均衡取 12 题，3 并发，全员同步 `WM=True, seed=101`）**：
   - 对比 `ours_full`、`wo_factual_guard`、`react`、`reflexion` 4 臂；
   - **晋级全量硬门槛**：
     1. 技能激活率 `100%`（且真实出现类 PyTorch 流程组合调用 + 低层 `L0` 优先 / 高层 `L1/L2` 包含路由日志）；
     2. 唯一主指标 **`ours_full` 单次 `pass@1 >= 91.67%`（11/12，冲刺 12/12 = 100%）** 且 `ours_full >= wo_factual_guard`，大幅超越 `react` 与 `reflexion`；
     3. 偶发 `pass@1` 失败题由 M2 四角色 1–2 次 rollout 100% 修复（`pass@3 = 100%`）。
3. **稳住后再扩全量**：12 题快验全部达标后，经协调者确认再无缝扩至 **全量 `train` 演化 $\to$ 30 题 `dev_tune`（冲刺 `pass@1 >= 95%`）$\to$ 30 题留一 `dev_loo` $\to$ S4 冻结 $\to$ 140 题 `clean_test` 3 种子终考**！
