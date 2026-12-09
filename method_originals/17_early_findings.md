# 四种方法现有数据的论文用途

2026 年 11 月 22 日。对照作者的验收条件，现有证据部分支持预期结论。重试是学习协议的一部分，终局成绩按真实环境反馈统计。要证明跨题学习，还需核对新学技能对后续任务的实际交付。[作者审核要求](/home/jph/W1/修改建议与审核清单_严格贴合方法解释_20261121.md)

## 可以引用的证据

- 历史 v2 在 ALFWorld `valid_unseen` 的 134 个环境实例上首试完成 113 例，依据终局反馈最多尝试三次时完成 132 例（98.51%）。同一批实例、同一尝试上限下，Reflexion 完成 123 例。按实例配对，完整系统独有成功 9 例、独有失败 0 例，绝对提高 6.72 个百分点，相对提高 7.32%，双侧精确 McNemar 检验 p=0.0039。该批只有一次完整运行。与保留诊断、使用被动库的 129/134 相比，完整系统有 5 例独有成功、2 例独有失败，净多 3 例，p=0.453。两个比较均属于历史整套实现。登记的实现还用到了检索、规划及环境专用词表。[完整系统逐题结果](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/results/valid_unseen_ours_m1_m2_134.jsonl) · [被动库对照](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/results/valid_unseen_wo_m1_134.jsonl) · [历史词表](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/src_v2/m3_retrieval.py:9)
- 历史成绩可列在旧版实验或原型对照中。结果文件记录于 11 月 18 日 22:04，归档清单记录提示词和基线模块最后修改于当日 22:20，评测入口最后修改于 22:48。清单生成于 11 月 20 日。此次检查确认现有 15 个源文件和两份库与归档哈希相符。现有清单只能确认归档内容，不能单独认证出分时源码逐字相同。后续版本已查看该划分的两道失败题，事后补题得出的 134/134 已作废。[历史快照](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/frozen_protocol_v2_0_historical.json:4) · [划分及已接触记录](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_v2/splits_manifest_v2.json)
- 新统一版可以报告训练库演化及开发集行为。24 道训练题留下 30 个技能或计划节点，20 道出现技能激活。12 道开发题完成 11 道，其中 2 道有库存技能进入执行提示。开放技能检索可以报告 SRA 开发集 30 道单参考技能题前八命中 29 道，同调用次数上限的迭代检索基线命中 26 道，净增 3 道，配对 p=0.25。这里的检索成绩不能直接度量多技能组合执行。[新版演化摘要](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_alfworld_s1_iter2/s1_iter2_evolve_summary.json) · [SRA 开发集评分](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/results/paper_skills_m3m4_20261120/protocol_s3_dev_loo/sra_skills_26262/dev_loo/independent_scored_report.json)

## 影响论文主结论的问题

1. 方法一回放通过读取整题成功标记来验收候选技能。执行时允许智能体调用其他技能，自主完成也可以过关。回放集合没有可识别任务时也能直接放行。要度量自主泛化和范围内交付，应检查模型自主选择的泛化维度、范围及范围外反例，记录目标技能在新题上实际完成的子目标，并在同一重试条件下比较启用与禁用该技能的结果。[回放实现](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/m1_evolver.py:196) · [技能激活定义](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core/constrained_executor.py:172)
2. 方法四静态接口检查允许前驱的任意非空输出满足显式绑定。此次用两个离线小例调用实际函数，包裹编号传给包裹编号时通过，摄氏温度传给包裹编号时同样得到闭合率 100%。规划阶段可以免执行，判据本身须核对前驱产出能否满足后继所需输入。旧检查器的通过率可用于说明实现局限。修订检查器会影响规划和剪枝，应冻结新版，在预留任务上评测受影响的结果。[静态接口检查](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_tools_m3m4_20261120/m4_interface_composer.py:259)
3. 技能评分的主表 All@8（前八项是否含有全部参考技能）与配对差值、置信区间使用的量不同。后两者误用了平均召回率。例如 GoS 的 5 道开发题上，完整方法与 BGE 的找全数为 5 和 2，实际相差 60 个百分点，现有文件写为 31.67。效应量和区间可按每题找全的 0/1 从已保存的开发预测重新计算。[评分器](/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/方法三四_检索实现与验证_20261112/research/paper_skills_m3m4_20261120/score_skills_independent.py:566)

以自动演化后的技能在多个数据集分别超过 98% 为主张，还缺各核心指标的独立验证。理论保证 100% 也需要另行给出成立条件和证明。
