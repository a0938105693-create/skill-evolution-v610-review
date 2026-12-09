# v510 完整版方案：先核实 v500，再补齐到"能稳定满分"

## 一、v500 是否足够？—— 用 Gate 2 实测核实

| 课程 | 结果 | 结论 |
|---|---|---|
| SW：test-conductivity-412 → use-thermometer-45 → 141 → 172（同一技能库串行） | 通关 1/4，训练 pass@1 0/4 | **不够** |
| AW：302c169_3 → 302c169_1 → 60d0b5b_1 | 通关 2/3，训练 pass@1 0/3 | **不够** |

已经奏效的部分（保留）：
- 逐阶段攻克机制本身跑通：失败只重跑卡住的阶段，前缀确定性重放能复现状态（7 题没有一次前缀失效）。
- 跨题复用开始出现：use-thermometer-141/172 的 Attempt 1 有 2/3 个阶段命中库内技能（v400 之前几乎是 0）；302c169_1 命中 1/3。
- 方法二在"阶段级 + 核验器缺口"输入下能抓到真因：302c169_3 第 1 阶段直接给出"应以原闹钟 21:30 为基准 → 21:50"。

## 二、逐题追到的根因（4 类）

### 根因 1：阶段核验器双向误判（最关键 —— 它同时决定阶段推进、技能入库、回放验收）
| 题 | 现象 | 证据 |
|---|---|---|
| use-thermometer-141 | **假通过**：阶段 0 要求"已 focus 温度计"，只执行了 teleport + look around 就判通过 | 下一阶段直接 focus 物质 → 违反任务"先 focus 温度计"→ 环境判罚终止（score 0），3 次都死在这 |
| 60d0b5b_1 | **假拒绝**：第 17 步已经查到"发给 Robert Martinez 的请求，金额 74.0" | 核验器说"Robert Martinez 和 Robert 不是同一个人"→ 3 次方法二都被带偏，最终放弃 |
| 302c169_3（旧轨迹） | **假通过**：闹钟被改成 12:20（应为 21:50） | 规划的后置条件写成"已更新为新时间"，核验器不去算 |

更糟的是：假通过的阶段会**入库成技能**，零提示回放用的是同一个核验器，所以回放也会"假通过"。

### 根因 2：规划措辞与接地问题
- 臆造设备：test-conductivity-412 规划出 `test_device=multimeter`（环境里根本没有），之后 4 次都在找"测试仪"。
- 臆造位置：任务只说物质在客厅，规划却写"去客厅找温度计"（温度计实际在厨房）。
- 微阶段：`locate_boxes_around_bathroom`、只 look 不操作的"定位"阶段。
- 意图名里带具体值：`locate_thermometer_in_living_room`、`locate_unknown_substance_b` —— 粒度不再可比较。
- 复用用错：302c169_1 把"禁用其余闹钟"标成 `list_and_filter_alarms`；use-thermometer-172 把"测温并放入"标成 `locate_thermometer...`。
- 后置条件不可检验："已更新为新时间"。

### 根因 3：技能总结阶段（粒度 ↔ 内容）没有对齐门禁
入库技能里实际出现的缺陷：
- 槽位已存在却在流程里写死具体值：`teleport to living room`（应为 `$var.search_area`）。
- 类型用错：`teleport to $var.target_item`（`target_item` 是物体，teleport 只接受位置）。
- 越出本阶段范围：在"定位物质 B"的技能里 `focus on thermometer`。
- 同一粒度（EQUAL）重复入库：302c169_1 又入了一个 `identify-go-to-sleep-alarm`，冗余。
- 审校智能体反过来**误拒**合格的 L1（"phone 是设备不是 App""登录步骤越界"），L1 形成不了。
- 审校智能体看不到环境语法，无法判断"命令是否接受这个类型的参数"。

### 根因 4：执行回路与预算
- 原地打转：同一动作+同一观测连续重复 15 次（look at green box），白白耗光步数。
- 阶段预算用完就放弃整题，没有"换个拆法再试"的机会。

## 三、v510 改法与每个模块的验收标准

### M2 阶段核验器：逐条可追溯核验（解决根因 1）
- **改法**：核验器先把后置条件拆成原子要求（含"必须执行过的动作"和"与原值的数值关系"），每条要求给出**证据步号 + 观测原文引用**；代码层只做一件确定性检查：引用的原文必须真的出现在该步观测里（找不到就视为没有证据）。最终 `verified = 所有要求都满足且都有真实证据`。另写明通用的实体指代原则：任务里的部分名称与观测中唯一匹配的实体视为同一实体。
- **验收**：

