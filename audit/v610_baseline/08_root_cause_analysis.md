# 08. 系统性根因综合分析与原有假设核正报告（Root Cause Analysis）

> **核心总结**：`v610` 之所以无法体现论文一方法一、方法二的预期能力，**绝不是 Prompt 写得不够长或探索预算不够大**，而是由 **5 层级联架构断层** 叠加 **8 个程序层默认放行/静默改图硬 Bug** 共同造成的。即使继续放大重试预算（如 SW 262 跑了 26 轮 62 分钟、grow-fruit-53 跑了 32 轮 42 分钟），也会在底层表示失真与门禁失守下持续失效。

---

## 1. 因果依赖根因图（Causal Root-Cause DAG）

```mermaid
flowchart TD
    RC1["根因层 1：上游表示失真 (S1)\n缺 6 大语法槽位/排斥项；typed_same 无条件 SUBSUMES"]
    RC2["根因层 2：程序硬门禁大面积默认放行/静默改图\n未校验 plan.verified_chaining；StageVerifier 忽略 verified；\nSkillReviewer approved=False 可放行；M2 Audit 默认 True 且保留拒修；\n_parse_workflow 静默改图；infoflow 致命错误降级 warning"]
    RC3["根因层 3：方法二缺失确定性底座与递归骨架\n无零 LLM 客观事实提取器；无 Type A/B/AB 硬门禁；\n无 Depth 2..3 父子阶段树；Role 4.3 无权 replan"]
    RC4["根因层 4：方法一泛化轨道残缺\n无单维 L0->L1->L2；0 负向/边界探针；\n0% 流程层级复合技能 (M1-B)；L1 检索倒挂压过精确 L0"]
    RC5["根因层 5：零退化与候选隔离缺失\n失败任务 L0 进正式库；原地删旧 L0 且 0 历史回放"]

    RC1 --> E1["异类合流 (banana seed + animal)\n& 冻结测试 9/10 滥命中负迁移"]
    RC2 --> E2["带病计划入执行 -> 通关 100 分却 L0+=0\n死循环 S5->S5 / 硬编码技能流入正式库"]
    RC3 --> E3["15-32 轮重复踩坑耗尽预算\n& 蒙对通关伪成功 (SW 262 / SW 99)"]
    RC4 --> E4["仅 2 点验证即宣称全域覆盖\n& 跨阶段组合流程永不沉淀"]
    RC5 --> E5["历史已验证能力被无回归覆盖\n& 正式库信噪比跌至 33% (v610 10/15 带缺陷)"]

    E1 & E2 & E3 & E4 & E5 --> FINAL["结果：任务完成 / 技能正确性 / 泛化能力彻底脱钩\n(未见 pass@1 仅 30%-40%, 远低于 95% 目标)"]
```

---

## 2. 对第 3 章全部 11 项初步假设的逐项核验与修正表

