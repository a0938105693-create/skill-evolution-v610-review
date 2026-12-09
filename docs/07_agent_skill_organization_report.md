# 智能体技能（Agent Skills）组织与撰写深度研习报告

> [!IMPORTANT]
> **研习文献底座**：本报告系统精读并融合了 **Anthropic 官方指南**（《The Complete Guide to Building Skills for Claude》及《Skill Authoring Best Practices》）、**OpenAI 官方规范**（OpenAI Codex / Responses API Skills 文档、`openai/skills` 仓库及《A Practical Guide to Building Agents》）、**Agent Skills 开放标准**（https://agentskills.io）以及花叔（@alchaincyf）开源著作 **《Agent Skills 橙皮书：给 AI 装技能的完全指南》**，同时结合本机已部署的旗舰开源技能库进行工程实证拆解。

---

## 一、 核心认知重塑：什么是 Agent Skills？

### 1.1 从“一次性提示词”到“可复用的程序化知识资产”
在传统交互中，用户每次开启新对话都不得不重复解释工作流、审校标准、代码规范与格式偏好。**Agent Skills（智能体技能）** 将人类的**程序性知识（Procedural Knowledge）**、**领域隐性经验（Tacit Knowledge）**、**确定性执行脚本**与**参考资料**封装为一个标准化的文件夹（以 `SKILL.md` 为核心入口）。

正如 Anthropic 在官方指南中所定义的核心理念——**“Teach once, benefit every time”（教一次，次次受益）**。它将提示词工程从“手工作坊式的临场对话”升级为**可版本控制（Git）、可测试基准（Benchmark）、可跨平台分发的模块化软件工程资产**。

### 1.2 支撑 Skills 生效的 3 大 LLM 底层特性
《Agent Skills 橙皮书》指出，仅凭一个结构化的 Markdown 文件夹就能稳定重塑智能体行为，本质上是顺应了现代大语言模型的三大底层能力：
1. **条件触发（Conditional Triggering）**：模型能够理解用户输入的模糊意图，并与技能元数据进行语义路由匹配，自主决定何时激活何种技能。
2. **上下文学习（In-Context Learning, ICL）**：无需微调权重，只要在推理阶段动态注入高质量的步骤说明与正反示例（Few-shot），模型即可“现学现用”，模仿专家级水准。
3. **指令遵循与工具编排（Instruction Following & Tool Use）**：模型能够严格遵循多步骤分支逻辑、质量检查清单，并按需调用外部读写工具、命令行脚本与接口。

### 1.3 生态能力边界辨析：Skills vs. Rules vs. MCP vs. Subagents
初学者最容易混淆 Skills 与其他定制化机制（尤其是 MCP 与全局规则）。Anthropic 与《橙皮书》给出了业界公认的**“专业厨房与米其林菜谱”**隐喻：
* **MCP（Model Context Protocol）是“专业厨房与食材接口”**：解决**“我能连什么”**的问题（连接 GitHub、数据库、飞书、Figma 等外部工具与实时数据源）。
* **Agent Skills 是“大厨菜谱与标准操作手册（SOP）”**：解决**“我该怎么做”**的问题（规定先查什么、按什么标准过滤、分几步加工、如何验收装盘）。

| 维度 | 普通 Prompt | 项目规则（Rules / `AGENTS.md`） | MCP 服务器（MCP Servers） | 智能体技能（Agent Skills） | 子智能体（Subagents） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **核心定位** | 单次对话临时指令 | 全局/目录级常驻护栏与偏好 | 连接外部系统与数据的标准管道 | **按需激活的特定任务 SOP 与资产包** | 拥有独立上下文窗口的执行分身 |
| **加载时机** | 当前轮次手动输入 | 会话启动或进入目录时**常驻加载** | 工具Schema常驻或动态检索 | **渐进式披露**（平时仅占 ~100 tokens） | 被主智能体委派时独立启动 |
| **包含内容** | 纯文本 | 纯文本 Markdown | 可执行服务端代码（API/DB封装） | `SKILL.md` + `scripts/` + `references/` + `assets/` | 专属系统提示词 + 工具权限子集 |
| **典型场景** | “帮我把这段话改短” | “始终使用简体中文回复；禁用 `var`” | 读取 Notion 页面、查询 PostgreSQL | 撰写顶会论文、合同红线审查、安全发版流水线 | 并行检索 20 个模块、独立操控浏览器 |

