# 06. 真实执行轨迹深度解剖报告（12 Real Execution Traces Analysis）

> **审计范围**：直接从只读原始运行目录 `v200_clean/runs/*/traces/*_ours.json` 与 `live.jsonl` 完整追踪 **12 条真实执行轨迹（`T01`–`T12`，超过 Phase 0 最低 10 条要求）**，全面覆盖：**失败、高成本通关但 `L0+=0`、成功复用与无回归覆盖、成功蒸馏 3 L0 + 1 L1、上游回滚、提前/蒙对通关污染技能库、以及冻结测试负迁移**。
> **证据来源**：`steps/3396/output.txt`、`steps/3420/output.txt`、`steps/3448/output.txt`（全部直接提取自原始 JSON，未依赖历史二手报告）。

---

## 1. 12 条真实执行轨迹总览表

| 编号 | 实验运行 | 任务 ID | 类别标签 | 结果 (`won / score`) | 轮次 / 总步数 / 耗时 | `plan_verified` | `admitted_l0` / `replay_fail` | `L1` / `superseded` | M2 次数 (`audit_ok=False`) |
| :-: | :--- | :--- | :--- | :---: | :---: | :-: | :---: | :---: | :---: |
| **T01** | `pilot10_sw_v610` | `grow-fruit-53` | 失败 / 规划+M2 死锁 | `False / 23.0` | `32 / 365 / 2518s` | **False** | `2 / 2` | `1 (畸形) / 0` | `21 (0)` |
| **T02** | `pilot10_sw_v610` | `test-conductivity-unknown-262` | 26 轮蒙对通关 / `L0+=0` | `True / 100.0` | `26 / 452 / 3711s` | True | `0 / 1` | `0 / 0` | `19 (4)` |
| **T03** | `pilot10_aw_v600` | `302c169_3` | 上游回滚通关 / `L0+=0` | `True / 100.0` | `7 / 140 / 1856s` | True | `0 / 2` | `0 / 0` | `4 (0)` |
| **T04** | `pilot10_aw_v600` | `60d0b5b_1` | 15 轮震荡失败 | `False / 85.71` | `15 / 362 / 2988s` | **False** | `1 / 2` | `0 / 0` | `9 (1)` |
| **T05** | `pilot10_aw_v610` | `60d0b5b_1` | 4 轮通关 / 密码泄露 / `L0+=0` | `True / 100.0` | `4 / 80 / 633s` | **False** | `0 / 2` | `0 / 0` | `2 (0)` |
| **T06** | `pilot10_aw_v600` | `07b42fd_1` | 通关 + 3 L0 + 1 L1（均带缺陷） | `True / 100.0` | `7 / 124 / 1834s` | **False** | `3 / 0` | `1 / 0` | `4 (1)` |
| **T07** | `pilot10_sw_v600` | `test-conductivity-412` | 3 轮通关 / 1 L0 + 1 L1 | `True / 100.0` | `3 / 64 / 651s` | True | `1 / 1` | `1 / 0` | `1 (0)` |
| **T08** | `pilot10_sw_v600` | `find-animal-0` | 通关 + 硬编码房间 L0 | `True / 100.0` | `5 / 105 / 555s` | **False** | `2 / 0` | `0 (回放拒) / 0` | `3 (0)` |
| **T09** | `pilot10_sw_v600` | `lifespan-52` | 11 轮通关 / 阶段无证据 | `True / 100.0` | `11 / 83 / 950s` | **False** | `1 / 0` | `0 / 0` | `7 (3)` |
| **T10** | `pilot10_sw_v610` | `use-thermometer-141` | 复用 + **无回归覆盖旧 L0** | `True / 100.0` | `4 / 48 / 448s` | True | `2 / 0` | `1 / 1` | `1 (1)` |
| **T11** | `pilot10_aw_v525` | `e3d6c94_3` | 15 轮失败 / 分页+过滤反复错 | `False / 88.89` | `15 / 238 / 2335s` | **False** | `1 / 1` | `0 / 0` | `8 (0)` |
| **T12** | `pilot10_sw_v525` | `measure-melting-point-99` | 蒙对通关 / **未测温入库 L1** | `True / 100.0` | `5 / 21 / 176s` | **False** | `2 / 0` | `1 / 0` | `2 (0)` |

