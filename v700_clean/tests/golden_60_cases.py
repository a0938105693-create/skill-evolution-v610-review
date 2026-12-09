"""Phase 1 黄金测试集（66 例 >= 60 例最低要求）：覆盖全部 6 大事件语义难点。

6 大类别各 11 例（共 66 例，横跨 ScienceWorld、AppWorld 及通用智能体场景）：
1. `same_pred_diff_obj`            (11 例)：同谓词不同对象
2. `same_obj_diff_op`              (11 例)：同对象不同操作
3. `subject_object_role_swap`      (11 例)：主宾语角色混淆
4. `state_vs_action_confusion`     (11 例)：状态和动作混淆
5. `tool_vs_destination_confusion` (11 例)：工具和目的地混淆
6. `quantifier_and_multi_constraints` (11 例)：量词和多重约束
"""
from __future__ import annotations

from typing import Any, Dict, List

GOLDEN_66_CASES: List[Dict[str, Any]] = [
    # ==========================================================================
    # Category 1: 同谓词不同对象 (same_pred_diff_obj, 11 例)
    # ==========================================================================
    {
        "id": "G01", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "move metal pot to blue box",
        "expected": {"predicate": "move", "subject": "agent", "object": "metal pot", "destination": "blue box", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G02", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "move banana seed into flower pot 1",
        "expected": {"predicate": "move", "subject": "agent", "object": "banana seed", "destination": "flower pot 1", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G03", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "move adult bee into red box",
        "expected": {"predicate": "move", "subject": "agent", "object": "adult bee", "destination": "red box", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G04", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "heat water on stove",
        "expected": {"predicate": "heat", "subject": "agent", "object": "water", "destination": "stove", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G05", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "heat copper wire on blast furnace",
        "expected": {"predicate": "heat", "subject": "agent", "object": "copper wire", "destination": "blast furnace", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G06", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "focus on thermometer",
        "expected": {"predicate": "focus_on", "subject": "agent", "object": "thermometer", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G07", "category": "same_pred_diff_obj", "env_domain": "scienceworld",
        "text": "focus on mercury",
        "expected": {"predicate": "focus_on", "subject": "agent", "object": "mercury", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G08", "category": "same_pred_diff_obj", "env_domain": "appworld",
        "text": "follow classical artist",
        "expected": {"predicate": "follow", "subject": "agent", "object": "artist", "obj_attr": "classical", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G09", "category": "same_pred_diff_obj", "env_domain": "appworld",
        "text": "follow jazz podcast",
        "expected": {"predicate": "follow", "subject": "agent", "object": "podcast", "obj_attr": "jazz", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G10", "category": "same_pred_diff_obj", "env_domain": "appworld",
        "text": "delete spam email",
        "expected": {"predicate": "delete", "subject": "agent", "object": "spam email", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G11", "category": "same_pred_diff_obj", "env_domain": "appworld",
        "text": "delete expired alarm",
        "expected": {"predicate": "delete", "subject": "agent", "object": "alarm", "obj_attr": "expired", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },

    # ==========================================================================
    # Category 2: 同对象不同操作 (same_obj_diff_op, 11 例)
    # ==========================================================================
    {
        "id": "G12", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "pick up thermometer",
        "expected": {"predicate": "pick_up", "subject": "agent", "object": "thermometer", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G13", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "examine thermometer",
        "expected": {"predicate": "examine", "subject": "agent", "object": "thermometer", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G14", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "open metal pot",
        "expected": {"predicate": "open", "subject": "agent", "object": "metal pot", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G15", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "close metal pot",
        "expected": {"predicate": "close", "subject": "agent", "object": "metal pot", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G16", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "activate switch",
        "expected": {"predicate": "activate", "subject": "agent", "object": "switch", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G17", "category": "same_obj_diff_op", "env_domain": "scienceworld",
        "text": "deactivate switch",
        "expected": {"predicate": "deactivate", "subject": "agent", "object": "switch", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G18", "category": "same_obj_diff_op", "env_domain": "appworld",
        "text": "list alarms",
        "expected": {"predicate": "list", "subject": "agent", "object": "alarms", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G19", "category": "same_obj_diff_op", "env_domain": "appworld",
        "text": "disable sleep alarm",
        "expected": {"predicate": "disable", "subject": "agent", "object": "sleep alarm", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G20", "category": "same_obj_diff_op", "env_domain": "appworld",
        "text": "enable sleep alarm",
        "expected": {"predicate": "enable", "subject": "agent", "object": "sleep alarm", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G21", "category": "same_obj_diff_op", "env_domain": "appworld",
        "text": "unfollow classical artist",
        "expected": {"predicate": "unfollow", "subject": "agent", "object": "artist", "obj_attr": "classical", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G22", "category": "same_obj_diff_op", "env_domain": "appworld",
        "text": "refund payment to Robert",
        "expected": {"predicate": "refund", "subject": "agent", "object": "payment", "destination": "Robert", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },

    # ==========================================================================
    # Category 3: 主宾语角色混淆 (subject_object_role_swap, 11 例)
    # ==========================================================================
    {
        "id": "G23", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "Robert sent a payment to the supervisor",
        "expected": {"predicate": "send", "subject": "Robert", "object": "payment", "destination": "supervisor", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G24", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "The supervisor sent a payment to Robert",
        "expected": {"predicate": "send", "subject": "supervisor", "object": "payment", "destination": "Robert", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G25", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "Alex invited Maria to the meeting",
        "expected": {"predicate": "invite", "subject": "Alex", "object": "Maria", "destination": "meeting", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G26", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "Maria invited Alex to the meeting",
        "expected": {"predicate": "invite", "subject": "Maria", "object": "Alex", "destination": "meeting", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G27", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "The teacher emailed the student",
        "expected": {"predicate": "email", "subject": "teacher", "object": "student", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G28", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "The student emailed the teacher",
        "expected": {"predicate": "email", "subject": "student", "object": "teacher", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G29", "category": "subject_object_role_swap", "env_domain": "scienceworld",
        "text": "The bee pollinates the banana flower",
        "expected": {"predicate": "pollinate", "subject": "bee", "object": "banana flower", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G30", "category": "subject_object_role_swap", "env_domain": "scienceworld",
        "text": "The banana flower attracts the bee",
        "expected": {"predicate": "attract", "subject": "banana flower", "object": "bee", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G31", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "Alice paid Bob via Venmo",
        "expected": {"predicate": "pay", "subject": "Alice", "object": "Bob", "destination": "default_in_env", "instrument": "Venmo", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G32", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "Bob paid Alice via Venmo",
        "expected": {"predicate": "pay", "subject": "Bob", "object": "Alice", "destination": "default_in_env", "instrument": "Venmo", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G33", "category": "subject_object_role_swap", "env_domain": "appworld",
        "text": "The manager approved the contractor",
        "expected": {"predicate": "approve", "subject": "manager", "object": "contractor", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },

    # ==========================================================================
    # Category 4: 状态和动作混淆 (state_vs_action_confusion, 11 例)
    # ==========================================================================
    {
        "id": "G34", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "place the heated cup onto the counter",
        "expected": {"predicate": "move", "subject": "agent", "object": "cup", "obj_attr": "heated", "destination": "counter", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G35", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "heat the cup on the stove",
        "expected": {"predicate": "heat", "subject": "agent", "object": "cup", "destination": "stove", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G36", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "The cup is heated",
        "expected": {"predicate": "assert_state", "subject": "agent", "object": "cup", "obj_attr": "heated", "result_predicative": "heated", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "stage_kind": "info_query", "constraints_must_contain": []},
    },
    {
        "id": "G37", "category": "state_vs_action_confusion", "env_domain": "appworld",
        "text": "archive the disabled alarm",
        "expected": {"predicate": "archive", "subject": "agent", "object": "alarm", "obj_attr": "disabled", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G38", "category": "state_vs_action_confusion", "env_domain": "appworld",
        "text": "disable the active alarm",
        "expected": {"predicate": "disable", "subject": "agent", "object": "alarm", "obj_attr": "active", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G39", "category": "state_vs_action_confusion", "env_domain": "appworld",
        "text": "The alarm is disabled",
        "expected": {"predicate": "assert_state", "subject": "agent", "object": "alarm", "obj_attr": "disabled", "result_predicative": "disabled", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "stage_kind": "info_query", "constraints_must_contain": []},
    },
    {
        "id": "G40", "category": "state_vs_action_confusion", "env_domain": "appworld",
        "text": "delete the unread email",
        "expected": {"predicate": "delete", "subject": "agent", "object": "email", "obj_attr": "unread", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G41", "category": "state_vs_action_confusion", "env_domain": "appworld",
        "text": "mark the email as unread",
        "expected": {"predicate": "mark", "subject": "agent", "object": "email", "result_predicative": "unread", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G42", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "focus on the grown banana",
        "expected": {"predicate": "focus_on", "subject": "agent", "object": "banana", "obj_attr": "grown", "destination": "default_in_env", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G43", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "grow the banana seed in flower pot 1",
        "expected": {"predicate": "grow", "subject": "agent", "object": "banana seed", "destination": "flower pot 1", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G44", "category": "state_vs_action_confusion", "env_domain": "scienceworld",
        "text": "move the frozen ice to the sink",
        "expected": {"predicate": "move", "subject": "agent", "object": "ice", "obj_attr": "frozen", "destination": "sink", "instrument": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },

    # ==========================================================================
    # Category 5: 工具和目的地混淆 (tool_vs_destination_confusion, 11 例)
    # ==========================================================================
    {
        "id": "G45", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "measure mercury using the thermometer in the kitchen",
        "expected": {"predicate": "measure", "subject": "agent", "object": "mercury", "instrument": "thermometer", "destination": "kitchen", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G46", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "put the thermometer into the blue box",
        "expected": {"predicate": "move", "subject": "agent", "object": "thermometer", "instrument": "default_in_env", "destination": "blue box", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G47", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "use the thermometer on mercury in the kitchen",
        "expected": {"predicate": "use", "subject": "agent", "object": "mercury", "instrument": "thermometer", "destination": "kitchen", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G48", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "boil water using the stove in the metal pot",
        "expected": {"predicate": "boil", "subject": "agent", "object": "water", "instrument": "stove", "destination": "metal pot", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G49", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "pour water into the metal pot using the jug",
        "expected": {"predicate": "pour", "subject": "agent", "object": "water", "instrument": "jug", "destination": "metal pot", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G50", "category": "tool_vs_destination_confusion", "env_domain": "appworld",
        "text": "send payment to Robert via Venmo",
        "expected": {"predicate": "send", "subject": "agent", "object": "payment", "instrument": "Venmo", "destination": "Robert", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G51", "category": "tool_vs_destination_confusion", "env_domain": "appworld",
        "text": "export playlist to backup.csv using csv writer",
        "expected": {"predicate": "export", "subject": "agent", "object": "playlist", "instrument": "csv writer", "destination": "backup.csv", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G52", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "water the banana plant in flower pot 1 using the watering can",
        "expected": {"predicate": "water", "subject": "agent", "object": "banana plant", "instrument": "watering can", "destination": "flower pot 1", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G53", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "test metal pot with the battery in the workshop",
        "expected": {"predicate": "test", "subject": "agent", "object": "metal pot", "instrument": "battery", "destination": "workshop", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G54", "category": "tool_vs_destination_confusion", "env_domain": "appworld",
        "text": "message Alex via phone app",
        "expected": {"predicate": "message", "subject": "agent", "object": "Alex", "instrument": "phone app", "destination": "default_in_env", "quantifier": "exists_1", "constraints_must_contain": []},
    },
    {
        "id": "G55", "category": "tool_vs_destination_confusion", "env_domain": "scienceworld",
        "text": "connect copper wire to battery using red wire",
        "expected": {"predicate": "connect", "subject": "agent", "object": "copper wire", "instrument": "red wire", "destination": "battery", "quantifier": "exists_1", "constraints_must_contain": []},
    },

    # ==========================================================================
    # Category 6: 量词和多重约束 (quantifier_and_multi_constraints, 11 例)
    # ==========================================================================
    {
        "id": "G56", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "disable all alarms except 'Go to sleep' without deleting any alarm",
        "expected": {"predicate": "disable", "subject": "agent", "object": "alarms", "quantifier": "forall", "exclusions": ["go to sleep"], "constraints_must_contain": ["except", "without deleting"]},
    },
    {
        "id": "G57", "category": "quantifier_and_multi_constraints", "env_domain": "scienceworld",
        "text": "plant 3 banana seeds into flower pots without opening the bee hive",
        "expected": {"predicate": "plant", "subject": "agent", "object": "banana seeds", "destination": "flower pots", "quantifier": "exists_k", "quant_count": 3, "constraints_must_contain": ["without opening"]},
    },
    {
        "id": "G58", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "follow every classical artist with at least 22 followers excluding Grace Harrison",
        "expected": {"predicate": "follow", "subject": "agent", "object": "artist", "obj_attr": "classical", "quantifier": "forall", "exclusions": ["grace harrison"], "constraints_must_contain": ["at least 22", "excluding"]},
    },
    {
        "id": "G59", "category": "quantifier_and_multi_constraints", "env_domain": "scienceworld",
        "text": "move 2 conductive metals to blue box without dropping them",
        "expected": {"predicate": "move", "subject": "agent", "object": "metals", "obj_attr": "conductive", "destination": "blue box", "quantifier": "exists_k", "quant_count": 2, "constraints_must_contain": ["without dropping"]},
    },
    {
        "id": "G60", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "refund all payments over 50 dollars to Robert before 2023-06-01 except rent",
        "expected": {"predicate": "refund", "subject": "agent", "object": "payments", "destination": "Robert", "quantifier": "forall", "exclusions": ["rent"], "constraints_must_contain": ["over 50", "before 2023-06-01", "except rent"]},
    },
    {
        "id": "G61", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "delete all unread emails before 2023-01-01 excluding invoices",
        "expected": {"predicate": "delete", "subject": "agent", "object": "emails", "obj_attr": "unread", "quantifier": "forall", "exclusions": ["invoices"], "constraints_must_contain": ["before 2023-01-01", "excluding invoices"]},
    },
    {
        "id": "G62", "category": "quantifier_and_multi_constraints", "env_domain": "scienceworld",
        "text": "pick up 4 metal pots without breaking glassware",
        "expected": {"predicate": "pick_up", "subject": "agent", "object": "metal pots", "quantifier": "exists_k", "quant_count": 4, "constraints_must_contain": ["without breaking"]},
    },
    {
        "id": "G63", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "add all r&b songs after 2022-12-31 to playlist without duplicates",
        "expected": {"predicate": "add", "subject": "agent", "object": "songs", "obj_attr": "r&b", "destination": "playlist", "quantifier": "forall", "constraints_must_contain": ["after 2022-12-31", "without duplicates"]},
    },
    {
        "id": "G64", "category": "quantifier_and_multi_constraints", "env_domain": "scienceworld",
        "text": "if temperature >= 50 then move mercury to green box otherwise move mercury to blue box",
        "expected": {"predicate": "move", "subject": "agent", "object": "mercury", "destination": "green box", "quantifier": "exists_1", "stage_kind": "conditional_branch", "min_branches": 2, "constraints_must_contain": ["if temperature >= 50"]},
    },
    {
        "id": "G65", "category": "quantifier_and_multi_constraints", "env_domain": "appworld",
        "text": "cancel every pending order over 100 dollars except electronics without notifying seller",
        "expected": {"predicate": "cancel", "subject": "agent", "object": "order", "obj_attr": "pending", "quantifier": "forall", "exclusions": ["electronics"], "constraints_must_contain": ["over 100", "except electronics", "without notifying"]},
    },
    {
        "id": "G66", "category": "quantifier_and_multi_constraints", "env_domain": "scienceworld",
        "text": "heat two liquid samples on stove only if temperature < 80",
        "expected": {"predicate": "heat", "subject": "agent", "object": "samples", "obj_attr": "liquid", "destination": "stove", "quantifier": "exists_k", "quant_count": 2, "constraints_must_contain": ["only if temperature < 80"]},
    },
]
