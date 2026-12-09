# 论文一（V9.4 隔离实证）端到端可审计实录二：AppWorld 纯 `train` 代表性复杂多 App 任务全链路

- **运行目录（100% 隔离于 `v90`/`v93`，0 触碰 `dev`/`test`）**：`exp_unified_appworld_v94/run_aw_v94_audit_pilot/`
- **合规指纹**：`G0-v94 PASS`（Swarm `#884`），`bfp_sha(unified_core_v94) = dbdfbc87...`，`P8_REPL` (`078a3414...`) 0 字节漂移，唯一 `world.evaluate()` 锁死于终结后，206/206 单测全绿，`grep_self_check` `0` 违规。
- **对比旧基线**：同口径 5 家族 × 3 变体 = 15 道复杂多 App 纯 `train` 题（`302c169_`, `76f2c72_`, `6ea6792_`, `b7a9ee9_`, `29caf6f_`，`max_steps=40`）。

---

## 一、严格分列定量指标与三级无提示回放门禁总表

| 指标维度 | V9.4 小样本实测值 | 对照与口径说明 |
| :--- | :---: | :--- |
| **课程 15 题首轮成功率（Pass@1）** | **`2/15 (13.3%)`** | 较同口径旧版 `AW R4` (`1/15 = 6.7%`) **翻倍**（`302c169_2`, `76f2c72_3`） |
| **课程 15 题带反馈 M2 救活** | **`1/15`** | 首轮失败经 M2 归因与靶向重试救活（`76f2c72_2`） |
| **课程 15 题训练总通关** | **`3/15 (20.0%)`** | Pass@1 (`2`) + M2 救活 (`1`)，严格分列 |
| **含主动探索探针全集（21 题）分列** | Pass@1 **`4/21`** ｜ 带反馈重试 **`17 题 / 32 次`** ｜ 训练救活 **`1/21`** ｜ 总通关 **`5/21`** | 包含 Phase C 主动对抗变量探索探针（`adv_probes_run=9, passed=3`） |
| **技能命中 / 复用次数** | **`12` 次（覆盖 `9` 题）** | 执行期实际绑定并调用的原子子技能 |
| **Gate S（阶段无提示回放分母）** | **`11/16`（68.8%）** | 含失败题前序成功段独立认证入库（仅记 `stage_verified_probes`，绝不污染 `verified_task_ids`） |
| **Gate A（整链独立无提示回放分母）** | **`5/6`（83.3%）** | **精准拦毙旧版放行的跨任务缝合怪 `acquire_security_device_experience_11`！** |
| **Gate B（受影响历史题回归分母）** | **`1/1`（100.0%）** | 终局全库独立无提示全量回归：**`3/3 (100.0%, forgetting_rate=0.0%)`** |
| **全局半交叉率 / 空证据套话污染** | **`0.0%`（0/36 对） / `0` 条空证据套话** | 彻底根治旧版 `AW R4` 把无证据空间搜房废话塞入 AppWorld 技能的缺陷 |
| **交互与算力开销** | 累计 **`790` 环境步** ｜ M2 归因 **`26` 次 / `161` LLM 调用** ｜ 总耗时 **`4663.4s`** | 注：`evolution_live` 未汇总单次原始 LLM token 计数（已列为微瑕 4 待补字段） |

---

## 二、主线实录 A：首个失败段 → 递归切片与 `Type_B` 防断头退化 → 救活 → 多轨迹归纳 5 步可执行 `L1` 技能 → 三级门禁全通（`76f2c72_1 → 76f2c72_2 → 76f2c72_3`）

### 1. 原任务与事件语义拆分（正式承认只读查询数据产物为有效中间阶段）
- **原任务 1（`aw::train::76f2c72_1`）**：
  > `"What is the total cost of my electricity bills for this year? The bills are in \"~/bills/\" directory of my file system."`