---

## 二、 核心架构机理：渐进式披露与标准目录解剖

### 2.1 第一性原理：渐进式披露（Progressive Disclosure）
上下文窗口（Context Window）是智能体最昂贵且有限的公共资源。把所有手册一次性塞进系统提示词会导致严重的**上下文腐烂（Context Rot）**、注意力稀释与高昂延迟。

为此，Anthropic、OpenAI 与 `agentskills.io` 统一采用了 **Just-in-Time（按需即时加载）而非 Just-in-Case（全量预加载）** 的三层渐进式披露架构：

```mermaid
flowchart LR
    U["用户发起请求"] --> L1["Layer 1: 发现层 (Metadata)"]
    L1 -->|"语义命中 description"| L2["Layer 2: 指令层 (SKILL.md 正文)"]
    L2 -->|"执行至特定分支按需拉取"| L3["Layer 3: 资源层 (附属文件夹)"]
    
    subgraph S1["常驻内存 (~50-100 tokens/技能)"]
        L1
    end
    subgraph S2["激活时加载 (<500行 / 黄金500-2000字)"]
        L2
    end
    subgraph S3["零闲置损耗 (按需读取/执行)"]
        L3 --> R1["references/ 深层文档"]
        L3 --> R2["scripts/ 确定性脚本"]
        L3 --> R3["assets/ 模板与静态资源"]
    end
```

* **Layer 1（元数据发现层）**：会话启动时，系统**仅读取**所有已安装技能的 YAML 头（`name` 与 `description`），每个技能仅消耗约 50~100 tokens（OpenAI 指出技能索引预算通常控制在总上下文的 ~2% 以内）。
* **Layer 2（核心指令层）**：只有当用户意图命中某个技能的 `description`（或用户通过 `/skill`、`$skill-name` 显式点名）时，智能体才会调用文件读取工具将 `SKILL.md` 正文载入上下文。
* **Layer 3（外部资源层）**：`references/` 下的长篇 API 手册、`assets/` 下的模板文件不会随 `SKILL.md` 自动加载，仅在工作流执行到具体步骤时按需读取；而 `scripts/` 下的代码甚至**无需读入上下文**，智能体直接通过命令行执行并仅读取标准输出（stdout），极大节省 Token！

### 2.2 标准技能包目录解剖（跨平台兼容规范）
一个符合 `agentskills.io` 开放标准并同时兼容 Claude Code、OpenAI Codex / ChatGPT 与 Google Antigravity 的标准技能目录结构如下：

```text
my-skill-name/                # 必须使用 kebab-case（全小写字母+数字+连字符）
├── SKILL.md                  # 【必选】唯一核心入口（严格区分大小写），含 YAML 头 + 核心指令
├── scripts/                  # 【可选】确定性可执行脚本（Python / Bash / Node），用于校验、解析或批处理
├── references/               # 【可选】按需读取的深层文档（API 字典、法规条文、各云厂商分支配置）
├── assets/                   # 【可选】输出物静态资产（PPT 母版、品牌色 JSON、样板代码模板）
└── agents/                   # 【可选】平台特定扩展元数据目录
    └── openai.yaml           # OpenAI 专用扩展：配置 UI 图标品牌色、隐式触发开关及 MCP 强依赖
```

> [!WARNING]
> **目录洁癖原则（OpenAI & Anthropic 共识）**：切勿在技能包根目录堆放面向人类阅读的辅助杂物（如 `README.md`、`CHANGELOG.md`、`INSTALLATION_GUIDE.md`）。智能体激活技能时可能会误读这些文件从而污染上下文。所有给智能体的指令统一收敛于 `SKILL.md` 与 `references/`。

---

## 三、 门面与触发器工程：YAML Frontmatter 与 Description 黄金法则

在渐进式披露机制下，如果 Layer 1 没有触发，你后面写的几千字 `SKILL.md` 就**根本不存在**。因此，`SKILL.md` 顶部的 YAML Frontmatter 决定了技能的生死。

### 3.1 `agentskills.io` 标准字段完整规范

