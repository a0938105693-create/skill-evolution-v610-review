# Phase 1E 阶段交付报告：ScienceWorld & AppWorld 环境适配修复与 Probe 1–8 永久回归

- **修改文件**：
  - [v700_clean/envs/__init__.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/envs/__init__.py)
  - [v700_clean/envs/base.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/envs/base.py)
  - [v700_clean/envs/sw_env.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/envs/sw_env.py)
  - [v700_clean/envs/aw_env.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/envs/aw_env.py)
  - [v700_clean/tests/test_phase1e_env_adapters_and_probes.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/tests/test_phase1e_env_adapters_and_probes.py)
  - [v700_clean/tests/run_phase1_verification.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/v700_clean/tests/run_phase1_verification.py)
- **修改原因**：彻底根除 Phase 0 `EX-01`（`aw_env` 按行注释 `complete_task(` 引发 `IndentationError` [Probe 7]、放行纯自然语言进 REPL、缺 `compact_replay_actions`；`sw_env` 漏检 3 类高频报错 [Probe 8]、旧提示词错误宣称“容器全开”且缺失 `focus` 负分终止说明），并补齐 `env_domain_name` 只读属性、`is_doc_or_noop_observation` 与 `sanitize_for_memory` 凭据脱敏接口。
- **方法对应关系**：对齐 `method_originals/03_paper1_method12_pseudocode_v8_20261126.md [L1446]`（`EnvAdapter` 只读 `env_domain_name` 参数化注入）、总指令 §4.2（环境反馈准确与程序协议保护）及强制要求 6/9。
- **测试样本**：Probe 1–8 全量永久回归套件 + 真实 ScienceWorld 模拟器在线冒烟（`task-4-grow-fruit-53` 执行 `activate bee hive` 真实报错识别）+ 真实 AppWorld 模拟器在线冒烟（`302c169_3` 对 `if True: apis.supervisor.complete_task()` 执行 AST 护栏并运行通过且不提前终局）。
- **真实测试结果**：
  - `scienceworld` 环境 Probe 1–8 日志：[phase1E_sw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1/logs/phase1E_sw.log) — **8/8 PASS**（退出码 `0`）
  - `appworld` 环境 Probe 1–8 日志：[phase1E_aw.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1/logs/phase1E_aw.log) — **8/8 PASS**（退出码 `0`）
  - 真实 ScienceWorld 模拟器冒烟日志：[phase1E_sw_live_smoke.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1/logs/phase1E_sw_live_smoke.log) — **PASS**（`activate bee hive` 真实返回 `'The bee hive is not something that can be activated.'`，`is_error_observation = True`）
  - 真实 AppWorld 模拟器冒烟日志：[phase1E_aw_live_smoke.log](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/skill_evolution_review_repo/audit/v700_phase1/logs/phase1E_aw_live_smoke.log) — **PASS**（AST 护栏拦截 `if` 块内 `complete_task()`，输出 `123`，`done=False`，`is_err=False`）
- **失败案例**：首次运行中 Probe 7 的字符串断言因提示语自身包含 `complete_task()` 子串触发失败（AST 本身已正确重写且 0 语法错）；已将提示语改为中性表述并新增 `ast.walk` 断言后 **8/8 全部通过**。
- **量化评分**：Probe 1–8 永久回归 **8/8 (100.0%)**；SW/AW 双环境离线+真实模拟器冒烟 **100.0% PASS**。
- **是否具备进入 Phase 1 终验与科研负责人复核的条件**：**具备（PASS，已暂停等待审批，未提前启动 Phase 2–7）**。
