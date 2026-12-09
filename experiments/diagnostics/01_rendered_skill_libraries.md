# 真实入库技能完整审计 (`render_for_actor()` 原文 + 静态检查)


## SW v610 (当前 7/10 题演化库) — 共 11 条 (L0=8, L1=3)

### `L0_locate-and-focus-pot_17c847` (L0)

- **verified_task_ids**: `['scienceworld-task-2a-test-conductivity-412']`
- **source**: `scienceworld-task-2a-test-conductivity-412` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-pot (L0)
Scope: locate_and_focus_object(target_entity:Object=metal pot, target_location:Location=kitchen)
Typed Interface: Inputs(target_entity: Object = metal pot, target_location: Location = kitchen) -> Outputs(focused_object_id: Object)
Precondition (I): Agent is in a room and the kitchen exists.
Target Output (O): The agent is in the kitchen and has successfully focused on the metal pot.
Done Check (J): The agent's current location is 'kitchen' and the focused object is 'metal pot'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> S2
  S2 [ACTION] look around -> S3
  S3 [ACTION] focus on $var.target_entity -> writes: focused_object_id -> S4
  S4 [CHECK] Verify current location is $var.target_location and focused object is $var.target_entity -> S5
  S5 [END_SUCCESS] Postcondition O satisfied: Agent is in target location and focused on target entity.
Gotchas (Avoid these traps):
  - [S3] When Attempting to test a passive object's property (like conductivity) by using an action designed for active electrical components (like 'connect') immediately after focusing.: Always use the specific 'test' or 'measure' action (e.g., implied by the task context or a specific 'test conductivity' command if available) rather than generic interaction verbs like 'connect' to verify intrinsic properties. (Why: The environment interprets 'connect' as a physical wiring action between two devices, not a measurement test. This can cause state drift (losing focus) or simply fail to satisfy the specific postcondition of 'focused object = X'.)
```

### `L1_locate-and-focus-object-in-scienceworld_877752` (L1)

- **verified_task_ids**: `['scienceworld-task-2a-test-conductivity-412', 'scienceworld-task-2a-test-conductivity-59']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-object-in-scienceworld (L1)
Scope: locate_and_focus_object(target_entity:Object∈the item to be tested[aluminum foil,metal pot], target_location:Location∈room where the target is located[kitchen,living room])
Typed Interface: Inputs(target_entity: Object = $var.target_entity, target_location: Location = $var.target_location) -> Outputs(focused_object_id: Object)
Precondition (I): Agent is in a valid starting room (e.g., workshop) and the target location exists.
Target Output (O): The agent is in the specified target location and has successfully focused on the specified target entity.
Done Check (J): The agent's current location matches the $var.target_location value and the focused object ID matches the $var.target_entity value.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> S2
  S2 [ACTION] look around -> S3
  S3 [ACTION] focus on $var.target_entity -> writes: focused_object_id -> S4
  S4 [CHECK] Verify current location is $var.target_location and focused object is $var.target_entity -> S5
  S5 [END_SUCCESS] Postcondition O satisfied: Agent is in target location and focused on target entity.
Gotchas (Avoid these traps):
  - [S3] When Attempting to test a passive object's property (like conductivity) by using an action designed for active electrical components (like 'connect') immediately after focusing.: Always use the specific 'test' or 'measure' action (e.g., implied by the task context or a specific 'test conductivity' command if available) rather than generic interaction verbs like 'connect' to verify intrinsic properties. (Why: The environment interprets 'connect' as a physical wiring action between two devices, not a measurement test. This can cause state drift (losing focus) or simply fail to satisfy the specific postcondition of 'focused object = X'.)
```

### `L0_locate-and-focus-animal_1791f0` (L0)

- **verified_task_ids**: `['scienceworld-task-3-find-animal-0']`
- **source**: `scienceworld-task-3-find-animal-0` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-animal (L0)
Scope: locate_and_focus_object(target_entity:Object=animal)
Typed Interface: Inputs(target_entity: Object = animal) -> Outputs(animal_location: Location, focused_animal: Object)
Precondition (I): Agent is in the hallway.
Target Output (O): The agent has successfully focused on the animal.
Done Check (J): The agent's focus is on the animal.
Control-Flow Workflow:
  S1 [ACTION] teleport to greenhouse -> writes: animal_location -> S2
  S2 [ACTION] open bee hive -> S3
  S3 [ACTION] look at bee hive -> S4
  S4 [BRANCH] Check if multiple entities with the name of $var.target_entity exist in the current view. [yes->S5, no->S6]
  S5 [ACTION] focus on $var.target_entity (in bee hive, in greenhouse) -> writes: focused_animal -> S7
  S6 [ACTION] focus on $var.target_entity -> writes: focused_animal -> S7
  S7 [CHECK] Verify that the agent's focus is on the $var.target_entity. -> writes: animal_location -> S8
  S8 [END_SUCCESS] Postcondition O satisfied: Agent has successfully focused on the $var.target_entity.
Gotchas (Avoid these traps):
  - [S4] When Using 'focus on [Name]' when multiple entities share that exact name in the current view.: Always use the full, specific description of the target (including location context like 'in bee hive, in greenhouse') when the name is ambiguous, rather than selecting an index from an ambiguous list. (Why: The environment returns an 'Ambiguous request' asking for a number or specific qualifier, and selecting a number (like '0') may not correctly resolve the intent if the parser expects the full descriptive string or if the index mapping is non-intuitive.)
```

### `L0_move-animal-to-red-box_006d9c` (L0)

