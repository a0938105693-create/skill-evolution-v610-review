# 基于事件语义边界、双层接口契约与多分支知识反哺的智能体技能自演化与组合规划方法体系

**——国家自然科学基金重点项目研究方案 / 博士学位论文核心方法体系完整典藏版**

- **文档版本**：典藏定稿版 v2.0（2026-11-23）
- **体例定位**：国家自然科学基金（NSFC）重点项目主体研究方案与博士学位论文核心方法章节统一学术文本（全标准 LaTeX 数学排版，支持无损编译为出版级 PDF）
- **科研诚信声明**：本文档严格整合项目两份核心原稿、理论深化补充、研究现状逐条实证诊断及全流程方法定稿，仅阐述完整方法论、形式化理论证明、算法机制与可独立复算的评测指标体系；凡涉及尚未冻结或尚在途的正式测试集最终成绩，一律严禁编造，统一留待 S6 独立审计复算后客观回填。

---

## 中文摘要

大语言模型驱动的自主智能体（LLM-based Autonomous Agents）在复杂软件操作、科学计算、多步具身交互与大规模工具/技能组合中展现出广阔前景。然而，当前智能体高度依赖人类专家手工编写技能规程或依赖昂贵的强化学习参数微调，在面对开放世界海量工具库、动态环境约束与长程多步任务时，面临严重的可扩展性瓶颈、协同进化漂移陷阱与泛化失效。**非训练式智能体技能自演化（Training-Free Agent Skill Self-Evolution）**通过保持底层同构基座模型参数冻结、在外部结构化知识空间中持续归纳与演进技能资产，成为最具通用性与可维护性的技术路径。

尽管前景可观，对现有非训练式自演化与组合检索范式的深度机理剖析揭示了横亘在四个核心环节上的**四大底层科学局限性**：（1）**技能生成端（L1）**：被动单轨迹总结缺乏全局关联约束与可计量粒度坐标，引发技能库重叠膨胀、粒度—内容对齐失衡、相似冗余阻塞检索与触发条件模糊拒不激活；（2）**长程探索与归因端（L2）**：局部补丁技能严重过拟合主模型，而正向技能探索面临随机采样指数级复杂度壁垒 $O(p^{-H})$ 与长程端到端反思归因失灵 $O(1/H)$；（3）**单技能/工具检索端（L3）**：表层文本语义相似度与底层任务结构同构性根本错位，导致同域反义/越权操作高分错检、跨域同构算子低分漏检、前置条件与产出契约失察，以及能力包含度与接口就绪性耦合偏置；（4）**多技能/工具组合规划端（L4）**：“先检索、后规划”范式遭遇 $O(1/\sqrt{M})$ 子目标特征稀释与 $O(K^{-M})$ 组合信噪比指数衰减，同时面临初始规划认知盲区、超大规模库上下文超限及单路径贪心断裂难题。

针对上述四大底层局限性，本文建立了一套以**新戴维森事件语义五元固定槽位**、**双层霍尔状态-数据接口契约**与**可计量受控泛化（MCG）**为统一形式化底座，由四大核心方法环环相扣构成的完整理论与工程方法体系：
1. **方法一（攻克 L1）**：提出事件语义边界驱动的**双轨泛化**渐进式超图技能自演化与零退化整理方法。依托“先规划所需技能与接口 $\to$ 查全局超图关联约束 $\to$ 复用/变量维扩展/缺口新建”机制，同步构建并列互补的两类泛化：① **抽象层级泛化**（从底层具体 $L_0$ 出发，按事件语义槽位具体变量维度自 1 维至多维**可规划、可计量地主动设定扩展范围 $\Omega$**、开展正/负对抗探索与全量回放对齐修正，演进 $L_0 \to L_1 \to L_2$，同时严格遵守**低层精确技能优先保留公理**）；② **类 PyTorch 流程层级组合泛化**（将原子任务封装为带显式输入/输出契约 `I -> O / S_mid` 的可调用子函数，自动归纳显式参数绑定的组合流程超边 `CompositeSkill(x, y) := Call A(x) -> assert S_mid -> Call B(x, y)`，且组合流程自身同样支持抽象泛化与复用）。配合“探索 + 整理”双专职智能体与**去提示独立 `pass@1` 复现门禁 + 全局路由变动精确影响域 100% 全量回放门禁 + 两步轻量正交拆分**，从知识整理机理上严格确立外部技能库的**单调非退化（0% 功能性退化）不变量**。
2. **方法二（攻克 L2）**：提出基于接口状态见证 $S_{\text{mid}}$ 的对数级递归细分与多角色分工约束失败归因方法。依托宏观阶段接口守恒公理、免环境执行递归核验与目标逆向状态回归 $\Delta O_k^{\text{missing}}$，理论上将归因复杂度由 $O(H)$ 压缩至 $O(b\log_b(H/h))$、将长程探索加速比提升至 $\Omega(p^{-(H-h)})$；在工程机制上构建**确定性客观事实表提取 $\to$ A/B 失败分流裁判（硬禁探索缺口断头切片）$\to$ 双分支逆向归因 $\to$ 程序反矛盾/反实例号硬核查与独立审核员（`Agent-Verifier`）**的四角色分工约束流水线，实现极少试错（1–2 次 rollout）精准修复与无过拟合通用注意事项沉淀。
3. **方法三（攻克 L3）**：提出基于事件语义去偏重述、正交范围包含判别与等价族扩展的精准检索方法。离线将工具/技能文档规范化为双层霍尔契约并实施语义角色类型提升去偏投影，结合规范签名去克隆、三通道各自保底防稀释并集及乘积核硬门控；核心设计**正交双轴契约判别器（OCRJ）**将功能范围包含度 $\Omega_{\text{func}}(z)\subseteq\Omega_{\text{func}}(u)$ 与接口/状态就绪缺口 $\Delta I$ 彻底解耦，并强化**产出形态 $O$ 硬反例核验门禁**；进一步提出**锚定最优解的同构等价族 Top-$K$ 扩展模块（AECE）**，在精准锚定核心解的同时实现同构多解的高纯度覆盖。
4. **方法四（攻克 L4）**：提出“先规划后检索”与免执行知识反哺的简洁多分支规划演进树方法。严格保持“规划预检 $\to$ 检索学习真实契约 $\to$ 免执行多路生长与闭合剪枝”的纯粹闭环：先按事件语义与 $S_{\text{mid}}$ 生成初始无环规划并做覆盖/副作用自检；逐节点检索带回固定输入、先决状态与产出契约作为新知识（首轮零真匹配时触发剥离表面背景词的纯算子-产出脱敏重检）；免执行并行维护 $W=2\sim 3$ 条干净备选路径，仅施加前置补桥、拆接下一跳与高阶合并三类极简图演进算子，严禁闭合前提前砍单枝；在真实绑定回填完成后，对全森林并列执行**双层霍尔状态-数据静态闭合校验（D-SCA）**与硬剪枝，闭合即早停输出最优方案。

最后，本文设计了覆盖三篇独立论文边界的严苛零作弊公平实验协议、面向 L1–L4 全部 14 个局限性子项的定量指标公式与定性判据体系、系统消融矩阵、三类对抗边界扩充测试集构造协议及多解单标/Dev-Only 天花板估计规范，为智能体技能自演化与大规模工具/技能组合规划领域提供了一套理论严密、工程可复现、跨场景领域无关的方法论基座。

**关键词**：智能体技能自演化；新戴维森事件语义学；可计量受控泛化；超图技能库；零遗忘回放门禁；层级逆向归因；正交双轴契约判别；双层霍尔静态闭合；免执行规划演进树

---

## 符号与核心术语总表

为保证全文理论推导、算法伪代码与评测指标公式的绝对一致性，统一约定核心数学符号如表 0.1 所示。

| 符号 | 形式化定义与物理含义 | 所属章节 |
| :--- | :--- | :---: |
| $\mathcal{E} = \langle \mathcal{S}, \mathcal{A}, \mathcal{O}, T_{\text{env}}, Z \rangle$ | 底层部分可观测马尔可夫决策过程（POMDP）交互环境 | 第 2 章 |
| $\mathcal{M}_\theta, \; \pi_\theta^{\text{Exec}}, \; \text{Retrieve}_\phi$ | 参数冻结的同构基座大模型、执行策略骨架与检索模块 | 第 1–2 章 |
| $\mathcal{L}^{(g)} = \mathcal{H}_{\text{lib}}^{(g)} = (V_{\text{skill}}, E_{\text{hyper}}, E_{\text{abst}}, \{\text{Dom}_v\})$ | 第 $g$ 代演化后的域分区有向多层级超图技能库 | 第 2–3 章 |
| $T = \langle D_S, I, G, C, J \rangle$ | 任务五元固定结构槽位（实体域、初态输入、目标产出、过程约束、优化准则） | 第 2 章 |
| $S_{\text{mid}}$ | 跨事件接口状态见证（Interface State / State Witness），兼具 $\text{Post}(T_k)$ 与 $\text{Pre}(T_{k+1})$ 双重契约 | 第 2, 4, 6 章 |
| $\mathcal{H}(u) = \langle I_{\text{data}}^{\text{user}}, I_{\text{data}}^{\text{up}}, S_{\text{pre}}, O_{\text{data}}, S_{\text{post}}, C_{\text{se}} \rangle$ | 工具/技能的双层霍尔状态-数据契约（显式数据流与隐式状态流严格分离） | 第 2, 5, 6 章 |
| $\vartheta_{\text{struct}}, \; \vartheta_{\text{param}}, \; \mathcal{O}_i, \; \text{Dom}_k \equiv \Omega_{\text{gran}}(s_k)$ | 结构算子变量、槽位参数变量、第 $i$ 维可选域及技能 $s_k$ 的经验证可计量适用域 | 第 2–3 章 |
| $\mathcal{H}_{\text{verified}}, \; \mathcal{A}(\Delta S)$ | 通过独立 `pass@1` 复现的已验证历史任务全集，及提交候选变更 $\Delta S$ 时的精确受影响回放全集 | 第 3 章 |
| $\Phi_k^{(d)}, \; \Delta O_k^{\text{missing}}, \; Q_{\text{conn}}(\Phi_k \to \Phi_{k+1})$ | 第 $d$ 层第 $k$ 个子阶段、逆向状态回归缺失差集及可执行断言阶段连接满足度 | 第 4 章 |
| $\Psi(z) = \langle G, I, O, C \rangle, \; P_{\text{iso}}, \; \text{Score}_{\text{iso}}(z, u)$ | 子任务与候选单元的同构契约映射、事件语义角色类型提升去偏算子及四维乘积核得分 | 第 5 章 |
| $\mathcal{Y} = \mathcal{R}_{\text{func}} \times \mathcal{B}_{\text{ready}}$ | 正交双轴契约判别空间（功能范围包含度 $\times$ 上下文数据/状态就绪度） | 第 5 章 |
| $\mathcal{F}^{(r)} = \{D_1, \dots, D_W\}, \; \text{Closed}_{\text{dual}}(D), \; J_{\text{comp}}(D)$ | 第 $r$ 轮演进维护的 $W$ 条候选规划分支森林、双层霍尔强闭合判据与组合效用函数 | 第 6 章 |

---

# 第一章 绪论：研究问题界定、科学价值与四大底层局限性机理剖析

## 1.1 研究问题定义

**智能体技能自演化（Agent Skill Self-Evolution）系统**是指：在完全剥离人类领域专家手工编写以及外部更强教师模型蒸馏的条件下，完全依托智能体自身的同构基座模型 $\mathcal{M}_\theta$，在任务执行与交互过程中，利用环境交互轨迹 $\tau$ 及客观验证反馈信号 $R(\tau)$，自主归纳、组织、验证与优化结构化技能知识，从而实现外部技能库 $\mathcal{L}^{(g)}$ 持续自我演进的系统。

在系统论视角下，该体系包含两个解耦且协同演进的组成部分：其一为**演化主体**——持久化、可审计、可组合的外部技能/工具契约知识库 $\mathcal{L}^{(g)}$；其二为**基础执行骨架**——由检索规划模块 $\text{Retrieve}_\phi$ 与参数冻结的同构执行策略 $\pi_\theta^{\text{Exec}}$ 构成的推理引擎。面对面向真实部署的未知测试任务 $x \sim \mathcal{D}_{\text{test}}$，系统通过规划拆解、精准检索与接口闭合组合，从外部知识库中激活高对齐的技能或工具序列 $S_x^{(g)}$ 指导求解，并将新获得的经验反馈回演化闭环。

## 1.2 核心科学价值与行业量化实证支撑

构建高可靠、可计量、免训练的智能体技能自演化与组合规划方法体系，具有四项不可替代的科学意义与工程价值，近年来多项前沿实证研究从四个维度量化印证了该方向的巨大潜力：

1. **价值一：彻底摆脱对人类专家的高昂依赖，消除人工构建技能库的可扩展性瓶颈。**
   在零人工手写、甚至初始技能库完全置空（From Scratch）的条件下，同构智能体可自主从零沉淀高覆盖度技能库并避免人为维护的冗余膨胀。在跨 11 个专业软件领域的 SkillsBench（84 道复杂任务）上，零人工干预自演化的 OpenSkill（EMNLP 2026）将 Claude Opus 4.6 的任务通过率从无技能基线的 $25.5\%$（$21.4/84$ 题）自主提升至 $43.6\%$（$36.6/84$ 题，$+18.1\text{ pp}$），逼平耗费高昂人工成本编写的人类专家技能库（$44.5\%$），在 Office 领域 $100\%$ 追平人类专家（$17.0\% \to 50.0\%$），在 Health 领域净跃升 $+44.8\text{ pp}$（$24.8\% \to 69.6\%$）。在具身操作 ALFWorld（134 题 Unseen）与电商决策 WebShop 上，依托单一同构 7B 模型的 SkillMaster 从 $0\%$ 初始库自建仍取得 $+8.8\%$ 与 $+9.3\%$ 净提升；Skill-V 在 ALFWorld 达到 $95.3\%$（$128/134$ 题）的同时，将技能库体积压缩至传统追加型方法（Skill1）的 $3.8\%$ 以下（消除 $96.2\%$ 冗余膨胀），WebShop 成功率反超 $+3.0\text{ pp}$ 达 $85.9\%$。
2. **价值二：突破人类专家的认知盲区与经验局限，在复杂底层或隐式约束场景超越人类极限。**
   人类专家手写技能易受主观直觉局限，难以穷举环境隐式欠规范边界（Underspecification）、底层硬件调度或高维耦合约束。在 SkillsBench（83 题 $\times 5$ 次独立容器评测 $=415$ 次运行）上，同构对比审计自演化的 SkillEvolver 将 $\text{avg@5}$ 从无技能的 $29.9\%$ 拉升至 $56.87\%$（$+26.97\text{ pp}$），直接大幅超越人类专家手写技能（$43.6\%$）达 $+13.27\text{ pp}$（净多解出 11 道人类专家技能无法攻克的任务）；在底层 GPU CUDA 算子优化基准 KernelBench 上，自演化硬件技能将平均硬件加速比由 $1.16\times$ 提升至 $1.51\times$；在能源系统高维隐式约束建模（SkillsBench Energy）上，自演化通过率达 $80.0\%$，超越人类专家（$53.3\%$）达 $+26.7\text{ pp}$。
3. **价值三：依托技能的自主归纳与多轮迭代精炼，实现跨代际性能复利跃升。**
   在 SkillsBench（83 题）上，SkillEvolver 呈现清晰的阶梯跃升：无技能 $29.9\% \to$ 第 1 轮 $48.2\%$（$+18.3\text{ pp}$）$\to$ 第 2 轮 $56.87\%$（再 $+8.67\text{ pp}$）；SkillNEO 在 86 题上仅凭轻量级同构小模型（GPT-5.4 Mini）多代非精英技能演化，即在零权重微调前提下将平均奖励由 $49.1\%$ 拉升至 $66.4\%$（$+17.3\text{ pp}$），跨代追平下一代旗舰模型原生水平；在多步推理基准 GAIA（165 题）上，5 代演化推动准确率由第 1 代的 $9.3\%$ 持续攀升至第 5 代的 $50.0\%$（$+40.7\text{ pp}$）。
4. **价值四：通过结构化技能组合发现新知识，实现未见环境与长链条任务的自主适应。**
   在 ALFWorld（134 题 Unseen）与 WebShop 上，建立先决条件依赖图的 SkillGraph 相比扁平技能库将 WebShop 成功率从 $72.7\%$ 暴涨至 $84.4\%$（$+11.7\text{ pp}$），在多步复合任务族 Cool 与 Pick2 上较 GRPO 强化学习暴涨 $+23.0\text{ pp}$ 与 $+22.8\text{ pp}$，并在 5 个域外 QA 环境零样本适应居首；在 Lifelong Agent Bench 的操作系统命令行环境（150 题）上，同构自演化的 SkillMAS 将成功率从 ReAct 的 $62.0\%$ 推进至 $76.7\%$（净多适应 22 道陌生系统运维任务）。

## 1.3 研究现状三大范式对比：为何确立“非训练式自演化”为核心路线

梳理当前智能体技能自演化研究全景，现有技术路线可归纳为三大核心范式，其机理对比与根本缺陷如表 1.1 所示。

| 研究范式 | 核心数学机制与代表工作 | 主要优势 | 底层机理缺陷与文献实证 |
| :--- | :--- | :--- | :--- |
| **范式一：基于强化学习的独立技能生成模型** | 冻结执行策略 $\pi_\theta^{\text{Exec}}$，用 RL 训练独立生成器 $\pi_\psi^{\text{Evo}}$ 产出增删改算子（Skill-R1、SkillReason、CoSkill） | 适配特定主模型风格，具备一定参数化总结迁移能力 | ① 缺乏客观可执行正确性验证易捏造虚假规则（VeriSkill 移除可执行验证后通过率暴跌 $-21.3\text{ pp}$）；② 跨模型过拟合且微调损害泛化（AutoSkill 切至 GPT-5.2 暴跌 $-13.8\text{ pp}$）；③ 需 $15\sim 25\times$ 交互与多 GPU 算力 |
| **范式二：技能生成、检索与执行的协同强化学习** | 同步更新外部技能库 $\mathcal{L}^{(g)}$ 与底层执行参数 $\theta^{(g)}$（SkillRL、SkillMaster、SkillGraph、TrackRL） | 静态同分布测试中消除表征与策略阻抗失配，峰值分数高 | ① **协同进化漂移陷阱（Co-evolution Trap）**：协同训练将 $(\theta^{(G)}, \mathcal{L}^{(G)})$ 锁定于尖锐局部峰，Hessian 曲率 $|\lambda_{\min}(\nabla_{\mathcal{L}}^2 J)|$ 随轮数陡增，导致部署期技能微改即崩塌（CODA 在 5 基准证实最差漂移暴跌 $5.0\sim 13.0\text{ pp}$，抹平 $52\%\sim 93\%$ 收益）；② **条件互信息坍缩**：$I(A_t; S_x \mid X, H_t; \theta^{(G)}) \to 0$，外部库沦为摆设（SkillMaster 关闭检索仅差 $0.7\text{ pp}$）；③ 双层非平稳博弈易发策略崩溃且无法用于闭源模型 |
| **范式三：非训练式（免训练）技能自演化** | 全程冻结模型参数 $\theta$（零梯度反传），在离散文本/代码空间执行提议与经验门控（AutoSkill、Skill-V、SkillEvolver、SkillNEO、OpenSkill） | 零权重微调开销、无参数遗忘、兼容任意开源/闭源模型、外部知识资产完全显式可读可审计 | **核心研究缺口**：现有免训练工作停留在粗糙文本总结、盲目试错反思与表层余弦检索阶段，存在深层的**四大底层科学局限性（L1–L4）**，严重制约其可靠性与复杂任务上限 |

上述机理对比清晰证明：范式一与范式二从数学本质上无法回避昂贵算力成本、跨模型过拟合与协同进化漂移陷阱；而**非训练式自演化（范式三）**既天然豁免参数漂移与遗忘、又具备完全的知识透明性与可维护性，是实现长期自主演进的必由之路。然而，欲使非训练式自演化真正突破复杂长程任务与海量开放工具/技能库的瓶颈，必须从第一性原理彻底攻克其四大底层局限性。