> **跨轨迹统计发现**：
> - **8 / 12 (66.7%)** 轨迹在 `plan.verified_chaining == False` 下直接运行（`M1-08`）；
> - **10 次**明确出现 Role 4.4 `audit_ok == False`（`T02×4, T09×3, T04×1, T06×1, T10×1`），**100% 未被拦截**而是继续带拒修步骤执行（`M2-06`）。

---

## 2. 重点案例逐案原始轨迹解剖（覆盖 §3.11 全部 5 案 + 7 扩展案）

### T01 (`SW v610 grow-fruit-53`) — 为什么 32 轮（42 分钟）仍失败在 23.0 分？
- **原始证据** (`steps/3396/output.txt [L7-L18]`):
  - 3 次规划修订后，`plan.verified_chaining = False`（`notes="stage 3 ('wait()') has empty granularity.variables"`），仍直接投入执行。
  - Replan #2 生成的 5 个阶段为：`[0] retrieve-banana-seeds -> [1] plant-seeds-in-pots -> [2] activate-bee-hive -> [3] wait-for-growth -> [4] verify-banana-plant (examine_obj)`。
  - **四重连环根因**：(1) 规划器受限于少阶段偏好与领域机制盲区，完全漏掉 **取土 (`soil`)、浇水 (`water`)、多盆种植 (`several plants`)** 及终局 **`focus on` 成熟果实**（错写成 `examine_obj`）；(2) 受 `codex_sw_system_prompt.md:L5` “所有容器已打开”误导，臆造了物理上不可执行的 `activate-bee-hive`（初始观测明写 `door is closed`）；(3) Stage 2 反复报错 `"The bee hive is not something that can be activated"`，但因 `M2-01` 仅盲轨 Role 4.1 有 `plan_revision_needed` 权限、看见报错的 Role 4.3 无权触发重规划，导致在死路 Stage 2 上空耗 7 轮直至触发 `stop_reason='stage 2 exhausted its Method-2 budget after 2 replan(s)'`；(4) 整题失败后，Stage 0/1 的 L0 直接进入正式库（无 `PROVISIONAL` 隔离），且 Stage 1 立即与 `find-animal-0` 合流出畸形 `L1_plant-object-in-container_8252c3`（`source_entity: any seed entity [animal, banana seed]`）！

### T02 (`SW v610 test-conductivity-unknown-262`) — **重大新发现：26 轮 100 分竟是未接线的蒙对通关！**
- **原始证据** (`steps/3420/output.txt [L43-L60]`, `steps/3396/output.txt [L20-L31]`):
  - **打破原有误判**：此前猜测“SW 262 已经摸清极性接线语法、只是回放偶然丢分”。直接核查第 26 轮（唯一 `won=True, score=100.0` 轮次）的 17 步原文发现：
    - Step 4: `connect unknown substance M to battery` -> `'Connections must specify specific points of contact on polarized electrical components...'`（报错！）
    - Step 5–8: `use` -> `No known action matches`；`use unknown substance M on battery` -> `I'm not sure how to use...`（报错！）
    - Step 10–14: `connect unknown substance M to battery`（再次报错！）、`connect unknown substance M to blue light bulb`（报错！）、`move unknown substance M to blue light bulb`（报错！）、`use unknown substance M on blue light bulb`（报错！）
    - Step 17: **`move unknown substance M to blue box` -> `score = 100.0`！**
  - **真相**：第 26 轮**全程从未接通任何有效电路**！只是在连续 12 步语法报错后，第 17 步二选一（`blue box` vs `orange box`）**恰好蒙对了 `blue box`**！
  - **直接解释**：(1) 为什么耗时 26 轮 / 452 步 / 62 分钟？因为缺乏 `DeterministicTrajectoryFactExtractor`（`M2-02`）跨轮记录已证伪动作表、4 次 `audit_ok=False` 拒修未拦截（`M2-06`）、且 `sw_env.is_error_observation` 漏检 `"Connections must specify..."` 与 `"That can't be moved there."`（Probe 8）；(2) 为什么 100 分却 `L0+=0`？因为从一条**没有合法电路测试过程**的蒙对轨迹蒸馏出的 Stage 1 技能无法靠合法接线逻辑复现，在单阶段零提示回放时仅得 `0.0` 分（12 步）被回放门禁拒绝！