| 字段名 | 是否必填 | 格式约束与硬性限制 | 核心作用说明 |
| :--- | :--- | :--- | :--- |
| **`name`** | **必填** | 最长 64 字符；仅限小写字母 `a-z`、数字 `0-9` 和连字符 `-`；首尾不能是 `-`；禁含 `claude` / `anthropic` 等保留词 | 技能唯一标识符，**必须与父文件夹名称严格一致**。 |
| **`description`** | **必填** | 最长 1,024 字符；非空纯文本；**严禁包含任何 XML 标签（`<...>`）** | **智能体决定是否激活该技能的唯一依据**，需写明“做什么”与“何时用”。 |
| `license` | 可选 | 字符串（如 `MIT`、`Apache-2.0`） | 开源分发或企业共享时的许可证声明。 |
| `compatibility` | 可选 | 最长 500 字符 | 声明运行环境前置依赖（如所需 CLI 工具 `psql`、Python 版本、网络权限）。 |
| `metadata` | 可选 | 键值对映射（Key-Value Map） | 存放自定义扩展属性，如 `author`、`version`、`tags`。 |
| `allowed-tools` | 可选 | 空格分隔的工具列表字符串（实验性字段） | 预授权该技能在执行期间可直接调用的工具白名单。 |

*(注：在 OpenAI 生态中，还可通过 `agents/openai.yaml` 中的 `allow_implicit_invocation: false` 关闭自动触发，强制要求用户使用 `$skill-name` 手动调用高风险技能，并在 `dependencies.tools` 中声明绑定的 MCP Server。)*

### 3.2 撰写高命中率 `description` 的四大铁律

1. **采用“积极明确（Pushy）”的触发措辞，克服欠触发倾向**
   * Anthropic 实证发现，大模型天生倾向于“自己硬做”而**欠触发（Under-triggering）**外部技能。不能只写静态简介，必须明确告诉智能体：“当用户提到 X、Y、Z 场景时，**务必使用本技能**”。
2. **严格使用第三人称（Third-Person POV）**
   * OpenAI 与 Anthropic 均强调：元数据会被拼接到系统提示词索引中。严禁写 `"I can help you..."` 或 `"You can use this to..."`，人称混用会干扰模型的角色认知。统一使用动词原形或第三人称（如 `"Extracts... Use when..."` / `"负责提取……当用户要求……时调用"`）。
3. **锚定具象名词、动词与文件扩展名**
   * 包含用户自然提问时高频出现的原词、领域黑话与文件后缀（如 `.docx`、`.pptx`、`DiD 平行趋势检验`、`Git 暂存区审查`）。
4. **划定反向禁区（Negative Triggers）防止误触发**
   * 当团队拥有多个相似技能时，在结尾用一句话切分边界（如 `"Do NOT trigger for general Python debugging unrelated to database migrations."`）。

### 3.3 Description 正反案例实战对比

```yaml
# ❌ 反面教材：笼统、被动、无触发词、无边界（极易漏触发或乱触发）
---
name: contract-helper
description: 我可以帮助你处理法律工作和审查各种文档文件。
---

# ✅ 正面典范：功能清晰 + 场景动作触发词 + 文件类型 + 负向边界
---
name: vendor-contract-redline
description: >-
  依据公司法务标准兜底条款审查采购与供应商协议（NDA、MSA、SOW），自动识别赔偿责任上限、
  知识产权归属与解约陷阱并生成修订批注（Redline）。当用户上传 .docx/.pdf 合同请求“审合同”、
  “法务风控排查”、“检查协议风险”或“修改商务条款”时必须激活本技能。不适用于内部员工劳动合同或纯代码开源许可证检查。
---
```

---

## 四、 正文撰写心法：自由度校准与六大指令工程原则

当智能体成功进入 Layer 2 读取 `SKILL.md` 正文后，如何组织语言才能既不束缚模型的推理灵性，又不让它在关键步骤“偷懒跳步”？

### 4.1 核心方法论：根据任务脆弱性校准“自由度（Degrees of Freedom）”
Anthropic 与 OpenAI 在官方指南中不约而同地提出了**自由度匹配法则**——你把路修得多窄，取决于掉下悬崖的代价有多大：

