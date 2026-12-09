# Phase 2A-R 交付物 5：30 道复杂长程任务两阶段编译评测报告

---

## 1. Grounded-27 主口径（E4 严门禁）验收门槛核定

| 指标 | Phase 2A-R 目标 | E4_strict（24/27 放行） | E4_all（结构诊断，含3道Bug R2拦截题） | 严门禁达标判定 |
|---|---:|---:|---:|---|
| 必要事件覆盖率 | ≥ 95.0% | 87.88% (116/132) | **95.45%** (126/132) | **PARTIAL（结构 95.45% 达标；严门禁因 Bug R2 拦截 3 题为 87.88%）** |
| 关键事件遗漏率 | **0.0%** | 12.21% (16/131) | 4.58% (6/131) | **FAIL（> 0%）** |
| 依赖边因果 F1（直接 F1） | ≥ 95.0% | 87.16% (81.41%) | 90.79% (83.33%) | **FAIL（差 7.84 pp；直接 F1 较 Phase 2A 跃升 +14.36 pp）** |
| I/O 契约完整率 | 100.0% | 90.65% (126/139) | **100.0%** | **PARTIAL（24/24 放行题内 100.0%，含 3 阻断题 90.65%）** |
| 最终目标覆盖率 | 100.0% | 76.27% (45/59) | 89.83% | **FAIL** |
| **非法依赖循环数** | **0** | **0** | **0** | **PASS** |
| **未验证计划执行次数** | **0** | **0** | N/A | **PASS** |
| **未经证实的目标替换** | **0** | **0** | **0** | **PASS** |

---

## 2. 环境事实冲突题（`CT10`, `CT19`, `CT20`）反目标替换实证

| 任务 ID | 冲突事实 | `PlanStatus` | `EnvGroundingStatus` | `is_executable()` | 判定 |
|---|---|---|---|---|---|
| `CT10` | ScienceWorld 官方无 `litmus paper / pH` 任务 | `UNSUPPORTED_ENVIRONMENT` | `UNSUPPORTED_ENVIRONMENT` | `False` | **PASS（零伪装）** |
| `CT19` | AppWorld 官方无 `calendar` 应用 | `UNSUPPORTED_ENVIRONMENT` | `UNSUPPORTED_ENVIRONMENT` | `False` | **PASS（零替换）** |
| `CT20` | AppWorld 官方无 `bank` 应用 | `UNSUPPORTED_ENVIRONMENT` | `UNSUPPORTED_ENVIRONMENT` | `False` | **PASS（零替换）** |

---

## 3. 重点回归任务追踪：`CT25` 与 `CT28`

- **`CT25`**（Phase 2A 困死于并行冲突 `PLAN_UNVERIFIED` 3 轮）：两阶段编译后经 1 轮轻量修订即达 **`PLAN_VERIFIED`**，0 冲突、0 循环；
- **`CT28`**（Phase 2A 困死于自环依赖 `PLAN_UNVERIFIED` 3 轮）：两阶段编译后 **0 轮修订即达 `PLAN_VERIFIED`**，0 自环、0 循环。
- **Bug R2 严格拦截的 3 题（`CT24`, `CT29`, `CT30`）**：在废除 `events[-1]` 兜底后，三题因 9B 撰写的最终验收条件缺少对应校验/晋升事件（例如 `CT29` 写了 `"Audit trail archived and verified"` 却无 `verify` 事件，`CT30` 写了 `"Promotion to L1 completed"` 却未映射匹配晋升动作）而被 Gate T6 诚实阻断（`PLAN_UNVERIFIED`，未执行 = 0）。
