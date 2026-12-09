# Phase 2A 交付物 6：真实双环境可执行性验证（5 道 ScienceWorld + 5 道 AppWorld）

> **原始运行日志**：
> - SW：[`live_env_sw_5tasks.log`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/live_env_sw_5tasks.log) / [`live_env_sw_5tasks.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/live_env_sw_5tasks.json)
> - AW：[`live_env_aw_5tasks.log`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/live_env_aw_5tasks.log) / [`live_env_aw_5tasks.json`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase2a/logs/live_env_aw_5tasks.json)

---

## 1. 专项核验：`grow-fruit-53` 蜂巢可操作性（根治 v610 历史错误）

| 核验项 | 实时环境与确定性门禁实测结果 | 判定 |
|---|---|---|
| 实时 SW 执行 `activate bee hive` | `is_error = True`，返回：`"The bee hive is not something that can be activated."` | **VERIFIED（非法动作）** |
| 实时 SW 执行 `open bee hive` | `is_error = False`，返回：`"The bee hive is now open."`，释放蜜蜂：`True` | **VERIFIED（真实可执行）** |
| 对抗计划（含 `activate bee hive`）送入 Gate T7 | `blocked_by_gate_t7 = True`（签发 `PLAN_UNVERIFIED`） | **PASS（硬拦截生效）** |
| E4 从真实 `grow-fruit-53` 指令+观测编译出的计划 | `E1: open bee hive`（`contains_illegal_activate_hive = False`），经 1 轮反馈签发 `PLAN_VERIFIED`（11 事件 / 12 依赖边，完整覆盖 `open bee hive → pick_up banana seeds → plant → water → wait → focus_on grown banana`） | **PASS（彻底根治）** |

---

## 2. 5 道真实 ScienceWorld 任务实时编译与探针核验（`4/5 PLAN_VERIFIED`）

| 真实任务 ID | 编译状态 | 事件数 | 依赖边 | 修订轮数 | I/O 衔接 | DAG 无环 | Gate T7 | 耗时 |
|---|---|---:|---:|---:|---|---|---|---:|
| `scienceworld-grow-fruit-53` | `PLAN_VERIFIED` | 11 | 12 | 1 | True | True | True | 48.17s |
| `scienceworld-test-conductivity-of-unknown-substances-262` | `PLAN_VERIFIED` | 4 | 3 | 0 | True | True | True | 11.281s |
| `scienceworld-use-thermometer-141` | `PLAN_UNVERIFIED` | 6 | 5 | 3 | True | True | True | 57.235s |
| `scienceworld-find-animal-0` | `PLAN_VERIFIED` | 2 | 1 | 0 | True | True | True | 6.205s |
| `scienceworld-lifespan-longest-lived-then-shortest-lived-52` | `PLAN_VERIFIED` | 6 | 6 | 0 | True | True | True | 13.863s |

- **典型拦截案例（证明硬门禁价值）**：在 `scienceworld-use-thermometer-141` 上，冻结 9B 模型规划了 `locate thermometer → focus_on thermometer → locate unknown substance B → focus_on unknown substance B → move ...`，**遗漏了核心 `measure` 测温动作**！Gate T6 当场捕获该遗漏并拒绝放行（`PLAN_UNVERIFIED`，未验证执行 = 0）。

---

## 3. 5 道真实 AppWorld 任务实时编译与 API 核验（`3/5 PLAN_VERIFIED`）

| 真实任务 ID | 编译状态 | 事件数 | 依赖边 | 修订轮数 | I/O 衔接 | Gate T7 | 实时 `api_docs` 核实接口数 | 耗时 |
|---|---|---:|---:|---:|---|---|---|---|---:|
| `302c169_3` | `PLAN_UNVERIFIED` | 7 | 8 | 3 | True | True | `{'phone': 30, 'supervisor': 6}` | 69.18s |
| `60d0b5b_1` | `PLAN_VERIFIED` | 6 | 5 | 0 | True | True | `{'venmo': 54}` | 12.883s |
| `07b42fd_1` | `PLAN_VERIFIED` | 6 | 5 | 0 | True | True | `{'spotify': 91}` | 13.213s |
| `6104387_2` | `PLAN_UNVERIFIED` | 0 | 0 | 3 | True | True | `{'spotify': 91}` | 27.853s |
| `e3d6c94_3` | `PLAN_VERIFIED` | 6 | 6 | 2 | True | True | `{'spotify': 91}` | 43.332s |

- **环境落地核实**：全部 5 道任务引用的官方应用（`phone`: 30 APIs, `supervisor`: 6 APIs, `venmo`: 54 APIs, `spotify`: 91 APIs）均在实时 AppWorld 环境中得到真实接口计数验证（`all_apps_live_api_grounded = True`），且 `security_no_secret_leak = True`（5/5 零密码/JWT 泄露）。
- **未放行 2 题实证分析**：
  - `302c169_3`：9B 生成了 7 事件、8 依赖边、I/O 完整且 DAG 无环的计划，但将指令中的 `"disable the rest"` 写为 `deactivate` 而被 Gate T6 严格拦下（属于门禁同义词敏感导致的保守拒绝，未误执行）；
  - `6104387_2`：超长多表头 CSV 导出指令触发 9B JSON 输出截断/解析失败（`ev=0`），被 Module D 严格拦下为 `PLAN_UNVERIFIED`（未执行 = 0）。
