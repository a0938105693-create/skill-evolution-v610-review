# Phase 2A 交付物 1：同构冻结模型与推理配置说明

> **阶段**：v700 Phase 2A（混合式事件解析与复杂长程任务结构编译器）
> **核心原则**：严格遵守同构模型约束（§4.3）——规划、解析与反例修订全部使用与执行模型完全同构的本地冻结 9B 基座模型，**零外部教师模型调用**。

---

## 1. 同构冻结 9B 基座模型配置

| 配置项 | 实际值 | 说明 |
|---|---|---|
| **推理服务端点** | `http://127.0.0.1:8614/v1/chat/completions` | 本地 vLLM OpenAI 兼容服务（经 SSH 隧道映射至 A100 节点） |
| **模型标识 (`model`)** | `qwen3.5-9b-local` | 本地冻结 `Qwen3.5-9B-quantized.w4a16`（与 v610 执行基座同构） |
| **最大上下文长度** | `32,768` tokens | 服务端固定配置 |
| **采样温度 (`temperature`)** | `0.0` | 贪婪确定性解码，保证可复现性 |
| **随机种子 (`seed`)** | `42`（修订轮 `42 + round_idx * 31`） | 固定种子，E2/E3/E4 共享完全一致的 Round-0 候选基线 |
| **思考模式 (`enable_thinking`)** | `False` | 关闭冗长 `<think>` 链以稳定结构化 JSON 输出并控制 Token 成本 |
| **事件级输出上限 (`max_tokens`)** | `900`（修订 `950`） | 覆盖单/嵌套事件 16 字段完整 JSON |
| **任务级输出上限 (`max_tokens`)** | `4,096` | 避免复杂多事件 DAG 计划因长度截断（同时在 `extract_json_object` 禁绝截断误抽内层子字典） |
| **反例修订轮数上限 (`max_rounds`)** | `3` | 严格遵守 Phase 2A Module C 最多 3 轮有限定点修订规范 |
| **单请求超时 / JSON 格式重试** | `90s` / `retries=2` | 仅当返回无法解析为合法顶层 JSON 时触发格式重试，不引入任何外部模型 |
| **客户端实现** | [`v700_clean/core/llm_client.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/llm_client.py) | 线程安全 `Frozen9BClient`，精确计量 `calls / prompt_tokens / completion_tokens / total_tokens / wall_sec` |

---

## 2. 模块职责划分（§4.2 严格边界）

| 模块 | 文件路径 | 职责边界 |
|---|---|---|
| **Module A（候选生成器）** | [`task_planner.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_planner.py) | 同构冻结 9B 基于领域无关语言学/契约规范生成结构化候选，**无权自宣验证通过** |
| **Module B（确定性编译验证器）** | [`task_compiler.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_compiler.py), [`task_completeness_verifier.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/task_completeness_verifier.py) | 复用 Phase 1 `EventSemanticFrame` 与 `security.py`，执行事件级 7 项硬门禁（`E1–E7`）与任务级 8 项硬门禁（`T1–T8`），零静默降级 |
| **Module C（反例反馈修订环）** | [`plan_feedback.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/core/plan_feedback.py) | 将结构化 `ValidationCounterexample` 反馈给同一 9B 模型做 ≤3 轮最小定点修订，完整记录 6 要素审计轨迹与精确字段 diff |
| **Module D（执行准入门禁）** | `CompiledTaskStructure.is_executable()` | 仅 `PLAN_VERIFIED`（`passed=True` 且 `hard_errors=[]`）放行；`PLAN_UNVERIFIED` 强制拦截（未验证计划执行次数 = 0） |

---

## 3. 运行环境与基线隔离确认

- **ScienceWorld Conda 环境**：`/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/anaconda3/envs/scienceworld/bin/python`（Python 3.10）
- **AppWorld Conda 环境**：`/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/anaconda3/envs/appworld/bin/python`（Python 3.11，`APPWORLD_ROOT=/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/benchmarks/appworld`）
- **离线确定性单元测试**：[`test_phase2a_compiler_unit.py`](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/tests/test_phase2a_compiler_unit.py) 在 SW 与 AW 双环境均 `10/10 PASS`；Phase 1（1A–1E + Probe 1–8）与 Phase 1F-B（2,400/2,400 属性测试）均 `0` 回归。
- **v610 冻结保护**：`v610-baseline-frozen` (`0c7512e6ca39291314d3326f244b5021cd3901d4`) 对应的 `code/v200_clean/`、`experiments/`、`method_originals/`、`docs/` 及 Phase 1F 冻结数据集全程零修改。