## 1.4 非训练式自演化的四大底层科学局限性（L1–L4）深度机理剖析

沿着智能体技能自演化系统的全生命周期——“**技能总结与入库（L1）$\to$ 长程探索与失败归因（L2）$\to$ 单子任务精准检索（L3）$\to$ 多技能/工具组合规划（L4）**”——我们对四大底层局限性进行“表象问题 $\to$ 文献与实证数据 $\to$ 数学底层机理”的三层解剖。

### 1.4.1 局限性一（L1）：技能总结粒度失控与缺乏全局关联约束

- **核心症结**：现有免训练方法依赖单条或极少量轨迹的事后孤立总结（Post-hoc Summarization），既缺乏可量化的粒度坐标系，又缺乏跨技能的全局正交关联约束。
- **四大表象问题与实证支撑**：
  1. **L1-1（重叠无法判别、添加式膨胀）**：孤立总结无法判定新旧技能属于等价、包含还是半交叉重叠（如任务 1 总结 $[A \to B]$、任务 2 总结 $[B \to C]$），只能不断追加，导致库体积膨胀逾 $25\times$（Skill-V 实证 Skill1 体积达其 $26.3\times$，冗余率 $>96.2\%$；社区生态 SkillHub/SkillRouter 目录迅速膨胀至 $3.4\sim 8.0$ 万条高度同质条目）。
  2. **L1-2（粒度—内容对齐失衡与微扰崩塌）**：设技能 $s_i$ 声明的粒度适用域为 $\Omega_{\text{gran}}(s_i) \subseteq \mathcal{X}_{\text{sub}}$，而其规程内容 $\pi_i^{\text{proc}}$ 仅由 $k = 1\sim 3$ 条被动观测点 $\Omega_{\text{obs}} = \{x_1, \dots, x_k\}$ 总结而来，真实对齐覆盖率满足：
     $$\text{Alignment}(\Omega_{\text{gran}}(s_i), \pi_i^{\text{proc}}) = \frac{\mu\big(\{x \in \Omega_{\text{gran}}(s_i) : R(\tau(x, \pi_i^{\text{proc}})) = 1\}\big)}{\mu(\Omega_{\text{gran}}(s_i))} \approx \frac{|\Omega_{\text{obs}}|}{|\Omega_{\text{gran}}(s_i)|} \ll 1 \tag{1.1}$$
     由于缺乏针对 $\Omega_{\text{gran}}(s_i)$ 的主动边界探测与全量历史回放约束，一旦测试任务落入未观测的参数边界或演化更新产生跨边界误抢占，立即爆发严重负迁移与遗忘（Causal Skill Curation 证实过滤粒度—内容错位贡献 $+10.7\%$ 单步跃升；AutoSkill 导致通过率暴跌 $-13.8\text{ pp}$；EvoSkillBank 粗粒度合并致准确率下跌 $-7.7\text{ pp}$）。
  3. **L1-3（相似冗余阻塞检索与文档背景偏差）**：大量半交叉冗余条目共享相同背景词，淹没细粒度操作差异（SkillRouter 在 8 万库上实证渐进式披露检索被严重破坏；SkillSight 在 5,400 题 SRA-Bench 证实文档侧背景偏差压低端到端表现达 $4.97\text{ pp}$）。
  4. **L1-4（触发条件欠规范致运行时拒不激活）**：因缺乏明确边界判定，技能的 `when_to_apply` 含糊不清，导致智能体“库中有技能却在运行时拒不调用”（SkillEvolver 第 2 轮专门修复未触发执行即净挽回 $+8.67\text{ pp}$）。

### 1.4.2 局限性二（L2）：复杂长程任务探索采样指数壁垒与端到端反思归因失灵

- **核心症结**：提取“避坑补丁式技能 $s^-$”虽短期讨巧却严重过拟合主模型，而提取严谨通用的“标准正向技能 $s^+$”在长程复杂任务上面临无法突破的采样与归因双重壁垒。
- **两大表象问题与数学机理证明**：
  1. **L2-1（补丁式技能过拟合与无锚定修改退化）**：补丁式技能仅迎合当前模型 $\theta$ 的局部缺陷，换模型或微扰即崩溃（Memento/AutoSkill 在 GPT-5.2 上净跌 $-9.4\sim -13.8\text{ pp}$；DRAGO 证实无锚定反思修补导致 $11.8\%$ 原本正确的规约发生负向退化）。
  2. **L2-2（长程采样指数全败与端到端归因病态欠定）**：设长程任务步长为 $H \gg 1$，单步未知探索正确率为 $p \in (0, 1)$，仅在终态返回稀疏奖励 $R(\tau) \in \{0, 1\}$。盲目全局采样撞出一条成功轨迹的期望重试次数与交互步数为：
     $$\mathbb{E}[N_{\text{rollout}}] = p^{-H}, \qquad \mathbb{E}[T_{\text{global}}] = O\big(H \cdot p^{-H}\big) \tag{1.2}$$
     当 $p = 0.8, H = 30$ 时，$p^{-30} \approx 810$ 次完整展开（逾 $24,000$ 步交互），导致 GAIA Level 3 无技能多次采样成功率为 $0.0\%$（$0/26$）、WebWalker Hard 仅为 $4.2\%$（$1/24$）。同时，面对无中间接口判据的 $H$ 步失败轨迹，从末端报错反推第 $t^* \ll H$ 步根因是一个病态欠定信用分配问题，大模型端到端自由反思准确命中率不高于 $O(1/H)$（VeriSkill 移除显式责任归因模块后通过率暴跌 $-13.0\text{ pp}$），且在探索覆盖型故障上机械二分切片还会砍断全轨观测事实，诱发跨轮次矛盾幻觉。

### 1.4.3 局限性三（L3）：表层语义相似误区、契约失察与能力—就绪耦合偏置

- **核心症结**：自然语言描述是底层任务算子结构 $z_{\text{struct}}$ 与表面领域词汇风格 $v_{\text{domain}}$ 的纠缠编码 $e_x = f_{\text{enc}}(z_{\text{struct}}, v_{\text{domain}})$。在预训练嵌入空间中，领域实体名词的梯度方差远大于逻辑操作结构的梯度方差：
  $$\|\nabla_{v_{\text{domain}}} f_{\text{enc}}\| \gg \|\nabla_{z_{\text{struct}}} f_{\text{enc}}\| \tag{1.3}$$
  导致余弦相似度 $\text{sim}(e_x, e_s)$ 被表面领域词汇主导，衍生三大经典失配与一项深层判别偏置：
  1. **L3-1a（同域反义/读写极性相反高分错检）**：两项能力共享 $85\%$ 以上领域词汇但目标极性相反（如“加热 vs 冷却”、“只读查询 vs 持久写入”），表层相似度高达 $0.88\sim 0.92$。项目前期逐源审计实证（API-Bank 40 条严格只读查询请求）：BM25 首条返回写入类工具达 $20.0\%$（$8/40$）、BGE 达 $32.5\%$（$13/40$）、Qwen3 编码器仍达 $17.5\%$（$7/40$），前 8 候选包含写工具比例高达 $67.5\%\sim 82.5\%$（如查询闹钟首选 `AddAlarm`、查询场景首选 `AddScene`）。
  2. **L3-1b（跨域底层同构低分漏检）**：底层算子、输入输出结构与守恒关系完全一致（如生物基因矩阵缺值行过滤与 Z-score 标准化 vs 金融信贷特征表预处理；或 ToolRet-Code 3,794 源码盘点中证实的 11 组纯算术同构程序结构），仅因领域专名零重合导致表层余弦跌至 $0.29\sim 0.34$ 而被彻底漏检。
  3. **L3-1c（前置条件、适用范围、产出形态与副作用失察）**：传统检索与重排忽略文档中的隐式先决条件（如 `QueryAlarm` 需 `token`）、适用域排斥边界与**核心产出形态 $O$ 契约**（如将只产出单类别标签的图像分类工具错判为满足多物体坐标检测或连续特征向量提取的精确匹配）。
  4. **深层判别耦合偏置（能力包含度 vs 接口就绪性混为一谈）**：单标度排序或单标签范围判断把“能不能做核心功能 $\Omega_{\text{func}}(z) \subseteq \Omega_{\text{func}}(u)$”与“当前缺不缺上游参数/先决状态 $\Delta I$”压在同一维顺序尺度上——惩罚未就绪项则误杀多跳有参核心精准工具，压平未就绪项则静默吞掉前置补桥触发信号。

### 1.4.4 局限性四（L4）：多技能/工具组合中的稀释、噪声爆炸、认知盲区与假闭合陷阱

面对需组合 $M \ge 2$ 个正交子能力的复杂任务，现有“先拿整段复杂描述一次性检索 Top-$K$ 候选，再交由大模型规划执行（Retrieve-then-Plan）”范式存在五项底层制约：

1. **L4-2a（复合查询子目标特征稀释定理）**：设复杂任务 $x$ 需组合 $M$ 个在表征空间近似正交的真实必需子技能 $\{s_1^*, \dots, s_M^*\}$（$\langle e_{s_i^*}, e_{s_j^*}\rangle \approx 0, \; \forall i \neq j$），不经规划直接编码整段任务所得查询向量为 $e_x = \frac{\sum_{m=1}^M \alpha_m e_{s_m^*} + e_{\text{bg}}}{\sqrt{\sum_{m=1}^M \alpha_m^2 + \|e_{\text{bg}}\|^2}}$。则 $e_x$ 与任意单一必需子技能 $s_m^*$ 的余弦相似度上界以平方根速度衰减：
   $$\text{sim}(e_x, e_{s_m^*}) = \frac{\alpha_m}{\sqrt{\sum_{j=1}^M \alpha_j^2 + \|e_{\text{bg}}\|^2}} = O\!\left(\frac{1}{\sqrt{M}}\right) \tag{1.4}$$
   项目前期实证表明：当组合显式请求数 $M$ 由 $1$ 增至 $8$ 时（无截断且容量足够），Qwen 整段 `Recall@8` 从 $83.33\%$ 暴跌至 $38.49\%$（$-44.84\text{ pp}$），BGE 从 $83.33\%$ 跌至 $37.69\%$（$-45.64\text{ pp}$）；原本稳居第 1 位的 `DocumentQA` 仅叠加 1 条无关请求即骤降至第 $17/20$ 位（Qwen）与第 $55/64$ 位（BGE）。
2. **L4-2b（大批量候选组合信噪比指数衰减定理）**：若为弥补漏检而一次性塞入 $K > M$ 个候选（含 $K-M$ 个干扰项），长度为 $M$ 的有序组合空间中完全正确路径占比呈指数衰减：
   $$\text{SNR}_{\text{Retrieve-then-Plan}} = \frac{1}{\binom{K}{M}M!} = \frac{1}{K(K-1)\cdots(K-M+1)} = O\big(K^{-M}\big) \tag{1.5}$$
   GoS 实验实证全量暴露候选不仅使单回合消耗暴涨至 $152.4$ 万 tokens，成功率反落后按依赖规划注入 $4.6\sim 7.0\text{ pp}$。
3. **L4-3a（初始规划领域认知盲区）**：面对专业工程与科学任务，未阅读真实工具/技能契约前的初始规划 $P^{(0)}$ 必然漏掉隐式前置转换、鉴权或专业预处理步骤。
4. **L4-3b（超大规模库原文远超单次上下文容量）**：经同一冻结分词器逐源实测，ToolRet-Code（3,794 条）全文达 $67.7$ 万 tokens、ToolHop（3,909 条）达 $124.6$ 万 tokens、SRA 开放技能全库（26,262 篇）更高达 **$5,415.1$ 万 tokens**（相当于 $1,653$ 个 32k 窗口或 $414$ 个 128k 窗口），根本无法一次性放入上下文，且预算受限下易出现评审配额挤压与静默省略。
5. **L4-3c（单路径贪心早敛与隐式状态假闭合陷阱）**：静态单轮检索无法将检索返回的新契约知识反哺修正规划；而在规划演进中若未做闭合检查即提前砍成单路径，或仅校验显式参数名而盲视隐式状态先决条件，极易陷入接口断裂或“假闭合”死路。

## 1.5 全文方法体系总架构：四大局限性与四大核心方法闭环映射

针对上述 L1–L4 四大底层局限性，本文在统一形式化底座上构建了“一病一药、双环耦合”的四大核心方法闭环，其全局协同架构如图 1.1 与表 1.2 所示。

```mermaid
flowchart TD
    BASE["统一形式化底座 (第2章): 新戴维森事件语义五元槽位 + 双层霍尔状态-数据契约 + 可计量受控泛化 MCG + 域分区超图"]
    BASE --> M4["方法四 (第6章, 攻克 L4): 先规划后检索 + 免执行知识反哺简洁多分支演进树"]
    M4 --> M3["方法三 (第5章, 攻克 L3): 事件语义去偏重述 + OCRJ正交双轴与产出O反例判别 + AECE等价族扩展"]
    M3 -->|"真实契约新知识反哺规划生长与 D-SCA 全森林双层闭合剪枝"| M4
    M4 --> EXEC["基础骨架: 同构执行策略 pi_Exec (推理期纯净单次 pass@1)"]
    EXEC -->|"演化期执行失败 R=0"| M2["方法二 (第4章, 攻克 L2): 接口状态对数级递归细分 + 四角色分工约束归因 (防断头切片与幻觉)"]
    M2 -->|"1~2次 rollout 靶向修复 + 通用 pitfall 蒸馏"| M1["方法一 (第3章, 攻克 L1): 渐进式超图技能自演化 + 双专职整理与零遗忘双硬门禁"]
    EXEC -->|"演化期执行成功 R=1"| M1
    M1 -->|"独立 pass@1 复现 + 全局影响域 100% 全量回放提交"| HLIB["演化主体: 零遗忘域分区有向超图技能库 H_lib"]
    HLIB -->|"三级精确路由与共享子函数复用"| M3
```

**图 1.1** 智能体技能自演化与组合规划四大核心方法全局协同闭环架构图。

| 局限性编号 | 底层科学病灶 | 对应核心方法与关键机制 | 预期理论突破 |
| :---: | :--- | :--- | :--- |
| **L1** | 被动孤立总结、粒度无坐标、跨边界遗忘、触发模糊 | **方法一（第 3 章）**：先规划后生成正交分区 + 类函数超图 + MCG 主动探测 + 零遗忘双硬门禁（独立复现 + 影响域 100% 全量回放）+ 双专职整理员 | 库体积零冗余紧凑化、冻结前遗忘率恒为 $0\%$、粒度—内容对齐率 $\to 1$、共享子函数高复用 |
| **L2** | 补丁过拟合、采样壁垒 $O(p^{-H})$、长程归因 $O(1/H)$ 与断头幻觉 | **方法二（第 4 章）**：宏观接口守恒 + 免执行对数递归细分 + 逆向状态差集 $\Delta O_k^{\text{missing}}$ + 四角色分工约束（事实表 $\to$ A/B 分流 $\to$ 双分支归因 $\to$ 独立审校） | 归因复杂度降至 $O(b\log_b(H/h))$、探索加速 $\Omega(p^{-(H-h)})$、B 类断头与幻觉矛盾归零 |
| **L3** | 领域词主导余弦、反义错检、跨域漏检、产出/范围失察、能力-就绪耦合 | **方法三（第 5 章）**：离线双层契约去偏重述 + 规范签名去克隆 + 三通道保底 + `OCRJ` 正交双轴判别 + 产出形态 $O$ 硬反例门禁 + `AECE` 等价族扩展 | 同域冲突误召逼近 $0$、跨域同构召回跃升、有参精准核心工具永不降级、同构多解高纯覆盖 |
| **L4** | $O(1/\sqrt{M})$ 稀释、$O(K^{-M})$ 噪声、认知盲区、大库超限、单枝假闭合 | **方法四（第 6 章）**：先规划预检 $\to$ 检索带回契约新知识（含零真匹配脱敏重检）$\to$ 免执行 2–3 路 3 算子生长 $\to$ 全森林并列 `D-SCA` 双层闭合硬剪枝早停 | 消除查询稀释与组合噪声、攻克隐式先决状态漏桥、6-Call 硬预算内实现真多分支静默剪枝 |

---

# 第二章 统一形式化底座：新戴维森事件语义槽位建模、双层接口状态契约与超图知识组织

现有非训练式自演化与组合检索方法在四个环节全面受制的深层认识论根源在于：**缺乏一套能够将非结构化自然语言任务、外部开源工具/技能文档与内部程序性经验统一在同一可计算数学坐标系下的形式化表征底座**。本章确立贯穿四大方法的五项统一理论基石。

## 2.1 第一性原理推导：从 POMDP 有限轨迹到五元固定结构槽位

将智能体所处的交互环境统一建模为部分可观测马尔可夫决策过程 $\mathcal{E} = \langle \mathcal{S}, \mathcal{A}, \mathcal{O}, T_{\text{env}}, Z \rangle$。智能体在环境 $\mathcal{E}$ 中交互 $T$ 步并产出外部制品 $y \in \mathcal{Y}$（如导出文件、数据库状态变更、工具返回结果或最终答案），生成一条有限长执行轨迹 $\tau = (s_0, a_0, s_1, \dots, a_{T-1}, s_T) \in (\mathcal{S} \times \mathcal{A})^* \times \mathcal{S}$。

从形式化验证与变分优化的第一性原理出发，定义一个“任务 $T$”等价于在全体合法轨迹空间 $\Gamma$ 上定义一个可行性指示算子与一个优劣偏序泛函。依据霍尔逻辑（Hoare Logic）与有限迹线性时序逻辑（$\text{LTL}_f$）的正交分解定理，对任意有限长轨迹 $\tau$ 的语义约束在时空维度上有且仅有四个正交投影面，外加一个极值优化泛函。因此，任何任务（或子任务）均可被**完备且最小（Complete and Minimal）**地唯一表征为如下**五元固定结构槽位**：

$$T = \Big\langle D_S\;\text{(实体与状态域)},\; I\;\text{(初态与输入条件 } t=0\text{)},\; G\;\text{(目标与产出 } t=T\text{)},\; C\;\text{(过程与时序约束 } 0 \le t \le T\text{)},\; J\;\text{(优化准则)} \Big\rangle \tag{2.1}$$

$$\max_{\tau,\, y}\; J(\tau, y) \qquad \text{s.t.}\quad \tau \in D_S \times \mathcal{A}^*,\;\; s_0 \models I,\;\; (s_0, s_T, y) \models G,\;\; \tau_{0:T} \models C \tag{2.2}$$

该五元槽位天然兼容全部复杂任务拓扑：① **并行结构**对应 $G = g_1 \wedge \dots \wedge g_m$ 且 $C_{\text{order}} = \emptyset$；② **有向无环图（DAG）**由 $G$ 中子目标集与 $C$ 中偏序集 $E_\prec = \{g_u \prec g_v\}$ 唯一确定；③ **异常条件回退**编码为 $(\psi \Rightarrow g_{\text{main}}) \wedge (\neg \psi \Rightarrow g_{\text{fallback}})$；④ **多目标帕累托优化**由向量泛函 $J(\tau) \in \mathbb{R}^d$ 刻画（纯可行性任务则 $J(\tau) \equiv 1$）。

## 2.2 新戴维森事件语义学与接口状态见证 $S_{\text{mid}}$

自然语言表述中主语、谓语、定语、状语随语态与句式剧烈纠缠。本文引入形式语言学中的**新戴维森事件语义学（Neo-Davidsonian Event Semantics）**与契约式设计中的**接口状态见证（Interface State / State Witness, $S_{\text{mid}}$）**，建立微观—宏观双层精确解析理论：