### T03 (`AW v600 302c169_3`) — 为什么 100 分通关却 `L0+=0`？
- **原始证据** (`steps/3396/output.txt [L33-L44]`, `steps/3448/output.txt [L6-L19]`):
  - 7 轮 140 步通关（第 3 轮曾通过 Stage 0 后在 Stage 1 失败，M2 #2 正确触发上游回滚到 Stage 0 修正了闹钟计算基值错误，第 7 轮 18 步拿下 100.0 分）。
  - **为什么 `L0+=0`？** 查看 `replay_failures`（两条全被拒）：
    1. Stage 0 (`identify-and-modify-sleep-alarm`)：被 `check_granularity_alignment` 静态拒绝（`replay_steps=0`），原因：`"slot 'target_alarm_name' is declared but never used as $var.target_alarm_name in the workflow"`, `"slot 'time_offset_minutes' is declared but never used as $var.time_offset_minutes"`——蒸馏器把任务常量硬编码在工作流里且 `_auto_parameterize_slots` 未命中（例如 20 分钟被写成直接算好的 `21:50`）。
    2. Stage 1 (`disable-other-alarms`)：通过了静态质检，但在零提示回放时只得 `87.5` 分（19 步）——遗漏分页尾页中的 1 个闹钟（且因无 `compact_replay_actions`，Stage 0 的冗余报错/文档步挤占了回放上下文）。

### T04 & T05 (`AW v600 vs v610 60d0b5b_1`) — 为什么 v610 4 轮 100 分仍 `L0+=0` 且泄露明文密码？
- **原始证据** (`steps/3396/output.txt [L46-L70]`, `steps/3420/output.txt [L62-L68]`):
  - `T04 (v600)` 15 轮失败在 `85.71` 分，因为 `plan.verified_chaining=False`（Stage 2 携带非法运行时槽位 `amount='last_payment_amount'`）且在 `complete_task` / 分页参数间反复震荡。
  - `T05 (v610)` 凭借 `verified_task_rules` + `tried_hypotheses` 将轮次压缩至 **4 轮 80 步拿下 100.0 分**，但暴露出 3 个严重缺陷：
    1. **未验证计划放行直接导致 `L0+=0`**：`plan.verified_chaining=False` 已明文告警 `"stage 1 slot 'refund_amount:Float' has runtime-derived description 'last_request_amount'"`，但 `pipeline.py` 照常执行；通关后蒸馏 Stage 1 时被 `check_granularity_alignment` 用完全相同的理由拦截（`replay_steps=0`）；同时 Stage 0 声明的 `target_contact_name` 与 `payment_app` 未在工作流中作为 `$var.` 引用，也被静态拦截（`replay_steps=0`）！
    2. **明文凭据安全泄露**：`M2 #1` 的 `verified_discoveries` 原文落盘了 **`The Venmo password for the supervisor account is ]^JbJnD.`**（`steps/3420/output.txt [L64]`），缺少程序化敏感凭据脱敏门禁（`M2-07`）。

