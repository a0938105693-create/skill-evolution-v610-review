# `Agent Skill Self Evolution` 深度取证审计：为什么 SW 与 AW 性能始终提不上去？

> [!IMPORTANT]
> **核心结论先行：你的直觉完全正确——根本不是其他窗口说的“9B 基座能力不够”或单纯“外围补丁太多”！**
> 我逐行穿透核查了主项目目录（[unified_core_v993](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993)）的全部技能生成提示词、参数化渲染器、检索器源码，并直接解剖了已落盘的 **AppWorld 真实演化库**（[aw_v93_scale.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_appworld_v991/run_aw_v991_evo30_full/aw_v93_scale.json)）与 **ScienceWorld 真实演化库**（[sw_v943](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v943/run_sw_v943_n51_dev51/sw_v93_scale.json)、[sw_v992](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/exp_unified_scienceworld_v992/run_sw_v992_evo85_full/sw_v93_scale.json)）。
>
> **最铁的一组打脸数据**：在合并日志中，9B 模型**明明已经在环境里做对了原题**，但当代码调用 `P3_BUILD_L0_SYSTEM` 把成功轨迹写成 `L0` 技能再去无提示回放**同一道原题**时，**AppWorld 竟有 `14/27 (51.9%)` 直接回放失败被拒，ScienceWorld 也有 `9/20 (45.0%)` 直接回放失败被拒**！这铁证如山地说明：**不是模型做不出题，也不是你们顶层的“事件语义粒度 + 自底向上泛化 + 超图组合”框架不对，而是底层“写技能的提示词、踩坑点提炼机制、代码模板渲染器与槽位冻结规则”把好不容易探索出来的黄金经验写残、写空，甚至写成了反向误导执行器的“毒药”！**

---

## 一、 破除迷雾：为什么之前窗口归因到了次要矛盾？

在会话 `5e897bf6`（主开发窗口）与会话 `507278aa`（分析窗口）中，此前的诊断主要聚焦在：
1. 外围执行器（`algo4`）和调试器（`algo5`）堆叠了过多人工补丁，与基线共享后稀释了差距；
2. 上下文各处截断（房间描述截断、候选动作列表截断）；
3. 认为“对人简单不代表对 9B 简单”，试图下调对 AppWorld / ScienceWorld 的性能预期。

这些外围问题固然存在，但它们全都回避了一个**最致命的核心黑盒**：**打开你们真实演化出来的技能库 JSON 文件，看看智能体自己写出来的“技能”以及执行时喂给 Actor 的 `[3. ACTION TEMPLATE]` 原文到底长什么样？**

当我们对照上一份报告总结的 **Claude / OpenAI / 《Agent Skills 橙皮书》工业级技能标准** 掀开这个黑盒时，发现了 **五大触目惊心的底层病根**。

---

## 二、 病根一：“写技能的技能”（`P3`/`P5`/`P6`）套用了 ALFWorld 紧身衣，把核心操作知识全部洗白成了空洞废话

在 [prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py) 中，负责撰写具体技能的 `P3_BUILD_L0_SYSTEM`（[L118-L145](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L118-L145)）、负责多轨迹归纳泛化技能的 `P5_SYNTH_MULTI_TRAJ_SYSTEM`（[L207-L243](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L207-L243)）以及增量精炼的 `P6_REFINE_OR_SPLIT_SYSTEM`（[L248-L261](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L248-L261)），完全是按照 ALFWorld（仅有 `take / put / open / go to / heat / cool / clean` 几个 5 词短句）设计的，直接违反了技能撰写的**自由度校准法则（Degrees of Freedom）**：