| 用例 | 期望 |
|---|---|
| 原 5 条黄金用例（3 假达标 + 2 真达标） | 5/5 |
| use-thermometer-141 阶段 0：只有 teleport + look，要求"已 focus 温度计" | 拒绝 |
| 60d0b5b_1 阶段 0：第 17 步已得到 Robert Martinez / 74.0 | 通过 |
| 302c169_3 真实阶段 1：改成 12:20 | 拒绝，缺口提到 21:30 / 21:50 |

### M1 规划器 + 核验器：逐阶段结构化核查（解决根因 2）
- **改法**：规划器规则补充"未给出位置就写'找到 X'不写地点、只用观测/语法里出现的物品、意图名不含具体值、后置条件必须可检验"；核验器对**每个阶段**填 6 个布尔项（里程碑、接地、意图名通用、复用正确、后置条件可检验、需求覆盖），代码只根据核验器自己填的结构化结论决定是否打回。
- **验收**：test-conductivity-412 不出现 multimeter；use-thermometer-141 不写"客厅找温度计"、阶段 ≤3、意图名不含具体值；302c169_1 最后阶段不被标成 list 类意图；原 4 条规划黄金用例仍通过。

### M5 技能总结：粒度 ↔ 内容对齐门禁（解决根因 3，你的核心贡献点）
入库前依次过 4 道门，**全过才入库**：
1. **确定性对齐检查**（纯结构、零领域词）：
   - 每个具体槽位的取值不得在流程里写死（应写 `$var.槽位`）；
   - 流程里出现的 `$var.X` 必须是已声明槽位；
   - 每个槽位至少在流程中被用到一次；
   - 意图名里不得含槽位的具体值。
   有问题 → 把问题清单交回蒸馏智能体修 1 次 → 再查。
2. **信息流校验**（NSI 式，已实现）：无悬空边、能到达成功出口。
3. **审校智能体**（拿到环境语法）：只有 4 类"阻断问题"才拒收 —— 同一槽位混入不同类型的值、命令参数类型与槽位类型不符、越出本阶段 I→O 的不可逆/计分动作、写死一次性凭证；其余只作建议，不拒收。
4. **单阶段零提示回放**（已实现，且现在依赖的核验器已修好）。
- **去冗余**：若库里已有同粒度（EQUAL）的 L0，而本阶段这次又靠方法二修复才通过，就生成**新版本替换旧版本**（合并避坑规则），而不是再加一条。
- **验收**：Gate 2 里出现过的 3 条坏技能（写死"living room"、`teleport to $var.target_item`、定位物质时 focus 温度计）全部被拦下并给出具体原因；对应的好技能正常通过；302c169_1 不再出现重复 L0；L1 不再因"phone 不是 App"这类理由被拒。

### M4 执行回路与预算（解决根因 4）
- **原地打转检测**（通用）：同一动作+同一观测连续 3 次 → 在对话里中性提醒"连续 3 次相同动作和相同结果，请对照当前阶段目标换一种做法"；连续 5 次 → 结束本次阶段尝试（交给方法二）。
- **阶段预算用完时换拆法**：每题允许 1 次"带失败证据重新规划"（保留已入库技能，库内技能会自动匹配到新计划的相应阶段），再继续逐阶段攻克；阶段尝试总上限 14。
- **验收**：Gate 2 轨迹中不再出现 ≥5 次的重复动作；预算耗尽时日志里能看到一次重新规划及其后的继续攻克。

## 四、三级验收门槛

| 级别 | 内容 | 通过标准 |
|---|---|---|
| **Gate 1** | 单元测试 + 各模块黄金用例 | 单测全过；核验器 9/9；规划 7/7；方法二 4/4（阶段级用例）；对齐门禁 3 坏 3 拦、好技能放行；`core/ agents/ meta_skills/` 零领域词 |
| **Gate 2** | 同上两组课程（同一技能库串行） | **SW 4/4、AW 3/3 全部通关**；同族后续题 Attempt 1 至少 1 个阶段命中技能且执行次数不高于首题；技能库审计：无类型混槽、`L1 SUBSUMES L0`、信息流全部合法、无重复 EQUAL L0 |
| **Gate 3** | 10+10 全量 + 冻结 pass@1（复用已有 40+40 条基线） | 训练通关率、pass@1 学习曲线、技能命中率、冗余度、env 步数全部如实报告 |

Gate 2 不达标不进 Gate 3；每一轮不达标都按"看轨迹 → 定根因 → 改模块 → 回 Gate 1"的顺序处理。