### T06 (`AW v600 07b42fd_1`) — 为什么产出了 3 L0 + 1 L1，但全部不可靠？
- **原始证据** (`steps/3396/output.txt [L72-L83]`, `steps/3448/output.txt [L21-L34]`, `steps/3404/output.txt [L64-L135]`):
  - 7 轮 124 步拿下 100.0 分，产出 3 条 L0 + 1 条 L1，但逐项查验原文暴露出严重质量坍塌：
    1. 初始计划 `plan.verified_chaining=False`（已告警 `artist_list` 槽位违规），被放行导致假具体值 `artist_list=artist_list` 与 `qualified_artists=qualified_artists` 流入正式 L0 和 L1；
    2. 通关轮（Attempt #7）的 Stage 0/1 仅 `print(...)` 没存变量，导致 Stage 2 Step 5 报 `NameError`，被迫在 Step 6–7 重抓全页并硬编码过滤 `'classical'` & `>= 22`，随后被原样蒸馏进 `L0_follow-qualified-artists_535800`（还附带无限自环 `S5 -> S5` 与未声明 `current_artist_id`）；
    3. Stage 0 的 `L0_retrieve-spotify-artists_999efa` 被 `_auto_parameterize_slots` 破坏为 `${$var.spotify_app}` 且 `S2 [body->S1]` 跳回 `page_index=0`；
    4. 产出的 `L1_filter-artists-by-min-followers-range_6c2357` 仅在相邻整数 `[22, 23]`（`07b42fd_1` 与 `07b42fd_2`）测试，0 负向/边界探针，远不足以证明其声明范围可靠。

### T07–T12（其余 6 条真实轨迹关键证据摘要）
- **T07 (`SW v600 test-conductivity-412`, 3 轮 100.0)**：Stage 0 蒸馏成功并生成 `L1_locate-and-focus-object-in-scienceworld_877752`，但同时把 `target_entity` 与 `target_location` 放宽为 `range`（仅 2 对角点验证）；Stage 1 通关时 29 步、零提示回放 30 步超时仅得 `60.0` 分（`replay_failures`）。
- **T08 (`SW v600 find-animal-0`, 5 轮 100.0)**：`plan.verified_chaining=False`（Stage 0 缺 `target_location`），入库的 2 条 L0 均带 `HARDCODED_TELEPORT_ROOM`；尝试抽象 L1 时在 base 题回放 30 步失败被拒（`base=False, siblings=2/2`）。
- **T09 (`SW v600 lifespan-52`, 11 轮 100.0)**：`plan.verified_chaining=False`（Stage 1/2 意图非法且含 `shortest_lifespan_animal` 具体值）；M2 发生 **3 次 `audit_ok=False`** 均未拦截；最终虽然整题 100.0，但 Stage 1 拿不出可核验观测证据，以 `stop_reason='task solved; stage 1 has no observable evidence'` 提前停止。
- **T10 (`SW v610 use-thermometer-141`, 4 轮 100.0)**：Stage 1 复用 L1 成功，Stage 0 经 M2 #1（**明确 `audit_ok=False`**，但被拒修复仍被放行！）后入库 `L0_focus-on-thermometer_729c57`，**直接物理删除旧 L0 `24f9c4` 且 0 历史回放 `use-thermometer-45`**（实锤违背零退化 `LC-02/LC-03`），新 L0 还硬编码了 `Precondition (I): Agent is in the bedroom.`。
- **T11 (`AW v525 e3d6c94_3`, 15 轮失败 88.89)**：`plan.verified_chaining=False`（Stage 0 `get_datetime_year()` 变量集为空）；M2 耗费 8 轮，直到 M2 #6 才回滚 Stage 1 修正 `release_year` 字段名错误，随后 M2 #8 才发现分页遗漏，耗尽 15 轮总预算，暴露缺失确定性跨轮事实提取器（`M2-02`）与分页完备性检查（`M1-09`）。
- **T12 (`SW v525 measure-melting-point-99`, 5 轮 100.0)**：**另一项重大新发现**——查看 Attempt #5 的 6 步原文（`steps/3448/output.txt [L55-L62]`）：`teleport to kitchen -> focus on thermometer -> look around -> look at metal pot -> focus on mercury -> focus on blue box` -> `score=100.0`！全程**从未用温度计测量水银温度**，纯靠蒙对 `blue box` 拿了 100.0 分，却成功入库 `L0_measure-temperature-and-conditionally-place_30b4b2` 并合并生成正式 `L1_measure-temperature-and-conditionally-place-l1_4644b0`！

