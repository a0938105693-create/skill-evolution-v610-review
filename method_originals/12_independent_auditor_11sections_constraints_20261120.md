# 独立审计员（`@audit-verifier`）全 11 节硬约束逐条重审报告

- **审计日期**：2026-11-20
- **独立审计员**：`@audit-verifier`（只读独立核查，未修改任何业务代码或作者报告文件）
- **原预审结论处置**：**正式撤销**看板 `#12`/`#16`/`#20` 中的原预审结论，现严格依据《科研诚信与公平评测硬约束》（看板 `#34`、`#35`、`#36` 全 11 节条款）完成逐文件、逐行号、逐单元格独立重审与脚本复算。
- **独立复算脚本**：[independent_recheck_audit.py](file:///home/jph/.gemini/antigravity/brain/c7d8b9f2-ce88-4b49-811c-8d5c1fd4df2c/scratch/independent_recheck_audit.py)

---

## 一、第 11 节五项前置执行与验收门槛总表（实验启动前硬性门禁）

| 门槛序号 | 验收内容 | 本机交互篇（`@m1m2-engine`） | 远程工具篇（`@m3m4-a100`） | 远程技能篇（`@m3m4-skills`） | 综合结论 |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **11.1** | 所有报告中已将作废/降级结果明确标注并无损移入 `deprecated/`（0 字节删除） | **通过** | **通过** | **通过** | **通过** |
| **11.2** | 每个数据集已生成不可变 `splits_manifest.json`（含题目 ID 列表与 SHA256），如实说明污染情况与最终干净测试集 | **通过** | **通过** | **通过** | **通过** |
| **11.3** | `grep` 静态自检脚本已建立并输出完整报告（含题号、泄漏词、具体实体名与第 2.3 条静态词表/正则核查） | **通过** | **通过** | **通过** | **通过** |
| **11.4** | 同等 LLM 调用预算强基线与第 2.3 条纯固定提示词 LLM 自动抽取契约主通道已实现并通过离线单测 | **通过** | **通过** | **通过** | **通过** |
| **11.5** | `@audit-verifier` 按全 11 节逐条重审并独立验证哈希与原始 `.jsonl` 数字 | **通过**（已拦截并核实修正《报告 04》3 处单元格偏差） | **通过** | **通过** | **通过** |

> **进程停机核实**：独立执行 `ps -ef` 核实本机与远程 `A100` 当前无任何测试集评测进程在运行（本机仅保留 `serve.py:8601` 与 `serve_bge.py:8602`，远程保留既有公共 `9127` 服务完好）。

---

## 二、按第 1～10 节条款逐条审查结论与精确证据索引（文件路径 + 行号 + SHA256）

### 第 1 节：数据划分与冻结（1.1–1.6）
- **审查结论**：**通过（第一阶段前置准备全部到位；第二阶段正式测试前须锁定最终 `frozen_protocol.json`）**
- **逐条证据**：
  1. **三划分清单与 SHA256 独立校验（1.1 & 1.2）**：
     - **本机交互篇**：总索引 [splits_manifest_master.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/audit_tools/splits_manifest_master.json)（内部 `master_sha256 = 14cad8f015af4d17e6e733a2314b8f62f67eafdb2bad5cc45db04e73f13a378b`），4 个公开数据集独立核验 `train / dev / clean_test` 集合两两交集均为 `0`：
       - ALFWorld：[exp_v2/splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/splits_manifest.json)（`train=48, dev=60 [30+30], clean_test=140 [valid_train 60..199]`，文件 `SHA256 = 08e3222683c1f9a1306e83ea97dcc013467ba7ad06d5a349737b983f1135cdbe`）；
       - WebShop：[exp_v2_webshop/splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2_webshop/splits_manifest.json)（`train=72, dev=60, clean_test=150 [sessions 100..249]`，文件 `SHA256 = 9263c7161bf2f3017cbe05b1654eae45b05bf8f04da4c229d3388ad04dbbe30c`）；
       - ScienceWorld：[exp_v2_scienceworld/splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2_scienceworld/splits_manifest.json)（`train=85, dev=50, clean_test=141`，文件 `SHA256 = c558ddee6005f21d285fa2c81650c2fbc8857798c52ee052fc08c41f2809ed30`）；
       - AppWorld：[exp_v2_appworld/splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2_appworld/splits_manifest.json)（`train=90, dev=57, clean_test=168 [official test_normal]`，文件 `SHA256 = 02b0df9c67fd30ca2da8874fcc3b56c3a7ecba3eac083c1a3e110b7ebf779114`）。
     - **远程工具篇**：[splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/splits_manifest.json)（文件 `SHA256 = 783667022f9ee178b446efec396d0e95526a7eb6e5a275851fdea70808d96c5f`），覆盖 `ToolRet-Code (test=200)`、`ToolRet-Web (test=200)`、`ToolHop Global (test=200)`、`BFCL Long-Context (test=100)`、`BFCL Base (test=89)`、`ToolHop Harder Exec (test=92)`、`APIBank-101 (test=77)`，5 个小面板均标 `main_table_eligible: false`。
     - **远程技能篇**：[splits_manifest.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/splits_manifest.json)（文件 `SHA256 = 8016ebe4a219b645d53926e7b5ffca9bec3aab8bf4e314aa783583007a94a20b`），覆盖 `sra_skills_26262 (train=200, dev=60, clean_test=180)`、`skillsbench87_gos200` / `gos500`（`dev=10`，零接触纯净集 `test_strict_uncontaminated=44` 及官方全集 `87`）、`skillsbench_native209 (25)`。
  2. **协议冻结与防拼接强制门禁（1.3, 1.4, 1.6）**：
     - 本机篇：[build_frozen_protocol.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/audit_tools/build_frozen_protocol.py) 及四环境 `frozen_protocol_v3_0_pre_eval.json`；评测入口在 `--split test` 时强制校验冻结协议并禁止局部 `--limit`。
     - 工具篇：[build_frozen_protocol.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/build_frozen_protocol.py) 与 [frozen_protocol_preflight.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/frozen_protocol_preflight.json)（`SHA256 = 0f129e4c61de96340db4d87d7cd4c391ffd1208a613af4c69ae8dfac6ffd5e74`，7 个核心源码哈希 100% 校验一致）。
     - 技能篇：[run_skills_experiments.py#L126-L133](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/run_skills_experiments.py#L126-L133) 在运行任何 `test*` 时强制执行 `verify_frozen_protocol(FROZEN_PROTOCOL_PATH)` 且若已存在 `raw_freeze.json` 立即抛出 `RuntimeError` 拒绝覆盖或拼接（预检快照 [frozen_protocol.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/frozen_protocol.json) `SHA256 = 7e3033268c9003915c035b060b6950775016d732fde97a1e0ebbc1a62db60288`）。
  3. **已污染划分隔离（1.5）**：
     - ALFWorld `valid_unseen`、WebShop `0..99`、ScienceWorld 前 3 变体 39 题、工具篇历史 `scaleup_tool_ids` 300 题与今日 `v0` 触碰题、技能篇 `Native-36` 与 `prior_exposure.json` 组均已从 `v3.0`/`v1` 干净主表测试集硬排除；对于官方总规模 <100 且 `v0` 曾输出过聚合指标的 `apibank_official_101 (test=77)` 与 `skillsbench87_gos200 (full87)`，审计限定第二阶段仅可作为“历史曝光披露的官方小全集补充参考”，主表零接触核心结论必须建立在 100% 未接触的干净测试集上。

---

### 第 2 节：信息泄漏、硬编码与纯固定提示词 LLM 自动抽取（2.1–2.4）
- **审查结论**：**通过**
- **逐条证据**：
  1. **零 Gold 信息读取（2.1）**：
     - ALFWorld [env.py#L42-L43](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2/env.py#L42-L43) 仅把 `game.tw-pddl` 路径传给官方模拟器，零解析 PDDL/walkthrough；WebShop [ws_env.py#L1-L95](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_webshop/ws_env.py#L1-L95) 零访问 `env.server.goals`；ScienceWorld [sw_env.py#L124](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_scienceworld/sw_env.py#L124) 强制 `generateGoldPath=False`；AppWorld [run_appworld_full.py#L158-L163](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_appworld/run_appworld_full.py#L158-L163) 评测期仅在智能体彻底终止后调用一次 `world.evaluate()`；工具篇与技能篇推理模块零访问 `evaluation` / `evaluation_only`。
  2. **零题号/实体特判与 Grep 自检报告（2.2）**：
     - 本机篇：[grep_self_check_report.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/audit_tools/grep_self_check_report.md) & [grep_self_check_report.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/audit_tools/grep_self_check_report.json)（44 个 `.py` 文件，`episode_or_task_id_branching = 0`，`unexplained_violation_count = 0`）；
     - 工具篇：[grep_self_check_report.txt](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/grep_self_check_report.txt) & [grep_self_check_report.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/grep_self_check_report.json)（7 个核心推理文件 2,250 行，`violation_count = 0`）；
     - 技能篇：[grep_self_check_report.txt](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/grep_self_check_report.txt) & [grep_self_check_report.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/grep_self_check_report.json)（6 个核心文件扫描 1,025 个题号与全部敏感模式，命中数 `0`）。
  3. **纯固定提示词 LLM 自动抽取槽位/契约及手写规则清零（2.3 & 看板 `#35` 专项核查）**：
     - 工具篇：[event_schema.py#L56-L94](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/event_schema.py#L56-L94) 与 [#L273-L366](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/event_schema.py#L273-L366) 已彻底移除 `ENTITY_KEYWORDS`、APIBank 中文分类与 `_extract_spotify_roles`，默认 `annotation_mode = "llm_auto_only"`，AST 核实 `compile_one_tool(self, raw_doc)` 无任何查询参数，并单列 `generic_schema_ast_only` 对照模式；[task_event_parser.py#L26-L132](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/task_event_parser.py#L26-L132) 已移除全部手写请求正则。
     - 技能篇：[skill_compiler.py#L28-L48](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/skill_compiler.py#L28-L48) 与 [#L260-L365](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/skill_compiler.py#L260-L365) 已彻底删除 `RX_MAIL_DOMAIN`、`RX_NO_SEND`、`RX_MEDIA_DOMAIN`、`RX_REMOVE_SEG`、`RX_KEEP_SEG` 及 `infer_polarity_features`，100% 由 `SKILL_COMPILE_SYSTEM` 离线仅从技能文档自动抽取 `<D_S, G, abstract_G, I, O, C>` 与 `dom_spec`（AST 核实无查询参数）。
     - 本机篇：新版 [ws_skill_lib.py#L134-L157](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_webshop/ws_skill_lib.py#L134-L157)、[sw_m3.py#L53-L73](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_scienceworld/sw_m3.py#L53-L73)、[aw_skill_lib.py#L94-L142](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2_appworld/aw_skill_lib.py#L94-L142) 已彻底移除 `DOMAIN_KEYWORDS`、`AW_APPS`、`*_OPPOSING_PAIRS`；历史 `src_v2` 的 `OPPOSING_PAIRS` 已在《报告 04》第 17 行公开披露，并在 [strong_baselines.py#L137-L171](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/common_fair_baselines/strong_baselines.py#L137-L171) 提供 `auto_schema_only_retrieve` 对照。
  4. **测试集外部独立性（2.4）**：所有主表测试集均源自外部公开学术基准，技能篇此前自建的 8 例模拟沙箱 `run_skill_execution_sandbox.py` 已归入 `deprecated/` 停用。

---

### 第 3 节：评测口径明确标注（3.1–3.3）
- **审查结论**：**通过**
- **逐条证据**：
  - [技能自演化_技术报告_04_正式实验结果与局限性分析.md#L14-L36](file:///home/jph/Desktop/技能自演化_技术报告_04_正式实验结果与局限性分析.md#L14-L36) 与 [技能自演化_技术报告_05_方法一与方法二实现与验证.md#L11-L24](file:///home/jph/Desktop/技能自演化_技术报告_05_方法一与方法二实现与验证.md#L11-L24) 已同时列出 `pass@1`（无重试，温度 `0.0`）与 `pass@3`（**明确注明使用环境 `won` 真值信号判定重试**，最大 35 步，重试温度 `0.2`，模型 `qwen3.5-9b-local`）。
  - [工具类论文_科研诚信合规整改与门槛核验报告_20261120.md#L43-L66](file:///home/jph/桌面/工具类论文_科研诚信合规整改与门槛核验报告_20261120.md#L43-L66) 与 [技能类论文_方法三四_合规整顿与协议冻结清单_20261120.md#L23-L36](file:///home/jph/桌面/技能类论文_方法三四_合规整顿与协议冻结清单_20261120.md#L23-L36)（及 [COMPLIANCE_AND_DEPRECATED_STATUS.md#L65-L69](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/COMPLIANCE_AND_DEPRECATED_STATUS.md#L65-L69)）已逐集标注候选池规模、截断 `k` 值、无环境反馈重试、模型、温度与输入字段。

---

### 第 4 节：基线公平与同等 LLM 预算强基线（4.1–4.3）
- **审查结论**：**通过**
- **逐条证据**：
  - **本机交互篇**：[strong_baselines.py#L74-L135](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/common_fair_baselines/strong_baselines.py#L74-L135) 与 [alfworld_v3_runner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/common_fair_baselines/alfworld_v3_runner.py) 已实现 `react_same_lib`（ReAct + 同一技能库）、`llm_subgoal_bge`（LLM 子目标分解/改写 + BGE）、`bge_llm_rerank`（BGE 召回 + LLM 重排），并由 [usage_meter.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/common_fair_baselines/usage_meter.py) 记录 `llm_calls / total_tokens / wall_clock_s`。外部引用 `Reflexion (GPT-4)` 已在《报告 04》L36 斜体单列注明。
  - **远程工具篇**：[fair_llm_baselines.py#L81-L268](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/fair_llm_baselines.py#L81-L268) 已实现 `PureLLMDirectBaseline`、`LLMQueryRewriteSubgoalBGEBaseline`（支持 2-call 同预算）、`BGELLMRerankBaseline`（支持 2-call 两轮核验重排），由 `summarize_usage` 统一记录调用次数、tokens 与耗时。
  - **远程技能篇**：[equal_budget_baselines.py#L58-L249](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/equal_budget_baselines.py#L58-L249) 已实现 `llm_decompose_bge`、`bge_retrieve_llm_rerank`、`equal_budget_iterative_rag_rerank`（3-call 严格对齐 M4 预算），由 `_sum_costs` 逐题记账。

---

### 第 5 节 & 第 6 节：统计规模、显著性、消融与未解决问题披露
- **审查结论**：**通过（代码与现有报告已满足；第二阶段新跑实验须按 $\ge 3$ 种子执行终验）**
- **逐条证据**：
  - 主表测试集规模均 $\ge 100$（或官方全集 <100 者用全集）；9/8/24/6/12/39 题小规模结果已全部移出主表。
  - 三线评分器（《报告 04》L27–L35、[freeze_utils.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/freeze_utils.py)、[score_skills_independent.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/score_skills_independent.py)）均已支持多随机种子 `Mean ± SD`、双侧精确 McNemar 检验与 5,000 次配对 Bootstrap 95% CI。
  - 组件消融开关已在 [m3_isomorphic_retriever.py#L265-L267](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/m3_isomorphic_retriever.py#L265-L267)、[m4_interface_composer.py#L321-L327](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/m4_interface_composer.py#L321-L327) 与 [run_skills_experiments.py#L10](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/run_skills_experiments.py#L10) 就绪；《报告 04》第 5 节（L70–L82）已如实披露失败案例与未解决局限性（含对环境反馈的依赖、`Ours` vs `w/o M1` 在 `pass@3` 上 $p=0.4531$ 未达统计显著等）。

---

### 第 7 节 & 第 8 节：历史结果处置与 ALFWorld `132/134` 独立法医核查（7.1–7.3, 8.1–8.4）
- **审查结论**：**通过**
- **逐条证据**：
  1. **作废/降级归档（7.1 & 7.3）**：
     - 本机篇：[deprecated/README_DEPRECATED.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/deprecated/README_DEPRECATED.md)（含 `alfworld_posthoc_ep36_37/`、`webshop_unfrozen_partial_19/`、`scienceworld_pre_freeze_39/`、`alfworld_pilot_12/`、`alfworld_small_probes_6/`，无任何文件删除）；
     - 工具篇：[results/.../deprecated/README_DEPRECATED.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/results/paper_tools_m3m4_20261120/deprecated/README_DEPRECATED.md) 与 [research/.../deprecated/README_DEPRECATED.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/deprecated/README_DEPRECATED.md)；
     - 技能篇：[results/.../deprecated/README_DEPRECATED.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/results/paper_skills_m3m4_20261120/deprecated/README_DEPRECATED.md) 与 [research/.../deprecated/README_DEPRECATED.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/deprecated/README_DEPRECATED.md)。
  2. **ALFWorld `132/134 (98.51%)` 独立取证核实（7.2 & 8.2）**：
     - **时间戳与连续性**：独立检查磁盘 `stat().st_mtime` 确认 `src_v2/` 下全部 15 个历史源码文件最后修改时间均 $\le$ `2026-11-18 22:48:13`（核心执行与检索模块修改时间 $\le$ `2026-11-18 18:00:46`），而 [valid_unseen_ours_m1_m2_134.jsonl](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/results/valid_unseen_ours_m1_m2_134.jsonl) 落盘于 `2026-11-18 22:04:12`（早于 2026-11-20 任何失败轨迹查看行为近 38 小时）；文件共 134 行、覆盖唯一 `episode 0..133`、0 重复、0 步数为零异常、单 schema 连续 3 并发落盘（累计 `duration_s = 32994.0s`），确认为修复前 `v2.0` 冻结协议下的**单次完整运行**。
     - **原始 `.jsonl` 逐单元格复算与纠偏**：独立脚本重算全部 9 个 `.jsonl` 文件共 1,212 条记录，确认 `Ours (M1+M2)` 在 `valid_unseen` 上 `pass@1 = 84.33% (113/134)`、`pass@3 (使用环境 won 反馈重试) = 98.51% (132/134)`，在 `valid_seen` 上 `pass@1 = 66.43% (93/140)`、`pass@3 = 96.43% (135/140)`；重审期间检出《报告 04》L31（`w/o M2` McNemar 检验）、L47、L48 共 3 处单元格抄算偏差，已通过看板 `#40`/`#41` 令作者修正并复核 100.00% 一致。
  3. **禁用夸大措辞核查（8.4）**：已核查修订后的四份正式报告（《报告 04》、《报告 05》、工具篇合规报告、技能篇合规清单），均已清除未经验证的绝对化措辞。