### 1. “每步 `<= 14 词` + 禁留应用名”逼出了毫无信息增量的常识口号
* **源码硬锁**：
  * `P3`（[L123](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L123)）与 `P6`（[L250](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L250)）强行规定：`step: short imperative action (<= 14 words)`，总步数 `2 to 4` 步；
  * `P5`（[L219](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L219)）甚至规定：`NEVER retain a single seed task's specific app name`；
  * 到了执行渲染期，[algo4_contract_executor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo4_contract_executor.py#L1143-L1182) 又对每一步再砍一刀：`_trim_words(..., max_words=14)`、`done_when` 砍到 `max_words=10`、`case_guards` 砍到 `max_words=10`！
* **真实恶果（以 AppWorld 实测生成的 L1 技能 `atom_L1:query_any_queryable_entity_21` 为例）**：
  ```text
  1. discover available API endpoints for the target app
  2. inspect the query endpoint documentation to verify parameters and response schema
  3. authenticate to the target app using stored credentials
  4. execute the query endpoint with the specific identifier for {obj}
  ```
  对照 Claude 与 OpenAI 的技能第一铁律——**“默认大模型很聪明，严禁写模型本就知道的通用常识（Writing the Obvious）”**！9B 模型天生就知道要先看文档、再登录、再调查询接口！它在 AppWorld 里真正卡死 40 步的原因是不知道**具体业务契约**（例如：`supervisor.show_account_passwords()` 返回的是 `list[dict]` 需按 `account_name` 匹配而非字典索引；购物车迁移必须透传行项目的 `quantity`；查邮件必须同时查 `inbox` 与 `outbox`）。而 `P3/P5` 的 14 词紧箍咒与去具体化清洗，把好不容易试错探明的 API 调用契约全部洗白，只留下了四句正确的废话！

### 2. 物理世界 5 占位符死锁（`{obj}`, `{tool}`, `{dest}`, `{loc}`, `{id}`）导致语义崩坏
* **源码硬锁**：`P3`（[L127](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L127)）与 `P5`（[L217](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L217)）强制规定全系统只能使用 `{obj}`, `{tool}`, `{dest}`, `{loc}`, `{id}` 五个物理空间搬运占位符，其他任何占位符（哪怕是 SW 里的 `<room>`）都会被 `pre_replay_zero_llm_screen` 直接拒收（见 `SW_v992` 日志：`step_0_unregistered_placeholder:<room>`）。
* **真实恶果**：在 AppWorld 和 SW 实验题中，真正跨变体变化的参数是服务名、筛选条件、测量属性、分支映射表。模型被逼把一切名词都往 `{obj}` 里塞，结果在 `atom_L1:query_any_queryable_entity_21` 中直接产出了语义完全崩坏的怪胎条件守卫（且在一个只读 `query` 技能里混入了单题聚餐 AA 制写操作）：
  ```python
  {'condition': "target object is '{obj}' or '{obj}' requiring {obj} creation",
   'branch_action': "invoke apis.venmo.payment_requests.create(description='Work Dinner', amount=calculated_share, note='Work Dinner')"}
  ```

---

## 三、 病根二（最致命代码 Bug）：执行渲染器把 `Exemplars` 代码模板改造成了“语法炸弹”与“过期脏数据注入器”！

如果 `procedure` 文字太抽象，执行器原本还可以靠 `[3. ACTION TEMPLATE]` 第一行置顶渲染的 `CMD:`（来自 `skill.exemplars` 的真实动作序列）来教 9B 怎么写代码或发指令。**但我实际运行你们的 `render_skill_contract_block()` 渲染线上真实技能库后，看到了极其震撼的灾难现场：**

### 1. 盲目字符串替换直接篡改了 AppWorld 的官方固定 API 名与 Python 变量语法！
在 [algo4_contract_executor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo4_contract_executor.py#L851-L927) 的 `_parameterize_exemplar_pattern` 中，第 `922–923` 行写了这样一段正则替换：
```python
for ov, nv in repl_pairs:
    s = re.sub(rf"(?<![a-z0-9]){re.escape(ov)}(?![a-z0-9])", nv, s, flags=re.I)
```
注意两个致命漏洞：
1. 在 Python 标识符中，下划线 `_` 连接着函数名（如 `add_song_to_playlist`、`show_song`、`song_id`），而 `(?<![a-z0-9])` **没有把 `_` 当作词内字符**！于是当原示例槽位 `ov="song"` 被替换为新子任务的 `nv`（例如 `"album"` 或范围格域名 `"audio_playlists_and_tracks_subset"`）时，正则**直接把不可变的官方 API 函数名和关键字参数名给篡改了**！
2. 当 `nv` 含有空格或加号 `+` 时，直接把 Python `for` 循环的变量名替换成了**100% 报 `SyntaxError` 的非法代码**！

**真实渲染铁证 1（直接取自 `AW_v991` 中 `atom_L1:create_any_content_enti_and_add_cont_60` 与 `filter_media_or_comm_48` 的实际渲染输出）**：
```python
# 原合法 API add_song_to_playlist 被正则暴力篡改成了根本不存在的假函数名！
# 且内部魔法标记 'verified_modifier_set' 被直接当成了新建歌单的标题字符串！
create_result = apis.spotify.create_playlist(access_token=access_token, title='verified_modifier_set')
for audio_playlists_and_tracks_subset_id in valid_audio_playlists_and_tracks_subset_ids:
    apis.spotify.add_audio_playlists_and_tracks_subset_to_playlist(...)

# 在 filter_media_or_comm_48 中甚至渲染出了带 '+' 号的非法 Python 循环变量与跨行 '->' 拼接乱码：
CMD: print(...) -> apis.spotify.play_music(access_token=token, text_messages_and_contacts+audio_playlists_and_tracks_subset_id=1)
for text_messages_and_contacts+audio_playlists_and_tracks_subset_id in [1, 2, 3, 4, 5, 6, 7]:
```
在 ScienceWorld 中同样未能幸免：`SW_v943` 的 `atom_L0:acquire_beaver_9` 因为 `baby beaver` 中的 `beaver` 被二次替换，直接渲染成了非法指令 **`CMD: pick up baby baby beaver`**！

### 2. `Exemplars` 逃过了凭据与数字脱敏检查，向 Actor 置顶投喂“过期死 Token、旧题硬编码 ID 与提前交卷自杀指令”！
系统的 `pre_replay_zero_llm_screen` 严格检查了 `procedure` 和 `pitfalls` 中不能有数字 ID 和 Token，却**漏掉了最终置顶喂给 Actor 的 `exemplars.key_action_seq`**！

**真实渲染铁证 2（直接取自 `AW_v991` 中 `atom_L1:delete_media_content_35` 的实际渲染输出）**：
```python
[3. ACTION TEMPLATE]
CMD: access_token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJwaG9uZSs4NTA2MDUxNTYzIiwiZXhwIjoxNjg0NDEyMDk4fQ.QvARzdbSokHwI73CiRsdnvbE23nJAIJNWrM_4C6rRiU'
text_msg_ids = [16804, 16812, 16802, 16808, 16810, 16800, 16806, 16798, 16794, 16796]
voice_msg_ids = [17028, 17036, 17038, 17042, 17040, 17026, 17030, 17034, 17024, 17032, 17044, 17022]
...
apis.supervisor.complete_task()
```
9B 执行器在做一个全新任务时，置顶看到的“标准动作模板”竟然是硬编码死的字符串 JWT、上一道题写死的 22 个短信 ID，以及末尾一句 `apis.supervisor.complete_task()`！这直接解释了为什么 **51.9% 的 L0 连回放都过不了**，以及为什么之前窗口百思不得其解地观察到“Actor 总是在中间阶段照抄旧凭据或提前调用 `complete_task()` 交卷自杀”！

---

## 四、 病根三（完全应验你的核心怀疑）：踩坑点（Pitfalls）管道遭遇“四重扼杀 + 跨环境假证据串台”，90%+ 技能是零踩坑点的光杆司令！

你特别提到：*“但是我说一些踩坑点，我感觉可能他在撰写的时候没有给他设置好”*。**实证统计结果与你的判断分毫不差！**

### 1. 三个真实演化库的 Pitfall 覆盖率惨状
| 真实演化技能库 | 原子技能总数 (`V_atom`) | **含非空 `pitfalls` 的原子技能数** | **原子踩坑点空置率** | 备注 |
| :--- | :---: | :---: | :---: | :--- |
| **`SW_v943_N51`**（51题 / 203条轨迹） | 31 | **`0 / 31 (0.0%)`** | **100% 全空！** | 3 个工作流的 `pitfalls` 也全为 `0`！ |
| **`AW_v991_N30`**（30题 / 163条轨迹） | 28 | **`2 / 28 (7.1%)`** | **92.9% 为空！** | 26 个原子技能没有任何防坑提示 |
| **`SW_v992_N12`**（12题 / 45条轨迹） | 22 | **`4 / 22 (18.2%)`** | **81.8% 为空！** | 3 个 L1 泛化技能的 `pitfalls` 全为 `0` (`[]`) |

明明训练期经历了上百次惨烈的失败与 M2 修复，为什么最终沉淀进技能库的踩坑点几乎是 0？根源在于代码中的**四重扼杀 + 一处荒诞串台**：

1. **第一重（源头提示词劝退 + 禁查令 + 16 词口号限制）**：
   * 在 [prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L322-L329) 的 `P7_DISTILL_PITFALL_SYSTEM` 中，上来先引导模型输出 `"needed": false`（认为只要正向步骤写了，失败就只是“一次性滑坡”，无需记录踩坑点）；
   * 更致命的是第 `327` 行明令：**`NEVER recommend unnecessary redundant inspection/verification steps!`**，且强限 `rule <= 16 words`！
   * 但在 SW（聚焦前必须先用温度计测温、先观察花盆亲本与子代表型）与 AW（提交前必须核查分页是否拉空、购物车 `quantity` 字段是否透传、`outbox` 是否漏查）中，**最核心的保命踩坑点恰恰就是前置核验（Inspection/Verification）与具体参数契约**！16 个词且禁写核验，直接把真正有价值的经验逼成了 `"Always inspect available API descriptions before calling any endpoint"` 这种毫无针对性的万金油口号。
2. **第二重（后置规则过滤与零数字断言误杀）**：
   * [algo7_refiner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo7_refiner.py#L299-L322) 的 `is_redundant_verify_pitfall` 与 `is_contradictory_procedure_pitfall` 会二次拦截带核查词或否定词的规则；
   * [algo5_m2_debugger.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo5_m2_debugger.py#L1940-L1942) 强行 `strip_instance_numbers_from_text` 并断言零数字残留——在 AppWorld 中，连 `409 Conflict`、`422 Unprocessable`、`page_index=0` 这类关键协议状态码都被迫抹除，导致模型无法写出精确的错误码分支规则！
3. **第三重（通道断流）**：
   * 在 [batch_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/batch_evolver.py#L1061-L1067) 的补缺路径中调用 `build_concrete_l0_skill` 时，第 `1066` 行直接硬传了 `None`（丢弃了 `pitfall`）；而当 L0 向 L1 晋升（`P5`）时，若探针本身未触发同阶段新失败，旧有的经验也极易在重新合成中被清空为 `"pitfalls": []`。
4. **第四重（荒诞的跨环境假套话串台）**：
   * 在 [algo6_m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo6_m1_evolver.py#L1340-L1351) 中，只要一个工作流阶段数 `>= 3` 且任务有过任何失败记录，代码竟然**不分环境硬编码塞入一条 ALFWorld 物理端盘子套话**，并把当前任务的失败轨迹 ID 强行挂上去冒充证据！
   * **真实库铁证**：在 `AW_v991` 删垃圾短信的工作流 `wf_L0:delete_phone_text_messages_and_voice_36` 和播歌工作流 `wf_L0:play_song_49` 里，躺着的头号 `pitfall` 居然是：
     > `"Keep holding the exact target item throughout intermediate transformation stages so the final stage receives it directly."`（在中间转换阶段一直把目标物品拿在手里，不要放进中间容器里！）
     在一个纯 Python API 编程环境里叮嘱智能体“把短信拿在手上别放进容器”，纯属制造认知噪声！

---

## 五、 病根四：“失败题前序阶段入库”缺乏全局因果可达性校验，把死胡同动作与幻觉动作当成标准技能入库投毒！

为了加速技能积累，V9.4 引入了“整题失败但前序阶段通过验收即可独立保存并通过 Gate S 入库”（`stage_verified_probes`）。这个初衷很好，但因为**局部阶段验收只看当前段字面，不看该动作是否把后续阶段锁死进死胡同**，直接在 ScienceWorld 库里种下了剧毒技能：

1. **真实毒药案例 A：教智能体“去厕所聚焦固定马桶里的水”来烧开水！**
   * 在 `SW_v992` 库中，烧水题 `sw::train::boil::var_0` 整题失败，但其 Stage 0 被提取并认证入库为 `atom_L0:focus_water_1`：
     ```python
     proc_steps: [
       {'step': 'activate sink', ...},
       {'step': 'open door to bathroom', ...},
       {'step': 'go to bathroom', ...},
       {'step': 'focus on substance in toilet', 'done_when': 'observation confirms agent is focused on the water'}
     ]
     ```
   * **为什么这是 100% 必死毒药？** 在 ScienceWorld 物理规则中，`focus on` 会将本局考核对象**永久锁定**在那团具体物质实例上；而马桶（`toilet`）是不可移动的固定设施！一旦 Stage 0 聚焦了马桶里的水，Stage 1 永远不可能把马桶搬到厨房炉灶或高炉上去加热烧开！结果这个死胡同切片在只测 Stage 0 的 Gate S 回放中轻松过关入库，导致后续所有找水/烧水变体只要复用 `focus_water_1`，开局就跑去厕所锁死马桶，整题 100% 暴毙！（这直接揭开了此前报告中“煮水探针连跑 4 次及相邻变体全部暴毙”的谜底！）
2. **真实毒药案例 B：教智能体“把空气（air）连到绿灯泡阳极上”！**
   * 在 `SW_v943` 库中，真实入库的电路技能 `atom_L0:connect_green_light_bulb_22` 正文只有一步：
     ```text
     CMD: connect air to anode in green light bulb
     1. connect air to anode in green light bulb
     ```
     昏庸的阶段核验器看到环境返回了连接反馈就判“电路连接阶段完成”，把这种荒谬绝伦的伪操作写进了正式技能库！
3. **真实毒药案例 C：把“读取信息（`read`）”泛化成了不可逆高危动作“`focus on`”！**
   * 在 `SW_v943` 库中，泛化技能 `atom_L1:read_entity_info_47`（名义上负责读食谱、查动物属性、查斜面信息）的 `procedure` 被压缩成了唯一一步：**`focus on {obj}`**（真正的 `read` / `examine` 动作在归纳中丢失，甚至其第一个示例 `recipe` 对应的动作序列竟然是 `['open door to outside']`）！此前诊断发现 SW 42 个首轮失败中有 **31 个死于盲目乱发 `focus on`**，殊不知你们自己的 L1 泛化技能就在教智能体用 `focus on` 代替 `read / examine`！

---

## 六、 病根五：为什么“逐步累积 $\rightarrow$ 学会 $\rightarrow$ 泛化 $\rightarrow$ 滚雪球提升”的正向飞轮彻底卡死？

你的第二个核心洞察非常深刻：*“我们方法流程应该是逐步累积技能、逐步学会、泛化并逐步让它提升”*。为什么现在训了 30~51 道题，到了开发集/测试集却几乎不命中（AW 30 道评测题中整工作流命中 **`0/30`**，23/30 道题完全零绑定直接退化回裸 ReAct）？

```mermaid
flowchart TD
    A["训练题通关沉淀 L0 原子与 wf_L0 工作流"] --> B["病灶 5.1: 单槽泛化 + 其余5槽死锁 FROZEN"]
    B --> C["Algo 2 检索比较: 非泛化槽要求字符串一字不差 EQ"]
    C --> D["新题换了任意筛选修饰词 (如 rating<4.2 / this year / 号码)"]
    D --> E["瞬间判为 DISJOINT (不相交拒绑!)"]
    
    A --> F["病灶 5.2: 工作流泛化长期挂起 (L1 Workflow = 0)"]
    F --> G["wf_L0 硬锁具体电话号码 3654328626 / 具体紫箱子"]
    G --> E
    
    E --> H["评测期 76.7% 题目触发 _eval_zero_hit_clean_fallback"]
    H --> I["技能库被整体旁路，退化为 0 技能裸奔 ReAct!"]
```

### 1. “操作骨架”与“任务特定业务筛选参数”未解耦，六槽全等门控一票否决了 80% 的本可复用技能！
* 在 [algo6_m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo6_m1_evolver.py#L2150) 中，L0 晋升 L1 时一次只放开 **1 个槽位**（如 `slot5.object`），其余 5 个槽位（`slot2.adverbial`、`slot4.obj_attr_pred`、`slot6.extra_constraint` 等）保持 `concrete` 冻结状态。
* 而在检索匹配器 [algo2_scope_comparator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo2_scope_comparator.py#L473-L484) 中，只要槽位不是 `domain_set`，**必须字符串完全相等（`EQ`），否则直接判 `DISJOINT` 拒绝绑定**！
* **为什么这在 ALFWorld 没爆雷，在 AW 和 SW 却彻底瘫痪？**
  * ALFWorld 的修饰词只有固定 3 个（`clean`, `hot`, `cool`），额外约束基本为空（`default_in_env`）。
  * 但在 AppWorld 和 ScienceWorld 中，**几乎每一道题都有独一无二的查询筛选条件被解析进了 `slot4` 或 `slot6.constr`**（例如训练题是 `constr="from 3654328626"`、`attr="most played"`，测试题变成 `constr="from 2023"`、`attr="rating < 4.2"`）！
  * 按理说，“分页拉取全量列表 $\rightarrow$ 按给定条件过滤 $\rightarrow$ 批量执行变更”是**100% 通用的程序化技能**，筛选条件只是传入函数的运行时参数（Parameter），根本不改变技能的适用能力边界（Scope）！结果系统把运行时参数焊死在了技能准入门槛上，只要换个筛选词就拒之门外！

### 2. 复合工作流（`V_wf`）100% 卡死在 `L0` 层，`L1` 泛化工作流数量为 `0`！
* 核查 `AW_v991_N30`、`SW_v943_N51`、`SW_v992_N12` 三个库的 `wf_by_level` 统计，**无一例外全部只有 `L0` 工作流，没有诞生哪怕 1 个 `L1` 泛化工作流**（日志中大量 `v90_natural_wf_deferred`）。
* 而 `L0` 工作流把单题的所有具体名词全锁死了（如 `wf_L0:delete_phone_text_messages_and_voice_36` 锁死了电话号码 `3654328626`；`wf_L0:move_plant_purple_box_17` 锁死了 `purple box`），除了复现训练原题自己，在开发集和测试集上**命中率天然趋近于 0**！

### 3. 范围格（Scope Lattice）在探针失败分裂后生成“怪兽拼接词”，反向污染执行目标！
* 当主动探索探针因为步数耗尽或把 `water` 代入“融化巧克力”而失败时，范围格将通过的子类名强行拼接成诸如 `"containers_vessels+simple_machines+phase_change_substances+2more_subset"` 的内部标识符。
* 更要命的是，`render_skill_contract_block` 在特定路径下竟将这类内部域名渲染进了 `[2. EXACT TARGET] OBJ:` 或 `procedure` 中，告诉 9B 执行器：`OBJ: "containers_vessels+simple_machines+..." (exact match only)`，直接把 9B 看懵！

---

## 七、 对标 Claude / OpenAI / 《橙皮书》标准的精准重塑方案

你们的**顶层科学故事（事件语义范围表征 + 先规划后生成 + 自底向上受控泛化 + 类 PyTorch 子函数超图 + M2 逆向归因沉淀 Pitfalls）非常硬核且完全正确**！不需要推翻重来，只需把底下**“写技能、存踩坑点、渲染模板与槽位解耦”**这四个齿轮按现代 Agent Skills 黄金标准重新校准，SW 和 AW 的性能飞轮就能真正转起来：

### 改造 1：重写技能生成提示词（`P3` / `P5` / `P6`），按“自由度校准”区分操作层代码骨架与逻辑层步骤
1. **彻底废除 `<= 14 words` 一刀切字数锁与 5 物理占位符锁死**：
   * 引入符合 Claude/OpenAI 标准的**结构化双层技能正文**：
     * **`procedure`（逻辑契约层，3~6 步）**：不仅写“做什么”，必须保留**关键机制动词、前置观察动作（如 SW 必须先 `examine`/`use thermometer` 获取读数判据再 `focus`）以及可观测的验收输出结构**；
     * **`action_skeleton`（可执行参数化骨架层，替代现在被正则乱改的原始 `exemplars`）**：由大模型在归纳技能时**显式编写干净的参数化代码/指令模板**（例如在 AW 中保留真实的 `apis.<app>.show_api_descriptions`、动态获取凭据模板、`while True: page_index` 标准分页骨架，并用语义清晰的 `<app_name>`、`<filter_condition>` 标注可变槽位），**彻底废除 `_parameterize_exemplar_pattern` 中会篡改官方 API 函数名的危险正则替换，并严禁原始未脱敏的旧题 JWT Token、硬编码数字 ID 列表和中间阶段的 `complete_task()` 进入模板**！

### 改造 2：重构“踩坑点（Pitfalls）”提炼与过滤管道，让 M2 的血泪教训 100% 转化为高价值护栏
1. **升级 `P7_DISTILL_PITFALL_SYSTEM`（对标《橙皮书》检查清单模式与 Claude “解释 Why”原则）**：
   * 只要某题经历了 **“首轮失败 $\rightarrow$ M2 定位救活成功”** 的正反对比轨迹，**强制提取 1 条结构化对比踩坑点**（取消轻易返回 `"needed": false` 的逃生门）；
   * **废除“禁写前置核验步骤”的错误禁令**！明确要求写出：`【触发场景】 + 【错误做法及后果（Why it fails）】 + 【正确可执行防错动作/必传字段检查】`（放宽至 35~45 词，允许保留协议状态码如 `409`/`422` 及参数字段名如 `quantity`/`page_index`，仅剥离任务私有的实体编号与用户隐私字面量）。
2. **立即删除 `algo6_m1_evolver.py:L1342-L1361` 中硬编码伪造证据的 ALFWorld 端盘子跨阶段套话**，让工作流跨阶段 Pitfall 100% 源自真实的跨阶段交接失败（如 AW 中漏传前一阶段查出的字段、SW 中提前 `focus` 不可移动容器内的物质导致下一阶段无法转移）。

### 改造 3：堵死“伪成功死胡同阶段”入库漏洞（升级阶段入库因果门禁）
* 对于**整题失败（`won=False`）**任务中的前序阶段切片：
  * 绝不允许仅凭单阶段字面观测（如在厕所马桶上 `focus water` 或 `connect air to anode`）就直接认证入库！
  * **硬规则**：失败题的前序阶段切片只能先进入**候选暂存池（Staging Pool）**；只有当它在后续某次完整通关轨迹（或前缀锁定救活通关轨迹 `env.won == True`）中被证实**确实通向全局终点而非死胡同**时，才允许转正入库！这一条改动即可瞬间清零 SW 中的“聚焦马桶水”与“拿空气接灯泡”毒药技能。

### 改造 4：解耦“能力作用域槽位（Capability Scope）”与“运行时筛选参数槽位（Runtime Filter Args）”，彻底激活滚雪球复用飞轮！
* 在六槽事件语义帧中明确切分两类槽位：
  1. **决定技能能不能干活的“能力槽位”**（`env_domain`、核心操作谓词 `predicate`、目标实体功能可供性类别 `affordance_category`、必需工具类别 `tool_type`）——参与 `Algo 2` 的范围包含判定；
  2. **仅作为函数入参传递的“运行时修饰/过滤约束槽位”**（如 `slot4.obj_attr_pred` 中的 `"rating < 4.2"` / `"most played"`、`slot6.extra_constraint` 中的 `"from 3654328626"` / `"this year"`）——在 L0 封装和 L1 晋升时**自动参数化为形式参数 `$param.filter_expr`**，在 `Algo 2` 检索时作为实参绑定（`bind_formal_params`）注入执行契约，而**绝不作为 `DISJOINT` 一票否决门槛**！
* 同步放开 `wf_L0 -> wf_L1` 的结构化参数提升（只要两个多阶段工作流调用的子技能拓扑骨架一致，无需昂贵的 50 步盲目探针，仅对形式参数化后的工作流跑已有验证题无提示回放即可晋升为 `wf_L1`）。这样在 AW 和 SW 中，学完 1~2 道“查列表 $\rightarrow$ 过滤 $\rightarrow$ 批处理更新”或“找容器装物质 $\rightarrow$ 聚焦容器内物质 $\rightarrow$ 移至加热/冷却设备等待相变”的任务后，同结构的后续数十道变体题就能**真正高比例命中工作流与原子技能，实现逐步累积、越学越强的正向自演化飞轮**！

---

## 八、 核心源码问题定位速查索引

为方便你直接核对或安排后续修复，本次查实的全部核心病灶精确源码位置汇总如下：

1. **技能步骤 14 词紧箍咒、禁留 App 名与 5 占位符硬锁**：[prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L118-L145)（`P3`）、[prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L207-L243)（`P5`）
2. **渲染期篡改 API 函数名的危险正则与二次截断**：[algo4_contract_executor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo4_contract_executor.py#L851-L928)（`_parameterize_exemplar_pattern`）、[L1138-L1222](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo4_contract_executor.py#L1138-L1222)（`render_skill_contract_block`）
3. **踩坑点源头劝退、禁写核验步与后置过滤误杀**：[prompts_v90.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/prompts_v90.py#L322-L329)（`P7_DISTILL_PITFALL_SYSTEM`）、[algo7_refiner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo7_refiner.py#L299-L322)（`is_redundant_verify_pitfall`）、[batch_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/batch_evolver.py#L1061-L1069)（漏传 `pitfall=None`）
4. **硬编码塞入 ALFWorld 物理持物套话并伪造证据绑定**：[algo6_m1_evolver.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo6_m1_evolver.py#L1340-L1361)
5. **非泛化修饰/约束槽字符串全等一票否决（阻断跨题复用）**：[algo2_scope_comparator.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/unified_core_v993/algo2_scope_comparator.py#L472-L484)