| 自由度等级 | 适用任务特征 | 指令呈现形态 | 典型场景举例 |
| :--- | :--- | :--- | :--- |
| **高自由度（High Freedom）** | 多条路径均合理；高度依赖上下文语境与定性审美判断；容错率高 | 启发式原则（Heuristics）、思考维度清单、价值观导向 | 架构设计脑暴、科研选题发散、文章文风润色、代码可读性评审 |
| **中自由度（Medium Freedom）** | 存在公认的最佳工作流范式，但具体内容需随项目动态调整 | 分步伪代码、带占位符的 Markdown 输出模板、状态路由表 | 撰写标准化周报/分析报告、生成 PR 变更说明、分阶段文献综述 |
| **低自由度（Low Freedom）** | **高脆弱性（Fragile）**；一步错步步错；涉及状态变更或精确数值计算 | **捆绑 `scripts/` 可执行脚本** + 严格命令行参数 + 退出码硬门禁 | 数据库迁移、JSON/YAML Schema 强校验、Word/PDF 底层排版打包、财务对账 |

> [!TIP]
> **对抗模型“惰性”的工程铁律**：大模型在长对话后期容易跳过口头校验要求（例如无视“请务必仔细检查所有字段是否合规”）。对于关键校验环节，应将其写进 `scripts/validate.py`，并在 `SKILL.md` 中下达确定性指令：*“运行 `python3 scripts/validate.py output.json`，必须确认返回码为 `0` 后方可向用户交付结果。”*

### 4.2 `SKILL.md` 正文撰写的六大黄金原则

1. **体量控制与“前 100 行黄金区”**
   * Anthropic 规定 `SKILL.md` 正文应严格控制在 **500 行以内**（《橙皮书》总结中文生产级 Skill 黄金篇幅为 **500 ~ 2,000 字**）。模型对文件**前 100 行**注意力权重最高，务必将核心角色定位、路由表与硬性前置步骤（Step 0）置于最上方。
2. **挑战每一个 Token（假设模型已经非常聪明）**
   * 删掉所有通用常识科普（如“什么是因果推断”、“Python 代码要写注释”、“注意捕获异常”）。只写**增量信息**——即你们团队独有的业务逻辑、反直觉踩坑点（Gotchas）、特定目录约定与私有工具调用方式。
3. **解释“为什么（Why）”胜过狂敲大写的“MUST / NEVER”**
   * 《橙皮书》与 Claude 官方创作指南均强调：生硬堆砌全大写的 `ALWAYS`、`NEVER` 会导致模型机械僵化，遇到边缘情况不知变通。用简短的一句话讲清背后的工程原因（例如：*“生成图表前必须先将原始指标存为 `data/*.csv`，因为在长周期科研迭代后，撰写终稿时需要基于原始数据统一重绘多组对比图”*），模型在复杂场景下的遵循度会大幅提升。
4. **构建“计划—验证—执行（Plan-Validate-Execute）”反馈闭环**
   * 每一步不仅要规定**输入与动作**，还必须明确**可观测的验收条件（Verification Gate）**。若验证失败，明确给出回退修复路径，而非让智能体带病往下跑。
5. **提供单一默认最佳实践，而非罗列选项菜单**
   * 不要在指令里写“你可以用 `pypdf`、`pdfplumber`、`PyMuPDF` 或 `pdf2image` 来处理”。这会迫使模型浪费推理算力做选择甚至混用 API。正确写法是：**直接指定一个默认工具**（*“默认使用 `pdfplumber` 提取文本；仅当页面为纯扫描图片且提取为空时，切换至 `pdf2image` OCR 流程”*）。
6. **单层扁平引用（One-Level Deep References）**
   * 所有附属参考文档应直接由根目录 `SKILL.md` 一跳指向（如 `详见 [AWS部署规范](references/aws.md)`）。严禁出现 `SKILL.md -> a.md -> b.md -> c.md` 的多级嵌套跳转，否则智能体极易在半途停止读取而遗漏关键规则。对于超过 100 行的参考文件，应在文件开头附上 Markdown 章节目录，方便智能体按行号区间局部读取。

---

## 五、 架构模式库：三大应用类别与七大实战设计模式

