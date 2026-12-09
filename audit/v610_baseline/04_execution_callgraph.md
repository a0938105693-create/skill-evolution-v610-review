# 04. 真实执行调用链与核心函数输入输出契约（Execution Callgraph & I/O Contracts）

> **审计基准**：commit `0c7512e6ca39291314d3326f244b5021cd3901d4`
> **覆盖率**：核心调用链覆盖率 **100%**（训练主链路、冻结测试链路、4 类基线链路）；关键函数输入输出记录率 **100%**。

---

## 1. 端到端系统调用图（Mermaid）

```mermaid
flowchart TD
    A["run_pilot10.py:main [L164-L340]"] --> B1["baselines/runners.py:run_baseline_on_task [L102-L226]"]
    A --> B2["agents/pipeline.py:run_ours_on_task [L52-L511]"]

    B1 --> B1a["run_single_native_episode [L20-L99]"]
    B1 --> B1b["llm.chat / chat_json (Reflexion / ErrorPattern)"]

    B2 --> P1["agents/planner.py:build_and_verify_task_plan [L266-L430]"]
    P1 --> P1a["_parse_subtasks [L36-L107] -> _conform_to_catalog [L241-L263]"]
    P1 --> P1b["_structural_plan_issues [L110-L211] + PLAN_VERIFIER"]
    P1 -. "⚠️ verified_chaining=False 仍直接放行" .-> E1

    B2 --> E1["agents/executor.py:execute_plan_step_by_step [L491-L746]"]
    E1 --> E1a["SkillLibrary.match_for_subtask [L54-L134]"]
    E1a --> E1b["match_granularity_for_call [schemas.py:L194] + RETRIEVAL_VERIFIER"]
    E1 --> E1c["env.guard_non_final_stage_action / env.step"]
    E1 --> E1d["verify_stage_with_anchor [L277-L352] ⚠️ 忽略 verified 字段"]
    E1 --> E1e["realign_spans_after_early_win [L355-L402]"]

    B2 -- "阶段成功" --> AD["_admit_stage [pipeline.py:L153-L208]"]
    AD --> D1["agents/distiller.py:distill_subtask_skill [L263-L365]"]
    D1 --> D1a["_parse_workflow [L39-L62] ⚠️ 静默降级/串链"]
    D1 --> D1b["_auto_parameterize_slots [L163-L205] ⚠️ 正则误伤"]
    D1 --> D1c["finalize_skill_quality -> review_skill_quality [L125-L160] ⚠️ 默认放行漏洞"]
    AD --> D2["verify_and_admit_skill_by_replay [L368-L475]"]
    D2 --> E1
    AD -. "⚠️ 直接 pop 删除 prev 旧 L0，0 历史回归" .-> LIB["SkillLibrary.skills (可变全局字典)"]

    B2 -- "阶段失败" --> M2["agents/method2.py:run_method2_diagnosis [L84-L390]"]
    M2 --> M2a["Role 4.1 M2_MACRO [L180-L207] (盲轨, 缺 I)"]
    M2 --> M2b["Role 4.2 M2_LOCALIZE [L209-L250] (仅 >12 步下钻1次)"]
    M2 --> M2c["Role 4.3 M2_REGRESS [L252-L324] (无权 replan)"]
    M2 --> M2d["Role 4.4 M2_AUDIT [L325-L365] ⚠️ 默认True/保留拒修/错位stage_txt"]
    M2 -. "k_fail < k 上游回滚" .-> RET["SkillLibrary.retract [executor.py:L212-L220]"]

    B2 -- "有新 L0 且未达上限" --> AB["agents/abstractor.py:explore_and_abstract_skill_l0_to_l1 [L65-L639]"]
    AB --> AB1["Step A ABSTRACTION_PLANNER [L120-L186] (同时放宽多维, 0负向探针)"]
    AB --> AB2["Step B SIBLING_MATCHER / same_intent 短路 [L224-L250]"]
    AB --> AB3["兄弟任务执行 + 可选 1 次 M2 [L255-L380]"]
    AB --> AB4["Step C INVARIANT_SYNTH + finalize_skill_quality [L457-L534]"]
    AB --> AB5["多任务零提示回放 + 可选 1 次 Diff 精炼 [L536-L635]"]
    AB5 --> LIB

    F["eval_frozen_pass1.py:main [L126-L237]"] --> F1["SkillLibrary.load_dict"]
    F --> P1
    F --> E1
    F --> B1a
```

---

## 2. 两条离线/在线次级调用链