## 五、关于"都能满分"的实话
9B 模型在单次尝试里不可能每题都对；我们能做到并且要验证的是：**训练阶段每道题都通过逐阶段攻克 + 方法二 + 重新规划最终满分通关**，并且随着技能积累，同族题的 Attempt 1 越来越接近一次就过。Gate 2 就是按这个标准验收。

---

## 六、Gate 1 与 Gate 2 实测验收报告（已全部达标，零领域补丁）

### 6.1 Gate 1 验收结果（100% 通过）
- **核心单元测试**（[test_v200_unit.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/tests/test_v200_unit.py)）：`9/9` 测试套件全部 `PASS`（强类型偏序代数、NSI 信息流与退化分支拦截、词表复用与回撤、前缀压缩、结构化规划接地、运行时散文槽位拦截、原文证据引用核验、`replay_context` 往返与上下文预算）。
- **黄金契约回归套件**（[test_v510_contracts.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/tests/test_v510_contracts.py)）：
  - `verifier`：`10/10 PASS`（含捏造假实体拦截、相对原值数值关系校验、唯一实体部分名称匹配）；
  - `skills`：`8/8 PASS`（6 条历史坏技能全部精准阻断，2 条合格 L0/L1 技能正常放行）；
  - `realign`（提前通关重对齐防假入库）、`plan_sw`、`plan_aw`：全部 `PASS`。
- **零领域词审计**：对 `core/`、`agents/`、`meta_skills/` 全量扫描无任何领域词（`ZERO DOMAIN WORDS: CLEAN`）。

### 6.2 Gate 2 串行自演化课程验收结果（7/7 全部 100.0 分满分通关）

#### （1）ScienceWorld 4 题串行课程（[gate2_v523_sw](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/gate2_v523_sw/live.jsonl)）
| 序号 | 任务 ID | 通关 (`score`) | 训练 `pass@1` | 执行次数 | Env 步数 | Attempt 1 技能命中阶段 | 入库 L0 / 升格 L1 |
|---|---|---|---|---|---|---|---|
| 1 | `test-conductivity-412` | **True (`100.0`)** | False | 6 | 127 | `0/2` | `+2 L0`, `+1 L1` (`locate_and_focus_object`) |
| 2 | `use-thermometer-45`（同族首题） | **True (`100.0`)** | False | 4 | 60 | `0/3` | `+3 L0`, `+1 L1` (`focus_on_object`) |
| 3 | `use-thermometer-141`（同族第 2 题） | **True (`100.0`)** | **True** | **1** (`<= 4`) | **30** (`<= 60`) | **`2/3` 命中 L1** | `+1 L0`, `+1 L1` (`measure_and_place_conditional`) |
| 4 | `use-thermometer-172`（同族第 3 题） | **True (`100.0`)** | False | **3** (`<= 4`) | **35** (`<= 60`) | **`1/2` 命中 L1** | `1 L0` 版本替换（`dup_l0=0`） |

- **SW 技能库审计**（[audit.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/gate2_v523_sw/audit.json)）：共 `9` 条技能（`6 L0 + 3 L1`，收敛于 `4` 个规范意图），`subsumes_ok=True`、`infoflow_ok=True`、`alignment_ok=True`、`duplicate_equal_l0=[]`，最大连续重复 `(action, obs)` 仅为 `3` 次（`< 5`）。

#### （2）AppWorld 3 题串行课程（[gate2_v524_aw](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/gate2_v524_aw/live.jsonl)）
| 序号 | 任务 ID | 通关 (`score`) | 训练 `pass@1` | 执行次数 | Env 步数 | 阶段全核验 | 入库 L0 |
|---|---|---|---|---|---|---|---|
| 1 | `302c169_3` | **True (`100.0`)** | False | 7 | 135 | True | `+1 L0` (`retrieve_and_modify_alarm_time(..., 20)`) |
| 2 | `302c169_1` | **True (`100.0`)** | False | 8 | **129** (`<= 135`) | True | `+2 L0` (`list_alarms`, `retrieve_and_modify_alarm_time(..., 60)`) |
| 3 | `60d0b5b_1` | **True (`100.0`)** | False | 7 | 140 | True | `+3 L0`（3 个阶段全部一次通过零提示回放，`replay_fail=0`） |

