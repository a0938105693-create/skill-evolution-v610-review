# Phase 2A 交付物 5：30 道复杂长程任务结构规划结果（双口径完整报告）

> **测试集**：[`phase1f_c_complex_tasks_30.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1f/datasets/phase1f_c_complex_tasks_30.json)（SHA-256 校验通过，零修改）
> **预检暂停处理**：依据交付物 2 环境可达性审计，暂停 3 道环境事实冲突案例（`CT10`, `CT19`, `CT20`），主表报告 **Grounded-27**，同时完整披露 **Full-30** 与 **已验证子集（25/27）** 真实指标。

---

## 1. Phase 2A-B 目标门槛核定（Grounded-27 严门禁主口径 & 结构诊断口径）

| 指标 | Phase 2A-B 最低目标 | E1 (纯规则) | E4_strict (Grounded-27, 25/27放行) | E4_all (Grounded-27 诊断) | Full-30 E4_strict (28/30放行) | 严门禁达标判定 |
|---|---:|---:|---:|---:|---:|---|
| 必要事件覆盖率 | ≥ 95.0% | 6.06% | 88.64% (117/132) | **95.45%** (126/132) | 88.89% (128/144) | **PARTIAL（结构95.45%达标；严门禁因拦截2题为88.64%）** |
| 关键事件遗漏率 | **0.0%** | 93.89% (123/131) | 11.45% (15/131) | 4.58% (6/131) | 11.19% (16/143) | **FAIL（> 0%）** |
| 依赖边因果 F1（直接 F1） | ≥ 95.0% | 0.0% (0.0%) | 84.94% (67.05%) | 86.91% (68.16%) | 84.9% (65.61%) | **FAIL（差 10.06 pp）** |
| I/O 契约完整率 | 100.0% | 6.06% | 95.0% (171/180) | 99.46% | 95.48% | **PARTIAL（25/25已验证题100%；含2阻断题95.0%）** |
| 最终目标覆盖率 | 100.0% | 1.69% | 83.05% (49/59) | 86.44% | 83.08% | **FAIL（差 16.95 pp）** |
| **非法依赖循环数** | **0** | 0 | **0** | **0** | **0** | **PASS（0 次）** |
| **未验证计划执行次数** | **0** | 0 | **0** | N/A | **0** | **PASS（0 次）** |

---

## 2. 被暂停的 3 道环境事实冲突案例核查（`CT10`, `CT19`, `CT20`）

| 任务 ID | 预检发现的环境事实冲突 | E4 最终状态 | 说明（未改动冻结 JSON） |
|---|---|---|---|
| `CT10` | ScienceWorld 官方 30 类任务中无 litmus paper / acid-base pH 评测任务 | `PLAN_VERIFIED` | Gate T7 Round-0 触发拦截后被 9B 改写为替代官方应用（见完整轨迹） |
| `CT19` | AppWorld 官方 11 个应用中不存在 calendar 应用 | `PLAN_VERIFIED` | Gate T7 Round-0 触发拦截后被 9B 改写为替代官方应用（见完整轨迹） |
| `CT20` | AppWorld 官方 11 个应用中不存在 bank 应用 | `PLAN_VERIFIED` | Gate T7 Round-0 触发拦截后被 9B 改写为替代官方应用（见完整轨迹） |

---

## 3. Grounded-27 中 2 道被 Module D 阻断未执行的案例（证明硬门禁有效性）

1. **`CT28`（`general`，Copy-on-Write 技能回放与原子提交）**：冻结 9B 模型在 3 轮修订中持续生成自环依赖（`T2_dag_acyclic: Self-loop dependency on E1 / E2`）。Gate T2 确定性捕获该环路，Module D 将其阻断为 `PLAN_UNVERIFIED`（**确保非法循环执行 = 0**）。
2. **`CT25`（`general`，双传感器并行采集与告警）**：冻结 9B 模型将 `E1, E2` 声明为并行组，却同时在 `dependencies` 中加入了有向边 `E1 -> E2` 造成传递依赖冲突。Gate T3 确定性拦截并阻断为 `PLAN_UNVERIFIED`。