### 2.1 冻结技能库泛化评测链（`eval_frozen_pass1.py`）
1. `main() [L126-L237]` 读取已冻结的 `skill_library.json` -> `SkillLibrary.load_dict()`；
2. 调用 `_select_sw_unseen_test_tasks() [L32-L79]` 或 `_select_aw_unseen_test_tasks() [L82-L123]` 构造未见测试集（`n=10`，排除训练集 `verified_task_ids`）；
3. 对每道测试题依次运行：
   - **对照臂 (`raw_9b`)**：`baselines/runners.py:run_single_native_episode(env, llm, extra_guidance="", temperature=0.0)`；
   - **我方冻结臂 (`ours_frozen_pass1`)**：`build_and_verify_task_plan(env, init_obs, llm, max_revisions=2, library=library)` -> `execute_plan_step_by_step(env, plan, llm, library, allow_early_stop_on_stage_fail=False, temperature=0.0)`（**注意**：评测链同样不校验 `plan.verified_chaining`，且检索优先命中宽泛 L1 压过精确 L0）。

### 2.2 对照基线调用链（`baselines/runners.py`）
1. `run_baseline_on_task(method, env_factory, llm, max_attempts=4, seed=42, shared_attempt1)` `[L102-L226]`；
2. Attempt 1 确定性复用 `shared_attempt1`（T=0.0），后续 Attempt 2..4 分别以 `pass_at_n`（T=0.6）、`reflexion`（T=0.15 + 最近 3 条全文反思）、`error_pattern`（T=0.15 + 最近 4 条单题内 `## Caution / ## Cause`）调用 `run_single_native_episode() [L20-L99]`；
3. **非对称漏洞**：`runners.py` 缺失 `executor.py` 的 `finish_reason == "length"` 自动扩容重试（`executor.py:L615-L619`）、12K 置顶任务板早压缩（`executor.py:L610-L613`）、连续重复动作提醒（`executor.py:L661-L674`）；且 `wall_sec` 漏加 `shared_attempt1.wall_sec`（`L220`）。

---

## 3. 全部关键函数输入输出契约与已知失配点表（100% 覆盖）