- **verified_task_ids**: `['scienceworld-task-3-find-animal-0']`
- **source**: `scienceworld-task-3-find-animal-0` (stage `1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: move-animal-to-red-box (L0)
Scope: move_object_to_container(destination_container:Object=red box, source_entity:Object=animal)
Typed Interface: Inputs(destination_container: Object = red box, source_entity: Object = animal) -> Outputs(result_var: success_flag)
Precondition (I): The agent has focused on the animal and the red box is accessible.
Target Output (O): The animal is inside the red box in the kitchen.
Done Check (J): The animal is inside the red box.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.source_entity -> writes: inventory_item -> S2
  S2 [CHECK] Verify inventory_item is in inventory -> writes: has_item -> S3
  S3 [BRANCH] Check if agent is in the same room as $var.destination_container -> writes: location_match [yes->S4, no->S5]
  S4 [ACTION] move inventory_item to $var.destination_container -> S6
  S5 [ACTION] teleport to room containing $var.destination_container -> writes: agent_location -> S3
  S6 [CHECK] Verify $var.destination_container contains $var.source_entity -> writes: result_var -> S7
  S7 [END_SUCCESS] Postcondition O satisfied: $var.source_entity is inside $var.destination_container
Gotchas (Avoid these traps):
  - [S1] When Ambiguous entity name in current view: Always use full specific description (e.g., 'in bee hive, in greenhouse') for 'focus on' or 'pick up' if ambiguity exists. (Why: Environment rejects generic 'pick up [name]' if multiple entities share that name, requiring specific location context.)
  - [S5] When Teleporting to a new room after focusing on a distant object: Always re-examine or re-focus on the target object immediately after teleporting to a new room before attempting to interact with it. (Why: The 'focus' state is local to the current context. Teleporting breaks the link to the previously focused object, causing subsequent 'pick up' or 'move' commands to fail or require re-focusing.)
  - When Using 'focus on [Name]' when multiple entities share that exact name in the current view.: Always use the full, specific description of the target (including location context like 'in bee hive, in greenhouse') when the name is ambiguous, rather than selecting an index from an ambiguous list. (Why: The environment returns an 'Ambiguous request' asking for a number or specific qualifier, and selecting a number (like '0') may not correctly resolve the intent if the parser expects the full descriptive string or if the index mapping is non-intuitive.)
```

### `L0_teleport-to-outside_a301ec` (L0)

- **verified_task_ids**: `['scienceworld-task-6-lifespan-(longest-lived-then-shortest-lived)-52']`
- **source**: `scienceworld-task-6-lifespan-(longest-lived-then-shortest-lived)-52` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: teleport-to-outside (L0)
Scope: teleport_to_location(target_location:Location=outside)
Typed Interface: Inputs(target_location: Location = outside) -> Outputs(current_room: Location)
Precondition (I): Agent is in a room different from 'outside'.
Target Output (O): Agent is currently located in the 'outside' room.
Done Check (J): The environment confirms the agent's location is 'outside'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> writes: current_room -> S2
  S2 [CHECK] verify current location is $var.target_location -> writes: current_room -> S3
  S3 [END_SUCCESS] postcondition_O verified: agent is in $var.target_location
```

### `L0_retrieve-banana-seeds_4f7ce1` (L0)

- **verified_task_ids**: `['scienceworld-task-4-grow-fruit-53']`
- **source**: `scienceworld-task-4-grow-fruit-53` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: retrieve-banana-seeds (L0)
Scope: pick_up_object(source_entity:Object=seed jar, target_entity:Object=banana seed)
Typed Interface: Inputs(source_entity: Object = seed jar, target_entity: Object = banana seed) -> Outputs(inventory_items: List[Object])
Precondition (I): Agent is in the greenhouse and the seed jar is accessible.
Target Output (O): The agent holds the banana seeds in their inventory.
Done Check (J): The agent's inventory contains 'banana seed'.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.source_entity -> writes: inventory_items -> S2
  S2 [ACTION] look at $var.source_entity -> S3
  S3 [BRANCH] Check if $var.target_entity is present in $var.source_entity contents [yes->S4, no->S5]
  S4 [ACTION] move $var.target_entity to inventory -> writes: inventory_items -> S6
  S5 [END_FAILURE] Target entity not found in source container
  S6 [END_SUCCESS] Agent holds $var.target_entity in inventory
Gotchas (Avoid these traps):
  - [S3] When Source container contains items other than the target seed: Verify container contents explicitly before attempting to move the specific target entity. (Why: The branch condition fails if the specific $var.target_entity is not listed in the container's contents, causing an immediate failure.)
```

### `L0_plant-banana-seeds-in-pots_73a46c` (L0)

- **verified_task_ids**: `['scienceworld-task-4-grow-fruit-53']`
- **source**: `scienceworld-task-4-grow-fruit-53` (stage `1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: plant-banana-seeds-in-pots (L0)
Scope: move_object_to_container(destination_container:Object=flower pot 1, source_entity:Object=banana seed)
Typed Interface: Inputs(destination_container: Object = flower pot 1, source_entity: Object = banana seed) -> Outputs(planted_pots: List[Object])
Precondition (I): Agent has banana seeds in inventory and is in the greenhouse.
Target Output (O): The banana seeds are inside flower pot 1.
Done Check (J): Flower pot 1 contains 'banana seed'.
Control-Flow Workflow:
  S1 [ACTION] move $var.source_entity to $var.destination_container -> writes: planted_pots -> S2
  S2 [CHECK] verify $var.destination_container contains $var.source_entity -> writes: planted_pots -> S3
  S3 [END_SUCCESS] postcondition verified: seeds planted
```

### `L1_plant-object-in-container_8252c3` (L1)

- **verified_task_ids**: `['scienceworld-task-4-grow-fruit-53', 'scienceworld-task-3-find-animal-0']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: plant-object-in-container (L1)
Scope: move_object_to_container(destination_container:Object∈any container entity (e.g., flower pot, red box, orange box)[flower pot 1,red box], source_entity:Object∈any seed entity (e.g., banana seed, apple seed)[animal,banana seed])
Typed Interface: Inputs(destination_container: Object = $var.destination_container, source_entity: Object = $var.source_entity) -> Outputs(result_var: List[Object])
Precondition (I): Agent has the specified source entity in inventory and is in the environment.
Target Output (O): The specified source entity is inside the specified destination container.
Done Check (J): The destination container contains the source entity.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.source_entity -> writes: inventory_item -> S2
  S2 [CHECK] Verify inventory_item is in inventory -> writes: has_item -> S3
  S3 [BRANCH] Check if agent is in the same room as $var.destination_container -> writes: location_match [yes->S4, no->S5]
  S4 [ACTION] move inventory_item to $var.destination_container -> S6
  S5 [ACTION] teleport to room containing $var.destination_container -> writes: agent_location -> S3
  S6 [CHECK] Verify $var.destination_container contains $var.source_entity -> writes: result_var -> S7
  S7 [END_SUCCESS] Postcondition O satisfied: $var.source_entity is inside $var.destination_container
Gotchas (Avoid these traps):
  - [S1] When Attempting to pick up an entity that is not in the agent's inventory or is ambiguous.: Ensure $var.source_entity is in inventory before executing 'pick up'. (Why: The system requires the source entity to be explicitly available in the inventory context; if the entity is in a container or the request is ambiguous, the action fails.)
  - [S3] When Agent and destination container are in different rooms.: Use the 'teleport' branch (S5) to relocate the agent to the room containing $var.destination_container before attempting the move. (Why: The 'move' action fails if the agent is not adjacent to or in the same room as the destination container.)
```

### `L0_focus-on-thermometer_729c57` (L0)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-45', 'scienceworld-task-10-use-thermometer-141']`
- **source**: `scienceworld-task-10-use-thermometer-141` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: focus-on-thermometer (L0)
Scope: focus_on_object(target_entity:Object=thermometer)
Typed Interface: Inputs(target_entity: Object = thermometer) -> Outputs(focused_object: Object)
Precondition (I): Agent is in the bedroom.
Target Output (O): The agent is currently focused on the thermometer.
Done Check (J): System confirms the agent's focus target is the thermometer.
Control-Flow Workflow:
  S1 [ACTION] Teleport to a room where $var.target_entity is known to exist (e.g., kitchen). -> writes: current_room -> S2
  S2 [ACTION] Look around to verify $var.target_entity is present in the current room. -> writes: target_entity_visible -> S3
  S3 [BRANCH] If $var.target_entity is visible, proceed to focus; otherwise, search for a different room containing it. [yes->S4, no->S1]
  S4 [ACTION] Execute 'focus on $var.target_entity'. -> writes: focused_object -> S5
  S5 [END_SUCCESS] Postcondition O verified: Agent is focused on $var.target_entity.
Gotchas (Avoid these traps):
  - [S1] When Attempting to 'focus on' an object that is not in the current room or inventory.: Always verify the object's location (via 'look around' or prior knowledge) and teleport to that location before executing 'focus on OBJ'. (Why: The environment restricts actions to objects currently accessible in the agent's immediate context. If the object is in a different room, the 'focus' command fails.)
  - [S1] When Executing a focus/interaction command followed immediately by a teleport or room change.: Always complete the full interaction cycle (e.g., focus, observe, act) in the current room before moving to a new location. (Why: Focus is a stateful action often tied to the current context/location; teleporting breaks the state before verification can occur.)
  - [S1] When The target entity ($var.target_entity) is not present in the current room's observation.: Always verify the existence and location of the target entity in the current room before attempting to focus on it. (Why: Attempting to 'focus on' an object that is not currently visible or in the current room results in a 'No known action matches' error.)
  - [S4] When The target entity is located in a different room than the agent's current location.: If the target is not found locally, navigate to a room where it is known to exist (e.g., kitchen for thermometer) before proceeding. (Why: The agent cannot interact with objects outside its current room context until it teleports to that room.)
```

### `L0_measure-and-place-substance-b_5ea2c6` (L0)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-141']`
- **source**: `scienceworld-task-10-use-thermometer-141` (stage `2`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: measure-and-place-substance-b (L0)
Scope: conditional_place_object(destination_container_above:Object=green box, destination_container_below:Object=blue box, target_entity:Object=unknown substance B, threshold_value:Number=-50.0)
Typed Interface: Inputs(destination_container_above: Object = green box, destination_container_below: Object = blue box, target_entity: Object = unknown substance B, threshold_value: Number = -50.0) -> Outputs(measured_temperature: Number)
Precondition (I): Agent is focused on the unknown substance B.
Target Output (O): The unknown substance B is placed in the green box if its temperature is above -50.0 degrees celsius, or in the blue box if its temperature is below -50.0 degrees celsius.
Done Check (J): System confirms the unknown substance B is inside the correct box (green or blue) based on the measured temperature relative to -50.0 degrees celsius.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.target_entity -> writes: held_entity -> S2
  S2 [ACTION] pick up thermometer -> writes: thermometer -> S3
  S3 [ACTION] use thermometer on $var.target_entity -> writes: measured_temperature -> S4
  S4 [BRANCH] Compare measured_temperature to $var.threshold_value [yes->S5, no->S6]
  S5 [ACTION] move $var.target_entity to $var.destination_container_above -> S7
  S6 [ACTION] move $var.target_entity to $var.destination_container_below -> S7
  S7 [END_SUCCESS] Postcondition verified: $var.target_entity is in the correct container based on measured_temperature relative to $var.threshold_value
Gotchas (Avoid these traps):
  - [S1] When target_entity is not in inventory: Always execute pick up $var.target_entity before any use or move action on it. (Why: Cannot measure or move an object not currently held or accessible without pickup.)
  - [S2] When thermometer is not in inventory: Ensure thermometer is picked up before attempting to use it. (Why: Cannot use a device not currently held.)
  - [S3] When thermometer is not held: Pick up thermometer immediately before using it on the target. (Why: The 'use' action requires the thermometer to be in the inventory.)
  - [S4] When Temperature equals threshold exactly: Verify if the threshold comparison should be inclusive (>=) or exclusive (>) based on domain rules; here strictly 'above' implies >. (Why: The branch logic assumes strict inequality; if temp == -50.0, the condition 'above' fails, sending it to the 'below' branch, which may be semantically incorrect depending on strictness requirements.)
```

### `L1_focus-on-object-in-range_08ef8e` (L1)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-45', 'scienceworld-task-10-use-thermometer-141', 'scienceworld-task-10-use-thermometer-191', 'scienceworld-task-3-find-living-thing-147']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: focus-on-object-in-range (L1)
Scope: focus_on_object(target_entity:Object∈any interactable entity in the environment[living thing,thermometer])
Typed Interface: Inputs(target_entity: Object = $var.target_entity) -> Outputs(focused_object: Object)
Precondition (I): Agent is in a room and the target entity is located somewhere in the environment.
Target Output (O): The agent is currently focused on the specified target entity.
Done Check (J): System confirms the agent's focus target is the specified target entity.
Control-Flow Workflow:
  S1 [ACTION] Teleport to a room where $var.target_entity is known to exist (e.g., kitchen for thermometer, outside/greenhouse for living things). -> writes: current_room -> S2
  S2 [ACTION] Look around to verify $var.target_entity is present in the current room. -> writes: target_entity_visible -> S3
  S3 [BRANCH] If $var.target_entity is visible, proceed to focus; otherwise, search for a different room containing it. [yes->S4, no->S1]
  S4 [ACTION] Execute 'focus on $var.target_entity'. -> writes: focused_object -> S5
  S5 [END_SUCCESS] Postcondition O verified: Agent is focused on $var.target_entity.
Gotchas (Avoid these traps):
  - [S1] When Attempting to 'focus on' an object that is not in the current room or inventory.: Always verify the object's location (via 'look around' or prior knowledge) and teleport to that location before executing 'focus on OBJ'. (Why: The environment restricts actions to objects currently accessible in the agent's immediate context. If the object is in a different room, the 'focus' command fails.)
  - [S1] When Executing a focus/interaction command followed immediately by a teleport or room change.: Always complete the full interaction cycle (e.g., focus, observe, act) in the current room before moving to a new location. (Why: Focus is a stateful action often tied to the current context/location; teleporting breaks the state before verification can occur.)
  - [S1] When The target entity ($var.target_entity) is not present in the current room's observation.: Always verify the existence and location of the target entity in the current room before attempting to focus on it. (Why: Attempting to 'focus on' an object that is not currently visible or in the current room results in a 'No known action matches' error.)
  - [S4] When The target entity is located in a different room than the agent's current location.: If the target is not found locally, navigate to a room where it is known to exist (e.g., kitchen for thermometer, outside/greenhouse for living things) before proceeding. (Why: The agent cannot interact with objects outside its current room context until it teleports to that room.)
```


## AW v610 (当前 3/10 题演化库) — 共 4 条 (L0=3, L1=1)

### `L0_retrieve-spotify-artists_999efa` (L0)

- **verified_task_ids**: `['07b42fd_1']`
- **source**: `07b42fd_1` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: retrieve-spotify-artists (L0)
Scope: list_artists(spotify_app:String=spotify)
Typed Interface: Inputs(spotify_app: String = spotify) -> Outputs(artist_list: List[Object])
Precondition (I): The Spotify application must be accessible.
Target Output (O): A list of all artists in the Spotify application is retrieved and stored in the variable 'artist_list'.
Done Check (J): The variable 'artist_list' contains a non-empty list of artist objects.
Control-Flow Workflow:
  S1 [ACTION] Execute `apis.${$var.spotify_app}.search_artists(query="", page_index=0, page_limit=20)` to fetch the first page of artists without any follower constraints. -> writes: current_page_results -> S2
  S2 [LOOP] Iterate by incrementing `page_index` and re-executing the search action until the response is an empty list `[]`. Append all non-empty results to `artist_list`. -> writes: artist_list [body->S1, done->S3]
  S3 [CHECK] Verify that `artist_list` contains the aggregated data from all pages and is not empty. -> writes: result_var -> S4
  S4 [END_SUCCESS] Postcondition met: complete list of artists retrieved.
Gotchas (Avoid these traps):
  - [S1] When Prematurely adding `min_follower_count` parameter to the `search_artists` API call.: Always separate data retrieval (fetching the full dataset) from data processing (filtering/sorting). Fetch the full list first, then apply filters in a subsequent stage. (Why: It causes the API to return a filtered subset of data instead of the full dataset, violating the requirement to retrieve the 'complete list' before any filtering logic is applied.)
```

### `L0_filter-artists-by-followers_92a1fb` (L0)

- **verified_task_ids**: `['07b42fd_1']`
- **source**: `07b42fd_1` (stage `1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: filter-artists-by-followers (L0)
Scope: filter_artists(artist_list:List[Object]=artist_list, min_followers:Integer=22)
Typed Interface: Inputs(artist_list: List[Object] = artist_list, min_followers: Integer = 22) -> Outputs(qualified_artists: List[Object])
Precondition (I): The variable 'artist_list' must contain the list of all artists.
Target Output (O): A new list 'qualified_artists' is created containing only artists where the follower count is >= 22.
Done Check (J): The variable 'qualified_artists' contains only artists with follower_count >= 22, and no artists with follower_count < 22 are present.
Control-Flow Workflow:
  S1 [ACTION] Fetch the initial batch of artists from the Spotify API and store them in the master list variable $var.artist_list. -> writes: artist_list -> S2
  S2 [LOOP] Iterate through subsequent pages of artists, appending each page's results to $var.artist_list until the API returns an empty list. -> writes: artist_list [body->S3, done->S4]
  S3 [ACTION] Fetch the next page of artists and append them to $var.artist_list. -> writes: artist_list -> S2
  S4 [ACTION] Filter $var.artist_list to create qualified_artists, keeping only artists where follower_count is greater than or equal to $var.min_followers. -> writes: qualified_artists -> S5
  S5 [CHECK] Verify that qualified_artists contains only artists meeting the follower threshold defined by $var.min_followers. -> writes: qualified_artists -> S6
  S6 [END_SUCCESS] Postcondition satisfied: qualified_artists contains exactly the artists with follower_count >= $var.min_followers.
Gotchas (Avoid these traps):
  - [S4] When Using a hardcoded integer for the threshold instead of the variable.: Always reference the input slot as $var.min_followers in the filter condition. (Why: Hardcoding '22' breaks the skill's reusability and violates the 1-to-1 granularity alignment rule.)
  - [S4] When Filtering against a partial list of artists.: Ensure the loop continues until the API returns an empty list before applying the filter. (Why: If the loop terminates early or fails to fetch all pages, the final list will miss qualified artists from subsequent pages.)
```

### `L0_follow-qualified-artists_535800` (L0)

- **verified_task_ids**: `['07b42fd_1']`
- **source**: `07b42fd_1` (stage `2`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`['undeclared_read:S5:current_artist_id']`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: follow-qualified-artists (L0)
Scope: follow_artist(target_artists:List[Object]=qualified_artists)
Typed Interface: Inputs(target_artists: List[Object] = qualified_artists) -> Outputs(result_var: followed_artists)
Precondition (I): The variable 'qualified_artists' must contain the list of artists to follow.
Target Output (O): All artists in 'qualified_artists' have been successfully followed.
Done Check (J): Calling the appropriate Spotify API to check the user's following list returns all artists in 'qualified_artists'.
Control-Flow Workflow:
  S1 [ACTION] Fetch all artist pages from Spotify search (query='') and combine them into a single list. -> writes: all_artists -> S2
  S2 [ACTION] Filter `all_artists` to keep only those where `genre` equals 'classical' and `follower_count` is >= 22, storing the result in `$var.target_artists`. -> writes: qualified_artists -> S3
  S3 [ACTION] Log in to the Spotify app using the supervisor's credentials to obtain a persistent `access_token`. -> writes: access_token -> S4
  S4 [LOOP] Iterate through each artist in `$var.target_artists`. For each iteration, extract the `artist_id`, call `apis.spotify.follow_artist` with the `access_token`, and append the successfully followed artist object to the `followed_artists` list. -> writes: followed_artists [body->S5, done->S6]
  S5 [ACTION] Execute the follow action for the current artist in the loop. -> writes: followed_artists -> S5
  S6 [CHECK] Verify that the length of `followed_artists` equals the length of `$var.target_artists` to ensure all targets were processed. -> writes: result_var -> S7
  S7 [END_SUCCESS] Task completed: all artists in `target_artists` have been followed.
Gotchas (Avoid these traps):
  - [S1] When Assuming a single API call returns all artists when the total dataset exceeds the page limit.: Always loop `page_index` from 0 upwards until the API returns an empty list `[]` before combining results. (Why: The search API returns only a subset (e.g., 20 items) per page. Failing to loop through all pages results in missing artists.)
  - [S3] When Hardcoding credentials or failing to persist the token across code blocks.: Always retrieve the `access_token` via `apis.spotify.login` and store it in a variable for reuse. (Why: Credentials are stored in the `supervisor` app. The token must be retrieved via `apis.spotify.login` and stored in a variable to be reused in subsequent steps.)
  - [S6] When Calling `apis.supervisor.complete_task(answer=...)` for an action task.: Always omit the `answer` parameter in `complete_task()` unless the task explicitly asks for a specific information answer. (Why: The official syntax explicitly forbids passing `answer` for action/modification tasks. Passing it causes the evaluator to reject the completion signal.)
  - When Prematurely adding filtering parameters (like `min_follower_count`) to a 'Retrieve All' or 'List' API call.: Always separate data retrieval (fetching the full dataset) from data processing (filtering/sorting). Fetch the full list first, then apply filters in the next logical step. (Why: It causes the API to return a filtered subset of data instead of the full dataset, violating the requirement to retrieve the 'complete list' before any filtering logic is applied in a subsequent stage.)
```

### `L1_filter-artists-by-min-followers-range_6c2357` (L1)

- **verified_task_ids**: `['07b42fd_1', '07b42fd_2']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: filter-artists-by-min-followers-range (L1)
Scope: filter_artists(artist_list:List[Object]=artist_list, min_followers:Integer∈The minimum number of followers required to qualify an artist[22,23])
Typed Interface: Inputs(artist_list: List[Object] = artist_list, min_followers: Integer = $var.min_followers) -> Outputs(qualified_artists: List[Object])
Precondition (I): The variable 'artist_list' must contain the list of all artists.
Target Output (O): A new list 'qualified_artists' is created containing only artists where the follower count is >= $var.min_followers.
Done Check (J): The variable 'qualified_artists' contains only artists with follower_count >= $var.min_followers, and no artists with follower_count < $var.min_followers are present.
Control-Flow Workflow:
  S1 [ACTION] Fetch the first page of artists and store in $var.artist_list. -> writes: artist_list -> S2
  S2 [LOOP] Iterate through subsequent pages (index +1) of artists, appending each non-empty page to $var.artist_list until the API returns an empty list. -> writes: artist_list [body->S3, done->S4]
  S3 [ACTION] Fetch the next page of artists (incrementing index) and append them to $var.artist_list. -> writes: artist_list -> S2
  S4 [ACTION] Filter $var.artist_list to create qualified_artists, keeping only artists where follower_count >= $var.min_followers. -> writes: qualified_artists -> S5
  S5 [CHECK] Verify that qualified_artists contains only artists meeting the follower threshold defined by $var.min_followers. -> writes: qualified_artists -> S6
  S6 [END_SUCCESS] Postcondition satisfied: qualified_artists contains exactly the artists with follower_count >= $var.min_followers.
Gotchas (Avoid these traps):
  - [S4] When Using a hardcoded integer for the threshold instead of the variable.: Always reference the input slot as $var.min_followers in the filter condition. (Why: Hardcoding a specific integer value breaks the skill's reusability across the planned range of thresholds and violates the 1-to-1 granularity alignment rule.)
  - [S4] When Filtering against a partial list of artists.: Ensure the loop continues until the API returns an empty list before applying the filter. (Why: If the loop terminates early or fails to fetch all pages, the final list will miss qualified artists from subsequent pages.)
  - [S2] When API pagination returns data for page N but not page N+1, causing the loop to terminate prematurely if the check is not explicit.: The loop must explicitly fetch the next page and verify the result is non-empty before deciding to continue or exit. (Why: Without an explicit check for an empty list in the loop condition, the agent may stop fetching pages too early, resulting in missing artists in the final filtered list.)
```


## SW v525 (10 题完整库，含曾引发错命的坏技能对照) — 共 14 条 (L0=10, L1=4)

### `L0_locate-and-focus-pot_90b0ed` (L0)

- **verified_task_ids**: `['scienceworld-task-2a-test-conductivity-412']`
- **source**: `scienceworld-task-2a-test-conductivity-412` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-pot (L0)
Scope: locate_and_focus_object(target_entity:Object=metal pot, target_location:Location=kitchen)
Typed Interface: Inputs(target_entity: Object = metal pot, target_location: Location = kitchen) -> Outputs(focused_object_id: Object)
Precondition (I): Agent is in a room and the kitchen exists.
Target Output (O): The agent is in the kitchen and has successfully focused on the metal pot.
Done Check (J): The agent's current location is 'kitchen' and the focused object is 'metal pot'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> S2
  S2 [ACTION] focus on $var.target_entity -> writes: focused_object_id -> S3
  S3 [CHECK] verify current location is $var.target_location and focused object is $var.target_entity -> S4
  S4 [END_SUCCESS] postcondition O verified: agent in $var.target_location and focused on $var.target_entity
```

### `L0_test-conductivity-and-place_99dbef` (L0)

- **verified_task_ids**: `['scienceworld-task-2a-test-conductivity-412']`
- **source**: `scienceworld-task-2a-test-conductivity-412` (stage `1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: test-conductivity-and-place (L0)
Scope: test_property_and_conditionally_place(conductive_container:Object=blue box, conductivity_threshold:Boolean=conductive, nonconductive_container:Object=orange box, target_entity:Object=metal pot)
Typed Interface: Inputs(conductive_container: Object = blue box, conductivity_threshold: Boolean = conductive, nonconductive_container: Object = orange box, target_entity: Object = metal pot) -> Outputs(final_location: Location)
Precondition (I): The agent has focused on the metal pot.
Target Output (O): The metal pot is placed inside the blue box if conductive, or inside the orange box if nonconductive.
Done Check (J): The metal pot is physically located inside the specified container based on the test result.
Control-Flow Workflow:
  S1 [ACTION] activate stove -> writes: stove_state -> S2
  S2 [ACTION] connect $var.target_entity to stove -> writes: connection_status -> S3
  S3 [BRANCH] check if connection allows current flow ($var.conductivity_threshold) or fails (nonconductive) -> writes: conductivity_result [yes->S4, no->S5]
  S4 [ACTION] move $var.target_entity to $var.conductive_container -> writes: final_location -> S6
  S5 [ACTION] move $var.target_entity to $var.nonconductive_container -> writes: final_location -> S6
  S6 [END_SUCCESS] verify $var.target_entity is inside the correct container based on conductivity
Gotchas (Avoid these traps):
  - [S2] When target_entity is not connected to a power source: Always activate the stove before connecting the target_entity. (Why: The stove must be activated before connecting the target_entity to measure conductivity.)
  - [S3] When target_entity is non-conductive or connection fails: Route to nonconductive_container if connection_status indicates no flow. (Why: If the circuit does not complete or no current flows, the object is non-conductive.)
```

### `L1_locate-and-focus-entity-in-room_7407d1` (L1)

- **verified_task_ids**: `['scienceworld-task-2a-test-conductivity-412', 'scienceworld-task-3-find-living-thing-147']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `["range slot 'target_location' contains placeholder value(s) ['any_room'] in verified_values", "range slot 'target_location' has fewer than 2 distinct verified values (['kitchen']); keep single-value slots concrete", "range slot 'target_entity' contains placeholder value(s) ['found_living_entity'] in verified_values", "range slot 'target_entity' has fewer than 2 distinct verified values (['metal pot']); keep single-value slots concrete"]`

```markdown
### Verified Skill: locate-and-focus-entity-in-room (L1)
Scope: locate_and_focus_object(target_entity:Object∈the item to be tested or focused on[found_living_entity,metal pot], target_location:Location∈room where the target is located[any_room,kitchen])
Typed Interface: Inputs(target_entity: Object = $var.target_entity, target_location: Location = $var.target_location) -> Outputs(focused_object_id: Object)
Precondition (I): Agent is in a room, the target room exists, and the target entity exists within the target room.
Target Output (O): The agent is in the target room and has successfully focused on the target entity.
Done Check (J): The agent's current location matches $var.target_location and the focused object matches $var.target_entity.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> S2
  S2 [ACTION] look around -> S3
  S3 [BRANCH] check if $var.target_entity is visible in current observation [yes->S4, no->S5]
  S4 [ACTION] focus on $var.target_entity -> writes: focused_object_id -> S6
  S5 [ACTION] look at $var.target_entity -> S6
  S6 [CHECK] verify current location is $var.target_location and focused object is $var.target_entity -> S7
  S7 [END_SUCCESS] postcondition O verified: agent in $var.target_location and focused on $var.target_entity
Gotchas (Avoid these traps):
  - [S3] When The target entity is not immediately visible in the current room's observation (e.g., inside a container or obscured).: Ensure the entity is directly visible in the room before attempting to focus, or navigate to the specific container/room containing it. (Why: The 'focus on' action will fail if the entity is not directly perceivable in the current context.)
```

### `L0_locate-and-focus-animal_bab96c` (L0)

- **verified_task_ids**: `['scienceworld-task-3-find-animal-0']`
- **source**: `scienceworld-task-3-find-animal-0` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-animal (L0)
Scope: locate_and_focus_object(target_entity:Object=animal)
Typed Interface: Inputs(target_entity: Object = animal) -> Outputs(focused_animal_id: Object)
Precondition (I): The agent is in a room where the animal might be located.
Target Output (O): The agent has successfully focused on the animal.
Done Check (J): The agent's focus is confirmed on the animal.
Control-Flow Workflow:
  S1 [ACTION] teleport to greenhouse -> S2
  S2 [ACTION] look at bee hive -> S3
  S3 [ACTION] open bee hive -> S4
  S4 [ACTION] look at bee hive -> S5
  S5 [ACTION] focus on adult bee -> writes: focused_animal_id -> S6
  S6 [END_SUCCESS] Agent focus confirmed on the $var.target_entity.
Gotchas (Avoid these traps):
  - [S5] When Attempting to 'focus on' a container (e.g., 'bee hive') or assuming 'look around' reveals container contents.: Always 'look at' containers to find items inside them before attempting to interact with or focus on those items. (Why: 'Look around' only lists items in the room, not inside containers. Containers must be 'looked at' to see contents. 'Focus' targets the specific entity (e.g., 'adult bee'), not the container holding it.)
```

### `L0_teleport-to-outside_cd6720` (L0)

- **verified_task_ids**: `['scienceworld-task-6-lifespan-(longest-lived-then-shortest-lived)-52']`
- **source**: `scienceworld-task-6-lifespan-(longest-lived-then-shortest-lived)-52` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: teleport-to-outside (L0)
Scope: teleport_to_location(target_location:Location=outside)
Typed Interface: Inputs(target_location: Location = outside) -> Outputs(current_room: String)
Precondition (I): Agent is in the 'kitchen' (or any room).
Target Output (O): Agent is currently located in the 'outside' room.
Done Check (J): The environment state confirms the agent's location is 'outside'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> writes: current_room -> S2
  S2 [CHECK] Verify agent location matches $var.target_location -> writes: current_room -> S3
  S3 [END_SUCCESS] Postcondition O verified: Agent is in $var.target_location
Gotchas (Avoid these traps):
  - [S2] When Agent teleports to the target room but immediately attempts to examine items without verifying location first.: Always verify the agent's current location matches the target variable before executing dependent actions. (Why: If the precondition (location) is not explicitly verified before proceeding to item inspection, the agent may fail subsequent subtasks if the teleportation failed or if the environment state changed.)
  - When Teleporting successfully to the target room and performing 'look around' to see a list of items.: After teleporting to a room containing multiple potential targets, you must explicitly 'examine' each target object to retrieve its properties before making comparisons or selections. (Why: The task requires specific attribute data (lifespan) which is only revealed by 'examine' actions, not just 'look around'. 'Look around' only provides a list of visible objects, not their properties.)
```

### `L0_locate-and-focus-thermometer_c7a579` (L0)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-45', 'scienceworld-task-10-use-thermometer-141']`
- **source**: `scienceworld-task-10-use-thermometer-141` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-thermometer (L0)
Scope: locate_and_focus_object(target_entity:Object=thermometer, target_location:Location=living room)
Typed Interface: Inputs(target_entity: Object = thermometer, target_location: Location = living room) -> Outputs(focused_thermometer: Object)
Precondition (I): Agent is in the bedroom.
Target Output (O): Agent is in the living room and has successfully focused on the thermometer.
Done Check (J): Agent's current location is 'living room' and the focused object is 'thermometer'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> writes: current_location -> S2
  S2 [ACTION] look around -> writes: room_contents -> S3
  S3 [BRANCH] Check if $var.target_entity is present in room_contents -> writes: entity_found [yes->S4, no->S5]
  S4 [ACTION] focus on $var.target_entity -> writes: focused_thermometer -> S6
  S5 [ACTION] teleport to kitchen -> writes: current_location -> S7
  S6 [END_SUCCESS] Agent is in target location and focused on target entity
  S7 [END_FAILURE] Target entity not found in any accessible room after fallback search
Gotchas (Avoid these traps):
  - [S4] When Attempting to use a specific object name directly in the 'focus on' command without adhering to the strict 'focus on OBJ' syntax pattern.: Always use the canonical action syntax 'focus on <object_name>' where <object_name> is the exact name of the object, ensuring the parser recognizes the intent to set focus rather than interpreting the input as a malformed command. (Why: The environment's action parser rejects commands that do not match the expected syntax template (e.g., 'focus on thermometer' is treated as a literal string or invalid command rather than targeting the object named 'thermometer'), causing the action to fail and the agent to drift to the next logical step prematurely.)
  - [S3] When Agent teleports to the correct room but the target object is not listed in the initial 'look around' output.: Always verify the target object exists in the current room's 'look around' output before attempting to focus on it. If the target is not listed, use 'look at <target>' to reveal it, rather than inspecting unrelated items. (Why: The agent assumes the target is missing or tries to find it by inspecting every other object, wasting steps and failing the 'focus' precondition.)
```

### `L0_measure-temperature-and-conditionally-place_a777c3` (L0)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-141']`
- **source**: `scienceworld-task-10-use-thermometer-141` (stage `2`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: measure-temperature-and-conditionally-place (L0)
Scope: measure_temperature_and_conditionally_place(above_threshold_container:Object=green box, below_threshold_container:Object=blue box, target_entity:Object=unknown substance B, temperature_threshold:Number=-50.0)
Typed Interface: Inputs(above_threshold_container: Object = green box, below_threshold_container: Object = blue box, target_entity: Object = unknown substance B, temperature_threshold: Number = -50.0) -> Outputs(measured_temperature: Number)
Precondition (I): Agent is in the living room and has focused on the unknown substance B.
Target Output (O): The unknown substance B is placed inside the green box if its temperature is above -50.0 degrees celsius, or inside the blue box if its temperature is below -50.0 degrees celsius.
Done Check (J): The unknown substance B is inside the green box if measured temperature > -50.0, or inside the blue box if measured temperature < -50.0.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.target_entity -> S2
  S2 [ACTION] focus on $var.target_entity -> S3
  S3 [ACTION] examine $var.target_entity -> writes: measured_temperature -> S4
  S4 [BRANCH] Compare measured temperature against $var.temperature_threshold [yes->S5, no->S6]
  S5 [ACTION] move $var.target_entity to $var.above_threshold_container -> S7
  S6 [ACTION] move $var.target_entity to $var.below_threshold_container -> S7
  S7 [END_SUCCESS] Target entity placed in correct container based on temperature
Gotchas (Avoid these traps):
  - [S1] When Agent attempts to pick up target_entity without it being in the current room inventory.: Ensure the target_entity is accessible in the current room before picking it up. (Why: The 'pick up' action fails if the object is not in the current room or inventory.)
  - [S4] When Measured temperature equals the temperature_threshold exactly.: Ensure the comparison logic accounts for equality if the domain requires inclusive thresholds, or verify the threshold value is strictly non-equal to the measured value in this specific task definition. (Why: The branch logic uses strict inequality (> and <). If temperature == temperature_threshold, neither branch executes the intended placement logic, causing the task to stall or fail.)
```

### `L1_measure-temperature-and-conditionally-place-l1_fa69a8` (L1)

- **verified_task_ids**: `['scienceworld-task-10-use-thermometer-141', 'scienceworld-task-10-use-thermometer-191']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: measure-temperature-and-conditionally-place-l1 (L1)
Scope: measure_temperature_and_conditionally_place(above_threshold_container:Object∈container for items above threshold[green box,yellow box], below_threshold_container:Object∈container for items below threshold[blue box,purple box], target_entity:Object=unknown substance B, temperature_threshold:Number∈threshold value in degrees celsius[-50.0,100.0])
Typed Interface: Inputs(above_threshold_container: Object = $var.above_threshold_container, below_threshold_container: Object = $var.below_threshold_container, target_entity: Object = unknown substance B, temperature_threshold: Number = $var.temperature_threshold) -> Outputs(measured_temperature: Number)
Precondition (I): Agent is in the room containing the target_entity and has focused on the target_entity.
Target Output (O): The target_entity is placed inside the above_threshold_container if its temperature is above temperature_threshold, or inside the below_threshold_container if its temperature is below temperature_threshold.
Done Check (J): The target_entity is physically located inside the correct container (above_threshold_container or below_threshold_container) based on the measured temperature relative to temperature_threshold.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.target_entity -> S2
  S2 [ACTION] focus on $var.target_entity -> S3
  S3 [ACTION] examine $var.target_entity -> writes: measured_temperature -> S4
  S4 [BRANCH] Compare measured temperature against $var.temperature_threshold [yes->S5, no->S6]
  S5 [ACTION] move $var.target_entity to $var.above_threshold_container -> S7
  S6 [ACTION] move $var.target_entity to $var.below_threshold_container -> S7
  S7 [END_SUCCESS] Target entity placed in correct container based on temperature
Gotchas (Avoid these traps):
  - [S1] When Agent attempts to pick up target_entity without it being in the current room inventory.: Ensure the target_entity is accessible in the current room before picking it up. (Why: The 'pick up' action fails if the object is not in the current room or inventory.)
  - [S4] When Measured temperature equals the temperature_threshold exactly.: Ensure the comparison logic accounts for equality if the domain requires inclusive thresholds, or verify the threshold value is strictly non-equal to the measured value in this specific task definition. (Why: The branch logic uses strict inequality (> and <). If temperature == temperature_threshold, neither branch executes the intended placement logic, causing the task to stall or fail.)
```

### `L0_locate-and-focus-thermometer_ff169e` (L0)

- **verified_task_ids**: `['scienceworld-task-10-measure-melting-point-(known-substance)-99']`
- **source**: `scienceworld-task-10-measure-melting-point-(known-substance)-99` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-thermometer (L0)
Scope: locate_and_focus_object(target_entity:Object=thermometer, target_location:Location=kitchen)
Typed Interface: Inputs(target_entity: Object = thermometer, target_location: Location = kitchen) -> Outputs(focused_entity: Object)
Precondition (I): Agent is in the art studio.
Target Output (O): Agent is in the kitchen and has successfully focused on the thermometer.
Done Check (J): Agent location is 'kitchen' and the focused object is 'thermometer'.
Control-Flow Workflow:
  S1 [ACTION] teleport to $var.target_location -> S2
  S2 [ACTION] focus on $var.target_entity -> writes: focused_entity -> S3
  S3 [CHECK] Verify agent location is $var.target_location and focused object is $var.target_entity -> S4
  S4 [END_SUCCESS] Postcondition O satisfied: Agent is in $var.target_location and focused on $var.target_entity.
Gotchas (Avoid these traps):
  - [S1] When Agent teleports to the correct room but fails to execute the specific interaction required.: After teleporting to a target room, immediately execute the specific 'focus on OBJ' action for the target item; do not substitute with 'look around' unless explicitly required to find the item's location first. (Why: Teleporting satisfies the location constraint, but the task requires a specific state change (focusing) that 'look around' does not trigger. The agent confused 'observing the room' with 'focusing on a specific item'.)
  - [S2] When Agent attempts to focus on an object not present in the current room.: Ensure the target entity is accessible in the current context before executing the focus action. (Why: The 'focus on' action fails if the target entity is not in the current location or inventory, causing the workflow to stall without explicit error handling.)
```

### `L0_measure-temperature-and-conditionally-place_30b4b2` (L0)

- **verified_task_ids**: `['scienceworld-task-10-measure-melting-point-(known-substance)-99']`
- **source**: `scienceworld-task-10-measure-melting-point-(known-substance)-99` (stage `2`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: measure-temperature-and-conditionally-place (L0)
Scope: measure_temperature_and_conditionally_place(above_threshold_container:Object=green box, below_threshold_container:Object=blue box, target_entity:Object=mercury, temperature_threshold:Number=50.0)
Typed Interface: Inputs(above_threshold_container: Object = green box, below_threshold_container: Object = blue box, target_entity: Object = mercury, temperature_threshold: Number = 50.0) -> Outputs(focused_entity: Object)
Precondition (I): Agent is in the kitchen and has focused on the mercury.
Target Output (O): Agent has measured the temperature and is now focused on either the green box (if > 50.0) or the blue box (if < 50.0).
Done Check (J): Agent location is 'kitchen' and the focused object is either 'green box' or 'blue box' depending on the measured temperature relative to 50.0.
Control-Flow Workflow:
  S1 [ACTION] use $var.target_entity on thermometer -> writes: measured_temp -> S2
  S2 [CHECK] Verify if measured_temp > $var.temperature_threshold -> writes: temp_above -> S3
  S3 [BRANCH] Select focus target based on temp_above -> writes: focused_entity [yes->S4, no->S5]
  S4 [ACTION] focus on $var.above_threshold_container -> writes: focused_entity -> S6
  S5 [ACTION] focus on $var.below_threshold_container -> writes: focused_entity -> S6
  S6 [END_SUCCESS] Postcondition verified: focused_entity is set correctly
Gotchas (Avoid these traps):
  - [S1] When Performing a measurement action ('use thermometer') breaks the 'focus' state on the target object (mercury).: Always re-focus on the primary target object (mercury) immediately after performing a measurement action before executing conditional logic or secondary focus commands. (Why: The conditional logic depends on the mercury being the active context. Once the agent switches focus to the thermometer to measure, the mercury is no longer the active focus, causing the subsequent 'focus on blue box' command to fail validation.)
```

### `L1_measure-temperature-and-conditionally-place-l1_4644b0` (L1)

- **verified_task_ids**: `['scienceworld-task-10-measure-melting-point-(known-substance)-99', 'scienceworld-task-10-use-thermometer-141']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: measure-temperature-and-conditionally-place-l1 (L1)
Scope: measure_temperature_and_conditionally_place(above_threshold_container:Object=green box, below_threshold_container:Object=blue box, target_entity:Object∈substance to measure[mercury,unknown substance B], temperature_threshold:Number∈threshold value in degrees celsius[-50.0,50.0])
Typed Interface: Inputs(above_threshold_container: Object = green box, below_threshold_container: Object = blue box, target_entity: Object = $var.target_entity, temperature_threshold: Number = $var.temperature_threshold) -> Outputs(result_var: Object)
Precondition (I): Agent is in a location where the target_entity is accessible and has not yet focused on the target_entity.
Target Output (O): Agent has measured the temperature of the target_entity and moved it to either the above_threshold_container (if temp > threshold) or the below_threshold_container (if temp <= threshold), with the agent focused on the target_entity.
Done Check (J): Agent location allows access to the target_entity, the measured temperature is recorded, and the target_entity is located in the correct container based on the comparison of measured temperature and temperature_threshold.
Control-Flow Workflow:
  S1 [ACTION] pick up $var.target_entity -> S2
  S2 [ACTION] focus on $var.target_entity -> S3
  S3 [ACTION] examine $var.target_entity -> writes: measured_temperature -> S4
  S4 [BRANCH] Compare measured_temperature against $var.temperature_threshold [yes->S5, no->S6]
  S5 [ACTION] move $var.target_entity to $var.above_threshold_container -> S7
  S6 [ACTION] move $var.target_entity to $var.below_threshold_container -> S7
  S7 [END_SUCCESS] Target entity placed in correct container based on temperature
Gotchas (Avoid these traps):
  - [S1] When Performing a pick up action without prior focus on the target_entity.: Always focus on the target_entity before performing any interaction action like pick up or examine. (Why: The agent cannot interact with an object unless it is currently focused on it; attempting to pick up an unfocused object will fail.)
  - [S2] When Performing an examine action without prior focus on the target_entity.: Ensure the target_entity is focused before executing the examine action. (Why: Similar to pick up, the agent cannot examine an object unless it is currently focused on it.)
  - [S3] When Moving the target_entity to a container when the agent is not in the same location as the container.: Ensure the agent is in the same location as both the target_entity and the destination container before executing the move action. (Why: The move action requires the agent to be in the same location as the target_entity and the destination container; teleporting to the container's location may be necessary if not already there.)
  - [S1] When Performing a measurement action ('use thermometer') breaks the 'focus' state on the target object (mercury).: Always re-focus on the primary target object (mercury) immediately after performing a measurement action before executing conditional logic or secondary focus commands. (Why: The conditional logic depends on the mercury being the active context. Once the agent switches focus to the thermometer to measure, the mercury is no longer the active focus, causing the subsequent 'focus on blue box' command to fail validation.)
```

### `L0_locate-and-focus-plant_c5babf` (L0)

- **verified_task_ids**: `['scienceworld-task-3-find-plant-70']`
- **source**: `scienceworld-task-3-find-plant-70` (stage `0`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: locate-and-focus-plant (L0)
Scope: locate_and_focus_object(target_entity:Object=plant)
Typed Interface: Inputs(target_entity: Object = plant) -> Outputs(focused_entity_id: Object)
Precondition (I): Agent is in the living room.
Target Output (O): The agent has successfully focused on the plant.
Done Check (J): The agent's focus is on the plant.
Control-Flow Workflow:
  S1 [ACTION] teleport to greenhouse -> S2
  S2 [ACTION] look around -> S3
  S3 [BRANCH] Check if $var.target_entity is visible in the current room description. [yes->S4, no->S5]
  S4 [ACTION] pick up $var.target_entity -> writes: inventory_items -> S6
  S5 [ACTION] teleport to living room -> S2
  S6 [ACTION] focus on $var.target_entity -> writes: focused_entity_id -> S7
  S7 [END_SUCCESS] Agent is focused on $var.target_entity.
Gotchas (Avoid these traps):
  - [S4] When Attempting to pick up or move an item that is inside a container (e.g., 'apple tree' inside 'flower pot 1') without first picking it up.: Always verify if the target object is inside a container. If so, execute 'pick up OBJ' to transfer the item to the inventory before attempting to 'move' or 'focus' on it. (Why: The 'pick up' action requires the object to be in a container or on the ground. If the object is nested inside another object, the agent must first execute 'pick up' on the nested object to transfer it to their inventory.)
```

### `L0_move-plant-to-yellow-box_f3f1c6` (L0)

- **verified_task_ids**: `['scienceworld-task-3-find-plant-70']`
- **source**: `scienceworld-task-3-find-plant-70` (stage `1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: move-plant-to-yellow-box (L0)
Scope: move_obj_to_obj(destination_container:Object=yellow box, source_object:Object=plant)
Typed Interface: Inputs(destination_container: Object = yellow box, source_object: Object = plant) -> Outputs(verified state)
Precondition (I): The plant is located and focused on; the yellow box exists in the bathroom.
Target Output (O): The plant is inside the yellow box in the bathroom.
Done Check (J): The plant is inside the yellow box.
Control-Flow Workflow:
  S1 [ACTION] teleport to bathroom -> S2
  S2 [ACTION] move $var.source_object to $var.destination_container -> S3
  S3 [END_SUCCESS] $var.source_object is inside the $var.destination_container.
```

### `L1_move-object-to-container_48d208` (L1)

- **verified_task_ids**: `['scienceworld-task-3-find-plant-70', 'scienceworld-task-3-find-plant-131', 'scienceworld-task-3-find-animal-54']`
- **source**: `` (stage `-1`)
- **infoflow_valid**: `True` | errors=`[]` | warnings=`[]`
- **granularity_alignment_issues**: `[]`

```markdown
### Verified Skill: move-object-to-container (L1)
Scope: move_obj_to_obj(destination_container:Object∈the container to receive the item[purple box,red box,yellow box], source_object:Object∈the item to be moved[animal,plant])
Typed Interface: Inputs(destination_container: Object = $var.destination_container, source_object: Object = $var.source_object) -> Outputs(result_var: Object)
Precondition (I): The agent is focused on a valid object (plant or animal) and the target container (yellow box, purple box, or red box) exists in the current environment.
Target Output (O): The specified object is successfully located and placed inside the specified container.
Done Check (J): The object is physically located inside the specified container.
Control-Flow Workflow:
  S1 [ACTION] teleport to the room containing $var.destination_container -> S2
  S2 [BRANCH] check if $var.source_object is in inventory -> writes: source_in_inventory [yes->S3, no->S4]
  S3 [ACTION] move $var.source_object to $var.destination_container -> S5
  S4 [ACTION] pick up $var.source_object -> writes: source_in_inventory -> S5
  S5 [ACTION] move $var.source_object to $var.destination_container -> S6
  S6 [END_SUCCESS] $var.source_object is inside $var.destination_container -> writes: result_var
Gotchas (Avoid these traps):
  - [S1] When The target object is located in a different room than the target container (e.g., plant in greenhouse, container in bathroom).: Always verify the location of the source object before or after teleporting to the destination container's room; if mismatch, teleport to the object's location first. (Why: The agent teleports to the container's room but fails to locate the object there, leading to a failed move attempt.)
  - [S4] When Attempting to 'move' an object that is not currently in the agent's inventory.: Check inventory status; if the object is not held, execute 'pick up $var.source_object' before attempting to move. (Why: The 'move' action requires the source object to be held by the agent. If the object is in a container or the environment, 'pick up' must be executed first.)
  - [S5] When Using incorrect syntax for the move command (e.g., missing 'the' or using wrong object names).: Ensure the exact string format 'move <object_name> to <container_name>' matches the environment's action schema; fallback to 'pick up' if direct move fails. (Why: The environment parser may reject 'move X to Y' if strict article matching is required or if the object name is ambiguous.)
```
