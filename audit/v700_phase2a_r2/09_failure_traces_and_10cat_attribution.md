# 失败轨迹与十类标准根因诊断报告（09_failure_traces_and_10cat_attribution）

## 1. 全量十类失败归因分布总表

| 类别编号 | 标准失败类别 | 冻结 200 事件 (E4 语义未全匹配) | 盲测 100 事件 (E4 语义未全匹配) | 冻结 30 任务 (E6) | 盲测 20 任务 (E6) | 真实 10 任务 (E7) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | `1_event_semantic_understanding_failure` | 102 | 70 | 0 | 0 | 0 |
| 2 | `2_necessary_event_omission` | 0 | 0 | 9 | 4 | 1 |
| 3 | `3_event_granularity_too_coarse` | 0 | 0 | 2 | 2 | 0 |
| 4 | `4_event_granularity_too_fine` | 0 | 0 | 0 | 0 | 0 |
| 5 | `5_io_contract_error` | 0 | 0 | 0 | 0 | 0 |
| 6 | `6_dependency_error` | 0 | 0 | 0 | 0 | 0 |
| 7 | `7_env_operation_unreachable` | 0 | 0 | 0 | 0 | 0 |
| 8 | `8_final_acceptance_criteria_error` | 0 | 0 | 4 | 3 | 0 |
| 9 | `9_execution_strategy_failure` | 0 | 0 | 0 | 0 | 9 |
| 10 | `10_env_state_change_or_initial_assumption_error` | 0 | 0 | 0 | 0 | 0 |

## 2. 编译期失败诊断明细（冻结 30 题 E6 + 盲测 20 题 E6，完整 JSON 见 `error_cases/compile_failures_10cat.json`）