| 模块 / 函数 (`行号`) | 输入契约 | 输出契约 | 审计发现的实际断裂 / 风险点 (`VERIFIED`) |
| :--- | :--- | :--- | :--- |
| `core/schemas.py:compare_variable_slot` `[L122-L169]` | `a, b: Optional[VariableSpec]` | `"EQUAL" \| "SUBSUMES" \| "SUBSUMED_BY" \| "OVERLAP" \| "DISJOINT"` | `L143-L146` 同 `_canonical_type_group` 的 `range` 无条件 `SUBSUMES` 任意 `concrete`（Probe 1A/1B） |
| `core/schemas.py:compare_granularity` `[L172-L191]` | `a, b: GranularitySignature` | `{"relation", "slot_relations"}` | 仅比对 `env_domain`, `action_intent` 与槽位键值，无 6 大语法槽位、无排斥项 |
| `core/schemas.py:match_granularity_for_call` `[L194-L215]` | `skill_gran, subtask_gran: GranularitySignature` | `{"relation", "slot_relations"}` | `L203` 允许 `sk_keys.issubset(st_keys)` 静默丢弃子任务额外约束槽位 |
| `core/schemas.py:check_granularity_alignment` `[L551-L606]` | `skill: SkillNode` | `List[str]` (对齐缺陷列表) | `L579-L603` 漏检 `range` 槽位 `verified_values` 硬编码（Probe 5）、漏检未声明房间/常数与 `gotchas` |
| `core/schemas.py:validate_skill_infoflow` `[L609-L691]` | `skill: SkillNode` | `{"valid": bool, "errors": List, "warnings": List}` | `L623` 遗留 `procedure` 直接 `valid=True`；`L676-L689` 将无 `end_success` 与 `undeclared_read` 降级为无人读取的 `warnings`；漏检自环死循环（Probe 4） |
| `core/prompts.py:_extract_section` `[L13-L45]` | `md_text, marker, end_markers` | `str` (裁剪后的系统提示词) | `L40-L45` marker 不匹配时因 `purpose_lines` 非空静默丢弃主体角色指令与 Schema |
| `agents/planner.py:build_and_verify_task_plan` `[L266-L430]` | `env, initial_obs, llm, max_revisions, extra_constraint_note, library, seed` | `TaskPlan` (含 `subtasks, verified_chaining, verification_notes`) | 耗尽重修轮次仍返回 `verified_chaining=False`；`task_requirements` 丢弃；`missed_reuse` Schema 失配；`reuse_intent` 不传给 Verifier |
| `agents/executor.py:SkillLibrary.match_for_subtask` `[L54-L134]` | `subtask, llm, task_instruction, env_syntax, seed` | `Optional[SkillNode]` | `L91-L100` `L1 (>=355)` 永远压过精确 `L0 (<=340)`（Probe 6）；仅查前 2 候选；单布尔 LLM 门禁 |
| `agents/executor.py:verify_stage_with_anchor` `[L277-L352]` | `subtask, subtask_steps, llm, task_instruction, initial_obs, seed, anchor_from_step` | `Tuple[bool, str, str, Optional[int]]` `(ok, evidence, gap, anchor_step)` | `L303-L352` **从未读取 `res.get("verified")`**；允许报错/文档输出与前序阶段观测作证 |
| `agents/executor.py:execute_plan_step_by_step` `[L491-L746]` | `env, plan, llm, library, override_skills, repair_diag, accumulated_rules/discoveries, prefix_actions/evidence, start_stage_idx, ...` | `EpisodeTrace` (含 `steps, won, score, spans, meta`) | 非末阶段每 2 步调 1 次 Verifier；传入全量 `steps` 导致旧观测跨阶段作证；不检查 `plan.verified_chaining` |
| `agents/method2.py:run_method2_diagnosis` `[L84-L390]` | `env, plan, failed_trace, prior_traces, llm, seed, stage_idx, verifier_gap, accumulated_rules/discoveries, prior_diagnoses` | `Method2Diagnosis` | 缺零 LLM 客观事实提取器与 Type A/B/AB 硬门禁；仅 >12 步下钻 1 次；`L346` `approved` 默认 `True`；`L350` 保留被拒 `raw_repair`；`L321-L335` 回滚后 `stage_txt` 错位 |
| `agents/distiller.py:_parse_workflow` `[L39-L62]` | `raw_list: List[Any]` | `List[WorkflowNode]` | 非法 `kind` 静默改为 `"action"`；`next=None`（含 `branch`）自动串行改图（Probe 3） |
| `agents/distiller.py:_auto_parameterize_slots` `[L163-L205]` | `skill: SkillNode` (原地修改) | `None` | 无语义正则全文替换破坏复合短语与模板语法（Probe 2 & AW `${$var.spotify_app}`） |
| `agents/distiller.py:review_skill_quality` `[L125-L160]` | `skill, llm, seed, env_syntax, task_instruction, is_final` | `Tuple[bool, List[str]]` | `L153-L160` `approved=False` 且 `blocking_issues` 空/缺 `detail` 时返回 `(True, [])`；`approved=True` 时跳过 `blocking_issues` |
| `agents/distiller.py:verify_and_admit_skill_by_replay` `[L368-L475]` | `env_factory, plan, subtask, candidate_skill, winning_trace, library, llm, prefix_actions/evidence, ...` | `Tuple[bool, SkillNode, EpisodeTrace]` | 仅验证单次原题回放，不核对关键因果动作是否执行（`SW 99` 未测温直接入库），失败后仅允许 1 次 Diff 精炼 |
| `agents/abstractor.py:explore_and_abstract_skill_l0_to_l1` `[L65-L639]` | `base_l0, base_winning_trace, base_plan, base_subtask_idx, train_pool_catalog, env_factory_by_id, library, llm, ...` | `Dict[str, Any]` (`abstracted`, `l1_skill`, `probes`, `replay_results`) | 多维同时放宽；0 负向/对抗探针；无 `L1->L2`；`same_intent` 绕过语义对齐；`L420` 异常静默 `pass`；Diff 精炼缺兄弟成功轨迹 |
| `agents/pipeline.py:run_ours_on_task` `[L52-L511]` | `task_id, env_factory, env_factory_by_id, library, llm, train_pool_catalog, abstracted_intents, ...` | `Dict[str, Any]` (单题完整统计与日志) | 不拦截 `plan.verified_chaining=False`；`_admit_stage` 原地删除旧 L0 且 0 历史回归回放；失败任务 L0 直接入正式库；`is_covered_by_l1` 阻断增量完善 |
| `envs/sw_env.py:ScienceWorldEnvAdapter` `[L33-L198]` | 动作字符串 / 环境配置 | `(obs, info)` / 压缩前缀 | `L174` `is_error_observation` 漏检 3 类高频报错（Probe 8）；`syntax_guide` 含错误“容器全开”声明；无非末阶段 `focus` 保护 |
| `envs/aw_env.py:AppWorldEnvAdapter` `[L107-L337]` | Python 代码块 / 环境配置 | `(obs, info)` / 清洗代码 | `L326-L332` `guard_non_final_stage_action` 引发 `IndentationError`（Probe 7）；`extract_python_code` 放行纯自然语言；无 `compact_replay_actions` |