- **V9.4 `Algo 1` 三阶段拆分（摘自 `aw_v93_six_slot_index_runtime.json`）**：
  - **`S0`**：`appworld`；**外层控制**：`sequential (count=1)`；**`task_frame`**：`pred=calculate_total_cost, obj=electricity_bill, attr="for this year", C="bills in ~/bills/ directory"`；
  - **Stage 0（`stage_kind="info_query"`, `pred="list_directory"`, `obj="file"`）**：
    - `I_0`: `initial state` → `O_0`: `list of files in ~/bills/` → `J_0`: `public obs confirms file list contains electricity bills`（**只读目录查询列表作为一等有效中间产物！**）
  - **Stage 1（`stage_kind="info_query"`, `pred="read_file"`, `obj="electricity_bill"`）**：
    - `I_1`: `list of files in ~/bills/`（承接 `O_0`） → `O_1`: `content of electricity bills` → `J_1`: `public obs confirms bill data contains cost information`；
  - **Stage 2（`stage_kind="state_change"`, `pred="sum_values"`, `obj="electricity_bill"`）**：
    - `I_2`: `content of electricity bills`（承接 `O_1`） → `O_2`: `total cost of electricity bills for this year` → `J_2`: `public obs confirms sum of costs`。

### 2. 首个失败段、M2 递归物理切片 + `Type_B` 防断头退化 + Role 4 审校与靶向救活
- **`76f2c72_1` 失败定位（轨迹 `batch_m2_a49c360465`）**：
  - 首轮尝试在 Step 1 调用不存在接口 `apis.file_system.list_directory(...)` 报错且后续 40 步未完成目录读取；
  - **M2 Depth 2→3→4 递归物理切片轨迹**：`[1,40] → [1,20] → [1,10] → [1,5]`（精准收敛至 5 步故障切片）；
  - **Role 4 独立审校**：捕获并打回 `['stale_or_placeholder_credential_in_repair', 'fabricates_unknown_as_cause']`，修订后获批（`verifier_approved=True, revised=True`）：精准指出 `Actor used non-existent API 'list_directory' instead of verified 'show_directory' from file_system app`。
- **`76f2c72_2`（同族变体：internet bills）M2 防断头退化与救活通关**：
  - 首轮 Pass@1（`batch_p1_aa722534ba`, 40 步失败）陷入认证与重复 `show_profile` 死循环；
  - M2 Retry 1（`batch_m2_9f6aa3b9f1`）：递归切片在 Depth 3 触发论文 4.3 节硬机制 **`status="aborted_fallback_to_type_b"`**（`failure_type="Type_B", allow_binary_slicing=False`，拒绝盲目断头切片，完整保留全轮 `checked_vs_unchecked` 事实表），Role 4 打回重写后获批；
  - **M2 Retry 2（`batch_m2_9603dedd18`）**：排除重复无效自检、先查 `supervisor.show_account_passwords()` 活凭据登录 `file_system`、读 `~/bills/` 账单计算汇总，**19 步精准救活通关**（`complete_task(answer=314)`）！
- **`76f2c72_3`（同族变体：cable bills）首轮 Pass@1 通关**：
  - Batch #3 首轮零反馈 **21 步 Pass@1 直接通关**（`complete_task(answer=310)`），沉淀 `atom_L0:calculate_total_cost_cable_bills_12`（Gate S `1/1`, Gate A `1/1`）。

### 3. 多成功轨迹归纳 5 步通用流程知识 + Gate S/A/B 三级无提示回放 100% 全通
- **有计划的跨变量主动探索**：以 `atom_L0:calculate_total_cost_cable_bills_12` 为种子放开 `slot5.object`，主动选取跨子类正探针 `76f2c72_2`（`internet_bill`，24 步无提示胜出，`tier=PROVISIONAL_IN_SCOPE`）及 `2` 条负边界探针（`2/2` 全拒）；
- **多轨迹归纳为可执行流程知识（`atom_L1:calculate_total_cost_billing_stateme_16`，覆盖 `['cable_bills', 'internet_bill']`）**：
  1. `login to file system if not already authenticated`
  2. `list directory contents to locate billing folder`
  3. `identify specific billing file by name pattern`
  4. `read billing file content to extract cost data`
  5. `calculate total cost from extracted data`
  - **零硬编码账单金额/年份/用户名/密码/Token，零空证据套话 pitfall！**