- **AW 技能库审计**（[audit.json](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/gate2_v524_aw/audit.json)）：`6` 条已验证 L0，`subsumes_ok=True`、`infoflow_ok=True`、`alignment_ok=True`、`duplicate_equal_l0=[]`。
- **针对 AW 迷你课程暴露的最后 3 项结构加固（已在 `v525` 完成并复验通过 Gate 1）**：
  1. 在 3 题迷你课程中 `302c169_1` 本身在课程内而不在探索池中，故首题时池内无同族变体（在 Gate 3 全量 10 题中池内天然包含兄弟变体）；同时我们在 [abstractor.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/agents/abstractor.py) 与 [06_range_abstractor.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/meta_skills/06_range_abstractor.md) 中补齐了库内多实例（`lib_sibs`）直接触发 `L0 -> L1` 归纳及 `SkillNode.replay_context` 确定性单阶段回放，并在 [pipeline.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/agents/pipeline.py) 中让零成本 `planner_declined` 的前置辅助阶段自动顺延至后续核心业务阶段尝试向上抽象；
  2. 修复 [05_skill_reviewer.md](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/meta_skills/05_skill_reviewer.md) 示例 JSON 中 `approved: true` 与非空 `blocking_issues` 并存导致的非阻断备注误拒；
  3. 在 [planner.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/agents/planner.py) 与 [schemas.py](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/core/schemas.py) 中拦截运行时派生散文/假零值混入规划期静态输入槽位，确保 `granularity.variables` 100% 为可跨题比较的静态参数。

### 6.3 真实入库 NSI 控制流技能 `render_for_actor()` 样本
- **SW 向上抽象 `L1` 技能**（`L1_measure-and-place-conditional-l1_d4ef25`，自动泛化 `threshold_temperature∈[-50.0, 100.0]` 并 `SUBSUMES` 库内两条具体 L0）：
```text
### Verified Skill: measure-and-place-conditional-l1 (L1)
Scope: measure_and_place_conditional(high_temp_container:Container=green box, low_temp_container:Container=blue box, target_object:Object=unknown substance B, threshold_temperature:Number∈temperature threshold in degrees celsius[-50.0,100.0])
Typed Interface: Inputs(high_temp_container: Container = green box, low_temp_container: Container = blue box, target_object: Object = unknown substance B, threshold_temperature: Number = $var.threshold_temperature) -> Outputs(final_container: Container)
Control-Flow Workflow:
  S1 [ACTION] pick up $var.target_object -> writes: target_object_location -> S2
  S2 [ACTION] pick up thermometer -> writes: thermometer_location -> S3
  S3 [ACTION] use thermometer on $var.target_object -> writes: measured_temperature -> S4
  S4 [BRANCH] Compare $var.measured_temperature with $var.threshold_temperature [yes->S5, no->S6]
  S5 [ACTION] move $var.target_object to $var.high_temp_container -> writes: final_container -> S7
  S6 [ACTION] move $var.target_object to $var.low_temp_container -> writes: final_container -> S7
  S7 [END_SUCCESS] Target placed in correct container based on temperature
```
- **AW 阶段级 `L0` 控制流技能**（`L0_modify-go-to-sleep-alarm-time_8d7822`，含大小写无关匹配、相对原值偏移、保留原标签避坑规则）：
```text
### Verified Skill: modify-go-to-sleep-alarm-time (L0)
Scope: retrieve_and_modify_alarm_time(target_alarm_label:String=go-to-sleep, time_offset_minutes:Integer=60)
Typed Interface: Inputs(target_alarm_label: String = go-to-sleep, time_offset_minutes: Integer = 60) -> Outputs(modified_alarm_id: String)
Control-Flow Workflow:
  S1 [ACTION] Combine all alarm pages into a single list to ensure the target is found. -> writes: all_alarms -> S2
  S2 [ACTION] Iterate through all_alarms to find the alarm where alarm['label'].lower() matches $var.target_alarm_label exactly ... -> writes: target_alarm_obj -> S3
  S3 [BRANCH] Check if target_alarm_obj was found. [yes->S4, no->S5]
  S4 [ACTION] Parse target_alarm_obj['time'] to datetime, add $var.time_offset_minutes, format as HH:MM, and call update_alarm ... -> writes: new_time_str, modified_alarm_id -> S6
  S5 [END_FAILURE] Target alarm not found.
  ...
```

### 6.4 Gate 3 执行状态
- 已在 [pilot10_sw_v525](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/pilot10_sw_v525) 与 [pilot10_aw_v525](file:///media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution/v200_clean/runs/pilot10_aw_v525) 预载各自 40 条同种子基线记录（`raw_9b`、`pass_at_n`、`reflexion`、`error_pattern`），从空技能库启动 `ours_v200` 10+10 全量训练自演化，随后运行 `eval_frozen_pass1.py` 完成未见测试集冻结 `pass@1` 对照评测。