### 5.1 Anthropic 官方界定的三大 Skill 核心类别
在《The Complete Guide to Building Skills for Claude》白皮书中，企业与个人构建的技能被归纳为三大支柱：
1. **文档与数字资产创建（Document & Asset Creation）**：不依赖外部联网，利用内置代码环境结合品牌规范、版式模板与自检清单，稳定产出出版级 `.docx`、`.pptx`、`.xlsx`、前端 UI 组件或学术图表。
2. **多步工作流自动化（Workflow Automation）**：将研发、科研或运营中高度重复的多阶段流程固化为标准流水线（如“需求澄清 -> 原型脚手架 -> 单元测试 -> 提交审查”）。
3. **MCP 能力增强层（MCP Enhancement）**：架设在一个或多个 MCP 服务器之上，将散装的原子 API 工具串联为业务级剧本（例如同时编排 Sentry 错误日志 MCP + GitHub PR MCP + Slack 通知 MCP 完成线上故障闭环）。

### 5.2 七大生产级设计模式（融合 Anthropic 五模式 +《橙皮书》六模式 + 本机实证）

#### 模式 1：检查清单与迭代精炼型（Checklist & Iterative Refinement）
* **核心机制**：将容易遗漏的质量标准拆解为不可跳过的逐项核对清单，强制执行“生成初稿 -> 对照清单自审/跑脚本审校 -> 修正缺陷 -> 达标输出”的闭环。
* **适用场景**：学术论文投稿前格式/引用核查、代码安全审计、公众号文章去 AI 味润色。

#### 模式 2：顺序流水线型（Sequential Pipeline）
* **核心机制**：严格定义阶段（Stage 1 -> Stage 2 -> Stage 3），前一阶段的产出必须持久化落盘为指定中间文件，并作为下一阶段的唯一合法输入。
* **适用场景**：端到端数据分析报告、自动化播客/图文批量生产。

