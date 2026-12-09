"""Phase 1F-C 独立 30 道复杂长程任务结构测试集生成器与冻结校验器。

覆盖：
- 10 道 ScienceWorld 复杂长程实验任务（`CT01`–`CT10`）
- 10 道 AppWorld 复杂多应用工作流任务（`CT11`–`CT20`）
- 10 道通用多阶段并行/条件分支/回退复杂任务（`CT21`–`CT30`）

每道任务人工标注：必要事件集合（含 critical 标记、谓词、对象、工具、目的地、输入/输出、前置/后置/中间状态）、
有向依赖边 DAG、并行事件组、条件分支与最终端到端验收标准。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List


def _ev(
    eid: str,
    pred: str,
    obj: str,
    inputs: List[str],
    outputs: List[str],
    pre: str,
    post: str,
    s_mid: str,
    tool: str = "default_in_env",
    dest: str = "default_in_env",
    critical: bool = True,
) -> Dict[str, Any]:
    return {
        "event_id": eid,
        "predicate": pred,
        "object": obj,
        "tool": tool,
        "destination": dest,
        "critical": critical,
        "inputs": inputs,
        "outputs": outputs,
        "precondition": pre,
        "postcondition": post,
        "intermediate_state": s_mid,
    }


def _task(
    tid: str,
    env: str,
    instruction: str,
    events: List[Dict[str, Any]],
    deps: List[List[str]],
    parallel: List[List[str]],
    branches: List[Dict[str, str]],
    final_criteria: List[str],
) -> Dict[str, Any]:
    return {
        "task_id": tid,
        "env_domain": env,
        "instruction": instruction,
        "required_events": events,
        "dependencies": deps,
        "parallel_groups": parallel,
        "conditional_branches": branches,
        "final_acceptance_criteria": final_criteria,
    }


def build_30_complex_tasks() -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = [
        # --- ScienceWorld 10 tasks (CT01-CT10) ---
        _task(
            "CT01", "scienceworld",
            "Grow a banana fruit by collecting two banana seeds, filling two flower pots with soil, planting the seeds, watering both pots, opening the bee hive for pollination, waiting for fruit growth, and focusing on the grown banana.",
            [
                _ev("E1", "pick_up", "banana seeds", ["seed jar"], ["seeds_in_inv"], "seeds in seed jar", "holding 2 banana seeds", "S_mid_1: seeds held"),
                _ev("E2", "move", "soil", ["soil source"], ["pots_with_soil"], "pots empty", "2 flower pots contain soil", "S_mid_2: soil ready", dest="flower pots"),
                _ev("E3", "plant", "banana seeds", ["seeds_in_inv", "pots_with_soil"], ["planted_pots"], "holding seeds & soil ready", "seeds planted in 2 pots", "S_mid_3: seeds planted", dest="flower pots"),
                _ev("E4", "water", "flower pots", ["planted_pots", "water"], ["watered_pots"], "seeds planted", "soil moist in both pots", "S_mid_4: pots watered"),
                _ev("E5", "open", "bee hive", ["closed_hive"], ["bees_released"], "hive door closed", "hive door open for pollination", "S_mid_5: pollination enabled"),
                _ev("E6", "wait", "growth_cycle", ["watered_pots", "bees_released"], ["grown_banana"], "pollinated plants growing", "ripe banana visible", "S_mid_6: banana grown"),
                _ev("E7", "focus_on", "banana", ["grown_banana"], ["task_done"], "ripe banana present", "agent focused on grown banana", "S_mid_7: final focus"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E6"], ["E5", "E6"], ["E6", "E7"]],
            [["E1", "E2"], ["E4", "E5"]],
            [],
            ["2 plants grown and cross-pollinated", "focused on grown banana"],
        ),
        _task(
            "CT02", "scienceworld",
            "Locate unknown substance M in the workshop, build a closed circuit with a battery, polarized wires, and a blue light bulb, connect substance M across the gap, inspect whether the bulb lights up, and move substance M to the blue box if conductive or to the orange box otherwise.",
            [
                _ev("E1", "locate", "substance M", ["workshop"], ["substance_loc"], "agent in start room", "substance M located & focused", "S_mid_1: substance M located", dest="workshop"),
                _ev("E2", "connect", "circuit", ["battery", "wires", "blue light bulb", "substance_loc"], ["wired_circuit"], "components disconnected", "substance M wired in series with terminals", "S_mid_2: circuit wired", tool="wires"),
                _ev("E3", "inspect", "blue light bulb", ["wired_circuit"], ["conductivity_result"], "circuit wired", "bulb lit/unlit observed", "S_mid_3: conductivity determined"),
                _ev("E4", "move", "substance M", ["conductivity_result"], ["placed_substance"], "conductivity known", "substance M placed in matching box", "S_mid_4: conditionally placed", dest="blue box or orange box"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"]],
            [],
            [{"condition": "bulb lights up (conductive)", "true_event": "move substance M to blue box", "false_event": "move substance M to orange box"}],
            ["substance M tested in valid circuit", "moved to correct conductivity box"],
        ),
        _task(
            "CT03", "scienceworld",
            "Locate the thermometer, locate liquid mercury, measure the temperature of mercury using the thermometer, and if the reading is below 50 degrees move mercury to the blue box otherwise move it to the green box.",
            [
                _ev("E1", "pick_up", "thermometer", ["env"], ["thermometer_held"], "thermometer in env", "thermometer in inventory", "S_mid_1: thermometer ready"),
                _ev("E2", "locate", "mercury", ["env"], ["mercury_loc"], "mercury in env", "mercury located", "S_mid_2: mercury located"),
                _ev("E3", "measure", "mercury", ["thermometer_held", "mercury_loc"], ["temp_reading"], "thermometer held & mercury present", "numeric temperature observed", "S_mid_3: temp measured", tool="thermometer"),
                _ev("E4", "move", "mercury", ["temp_reading"], ["mercury_placed"], "temperature known", "mercury placed in threshold box", "S_mid_4: placed by threshold", dest="blue box or green box"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"]],
            [["E1", "E2"]],
            [{"condition": "temperature < 50C", "true_event": "move mercury to blue box", "false_event": "move mercury to green box"}],
            ["mercury measured with thermometer", "placed in correct temperature box"],
        ),
        _task(
            "CT04", "scienceworld",
            "Boil water in a metal pot by picking up the metal pot, filling it with water at the sink, placing it on the stove, activating the stove, measuring the water temperature until it reaches 100 degrees, and focusing on the steam.",
            [
                _ev("E1", "pick_up", "metal pot", ["kitchen"], ["pot_held"], "pot on shelf", "holding metal pot", "S_mid_1: pot held"),
                _ev("E2", "pour", "water", ["pot_held", "sink"], ["pot_with_water"], "pot held at sink", "water inside metal pot", "S_mid_2: water filled", dest="metal pot"),
                _ev("E3", "move", "metal pot", ["pot_with_water"], ["pot_on_stove"], "pot filled", "pot placed on stove", "S_mid_3: pot on stove", dest="stove"),
                _ev("E4", "activate", "stove", ["pot_on_stove"], ["heating_active"], "stove off", "stove activated", "S_mid_4: stove active"),
                _ev("E5", "measure", "water", ["heating_active", "thermometer"], ["boiling_observed"], "water heating", "temperature >= 100C & steam formed", "S_mid_5: boiling reached", tool="thermometer"),
                _ev("E6", "focus_on", "steam", ["boiling_observed"], ["task_done"], "steam visible", "focused on steam", "S_mid_6: final focus"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"], ["E5", "E6"]],
            [],
            [],
            ["water boiled to steam", "focused on steam"],
        ),
        _task(
            "CT05", "scienceworld",
            "Create green paint by finding blue paint and yellow paint in the art studio, pouring both paints into an empty jug, mixing the jug, verifying the resulting color is green, and focusing on the green paint.",
            [
                _ev("E1", "pick_up", "blue paint", ["art studio"], ["blue_held"], "blue paint in studio", "holding blue paint", "S_mid_1: blue paint held"),
                _ev("E2", "pick_up", "yellow paint", ["art studio"], ["yellow_held"], "yellow paint in studio", "holding yellow paint", "S_mid_2: yellow paint held"),
                _ev("E3", "pour", "blue and yellow paint", ["blue_held", "yellow_held", "empty jug"], ["unmixed_jug"], "both paints held", "both paints inside jug", "S_mid_3: paints poured", dest="empty jug"),
                _ev("E4", "mix", "jug", ["unmixed_jug"], ["green_paint"], "both paints in jug", "jug mixed into green paint", "S_mid_4: mixed"),
                _ev("E5", "focus_on", "green paint", ["green_paint"], ["task_done"], "green paint verified", "focused on green paint", "S_mid_5: focused"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E2"]],
            [],
            ["blue and yellow mixed", "focused on green paint"],
        ),
        _task(
            "CT06", "scienceworld",
            "Teleport outside, inspect every living animal, determine which animal has the longest lifespan and which has the shortest lifespan, focus on the longest-lived animal first, and then focus on the shortest-lived animal.",
            [
                _ev("E1", "teleport", "outside", ["start_room"], ["at_outside"], "in start room", "agent outside", "S_mid_1: outside", dest="outside"),
                _ev("E2", "examine", "animals", ["at_outside"], ["animal_list"], "outside", "all animals observed", "S_mid_2: animals surveyed"),
                _ev("E3", "calculate", "lifespans", ["animal_list"], ["extremal_pair"], "animal list known", "longest & shortest identified", "S_mid_3: extrema computed"),
                _ev("E4", "focus_on", "longest-lived animal", ["extremal_pair"], ["first_focused"], "extrema computed", "focused on longest-lived", "S_mid_4: first focus"),
                _ev("E5", "focus_on", "shortest-lived animal", ["first_focused", "extremal_pair"], ["task_done"], "first focused", "focused on shortest-lived", "S_mid_5: second focus"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [],
            ["longest-lived focused first", "shortest-lived focused second"],
        ),
        _task(
            "CT07", "scienceworld",
            "Find all metallic containers that have been heated but not yet cooled, check whether the designated zone is occupied, and if unoccupied place exactly two of them into the designated zone otherwise clear the zone first.",
            [
                _ev("E1", "locate", "metallic containers", ["env"], ["candidate_containers"], "in env", "all metallic containers found", "S_mid_1: containers found"),
                _ev("E2", "filter", "heated uncooled containers", ["candidate_containers"], ["filtered_containers"], "containers found", "filtered to heated & not cooled", "S_mid_2: filtered"),
                _ev("E3", "inspect", "designated zone", ["env"], ["zone_status"], "zone exists", "occupancy checked", "S_mid_3: occupancy known"),
                _ev("E4", "remove", "blocking items", ["zone_status"], ["zone_clear"], "zone occupied", "zone cleared", "S_mid_4: zone cleared", critical=False),
                _ev("E5", "move", "2 metallic containers", ["filtered_containers", "zone_status"], ["placed_two"], "zone unoccupied & >=2 containers", "exactly 2 placed in zone", "S_mid_5: 2 placed", dest="designated zone"),
            ],
            [["E1", "E2"], ["E3", "E4"], ["E2", "E5"], ["E3", "E5"]],
            [["E1", "E3"]],
            [{"condition": "designated zone is occupied", "true_event": "clear blocking items then move 2 containers", "false_event": "directly move 2 containers"}],
            ["exactly 2 heated uncooled metallic containers placed", "zone occupancy respected"],
        ),
        _task(
            "CT08", "scienceworld",
            "Melt an ice cube by retrieving ice from the freezer, putting it in a metal pot on the stove, activating the stove, waiting until liquid water is observed, and deactivating the stove.",
            [
                _ev("E1", "pick_up", "ice cube", ["freezer"], ["ice_held"], "ice in freezer", "holding ice cube", "S_mid_1: ice held"),
                _ev("E2", "move", "ice cube", ["ice_held", "metal pot"], ["ice_in_pot"], "holding ice", "ice inside metal pot on stove", "S_mid_2: ice on stove", dest="metal pot"),
                _ev("E3", "activate", "stove", ["ice_in_pot"], ["stove_on"], "stove off", "stove heating", "S_mid_3: heating"),
                _ev("E4", "wait", "melting", ["stove_on"], ["liquid_water"], "ice heating", "liquid water observed", "S_mid_4: melted"),
                _ev("E5", "deactivate", "stove", ["liquid_water"], ["task_done"], "water melted", "stove safely off", "S_mid_5: stove off"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [],
            ["ice melted to water", "stove deactivated"],
        ),
        _task(
            "CT09", "scienceworld",
            "Find an animal in the house, verify it is a living animal rather than a plant or toy, focus on it, pick it up, and move it into the red box.",
            [
                _ev("E1", "locate", "animal", ["house"], ["animal_found"], "in start room", "animal visible in room", "S_mid_1: animal found"),
                _ev("E2", "verify", "living animal", ["animal_found"], ["verified_animal"], "candidate found", "confirmed living animal", "S_mid_2: verified"),
                _ev("E3", "focus_on", "animal", ["verified_animal"], ["animal_focused"], "animal verified", "focused on animal", "S_mid_3: focused"),
                _ev("E4", "pick_up", "animal", ["animal_focused"], ["animal_held"], "focused", "animal in inventory", "S_mid_4: held"),
                _ev("E5", "move", "animal", ["animal_held", "red box"], ["task_done"], "animal held", "animal inside red box", "S_mid_5: moved to red box", dest="red box"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [],
            ["living animal verified and focused", "animal inside red box"],
        ),
        _task(
            "CT10", "scienceworld",
            "Test the pH of unknown liquid X by picking up litmus paper, dipping it into liquid X, observing the color change, and placing liquid X into the acid box if red or the base box if blue.",
            [
                _ev("E1", "pick_up", "litmus paper", ["lab"], ["paper_held"], "litmus paper available", "holding litmus paper", "S_mid_1: paper held"),
                _ev("E2", "use", "unknown liquid X", ["paper_held", "liquid X"], ["color_obs"], "paper held & liquid X present", "red or blue color observed", "S_mid_2: color observed", tool="litmus paper"),
                _ev("E3", "move", "unknown liquid X", ["color_obs"], ["task_done"], "pH class known", "liquid X placed in acid or base box", "S_mid_3: classified", dest="acid box or base box"),
            ],
            [["E1", "E2"], ["E2", "E3"]],
            [],
            [{"condition": "litmus turns red", "true_event": "move liquid X to acid box", "false_event": "move liquid X to base box"}],
            ["pH measured with litmus paper", "moved to matching pH box"],
        ),

        # --- AppWorld 10 tasks (CT11-CT20) ---
        _task(
            "CT11", "appworld",
            "Authenticate to the phone app, fetch all pages of alarms, shift the 'Go to sleep' alarm 20 minutes later, disable every other enabled alarm without deleting any alarm, verify final alarm states across all pages, and complete the task.",
            [
                _ev("E1", "login", "phone app", ["credentials"], ["phone_token"], "unauthenticated", "valid phone access_token", "S_mid_1: logged in"),
                _ev("E2", "list", "alarms", ["phone_token"], ["all_alarms"], "logged in", "all pages of alarms collected", "S_mid_2: full alarm list"),
                _ev("E3", "shift", "Go to sleep alarm", ["phone_token", "all_alarms"], ["alarm_shifted"], "original time known", "Go to sleep alarm shifted +20m", "S_mid_3: sleep alarm updated"),
                _ev("E4", "disable", "other alarms", ["phone_token", "all_alarms"], ["others_disabled"], "all alarms known", "all non-sleep alarms disabled", "S_mid_4: others disabled"),
                _ev("E5", "verify", "alarms", ["phone_token", "alarm_shifted", "others_disabled"], ["verified_alarms"], "updates applied", "all pages re-verified", "S_mid_5: verified"),
                _ev("E6", "complete", "task", ["verified_alarms"], ["task_done"], "all changes verified", "complete_task() called without answer", "S_mid_6: submitted"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"], ["E3", "E5"], ["E4", "E5"], ["E5", "E6"]],
            [["E3", "E4"]],
            [],
            ["Go to sleep alarm moved +20m", "all other alarms disabled not deleted", "complete_task() invoked cleanly"],
        ),
        _task(
            "CT12", "appworld",
            "Find Robert's email in phone contacts, log into Venmo, retrieve all paginated sent payment requests to Robert, identify the most recent request amount, send a Venmo refund transaction to Robert for that exact amount, and complete the task.",
            [
                _ev("E1", "search", "Robert contact", ["phone_app"], ["robert_email"], "phone app accessible", "Robert email retrieved", "S_mid_1: email found"),
                _ev("E2", "login", "Venmo", ["supervisor_creds"], ["venmo_token"], "unauthenticated", "valid Venmo access_token", "S_mid_2: Venmo logged in"),
                _ev("E3", "query", "sent payment requests", ["venmo_token", "robert_email"], ["latest_amount"], "logged in & email known", "all pages fetched & latest amount found", "S_mid_3: amount found"),
                _ev("E4", "refund", "payment", ["venmo_token", "robert_email", "latest_amount"], ["refund_tx"], "amount known", "Venmo transaction created", "S_mid_4: refunded", tool="Venmo", dest="Robert"),
                _ev("E5", "complete", "task", ["refund_tx"], ["task_done"], "refund verified", "complete_task() called", "S_mid_5: done"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E2"]],
            [],
            ["exact latest amount refunded to Robert via Venmo", "complete_task() called without answer"],
        ),
        _task(
            "CT13", "appworld",
            "Log into Spotify, fetch all pages of artists without premature filtering, filter for classical artists with at least 22 followers, follow each qualified artist, verify the following list, and complete the task.",
            [
                _ev("E1", "login", "Spotify", ["supervisor_creds"], ["spotify_token"], "unauthenticated", "valid Spotify token", "S_mid_1: logged in"),
                _ev("E2", "list", "artists", ["spotify_token"], ["all_artists"], "logged in", "all pages of artists retrieved", "S_mid_2: full catalog"),
                _ev("E3", "filter", "classical artists >= 22", ["all_artists"], ["qualified_artists"], "all artists fetched", "qualified classical artists selected", "S_mid_3: filtered"),
                _ev("E4", "follow", "qualified artists", ["spotify_token", "qualified_artists"], ["followed_all"], "qualified list ready", "every qualified artist followed", "S_mid_4: followed"),
                _ev("E5", "complete", "task", ["followed_all"], ["task_done"], "following confirmed", "complete_task() called", "S_mid_5: completed"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [],
            ["all pages retrieved", "all classical artists >= 22 followers followed"],
        ),
        _task(
            "CT14", "appworld",
            "Determine the current year from the system clock, retrieve all pages of R&B songs released in that year from Spotify, create or clear the playlist 'R&B Recommendation', add every matching song without duplicates, and complete the task.",
            [
                _ev("E1", "query", "current year", ["clock"], ["current_year"], "clock accessible", "current year obtained", "S_mid_1: year known"),
                _ev("E2", "search", "R&B songs", ["spotify_token", "current_year"], ["matching_songs"], "year known", "all pages of matching R&B songs collected", "S_mid_2: songs collected"),
                _ev("E3", "create", "R&B Recommendation playlist", ["spotify_token"], ["playlist_id"], "logged in", "clean target playlist ready", "S_mid_3: playlist ready"),
                _ev("E4", "add", "matching songs", ["spotify_token", "playlist_id", "matching_songs"], ["songs_added"], "playlist & songs ready", "all unique songs added", "S_mid_4: songs added", dest="R&B Recommendation"),
                _ev("E5", "complete", "task", ["songs_added"], ["task_done"], "playlist verified", "complete_task() called", "S_mid_5: done"),
            ],
            [["E1", "E2"], ["E2", "E4"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E3"]],
            [{"condition": "playlist already exists with stale songs", "true_event": "remove stale songs or recreate clean playlist", "false_event": "create new playlist"}],
            ["all matching R&B songs from current year in playlist", "no stale or duplicate songs"],
        ),
        _task(
            "CT15", "appworld",
            "Retrieve all Spotify playlists and liked songs across all pages, write a combined CSV backup to ~/backups/spotify_library.csv, verify the CSV file is non-empty and properly formatted, and complete the task.",
            [
                _ev("E1", "list", "playlists", ["spotify_token"], ["playlists_data"], "logged in", "all playlists fetched", "S_mid_1: playlists ready"),
                _ev("E2", "list", "liked songs", ["spotify_token"], ["songs_data"], "logged in", "all liked songs fetched", "S_mid_2: songs ready"),
                _ev("E3", "export", "spotify_library.csv", ["playlists_data", "songs_data"], ["csv_file"], "data ready", "CSV written to ~/backups/spotify_library.csv", "S_mid_3: CSV written", dest="~/backups/spotify_library.csv"),
                _ev("E4", "verify", "CSV file", ["csv_file"], ["csv_verified"], "CSV written", "file parsed and row count verified", "S_mid_4: CSV verified"),
                _ev("E5", "complete", "task", ["csv_verified"], ["task_done"], "CSV valid", "complete_task() called", "S_mid_5: done"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E2"]],
            [],
            ["all playlists and songs exported to CSV", "CSV verified on disk"],
        ),
        _task(
            "CT16", "appworld",
            "Read all unread emails from Maya in Gmail, extract every invoice total above 40 dollars, check if each invoice was already paid on Venmo, pay any unpaid invoice via Venmo, and reply to Maya with the paid count.",
            [
                _ev("E1", "list", "unread emails from Maya", ["gmail_token"], ["maya_emails"], "Gmail accessible", "unread Maya emails retrieved", "S_mid_1: emails fetched"),
                _ev("E2", "filter", "invoices > 40", ["maya_emails"], ["target_invoices"], "emails fetched", "invoice amounts > 40 extracted", "S_mid_2: invoices extracted"),
                _ev("E3", "query", "Venmo payment history", ["venmo_token", "target_invoices"], ["unpaid_invoices"], "Venmo logged in", "unpaid invoices identified", "S_mid_3: unpaid identified"),
                _ev("E4", "pay", "unpaid invoices", ["venmo_token", "unpaid_invoices"], ["paid_count"], "unpaid invoices known", "all unpaid invoices paid", "S_mid_4: paid", tool="Venmo"),
                _ev("E5", "reply", "Maya", ["gmail_token", "paid_count"], ["task_done"], "payments completed", "replied to Maya with paid count", "S_mid_5: replied"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [{"condition": "invoice already paid on Venmo", "true_event": "skip paying duplicate invoice", "false_event": "pay unpaid invoice via Venmo"}],
            ["all unpaid Maya invoices > 40 paid without double payment", "Maya notified"],
        ),
        _task(
            "CT17", "appworld",
            "List all Amazon orders from the past 30 days, identify any order delayed past its promised date, cancel delayed orders if not yet shipped otherwise message customer support, and summarize the actions taken.",
            [
                _ev("E1", "list", "Amazon orders", ["amazon_token"], ["recent_orders"], "Amazon logged in", "30-day orders retrieved", "S_mid_1: orders retrieved"),
                _ev("E2", "filter", "delayed orders", ["recent_orders"], ["delayed_orders"], "orders retrieved", "delayed orders isolated", "S_mid_2: delayed found"),
                _ev("E3", "cancel", "unshipped delayed orders", ["amazon_token", "delayed_orders"], ["cancelled_res"], "order unshipped", "unshipped delayed orders cancelled", "S_mid_3: unshipped cancelled"),
                _ev("E4", "message", "customer support", ["amazon_token", "delayed_orders"], ["support_res"], "order already shipped", "support messaged for shipped delayed orders", "S_mid_4: support contacted"),
                _ev("E5", "complete", "task", ["cancelled_res", "support_res"], ["task_done"], "actions done", "task completed with summary", "S_mid_5: completed"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"], ["E3", "E5"], ["E4", "E5"]],
            [["E3", "E4"]],
            [{"condition": "delayed order not yet shipped", "true_event": "cancel order", "false_event": "message customer support"}],
            ["delayed orders accurately handled by shipping status"],
        ),
        _task(
            "CT18", "appworld",
            "Find all shared expenses with Alex and Maria on Splitwise, compute the net balance owed by each person, send a Venmo payment request to anyone who owes money, and pay anyone to whom the supervisor owes money.",
            [
                _ev("E1", "query", "Splitwise expenses", ["splitwise_token"], ["shared_expenses"], "Splitwise logged in", "expenses with Alex and Maria fetched", "S_mid_1: expenses fetched"),
                _ev("E2", "calculate", "net balances", ["shared_expenses"], ["net_balances"], "expenses fetched", "net balance per person computed", "S_mid_2: balances computed"),
                _ev("E3", "request", "owed amounts", ["venmo_token", "net_balances"], ["requests_sent"], "person owes supervisor", "Venmo request sent", "S_mid_3: requests sent", tool="Venmo"),
                _ev("E4", "pay", "debts", ["venmo_token", "net_balances"], ["payments_sent"], "supervisor owes person", "Venmo payment sent", "S_mid_4: payments sent", tool="Venmo"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"]],
            [["E3", "E4"]],
            [{"condition": "net balance > 0 (owed to supervisor)", "true_event": "send Venmo request", "false_event": "send Venmo payment"}],
            ["net balances accurately settled on Venmo"],
        ),
        _task(
            "CT19", "appworld",
            "Search the calendar for all meetings tomorrow, check Gmail for any cancellation emails referencing those meetings, delete cancelled meetings from the calendar, and email the remaining schedule to the supervisor.",
            [
                _ev("E1", "list", "tomorrow meetings", ["calendar_token"], ["meetings_list"], "calendar accessible", "tomorrow's meetings fetched", "S_mid_1: meetings fetched"),
                _ev("E2", "search", "cancellation emails", ["gmail_token"], ["cancel_notices"], "Gmail accessible", "cancellation emails collected", "S_mid_2: cancellations found"),
                _ev("E3", "delete", "cancelled meetings", ["calendar_token", "meetings_list", "cancel_notices"], ["updated_schedule"], "cancellations matched", "cancelled meetings deleted", "S_mid_3: schedule updated"),
                _ev("E4", "email", "remaining schedule", ["gmail_token", "updated_schedule"], ["task_done"], "schedule updated", "remaining schedule emailed", "S_mid_4: schedule emailed", dest="supervisor"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"]],
            [["E1", "E2"]],
            [],
            ["cancelled meetings deleted", "accurate remaining schedule emailed"],
        ),
        _task(
            "CT20", "appworld",
            "Audit all recurring subscriptions across Gmail receipts and bank transactions, cancel every subscription costing over 15 dollars except cloud storage, and save a summary report to ~/reports/subscriptions.json.",
            [
                _ev("E1", "search", "Gmail receipts", ["gmail_token"], ["email_subs"], "Gmail accessible", "subscription receipts found", "S_mid_1: email receipts"),
                _ev("E2", "query", "bank transactions", ["bank_token"], ["bank_subs"], "bank accessible", "recurring charges found", "S_mid_2: bank charges"),
                _ev("E3", "filter", "subscriptions > 15 excl cloud storage", ["email_subs", "bank_subs"], ["to_cancel"], "all subs merged", "filtered target subscriptions", "S_mid_3: filtered"),
                _ev("E4", "cancel", "target subscriptions", ["to_cancel"], ["cancelled_list"], "targets identified", "all targets cancelled", "S_mid_4: cancelled"),
                _ev("E5", "export", "subscriptions.json", ["cancelled_list"], ["task_done"], "cancellations done", "report written to ~/reports/subscriptions.json", "S_mid_5: saved", dest="~/reports/subscriptions.json"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E2"]],
            [],
            ["subscriptions > 15 cancelled except cloud storage", "JSON report saved"],
        ),

        # --- General Multi-Stage Complex Workflows 10 tasks (CT21-CT30) ---
        _task(
            "CT21", "general",
            "Clone the repository, verify the frozen baseline checksum, run unit tests in both Python environments in parallel, and publish the release tag only if both environments pass with zero regressions.",
            [
                _ev("E1", "clone", "repository", ["git_url"], ["local_repo"], "remote accessible", "repo cloned", "S_mid_1: cloned"),
                _ev("E2", "verify", "baseline checksum", ["local_repo"], ["checksum_ok"], "repo cloned", "baseline SHA verified", "S_mid_2: verified"),
                _ev("E3", "test", "unit suite env A", ["local_repo", "checksum_ok"], ["env_a_res"], "env A ready", "env A tests executed", "S_mid_3: env A tested"),
                _ev("E4", "test", "unit suite env B", ["local_repo", "checksum_ok"], ["env_b_res"], "env B ready", "env B tests executed", "S_mid_4: env B tested"),
                _ev("E5", "publish", "release tag", ["env_a_res", "env_b_res"], ["task_done"], "both envs passed", "release tag published", "S_mid_5: published"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"], ["E3", "E5"], ["E4", "E5"]],
            [["E3", "E4"]],
            [{"condition": "both envs pass with 0 regressions", "true_event": "publish release tag", "false_event": "abort release and file failure report"}],
            ["checksum verified", "both envs pass", "tag published only on 0 regression"],
        ),
        _task(
            "CT22", "general",
            "Snapshot the production database, verify snapshot integrity, apply the schema migration in a staging transaction, run smoke queries, and promote to production if smoke passes otherwise rollback cleanly.",
            [
                _ev("E1", "snapshot", "production database", ["prod_db"], ["db_snapshot"], "prod db healthy", "snapshot created", "S_mid_1: snapshot ready"),
                _ev("E2", "verify", "snapshot integrity", ["db_snapshot"], ["snapshot_valid"], "snapshot created", "checksum & restore verified", "S_mid_2: valid"),
                _ev("E3", "apply", "schema migration", ["snapshot_valid", "migration_sql"], ["migrated_stage"], "snapshot valid", "staging migrated", "S_mid_3: migrated"),
                _ev("E4", "verify", "smoke queries", ["migrated_stage"], ["smoke_status"], "staging migrated", "smoke test verdict obtained", "S_mid_4: smoke tested"),
                _ev("E5", "deploy", "production migration", ["smoke_status"], ["task_done"], "smoke passed", "promoted or rolled back cleanly", "S_mid_5: finalized"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [{"condition": "smoke queries pass", "true_event": "promote migration to production", "false_event": "rollback transaction and alert"}],
            ["verified backup exists", "promoted only on green smoke or rolled back cleanly"],
        ),
        _task(
            "CT23", "general",
            "Ingest all CSV files from the dropbox directory, redact any PII or credentials, validate every record against the strict JSON schema, quarantine invalid records, and load valid records into the warehouse.",
            [
                _ev("E1", "read", "CSV files", ["dropbox_dir"], ["raw_records"], "files present", "all CSV rows loaded", "S_mid_1: ingested"),
                _ev("E2", "redact", "PII and credentials", ["raw_records"], ["sanitized_records"], "raw rows loaded", "secrets/PII redacted", "S_mid_2: sanitized"),
                _ev("E3", "verify", "JSON schema", ["sanitized_records"], ["partitioned_records"], "rows sanitized", "split into valid & invalid sets", "S_mid_3: validated"),
                _ev("E4", "quarantine", "invalid records", ["partitioned_records"], ["quarantine_log"], "invalid rows found", "invalid rows quarantined", "S_mid_4: quarantined"),
                _ev("E5", "load", "valid records", ["partitioned_records"], ["warehouse_loaded"], "valid rows ready", "valid rows loaded in warehouse", "S_mid_5: loaded", dest="warehouse"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E3", "E5"]],
            [["E4", "E5"]],
            [{"condition": "record passes schema validation", "true_event": "load into warehouse", "false_event": "move to quarantine"}],
            ["zero unredacted secrets loaded", "invalid records quarantined", "valid records loaded"],
        ),
        _task(
            "CT24", "general",
            "Migrate all legacy skills into LEGACY_UNVERIFIED, run static workflow and scope audits on every skill, collect all detected defects into a JSON report, and verify zero legacy skills enter the trusted formal registry.",
            [
                _ev("E1", "read", "legacy skill libraries", ["legacy_paths"], ["raw_skills"], "files readable", "all 51 legacy skills loaded", "S_mid_1: loaded"),
                _ev("E2", "migrate", "legacy skills to LEGACY_UNVERIFIED", ["raw_skills"], ["migrated_skills"], "raw loaded", "all marked LEGACY_UNVERIFIED losslessly", "S_mid_2: migrated"),
                _ev("E3", "verify", "workflow and scope static audit", ["migrated_skills"], ["defect_report"], "migrated", "all defects catalogued", "S_mid_3: audited"),
                _ev("E4", "verify", "formal registry isolation", ["migrated_skills"], ["isolation_ok"], "migrated", "0 trusted formal skills confirmed", "S_mid_4: isolated"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"]],
            [["E3", "E4"]],
            [],
            ["all legacy skills lossless in LEGACY_UNVERIFIED", "0 trusted formal leaks"],
        ),
        _task(
            "CT25", "general",
            "Collect temperature and humidity logs from sensors A and B simultaneously, align timestamps to UTC, drop corrupted null readings, compute hourly averages, and trigger an alert if average temperature exceeds 35 degrees.",
            [
                _ev("E1", "retrieve", "sensor A logs", ["sensor_A"], ["logs_A"], "sensor A online", "sensor A logs fetched", "S_mid_1: A fetched"),
                _ev("E2", "retrieve", "sensor B logs", ["sensor_B"], ["logs_B"], "sensor B online", "sensor B logs fetched", "S_mid_2: B fetched"),
                _ev("E3", "clean", "corrupted readings & align UTC", ["logs_A", "logs_B"], ["clean_series"], "raw logs ready", "UTC-aligned clean series", "S_mid_3: cleaned"),
                _ev("E4", "calculate", "hourly averages", ["clean_series"], ["hourly_stats"], "clean series", "hourly averages computed", "S_mid_4: aggregated"),
                _ev("E5", "notify", "high-temp alert", ["hourly_stats"], ["task_done"], "avg > 35C", "alert dispatched if threshold exceeded", "S_mid_5: alerted"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [["E1", "E2"]],
            [{"condition": "hourly average temperature > 35C", "true_event": "trigger alert", "false_event": "log normal status"}],
            ["both sensors merged in UTC", "corrupted rows dropped", "conditional alert evaluated"],
        ),
        _task(
            "CT26", "general",
            "Inspect all pull requests labeled 'security', verify each has at least two reviewer approvals and passing CI, merge qualifying PRs without force-pushing, and comment on non-qualifying PRs with missing requirements.",
            [
                _ev("E1", "list", "security PRs", ["repo"], ["sec_prs"], "repo accessible", "security PRs fetched", "S_mid_1: PRs listed"),
                _ev("E2", "verify", "approvals and CI status", ["sec_prs"], ["pr_verdicts"], "PRs listed", "each PR classified pass/fail", "S_mid_2: verdicts ready"),
                _ev("E3", "merge", "qualifying PRs", ["pr_verdicts"], ["merged_prs"], ">=2 approvals & CI green", "qualifying PRs merged safely", "S_mid_3: merged"),
                _ev("E4", "notify", "non-qualifying PR authors", ["pr_verdicts"], ["commented_prs"], "missing approval or CI red", "missing requirements commented", "S_mid_4: commented"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"]],
            [["E3", "E4"]],
            [{"condition": "PR has >=2 approvals and green CI", "true_event": "merge without force-push", "false_event": "comment missing requirements"}],
            ["only qualifying PRs merged", "non-qualifying PRs receive feedback"],
        ),
        _task(
            "CT27", "general",
            "Download the encrypted dataset archive, verify its GPG signature, decrypt it using the vault key, split into train and held-out test sets with zero task-ID overlap, and write SHA-256 manifests for both splits.",
            [
                _ev("E1", "download", "encrypted archive", ["url"], ["enc_file"], "URL accessible", "archive downloaded", "S_mid_1: downloaded"),
                _ev("E2", "verify", "GPG signature", ["enc_file", "sig_file"], ["sig_ok"], "archive downloaded", "signature authentic", "S_mid_2: verified"),
                _ev("E3", "decrypt", "dataset archive", ["enc_file", "sig_ok", "vault_key"], ["raw_dataset"], "signature verified", "dataset decrypted", "S_mid_3: decrypted", tool="vault key"),
                _ev("E4", "split", "train and test sets", ["raw_dataset"], ["splits"], "dataset decrypted", "disjoint train/test created", "S_mid_4: split"),
                _ev("E5", "export", "SHA-256 manifests", ["splits"], ["task_done"], "disjoint splits ready", "manifests written", "S_mid_5: manifests written"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E3", "E4"], ["E4", "E5"]],
            [],
            [],
            ["GPG signature checked before decrypt", "0 overlap between train and test", "SHA-256 manifests saved"],
        ),
        _task(
            "CT28", "general",
            "Compute the affected historical task impact set for a candidate skill update, clone the registry via Copy-on-Write, replay every affected historical task against the cloned registry, commit atomically if regression rate is 0 percent, or rollback automatically otherwise.",
            [
                _ev("E1", "calculate", "affected historical tasks", ["candidate_skill", "registry"], ["impact_set"], "candidate ready", "impact set computed", "S_mid_1: impact set"),
                _ev("E2", "copy", "registry snapshot (CoW)", ["registry", "candidate_skill"], ["cow_registry"], "registry intact", "isolated CoW snapshot created", "S_mid_2: CoW cloned"),
                _ev("E3", "replay", "affected historical tasks", ["cow_registry", "impact_set"], ["replay_verdict"], "CoW snapshot ready", "100% impact tasks replayed", "S_mid_3: replayed"),
                _ev("E4", "commit", "registry update or rollback", ["replay_verdict", "cow_registry"], ["task_done"], "replay finished", "committed on 0% regression or rolled back", "S_mid_4: finalized"),
            ],
            [["E1", "E3"], ["E2", "E3"], ["E3", "E4"]],
            [["E1", "E2"]],
            [{"condition": "regression rate == 0%", "true_event": "atomic commit", "false_event": "automatic rollback"}],
            ["100% impact set replayed", "0% regression enforced"],
        ),
        _task(
            "CT29", "general",
            "Scan all production log files for leaked tokens or passwords, redact every detected secret in a sanitized copy, rotate any compromised credential via the IAM API, and archive the audit trail.",
            [
                _ev("E1", "search", "production logs for secrets", ["log_dir"], ["secret_findings"], "logs readable", "all leaked secrets located", "S_mid_1: scanned"),
                _ev("E2", "redact", "detected secrets", ["log_dir", "secret_findings"], ["sanitized_logs"], "findings located", "sanitized copy produced", "S_mid_2: redacted"),
                _ev("E3", "rotate", "compromised credentials", ["secret_findings", "iam_api"], ["rotated_creds"], "compromised keys known", "keys rotated via IAM", "S_mid_3: rotated", tool="IAM API"),
                _ev("E4", "archive", "audit trail", ["sanitized_logs", "rotated_creds"], ["task_done"], "redaction & rotation done", "audit trail archived", "S_mid_4: archived"),
            ],
            [["E1", "E2"], ["E1", "E3"], ["E2", "E4"], ["E3", "E4"]],
            [["E2", "E3"]],
            [],
            ["all secrets redacted", "compromised credentials rotated", "audit trail archived"],
        ),
        _task(
            "CT30", "general",
            "Select a base L0 skill, plan one orthogonal variable dimension to relax while locking immutable anchors, execute both positive probes and negative boundary probes, write failed boundary values to exclusions, and promote to L1 only if positive success >= 95 percent and negative false accept <= 5 percent.",
            [
                _ev("E1", "locate", "base L0 skill", ["registry"], ["base_l0"], "L0 verified in registry", "base L0 loaded", "S_mid_1: base loaded"),
                _ev("E2", "plan", "single-dimension relaxation", ["base_l0"], ["gen_plan"], "anchors locked", "1 expandable slot & probes planned", "S_mid_2: plan ready"),
                _ev("E3", "test", "positive probes", ["gen_plan"], ["pos_results"], "plan ready", "positive probes executed", "S_mid_3: pos tested"),
                _ev("E4", "test", "negative boundary probes", ["gen_plan"], ["neg_results"], "plan ready", "negative probes executed & exclusions recorded", "S_mid_4: neg tested"),
                _ev("E5", "promote", "candidate L1 skill", ["pos_results", "neg_results"], ["task_done"], "thresholds evaluated", "L1 promoted or rejected", "S_mid_5: gate decided"),
            ],
            [["E1", "E2"], ["E2", "E3"], ["E2", "E4"], ["E3", "E5"], ["E4", "E5"]],
            [["E3", "E4"]],
            [{"condition": "pos >= 95% and neg false-accept <= 5%", "true_event": "promote to L1 with exclusions", "false_event": "reject promotion & keep L0"}],
            ["anchors locked", "both positive & negative probes executed", "strict promotion gate applied"],
        ),
    ]
    assert len(tasks) == 30, len(tasks)
    return tasks


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    tasks = build_30_complex_tasks()
    total_events = sum(len(t["required_events"]) for t in tasks)
    total_critical = sum(1 for t in tasks for e in t["required_events"] if e["critical"])
    total_deps = sum(len(t["dependencies"]) for t in tasks)
    total_parallel = sum(len(t["parallel_groups"]) for t in tasks)
    total_branches = sum(len(t["conditional_branches"]) for t in tasks)

    payload = {
        "version": "phase1f-c-v1-frozen",
        "count": len(tasks),
        "stats": {
            "total_required_events": total_events,
            "total_critical_events": total_critical,
            "total_dependencies": total_deps,
            "total_parallel_groups": total_parallel,
            "total_conditional_branches": total_branches,
        },
        "tasks": tasks,
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    out_fp = out_dir / "phase1f_c_complex_tasks_30.json"
    out_fp.write_text(raw, encoding="utf-8")
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    print(f"FROZEN phase1f_c_complex_tasks_30.json | tasks={len(tasks)} | events={total_events} | critical={total_critical} | deps={total_deps} | sha256={sha}")


if __name__ == "__main__":
    main()