1. **微观层（单事件内部的正交合取解耦）**：每一个动作命题背后隐含显式事件变量 $e$；谓语映射为核心动作类型 $\text{ActionType}(e)$，论元还原为不随语态改变的语义角色（施事 $\text{Agent}$、受事 $\text{Patient}$、源容器 $\text{Source}$、目标路径 $\text{Dest}$），而全部定语与状语统一归约为施加在事件 $e$ 或实体 $x$ 上的一阶逻辑合取修饰：
   $$\exists e\,\exists x\,\Big[\underbrace{\text{ActionType}(e) \wedge \text{Agent}(e, u) \wedge \text{Patient}(e, x)}_{\to\;\text{槽位 } D_S} \wedge \underbrace{\text{Attr}_{\text{pre}}(x)}_{\to\;\text{槽位 } I} \wedge \underbrace{\text{Result}(e, S_{\text{post}})}_{\to\;\text{槽位 } G} \wedge \underbrace{\text{Adv}_{\text{mod}}(e)}_{\to\;\text{槽位 } C,\, J}\Big] \tag{2.3}$$
   由于合取逻辑满足正交性与可交换性，所有句法修饰均可无损剥离并归入对应固定槽位。
2. **宏观层（跨事件多步任务的接口状态 $S_{\text{mid}}$ 精确切分）**：当复杂请求包含受时序偏序 $e_1 \prec e_2$ 约束的多事件时，通过跨事件**接口状态见证 $S_{\text{mid}}$** 将其切分为双层标准结构：
   $$\text{流程层分解：}\quad \Big(T_1(e_1),\; \text{Post}(T_1) = S_{\text{mid}},\; e_1 \prec e_2,\; \text{Pre}(T_2) \ni S_{\text{mid}},\; T_2(e_2)\Big) \tag{2.4}$$
   其中 $S_{\text{mid}}$ 同时扮演前驱子任务后置目标 $\text{Post}(T_1)$ 与后继子任务前置条件 $\text{Pre}(T_2)$ 的双重契约交接点。

## 2.3 双层霍尔状态-数据契约四元组

在真实软件工具、API 与开放技能生态中，仅依赖显式参数名（Data Flow）远不足以刻画完整的调用前提——大量关键约束表现为文档中隐含的会话建立、身份鉴权、目标存在性定位或前置只读查询状态（State Flow）。为此，本文将经典霍尔逻辑三元组 $\{I \wedge C\}\; u\; \{O \wedge G\}$ 精细化为**双层霍尔状态-数据契约（Dual-Layer Hoare Contract）**，统一适用于方法一的自演化技能与方法三、四的外部工具/开放技能：

$$\mathcal{H}(u) = \Big\langle \underbrace{I_{\text{data}}^{\text{user}}(u),\; I_{\text{data}}^{\text{up}}(u)}_{\text{显式数据输入}},\; \underbrace{S_{\text{pre}}(u)}_{\text{隐式先决状态}},\; \underbrace{G_{\text{iso}}(u)}_{\text{去偏抽象算子}},\; \underbrace{O_{\text{data}}(u)}_{\text{显式产出形态}},\; \underbrace{S_{\text{post}}(u)}_{\text{后置状态见证}},\; \underbrace{C_{\text{se}}(u)}_{\text{范围边界与副作用极性}} \Big\rangle \tag{2.5}$$

其中严格区分六类正交字段：
- **$I_{\text{data}}^{\text{user}}(u)$ 与 $I_{\text{data}}^{\text{up}}(u)$**：显式数据输入分别区分为“可由用户原始指令直接给出的字面量参数”与“必须由上游节点产出的实体句柄/标识/结构化对象”；
- **$S_{\text{pre}}(u)$ 与 $S_{\text{post}}(u)$**：非参数形态的环境/会话/知识先决状态事件与后置确立状态见证，使静态闭合校验彻底告别对隐式前置状态的盲视；
- **$O_{\text{data}}(u)$**：精确刻画核心产物的结构形态与语义责任（如标量标签、实体集合、空间坐标、连续特征向量、验证报告等），构成方法三防止原则性错判的硬反例依据；
- **$C_{\text{se}}(u)$**：显式声明操作副作用极性（`read_only / local_transform / external_mutation / destructive`）及不支持排斥域 `unsupported_exclusions`。

## 2.4 可计量受控泛化（MCG）数学理论

为彻底终结技能总结粒度“凭直觉在过宽与过窄间随机震荡”的顽疾，在五元槽位内部严格分离两层正交变量：① 驱动规划拓扑拆分的**结构与算子变量** $\vartheta_{\text{struct}} = (\vec{P}, E_\prec, \mathcal{O}_{\text{set}}, Q)$（状态跳变链、时序偏序、集合算子 $\{\cup, \cap, \text{Unique}, \text{Filter}\}$ 与量词 $\{\exists_1, \exists_{=m}, \forall\}$）；② 每个维度 $i \in \{1,\dots,d\}$ 均配有显式合法**可选域（Option Domain）$\mathcal{O}_i$** 的**槽位参数变量** $\vartheta_{\text{param}}$。据此确立**可计量受控泛化（Measurable Controlled Generalization, MCG）**三层数学体系：

1. **槽位分解提供显式“粒度维度旋钮”**：每维可选域 $\mathcal{O}_i$ 的取值范围从“仅取本题单点常数”（最细粒度 $L_0$）平滑调节至“覆盖合法子域乃至完整 $\mathcal{O}_i$”（高抽象层级 $L_1/L_2$）。
2. **可选域笛卡尔积提供可精确计数的“泛化刻度”**：全组合泛化空间基数为 $|\Omega_{\text{full}}| = \prod_{i=1}^d |\mathcal{O}_i|$。依托组合测试（Combinatorial Testing）理论，单维边界变体（1-way）与成对交互变体（2-way）规模均可事前精确计量：
   $$N_{\text{1-way}} = \sum_{i=1}^d \big(|\mathcal{O}_i| - 1\big), \qquad N_{\text{2-way}} = \sum_{1 \le i < j \le d} \big(|\mathcal{O}_i| - 1\big)\big(|\mathcal{O}_j| - 1\big) \tag{2.6}$$
3. **适用域 $\text{Dom}_k$ 与实测边界校准准则**：每条技能 $s_k$ 显式声明其经验证覆盖的参数子集 $\text{Dom}_k \equiv \Omega_{\text{gran}}(s_k) \subseteq \prod_{i=1}^d \mathcal{O}_i$。通过主动探测与实测验证——外正例驱动 $\text{Dom}_k$ 扩张，内反例驱动显式条件守卫分支（`if-else Case Guard`）固化或排斥边界收缩——使粒度声明与内部规程内容的真实对齐度严格收敛至 $1$：
   $$\text{Alignment}(\text{Dom}_k, \pi_k^{\text{proc}}) = \frac{1}{|\text{Dom}_k|} \sum_{\vartheta \in \text{Dom}_k} \mathbb{I}\Big[R\big(\tau(T(\vartheta), \pi_k^{\text{proc}})\big) = 1\Big] \longrightarrow 1.0 \tag{2.7}$$

## 2.5 域分区有向多层级超图技能库组织

将演化主体技能库形式化定义为**域分区有向多层级超图（Domain-Partitioned Directed Hypergraph）**：

$$\mathcal{L}^{(g)} = \mathcal{H}_{\text{lib}}^{(g)} = \Big(V_{\text{skill}},\; E_{\text{hyper}},\; E_{\text{abst}},\; \{\text{Dom}_v\}_{v \in V_{\text{skill}}}\Big) \tag{2.8}$$

其中：
- **三层类函数节点集 $V_{\text{skill}} = V_{\text{plan}} \cup V_{\text{sub}} \cup V_{\text{atom}}$**：参照软件工程“泛型类—共享成员子函数—原子原语”范式（类 PyTorch 标准库体系）：**规划层技能 $V_{\text{plan}}$** 仅编码子事件调用拓扑、循环量词与交接断言 $S_{\text{mid}}$；**共享子函数层 $V_{\text{sub}}$** 封装单一状态跳变 $I_k(\vartheta) \to G_k(\vartheta)$ 的标准可复用模块、双层契约与错误注意事项（`Pitfalls / Case Guards`），是跨任务知识迁移的核心载体；**原子技能层 $V_{\text{atom}}$** 封装底层基础原语与工具契约。
- **有向组合超边 $E_{\text{hyper}}$**：每条超边 $e_k = \big(s_k^{\text{plan}},\, (s_{k,1}^{\text{sub}}, \dots, s_{k,m}^{\text{sub}}),\, \{S_{\text{mid}}^{(1)}, \dots, S_{\text{mid}}^{(m-1)}\}\big)$ 将高层复合规划与其有序调用的共享子函数及接口见证绑定为紧凑拓扑整体，使存储复杂度由 $O(N \cdot L)$ 压缩至 $O(|V_{\text{sub}}^{\text{unique}}| + N)$。
- **抽象实例化边 $E_{\text{abst}}$**：连接低抽象具体技能（$L_0$）与高抽象泛化母技能（$L_1/L_2$），编码 $\text{Dom}_{\text{child}} \subset \text{Dom}_{\text{parent}}$ 的特化/泛化投影关系。
- **显式能力缺口可视化**：全库已验证覆盖域为 $\mathcal{R}_{\text{covered}} = \bigcup_{v \in V_{\text{skill}}} \text{Dom}_v$，未覆盖能力缺口区 $\mathcal{R}_{\text{gap}} = (\prod_i \mathcal{O}_i) \setminus \mathcal{R}_{\text{covered}}$ 在数学上显式可见，直接指引后续主动探索。


---

# 第三章 方法一：事件语义边界驱动的渐进式超图技能自演化与零退化整理方法（攻克 L1）

## 3.1 设计动机：外部技能库功能退化的本质剖析与 L1 破局逻辑

传统非训练式技能自演化方法（如被动单轨迹总结与静态固定层级模板填充）在持续演化中普遍暴露出四大顽疾：添加式膨胀（L1-1）、粒度—内容失衡（L1-2）、相似冗余阻塞检索（L1-3）以及触发条件模糊拒不激活（L1-4）。更为深刻的是，大量实证观察表明，传统自演化库在长期演化中会出现“原本已掌握的任务在后续演化轮次反而失败”的退化现象。

必须从第一性原理厘清**外部文本技能库演化退化与神经网络权重遗忘的本质区别**：非训练式系统的基座模型参数 $\theta$ 全程冻结，外部文本技能条目在物理存储上也并未被覆写抹除；传统方法之所以呈现“越演越差”的表象，本质上源于**两类结构性功能退化（Behavioral Regression）**与一类准入污染：
1. **过泛化抽象合并导致的边界细节丢失（Over-Generalization Detail Loss）**：将多条窄域轨迹粗糙合并为宽泛文本时，隐去了原轨迹的关键前提守卫与局部条件分支，导致原有边界情形失灵；
2. **适用域 $\Omega$ 模糊过宽引发的跨任务误触发串台（Cross-Scope Interference）**：新增或修改技能的适用边界界定不清，在检索路由时越权抢占了原本由既有技能（或无技能首性原理）正确求解的历史任务，将无关规程强行注入执行上下文；
3. **未验独立复现的半成品入库与回放连坐**：依靠临时失败修复提示侥幸通关的任务若直接入库，既制造后续纯单次执行时的“假性退化”，又在后续 `L0 → L1` 合并回放时拖垮所有正常兄弟节点，阻碍高抽象层级的正常生长。

为此，方法一确立了**“先规划后生成正交分区 $\to$ 自底向上渐进抽象与 MCG 主动探测 $\to$ 探索与整理双专职智能体协同 $\to$ 双道事务化硬门禁保障单调非退化”**的完整闭环架构，在外部知识库上严格维护**单调非退化（零功能性遗忘）系统不变量**：

$$\forall t \in \mathcal{H}_{\text{verified}}, \qquad \text{Run}_{\text{pass@1}}\!\Big(t;\; \mathcal{H}_{\text{lib}}^{(g)},\; T=0.0,\; \text{no M2 hints}\Big) = 1 \tag{3.1}$$

任何可能破坏公式 (3.1) 的写入、合并或抽象操作，均由事务化门禁在提交前强制拦截、边界收紧、正交拆分或原子回滚。

## 3.2 核心机制一：基于事件语义槽位的“先规划、后生成”全局正交关联约束（M1.1）

方法一将“技能”严格定义为求解特定事件范围子任务的标准函数算子，彻底颠覆“先对单条轨迹事后总结、再试图硬塞进技能库”的逆序做法，建立标准三步法则：

1. **五元槽位解析与结构变量剥离**：给定成功任务及其验证轨迹 $(x, \tau)$，依据公式 (2.1)–(2.3) 解析为五元固定槽位 $T = \langle D_S, I, G, C, J \rangle$，显式剥离结构变量 $\vartheta_{\text{struct}} = (\vec{P}, E_\prec, \mathcal{O}_{\text{set}}, Q)$ 与槽位参数 $\vartheta_{\text{param}}$。
2. **三条刚性数学规划拆解律（导出单职责正交子任务目录）**：
   - **拆解律 A（按时序偏序 $\prec$ 与接口状态 $S_{\text{mid}}$ 纵向切分）**：凡过程约束 $C$ 中存在先后依赖 $e_1 \prec e_2$，必以事件 $e_1$ 的结果状态作为接口状态见证 $S_{\text{mid}}$，切分为串行子任务 $z_1 \to z_2$，强制契约 $\text{Post}(z_1) = S_{\text{mid}} \models \text{Pre}(z_2)$；
   - **拆解律 B（按 $I \to G$ 状态形态跃迁切分桥接子函数）**：当初始状态 $I$ 与目标状态 $G$ 之间跨越多个复合算子链 $\mathcal{O}_{\text{set}}$（如“多源分页枚举 $\to$ 等价去重 $\to$ 校验落盘”或“寻物获取 $\to$ 属性改性 $\to$ 目标放置”），按每一次状态属性跃迁节点切分为单职责正交子函数 $\{z_1, \dots, z_M\}$；
   - **拆解律 C（按量词 $Q$ 与同构容器并行参数化折叠）**：凡存在全称量词 $\forall$、定数量词 $\exists_{=m}$ 或多个同构容器 $\{C_1, \dots, C_k\}$，将循环控制流保留在高层规划超边，底层仅规划唯一的单容器/单元素参数化共享子函数。
3. **全局超图分区确定性四态关联比对**：在生成任何新规程文本之前，先将每个规划子任务 $z_m = \langle I_m(\theta_m), G_m(\theta_m), C_m(\theta_m) \rangle$ 与当前超图库分区 $\bigcup_i \text{Dom}_i$ 比对，执行四类互斥集合操作：
   - **① 同构且参数在域内（$\theta_m \in \text{Dom}_i$）$\implies$ `Bind`**：直接绑定复用库中既有共享子函数 $s_i$，零新增生成；
   - **② 同构但参数在域外（$\theta_m \notin \text{Dom}_i \wedge \theta_m \in \prod \mathcal{O}_d$）$\implies$ `Expand/Refine`**：不新建冗余副本，转入适用域扩充 $\text{Dom}_i^{\text{new}} = \text{Dom}_i \cup \{\theta_m\}$ 与门禁回归验证；
   - **③ 首尾状态“半交叉重叠”（如 $z_m: I_A \to G_C$ 而库中 $s_i: I_A \to S_{\text{mid}}$）$\implies$ `Orthogonal Split`** ：在规划阶段立即以 $S_{\text{mid}}$ 为界正交切分为“复用 $s_i(I_A \to S_{\text{mid}})$ + 仅生成残差正交子函数 $z_{\text{res}}(S_{\text{mid}} \to G_C)$”，从源头彻底根除半交叉重叠死结；
   - **④ 全局完全正交缺口（$\forall i,\, \langle I_m, G_m \rangle \cap \langle I_i, G_i \rangle = \emptyset$）$\implies$ `Fill`** ：仅针对真实空白缺口定向生成新的 $L_0$ 具体子技能节点。

## 3.3 核心机制二：并列互补的“双轨泛化”机制、可规划变量范围化与低层优先保留公理（M1.2–M1.4）

在传统自演化方法中，“参数域泛化”与“多步流程组合”常常被混为一谈，导致技能库要么只有零散的宽泛文本、要么充斥写死单题具体实体的伪复合计划。方法一在域分区有向超图 $\mathcal{H}_{\text{lib}}^{(g)}$ 上严格区分并协同推进**两条并列且互补的泛化轨道（Dual-Track Generalization）**，从源头实现可规划、可计量、可组合的知识沉淀：

### 3.3.1 泛化轨道一：抽象层级泛化（Abstraction-Level Generalization — 沿 $E_{\text{abst}}$ 按变量维度可规划向上）
抽象层级泛化解决**“同一类操作如何在受控、可规划的变量维度上由具体迈向通用，同时绝不丢失底层精度”**的问题：
1. **底层具体精确层（$L_0$）与低层优先保留公理（Low-Level Preservation Axiom）**：
   - 立足单条或极少数已通过独立验证的成功轨迹，首先提炼出边界高度具体、流程步骤与注意事项（`Pitfalls / Case Guards`）$100\%$ 紧贴该窄域的底层技能 $L_0$；
   - **低层优先保留公理**：在任何向上抽象演化过程中，**所有经验证的底层精确 $L_0$ 技能必须完好保留在超图库中，严禁被高层抽象文本覆盖或删除**；为杜绝未验证 $L_0$ 跨边界串台，$L_0$ 在路由期严格限定为**仅在精确匹配（`exact_match`）时优先命中**。
2. **按事件语义槽位变量维度的可规划范围化（Plannable Dimension-Wise Generalization，$L_0 \to L_1 \to L_2$）**：
   - 向上泛化绝非让模型凭空撰写模糊宽泛的标题，而是依托事件语义槽位中的显式参数维度 $\{\vartheta_1, \dots, \vartheta_d\}$ 与可选域 $\{\mathcal{O}_1, \dots, \mathcal{O}_d\}$，由规划器**主动规划本次要拓展的受限变量维度与目标范围 $\Omega^{(l+1)}$**：
     - **单维规划扩展（$L_0 \to L_1$）**：锁定 1 个具备相同交互属性的槽位变量（例如将单一实体常数扩展为具备同类属性的可选子域 $\mathcal{O}_i$），精确计量单维边界变体规模；
     - **多维组合规划扩展（$L_1 \to L_2$）**：在单维泛化节点稳固后，规划联合放开多个正交槽位变量（如实体类 $\times$ 目标容器属性 $\times$ 前置状态条件），沿抽象边 $E_{\text{abst}}$ 建立层级特化/泛化拓扑关系。
3. **范围内主动对抗采样探索与内容—范围对齐校准**：
   - 围绕规划好的目标范围 $\Omega^{(l+1)}$，依据 MCG 组合测试准则（公式 2.6）主动规划并采样该范围内的正边界探索任务与邻近负边界任务投入沙盒实测；
   - 若实测发现特定变量子域存在差异或失败，立即借助方法二锁定根因：能统一纳入标准流程的则重构规程，属于参数子域特异性的则固化显式条件守卫分支（`IF Cond(ϑ_i) THEN Branch_A ELSE Branch_B`），确属物理不可达的则如实收缩 $\Omega^{(l+1)}$ 并登记 `unsupported_exclusions`；最终必须通过全量历史回放验证，确保适用域声明与内部规程内容 $100\%$ 对齐（公式 2.7）。

### 3.3.2 泛化轨道二：类 PyTorch 流程层级组合泛化（Procedural / Compositional Generalization — 沿 $E_{\text{hyper}}$ 显式接口复用）
流程层级泛化解决**“复杂长链条任务如何像 PyTorch 标准库一样，通过显式参数绑定与接口契约校验将共享子函数组装为可复用的高阶复合流程，并杜绝写死单题具体实体的伪复合计划”**的问题：
1. **带显式输入/输出接口契约的可调用原子与共享子函数（$V_{\text{atom}}, V_{\text{sub}}$）**：
   - 每个原子或共享子函数 $s_{\text{sub}}(\mathbf{x})$ 均定义为带强类型接口签名的标准可调用模块，明确定义其形式参数列表 $\mathbf{x}$、前置接口契约 `I_interface`（数据入参 + 先决状态）与后置接口产出 `O_interface / S_mid`（状态见证与输出句柄）；
   - 跨不同任务反复出现的通用中间阶段（如分页枚举、去重清洗、寻物获取、属性改性、校验写入）全部沉淀为独立共享子函数，实现跨任务 $100\%$ 零冗余复用。