| 第 3 章条目 | 原有初步假设 | Phase 0 实证结论 | 关键核正与新增发现 (`VERIFIED`) |
| :---: | :--- | :---: | :--- |
| **§3.1** | `GranularitySignature` 缺事件语义与 6 大槽位 | **完全证实** (`VERIFIED`) | 仅 3 字段 `(action_intent, env_domain, variables)`；直接导致异类技能凭字符串强行合流（`M1-01`） |
| **§3.2** | `compare_variable_slot` 同类型直接 `SUBSUMES` | **完全证实 + 放大** (`VERIFIED`) | Probe 1A/1B 证实不仅 `Object==Object`（金属涵盖蜜蜂），连 `Container` 也被 `_canonical_type_group` 归为 `"entity"` 跨类放行（`M1-02`）；且**新发现** `match_for_subtask` 令 L1 (`>=355`) 永远压过精确 L0 (`<=340`)（Probe 6） |
| **§3.3** | `_auto_parameterize_slots` 正则替换破坏语义 | **完全证实** (`VERIFIED`) | Probe 2 破坏 `"glass table"`；真实入库 AW 技能 `L0_999efa` 实锤产生非法语法 `${$var.spotify_app}`（`M1-06`） |
| **§3.4** | `_parse_workflow` 静默降级和串链 | **完全证实 + 放大** (`VERIFIED`) | Probe 3 实锤 `branch` 自动串行；**新发现** `validate_skill_infoflow` 将 `end_success` 不可达与 `undeclared_read` 降为被忽略 `warnings` 且漏检死循环，导致实库 `L0_535800` 带 **`S5 -> S5` 无限自环**入库（Probe 4） |
| **§3.5** | 方法二不是真递归细分树 | **完全证实** (`VERIFIED`) | 仅 1 次 `>12` 步区间收窄，无父子阶段 $I/O$ 树，`phase_verdicts` 被丢弃；**新发现** Role 4.3 无权触发 `plan_revision_needed` 直接锁死 `grow-fruit-53` |
| **§3.6** | 缺失零 LLM 确定性跨轮客观事实提取器 | **完全证实 + 放大** (`VERIFIED`) | 5 项核心事实表字段全部为 0；仅保留 `prior_traces[-2:]`；**新发现** `sw_env.is_error_observation` 漏检 3 类高频 SW 报错（Probe 8），连基础 `[ERROR]` 标签都不全 |
| **§3.7** | 缺 Type A/B/AB 硬门禁；Role 4.4 `approved` 默认 `True` 且保留拒修 | **完全证实 + 放大** (`VERIFIED`) | 12 条轨迹实测出现 **10 次 `audit_ok=False` 全部放行**；**新发现**上游回滚后 Role 4.4 收到错位的下游 `stage_txt`（`method2.py:L321-L335`） |
| **§3.8** | 规划器限 2–4 子任务；未强制检查 `verified_chaining` | **完全证实 + 放大** (`VERIFIED`) | **8/12 (66.7%) 轨迹带 `plan_verified=False` 执行**；**新发现** `task_requirements` 被丢弃、`missed_reuse` Schema 失配成死代码、`reuse_intent` 不传给 Verifier |
| **§3.9** | 抽象单维/多维混淆、无 L1→L2、无负向探针、无流程级泛化 | **完全证实** (`VERIFIED`) | 流程级复合技能 (`M1-B`) **0% 未实现**；`L1->L2` **0% 未实现**；负向/对抗探针 **0%**；**新发现** `check_granularity_alignment` 漏检 `range` 槽位 `verified_values` 硬编码（Probe 5） |
| **§3.10** | `_admit_stage` 替换旧 L0 存在零退化风险 | **完全证实（已线上发生！）** (`VERIFIED`) | 不止是“风险”，已在 `SW v525` 与 `SW v610 (T10)` **线上发生 2 次物理删除旧 L0 且 0 次历史回归回放**，并伪造继承 `verified_task_ids`；**新发现**失败任务 L0 直接入正式库催生畸形 L1 |
| **§3.11** | 5 大历史案例归因分析 | **部分需重大修正！** (`VERIFIED`) | **重大修正 1**：`SW 262` 第 26 轮 100 分**并非**“摸清极性接线后回放偶失”，而是**12 步全报错后第 17 步蒙对 `blue box`**！<br>**重大修正 2**：`SW 99 (T12)` 100 分且入库 L1 也**从未用温度计测温**，纯蒙对 `blue box`！<br>**重大修正 3**：`AW 60d0b5b_1 (T05)` 100 分但 `L0+=0` 的直接罪魁是放行了 `plan_verified=False` 计划，同时**新发现**明文 Venmo 密码泄露进了 `verified_discoveries`！<br>**重大修正 4**：`AW 07b42fd_1 (T06)` 产出的 3 L0 + 1 L1 **4 条全部存在严重代码/图/槽位缺陷**（自环 `S5->S5`、`${$var.spotify_app}`、假槽位、仅 `[22,23]` 验证） |

---

## 3. 本轮审计新发现的 8 个 P0 级隐患汇总（第 3 章未列出）

1. **`verify_stage_with_anchor` 彻底忽略 `verified` 字段**（`executor.py:L303-L352`）：要求 LLM 输出 `verified`，代码全程未读，且允许报错/文档输出与前序阶段观测作证。
2. **`review_skill_quality` 逻辑反转为默认放行**（`distiller.py:L153-L160`）：`approved=False` 时若 `blocking_issues` 为空或缺 `"detail"` 键即返回 PASS；`approved=True` 时忽略 `blocking_issues`。
3. **L1/L0 检索排序与方法一完全相反**（`executor.py:L91-L100`, Probe 6）：`L1 >= 355` 永远压过精确匹配 `L0 <= 340`。
4. **Role 4.4 上游回滚后收到错位下游轨迹**（`method2.py:L321-L335`）：`z` 切到上游阶段，但 `stage_txt` 仍是下游失败阶段。
5. **Role 4.3 无权触发 `plan_revision_needed`**（`method2.py:L193, L275-L324`）：仅盲轨 Role 4.1 能请求重规划，轨迹证伪物理不可达目标（`activate bee hive`）无法逃逸死锁。
6. **明文密码泄露进跨重试账本**（`pipeline.py:L122-L130`, `T05 AW 60d0b5b_1`）：supervisor Venmo 明文密码原样写入 `verified_discoveries`。
7. **`aw_env.guard_non_final_stage_action` 引发 `IndentationError` & `sw_env.is_error_observation` 漏检 3 类报错**（Probe 7 & Probe 8），且 `codex_sw_system_prompt.md:L5` 含错误“容器全开”事实污染全部下游智能体。
8. **`check_granularity_alignment` 放过 `range` 槽位 `verified_values` 硬编码**（`schemas.py:L579-L603`, Probe 5）+ **`validate_skill_infoflow` 放过无限自环**（Probe 4）。

---

## 4. 顶层机制结论

当前 v610 在 36 项二级审计指标中综合得分仅为 **12 / 72 (16.67%)**，**26 项 P0 硬门禁全部未达到 PASS**（全部 36 项中 15 项 FAIL、9 项 NOT IMPLEMENTED、12 项 PARTIAL、0 项 PASS）。这从工程与方法双维度彻底证明：**不能在 v610 上继续打补丁调 Prompt，必须按依赖关系（`S1 -> S2 -> S3 -> S4 -> S5`）在隔离分支/目录实施 v700 分阶段重构。**