#### 模式 3：上下文感知分支与多方案选择型（Context-Aware Branching & Options）
* **核心机制**：先判断用户当前所处状态或业务参数，动态走不同分支并按需加载对应 `references/` 文档；或在创意发散节点主动提供 2~3 套差异化方案（附优劣势与推荐项）交由人类拍板。
* **本机实证参考**：本机安装的 [autoresearch/SKILL.md](file:///home/jph/.gemini/config/plugins/ai-research-skills/skills/autoresearch/SKILL.md#L18-L29) 开篇即使用一张清晰的 4 行状态表（模糊想法 / 明确问题 / 已有方案 / 断点续跑 `research-state.yaml`）实现零废话精准分流。

#### 模式 4：多 MCP / 外部 API 协同编排型（Multi-MCP / API Integration）
* **核心机制**：明确多工具调用的先后时序、数据字段映射关系、速率限制处理以及某一下游服务不可用时的优雅降级策略（Fallback）。
* **本机实证参考**：[autoresearch/SKILL.md](file:///home/jph/.gemini/config/plugins/ai-research-skills/skills/autoresearch/SKILL.md#L99-L105) 在文献检索环节明确编排了 Exa MCP、Semantic Scholar、arXiv 与 CrossRef 四个数据源的互补优先级与降级回退策略。

#### 模式 5：大型目录路由与多智能体协作型（Catalog Router & Multi-Agent Swarm）
* **核心机制**：当领域知识庞大到包含数十乃至上千个子技能，或需要多角色并行协作时，根 `SKILL.md` 绝不承载具体业务细节，而是扮演**轻量级总调度器（Router / Orchestrator）**，通过分类速查表或本地检索脚本定位唯一子技能，或将子任务分发给专属子智能体（Subagents / Swarm）。
* **本机实证参考**：本机安装的旗舰实证科研库 [auto-empirical-research-skills/SKILL.md](file:///home/jph/.gemini/config/plugins/auto-empirical-research-skills/skills/auto-empirical-research-skills/SKILL.md#L7-L40) 管理着多达 **1,151 个子技能**！它的根 `SKILL.md` 仅用 129 行，通过“阶段分类路由 + 常用方法速查表 + `python3 scripts/find-skill.py` 排序检索脚本”，严令智能体**只加载最终命中的那 1 个子技能**，完美示范了超大规模技能库的架构艺术。

#### 模式 6：领域合规与硬护栏型（Domain Intelligence & Guardrails）
* **核心机制**：融合 OpenAI《A Practical Guide to Building Agents》的护栏思想，将行业强监管红线、隐私脱敏规则及**高风险操作人工确认阈值（Human-in-the-Loop）**硬编码进流程中（例如：涉及删除生产表、对外发送邮件或金额超过 `\$100` 的操作，必须暂停并向用户展示变更预览请求确认）。

#### 模式 7：专家心智与思维蒸馏型（Cognitive Distillation）
* **核心机制**：《Agent Skills 橙皮书》重点剖析的 2026 前沿模式。不同于机械规定步骤，该模式致力于逆向解构某位顶尖领域专家（如知名产品经理、顶刊审稿人、资深架构师）的**第一性原理、提问视角、品味偏好与反共识判断框架**，将人类“只可意会”的隐性直觉固化为可调用的“数字智囊团”。

---

## 六、 工程化闭环：如何测试、评估与持续迭代技能

Anthropic 官方工具 **`skill-creator`** 与《橙皮书》共同推动了技能开发从“凭感觉试几个例子（Vibe Testing）”走向严谨的**四步闭环工程（Create $\rightarrow$ Eval $\rightarrow$ Improve $\rightarrow$ Benchmark）**。

```mermaid
sequenceDiagram
    participant Dev as 技能创作者
    participant SC as skill-creator / 评测框架
    participant Base as Baseline (无技能裸跑)
    participant With as With-Skill (挂载技能)

    Dev->>SC: 1. Create: 明确痛点场景，起草 SKILL.md 与测试集
    SC->>Base: 2. Eval: 运行测试集（记录基准成功率与 Token）
    SC->>With: 2. Eval: 运行相同测试集（记录触发率、轨迹与产物）
    With-->>SC: 返回执行日志 (Execution Traces)
    SC->>Dev: 3. Benchmark: 输出对比报告 (准确率提升 / Token 开销比)
    Dev->>SC: 4. Improve: 审计失败轨迹，优化 Description 与薄弱指令
```

### 6.1 三大核心评测维度
1. **触发精度测试（Trigger Evals）**：
   * 准备 10~20 条测试语句，包含**直接命中词**、**口语化隐晦表达**以及**容易混淆但不应触发的近似负样本（Near-misses）**。如果漏触发，增补同义词与场景句式；如果误触发，收紧 `description` 中的反向边界。
2. **有/无技能基线对照基准（`with-skill` vs. `baseline` A/B Benchmark）**：
   * 在完全相同的测试集上，对比挂载该 Skill 与不挂载该 Skill（模型裸跑）的表现。重点核查三个指标：**任务断言通过率（Pass Rate）**、**总 Token 消耗量**、**工具调用试错轮次**。如果挂载技能后准确率没涨反而多烧了 3 倍 Token，说明技能存在严重冗余，需要大幅删减。
3. **执行轨迹显微镜复盘（Trace Auditing）**：
   * 不要只看最终输出，要看智能体的**思考过程与工具调用日志（Transcript）**：
     * 智能体是否打开了不该打开的 `references/` 文件？（说明路由条件没写清）
     * 智能体是否在某个命令上连续报错重试了 3 次？（说明缺少前置环境检查或命令参数示例，应封装进 `scripts/`）
     * 智能体是否漏掉了最后一步清理工作？（说明需要将口头提醒升级为显式的 Checklist 门禁）

---

## 七、 十大常见反模式（Anti-Patterns）避坑总表

综合 Claude、OpenAI 与《橙皮书》的工程复盘，以下是撰写智能体技能时最常踩的十个大坑及根治处方：

| 序号 | 反模式名称 | 典型错误表现 | 工程根治处方 |
| :--- | :--- | :--- | :--- |
| **1** | **巨石型万能手册** | 一个 `SKILL.md` 塞进 3,000 行，包揽从前端开发、测试到运维部署的所有事 | 遵循单一职责原则拆分技能；正文严控在 `< 500 行`，深层细节剥离至 `references/` |
| **2** | **温吞水式 `description`** | 写成 `Helps process data files` 或使用第一人称 `I can analyze...` | 第三人称撰写，明确“核心能力 + 具象触发场景/文件后缀 + 负向排除边界” |
| **3** | **向大模型科普常识** | 花几百字解释什么是 RESTful API、为什么要写干净的代码 | 默认模型具备专家级通识，**只写模型不知道的项目私有约定与踩坑经验** |
| **4** | **过度微观管控（Railroading）** | 在需要创造性推理的任务中死板规定每句话怎么写，剥夺模型灵性 | 区分自由度：创意/分析类任务给高自由度启发式框架，脆弱操作才给低自由度脚本 |
| **5** | **把确定性计算留给概率生成** | 让大模型用肉眼去数 JSON 层级、核对几百行 CSV 求和或校验格式合规 | 将精确解析、计算与格式强校验封装为 `scripts/*.py`，让模型跑脚本看退出码 |
| **6** | **深层套娃式文档引用** | `SKILL.md` 引用 `guide.md`，`guide.md` 又让模型去看 `detail/v2.md` | 保持引用图绝对扁平（最多 1 层深度），所有附属文件直接由 `SKILL.md` 路由指向 |
| **7** | **为单一偶发 Bug 盲目打补丁过拟合** | 某次测试遇到极端特例，就把针对该特例的死规则硬塞进主流程 | 提炼底层共性机理（解释 Why），避免特例规则破坏常规场景的泛化性 |
| **8** | **硬编码机器路径与平台斜杠** | 写入 `/Users/zhangsan/...` 或使用 Windows 反斜杠 `scripts\run.py` | 始终使用相对于技能根目录的 POSIX 正斜杠路径（如 `scripts/run.py`） |
| **9** | **埋入易过期的绝对时间判断** | 写死“2025年8月之前用旧接口，之后用新接口” | 直接将现行标准设为默认主流程，旧版兼容逻辑收折进专门的“历史遗留（Legacy）”小节 |
| **10** | **无状态长任务裸跑** | 多步复杂工作流全靠上下文记忆硬撑，一旦中断或跨会话即前功尽弃 | 借鉴 `autoresearch` 模式，强制智能体将阶段状态写入本地结构化文件（如 `state.yaml`） |

---

## 八、 开箱即用：生产级 `SKILL.md` 标准创作模板与自检清单

### 8.1 融合业界最佳实践的 `SKILL.md` 万能模板

你可以直接复制以下骨架作为新建任何生产级技能的起点（使用时请删除圆括号内的注释说明）：

```markdown
---
name: your-skill-name
description: >-
  [用第三人称一句话概括核心产出与价值]。支持处理 [具体对象/格式，如 .xlsx、Git PR、LaTeX 初稿]。
  当用户请求“[高频触发词1]”、“[高频触发词2]”或处于 [具体业务场景] 时必须激活本技能。
  不适用于 [明确排除的易混淆场景]。
license: MIT
compatibility: 需要 Python 3.10+ 环境（可选说明外部 CLI 或 MCP 依赖）
metadata:
  author: your-name
  version: "1.0.0"
---

# [技能标题]

[用 2~3 句话精准定义智能体激活本技能后的角色定位、核心交付标准以及整体运行模式（如：全自动执行 vs. 关键节点需人工确认）。]

## 场景路由（快速分流）

根据用户当前输入状态选择切入点，切勿一次性读取所有参考文档：

| 用户输入状态 | 执行路径 | 按需加载资源 |
| :--- | :--- | :--- |
| [状态 A：例如提供原始数据请求全流程处理] | 从 Step 1 完整执行 | 暂不加载，到具体步骤再读 |
| [状态 B：例如已有初稿仅需合规审查] | 直接跳至 Step 3 | 读取 [审查细则](references/audit-rules.md) |

## 标准执行工作流（Workflow）

### Step 1：前置检查与输入核验
1. 检查工作区是否包含必需输入项：`[必填参数/文件]`。若缺失关键业务意图，一次性向用户合并追问（最多不超过 3 个问题）。
2. 运行环境与格式预检脚本：
   ```bash
   python3 scripts/precheck.py <input_path>
   ```
   - **验收门禁**：确认脚本输出 `OK`（退出码 `0`）后再进入下一步；若报错，依据报错提示先行修复输入格式。

### Step 2：核心处理逻辑
1. 按照以下核心准则生成/转换内容（[简要说明背后的原因 Why，帮助模型把握尺度]）：
   - **准则一**：...
   - **准则二**：...
2. 如遇 `[特定复杂子场景 X]`，请读取 [子场景 X 专项规范](references/scenario-x.md) 后再处理；常规情况切勿读取该文件以节省上下文。

### Step 3：质量门禁与交付验证（Checklist）
在向用户输出最终结果前，逐条核对以下清单（未全部通过前严禁结束任务）：
- [ ] **完整性**：所有约定章节/字段均已生成，无省略号（`...`）占位符。
- [ ] **确定性校验**：运行 `python3 scripts/validate_output.py <output_path>` 通过零错误校验。
- [ ] **安全性**：未直接覆盖用户原始输入文件（新产物统一按 `<原文件名>_processed.<ext>` 命名保存）。

## 边界约束与常见陷阱（Gotchas）

- **[高频踩坑点 1]**：[说明具体陷阱及正确做法，例如：某接口返回分页上限为 100 条，必须循环拉取直至 `next_cursor` 为空]。
- **[人工确认红线]**：[例如：执行外部推送或批量删除前，必须先打印变更摘要并等待用户明确回复确认]。

## 输入输出正反示例（Examples）

**输入请求**：`"[真实用户典型提问]"`
- ❌ **错误做法**：[简述常见的平庸/违规输出形态]
- ✅ **期望产出**：
  ```text
  [紧凑展示符合高水准规范的目标输出结构片段]
  ```
```

### 8.2 技能发布前的 10 项终审清单（Pre-Flight Checklist）
1. **目录与命名**：文件夹名称与 YAML `name` 是否完全一致且符合 `kebab-case`（全小写+连字符，<=64 字符）？
2. **YAML 安全性**：`description` 是否在 1,024 字符以内、不包含任何 `<XML>` 标签、且采用第三人称撰写？
3. **触发区分度**：拿 5 个正例提问和 5 个近似负例提问测试，是否能精准“该触发时必触发，不该触发时绝不乱入”？
4. **正文精炼度**：`SKILL.md` 正文是否严格小于 500 行？是否删光了大模型本就懂的常识废话？
5. **渐进式拆解**：超过 100 行的字典、API 规范或分支指南是否已抽离到 `references/`，且保持单层直接引用？
6. **自由度匹配**：脆弱的精确校验、数据清洗或固定排版是否已下沉为 `scripts/` 确定性脚本而非靠口头叮嘱？
7. **闭环可验证**：每个关键阶段是否都有明确的成功验收标准（Verification Gate）与错误回退指引？
8. **跨平台路径**：所有内部文件引用是否均使用相对正斜杠路径（`references/xxx.md`），无任何机器绝对路径残留？
9. **目录无杂物**：是否已清理掉技能目录内多余的人类说明文件（如 `README.md`、`TODO.md`）？
10. **基线真增益**：对比无技能裸跑（Baseline），该技能是否显著提升了任务一次通过率且未造成无谓的 Token 暴涨？

---

## 九、 延伸精读权威资源索引

1. **Agent Skills 开放标准规范官网**：https://agentskills.io （查阅最新标准字段定义、校验工具与跨平台兼容说明）
2. **Anthropic 官方指南与仓库**：
   * 官方技能仓库与 `skill-creator` 源码：https://github.com/anthropics/skills
   * Claude 官方文档《Skill Authoring Best Practices》：https://docs.anthropic.com/en/docs/agents-and-tools/agent-skills/best-practices
   * Anthropic 官方白皮书：《The Complete Guide to Building Skills for Claude》
3. **OpenAI 官方指南与仓库**：
   * OpenAI 官方技能目录仓库（含 Codex 系统技能范本）：https://github.com/openai/skills
   * OpenAI 智能体架构白皮书：《A Practical Guide to Building Agents》
4. **中文社区经典开源专著**：
   * 花叔（@alchaincyf）《Agent Skills 橙皮书：给 AI 装技能的完全指南》：https://github.com/alchaincyf/agent-skills-orange-book
5. **本机现成可随时观摩的生产级范本**：
   * 双环自治科研编排技能：[autoresearch/SKILL.md](file:///home/jph/.gemini/config/plugins/ai-research-skills/skills/autoresearch/SKILL.md)
   * 千级子技能目录路由器：[auto-empirical-research-skills/SKILL.md](file:///home/jph/.gemini/config/plugins/auto-empirical-research-skills/skills/auto-empirical-research-skills/SKILL.md)
   * 本机平台定制化开发规范：[skills.md](file:///home/jph/.gemini/antigravity/builtin/skills/agy-customizations/docs/skills.md)