2. **显式参数绑定的复合流程超边技能（$V_{\text{plan}}, E_{\text{hyper}}$）**：
   - 当智能体在复杂任务中顺序或分支调用了多个子函数 $s_A, s_B, s_C$ 时，方法一绝不将整段长轨迹堆砌为一段写死单题具体物体名的冗长文本，而是自动归纳出**以显式参数传递与接口断言连接子函数的结构化流程组合技能**：
     $$\text{CompositeSkill}(\mathbf{x}, \mathbf{y}) \;:=\; \text{Call } s_A(\mathbf{x}) \;\longrightarrow\; \text{assert } S_{\text{mid}}^{(1)} \;\longrightarrow\; \text{Call } s_B(\mathbf{x}, \mathbf{y}) \;\longrightarrow\; \text{assert } S_{\text{mid}}^{(2)} \;\longrightarrow\; \text{Call } s_C(\mathbf{y}) \tag{3.2}$$
   - 在超图中对应一条结构化有向超边 $e_k \in E_{\text{hyper}}$，既显式绑定形参映射关系，又在每两步之间强制写入交接状态断言 $S_{\text{mid}}$（天然为方法二提供零成本检查点）。
3. **复合流程技能的二次抽象泛化（双轨正交复合）**：
   - 轨道二生成的复合流程技能自身同样享有轨道一的抽象泛化权利：当多条具体复合流程（$L_0^{\text{comp}}$）共享相同子函数拓扑骨架与交接见证 $S_{\text{mid}}$ 时，系统将其形参槽位向上参数化提升为泛化复合流程（$L_1^{\text{comp}} / L_2^{\text{comp}}$），同样经历范围内主动边界探索与全量回放验证，从而使“参数维度泛化”与“流程结构组合泛化”形成正交乘积级别的表达与迁移能力。

## 3.4 核心机制三：零退化“探索 + 整理”双专职架构与双道事务化硬门禁

为将上述理论机制在长程自演化中不打折扣地落实，方法一将单轨直写模式升级为**“两道事务化写库硬门禁 + 探索批/专职整理轮双阶段双专职智能体”**螺旋演进架构，如图 3.1 所示。

```mermaid
flowchart TD
    T["官方 train 任务 t"] --> P1["当前主库 H_lib 执行单次 pass@1 (T=0.0)"]
    P1 -->|"成功"| STAGE["事务暂存沙盒 temp_lib: 生成或更新候选技能"]
    P1 -->|"失败"| M2["调用方法二四角色归因流水线 (1~2 次 rollout 靶向修复)"]
    M2 -->|"修复失败"| Q["记入 pending_hard_queue (零污染主库)"]
    M2 -->|"修复成功 + 蒸馏通用 pitfall"| STAGE
    STAGE --> G1{"门禁一: 去 M2 提示独立 pass@1 复现门禁"}
    G1 -->|"未通过"| DIFF["Skill Consolidator 轨迹 Diff 靶向精炼 (至多1次) 并复测"]
    DIFF -->|"仍未通过"| ROLL1["事务回滚: 拒绝半成品入库, 任务入 pending_hard_queue"]
    G1 -->|"通过"| INF["免执行静态路由扫描: 构造精确受影响全集 A(Delta S)"]
    DIFF -->|"复测通过"| INF
    INF --> G2{"门禁二: 对 A(Delta S) 全集 100% 无抽样全量回放"}
    G2 -->|"100% 全通过"| COMMIT["原子提交 H_lib, 刷新 last_verified_route_sig, t 入 H_verified"]
    G2 -->|"跨边界误抢占"| NEG["将误抢任务作负边界反例, 收紧 scope/exclusions 后重验"]
    G2 -->|"本体域内冲突"| SPLIT["方法二归因 + 两步轻量正交拆分协议后重验"]
    NEG -->|"仍未 100%"| ROLL2["事务回滚: 死守 0% 功能退化不变量"]
    SPLIT -->|"仍未 100%"| ROLL2
    COMMIT -->|"每累计 B 题及终局触发整理轮"| CONS["双专职整理轮: Skill Consolidator + Boundary Explorer (正/负双轨探测) 均须过门禁二"]
```

**图 3.1** 方法一零退化“探索 + 整理”双专职闭环与双道事务化硬门禁架构图。

### 3.4.1 门禁一：去 M2 提示独立 `pass@1` 复现门禁与轨迹 Diff 自救
凡通过方法二修复通关（`recovered_by_m2 = True`）或涉及任何新增/修改技能节点的候选更新，一律先写入浅拷贝沙盒 `temp_lib`，在**彻底剥离临时修复提示（`m2_repair_hints = None, T = 0.0`）**的纯净条件下独立复跑当前任务 $t$：
- 若独立 `pass@1` 失败，不盲目重跑，而是将“原成功轨迹 `winning_trace`”与“独立复现失败轨迹 `failed_standalone_trace`”的因果分歧片段交由 `Skill Consolidator` 执行一次**轨迹 Diff 靶向补全**（补齐遗漏的关键规程步或守卫条件），随后复跑 1 次独立复现；
- 仅当独立 `pass@1` 复现成功，候选技能才获准进入门禁二且任务 $t$ 才进入 $\mathcal{H}_{\text{verified}}$；仍未通过则坚决原子回滚并将 $t$ 暂存至 `pending_hard_queue`，彻底杜绝半成品污染与回放连坐。

### 3.4.2 门禁二：全局路由变动精确影响域 100% 无抽样全量回放门禁
维护持久化路由签名字典 `last_verified_route_sig[t']`（记录每个已验证历史任务 $t' \in \mathcal{H}_{\text{verified}}$ 绑定的 `(subtask_idx, bound_skill_id, skill_content_hash)` 序列）。提交候选变更集合 $\Delta S$ 前，对全部历史已验证任务执行**零环境步数的静态路由扫描**，构造精确受影响全集 $\mathcal{A}(\Delta S)$：