---

## 3. 对总指令 §3.11 四个核心科研问题的实证回答

1. **为什么有些任务可以完成（100 分），却无法产生技能（`L0+=0`）？**（`VERIFIED`）
   - 存在三大已证实机制：(a) **蒙对通关伪成功**（`T02 SW 262` 从未合法接线、第 17 步蒙中 `blue box`，无法通过合法技能回放）；(b) **带病规划放行后在蒸馏阶段秋后算账**（`T05 AW 60d0b5b_1` 放行含运行时占位槽位 `refund_amount='last_request_amount'` 的 `plan_verified=False` 计划，通关后被 `check_granularity_alignment` 0 步拒收）；(c) **参数化/上下文泄漏导致蒸馏质量不达标**（`T03 AW 302c169_3` Stage 0 未将常量转为 `$var.` 被拒、Stage 1 回放漏分页仅 87.5 分被拒）。
2. **为什么有些任务产生了 L1，却还不能证明其声明范围充分可靠？**（`VERIFIED`）
   - 三大机制叠加：(a) **最小样本夸大声明**：仅在 2 个相邻点（`[22, 23]`，`T06`）或 2 个对角点（`[metal pot/kitchen, aluminum foil/living room]`，`T07`）做正向测试、**0 负向/边界探针**，就声明覆盖整类 `Integer` 或 `Object`；(b) **同类型无条件 `SUBSUMES`（`M1-02`）**：`compare_variable_slot` 让任何 `range:Object` 自动涵盖一切 `Object/Container`；(c) **异类合流与未测温蒙对入库**：`T01` 将 `animal` 与 `banana seed` 合并进 `"any seed entity"`，`T12` 将未测温的蒙对轨迹合流进测温 L1。
3. **为什么方法二需要大量尝试（15–32 轮）才能找到有效修复（甚至耗尽预算）？**（`VERIFIED`）
   - 四大机制叠加：(a) **缺失零 LLM 确定性跨轮事实表（`M2-02`）**，仅看 `prior_traces[-2:]`，早期已证伪动作被遗忘（`T02` 反复重复同一报错动作 10+ 次）；(b) **缺失 Type A/B/AB 分类与真递归细分树（`M2-03/M2-04`）**，搜索覆盖型失败未走 `unexecuted_admissible` 差集；(c) **Role 4.4 审校形同虚设（`M2-06`）**，10 次 `audit_ok=False` 均放行污染修复；(d) **Role 4.3 无权触发 `plan_revision_needed`（`M2-01`）**，导致死路阶段（`T01 activate-bee-hive`）空耗完整个预算。
4. **为什么“任务完成”、“技能正确性”和“泛化能力”之间没有形成稳定的正向关系？**（`VERIFIED`）
   - **主因在于“通关信号 != 因果过程正确”、“单题回放通过 != 声明范围成立”、“高命中率 != 语义适用”三道门禁全面失守**：蒙对通关可以入库（`T12`）、失败题中间阶段可以入库并触发 L1（`T01`）、死循环/硬编码技能可以通过质检（`T06/T10`）、覆盖旧 L0 不做历史回归（`T10`）、而测试期 L1 又无条件压过精确 L0（`M1-10`）并以 `typed_same` 泛滥匹配（`M1-02`），导致积累的技能噪声反而伤害泛化（`frozen_pass1_sw_v525` 命中 9/10 题却仅 4/10 通关，甚至将 raw 82 分的题拖到 0 分）。