- **三级无提示回放门禁实证分母（100% PASS）**：
  - **Gate S（阶段无提示回放）**：**`2/2`**（`gate_s_passed=True`）
  - **Gate A（整链独立无提示回放，屏蔽下层 L0）**：**`2/2`**（`gate_a_passed=True`）
  - **Gate B（受影响历史题全量零回归）**：**`1/1`**（`gate_b_passed=True`, `forgetting_rate=0.0%`）

---

## 三、主线实录 B：失败题前序成功段独立保存认证 + Gate A 精准拦毙假晋升（`b7a9ee9_2` & `302c169_1/2`）

1. **失败题前序已验收成功段独立保存与 Gate S 阶段认证（`aw::train::b7a9ee9_2`）**：
   - 虽整题未通关（`won=False`），但执行期逐段通过公开观测证据验收了前 4 个阶段（例如 Stage 1 `batch_m2_cf6aa5af64_st1` 逐字证据：`{"song_id": 43, "title": "Whispers of Destiny", "album_id": 8, "artists": [{"id": 8, ...}]}`）；
   - V9.4 不再像 V9.3 那样 `if not d.won: continue` 一刀扔掉，而是将各成功段独立存档（`stage_only=True, whole_task_won=False`）并送过 **Gate S 阶段无提示回放（`1/1 PASS`）**，入库 `atom_L0:get_artists_artist_8`（4 步可执行流程：`inspect song details using show_song` → `extract artist name` → `append to unique artist list` → `advance to next song_id`），且严格仅登记 `stage_verified_probes=['aw::train::b7a9ee9_2']`、绝不混入整题 `verified_task_ids=[]`！
2. **Pass@1 通关 + 零凭据泄露 L0 + 无提示回放门禁精准拦毙缝合怪（`aw::train::302c169_2`）**：
   - Batch #2 `302c169_2` **13 步 Pass@1 通关**，沉淀零硬编码时间偏移的 `atom_L0:acquire_alarm_3`（4 步认证查表流程，Gate S `1/1`, Gate A `1/1`）与 `atom_L0:modify_time_alarm_4`（3 步查表改时流程，Gate S `1/1`, Gate A `1/1`）；
   - 随后主动探索尝试将 `acquire_alarm_3` 与不相关任务合并为 `atom_L1:acquire_security_device_experience_11` 时，**V9.4 门禁当场拒收（`status=REJECTED reason=replay_gate_failed(gateA=False,gateB=True,failed=1)`）**——彻底堵死了旧版 `AW R4` 放行缝合怪 `acquire_phone_alarm_5` 的假晋升漏洞！

---

## 四、显微镜诚实亮底：AW V9.4 仍观察到的 3 处待精修微瑕
1. **`P8_VERIFY_POST_STATE_SYSTEM` 偶将“API 文档目录查询”误判为“目标业务数据返回”**：在 `302c169_1` 和 `b7a9ee9_1` 的 Stage 0，Step 4 执行 `show_api_descriptions('supervisor')` 返回的只是函数名清单 `["show_active_task", "complete_task", ...]`，却被误判为 `query_alarm_settings` / `list_playlists` 达标。需在核验提示中显式增设纯通用规则：**接口文档/帮助列表仅说明可用操作，绝不满足目标数据记录查询 `O_m`**。
2. **开放代码无物理持物环境下 `Algo 1` 偶发仍套用 `acquire` 且拆解粒度存在变体波动**：如 `302c169_1` 拆出完美的 4 段 `info_query -> modify -> disable -> final_commit`，同族 `302c169_2` 偶发仍拆出 `acquire`，`76f2c72_2/3` 偶发退化为单段 `calculate_total_cost`（也导致工作流 `V_wf` 在 15 题小样本中暂为 0）。需在 `P1` 中禁止代码/接口环境使用物理持物 `acquire` 模板，并增强多阶段统一拆解稳定性。
3. **`Type_AB` 递归切片偶现单层从 40 步跳裁至 `[1, 2]`/`[7, 7]`**：如 `b7a9ee9_1` 40 步耗尽时出现 `[1,40]→[1,2]`；需加入单层最小保留比例与步数耗尽强制转 `Type_B` 禁切保护。