- `[frozen_30_tasks] CT01` (scienceworld) | 状态 `PLAN_UNVERIFIED` | 类别 `2_necessary_event_omission`：必要任务事件遗漏或终局覆盖不足: Critical requirement R1 ('collect two banana seeds' -> action='retrieve') is NOT covered by any candidate event.
- `[frozen_30_tasks] CT05` (scienceworld) | 状态 `PLAN_VERIFIED` | 类别 `2_necessary_event_omission`：计划通过结构门禁但仍遗漏 1 个关键事件: ['E2']
- `[frozen_30_tasks] CT06` (scienceworld) | 状态 `PLAN_VERIFIED` | 类别 `2_necessary_event_omission`：计划通过结构门禁但仍遗漏 1 个关键事件: ['E1']
- `[frozen_30_tasks] CT07` (scienceworld) | 状态 `PLAN_VERIFIED` | 类别 `2_necessary_event_omission`：计划通过结构门禁但仍遗漏 1 个关键事件: ['E2']
- `[frozen_30_tasks] CT08` (scienceworld) | 状态 `PLAN_UNVERIFIED` | 类别 `3_event_granularity_too_coarse`：事件粒度校验未通过: Required atomic operation AOP_3 ('activate stove, waiting until liquid water') is not covered by any event.
- `[frozen_30_tasks] CT12` (appworld) | 状态 `PLAN_UNVERIFIED` | 类别 `8_final_acceptance_criteria_error`：终局验收条件缺乏明确事件证据支撑: Final acceptance criterion 'Task completion verified' lacks verified event support (missing_required_action_events=['verify']; insufficient_entity_support(cov=0.00, missing=['completion'])).
- `[frozen_30_tasks] CT18` (appworld) | 状态 `PLAN_UNVERIFIED` | 类别 `2_necessary_event_omission`：必要任务事件遗漏或终局覆盖不足: Critical requirement R1 ('Find all shared expenses with Alex and Maria on Splitwise' -> action='list') is NOT covered by any candidate event. | Critical requirement R3 ('send a Venmo payment request to anyone who owes money' -> action='requ
- `[frozen_30_tasks] CT21` (general) | 状态 `PLAN_UNVERIFIED` | 类别 `8_final_acceptance_criteria_error`：终局验收条件缺乏明确事件证据支撑: Final acceptance criterion 'unit tests run in both Python environments' lacks verified event support (missing_required_action_events=['test_replay']; insufficient_entity_support(cov=0.00, missing=['unit', 'test', 'run', 'python', 'environme
- `[frozen_30_tasks] CT22` (general) | 状态 `PLAN_UNVERIFIED` | 类别 `3_event_granularity_too_coarse`：事件粒度校验未通过: Required atomic operation AOP_5 ('rollback cleanly') is not covered by any event.
- `[frozen_30_tasks] CT24` (general) | 状态 `PLAN_UNVERIFIED` | 类别 `2_necessary_event_omission`：必要任务事件遗漏或终局覆盖不足: Critical requirement R1 ('Migrate all legacy skills into LEGACY_UNVERIFIED' -> action='move') is NOT covered by any candidate event. | Critical requirement R2 ('run static workflow and scope audits on every skill' -> action='audit') is NOT 
- `[frozen_30_tasks] CT25` (general) | 状态 `PLAN_VERIFIED` | 类别 `2_necessary_event_omission`：计划通过结构门禁但仍遗漏 1 个关键事件: ['E3']
- `[frozen_30_tasks] CT26` (general) | 状态 `PLAN_UNVERIFIED` | 类别 `2_necessary_event_omission`：必要任务事件遗漏或终局覆盖不足: Critical requirement R1 ('Inspect all pull requests labeled 'security'' -> action='list') is NOT covered by any candidate event.

## 3. 真实环境 E7 失败案例完整轨迹复盘（共 10/10 例未达 `TASK_EXECUTION_SUCCESS`）

#### 真实执行失败案例：`scienceworld-grow-fruit-53`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E2`
- **得分与步数**：原生分 `14.0`（最高 `14.0`），步数 `38/40`，重规划 `2` 次
- **根因诊断**：执行策略未满足原生终止验收（得分 14.0，共 38 步，失败位置 E2）。
- **代表性报错步**：
  - step 1 (E1): `pick up banana seed` -> `Ambiguous request: Please enter the number for the action you intended (or blank to cancel): 0:	pick up plant (in seed j`
  - step 2 (E1): `pick up banana seed` -> `Unknown action.  Type 'help' for a list of actions, and 'objects' for a list of possible object referents.`
  - step 3 (E1): `open seed jar` -> `The seed jar is not openable.`
  - step 5 (E1): `pick up banana seed` -> `Ambiguous request: Please enter the number for the action you intended (or blank to cancel): 0:	pick up banana seed (in `
  - step 6 (E5): `open bee hive` -> `Unknown action.  Type 'help' for a list of actions, and 'objects' for a list of possible object referents.`
- **末段轨迹**：
  - step 35 (E4): `use shovel on seed_jar_with_banana_seed` (score=14.0)
  - step 36 (E6): `use bee hive on flower pot 1` (score=14.0)
  - step 37 (E6): `use flower pot 1 on bee hive` (score=14.0)
  - step 38 (E8): `wait` (score=14.0)
#### 真实执行失败案例：`scienceworld-test-conductivity-of-unknown-substances-262`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E3`
- **得分与步数**：原生分 `0.0`（最高 `60.0`），步数 `31/40`，重规划 `2` 次
- **根因诊断**：执行策略错误：在 ScienceWorld 中对错误对象执行了 focus on 触发立即负分终止。
- **代表性报错步**：
  - step 4 (E1): `connect unknown substance M to battery` -> `Connections must specify specific points of contact on polarized electrical components (e.g. anode, cathode)`
  - step 9 (E1): `disconnect battery anode from unknown substance M` -> `No known action matches that input.`
  - step 10 (E1): `disconnect battery anode from unknown substance M` -> `No known action matches that input.`
  - step 15 (E1): `disconnect blue light bulb anode from battery anode` -> `No known action matches that input.`
  - step 20 (E2): `activate battery` -> `The battery is not something that can be activated.`
- **末段轨迹**：
  - step 28 (E2): `look at orange light bulb` (score=60.0)
  - step 29 (E2): `look at battery` (score=60.0)
  - step 30 (E2): `pick up unknown substance M` (score=60.0)
  - step 31 (E3): `move unknown substance M to orange box` (score=0.0)
#### 真实执行失败案例：`scienceworld-use-thermometer-141`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E2`
- **得分与步数**：原生分 `0.0`（最高 `9.0`），步数 `13/40`，重规划 `0` 次
- **根因诊断**：执行策略错误：在 ScienceWorld 中对错误对象执行了 focus on 触发立即负分终止。
- **代表性报错步**：
  - step 13 (E2): `focus on unknown substance B` -> `You focus on the unknown substance B. [Environment Terminated: episode failed immediately with penalty (wrong focus targ`
- **末段轨迹**：
  - step 10 (E1): `open closet` (score=9.0)
  - step 11 (E1): `look at closet` (score=9.0)
  - step 12 (E1): `teleport to living room` (score=9.0)
  - step 13 (E2): `focus on unknown substance B` (score=0.0)
#### 真实执行失败案例：`scienceworld-find-animal-0`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E2`
- **得分与步数**：原生分 `25.0`（最高 `25.0`），步数 `38/40`，重规划 `0` 次
- **根因诊断**：执行策略未满足原生终止验收（得分 25.0，共 38 步，失败位置 E2）。
- **代表性报错步**：
  - step 1 (E1): `focus on the thing` -> `No known action matches that input.`
  - step 35 (E2): `SubtaskDone: YES` -> `No known action matches that input.`
- **末段轨迹**：
  - step 35 (E2): `SubtaskDone: YES` (score=25.0)
  - step 36 (E2): `look around` (score=25.0)
  - step 37 (E2): `wait` (score=25.0)
  - step 38 (E2): `wait` (score=25.0)
#### 真实执行失败案例：`scienceworld-lifespan-longest-lived-then-shortest-lived-52`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E2`
- **得分与步数**：原生分 `0.0`（最高 `33.0`），步数 `21/40`，重规划 `1` 次
- **根因诊断**：执行策略错误：在 ScienceWorld 中对错误对象执行了 focus on 触发立即负分终止。
- **代表性报错步**：
  - step 12 (E1): `open door to the outside` -> `No known action matches that input.`
  - step 13 (E1): `open door` -> `Ambiguous request: Please enter the number for the action you intended (or blank to cancel): 0:	open door between greenh`
  - step 14 (E1): `open door between kitchen and outside` -> `Unknown action.  Type 'help' for a list of actions, and 'objects' for a list of possible object referents.`
  - step 15 (E1): `open door to the outside` -> `No known action matches that input.`
  - step 16 (E1): `open door to the outside` -> `No known action matches that input.`
- **末段轨迹**：
  - step 18 (E1): `look around` (score=33.0)
  - step 19 (E1): `wait` (score=33.0)
  - step 20 (E2): `focus on baby wolf` (score=33.0)
  - step 21 (E2): `focus on wolf` (score=0.0)
#### 真实执行失败案例：`appworld-302c169_3`
- **归因类别**：`2_necessary_event_omission` | **失败位置**：`PRE_EXECUTION_GATE`
- **得分与步数**：原生分 `0.0`（最高 `0.0`），步数 `0/35`，重规划 `0` 次
- **根因诊断**：Module D 门禁阻断未验证计划进入真实环境执行: 必要任务事件遗漏或终局覆盖不足: Critical requirement R_det_2 ('disable the rest' -> action='disable') is NOT covered by any candidate event.
- **代表性报错步**：
  - （无报错步，属于探索策略/时间周期未完成）
- **末段轨迹**：
  - （门禁 0 步阻断）
#### 真实执行失败案例：`appworld-60d0b5b_1`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E2`
- **得分与步数**：原生分 `14.29`（最高 `14.29`），步数 `26/35`，重规划 `1` 次
- **根因诊断**：执行策略未满足原生终止验收（得分 14.3，共 26 步，失败位置 E2）。
- **代表性报错步**：
  - step 1 (E1): `import apis

# Step 1: Discover available APIs for the Venmo app
venmo_apis = apis.api_doc` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
  - step 2 (E1): `import apis

# Step 1: Discover available APIs for the Venmo app
venmo_apis = apis.api_doc` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
  - step 3 (E1): `import apis

# Step 1: Discover available APIs for the Venmo app
venmo_apis = apis.api_doc` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
  - step 4 (E1): `import apis

# Step 1: Discover available APIs for the Venmo app
venmo_apis = apis.api_doc` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
  - step 5 (E1): `import apis

# Step 1: Discover available APIs for the Venmo app
venmo_apis = apis.api_doc` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
- **末段轨迹**：
  - step 23 (E1): `# The environment restricts the use of the `apis` module.
# I need to find an alternative ` (score=0.0)
  - step 24 (E2): `# The previous event E1 (locate_last_venmo_payment) is marked as DONE.
# The current activ` (score=0.0)
  - step 25 (E2): `# The environment restricts the use of the `apis` module directly.
# I need to find the co` (score=0.0)
  - step 26 (E2): `# The environment restricts the use of the `apis` module and standard function names like ` (score=14.29)
#### 真实执行失败案例：`appworld-07b42fd_1`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E1`
- **得分与步数**：原生分 `40.0`（最高 `40.0`），步数 `5/35`，重规划 `1` 次
- **根因诊断**：执行策略未满足原生终止验收（得分 40.0，共 5 步，失败位置 E1）。
- **代表性报错步**：
  - step 1 (E1): `import apis

# Step 1: Discover available apps and their descriptions
apps = apis.api_docs` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
  - step 2 (E1): `# The environment does not allow direct access to the `apis` module for discovery in this ` -> `Execution failed. Traceback: Usage of the following module is not allowed: spotify.`
  - step 3 (E3): `import apis

# Step 1: Discover the Spotify app and its APIs to find the correct function ` -> `Execution failed. Traceback: Usage of the following module is not allowed: apis.`
- **末段轨迹**：
  - step 2 (E1): `# The environment does not allow direct access to the `apis` module for discovery in this ` (score=0.0)
  - step 3 (E3): `import apis

# Step 1: Discover the Spotify app and its APIs to find the correct function ` (score=0.0)
  - step 4 (E3): `# The environment restricts the use of the `apis` module.
# Since I cannot inspect API doc` (score=0.0)
  - step 5 (E3): `# The environment has successfully executed the previous steps (E1 and E2) despite the ear` (score=40.0)
#### 真实执行失败案例：`appworld-6104387_2`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E3`
- **得分与步数**：原生分 `0.0`（最高 `0.0`），步数 `35/35`，重规划 `2` 次
- **根因诊断**：执行策略未满足原生终止验收（得分 0.0，共 35 步，失败位置 E3）。
- **代表性报错步**：
  - step 1 (E1): `# Step 1: Discover available apps and their descriptions
app_descriptions = apis.api_docs.` -> `Execution failed. Traceback:   File "<python-input>", line 8, in <module>     if "spotify" in app.lower():              `
  - step 2 (E1): `# Step 1: Discover available apps and their descriptions
app_descriptions = apis.api_docs.` -> `Execution failed. Traceback:   File "<python-input>", line 19, in <module>     song_api_doc = apis.api_docs.show_api_doc`
  - step 4 (E1): `# Step 1: Call the list_songs API for the spotify app
# Based on the API doc, the API name` -> `Execution failed. Traceback:   File "<python-input>", line 4, in <module>     spotify_song_metadata = apis.spotify.list_`
  - step 6 (E2): `# Step 1: Inspect the API documentation for the 'spotify' app to find the correct API name` -> `Execution failed. Traceback:   File "<python-input>", line 26, in <module>     all_albums = albums_response.get('success`
  - step 9 (E3): `# Step 1: Inspect the API documentation for the 'spotify' app to find the correct API name` -> `Execution failed. Traceback:   File "<python-input>", line 20, in <module>     playlists_response = apis.spotify.search_`
- **末段轨迹**：
  - step 32 (E5): `# Step 1: Login to the Spotify account to resolve the 401 error.
# Based on the API descri` (score=0.0)
  - step 33 (E5): `# Step 1: Login to the Spotify account to resolve the 401 error.
# Based on the API descri` (score=0.0)
  - step 34 (E5): `# Step 1: Login to the Spotify account to resolve the 401 error.
# Based on the API descri` (score=0.0)
  - step 35 (E5): `# Step 1: Login to the Spotify account to resolve the 401 error.
# Based on the API descri` (score=0.0)
#### 真实执行失败案例：`appworld-e3d6c94_3`
- **归因类别**：`9_execution_strategy_failure` | **失败位置**：`E3`
- **得分与步数**：原生分 `11.11`（最高 `11.11`），步数 `35/35`，重规划 `1` 次
- **根因诊断**：执行策略探索效率不足：达到 35 步上限仍未通过全部环境验收（得分 11.1，最高 11.1，失败位置 E3）。
- **代表性报错步**：
  - step 4 (E1): `# Step 4: Retrieve the specific API documentation for the 'recommended' endpoint in the Sp` -> `Execution failed. Traceback:   File "<python-input>", line 2, in <module>     apis.api_docs.show_api_doc(app_name="spoti`
  - step 8 (E1): `# Step 8: Call the show_recommendations API to retrieve the recommended songs.
# Based on ` -> `Execution failed. Traceback:   File "<python-input>", line 17, in <module>     response = apis.spotify.show_recommendati`
  - step 10 (E1): `# Step 10: Based on the API documentation, the 'show_recommendations' API likely requires ` -> `Execution failed. Traceback:   File "<python-input>", line 10, in <module>     response = apis.spotify.show_recommendati`
  - step 31 (E3): `# Step 32: Since we cannot find a way to get the password or token from the supervisor pro` -> `Login failed with exception: Response status code is 401: {"message":"Invalid credentials"} `
- **末段轨迹**：
  - step 32 (E3): `# Step 33: The login with 'password' failed. Let's try to get the API documentation for th` (score=0.0)
  - step 33 (E3): `# Step 34: Let's check the specific API documentation for the 'login' method in the Spotif` (score=0.0)
  - step 34 (E3): `# Step 35: The previous attempt to get API docs for 'login' didn't return specific details` (score=0.0)
  - step 35 (E3): `# Step 36: The previous output was likely empty or truncated. Let's try to get the API des` (score=11.11)