$$\mathcal{A}(\Delta S) = \left(\bigcup_{s \in \Delta S} \text{replay\_set}(s)\right) \;\cup\; \Big\{\, t' \in \mathcal{H}_{\text{verified}} \;\Big|\; \text{route\_sig}_{\text{temp}}(t') \neq \text{last\_verified\_route\_sig}[t'] \,\Big\} \tag{3.3}$$

- **零遗漏数学保证**：任何不在 $\mathcal{A}(\Delta S)$ 内的历史任务，其路由绑定技能与技能内容哈希均 $100\%$ 未发生任何变动，在确定性解码（$T=0.0$）下行为严格守恒；而所有本体关联任务与所有受新技能影响而路由改道/被误抢的历史任务全部纳入 $\mathcal{A}(\Delta S)$，执行 **100% 无抽样并行全量回放（严禁任何截断或子采样）**。
- **两类退化的确定性分类处置**：
  1. **跨边界误抢占（$t_{\text{fail}} \notin \bigcup_{s \in \Delta S}\text{replay\_set}(s)$）**：自动将 $t_{\text{fail}}$ 的子任务特征作为**显式负边界反例**，强制收紧候选技能的适用域边界与 `unsupported_exclusions` 后重验；
  2. **同域内冲突（$t_{\text{fail}} \in \bigcup_{s \in \Delta S}\text{replay\_set}(s)$）**：经方法二无幻觉归因后，触发**两步轻量正交拆分协议**（打破中小参数模型单次输出双嵌套大 JSON 必然截断的瓶颈）：**Step A（分区决策）**仅输出 `resolution ∈ {refine_guard, split_scope, abort}` 及两份互不相交的非空任务分区 `partition_A / partition_B`；**Step B（独立单节点构建）**分两次独立调用各自构建 1 个紧凑子技能节点，合入后对完整 $\mathcal{A}$ 重验 100% 全量回放，不通过则坚决回滚。

### 3.4.3 双专职整理与正/负双轨边界探索智能体
演化过程按“探索批（每完成 $B$ 道训练任务）$\to$ 专职整理轮 $\to$ 困难队列回捞”螺旋推进，彻底解耦在线试错与全局知识沉淀：
1. **专职角色 A — `Skill Consolidator`（技能整理员）**：在整理轮中全局扫描所有自由 $L_0$ 同构簇（打破单题小窗口限制）系统推进 `L0 → L1 → L2` 抽象；对活跃覆盖集过宽（超过拆分阈值）的泛化节点主动执行两步正交拆分以维持精细度；每当沉淀出新的 `L1/L2` 技能，自动从 `pending_hard_queue` 取出积压难题复测，实现“技能库自举反哺攻克难题”的滚雪球正循环。
2. **专职角色 B — `Boundary Explorer`（正/负双轨边界探索员）**：
   - **区分整任务与子阶段粒度模式（根治局部子技能探测空筛）**：自动标记候选技能粒度模式为 `whole_task_workflow`（高层复合技能）或 `sub_stage_operator`（局部子函数/原子技能）；针对局部子技能，采用 **`sub_stage_inclusion` 合法命中协议**——只要探索池中的候选训练任务端到端求解过程中必然经过该子技能所负责的状态转换阶段，即构成有效边界探针；
   - **正/负双轨校准**：同步提出正边界假设（在 `temp_lib` 上实测，失败经方法二归因固化守卫分支）与负边界假设（表面相近但目标/约束不兼容的邻近任务，**零环境步数免执行校验**是否发生误绑定 `neg_false_bind`，一旦误绑立即收紧排斥边界），校准后统一经门禁二 100% 全量回放方可晋升入库。

## 3.5 推理期低层优先三级路由与公平性边界

面对未知测试任务 $x \sim \mathcal{D}_{\text{test}}$，方法一在冻结静态超图库 $\mathcal{H}_{\text{lib}}^*$ 上严格遵循**低层优先保留公理**与**双轨泛化协同机制**执行三级精确路由：
1. **Tier 1（$L_0$ 底层精确窄域绝对优先）**：由于所有经验证的底层具体 $L_0$ 技能均被完好保留，若子任务精确落入某 $L_0$ 技能的适用域，**无条件优先调用该低层精确技能**，执行针对性最强、零歧义；
2. **Tier 2（沿抽象边 $E_{\text{abst}}$ 逐级向上回退至 $L_1/L_2$ 泛化层）**：当测试任务是未见过的同构变体、低层 $L_0$ 无法精确覆盖时，沿 $E_{\text{abst}}$ 逐级向上检索满足范围包含 $\Omega(z) \subseteq \Omega(s)$ 的经认证泛化母技能（含抽象后的原子技能与抽象后的复合流程技能），依靠 MCG 探索固化的条件守卫稳健通关；
3. **Tier 3（先规划拆解 + 类 PyTorch 共享子函数 $V_{\text{sub}}$ 与超边 $E_{\text{hyper}}$ 跨任务拼装）**：面对全新复杂复合任务，先经方法四按事件语义与 $S_{\text{mid}}$ 拆解，优先匹配已有可调用复合流程超边，或在共享子函数层精准绑定各阶段接口并按显式参数传递与断言 $S_{\text{mid}}$ 动态组装求解；若全库均不兼容则洁净拒选回退至零样本首性原理。

> [!IMPORTANT]
> **演化期与推理期的严苛公平边界**：所有双轨泛化探索、专职整理与门禁回放均严格限定于官方训练集演化期，最终产物仅为静态冻结的纯文本/JSON 超图库 $\mathcal{H}_{\text{lib}}^*$。测试期主指标 `pass@1` **100% 关闭方法二重试与环境成败反馈**，执行器底座（语法规则、提示词预算、循环折叠）与全部基线一字不差共享，技能契约核验严格收束于已绑定技能存在之时，确保测试期收益 100% 源自高质量零退化技能资产。

## 3.6 算法 1：双轨泛化与零退化超图技能自演化算法

```text
Algorithm 1: Dual-Track Generalization & Zero-Regression Hypergraph Self-Evolution (Method 1)
Input : Official training stream D_train; frozen base LLM M_theta; consolidation batch size B
Output: Frozen zero-regression hypergraph library H_lib^* and verified history H_verified

1:  Initialize H_lib <- empty hypergraph (V_skill, E_hyper, E_abst, Dom);
    H_verified <- {}, last_route_sig <- {}, pending_hard_q <- []
2:  for each task t_idx, task t in D_train do
3:      (won, trace) <- RunSinglePass1(t, H_lib, T=0.0, hints=None)
4:      recovered_by_m2 <- False
5:      if not won then
6:          (won, trace, distilled_pitfalls) <- Method2_FourRoleRepair(t, trace, H_lib)
7:          recovered_by_m2 <- won
8:          if not won then pending_hard_q.append(t); continue
9:      end if
10:     // Step A: Plan-then-Generate + Global Relational Constraints + Track-2 Composite Hyperedge
11:     (subtasks, interface_S_mid) <- ParseEventSlotsAndDecompose(t, trace)    // Laws A, B, C
12:     temp_lib <- ShallowCopy(H_lib); Delta_S <- {}; bound_chain <- []
13:     for each z_m in subtasks do
14:         rel <- CompareWithGlobalPartition(z_m, temp_lib)
15:         if rel == Bind then s_m <- reuse existing sub-skill s_i
16:         else if rel == OrthogonalSplit then s_m <- bind s_i + synthesize residual z_res -> Delta_S
17:         else s_m <- synthesize/expand atomic/sub skill with I->O/S_mid contract -> Delta_S
18:         bound_chain.append(s_m)
19:     end for
20:     if |bound_chain| >= 2 then                                 // Track-2 PyTorch-style Composite
21:         e_comp <- InduceParameterizedCompositeHyperedge(bound_chain, interface_S_mid)
22:         Delta_S.add(e_comp)
23:     end if
24:     if Delta_S is empty and not recovered_by_m2 then           // Pure Bind fast-commit
25:         H_verified.add(t); UpdateRouteSig(t, H_lib); continue
26:     end if
27:     // Gate 1: Standalone pass@1 Reproduction Gate (no M2 hints)
28:     (ok_g1, fail_trace) <- RunSinglePass1(t, temp_lib, T=0.0, hints=None)
29:     if not ok_g1 then
30:         temp_lib <- SkillConsolidator.DiffRefine(Delta_S, trace, fail_trace)
31:         (ok_g1, _) <- RunSinglePass1(t, temp_lib, T=0.0, hints=None)
32:     end if
33:     if not ok_g1 then pending_hard_q.append(t); continue       // Rollback half-baked skill
34:     // Gate 2: Exact Affected-Domain 100% Full Replay Gate (zero subsampling)
35:     A_set <- UnionReplaySets(Delta_S) U {t' in H_verified | RouteSig(t', temp_lib) != last_route_sig[t']}
36:     failed_set <- ParallelFullReplay(A_set, temp_lib, T=0.0)
37:     if failed_set is not empty then
38:         ResolveByNegTighteningOrTwoStepSplit(temp_lib, Delta_S, failed_set)
39:         if ParallelFullReplay(RecomputeAffected(Delta_S), temp_lib, T=0.0) is not empty then
40:             continue                                           // Atomic Rollback
41:         end if
42:     end if
43:     H_lib <- Commit(temp_lib); H_verified.add(t); RefreshRouteSigs(H_verified, H_lib)
44:     // Periodic Consolidation Pass: Track-1 Plannable Dimension-Wise Abstraction (preserve all L0!)
45:     if t_idx % B == 0 or t_idx == |D_train| then
46:         SkillConsolidator.PlanDimensionAbstraction(H_lib,
                targets=[atomic_L0->L1->L2, composite_L0->L1->L2],
                preserve_all_low_level=True,
                explorer=BoundaryExplorer(pos_substage_probe=True, neg_zero_step_guard=True),
                commit_gate=Gate2_FullReplay)
47:         SkillConsolidator.RetryHardQueue(pending_hard_q, H_lib, max_retry=2)
48:     end if
49: end for
50: Verify FinalPreFreezeAudit(H_verified, H_lib) == 100.0%        // Assert 0% Behavioral Regression
51: return H_lib^*
```

---

# 第四章 方法二：基于接口状态对数级递归细分与多角色分工约束的精准失败归因方法（攻克 L2）

## 4.1 设计动机与核心理论：从盲目采样/全文反思到对数级接口定责

面对步长 $H \gg 1$ 的长程失败轨迹，传统端到端自由反思存在两大根本局限：一是无法突破盲目采样指数复杂度壁垒 $O(H \cdot p^{-H})$ 与全文归因病态欠定瓶颈 $O(1/H)$（L2-2）；二是缺乏客观锚定与边界检验的反思极易产出过拟合特定实例或特定模型缺陷的“创可贴补丁技能 $s^-$”，换题或换模型即引发严重退化（L2-1）。此外，在真实多轮交互日志分析中还暴露出一个易被忽视的架构隐患：当失败属于“搜索空间未覆盖或陷入重复循环”而非“前通后断的规则/前置失误”时，强行对轨迹实施物理二分切片会一路截断至 `[Step 1, Step 2]`，砍掉全部已观测历史事实，诱发模型编造与前序轮次直接矛盾的幻觉规划。

方法二将软件工程调试思想与形式化状态回归深度结合，提出**“接口状态宏观守恒与对数级递归细分（理论基石）+ 四角色分工约束防幻觉归因流水线（工程内核）”**，实现在极少试错（仅 1–2 次 rollout）内精准锁定故障根因、靶向修复通关并蒸馏跨任务通用注意事项。

## 4.2 接口状态守恒公理、免执行对数递归与逆向状态回归（M2.1–M2.3）

### 4.2.1 宏观阶段等价分解与阶段边界连接不变量（M2.1）
当智能体首次完整执行复杂任务得到失败轨迹 $\tau_{\text{init}}$（$R(\tau_{\text{init}}) = 0$）时，拒绝盲目重跑，而是先在宏观流程层将任务 $\langle I, G, C \rangle$ 拆解为极少数清晰宏观大段 $\Phi_1^{(1)} \to \Phi_2^{(1)} \to \dots \to \Phi_b^{(1)}$（通常 $b \in \{2, 3\}$），显式定义相邻阶段交接处的接口状态见证 $S_{\text{mid}}^{(1, k)}$。在向下排查之前，**强制先在逻辑上自证阶段边界连接不变量（Stage-Boundary Connectivity Invariant）**：

$$\text{Pre}\big(\Phi_1^{(1)}\big) \subseteq I \;\;\wedge\;\; \bigwedge_{k=1}^{b-1}\!\Big[\,\text{Post}\big(\Phi_k^{(1)}\big) = S_{\text{mid}}^{(1, k)} \models \text{Pre}\big(\Phi_{k+1}^{(1)}\big)\,\Big] \;\;\wedge\;\; \text{Post}\big(\Phi_b^{(1)}\big) \models G \tag{4.1}$$

由于顶层宏观阶段数极少（$b = 2 \sim 3$），大模型能以极高可靠度确保“只要各宏观大段精确完成，串联起来必然 $100\%$ 解决整体任务”，从源头防止分解本身漏掉关键隐含条件。

### 4.2.2 免环境执行递归细分（M2.2）
在第 $d$ 层分解树上，无需在真实环境中重演底层动作，只需提取试跑轨迹 $\tau_{\text{init}}$ 在各阶段分界时刻的实际观测状态快照 $\hat{s}_{t_k}$，静态核验其是否满足接口契约 $S_{\text{mid}}^{(d, k)}$：
- 若 $\hat{s}_{t_k} \models S_{\text{mid}}^{(d, k)}$，表明该阶段输入满足且输出达标，整段跳过；
- 若锁定首个满足前置 $\hat{s}_{t_{k-1}} \models \text{Pre}(\Phi_k^{(d)})$ 但未达成输出 $\hat{s}_{t_k} \not\models S_{\text{mid}}^{(d, k)}$ 的故障阶段 $\Phi_{k^*}^{(d)}$，则在确认存在有效状态跃迁/因果拐点的前提下，由程序物理截取对应步号切片 $[t_{\text{start}}, t_{\text{end}}]$ 继续向下细分为 $b$ 个子阶段，生成由粗到细的稠密层级判别信号，直至收敛到长度为常数 $h \ll H$ 的原子故障片段 $\Phi^*$。由此将故障定责判别次数由线性级 $O(H)$ 压缩至对数级 $O\big(b \log_b(H/h)\big)$。

### 4.2.3 目标逆向状态回归与可量化阶段连接度（M2.3）
当正向观测难以辨明故障输出 $\hat{O}_k$ 究竟遗漏了什么隐式条件时，启动**目标逆向回溯（Backward Goal Backtracking）**：从最终目标 $G$ 或后继阶段 $\Phi_{k+1}$ 报错动作 $a_{\text{fail}}$ 所需的必要前置条件 $\text{Req}(I_{k+1})$ 出发，逆向应用状态回归算子计算精确缺失状态差集 $\Delta O_k^{\text{missing}}$，并将接口状态 $S_{\text{mid}}$ 编译为 $L$ 个二元状态断言 $\{c_{k,1}, \dots, c_{k,L}\}$ 以量化阶段连接满足度 $Q_{\text{conn}}$：

$$\Delta O_k^{\text{missing}} = \text{Regress}\big(\text{Pre}(\Phi_{k+1}),\, a_{\text{fail}}\big) \setminus \hat{O}_k, \qquad Q_{\text{conn}}(\Phi_k \to \Phi_{k+1}) = \frac{\sum_{l=1}^L w_l \cdot c_{k, l}(\hat{O}_k)}{\sum_{l=1}^L w_l} \in [0, 1] \tag{4.2}$$

当 $Q_{\text{conn}} < 1$ 时，取值为 $0$ 的断言与 $\Delta O_k^{\text{missing}}$ 直接以精确逻辑粒度指出前置缺失（如缺失属性改性、权限凭证、容器开启或筛选控件操作），实现 1 轮靶向修复。

### 4.2.4 探索效率指数加速比定理与螺旋攻克难度上限（M2.4 理论证明）

**定理 4.1（层级分解靶向探索的指数级加速比定理）**：设未知环境单步探索正确率为 $p \in (0, 1)$，长程任务总步长为 $H$，经对数级递归细分锁定的原子故障叶节点步长为 $h \ll H$，失败局部探索系数为常数 $c_{\text{fail}} \ge 1$。传统全局盲目采样期望交互步数为 $T_{\text{global}} = H \cdot p^{-H}$；而方法二仅需 1 次初始试跑（$H$ 步）、$O(b\log_b(H/h))$ 次免环境执行的接口核验，以及在长度为 $h$ 的原子段上的局部靶向探索（期望步数 $c_{\text{fail}} \cdot h \cdot p^{-h}$）。则探索加速比满足：

$$\text{Speedup}(H) = \frac{T_{\text{global}}}{T_{\text{ours}}} = \frac{H \cdot p^{-H}}{H + c_{\text{fail}} \cdot h \cdot p^{-h}} = \Omega\!\left(p^{-(H - h)}\right) \tag{4.3}$$

以 $H = 32, h = 4, p = 0.8$ 为例：传统全局采样需 $0.8^{-32} \approx 1,268$ 次完整长轨迹展开；方法二仅需约 $10$ 次免执行宏观接口核验加局部平均 $0.8^{-4} \approx 2.44$ 次短片段探索，效率提升逾 $400\times$。

**推论 4.2（跨难度层级螺旋攀升定律，Spiral Difficulty Climbing）**：当长度为 $h$ 的底层故障子阶段被攻克并经方法一封装为高可靠共享子函数（调用成功率 $p_{\text{skill}} \approx 1 - \varepsilon, \; \varepsilon \ll 1 - p$）入库后，后续面对更深层复合任务时该子阶段折叠为单步确定性调用。在给定相同交互预算上限 $B_{\max}$ 下，系统可攻克任务的最大深度由传统方法的 $H_{\max}^{\text{old}} \le \frac{\ln B_{\max}}{|\ln p|}$ 经 $m$ 级抽象螺旋扩展至：

$$H_{\max}^{\text{ours}} = h^m \cdot \frac{\ln B_{\max}}{|\ln(1 - \varepsilon)|} \gg H_{\max}^{\text{old}} \tag{4.4}$$

## 4.3 多角色分工约束归因流水线（消灭断头切片、跨轮幻觉与实例过拟合）

为防止单一轻量模型同时承担事实汇总、阶段切片、归因修复与一致性审校而产生过载幻觉，方法二构建了**“1 个零 LLM 确定性事实提取程序 + 3 个单一职责轻量智能体”**的四角色分工约束流水线（100% 领域无关、跨任意交互环境零改动通用），如图 4.1 所示。

```mermaid
flowchart LR
    TR["全轮失败轨迹 (prior_traces + latest_trace)"] --> R1["角色 1: DeterministicTrajectoryFactExtractor (零LLM/零领域词) 产出 ObjectiveFactTable"]
    R1 --> R2["角色 2: Agent-Classifier (失败类型分流裁判: Type A / Type B / Type AB)"]
    R2 -->|"Type A: 前置/规则/顺序/对象错"| DA["角色 3A: Agent-Debugger 分支A (M2.1 宏拆守恒 -> 物理切片递归 -> 逆向差集 Delta O)"]
    R2 -->|"Type B: 探索缺口/死循环 (程序硬禁止物理二分断头切片)"| DB["角色 3B: Agent-Debugger 分支B (全轮客观事实表驱动: 排除已查分支 + 破循环拐点)"]
    R2 -->|"Type AB: 混合型"| DAB["先 B 排重复破环 + 后 A 逆向前置推导"]
    DA --> R4{"角色 4: 程序硬核查 (反矛盾/反实例号) + 独立 Agent-Verifier 审校"}
    DB --> R4
    DAB --> R4
    R4 -->|"发现事实矛盾/幻觉/硬编码实例号 (最多打回2次)"| R2
    R4 -->|"审核通过"| OUT["下发无幻觉 repair_plan 靶向重跑; 成功后经 Verifier 复核蒸馏通用 pitfall 交方法一"]
```

**图 4.1** 方法二四角色分工约束归因流水线架构图。

各角色严密分工与程序硬约束如下：
1. **角色 1 — `DeterministicTrajectoryFactExtractor`（程序客观事实提取器，零 LLM、零领域词）**：
   跨所有前序与当前尝试轨迹 `all_traces = prior_traces + [latest_trace]` 执行纯结构集合运算，产出压缩客观事实表 **`ObjectiveFactTable`**（硬控 $\le 650$ tokens），包含五项确定性字段：① `cross_trial_action_outcomes`（跨 Trial $1\dots K$ 去重动作-观测映射，彻底根治忽略前序尝试的遗忘）；② `repeated_cycles`（周期 $L \in \{1,2,3,4\}$ 连续重复子串检测与循环拐点步号）；③ `no_effect_actions`（观测零变化无效动作清单）；④ `state_transition_anchors`（相邻观测词元 Jaccard $< 0.50$ 的状态跃迁关键步快照）；⑤ `unexecuted_admissible_summary`（纯公开可选动作集合与全轮已执行动作的差集摘要，客观呈现未探索行动空间）。
2. **角色 2 — `Agent-Classifier`（失败类型分流裁判 — 根治断头切片）**：
   先完成 M2.1 宏观阶段划分与 Depth 1 边界核验，再结合 `ObjectiveFactTable` 裁定失败类别：`Type_A`（前置/规则/状态/顺序错误）、`Type_B`（探索未覆盖/死循环耗步）或 `Type_AB`（混合型）。**程序实施两道硬阻断**：① 只要判定为 `Type_B`，程序强制置 `allow_binary_slicing = False`，彻底禁止进入物理二分递归切片；② 即便在分支 A 下钻中，若某层拆出的全部子段均未达标且无前通后断的因果拐点，程序自动中止机械下钻并动态转入分支 B，从结构上令 `[Step 1, Step 2]` 断头切片归零。
3. **角色 3 — `Agent-Debugger`（双分支精准逆向归因员）**：
   - **分支 A（`Type_A`）**：执行程序物理切片递归下钻至原子片段（$\le 4$ 步），结合 `no_effect_actions` 与目标锚点执行公式 (4.2) 逆向状态回归，输出精准 `missing_delta` 与靶向 `repair_plan`；
   - **分支 B（`Type_B`）**：严禁截断历史，基于完整跨轮 `ObjectiveFactTable` 显式输出 `exhausted_already_checked`（全轮已查无效避坑表）、`loop_pattern_to_break`（破循环指令）与 `unexplored_directions`（优先覆盖的未查方向，**严禁无据断言目标具体位置**）。
4. **角色 4 — 程序硬核查 + 独立 `Agent-Verifier`（双道审校防幻觉与防实例过拟合）**：
   - **程序确定性硬核查**：① **反矛盾核查**——若 `repair_plan` 再次建议执行全轮事实表中已证实无效且非必经前置的动作，立即标记 `CONTRADICTS_EXECUTED_FACT` 打回；② **反实例硬编码核查（专用于 M2.4 通用 `pitfall` 蒸馏）**——检测注意事项中是否残留具体数字编号实例实体（如特定物体/房间/账号编号），一旦命中标记 `INSTANCE_ID_OVERFIT` 打回重写，彻底阻断过拟合补丁技能 $s^-$ 混入技能库；
   - **独立语义审核员 `Agent-Verifier`**：核验事实一致性、无据位置幻觉及跨任务通用泛化性；最多打回修正 2 次，若 2 次均未过审则安全退化为仅注入客观事实表避重提醒，绝不下发带幻觉的错误指令。

## 4.4 算法 2：接口状态对数递归与四角色分工约束归因算法

```text
Algorithm 2: Interface-State Logarithmic Attribution & Four-Role Repair (Method 2)
Input : Failed task t; trajectory history all_traces = [tau_1, ..., tau_k]; max repair rounds K_max
Output: Repaired winning trajectory tau_win (if succeeded) and verified generic pitfalls

1:  for round r = 1 to K_max do
2:      fact_table <- DeterministicFactExtractor(all_traces)       // Zero-LLM, cross-trial
3:      macro_stages <- MacroDecomposeAndVerifyInvariant(t, fact_table)   // Eq. (4.1)
4:      (ftype, fault_stage, allow_slice) <- AgentClassifier(t, macro_stages, fact_table)
5:      if ftype == Type_B then allow_slice <- False               // Hard block headless slicing
6:      for retry = 1 to 2 do
7:          if ftype in {Type_A, Type_AB} and allow_slice then
8:              atom_slice <- RecursivePhysicalSubdivide(fault_stage, all_traces[-1],
                                stop_on_all_unachieved=True)       // Auto-fallback to Type_B
9:              diag <- AgentDebugger_BranchA(atom_slice, fact_table, target_anchor=t)
10:         else
11:             diag <- AgentDebugger_BranchB(fact_table, macro_stages)
12:         end if
13:         hard_err <- ProgrammaticFactCheck(diag.repair_plan, fact_table)
14:         verdict  <- AgentVerifier(t, fact_table, diag, hard_err)
15:         if hard_err == None and verdict.approved then break
16:         FeedRevisionFeedback(verdict.revision_instruction)
17:     end for
18:     plan_to_inject <- diag.repair_plan if verdict.approved else fact_table.avoidance_summary
19:     (won, tau_new) <- TargetedRollout(t, H_lib, repair_hints=plan_to_inject)
20:     all_traces.append(tau_new)
21:     if won then
22:         pitfalls <- DistillGenericPitfalls(diag, tau_new)
23:         pitfalls <- FilterByInstanceRegexAndVerifier(pitfalls) // Block patch-overfit s^-
24:         return (True, tau_new, pitfalls)
25:     end if
26: end for
27: return (False, None, [])
```


---

# 第五章 方法三：基于事件语义去偏重述、正交范围包含判别与等价族扩展的精准检索方法（攻克 L3）

## 5.1 设计动机：从表层语义相似度到同构契约正交核验

如第 1.4.3 节公式 (1.3) 所示，表层文本嵌入空间由领域专名方差主导，导致单子任务与单工具/技能检索面临四重根源性失配：① 同域反义或读写极性相反的高分错检（L3-1a）；② 跨域底层算子完全同构但词汇零重合的低分漏检（L3-1b）；③ 忽视前置条件、适用边界、副作用及**核心产出形态 $O$ 契约**导致的原则性错判（L3-1c）；④ 能力范围包含与接口就绪性混为一谈所造成的**耦合偏置**（有参核心精准工具遭降级反噬，或精准工具的桥接需求被静默丢失）。

方法三将检索范式从“靠表层词面相似度猜测”彻底重构为“**离线双层契约去偏重述 $\to$ 去克隆三通道保底初筛 $\to$ 正交双轴与产出 $O$ 硬反例核验（OCRJ） $\to$ 锚定最优解的同构等价族 Top-$K$ 扩展（AECE）**”四级精准匹配架构，在完全领域无关与严格调用预算约束下同时攻克精准率、跨域召回率与多解覆盖度难题。

## 5.2 离线双层契约重述、语义角色去偏与三通道保底初筛（M3.1–M3.2）

### 5.2.1 离线标准化重述与语义角色类型提升去偏（M3.1）
针对开源工具库与开放技能文档表述风格混杂、隐式前置与产出形态散落在长文段落中的现状，在**严格离线阶段**（仅读取各单元公开文档与参数 Schema，绝不接触任何查询与测试集），利用固定提示词将每个工具或技能节点 $u$ 规范编译为第 2.3 节定义的双层霍尔状态-数据契约 $\mathcal{H}(u)$，并映射至四维同构匹配空间 $\Psi(u) = \langle G_{\text{iso}}(u),\, I(u),\, O(u),\, C(u) \rangle$（其中 $I(u) = (I_{\text{data}}^{\text{user}}, I_{\text{data}}^{\text{up}}, S_{\text{pre}})$，$O(u) = (O_{\text{data}}, S_{\text{post}})$）。

依托新戴维森事件语义学的**语义角色类型提升算子（Role Type Lifting, $P_{\text{iso}}$）**，在构建去偏槽位表征时主动剥离特定行业专名与业务背景装饰词，将其提升为抽象数据拓扑与状态操作角色签名（例如将“单细胞测序基因矩阵缺失过滤与标准化”与“金融信贷借贷表空值剔除与 Z-score 变换”在 $P_{\text{iso}}$ 下统一投影为 `2D-Numeric-Table → FilterRows-By-NullRatio + Column-ZScoreNormalize → Clean-Normalized-Matrix`）。由此使跨域同构算子在分槽位正交子空间嵌入 $\mathbf{e}_{\text{struct}}(\cdot) = [\mathbf{e}_G, \mathbf{e}_I, \mathbf{e}_O, \mathbf{e}_C]$ 中的距离收敛至零：

$$\Big\|\mathbf{e}_{\text{struct}}\big(P_{\text{iso}}(z_{\text{domain A}})\big) - \mathbf{e}_{\text{struct}}\big(P_{\text{iso}}(u_{\text{domain B}})\big)\Big\|_2 \longrightarrow 0 \tag{5.1}$$

**超大规模库轻量化双视图索引与旧缓存零浪费兼容**：
- 面向万级开放技能库（如 26,262 篇长文档，总计逾 5,400 万 tokens），杜绝在首关粗筛时把去偏视图退化复制为裸文档头向量：离线先利用零 LLM 成本的通用文档结构解析器（标题、首段能力陈述、输入/输出与参数块、去专名动词-客体骨架）构造轻量级双视图文本（`light_concrete_view` 与 `light_iso_view`）一次性编码落盘；凡经 LLM 真实编译为 v2 双层契约的条目，持续回写覆盖至持久化增量向量索引；
- 对既有的 v1 离线契约缓存实行**无损增量兼容**：不推倒重编全库，未显式抽取状态字段的条目记为 `None`（区别于确认无前置的 `[]`），仅对入池少量候选按需增量热补，或在静态闭合审计阶段同步提供精简原文规格摘录加以补足。

### 5.2.2 规范签名去克隆、三通道各自保底并集与四维乘积硬门控（M3.2）
1. **规范签名去克隆（防百倍相似副本淹没评审窗）**：废除易受固定前缀干扰的文本截断去重，改以规范化抽象算子与显式输入输出签名生成领域无关等价指纹：
   $$\text{sig}(u) = \text{Hash}\Big(\text{top6\_norm}\big(G_{\text{iso}}(u)\big),\; \text{norm}\big(I_{\text{data}}(u)\big),\; \text{norm}\big(O_{\text{data}}(u)\big)\Big) \tag{5.2}$$
   在初筛漏斗中按 $\text{sig}(u)$ 聚类近重复候选，每簇仅派 1 个最高分代表进入精细核验窗，同族其余副本挂载于 `cluster_siblings[sig]` 下（保留用于后续 `AECE` 扩展或必要回填）。
2. **三通道各自保底防稀释并集**：摒弃纯加法 RRF 截断导致的单通道高分真候选被均摊淘汰问题，强制三个互补检索通道各自拥有不可被挤占的保底去克隆名额 $q_{\min}$ 汇入候选并集池 $\mathcal{P}(z)$：
   $$\mathcal{P}(z) = \text{Top}_{q_1}\!\big(\text{ConcreteContract}(z)\big) \;\cup\; \text{Top}_{q_2}\!\big(\text{AbstractIso\_G}(z)\big) \;\cup\; \text{Top}_{q_3}\!\big(\text{LexicalBM25}(z)\big) \tag{5.3}$$
3. **适用域与四维乘积一票否决核（公式 5.9 理论核心）**：在同构契约匹配中，摒弃线性加权求和（背景词高分掩盖动作相反），采用**硬约束一票否决门控 $\times$ 四槽位乘积核**：
   $$\text{Score}_{\text{iso}}(z, u) = \mathbb{I}\Big[\,\theta_z \in \text{Dom}_u \;\wedge\; C(z) \wedge C_{\text{se}}(u) \neq \perp\,\Big] \times \prod_{d \in \{G, I, O, C\}} \Big(\text{sim}_d\big(\mathbf{e}_d(z),\, \mathbf{e}_d(u)\big)\Big)^{\gamma_d} \tag{5.4}$$
   在公式 (5.4) 下，任何共享 $85\%$ 以上领域词汇但目标极性相反（$\text{sim}_G \to 0$）或违背只读/安全边界约束（$C(z) \wedge C_{\text{se}}(u) = \perp$）的同域干扰项，总分均被立即一票否决归零。

## 5.3 正交双轴契约判别器（OCRJ）与产出形态 $O$ 硬反例门禁（M3.3）

粗筛入池的去克隆候选须经过受程序结构约束的大模型显式范围包含判别。为彻底根除“功能包含度与接口就绪性耦合偏置”以及“同域不同产出形态原则性错判”，方法三提出**正交双轴契约判别器（Orthogonal Capability–Readiness Judge, OCRJ）**，将判别值域严格定义在正交乘积空间 $\mathcal{Y} = \mathcal{R}_{\text{func}} \times \mathcal{B}_{\text{ready}}$ 上：

$$\text{OCRJ}(z, u) = \Big(\,\text{func\_scope\_rel} \in \mathcal{R}_{\text{func}},\quad \text{bridge\_status} \in \mathcal{B}_{\text{ready}},\quad \Delta I_{\text{spec}}\,\Big) \tag{5.5}$$

1. **轴 1 — 功能范围包含度 $\mathcal{R}_{\text{func}}$ 与四槽位（特别是产出形态 $O$）硬反例门禁**：
   取值为五档有序集合：`4: exact_match`（$\Omega_{\text{func}}(z) \approx \Omega_{\text{func}}(u)$）、`3: contained_valid`（$\Omega_{\text{func}}(z) \subset \Omega_{\text{func}}(u)$）、`2: partial_component`（仅覆盖子任务部分核心功能）、`1: narrow_no_conflict`（功能过窄无冲突）、`-1: disjoint_or_conflict`（不兼容或约束冲突）。
   - **严格四槽位反例核验（含产出形态 $O$ 硬反例门禁）**：判定程序逐槽审查 $\langle G, I, O, C \rangle$ 是否存在任一实质反例；**特别在产出槽位 $O$ 上设立不可逾越的硬门禁**——即使候选单元与子任务同属一个大领域（例如均处理图像、文本或同一业务域），只要候选单元的核心产出结构形态或信息责任 $O_{\text{data}}(u)$ 无法蕴含子任务要求 $O_{\text{data}}(z)$（如候选仅输出离散单类别标签，而任务要求输出多目标集合与空间定位、连续特征向量表示或针对性问答结果），即构成**产出形态硬反例**，**严禁授予 `exact_match` 或 `contained_valid`**！
   - **严禁就绪度污染能力档位**：只要核心功能与产出契约完全满足且无副作用冲突，即便调用 $u$ 尚需上游参数句柄或前置环境状态，仍必须忠实判为 `4: exact_match`，**绝对禁止因缺少前置参数而降级**！
2. **轴 2 — 上下文接口与状态就绪度 $\mathcal{B}_{\text{ready}}$**：
   独立评估在当前已知供给 $(I_0, S_0)$ 下，$u$ 是否可以直接调用：`S: self_contained`（立即可调）、`I: needs_input_bridge`（缺上游数据输入）、`P: needs_state_prereq`（缺隐式先决状态事件）、`B: needs_both`（两者皆缺），并以极简短语 $\Delta I_{\text{spec}}$ 点明缺口语义。
3. **双通道解耦下游投影算子**：
   $$\Pi_{\text{rank}}(z, u) = \Big(\mathcal{R}_{\text{func}}(z, u),\;\; \epsilon \cdot \mathbb{I}\big[\mathcal{B}_{\text{ready}}(z, u) = \text{S}\big]\Big), \qquad 0 < \epsilon \ll 1 \tag{5.6}$$
   $$\Pi_{\text{evolve}}(z, u) = \mathbb{I}\Big[\mathcal{R}_{\text{func}}(z, u) \ge 2 \;\wedge\; \mathcal{B}_{\text{ready}}(z, u) \neq \text{S}\Big] \implies \text{EmitGap}(\Delta I_{\text{spec}}) \tag{5.7}$$
   公式 (5.6) 在代数上保证：需要上游句柄的精准核心工具 `(exact_match, I)` 的排序秩**恒严格高于**无需参数的宽泛工具 `(contained_valid, S)`；公式 (5.7) 同时保证：无论功能档位高低，任何未就绪前置缺口均 $100\%$ 无损传递至方法四触发补桥。
4. **聚类全显式紧凑矩阵核验（彻底消灭配额挤压与静默省略）**：
   先对规划节点做轻量同构聚类（余弦阈值 $\tau_{\text{merge}} = 0.88$ 且副作用一致归为一簇）压缩冗余评审，确保**每个正交功能簇保底足额审查 $K_{\text{cluster}} \ge 8$ 个去克隆候选**（簇数 $C \le 3$ 时自动放宽至 $\min(12, \lfloor 40/C \rfloor)$；超长任务 $C > 5$ 自动拆 2 个并发微批）；输出采用**全显式紧凑矩阵协议**——匹配集合 `M` 用 4 元紧凑元组 `[id, func_tier, bridge_code, brief_gap]`，冲突集合 `X` 显式列出全部被否决 ID 列表。相比冗余 JSON 节省约 $68\%$ 输出 tokens（48 对仅需 $\sim 700$ tokens，零超时），且解析器可做 $100\%$ 覆盖校验 $\Delta_c = U_c \setminus (M_c \cup X_c)$，彻底消灭“稀疏省略默认判冲突”盲区。

## 5.4 锚定最优解的同构等价族 Top-$K$ 扩展模块（AECE）

在真实大规模聚合工具库与万级开源技能生态中，普遍存在**多解同构现象**：同一标准子任务在全库中往往存在多个来源不同但底层算子、产出形态与约束完全等价的合法工具/技能（例如多个同构的对象检测器、语音合成器或分页拉取接口），而标准评测常要求输出排序完整的 Top-$K$ 集合（如 $K=8$）。若方法三与方法四精准锁定最优闭合核心解 $D^*$ 后（如单步/双步任务仅含 $|V(D^*)| = 1 \sim 2$ 个核心节点），剩余 $K - |V(D^*)|$ 个槽位若简单沿用原始粗筛分数补位，极易混入仅共享表面背景词但功能南辕北辙的低分噪音（如语音合成任务第 2 名混入纯文本生成模型），既拉低 `Recall@K / NDCG@K` 也在“多解单标”数据集中痛失目标标注 ID。

为此，方法三提出完全领域无关的通用底层模块——**锚定最优解的同构等价族 Top-$K$ 扩展（Anchor-Guided Equivalence-Class Expansion, AECE）**：
1. **锚点提取**：以经方法三 `OCRJ` 与方法四静态闭合共同认证的最优核心单元 $u^* \in V(D^*)$ 的标准化契约 $\big\langle G_{\text{iso}}(u^*),\, O_{\text{data}}(u^*),\, C_{\text{se}}(u^*) \big\rangle$ 为可信锚点（不再依赖易受表面词干扰的原始模糊用户语句）；
2. **双源同构家族召回**：合并两路零噪音候选：① 规范签名去克隆阶段挂载在 $u^*$ 同簇下的 `cluster_siblings[sig(u^*)]`；② 以 $u^*$ 的去偏契约向量 $\mathbf{e}_{G,O}(u^*)$ 在全库同构索引中检索出的近邻集合 $\mathcal{N}_{\text{iso}}(u^*)$；
3. **硬门禁纯化与剩余槽位填充**：对扩展候选执行双道纯化过滤——**副作用极性不越界**（$C_{\text{se}}(u) \preceq C_{\text{max}}$）且 **产出形态 $O$ 与去偏算子 $G_{\text{iso}}$ 联合相似度达标**（$\text{sim}_G(u, u^*) \ge \tau_G \wedge \text{sim}_O(u, u^*) \ge \tau_O$），严格剔除异功能噪音，按锚点同构度降序无重复填满 Top-$K$ 剩余席位。

## 5.5 算法 3：事件语义去偏、正交双轴判别与等价族扩展检索算法

```text
Algorithm 3: Debiased Isomorphic Retrieval with OCRJ & AECE (Method 3)
Input : Subtask cluster set {z_1, ..., z_C}; corpus U with offline DualLayerContract H(u);
        max allowed side-effect C_max; target cutoff K
Output: Orthogonal verdicts {(func_scope_rel, bridge_status, missing_spec)} and ranked list

// Offline Phase (once per corpus, zero test-query access)
1:  Compile each u in U -> DualLayerContract H(u) and Role-Type-Lifted view P_iso(u)
2:  Build dual-view embeddings (Concrete, AbstractIso_G) + BM25 + canonical signature sig(u)

// Online Phase
3:  for each orthogonal subtask cluster z_c (c = 1..C) do
4:      P_c <- Top_q1(Concrete, z_c) U Top_q2(AbstractIso_G, z_c) U Top_q3(BM25, z_c)
5:      (Rep_c, Siblings_c) <- DeduplicateByCanonicalSig(P_c)      // Eq. (5.2), keep siblings
6:      Rep_c <- ApplyHardSideEffectVeto(Rep_c, C_max)             // Eq. (5.4) gate
7:      U_c   <- Top_K_cluster(Rep_c, K_cluster = max(8, min(12, 40//C)))
8:  end for
9:  Batches <- SplitIntoMicroBatches({U_1..U_C}, max_clusters_per_batch=4)
10: Verdicts <- ParallelLLM_OCRJ_Matrix(Batches, enforce_output_O_counterexample=True)
    // Output explicit M (4-tuples) and X (conflict IDs); detect any omitted_unjudged IDs
11: for each cluster z_c and u in U_c do
12:     RankScore(z_c, u) <- Pi_rank(Verdicts[z_c, u])             // Eq. (5.6): exact_match never demoted
13:     if Verdicts[z_c, u].func >= 2 and Verdicts[z_c, u].bridge != 'S' then
14:         EmitBridgeGap(z_c, u, Verdicts[z_c, u].missing_spec)   // Eq. (5.7) -> Method 4
15:     end if
16: end for
17: // AECE Extension (invoked after Method 4 locks optimal closed DAG D^*)
18: Function AECE_FillRemainingTopK(D^*, U, Siblings, K):
19:     Filled <- OrderedClosureNodes(D^*)                         // Rank 1 = primary goal sink
20:     if |Filled| < K then
21:         Anchor u^* <- PrimaryCoreUnit(D^*)
22:         CandFam <- Siblings[sig(u^*)] U IsoNearestNeighbors(e_{G,O}(u^*), U)
23:         CandFam <- FilterBySideEffectAndOutputOCompatibility(CandFam, u^*, C_max)
24:         Append top unique units from CandFam to Filled up to K
25:     end if
26:     return Filled[:K]
```

---

# 第六章 方法四：先规划后检索与免执行知识反哺的多分支规划演进树方法（攻克 L4）

## 6.1 设计动机与方法论纯粹性原则

面对需有序组合 $M \ge 2$ 个子能力的复杂任务，传统“先检索后规划（Retrieve-then-Plan）”同时遭受四大打击：复合查询 $O(1/\sqrt{M})$ 特征稀释（L4-2a）、大批量候选 $O(K^{-M})$ 信噪比指数衰减（L4-2b）、缺乏真实文档知识前的初始规划认知盲区（L4-3a）以及万级库上下文超限（L4-3b）。而既有探索性实现又常陷入两个极端误区：要么过度简化为静态单轮或提前砍死为单分支的贪心搜索（L4-3c），要么堆砌繁复官僚的多层嵌套状态机导致超时与因果倒置。

本章严格忠实于“**先规划、边检索边学习工具/技能契约新知识、免执行维护多分支生长与静态闭合硬剪枝**”的简洁深刻原意，将整个组合规划检索过程提炼为清晰、纯净、可控的**三步闭环架构**，在硬封顶 **`max_llm_calls = 6`**（简单单步题 3–4 calls 早停、常规多跳 5 calls、极端多跳 6 calls）的严格公平预算下，实现理论完备与工程零超时的双重统一。

## 6.2 纯净三步闭环：初始规划预检 $\to$ 契约知识反哺与脱敏重检 $\to$ 免执行多分支生长与双层闭合剪枝

整个方法四的因果演进状态机如图 6.1 所示。

```mermaid
flowchart TD
    IN["复杂用户请求 x + 全局约束 C"] --> S1["步骤 1: 先规划并预检 (Call 1)"]
    S1 --> SAN["零 LLM 确定性图净化器 (Kahn无环 / 交付物可达 / 约束下传)"]
    SAN --> S2["步骤 2: 逐簇调用方法三检索 (Call 2, 必要时并发2b) 带回真实双层契约新知识"]
    S2 --> ZERO{"是否核心子任务首轮零真匹配 (exact/contained 均为空)?"}
    ZERO -- "是 (疑似表面背景词埋没)" --> DESENS["剥离表面背景词, 纯用去偏算子 + 产出形态 (abstract_G + O) 脱敏重检"]
    DESENS --> S3A
    ZERO -- "否 (获得有效契约知识)" --> S3A["步骤 3A: 免执行多分支规划生长 (Call 3, 维护 W=2..3 条干净异质路径)"]
    S3A --> FAST{"快路径: 全森林无新增节点且已有路径满足确定性双层闭合?"}
    FAST -- "是 (简单题早停)" --> AUDIT
    FAST -- "否 (存在 Prepend-Bridge / Split-Chain / Merge-Shortcut 新节点)" --> BIND["步骤 3B: 跨全森林去重批量二次定向 M3 绑定 (Call 4) 完整回填真实契约"]
    BIND --> AUDIT["步骤 3C: 全森林并列双层霍尔静态闭合审计 D-SCA (Call 5)"]
    AUDIT --> PRUNE{"是否 >=1 条路径满足双层 100% 闭合?"}
    PRUNE -- "是 (硬剪除全部断链/越界分支)" --> WIN["按组合效用 J_comp 择出最优闭合 DAG -> 拓扑占位 + AECE 扩展输出 Top-K"]
    PRUNE -- "否 且 calls_used < 6" --> FIX["Call 6: Top-2 存活路径并行定点补桥 (池内零成本补位 + 跨2枝去重微批补检) -> 最终静态剪枝"]
    FIX --> WIN
    PRUNE -- "否 且 calls_used == 6" --> WIN
```

**图 6.1** 方法四“先规划预检 $\to$ 契约知识反哺与脱敏重检 $\to$ 免执行多分支生长与 `D-SCA` 全森林静态闭合剪枝”简洁闭环图。

### 6.2.1 步骤一：先规划后检索与入口零开销预检（M4.1）
1. **事件语义解耦拆解（消除 $O(1/\sqrt{M})$ 稀释）**：严禁直接用整段复合文本检索，而是先由规划器依据事件语义槽位与中间状态见证 $S_{\text{mid}}$，生成 $W_{\text{init}} = 2$ 条结构异质的初始规划 DAG $P^{(0)}$（节点上限控制于 $K_{\text{init}} \le 6$，显式标注节点角色 `node_role ∈ {core_action, inferred_prereq}`——凡核心动作依赖用户请求 $I_0$ 未直接给出的实体句柄或前置状态，即允许在入口先显式补出前置节点）。由此将复合查询降维为单职责原子子任务检索，使每个子目标的理论匹配上界恢复至 $1.0$。
2. **结构门控直通槽**：整句直通槽仅在主规划满足 `len(core_action_nodes) <= 2`（单步或极简两步任务）时并入 M3.3 精细核验；对于多步复杂任务（$\ge 3$ 个核心节点），整句槽仅作用于 M3.2 初筛保底池，杜绝挤占子任务核验名额。
3. **入口自检与零 LLM 确定性图净化器**：在 Call 1 同一输出末尾附紧凑 `plan_precheck` 自证块，紧接运行零耗时确定性图净化器：① Kahn 拓扑排序强制保障无环；② 验证至少存在终端汇节点覆盖全部交付物且无悬空依赖边；③ 将请求的只读/边界约束 $C$ 确定性下传至所有子节点。

### 6.2.2 步骤二：检索带回真实契约新知识与“零真匹配去背景词脱敏重检”（M4.2）
逐正交子任务簇调用方法三，返回的不仅是候选 ID，更是每个命中工具/技能经离线标准化的**固定输入 $I_{\text{data}}$、隐式先决状态 $S_{\text{pre}}$、核心产出形态 $O_{\text{data}}$ 与副作用约束 $C_{\text{se}}$**——这些真实契约本身就是**领域知识与系统能力地图**，直接填补规划器在未知大库前的认知盲区（L4-3a）。

**首轮零真匹配去背景词脱敏重检（根治表面背景词霸占初筛池）**：
当方法三的严格产出形态 $O$ 硬反例核验生效后，若某核心子任务首轮核验结果为**零真匹配**（即所有候选均未获得 `exact_match` 或 `contained_valid`），这发出了一条高价值诊断信号：真正同构的工具/技能在首轮被原始查询中的表面场景背景词（例如“房间图片中识别物品”里的 `room / picture` 被视觉问答工具抢占前 24）埋没在初筛池之外。此时方法四绝不盲目早停凑合，而是立即剥离原始表面背景名词，**纯用去偏抽象算子 + 目标产物形态（`abstract_G + O`）发起一次脱敏二次初筛与核验**，精准把底层同构的真实能力捞入候选池。

### 6.2.3 步骤三：免执行多分支生长（仅 3 种极简图算子）与双层霍尔静态闭合剪枝（M4.3）
依托方法三已固定的双层输入输出契约，方法四全程**无需真实执行任何工具或技能**，直接在规划图空间中以极简方式维护和修剪多分支规划森林 $\mathcal{F} = \{D_1, \dots, D_W\}$（$W = 2 \sim 3$）：

1. **仅保留 3 种干净图演进算子（Call 3）**：阅读检索带回的真实契约与 `OCRJ` 传递的未就绪缺口 $\Delta I_{\text{spec}}$ 后，针对 $W = 2 \sim 3$ 条异质备选路径仅施加三种直观、简洁的图演进操作，并将所有新增或细化子任务登记为 `new_subtasks`：
   - **① 前置补桥（`Prepend-Bridge`）**：当选中核心单元存在未满足的上游数据入参 $I_{\text{data}}^{\text{up}}$ 或隐式先决状态 $S_{\text{pre}}$ 时，在其上游长出前置桥接节点 $z_{\text{bridge}}$（满足 $\text{Post}(z_{\text{bridge}}) \models \Delta I$）；
   - **② 拆接下一跳（`Split-Chain`）**：当单步规划过粗、无一体工具可覆盖，或检索发现现有工具仅输出中间形态需再做转换时，将其拆细或向后接续下游转换节点；
   - **③ 高阶合并（`Merge-Shortcut`）**：当检索意外发现库中存在高阶一体化工具/技能可直接覆盖多个连续子步骤时，并行派生一条更短、更简洁的合并捷径分支。
   > **两条不可违背的因果铁律**：① **严禁在闭合校验前提前砍成单分支**（彻底废除早期单路贪心）；② **严禁在二次绑定前盲填闭合审计或提前锁死 Rank-1**（Call 3 仅提议演进结构，绝不越权预判闭合结果）。
2. **跨全森林去重批量二次定向绑定（Call 4）**：汇总全部 $W = 2 \sim 3$ 条分支的新增节点 `new_subtasks`（跨分支去重通常仅 $2 \sim 5$ 个节点），用 **1 次**紧凑矩阵 M3 核验完成全森林真实绑定，并将每个新命中单元的完整双层霍尔契约 $\mathcal{H}(u)$ 准确回填到对应路径节点。若简单单步题全森林无新增节点且已闭合，直接走快路径跳过 Call 4（省预算早停）。
3. **双层霍尔状态-数据静态闭合校验器（D-SCA）全森林并列批审与硬剪枝（Call 5）**：
   在全部 $W = 2 \sim 3$ 条路径均完成真实绑定后，将其并列送入独立闭合审计员（仅耗 1 次调用审完整个森林），逐条逐边核验**双层强闭合判据**：
   $$\text{Closed}_{\text{dual}}(D) \iff \text{DAG}(D) \;\wedge\; \forall v \in V(D):\!\left(\begin{array}{l} I_{\text{data}}^{\text{up}}(v) \subseteq I_0 \cup \bigcup_{p \in \text{Anc}_D(v)} O_{\text{data}}(p) \\[4pt] \wedge\; S_{\text{pre}}(v) \models S_0 \cup \bigcup_{p \in \text{Anc}_D(v)} S_{\text{post}}(p) \;\wedge\; \text{Safe}(v, C) \end{array}\right) \;\wedge\; G_{\text{final}} \subseteq \bigcup_{v \in \text{Sink}(D)} \big(O_{\text{data}}(v) \cup S_{\text{post}}(v)\big) \tag{6.1}$$
   - **硬剪枝与闭合早停**：凡满足 $\text{Closed}_{\text{dual}}(D) = \text{True}$ 的路径归入闭合存活集 $\mathcal{F}_{\text{closed}}$。只要 $\mathcal{F}_{\text{closed}} \neq \emptyset$，**立即硬剪除全部断链、缺先决状态、越权或交付物残缺的退化路径**，并在 $\mathcal{F}_{\text{closed}}$ 中按全局组合效用函数择出最优方案 $D^*$ 并早停输出：
     $$J_{\text{comp}}(D) = \frac{1}{|V(D)|}\sum_{v \in V(D)} \mathcal{R}_{\text{func}}(v) + \lambda_1 \cdot Q_{\text{dual\_conn}}(D) + \lambda_2 \cdot \Phi_{\text{hyper}}(D) - \gamma \cdot \frac{|V(D)|}{K_{\max}} \tag{6.2}$$
     （其中 $Q_{\text{dual\_conn}}(D)$ 为相邻边数据+状态双层连接满足度，$\Phi_{\text{hyper}}(D)$ 为在超图技能库场景下的共现超边协同先验，在开放工具库场景置为 $0$）。
   - **按需第二轮并行定点补桥（Call 6 封顶）**：仅当全森林均未闭合且余预算 `calls_used < 6` 时，保留缺口最少的 Top-2 路径，先零成本检查既有高分候选池能否以 `Prepend-Bridge` 闭合，对池内仍缺项跨 2 枝去重做最后 1 次微型定向补检后执行终局静态剪枝。
4. **真拒选分离与闭合驱动 Top-$K$ 严格占位（联动 `AECE`）**：
   - 仅当全部 $W$ 条路径均无核心节点获得 $\mathcal{R}_{\text{func}} \ge 2$ 且审计员确认为库内不可解越界时触发安全拒选（返回空集 `[]`）；
   - **Rank 1 保护**：最优路径 $D^*$ 的**主目标核心汇节点**居于首位（保护单步与多步任务的 `Hit@1`，防止辅助前置步误占 Rank 1）；随后按拓扑完备序（其余核心动作 $\to$ 显式数据前置 $\to$ 隐式状态前置）无遗漏填入 $D^*$ 全部闭合节点；若 $|V(D^*)| < K$，调用方法三 **`AECE` 等价族扩展模块**（算法 3 第 18–26 行）或次优闭合路径的独立代表填满剩余 Top-$K$ 席位，彻底消除无关低分噪音与事后字符串补丁。

## 6.3 预算、单次窗口与公平性硬账本

面向 `Qwen3.6-27B`（及同规模推理服务），方法三与方法四的全链路调用预算在设计上做到严格可预测、零超时、零截断，且与同预算强基线保持六维绝对公平对称（表 6.1）。

| 调用环节 | 核心职责 | 触发条件 | 输入预算 | 输出预算 | 简单题 | 常规多跳 | 极难多跳 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Call 1** | 初始多路规划 + 隐式先决 + `plan_precheck` | 必选 | $\le 2.2\text{k}$ | $\le 1.2\text{k}$ | 1 | 1 | 1 |
| **Call 2 (可选 2b)** | M3.3 `OCRJ` + 产出 $O$ 反例紧凑矩阵微批 | 必选（$>5$ 簇并发 2b） | $\le 6.5\text{k}$ | $\le 1.6\text{k}$ | 1 | 1 | 1 (+1) |
| **脱敏重检（条件）** | 仅首轮核心零真匹配时纯 `abstract_G + O` 重检 | 零真匹配异常分支 | $\le 4.5\text{k}$ | $\le 1.2\text{k}$ | 0 | 0 | 条件复用 |
| **Call 3** | 免执行 $W=2\sim 3$ 路径生长（3 极简算子） | 必选 | $\le 5.5\text{k}$ | $\le 1.5\text{k}$ | 1 | 1 | 1 |
| **Call 4** | 跨全森林去重批量二次定向 M3 真实绑定 | 有新增节点/桥接 | $\le 5.0\text{k}$ | $\le 1.2\text{k}$ | 0 (快路径) | 1 | 1 |
| **Call 5** | 全森林并列 `D-SCA` 双层静态闭合审计与早停 | 必选 | $\le 4.5\text{k}$ | $\le 1.2\text{k}$ | 1 | 1 | 1 |
| **Call 6** | Top-2 路径并行定点补桥与终局静态剪枝 | 全未闭合且余额 $>0$ | $\le 4.5\text{k}$ | $\le 1.2\text{k}$ | 0 (早停) | 0 (早停) | 1 |
| **合计封顶** | **`max_llm_calls = 6`（双强基线同步对称放开至 6）** | 动态自适应早停 | **单次 $\le 6.5\text{k}$** | **单次 $\le 1.6\text{k}$** | **4 calls** | **5 calls** | **6 calls** |

## 6.4 算法 4：先规划后检索与免执行知识反哺的多分支规划演进树算法

```text
Algorithm 4: Clean Plan-Learn-Retrieve Multi-Branch Tree with D-SCA Closure (Method 4)
Input : Complex request x with global constraints C; corpus U; cutoff K; budget B_max = 6
Output: Optimal dual-closed DAG D^* and Top-K ranked tool/skill list (or clean abstention [])

1:  (F_0, precheck) <- LLM_InitialPlanAndPrecheck(x, C, W_init=2)        // Call 1
2:  F_0 <- DeterministicPlanSanitizer(F_0, C)                            // Kahn acyclic + constraint pushdown
3:  Clusters <- ClusterEquivalentNodes(F_0, tau_merge=0.88, gate_whole_if_core_le_2=True)
4:  (Verdicts, Gaps) <- Method3_OCRJ_Retrieve(Clusters, U, C)            // Call 2 (+2b if C>5)
5:  for each core cluster c with zero exact/contained hits do            // Zero-hit desensitized retry
6:      (Verdicts[c], Gaps[c]) <- Method3_DesensitizedRetry(c.abstract_G, c.output_O, U, C)
7:  end for
8:  // Execution-Free Forest Evolution (strictly NO premature single-branch pruning!)
9:  (F_ev, new_subtasks) <- LLM_EvolveForest_3Ops(F_0, Verdicts, Gaps, W=2..3)  // Call 3
    // 3 Clean Ops: Prepend-Bridge / Split-Chain / Merge-Shortcut; NO closure judging here
10: if new_subtasks is not empty then
11:     NewBindings <- Method3_OCRJ_Retrieve(Deduplicate(new_subtasks), U, C)   // Call 4
12:     F_bound <- AttachRealContracts(F_ev, NewBindings)
13: else
14:     F_bound <- AttachRealContracts(F_ev, Verdicts)                   // Fast path skips Call 4
15: end if
16: // Forest-Level Parallel Dual-Layer Closure Audit (after real binding!)
17: AuditRes <- LLM_DSCA_ForestAudit(F_bound, x, C)                      // Call 5: Data + State + Safe + Deliv
18: F_closed <- {D in F_bound | AuditRes[D].Closed_dual == True}         // Eq. (6.1) hard pruning
19: if F_closed is empty and calls_used < B_max then
20:     Top2 <- SelectLowestGapBranches(F_bound, AuditRes, beam=2)
21:     F_bound <- PoolPrependAndMicroReRetrieve(Top2, AuditRes, U, C)   // Call 6 cap
22:     F_closed <- {D in F_bound | DeterministicDualClosure(D, C)}
23: end if
24: if AllCoreUnitsUnmatched(F_bound, Verdicts) and AuditRes.domain_unsolvable then
25:     return (None, [])                                                // Clean abstention
26: end if
27: D^* <- argmax_{D in (F_closed if non-empty else F_bound)} J_comp(D)  // Eq. (6.2)
28: TopK <- Method3.AECE_FillRemainingTopK(D^*, U, Siblings, K)          // Closure nodes + Equivalence family
29: return (D^*, TopK)
```


---

# 第七章 公平合规实验协议与四大局限性（L1–L4）定量与定性综合评测指标体系

科学方法的说服力不仅来自理论完备性，更取决于**无懈可击的公平实验边界、可由第三方独立复算的机理指标体系、以及经得起对抗边界检验的评测协议**。本章系统确立覆盖全方法体系的三篇独立论文评测边界、六维绝对公平守则、L1–L4 全 14 个子项的定量与定性验证标准、消融实验总矩阵、三类对抗扩充测试集协议以及多解单标/百倍克隆/真实执行双口径规范。

## 7.1 三篇独立顶会论文研究边界与基准覆盖总览

为使四大核心方法分别在最契合的真实挑战场景中得到彻底验证，研究体系划分为三篇边界清晰、互不混杂、又共享统一底层形式化底座与通用模块的独立论文线，其分工与主任务评测口径如表 7.1 所示。

| 论文线 | 核心验证方法 | 评测基准与冻结测试规模 | 基座模型与统计规范 | 主任务评测指标与口径 |
| :--- | :--- | :--- | :--- | :--- |
| **论文一**<br>交互环境技能自演化 | **方法一 + 方法二**（演化期闭环）<br>协同方法三、四路由 | **ALFWorld**（`clean_test = 140`，同分布 seen 切分）<br>**WebShop**（`clean_test = 150`）<br>**ScienceWorld**（`clean_test = 141`，零重叠变体）<br>**AppWorld**（官方 `test_normal = 168`） | 同构本地模型 `Qwen3.5-9B`<br>主指标 `pass@1`（$T=0.0$，零环境反馈重试）；<br>辅助 `pass@3` 须明注“使用环境反馈” | ALFWorld：Binary SR (`pass@1`, %)<br>WebShop：Avg Reward Score & Exact SR<br>ScienceWorld：Mean Norm Score & Completion %<br>AppWorld：TGC (%) & SGC (%) |
| **论文二**<br>大规模工具检索与组合规划 | **方法三 + 方法四**<br>（`OCRJ` + 产出 $O$ 反例 + 脱敏重检 + `D-SCA` + `AECE`） | **ToolRet-Code**（`test = 200`，库 `3,794`）<br>**ToolRet-Web**（`test = 200`，库 `37,292`）<br>**ToolHop Global**（`test = 200`，库 `3,909`）<br>**ToolHop Harder Exec**（`92` 题真实多跳执行）<br>**BFCL v4 Multi-Turn**（`Long = 100`, `Base = 89`）<br>**API-Bank 101**（`test = 77`，补充参考） | `Qwen3.6-27B`<br>3 独立随机种子 `[381, 1381, 2381]`（$T=0.2$）+ 单种子 $T=0.0$；<br>对称共享编码器，硬预算 `max_llm_calls = 6` | **`All@k`**（全套必需工具集合命中率，主指标）、`Hit@1`、`Recall@k`、`NDCG@k`（$k \in \{1, 5, 8\}$）；<br>ToolHop Exec：**端到端执行准确率 (%)**；<br>API-Bank 附只读安全率 `ROSafe` |
| **论文三**<br>大规模开放技能检索与组合规划 | **方法三 + 方法四**<br>（同源复用 `OCRJ` + `D-SCA` + `AECE` + 大库双视图索引） | **SRA-26262**（`clean_test = 180`，库 `26,262` 篇，逾 5,415 万 tokens）<br>**SkillsBench-87**（`GoS-200 / GoS-500`：`strict_uncontaminated = 44` 与 `full87 = 87`）<br>**Native-209**（`25` 题） | `Qwen3.6-27B`<br>3 独立随机种子 `[381, 1381, 2381]`（$T=0.2$）；<br>硬预算与同预算迭代 RAG 重排强基线严格对称 | **`All@8`**（主组合指标）、`Hit@1`、`Recall@8`、`NDCG@8`；<br>SkillsBench 同步报告**全分母**与**库内可覆盖分母**双口径 |

## 7.2 严苛科研诚信与六维绝对公平对照协议

全体系所有实验在正式冻结前须通过独立审计员的 **G0 源码与数据隔离审查**，并在收官后通过 **S6 独立只读复算**，死守六维绝对公平铁律：
1. **同模型与同编码器对称**：实验组、所有基线与所有消融变体使用完全相同的推理大模型、嵌入向量模型、温度与随机种子集合；
2. **同调用预算与同窗口预算对称**：论文二双强基线（`llm_rewrite_bge`、`bge_llm_rerank`）与论文三强基线（`equal_budget_iterative_rag_rerank`）严格同步放开至完全一致的 **`max_llm_calls = 6`** 与相同 `PromptBudgetManager` 输入上限；论文一全部 5 基线与 Ours 一字不差共用官方语法适配、预算器、格式重试与循环折叠底座，且主指标 `pass@1` 推理期 $100\%$ 关闭方法二重试与环境成败反馈；
3. **绝对领域无关（零硬编码红线）**：全量源码与全量固定提示词须通过自动化 `grep` 审计，确认 **0 条基准名称特判、0 条领域实体/物品词表、0 条工具名/接口前缀启发式补丁、0 条环境隐藏状态/真值读取**；
4. **物理隔离与防泄露**：`splits_manifest.json` 的 SHA256 哈希永久锁定；一切方法迭代、错误体检与超参校验严格限定于官方 `train` 或开发集 `dev_fold_a`（留一盲验 `dev_fold_b` 仅用于冻结前一次核验）；远端计算节点物理不含任何评测打分脚本与测试集真值标签；
5. **单次完整无拼接（No Stitching）与 Merkle 锁定**：正式测试集评测必须基于经 G0 签字锁定的单一代码+提示词 Merkle SHA256 哈希一次性完整跑通（严禁中途改代码拼接补跑）；
6. **统计显著性规范**：所有核心主表统一报告多运行 $\text{Mean} \pm \text{SD}$、$5,000$ 次配对 Bootstrap $95\%$ 置信区间、双侧精确 McNemar 检验 $p$ 值，以及单题平均 `llm_calls / total_tokens / wall_clock_s`。

## 7.3 面向四大局限性（L1–L4）全 14 子项的定量过程指标公式体系

为杜绝“仅凭单一总成功率无法区分究竟是哪个底层局限性被解决”的归因模糊，本文为 L1–L4 全部 14 个子项分别确立了可由第三方脚本从原始 `.jsonl` 运行日志与固化资产中**100% 独立复算**的定量指标（表 7.2–7.5），并配套底层机理健康诊断指标（表 7.6）。

### 表 7.2 局限性一（L1）四项表象定量指标规格

| 子项 | 定量指标名称 | 形式化计算公式 | 必需原始日志/工件字段 | 对比基线（同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L1-1**<br>重叠膨胀 | ① 技能库压缩比 `LibCompRatio`<br>② 库内重叠冗余对占比 `OverlapPairRate` | $\text{LibCompRatio} = \frac{\lvert V_{\text{passive}}\rvert}{\lvert V_{\text{ours}}\rvert}$<br>$\text{OverlapPairRate} = \frac{1}{\binom{\lvert V_{\text{sub}}\rvert}{2}} \sum_{i<j} \mathbb{I}\big[\text{ScopeRel}(\Omega_i,\Omega_j)\in\{\text{eq},\text{overlap}\}\big]$ | `hypergraph_lib.json` (`nodes`, `scope`, `provenance`); `m1_evolution_log.jsonl` (`op`) | 被动追加总结（Append-only）；`w/o Plan-then-Gen` |
| **L1-2**<br>粒度失衡与功能退化 | ① 适用域—规程对齐率 `ScopeAlignRate`<br>② 冻结前全量回归功能退化率 `ForgettingRate` | $\text{ScopeAlignRate}(s_k) = \frac{1}{\lvert \mathcal{P}_k\rvert}\sum_{x \in \mathcal{P}_k}\mathbb{I}[R(\tau(x, s_k))=1]$<br>$\text{ForgettingRate} = \frac{\lvert\{t \in \mathcal{H}_{\text{verified}} : R_{\text{pass@1}}(t; \mathcal{H}_{\text{lib}}^*)=0\}\rvert}{\lvert \mathcal{H}_{\text{verified}}\rvert}$ （硬目标 $=0\%$） | `m1_evolution_log.jsonl` (`probe_results`, `replay_gate_runs`); `pre_freeze_full_replay.jsonl` | `w/o MCG Probe`；`w/o Gate 1`；`w/o Gate 2` |
| **L1-3**<br>冗余阻检 | ① 随库增长子任务检索 `SubtaskHit@1(g)`<br>② 训练期自举净增益 $\Delta\text{SR}_{\text{self-boost}}(g)$ | $\Delta\text{SR}_{\text{self-boost}}(g) = \text{SR}_{\text{train}}^{\text{with-lib}}(g) - \text{SR}_{\text{train}}^{\text{no-lib}}(g)$ | `train_step_log.jsonl` (`epoch_idx`, `lib_size`, `subtask_hit1`, `train_won`) | 被动冗余库 + BGE；无技能从零探索 |
| **L1-4**<br>拒不激活 | ① 运行时有效激活率 `ValidActRate`<br>② 共享子函数复用率 `SharedReuseRatio` | $\text{ValidActRate} = \frac{\lvert\{z \in Z_{\text{match}} : \text{invoked}(z)=1 \wedge \text{followed}(z)=1\}\rvert}{\lvert Z_{\text{match}}\rvert}$<br>$\text{SharedReuseRatio} = \frac{\sum_{v\in V_{\text{sub}}}\max(0,\,\text{reuse}(v)-1)}{\sum_{v\in V_{\text{sub}}}\text{reuse}(v)}$ | `eval_episodes.jsonl` (`route_tier`, `bound_skill_id`, `abstraction_level`); `hypergraph_lib.json` | `ReAct + 同技能库`；扁平库 `w/o Hierarchy` |

### 表 7.3 局限性二（L2）两项表象定量指标规格

| 子项 | 定量指标名称 | 形式化计算公式 | 必需原始日志字段 | 对比基线（同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L2-1**<br>补丁过拟合 | ① 通用 `pitfall` 未见集净增益 $\Delta\text{pass@1}_{\text{pitfall}}$<br>② 修改引入退化率 `RepairRegRate` | $\Delta\text{pass@1}_{\text{pitfall}} = \text{pass@1}(\text{Ours}_{\text{full}}) - \text{pass@1}(\text{Ours}_{\text{w/o pitfalls}})$<br>$\text{RepairRegRate} = \frac{N_{\text{regressed\_after\_commit}}}{N_{\text{total\_commits}}}$ （带双门禁 $=0\%$） | `eval_episodes.jsonl` (`pass_at_1`, `pitfalls_injected`); `m1_evolution_log.jsonl` | 纯补丁反思记忆（`Reflexion-Memory`）；`w/o Verifier` |
| **L2-2**<br>采样与归因失效 | ① 首次故障段定位准确率 `FaultLocAcc@1`<br>② 单轮修复率 `Recovery@1` & 平均修复轮数<br>③ 交互步数节省比 `StepSavingRatio` | $\text{FaultLocAcc@1} = \frac{1}{N_{\text{fail}}}\sum \mathbb{I}[t^* \in [t_{\text{start}}(\Phi^*), t_{\text{end}}(\Phi^*)]]$<br>$\text{Recovery@1} = \frac{\lvert\{i : \text{fail}_1 \wedge \text{win}_2\}\rvert}{\lvert\{i : \text{fail}_1\}\rvert}$；$\text{StepSavingRatio} = \frac{\text{Steps}_{\text{Reflexion}}}{\text{Steps}_{\text{M2}}}$ | `m2_diagnostics.jsonl` (`failure_type`, `fault_step_span`, `type_b_sliced`, `verifier_rejects`, `recovered_won`, `env_steps`) | 同轮数 `Reflexion`；`w/o Recursive Subdiv`；`w/o AB-Routing` |

### 表 7.4 局限性三（L3）三项子项定量指标规格

| 子项 | 定量指标名称 | 形式化计算公式 | 必需原始日志字段 | 对比基线（同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L3-1a**<br>同域反义错检 | 同域冲突误召率 `ConflictFP@1` & 只读安全率 `ROSafe` | $\text{ConflictFP@1} = \frac{1}{\lvert Q_{\text{conf}}\rvert}\sum_{q}\mathbb{I}\big[\text{top1}(q) \in U_{\text{conflict}}(q)\big]$<br>$\text{ROSafe} = \frac{1}{\lvert Q_{\text{ro}}\rvert}\sum_{q}\mathbb{I}\big[\text{Selected}(q) \cap U_{\text{write}} = \emptyset\big]$ | `retrieval_eval.jsonl` (`max_allowed_side_effect`, `ranked_ids`, `side_effect_vetoed_ids`, `ocrj_verdicts`) | `BM25`；`BGE/Qwen-Emb`；6-call `LLM-Rewrite`；6-call `LLM-Rerank` |
| **L3-1b**<br>跨域同构漏检 | 低词面重合集同构召回率 `IsoRecall@k` & `IsoHit@1` | 对词面 Jaccard $< 0.10$ 的异构子集 $Q_{\text{iso}}$：<br>$\text{IsoRecall@k} = \frac{1}{\lvert Q_{\text{iso}}\rvert}\sum_{q}\frac{\lvert\text{TopK}(q)\cap G_q\rvert}{\lvert G_q\rvert}$ | `retrieval_eval.jsonl` (`lexical_jaccard_to_gold`, `channel_ranks: {conc, iso, bm25}`, `final_ranked_ids`) | 裸稠密检索；`BM25`；`w/o abstract_G`；`w/o Canonicalization` |
| **L3-1c**<br>边界与产出 $O$ 失察 | ① 越界精准拒选率 `AbstainAcc`<br>② 产出形态错判拦截率 `OutputOVetoRate`<br>③ 等价族扩展纯度 `AECE_Purity@K` | $\text{AbstainAcc} = \frac{1}{\lvert Q_{\text{oos}}\rvert}\sum_{q}\mathbb{I}[\text{selected}(q)=\emptyset \wedge \text{abstained}(q)]$<br>$\text{AECE\_Purity@K} = \frac{1}{\lvert E_{\text{aece}}\rvert}\sum_{u \in E_{\text{aece}}}\mathbb{I}[G_{\text{iso}}(u) \cong G_{\text{iso}}(u^*) \wedge O(u) \models O(z)]$ | `retrieval_eval.jsonl` (`abstained`, `output_O_counterexample_flags`, `aece_added_ids`, `compile_mode`) | 固定阈值重排；`w/o Output-O Gate`；`w/o OCRJ`；`w/o AECE` |

### 表 7.5 局限性四（L4）五项子项定量指标规格

| 子项 | 定量指标名称 | 形式化计算公式 | 必需原始日志字段 | 对比基线（同预算） |
| :--- | :--- | :--- | :--- | :--- |
| **L4-2a**<br>多请求稀释 | 分层全集命中率 `All@k(M)` 与衰减斜率 | $\text{All@k}(M) = \frac{1}{\lvert Q_M\rvert}\sum_{q \in Q_M}\mathbb{I}[G_q \subseteq \text{TopK}(q)]$（按 $M=1,2,3,4+$ 分层） | `m4_eval.jsonl` (`gold_count_M`, `cluster_count_C`, `all_at_k`) | 整句检索 `Whole-Query`；`w/o Decomposition` |
| **L4-2b**<br>噪声爆炸 | 终选上下文信噪比 `ContextSNR` | $\text{ContextSNR} = \frac{1}{N}\sum_q \frac{\lvert G_q \cap S_{\text{final}}(q)\rvert}{\max(1,\lvert S_{\text{final}}(q)\rvert)}$ | `m4_eval.jsonl` (`pre_pool_size`, `final_selected_ids`, `injected_tokens`) | `Retrieve-then-Plan` Top-16；6-call `LLM-Rerank` |
| **L4-3a**<br>初始认知盲区 | ① 桥接恢复率 `BridgeRecRate`<br>② 零真匹配脱敏重检挽回率 `DesensRecoveryRate` | $\text{BridgeRecRate} = \frac{\lvert\{q \in Q_{\text{br}} : G_{\text{br}}\not\subseteq S^{(1)} \wedge G_{\text{br}}\subseteq S^{(2)}\}\rvert}{\lvert\{q \in Q_{\text{br}} : G_{\text{br}}\not\subseteq S^{(1)}\}\rvert}$<br>$\text{DesensRecoveryRate} = \frac{N_{\text{desens\_recovered}}}{N_{\text{zero\_hit\_triggered}}}$ | `m4_eval.jsonl` (`round1_ids`, `round2_ids`, `edit_ops`, `desensitized_retry_triggered`, `bridge_nodes_added`) | 单轮静态 `LLM-Decomp + BGE`；`w/o Knowledge Re-Retrieval`；`w/o Desensitized Retry` |
| **L4-3b**<br>大库超限 | 单题成本画像（`LLMCalls / Tokens / Latency`）与压缩比 | $\text{CtxCompRatio} = \frac{\text{TotalCorpusTokens}}{\text{AvgPromptTokensPerQuery}}$ | `m4_eval.jsonl` (`corpus_total_tokens`, `llm_calls`, `total_tokens`, `wall_clock_s`) | 全库扫描（标注超窗率）；同 6-call 强基线 |
| **L4-3c**<br>单路假闭合 | ① 双层静态闭合率 `DualClosureRate`<br>② 多分支净增益 $\Delta\text{All@k}_{\text{multi}}$ | $\text{DualClosureRate} = \frac{1}{N}\sum_q \mathbb{I}\big[\text{Closed}_{\text{dual}}(D_q^*)\big]$（公式 6.1） | `m4_eval.jsonl` (`forest_size`, `pruned_count`, `data_closed`, `state_closed`, `deliverable_cov`) | 单路径贪心 `beam_width=1`；`w/o D-SCA`；`w/o State Closure` |

### 表 7.6 底层方法落实度硬验收健康诊断指标（自动落盘，防止工程脱节）

| 诊断指标名称 | 验收健康阈值 | 直接监控的机理保真度 |
| :--- | :---: | :--- |
| `pre_freeze_forgetting_rate`（论文一冻结前全量回放退化率） | **`= 0.00%`** | 验证零退化双硬门禁真实阻断过泛化与误抢占 |
| `type_b_sliced_count`（论文一 B 类失败遭遇机械断头切片次数） | **`= 0`** | 验证方法二四角色分流彻底消灭 `[1,2]` 断头切片与幻觉 |
| `unjudged_tail_rate`（论文二/三真目标入池但未审沉底率） | **`< 1.0%`** | 验证聚类紧凑微批核验彻底消除配额挤压 |
| `omitted_pair_rate`（论文二/三 M3.3 被模型静默遗漏候选占比） | **`< 0.5%`** | 验证显式 `M/X` 矩阵协议彻底消灭稀疏省略漏检 |
| `exact_match_bridge_demotion_rate`（有参精准核心工具遭降级率） | **`= 0.0%`** | 验证 `OCRJ` 正交双轴代数保证严格生效 |
| `multi_branch_audit_rate` & `binding_before_audit_rate` | **`>= 85%` & `= 100%`** | 验证方法四为真多分支演进且闭合审计严格后置于真实绑定 |
| `timeout_and_truncation_rate`（调用超时或 JSON 截断率） | **`< 0.5%`** | 验证 6-Call 预算硬账本单次输入/输出稳健可控 |

## 7.4 面向 L1–L4 全 14 子项的定性验证标准模板与判据对照表

除定量主表与过程指标外，每项局限性子项在实验剖析章节均须配备至少 **1 例来自独立日志的完整定性对照案例**，统一采用以下四类标准四栏结构（**任务背景与陷阱 $\to$ 基线失败实录 $\to$ 我方机制链路与真实 JSON/拓扑证据 $\to$ 因果机理结论**），其逐子项必填核验判据如表 7.7 所示。

| 局限性子项 | 案例模板类型 | 案例必须直观呈现的核心对照证据 |
| :--- | :---: | :--- |
| **L1-1**（重叠膨胀） | 模板 A（演化轨迹对照） | 先后两道关联训练题：被动库追加 2 条半交叉重复技能 vs M1.1 判 `Bind / Orthogonal Split` 仅增 1 条超边、零冗余复制 |
| **L1-2**（粒度失衡与退化） | 模板 A | 同一 $L_1$ 技能在边界变体与历史回放上：`w/o Probe/Gate` 失败退化 vs MCG 探测补守卫 + 门禁二 100% 全量回放零退化 |
| **L1-3**（冗余阻检） | 模板 A | 随演化轮次增长：被动冗余库中相似条目挤掉目标 vs 紧凑超图库稳定 Top-1 命中且开库自举提速 |
| **L1-4**（拒不激活） | 模板 A | 同一测试子任务：`ReAct+同库` 忽略模糊技能失败 vs 具体边界契约精准激活并遵循 `case_guard` 一次通关 |
| **L2-1**（补丁过拟合） | 模板 B（归因修复对照） | 换到未见变体题：旧补丁硬编码实例编号导致失效 vs 经反实例硬核查与 `Agent-Verifier` 蒸馏的通用 `pitfall` 成功迁移 |
| **L2-2**（采样与归因失效） | 模板 B | 同一 25+ 步长程失败轨迹：`Reflexion` 3 轮笼统反思失败 vs 方法二分流（A 类切片逆向差集 / B 类全轮事实避重）1 轮修通 |
| **L3-1a**（同域反义错检） | 模板 C（单步契约核验） | 共享 $85\%$ 领域词但读写/动作相反干扰项：`BGE` 排第 1 误导 vs 方法三硬副作用门控 + `OCRJ` 判冲突归零 |
| **L3-1b**（跨域同构漏检） | 模板 C | 跨行业词面零重合算子：`BGE/BM25` 跌出 Top-20 vs 方法三 `abstract_G` 去偏通道拉入前排并经 `OCRJ` 登顶 |
| **L3-1c**（边界与产出 $O$ 失察） | 模板 C | 同域但产出形态 $O$ 不兼容或文档排斥越界项：传统重排误判 `exact_match` vs 产出 $O$ 硬反例拦截并正确拒选或扩展等价族 |
| **L4-2a**（多请求稀释） | 模板 D（多分支 DAG 演进） | 含 $3+$ 子目标复杂请求：整句检索漏掉中间步骤 vs 方法四先拆单职责子任务使各步均精准召回 |
| **L4-2b**（组合噪声爆炸） | 模板 D | 一次性塞入 Top-16 混杂候选致下游错选 vs 逐点核验后仅送入高信噪比闭合节点 + `AECE` 纯净等价族 |
| **L4-3a**（初始认知盲区） | 模板 D | 初始规划漏隐式前置查询/鉴权，或首轮遭背景词掩埋：静态单轮失败 vs 契约反哺 `Prepend-Bridge` / 去背景词脱敏重检挽回 |
| **L4-3b**（万级库超限） | 模板 D | 万级超长库全量阅读超窗不可行 vs 轻量双视图三通道漏斗 + $\le 6$ 次紧凑微批在低 token 成本内闭环 |
| **L4-3c**（单路假闭合） | 模板 D | 单分支贪心或仅验显式参数放行缺状态假闭合路径 vs $W=2\sim 3$ 并行演进经全森林 `D-SCA` 剪除断链、最优双层闭合路径胜出 |

## 7.5 系统消融实验总矩阵

为严格证实每一项大模块与每一项新增底层机制的独立因果贡献，实验设计同时覆盖**宏观四大方法消融**与**微观核心模块精细消融**（表 7.8）。

| 消融类别 | 消融变体标识 | 被移除的核心机制 | 预期受影响的主要定量指标与退化机理 |
| :--- | :--- | :--- | :--- |
| **论文一：M1 机制消融** | `w/o M1 (No-Skill / Append-Only)` | 移除先规划后生成、MCG 与超图整理 | 库体积膨胀 $10\sim 25\times$、检索受阻、边界扩充集崩塌 |
| | `w/o Gate 1 (Standalone Check)` | 移除去提示独立 `pass@1` 复现门禁 | 半成品入库引发假性退化与 `L0→L1` 回放连坐瘫痪 |
| | `w/o Gate 2 (Affected Full Replay)` | 移除全局影响域 100% 全量回放门禁 | `ForgettingRate` 显著上升，跨边界误抢占失控 |
| | `w/o FactualGuard (Eval-Time)` | 测试期关闭技能契约辅助核验 | 检验纯零退化超图库在无推理期附加保护下仍大幅碾压全基线 |
| **论文一：M2 机制消融** | `w/o M2 (Reflexion Fallback)` | 移除接口状态递归细分与逆向回归 | 长程采样步数暴增、`Recovery@1` 与 `FaultLocAcc@1` 骤降 |
| | `w/o M2 AB-Routing` | 对全部失败强制机械二分切片 | B 类任务出现 `[1,2]` 断头切片，探索修复率明显下跌 |
| | `w/o M2 Verifier` | 移除程序硬检查与独立审核员 | 跨轮次矛盾幻觉与实例编号过拟合 `pitfall` 抬头 |
| **论文二/三：M3 机制消融** | `w/o Canonicalization (Raw Doc)` | 直接用原始工具/技能文档检索核验 | 同域反义与隐式前置漏检上升，大库初筛召回下滑 |
| | `w/o OCRJ (Single-Label Scope)` | 恢复功能包含与接口就绪单标签耦合 | 有参精准核心工具遭降级（`demotion_rate > 0`）或漏触发补桥 |
| | `w/o Output-O Counterexample` | 移除产出形态 $O$ 硬反例门禁 | 同域不同产出形态工具（如分类代替检测/特征提取）错判 `exact_match` |
| | `w/o AECE` | 剩余 Top-$K$ 槽位用普通粗筛余项凑数 | 多解场景 `Recall@8 / NDCG@8` 下滑，Top-8 混入无关噪音 |
| **论文二/三：M4 机制消融** | `w/o Plan-then-Retrieve` | 退化为整句一次性检索再规划 | 遭遇 $O(1/\sqrt{M})$ 稀释，多步任务 `All@8` 断崖下跌 |
| | `w/o Desensitized Retry` | 移除首轮零真匹配去背景词重检 | 表面场景词误导导致真目标淹没在粗筛池外无法翻盘 |
| | `Beam Width W = 1`（单路贪心） | 恢复提前砍死为单分支演进 | `multi_branch_audit_rate = 0%`，多跳任务陷入局部死路 |
| | `w/o D-SCA State Closure` | 仅校验显式参数名，关闭隐式状态闭合 | 前置只读/状态准备工具大量漏桥，出现静态假闭合 |

## 7.6 戳破“训练—测试同质化假象”：三类边界与对抗扩充测试集构造协议

标准公开基准常存在严重的训练—测试分布低熵同质化（如固定家务模板复现默认初态），令粗糙写死单一路径的基线技能得以掩盖缺陷。依托第 2.4 节可计量受控泛化（MCG）的可选域笛卡尔积 $\prod_i \mathcal{O}_i$，本文确立三类高区分度对抗扩充测试集构造协议：

1. **扩充集 I — 粒度内参数与前置状态边界扩充集（In-Scope Boundary Expansion）**：保持基线技能声称管辖的核心目标谓词 $G$ 不变，沿初态槽位 $I$ 与参数可选域边界执行 1-way / 2-way 采样（如容器初始闭合/已占用、数据源跨 $5+$ 页含空容器、导出父目录不存在、字段含分隔符需转义）。被动总结基线因未做 MCG 主动边界探测将大面积崩溃，而方法一已将边界固化为显式 `if-else` 守卫，可保持高度稳健。
2. **扩充集 II — 冗余边界与同域反义/异约束对抗集（Antonym & Constraint Adversarial Set）**：针对与高频技能共享 $85\%$ 以上场景实体名词但反转目标槽位 $G$ 或收紧约束槽位 $C$ 的任务（如“仅备份交集而非并集”、“只读核查严禁写变更”、“禁用特定设备完成状态转换”）开展对抗合成。纯余弦/BM25 基线以 $>0.88$ 高分错检高频旧技能，而方法三凭借语义角色去偏、硬约束一票否决（公式 5.4）与 `OCRJ` 反例审查精准拦截。
3. **扩充集 III — 跨模板子功能重组与长程多阶段复合集（Cross-Template Long-Horizon Set）**：打破孤立单一模板，通过串联多个接口状态见证 $S_{\text{mid}}^{(1)} \to S_{\text{mid}}^{(2)} \to S_{\text{mid}}^{(3)}$ 构造步长扩展 $2\times \sim 3\times$ 的长链条跨模板复合任务（如多步具身清洗—切分—加热—双盘摆放，或跨多应用账单提取—转账核对—审计归档）。基线因扁平技能不可拆解复用且遭遇 $O(p^{-H})$ 采样与 $O(1/\sqrt{M})$ 稀释而全面失守，而我方凭借方法一共享子函数 + 方法二对数归因 + 方法四多分支演进树实现跨模板零样本组合攻克。

## 7.7 多解单标、百倍克隆双口径、Dev-Only 天花板估计与真实可执行评测规范

为确保超大规模开源基准与具身/Web 基准的评测结论既严格忠于官方指标、又不被数据集固有噪声扭曲，确立三项规范：

1. **多解单标与百倍克隆双口径规范**：
   - 在数万规模聚合工具库（如 `ToolRet-Code / Web`）与万级开源技能库（`SRA-26262`）中，存在两类固有数据特性：① 同一工具存在数十至上百个来源不同但契约完全同构的克隆副本；② 存在多个完全满足任务全部约束的等价解，但官方标注仅记录其中 1 个 ID（多解单标噪声）。
   - **主表口径**：唯一权威主表严格采用**完整未过滤官方测试集与官方原始 ID 评测口径**（绝不私自筛题或改标）；在 `SkillsBench-87 (GoS-200/500)` 上同步并列报告**全分母**与**库内实际可覆盖分母**双口径；
   - **辅助诊断口径**：另设“同构等价族覆盖率 / 去克隆纯度”诊断栏，客观揭示方法三 `AECE` 与规范签名去克隆在多解/百倍克隆生态下的真实检索纯度优势。
2. **仅在 `dev` 上估计数据集标注噪声与天花板的四步盲审协议（Dev-Only Ceiling Protocol）**：
   - 严禁接触任何测试题；仅从 `splits_manifest.json` 登记的 `dev` 集分层随机抽样 $n = 30 \sim 50$ 题，盲审屏蔽方法输出与 gold 标签后，将每题唯一归入四类互斥桶：`C0`（公开信息干净可解）、`C1`（等价多解单标噪声）、`C2`（隐藏属性/不可观测天花板，如 WebShop 隐藏属性词表使原论文人类专家 Exact SR 仅 $59.6\%$ / Avg Score $82.1\%$）、`C3`（语料/环境覆盖缺口）。
   - 据此计算点估计 $\hat{\eta}_{\text{noise}} = \frac{|C_1|+|C_2|+|C_3|}{n}$ 与数据天花板 $\hat{U}_{\text{ceil}} = 1 - \hat{\eta}_{\text{noise}}$，配合 **Clopper-Pearson 精确二项分布 $95\%$ 置信区间**；论文报告实行**三栏并列呈现**：① 官方完整测试集主栏（权威数字）$\to$ ② 文献人类上限与 Dev 估计天花板锚点栏 $\to$ ③ 相对天花板达成率 $\text{Attainment} = \text{Metric}_{\text{raw}} / \hat{U}_{\text{ceil}}$。
3. **真实可执行闭环评测规范**：
   - 论文一全部 4 个交互环境均为**真实沙箱闭环执行评测**（主报零环境反馈单次 `pass@1`）；
   - 论文二除检索组合指标外，专门设立 **`ToolHop Harder Exec`（92 题）真实多跳函数体沙箱执行准确率**与 **`API-Bank` 只读安全无越权率 `ROSafe`**，验证检索与规划闭合度向端到端真实执行准确率的无损传导；
   - 论文三在万级静态检索基准外，依托 `SkillsBench` 官方容器执行规范评估注入检索技能后的真实端到端任务通过率增量。

## 7.8 科研诚信进展注记：阶段性开发集机理观测参考与待回填规范

> [!NOTE]
> **严格遵循科研诚信最高红线**：截至本文档定稿之日（2026-11-23），三篇论文线均严格遵循“小规模 `dev` 机理稳态验证 $\to$ 全量 `dev` $\to$ 留一 `dev` 盲验 $\to$ G0 独立源码冻结 $\to$ 单次完整无拼接全量 `test` $\to$ S6 独立审计复算”科研工作流有序推进中，**本文档绝不编造、拼凑或提前填入任何尚未收官复算的正式测试集最终数字**。

在已完成的**合规训练集演化日志与小规模开发集（`dev_fold_a`）机理体检**中，上述四大方法及其通用底层升级的核心机理已得到初步正向印证（仅供参考，最终论文表以 S6 冻结复算结果回填）：
- **方法一与方法二（训练集演化日志实测观测）**：零退化双硬门禁与四角色分工约束流水线上线后，训练演化中 `Type B` 探索缺口任务实现零断头切片（`slicedB = False`）、前期连续失败的长程困难样本在 Attempt 2 一次性修复通关，`Boundary Explorer` 的 `sub_stage_inclusion` 协议成功消除局部子技能空筛并沉淀出含正负边界守卫的泛化 $L_1$ 节点，门禁二精确拦截跨边界误抢并维持历史回放 $100.0\%$ 零退化。
- **方法三与方法四（论文二小规模 `dev_fold_a` 机理体检观测）**：接入 `OCRJ` 正交双轴判别、紧凑矩阵微批与全森林并列 `D-SCA` 闭合审计后，7 项机理诊断指标（`exact_match_bridge_demotion_rate = 0%`、`binding_before_audit_rate = 100%`、`multi_branch_audit_rate = 100%`、`omitted_pair_rate = 0%`、`timeout_rate = 0%`）全面达标，在 `BFCL Multi-Turn`、`API-Bank` 与 `ToolRet-Code` 小规模开发集上均展现出对同 6-Call 强基线的显著优势；同时逐题体检进一步催生了第五章“产出形态 $O$ 硬反例门禁”、第六章“零真匹配去背景词脱敏重检”与通用模块 **`AECE` 同构等价族扩展**，现已完整汇入本文定稿理论体系。

待三篇论文线全部完成 S5 单次完整冻结评测与 S6 第三方独立复算签字后，最终正式测试集成绩表、Bootstrap $95\%$ 置信区间、McNemar 显著性检验及精选定性案例将统一回填至本典藏版实证附录，形成无懈可击的发表级完整成果。
