"""Phase 1F-A 独立 200 例事件语义测试集生成器与冻结校验器。

严格保证：
1. 全部 200 例逐条独立设计，覆盖 12 类复杂语言与逻辑现象，与 `golden_60_cases.py` 66 例严格 0 重叠；
2. 刻意纳入对纯规则解析器真正具有挑战性的未见复杂现象：被动语态、定语从句、多重嵌套动词、
   `unless`/`in case`/`neither...nor`/`but not yet`、多重堆叠状语、多参数交互耦合、以及审稿人原句压力案例；
3. 运行本脚本冻结 JSON 文件并写入 SHA-256 哈希，之后严禁为迎合解析器而篡改测试集。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List


def _s(
    sid: str,
    env: str,
    phenomena: List[str],
    text: str,
    pred: str,
    subj: str = "agent",
    obj: str = "default_in_env",
    obj_attrs: List[str] | None = None,
    tool: str = "default_in_env",
    dest: str = "default_in_env",
    quant: str = "exists_1",
    q_count: int | None = None,
    constraints: List[str] | None = None,
    exclusions: List[str] | None = None,
    has_branch: bool = False,
    nested_preds: List[str] | None = None,
    stage_kind: str = "state_change",
) -> Dict[str, Any]:
    return {
        "id": sid,
        "env_domain": env,
        "phenomena": phenomena,
        "text": text,
        "reference": {
            "primary_predicate": pred,
            "subject": subj,
            "object": obj,
            "obj_attrs": obj_attrs or [],
            "instrument": tool,
            "destination": dest,
            "quantifier": quant,
            "quant_count": q_count,
            "constraints": constraints or [],
            "exclusions": exclusions or [],
            "has_conditional_branch": has_branch,
            "min_branches": 2 if has_branch else 0,
            "nested_predicates": nested_preds or [pred],
            "stage_kind": stage_kind,
        },
    }


def build_200_samples() -> List[Dict[str, Any]]:
    samples: List[Dict[str, Any]] = []

    # ==========================================================================
    # Block 1 (S001-S020): 复杂主谓宾、被动语态、双宾语与主宾角色混淆 (20 例)
    # ==========================================================================
    b1 = [
        _s("S001", "appworld", ["complex_svo"], "The billing department reimbursed Dr. Rivera for the duplicate charge", "refund", subj="billing department", obj="Dr. Rivera", constraints=["for the duplicate charge"]),
        _s("S002", "appworld", ["complex_svo"], "The duplicate invoice was disputed by the corporate client", "dispute", subj="corporate client", obj="invoice", obj_attrs=["duplicate"]),
        _s("S003", "appworld", ["complex_svo"], "The corporate client was refunded by the billing system", "refund", subj="billing system", obj="corporate client"),
        _s("S004", "scienceworld", ["complex_svo"], "Lab Technician Lin delivered the thermal probe to Professor Gomez", "deliver", subj="Lab Technician Lin", obj="thermal probe", dest="Professor Gomez"),
        _s("S005", "scienceworld", ["complex_svo"], "Professor Gomez received the thermal probe from Lab Technician Lin", "retrieve", subj="Professor Gomez", obj="thermal probe", constraints=["from Lab Technician Lin"]),
        _s("S006", "appworld", ["complex_svo"], "The security daemon locked Maya's Venmo wallet after three failed attempts", "lock", subj="security daemon", obj="Maya's Venmo wallet", constraints=["after three failed attempts"]),
        _s("S007", "appworld", ["complex_svo"], "Clara forwarded the quarterly audit spreadsheet to the external reviewer", "send", subj="Clara", obj="audit spreadsheet", obj_attrs=["quarterly"], dest="external reviewer"),
        _s("S008", "appworld", ["complex_svo"], "The external reviewer rejected the quarterly audit spreadsheet sent by Clara", "reject", subj="external reviewer", obj="audit spreadsheet", obj_attrs=["quarterly"]),
        _s("S009", "general", ["complex_svo"], "The senior dispatcher assigned Route 14 to the overnight courier", "assign", subj="senior dispatcher", obj="Route 14", dest="overnight courier"),
        _s("S010", "general", ["complex_svo"], "The overnight courier reported a bridge closure to the senior dispatcher", "report", subj="overnight courier", obj="bridge closure", dest="senior dispatcher"),
        _s("S011", "appworld", ["complex_svo"], "Daniela borrowed a DSLR camera from Kevin until Monday", "borrow", subj="Daniela", obj="DSLR camera", constraints=["from Kevin", "until Monday"]),
        _s("S012", "appworld", ["complex_svo"], "Kevin lent a DSLR camera to Daniela until Monday", "lend", subj="Kevin", obj="DSLR camera", dest="Daniela", constraints=["until Monday"]),
        _s("S013", "scienceworld", ["complex_svo"], "The greenhouse misting nozzle moistened the clay soil bed", "water", subj="greenhouse misting nozzle", obj="clay soil bed"),
        _s("S014", "scienceworld", ["complex_svo"], "The clay soil bed was saturated by the broken irrigation pipe", "water", subj="broken irrigation pipe", obj="clay soil bed"),
        _s("S015", "appworld", ["complex_svo"], "The playlist curator removed three unlicensed tracks from the gym mix", "remove", subj="playlist curator", obj="tracks", obj_attrs=["unlicensed"], quant="exists_k", q_count=3, constraints=["from the gym mix"]),
        _s("S016", "general", ["complex_svo"], "An automated monitor alerted the on-call engineer about disk exhaustion", "notify", subj="automated monitor", obj="on-call engineer", constraints=["about disk exhaustion"]),
        _s("S017", "general", ["complex_svo"], "The on-call engineer silenced the noisy monitor alert", "mute", subj="on-call engineer", obj="monitor alert", obj_attrs=["noisy"]),
        _s("S018", "appworld", ["complex_svo"], "Priya charged Jordan 35 dollars for shared groceries via Splitwise", "charge", subj="Priya", obj="Jordan", tool="Splitwise", constraints=["35 dollars", "for shared groceries"]),
        _s("S019", "appworld", ["complex_svo"], "Jordan paid Priya 35 dollars for shared groceries via Splitwise", "pay", subj="Jordan", obj="Priya", tool="Splitwise", constraints=["35 dollars", "for shared groceries"]),
        _s("S020", "scienceworld", ["complex_svo"], "The copper coil was magnetized by the direct current battery", "magnetize", subj="direct current battery", obj="copper coil"),
    ]
    samples.extend(b1)

    # ==========================================================================
    # Block 2 (S021-S040): 多重定语与状态/动作谓词混淆 (20 例)
    # ==========================================================================
    b2 = [
        _s("S021", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Inspect the cracked ceramic beaker containing frozen saline", "inspect", obj="beaker", obj_attrs=["cracked", "ceramic"], constraints=["containing frozen saline"], stage_kind="info_query"),
        _s("S022", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Transfer the freshly boiled distilled water into the insulated glass flask", "transfer", obj="water", obj_attrs=["boiled", "distilled"], dest="insulated glass flask"),
        _s("S023", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "The sealed copper tube has already been sterilized", "assert_state", obj="copper tube", obj_attrs=["sealed", "sterilized"], stage_kind="info_query"),
        _s("S024", "scienceworld", ["multi_attributive", "state_vs_action_confusion", "negative_condition"], "Do not pick up the newly melted aluminum strip", "pick_up", obj="aluminum strip", obj_attrs=["melted"], constraints=["do not pick up"]),
        _s("S025", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Export the verified recurring monthly subscriptions to a local file", "export", obj="subscriptions", obj_attrs=["verified", "recurring", "monthly"], dest="local file"),
        _s("S026", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Delete the outdated draft reminder from the personal calendar", "delete", obj="reminder", obj_attrs=["outdated", "draft"], constraints=["from the personal calendar"]),
        _s("S027", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Mark the overdue utility invoice as disputed", "mark", obj="invoice", obj_attrs=["overdue", "utility"], constraints=["as disputed"]),
        _s("S028", "appworld", ["multi_attributive", "state_vs_action_confusion"], "The archived promotional email remains unread", "assert_state", obj="email", obj_attrs=["archived", "promotional", "unread"], stage_kind="info_query"),
        _s("S029", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Weigh the dried roasted coffee beans on the digital scale", "measure", obj="coffee beans", obj_attrs=["dried", "roasted"], dest="digital scale"),
        _s("S030", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Cool the overheated stainless steel crucible in the cold water bath", "cool", obj="crucible", obj_attrs=["overheated", "stainless", "steel"], dest="cold water bath"),
        _s("S031", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Focus on the mature ripened apple hanging in the greenhouse", "focus_on", obj="apple", obj_attrs=["mature", "ripened"], dest="greenhouse"),
        _s("S032", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Melt the solid waxy candle inside the tin pan", "melt", obj="candle", obj_attrs=["solid", "waxy"], dest="tin pan"),
        _s("S033", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Unfollow every inactive verified sponsor account", "unfollow", obj="sponsor account", obj_attrs=["inactive", "verified"], quant="forall"),
        _s("S034", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Enable the muted weekday morning alarm", "enable", obj="alarm", obj_attrs=["muted", "weekday", "morning"]),
        _s("S035", "appworld", ["multi_attributive", "state_vs_action_confusion"], "The shared public playlist is currently empty", "assert_state", obj="playlist", obj_attrs=["shared", "public", "empty"], stage_kind="info_query"),
        _s("S036", "general", ["multi_attributive", "state_vs_action_confusion"], "Quarantine the corrupted compressed backup archive", "quarantine", obj="backup archive", obj_attrs=["corrupted", "compressed"]),
        _s("S037", "general", ["multi_attributive", "state_vs_action_confusion"], "Compress the raw unindexed server logs into a tarball", "compress", obj="server logs", obj_attrs=["raw", "unindexed"], dest="tarball"),
        _s("S038", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "Discard the contaminated murky solution down the laboratory sink", "discard", obj="solution", obj_attrs=["contaminated", "murky"], dest="laboratory sink"),
        _s("S039", "scienceworld", ["multi_attributive", "state_vs_action_confusion"], "The polarized blue LED bulb is disconnected", "assert_state", obj="blue LED bulb", obj_attrs=["polarized", "disconnected"], stage_kind="info_query"),
        _s("S040", "appworld", ["multi_attributive", "state_vs_action_confusion"], "Reply to the flagged urgent customer complaint", "reply", obj="customer complaint", obj_attrs=["flagged", "urgent"]),
    ]
    samples.extend(b2)

    # ==========================================================================
    # Block 3 (S041-S060): 多重状语与时序依赖 (20 例)
    # ==========================================================================
    b3 = [
        _s("S041", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Carefully calibrate the barometer before sunset without unplugging the power cable", "calibrate", obj="barometer", constraints=["before sunset", "without unplugging the power cable"]),
        _s("S042", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Slowly pour the warm vinegar into the baking soda flask while watching for bubbles", "pour", obj="vinegar", obj_attrs=["warm"], dest="baking soda flask", constraints=["while watching for bubbles"]),
        _s("S043", "appworld", ["multi_adverbial", "temporal_dependency"], "Immediately after logging in, export all receipts in chronological order", "export", obj="receipts", quant="forall", constraints=["after logging in", "in chronological order"], nested_preds=["login", "export"]),
        _s("S044", "appworld", ["multi_adverbial", "temporal_dependency"], "Quietly archive all finished reminders before 2024-01-01 without sending notifications", "archive", obj="reminders", obj_attrs=["finished"], quant="forall", constraints=["before 2024-01-01", "without sending notifications"]),
        _s("S045", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Wait patiently for 20 steps until the thermometer reading stabilizes", "wait", obj="default_in_env", constraints=["for 20 steps", "until the thermometer reading stabilizes"]),
        _s("S046", "general", ["multi_adverbial", "temporal_dependency"], "Automatically rotate the database snapshot every midnight after replication completes", "rotate", obj="database snapshot", constraints=["every midnight", "after replication completes"]),
        _s("S047", "appworld", ["multi_adverbial", "temporal_dependency"], "Verify the supervisor Venmo balance before initiating any outgoing refund", "verify", obj="supervisor Venmo balance", constraints=["before initiating any outgoing refund"], stage_kind="info_query"),
        _s("S048", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Deactivate the blast furnace immediately once the iron rod turns molten", "deactivate", obj="blast furnace", constraints=["once the iron rod turns molten"]),
        _s("S049", "appworld", ["multi_adverbial", "temporal_dependency"], "Synchronize the phone contacts manually prior to filtering duplicate entries", "synchronize", obj="phone contacts", constraints=["prior to filtering duplicate entries"]),
        _s("S050", "general", ["multi_adverbial", "temporal_dependency"], "Safely unmount the external drive before physically disconnecting the USB cable", "unmount", obj="external drive", constraints=["before physically disconnecting the USB cable"]),
        _s("S051", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Continuously stir the sugar mixture until all crystals dissolve completely", "mix", obj="sugar mixture", constraints=["until all crystals dissolve completely"]),
        _s("S052", "appworld", ["multi_adverbial", "temporal_dependency"], "Fetch every page sequentially from page 0 until the API returns an empty list", "retrieve", obj="page", quant="forall", constraints=["from page 0", "until the API returns an empty list"]),
        _s("S053", "general", ["multi_adverbial", "temporal_dependency"], "Periodically ping the staging server during deployment without exceeding 5 retries", "ping", obj="staging server", constraints=["during deployment", "without exceeding 5 retries"]),
        _s("S054", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Gently place the fragile glass slide onto the microscope stage after cleaning the lens", "move", obj="glass slide", obj_attrs=["fragile"], dest="microscope stage", constraints=["after cleaning the lens"]),
        _s("S055", "appworld", ["multi_adverbial", "temporal_dependency"], "Promptly cancel the hotel booking before 18:00 to avoid cancellation fees", "cancel", obj="hotel booking", constraints=["before 18:00", "to avoid cancellation fees"]),
        _s("S056", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Re-check the bulb brightness immediately after toggling the switch", "inspect", obj="bulb brightness", constraints=["after toggling the switch"], stage_kind="info_query"),
        _s("S057", "appworld", ["multi_adverbial", "temporal_dependency"], "Log out cleanly after submitting the final task summary", "logout", obj="default_in_env", constraints=["after submitting the final task summary"]),
        _s("S058", "general", ["multi_adverbial", "temporal_dependency"], "Persistently store the verified checksum before deleting the temporary workspace", "move", obj="checksum", obj_attrs=["verified"], constraints=["before deleting the temporary workspace"]),
        _s("S059", "scienceworld", ["multi_adverbial", "temporal_dependency"], "Measure the ambient room temperature first before heating the sample", "measure", obj="room temperature", obj_attrs=["ambient"], constraints=["before heating the sample"]),
        _s("S060", "appworld", ["multi_adverbial", "temporal_dependency"], "Only submit the final answer after verifying every filtered transaction on disk", "submit", obj="final answer", constraints=["after verifying every filtered transaction"], stage_kind="final_commit"),
    ]
    samples.extend(b3)

    # ==========================================================================
    # Block 4 (S061-S080): 多重补语（工具 vs 目的地 vs 来源 vs 结果补语）(20 例)
    # ==========================================================================
    b4 = [
        _s("S061", "scienceworld", ["multi_complement"], "Siphon the distilled water from the glass carboy into the graduated cylinder using a rubber tube", "pour", obj="distilled water", tool="rubber tube", dest="graduated cylinder", constraints=["from glass carboy"]),
        _s("S062", "appworld", ["multi_complement"], "Transmit the quarterly ledger from the finance folder to the CFO via encrypted email as a PDF attachment", "send", obj="ledger", obj_attrs=["quarterly"], tool="encrypted email", dest="CFO", constraints=["from finance folder", "as a PDF attachment"]),
        _s("S063", "scienceworld", ["multi_complement"], "Measure the boiling point of ethanol in the foundry using the digital thermometer", "measure", obj="boiling point of ethanol", tool="digital thermometer", dest="foundry"),
        _s("S064", "scienceworld", ["multi_complement"], "Move the digital thermometer from the kitchen counter into the foam storage case using insulated tongs", "move", obj="digital thermometer", tool="insulated tongs", dest="foam storage case", constraints=["from kitchen counter"]),
        _s("S065", "appworld", ["multi_complement"], "Transfer 120 dollars from the checking account to Maya via Venmo as a rent split", "transfer", obj="120 dollars", tool="Venmo", dest="Maya", constraints=["from checking account", "as a rent split"]),
        _s("S066", "appworld", ["multi_complement"], "Export the filtered podcast episodes from Spotify to episodes.json using the file system API", "export", obj="podcast episodes", obj_attrs=["filtered"], tool="file system API", dest="episodes.json", constraints=["from Spotify"]),
        _s("S067", "scienceworld", ["multi_complement"], "Heat the saltwater solution in the porcelain bowl using the Bunsen burner until it evaporates", "heat", obj="saltwater solution", tool="Bunsen burner", dest="porcelain bowl", constraints=["until it evaporates"]),
        _s("S068", "scienceworld", ["multi_complement"], "Connect the unknown rod to the green light bulb using copper jumper wires in the workshop", "connect", obj="rod", obj_attrs=["unknown"], tool="copper jumper wires", dest="green light bulb", constraints=["in the workshop"]),
        _s("S069", "general", ["multi_complement"], "Copy the trained weights from the scratch directory to cold storage via rsync as a compressed archive", "copy", obj="weights", obj_attrs=["trained"], tool="rsync", dest="cold storage", constraints=["from scratch directory", "as a compressed archive"]),
        _s("S070", "appworld", ["multi_complement"], "Send the updated meeting agenda from Notes to all attendees via Gmail", "send", obj="meeting agenda", obj_attrs=["updated"], tool="Gmail", dest="attendees", constraints=["from Notes"]),
        _s("S071", "scienceworld", ["multi_complement"], "Use the wooden spoon on the salt mixture inside the ceramic pot", "use", obj="salt mixture", tool="wooden spoon", dest="ceramic pot"),
        _s("S072", "scienceworld", ["multi_complement"], "Scoop wet soil from the garden bed into flower pot 2 using the steel trowel", "move", obj="soil", obj_attrs=["wet"], tool="steel trowel", dest="flower pot 2", constraints=["from garden bed"]),
        _s("S073", "appworld", ["multi_complement"], "Import the contact list from contacts.csv into the phone app using the bulk parser", "import", obj="contact list", tool="bulk parser", dest="phone app", constraints=["from contacts.csv"]),
        _s("S074", "general", ["multi_complement"], "Convert the raw markdown draft into a clean PDF report using pandoc", "convert", obj="markdown draft", obj_attrs=["raw"], tool="pandoc", dest="clean PDF report"),
        _s("S075", "scienceworld", ["multi_complement"], "Test the wooden dowel for conductivity in the workshop using a closed battery-bulb circuit", "test", obj="wooden dowel", tool="closed battery-bulb circuit", dest="workshop", constraints=["for conductivity"]),
        _s("S076", "appworld", ["multi_complement"], "Share the expense report with the accounting team via Slack as a pinned summary", "share", obj="expense report", tool="Slack", dest="accounting team", constraints=["as a pinned summary"]),
        _s("S077", "scienceworld", ["multi_complement"], "Crush the chalk stick into fine powder inside the mortar using the pestle", "crush", obj="chalk stick", tool="pestle", dest="mortar", constraints=["into fine powder"]),
        _s("S078", "appworld", ["multi_complement"], "Request 45 dollars from Leo via Venmo for concert tickets", "request", obj="45 dollars", tool="Venmo", constraints=["from Leo", "for concert tickets"]),
        _s("S079", "general", ["multi_complement"], "Deploy the verified container image to the staging cluster via kubectl", "deploy", obj="container image", obj_attrs=["verified"], tool="kubectl", dest="staging cluster"),
        _s("S080", "scienceworld", ["multi_complement"], "Illuminate the translucent crystal on the lab bench using the handheld flashlight", "illuminate", obj="crystal", obj_attrs=["translucent"], tool="handheld flashlight", dest="lab bench"),
    ]
    samples.extend(b4)

    # ==========================================================================
    # Block 5 (S081-S100): 精确数量词与数值边界约束 (20 例)
    # ==========================================================================
    b5 = [
        _s("S081", "scienceworld", ["numeric_quantifier"], "Select exactly two unripe tomatoes from the greenhouse basket", "select", obj="tomatoes", obj_attrs=["unripe"], quant="exists_k", q_count=2, constraints=["exactly two", "from greenhouse basket"]),
        _s("S082", "appworld", ["numeric_quantifier"], "Archive at most five duplicate calendar invites created before March", "archive", obj="calendar invites", obj_attrs=["duplicate"], quant="exists_k", q_count=5, constraints=["at most five", "before March"]),
        _s("S083", "scienceworld", ["numeric_quantifier"], "Plant at least three apple seeds into separate clay pots", "plant", obj="apple seeds", dest="separate clay pots", quant="exists_k", q_count=3, constraints=["at least three"]),
        _s("S084", "appworld", ["numeric_quantifier"], "Refund no more than two disputed transactions exceeding 100 dollars", "refund", obj="transactions", obj_attrs=["disputed"], quant="exists_k", q_count=2, constraints=["no more than two", "exceeding 100 dollars"]),
        _s("S085", "scienceworld", ["numeric_quantifier"], "Place both ceramic mugs onto the kitchen counter", "move", obj="ceramic mugs", dest="kitchen counter", quant="exists_k", q_count=2, constraints=["both"]),
        _s("S086", "appworld", ["numeric_quantifier"], "Add between 3 and 5 acoustic songs to the study playlist", "add", obj="songs", obj_attrs=["acoustic"], dest="study playlist", quant="exists_k", q_count=3, constraints=["between 3 and 5"]),
        _s("S087", "scienceworld", ["numeric_quantifier"], "Collect four conductive samples from the foundry shelf", "pick_up", obj="samples", obj_attrs=["conductive"], quant="exists_k", q_count=4, constraints=["from foundry shelf"]),
        _s("S088", "appworld", ["numeric_quantifier"], "Follow exactly 6 independent artists with follower_count between 20 and 50", "follow", obj="artists", obj_attrs=["independent"], quant="exists_k", q_count=6, constraints=["exactly 6", "between 20 and 50"]),
        _s("S089", "general", ["numeric_quantifier"], "Keep only the 3 most recent database backups and purge older ones", "keep", obj="database backups", quant="exists_k", q_count=3, constraints=["3 most recent"], nested_preds=["keep", "delete"]),
        _s("S090", "scienceworld", ["numeric_quantifier"], "Pour 50 milliliters of warm water into each of the two beakers", "pour", obj="water", obj_attrs=["warm"], dest="beakers", quant="exists_k", q_count=2, constraints=["50 milliliters"]),
        _s("S091", "appworld", ["numeric_quantifier"], "Delete the 4 oldest unread newsletters from the inbox", "delete", obj="newsletters", obj_attrs=["unread"], quant="exists_k", q_count=4, constraints=["from inbox"]),
        _s("S092", "scienceworld", ["numeric_quantifier"], "Connect two red wires to the positive battery terminal", "connect", obj="red wires", dest="positive battery terminal", quant="exists_k", q_count=2),
        _s("S093", "appworld", ["numeric_quantifier"], "Send payment reminders to at least 4 delinquent borrowers before Friday", "send", obj="payment reminders", dest="delinquent borrowers", quant="exists_k", q_count=4, constraints=["at least 4", "before Friday"]),
        _s("S094", "general", ["numeric_quantifier"], "Spawn exactly 3 isolated worker containers with at most 4 GB memory each", "create", obj="worker containers", obj_attrs=["isolated"], quant="exists_k", q_count=3, constraints=["exactly 3", "at most 4 GB"]),
        _s("S095", "scienceworld", ["numeric_quantifier"], "Mix three drops of blue dye into the clear beaker", "mix", obj="drops of blue dye", dest="clear beaker", quant="exists_k", q_count=3),
        _s("S096", "appworld", ["numeric_quantifier"], "Rate 5 completed Amazon orders with a score of 4 or higher", "rate", obj="Amazon orders", obj_attrs=["completed"], quant="exists_k", q_count=5, constraints=["4 or higher"]),
        _s("S097", "scienceworld", ["numeric_quantifier"], "Gather a pair of insulating gloves from the workshop cabinet", "pick_up", obj="gloves", obj_attrs=["insulating"], quant="exists_k", q_count=2, constraints=["from workshop cabinet"]),
        _s("S098", "appworld", ["numeric_quantifier"], "Invite no fewer than 3 teammates to the design review at 14:00", "invite", obj="teammates", dest="design review", quant="exists_k", q_count=3, constraints=["no fewer than 3", "at 14:00"]),
        _s("S099", "general", ["numeric_quantifier"], "Sample 10 stratified validation records with zero duplicate IDs", "sample", obj="validation records", obj_attrs=["stratified"], quant="exists_k", q_count=10, constraints=["zero duplicate IDs"]),
        _s("S100", "scienceworld", ["numeric_quantifier"], "Leave at least one dry matchstick inside the waterproof box", "leave", obj="matchstick", obj_attrs=["dry"], dest="waterproof box", quant="exists_1", constraints=["at least one"]),
    ]
    samples.extend(b5)

    # ==========================================================================
    # Block 6 (S101-S120): 全称量词与否定/排斥条件 (20 例)
    # ==========================================================================
    b6 = [
        _s("S101", "appworld", ["universal_quantifier", "negative_condition"], "Mute every group chat except 'Family' and 'Urgent Ops' without leaving any group", "mute", obj="group chat", quant="forall", constraints=["except 'Family' and 'Urgent Ops'", "without leaving any group"], exclusions=["family", "urgent ops"]),
        _s("S102", "scienceworld", ["universal_quantifier", "negative_condition"], "Sterilize all stainless tools that have not been autoclaved yet", "sterilize", obj="stainless tools", quant="forall", constraints=["not been autoclaved yet"]),
        _s("S103", "appworld", ["universal_quantifier", "negative_condition"], "Delete all promotional messages that do not contain a receipt number", "delete", obj="promotional messages", quant="forall", constraints=["do not contain a receipt number"]),
        _s("S104", "scienceworld", ["universal_quantifier", "negative_condition"], "Move every non-metallic object out of the furnace except the ceramic crucible", "move", obj="object", obj_attrs=["non-metallic"], quant="forall", constraints=["except ceramic crucible"], exclusions=["ceramic crucible"]),
        _s("S105", "appworld", ["universal_quantifier", "negative_condition"], "Neither disable nor delete the weekday medication alarm", "disable", obj="medication alarm", obj_attrs=["weekday"], constraints=["neither disable nor delete"]),
        _s("S106", "scienceworld", ["universal_quantifier", "negative_condition"], "Water every potted seedling that has dry soil without flooding the tray", "water", obj="potted seedling", quant="forall", constraints=["dry soil", "without flooding the tray"]),
        _s("S107", "appworld", ["universal_quantifier", "negative_condition"], "Unfollow all artists whose latest album is not rated above 3 stars", "unfollow", obj="artists", quant="forall", constraints=["not rated above 3 stars"]),
        _s("S108", "general", ["universal_quantifier", "negative_condition"], "Revoke every API key other than the production key without restarting the gateway", "revoke", obj="API key", quant="forall", constraints=["other than production key", "without restarting"], exclusions=["production key"]),
        _s("S109", "scienceworld", ["universal_quantifier", "negative_condition"], "Close all laboratory doors except the greenhouse entrance", "close", obj="laboratory doors", quant="forall", constraints=["except greenhouse entrance"], exclusions=["greenhouse entrance"]),
        _s("S110", "appworld", ["universal_quantifier", "negative_condition"], "Refund every Venmo charge from last week excluding tips and tax adjustments", "refund", obj="Venmo charge", quant="forall", constraints=["from last week", "excluding tips and tax adjustments"], exclusions=["tips", "tax adjustments"]),
        _s("S111", "scienceworld", ["universal_quantifier", "negative_condition"], "Disconnect all electrical components that are not part of the active test loop", "disconnect", obj="electrical components", quant="forall", constraints=["not part of active test loop"]),
        _s("S112", "appworld", ["universal_quantifier", "negative_condition"], "Archive every read email older than 90 days unless it is starred", "archive", obj="email", obj_attrs=["read"], quant="forall", constraints=["older than 90 days", "unless it is starred"], has_branch=True),
        _s("S113", "general", ["universal_quantifier", "negative_condition"], "Clean all temporary caches besides the model weights cache", "clean", obj="temporary caches", quant="forall", constraints=["besides model weights cache"], exclusions=["model weights cache"]),
        _s("S114", "scienceworld", ["universal_quantifier", "negative_condition"], "Verify that none of the glass beakers contain flammable liquids", "verify", obj="glass beakers", quant="forall", constraints=["none contain flammable liquids"], stage_kind="info_query"),
        _s("S115", "appworld", ["universal_quantifier", "negative_condition"], "Cancel every recurring subscription costing more than 15 dollars except cloud storage", "cancel", obj="subscription", obj_attrs=["recurring"], quant="forall", constraints=["more than 15 dollars", "except cloud storage"], exclusions=["cloud storage"]),
        _s("S116", "scienceworld", ["universal_quantifier", "negative_condition"], "Label every unknown liquid sample without tasting or inhaling it", "label", obj="liquid sample", obj_attrs=["unknown"], quant="forall", constraints=["without tasting or inhaling"]),
        _s("S117", "appworld", ["universal_quantifier", "negative_condition"], "Block all unrecognized callers excluding emergency services", "block", obj="callers", obj_attrs=["unrecognized"], quant="forall", constraints=["excluding emergency services"], exclusions=["emergency services"]),
        _s("S118", "general", ["universal_quantifier", "negative_condition"], "Encrypt every customer record that has never been anonymized", "encrypt", obj="customer record", quant="forall", constraints=["never been anonymized"]),
        _s("S119", "scienceworld", ["universal_quantifier", "negative_condition"], "Ensure no living organism is placed inside the heated oven", "verify", obj="living organism", dest="heated oven", quant="forall", constraints=["no living organism inside heated oven"], stage_kind="info_query"),
        _s("S120", "appworld", ["universal_quantifier", "negative_condition"], "Export all songs by classical composers excluding remixes and live recordings", "export", obj="songs", quant="forall", constraints=["excluding remixes and live recordings"], exclusions=["remixes", "live recordings"]),
    ]
    samples.extend(b6)

    # ==========================================================================
    # Block 7 (S121-S140): 条件分支与除非/万一子句 (20 例)
    # ==========================================================================
    b7 = [
        _s("S121", "scienceworld", ["conditional_branch"], "If the sample conducts electricity, place it in the green bin; otherwise return it to the wooden tray", "move", obj="sample", dest="green bin", constraints=["if the sample conducts electricity"], has_branch=True, stage_kind="conditional_branch"),
        _s("S122", "scienceworld", ["conditional_branch", "negative_condition"], "Keep the greenhouse vent closed unless the indoor temperature exceeds 32 degrees", "close", obj="greenhouse vent", constraints=["unless indoor temperature exceeds 32 degrees"], has_branch=True, stage_kind="conditional_branch"),
        _s("S123", "appworld", ["conditional_branch"], "Retry the refund via PayPal in case the Venmo balance is insufficient", "refund", obj="default_in_env", tool="PayPal", constraints=["in case Venmo balance is insufficient"], has_branch=True, stage_kind="conditional_branch"),
        _s("S124", "scienceworld", ["conditional_branch"], "If the melting point is below 0 degrees then move the substance to the blue box else move it to the red box", "move", obj="substance", dest="blue box", constraints=["if melting point is below 0 degrees"], has_branch=True, stage_kind="conditional_branch"),
        _s("S125", "appworld", ["conditional_branch"], "If the playlist already exists, append only missing tracks; otherwise create a new private playlist", "add", obj="missing tracks", constraints=["if playlist already exists"], has_branch=True, nested_preds=["add", "create"], stage_kind="conditional_branch"),
        _s("S126", "general", ["conditional_branch"], "Rollback the release immediately if the canary error rate exceeds 1 percent, else promote to 100 percent", "rollback", obj="release", constraints=["if canary error rate exceeds 1 percent"], has_branch=True, nested_preds=["rollback", "promote"], stage_kind="conditional_branch"),
        _s("S127", "scienceworld", ["conditional_branch"], "When the litmus paper turns red, classify the liquid as acidic; if it turns blue, classify it as basic", "classify", obj="liquid", constraints=["when litmus paper turns red"], has_branch=True, stage_kind="conditional_branch"),
        _s("S128", "appworld", ["conditional_branch"], "Notify the supervisor by SMS if the email bounces; otherwise mark the notice as delivered", "notify", obj="supervisor", tool="SMS", constraints=["if email bounces"], has_branch=True, nested_preds=["notify", "mark"], stage_kind="conditional_branch"),
        _s("S129", "scienceworld", ["conditional_branch"], "Open the incubator door only if the timer reads zero, otherwise wait 10 more steps", "open", obj="incubator door", constraints=["only if timer reads zero"], has_branch=True, nested_preds=["open", "wait"], stage_kind="conditional_branch"),
        _s("S130", "appworld", ["conditional_branch"], "Use the cached access token unless the API returns HTTP 401, in which case log in again", "use", obj="access token", obj_attrs=["cached"], constraints=["unless API returns HTTP 401"], has_branch=True, nested_preds=["use", "login"], stage_kind="conditional_branch"),
        _s("S131", "scienceworld", ["conditional_branch"], "If the animal is a vertebrate, focus on the blue container; otherwise focus on the yellow container", "focus_on", obj="blue container", constraints=["if animal is a vertebrate"], has_branch=True, stage_kind="conditional_branch"),
        _s("S132", "appworld", ["conditional_branch"], "Approve the expense automatically if the amount is under 25 dollars; otherwise escalate to finance", "approve", obj="expense", constraints=["if amount is under 25 dollars"], has_branch=True, nested_preds=["approve", "escalate"], stage_kind="conditional_branch"),
        _s("S133", "general", ["conditional_branch"], "Skip rebuilding the Docker image unless requirements.txt has changed", "skip", obj="Docker image", constraints=["unless requirements.txt has changed"], has_branch=True, stage_kind="conditional_branch"),
        _s("S134", "scienceworld", ["conditional_branch"], "If the plant pot lacks soil, add soil first; otherwise proceed directly to planting the seed", "add", obj="soil", constraints=["if plant pot lacks soil"], has_branch=True, nested_preds=["add", "plant"], stage_kind="conditional_branch"),
        _s("S135", "appworld", ["conditional_branch"], "If the contact has two phone numbers, text the mobile number; else text the primary number", "message", obj="mobile number", constraints=["if contact has two phone numbers"], has_branch=True, stage_kind="conditional_branch"),
        _s("S136", "scienceworld", ["conditional_branch"], "Deactivate the stove if the water reaches 100 degrees; otherwise continue heating", "deactivate", obj="stove", constraints=["if water reaches 100 degrees"], has_branch=True, nested_preds=["deactivate", "heat"], stage_kind="conditional_branch"),
        _s("S137", "appworld", ["conditional_branch"], "If a second page of results is non-empty, keep paginating; otherwise stop and sort the list", "retrieve", obj="results", constraints=["if second page is non-empty"], has_branch=True, nested_preds=["retrieve", "sort"], stage_kind="conditional_branch"),
        _s("S138", "general", ["conditional_branch"], "Send a warning digest if any checksum mismatches; otherwise finalize the archive", "send", obj="warning digest", constraints=["if any checksum mismatches"], has_branch=True, nested_preds=["send", "complete"], stage_kind="conditional_branch"),
        _s("S139", "scienceworld", ["conditional_branch"], "If the battery is depleted, replace it with a fresh battery before testing; otherwise test immediately", "replace", obj="battery", constraints=["if battery is depleted"], has_branch=True, nested_preds=["replace", "test"], stage_kind="conditional_branch"),
        _s("S140", "appworld", ["conditional_branch"], "Do not delete the draft unless the sent copy is confirmed in the Outbox", "delete", obj="draft", constraints=["do not delete", "unless sent copy is confirmed"], has_branch=True, stage_kind="conditional_branch"),
    ]
    samples.extend(b7)

    # ==========================================================================
    # Block 8 (S141-S160): 多事件嵌套与复合动作链（含审稿人原句！）(20 例)
    # ==========================================================================
    b8 = [
        _s("S141", "scienceworld", ["multi_event_nesting", "universal_quantifier", "numeric_quantifier", "negative_condition", "conditional_branch", "state_vs_action_confusion"],
           "Find all metallic containers that have been heated but not yet cooled, place exactly two of them into the designated zone unless the zone is already occupied",
           "move", obj="containers", obj_attrs=["metallic", "heated"], dest="designated zone", quant="exists_k", q_count=2,
           constraints=["not yet cooled", "exactly two", "unless the zone is already occupied"], has_branch=True, nested_preds=["locate", "move"], stage_kind="conditional_branch"),
        _s("S142", "appworld", ["multi_event_nesting", "universal_quantifier"],
           "Retrieve all unread messages from Maya, extract every invoice total, and refund any overcharged transaction above 40 dollars",
           "refund", obj="transaction", obj_attrs=["overcharged"], quant="forall", constraints=["from Maya", "above 40 dollars"], nested_preds=["retrieve", "extract", "refund"]),
        _s("S143", "scienceworld", ["multi_event_nesting", "temporal_dependency"],
           "Teleport to the kitchen, pick up the thermometer, measure the liquid mercury, and move it into the blue box if its temperature is under 50 degrees",
           "move", obj="mercury", obj_attrs=["liquid"], tool="thermometer", dest="blue box", constraints=["if temperature is under 50 degrees"], has_branch=True, nested_preds=["teleport", "pick_up", "measure", "move"], stage_kind="conditional_branch"),
        _s("S144", "appworld", ["multi_event_nesting", "universal_quantifier"],
           "Log into Spotify, fetch every page of classical artists, filter those with at least 22 followers, and follow each qualified artist",
           "follow", obj="artist", obj_attrs=["qualified"], quant="forall", constraints=["at least 22 followers"], nested_preds=["login", "retrieve", "filter", "follow"]),
        _s("S145", "scienceworld", ["multi_event_nesting", "numeric_quantifier"],
           "Fill two flower pots with soil, plant one banana seed in each pot, water both pots, and wait until fruit grows",
           "grow", obj="fruit", quant="exists_k", q_count=2, constraints=["two flower pots", "until fruit grows"], nested_preds=["move", "plant", "water", "wait"]),
        _s("S146", "appworld", ["multi_event_nesting", "negative_condition"],
           "Find the Go-to-sleep alarm, shift its time 20 minutes later, and disable all other alarms without deleting any alarm",
           "disable", obj="alarms", quant="forall", constraints=["20 minutes later", "without deleting any alarm"], exclusions=["go-to-sleep"], nested_preds=["locate", "shift", "disable"]),
        _s("S147", "scienceworld", ["multi_event_nesting", "multi_complement"],
           "Pick up the metal pot, bring it to the workshop, connect it between the battery and light bulb, and verify whether the bulb lights up",
           "verify", obj="bulb", tool="battery", dest="workshop", nested_preds=["pick_up", "move", "connect", "verify"], stage_kind="info_query"),
        _s("S148", "appworld", ["multi_event_nesting", "temporal_dependency"],
           "Search phone contacts for Robert, query all sent Venmo payment requests to his email, and refund the most recent payment",
           "refund", obj="payment", dest="Robert", constraints=["most recent"], nested_preds=["search", "query", "refund"]),
        _s("S149", "general", ["multi_event_nesting", "conditional_branch"],
           "Parse the incoming CSV file, validate every row schema, quarantine malformed rows, and load valid rows into PostgreSQL",
           "load", obj="rows", obj_attrs=["valid"], dest="PostgreSQL", quant="forall", has_branch=True, nested_preds=["parse", "verify", "quarantine", "load"], stage_kind="conditional_branch"),
        _s("S150", "scienceworld", ["multi_event_nesting", "state_vs_action_confusion"],
           "Examine all animals outside, identify the longest-lived species and shortest-lived species, and focus on them in that exact order",
           "focus_on", obj="species", quant="exists_k", q_count=2, constraints=["in that exact order"], nested_preds=["examine", "identify", "focus_on"]),
        _s("S151", "appworld", ["multi_event_nesting", "universal_quantifier"],
           "List all playlists owned by the supervisor, export their songs to backups/library.csv, and email the file path to the assistant",
           "email", obj="file path", dest="assistant", quant="forall", nested_preds=["list", "export", "email"]),
        _s("S152", "scienceworld", ["multi_event_nesting", "multi_complement"],
           "Open the greenhouse refrigerator, retrieve the ice cube, place it into a metal pot on the stove, and activate the stove until it melts",
           "activate", obj="stove", constraints=["until it melts"], nested_preds=["open", "retrieve", "move", "activate"]),
        _s("S153", "appworld", ["multi_event_nesting", "numeric_quantifier"],
           "Find all R&B songs released in 2023, create a playlist named 'R&B 2023', and add every matching track without duplicates",
           "add", obj="track", quant="forall", dest="R&B 2023", constraints=["in 2023", "without duplicates"], nested_preds=["locate", "create", "add"]),
        _s("S154", "general", ["multi_event_nesting", "negative_condition"],
           "Snapshot the production volume, verify the snapshot digest, and delete snapshots older than 30 days except monthly milestones",
           "delete", obj="snapshots", quant="forall", constraints=["older than 30 days", "except monthly milestones"], exclusions=["monthly milestones"], nested_preds=["snapshot", "verify", "delete"]),
        _s("S155", "scienceworld", ["multi_event_nesting", "temporal_dependency"],
           "Collect red paint and yellow paint from the art studio, pour both into the empty jug, and mix them to create orange paint",
           "mix", obj="paint", dest="empty jug", quant="exists_k", q_count=2, constraints=["to create orange paint"], nested_preds=["pick_up", "pour", "mix"]),
        _s("S156", "appworld", ["multi_event_nesting", "conditional_branch"],
           "Check all pending Amazon deliveries, cancel any order delayed past Friday, and request a refund for cancelled orders",
           "request", obj="refund", quant="forall", constraints=["delayed past Friday"], has_branch=True, nested_preds=["inspect", "cancel", "request"], stage_kind="conditional_branch"),
        _s("S157", "scienceworld", ["multi_event_nesting", "multi_complement"],
           "Locate the unknown substance M in the workshop, test its conductivity with a wire-battery-bulb circuit, and place it into the matching box",
           "move", obj="substance M", obj_attrs=["unknown"], tool="wire-battery-bulb circuit", dest="matching box", nested_preds=["locate", "test", "move"]),
        _s("S158", "appworld", ["multi_event_nesting", "negative_condition"],
           "Download all unread attachments from the accountant, scan them for passwords, and redact any credentials before archiving",
           "archive", obj="attachments", obj_attrs=["unread"], quant="forall", constraints=["from accountant", "redact any credentials"], nested_preds=["download", "scan", "redact", "archive"]),
        _s("S159", "general", ["multi_event_nesting", "temporal_dependency"],
           "Clone the repository, checkout the frozen tag, run the offline unit suite, and upload the JSON scorecard",
           "upload", obj="JSON scorecard", nested_preds=["clone", "checkout", "run", "upload"]),
        _s("S160", "scienceworld", ["multi_event_nesting", "numeric_quantifier"],
           "Harvest two ripe lemons from the greenhouse tree, weigh each lemon on the balance scale, and record the heavier one",
           "record", obj="lemon", quant="exists_k", q_count=2, tool="balance scale", nested_preds=["pick_up", "measure", "record"]),
    ]
    samples.extend(b8)

    # ==========================================================================
    # Block 9 (S161-S180): 多参数交互约束与跨属性耦合 (20 例)
    # ==========================================================================
    b9 = [
        _s("S161", "scienceworld", ["multi_param_interaction"], "Connect the copper cathode to the positive battery terminal using an insulated wire matched to the bulb voltage", "connect", obj="copper cathode", tool="insulated wire", dest="positive battery terminal", constraints=["matched to bulb voltage"]),
        _s("S162", "appworld", ["multi_param_interaction"], "Match each Venmo reimbursement amount to the corresponding receipt issued on the same date", "match", obj="Venmo reimbursement amount", dest="corresponding receipt", quant="forall", constraints=["issued on the same date"]),
        _s("S163", "scienceworld", ["multi_param_interaction", "negative_condition"], "Only pour acidic liquids into glass containers, never into metal bowls", "pour", obj="liquids", obj_attrs=["acidic"], dest="glass containers", constraints=["only into glass containers", "never into metal bowls"], exclusions=["metal bowls"]),
        _s("S164", "appworld", ["multi_param_interaction"], "Assign each meeting room only to teams whose headcount does not exceed room capacity", "assign", obj="meeting room", dest="teams", quant="forall", constraints=["headcount does not exceed room capacity"]),
        _s("S165", "scienceworld", ["multi_param_interaction"], "Pair every plant seed with a pot containing moist soil and direct sunlight", "pair", obj="plant seed", dest="pot", quant="forall", constraints=["moist soil and direct sunlight"]),
        _s("S166", "appworld", ["multi_param_interaction"], "Send each invoice PDF strictly to the billing email belonging to that same vendor", "send", obj="invoice PDF", dest="billing email", quant="forall", constraints=["belonging to that same vendor"]),
        _s("S167", "scienceworld", ["multi_param_interaction"], "Heat the target liquid only in a container whose melting point exceeds the target temperature", "heat", obj="liquid", dest="container", constraints=["melting point exceeds target temperature"]),
        _s("S168", "general", ["multi_param_interaction"], "Bind each microservice port exclusively to its own declared TLS certificate", "bind", obj="microservice port", dest="TLS certificate", quant="forall", constraints=["own declared TLS certificate"]),
        _s("S169", "appworld", ["multi_param_interaction"], "Refund each overcharged customer in the exact currency used on their original payment", "refund", obj="customer", obj_attrs=["overcharged"], quant="forall", constraints=["exact currency used on original payment"]),
        _s("S170", "scienceworld", ["multi_param_interaction", "negative_condition"], "Connect anode strictly to anode-compatible wire terminals without short-circuiting the battery", "connect", obj="anode", dest="anode-compatible wire terminals", constraints=["without short-circuiting the battery"]),
        _s("S171", "appworld", ["multi_param_interaction"], "Schedule the follow-up call only during overlapping free slots of both Alex and Maria", "schedule", obj="follow-up call", constraints=["overlapping free slots of both Alex and Maria"]),
        _s("S172", "scienceworld", ["multi_param_interaction"], "Combine primary paints in equal volume ratios inside a clean container", "mix", obj="paints", obj_attrs=["primary"], dest="clean container", constraints=["equal volume ratios"]),
        _s("S173", "appworld", ["multi_param_interaction"], "Link every Spotify track ID to its matching album release year before filtering", "link", obj="Spotify track ID", dest="album release year", quant="forall", constraints=["before filtering"]),
        _s("S174", "general", ["multi_param_interaction"], "Route GPU jobs only to nodes matching both required CUDA version and VRAM budget", "route", obj="GPU jobs", dest="nodes", constraints=["matching CUDA version and VRAM budget"]),
        _s("S175", "scienceworld", ["multi_param_interaction"], "Use a thermometer whose range covers the expected melting point of the substance", "use", obj="thermometer", constraints=["range covers expected melting point"]),
        _s("S176", "appworld", ["multi_param_interaction"], "Apply each discount coupon strictly to cart items from the same brand", "apply", obj="discount coupon", dest="cart items", quant="forall", constraints=["from the same brand"]),
        _s("S177", "scienceworld", ["multi_param_interaction", "negative_condition"], "Place ferromagnetic objects near the magnet while keeping electronic sensors away", "move", obj="objects", obj_attrs=["ferromagnetic"], dest="magnet", constraints=["keeping electronic sensors away"]),
        _s("S178", "appworld", ["multi_param_interaction"], "Split every restaurant bill proportionally according to each diner's ordered items", "split", obj="restaurant bill", quant="forall", constraints=["proportionally according to ordered items"]),
        _s("S179", "general", ["multi_param_interaction"], "Validate that every output variable written by stage k matches the input type of stage k+1", "verify", obj="output variable", quant="forall", constraints=["matches input type of stage k+1"], stage_kind="info_query"),
        _s("S180", "scienceworld", ["multi_param_interaction"], "Cross-pollinate two distinct banana plants using a live bee from the open hive", "pollinate", obj="banana plants", tool="live bee", quant="exists_k", q_count=2, constraints=["two distinct", "from open hive"]),
    ]
    samples.extend(b9)

    # ==========================================================================
    # Block 10 (S181-S200): 综合高压力多现象叠加样本 (20 例)
    # ==========================================================================
    b10 = [
        _s("S181", "scienceworld", ["complex_svo", "multi_attributive", "conditional_branch", "negative_condition"],
           "If the heated copper bowl is still above 60 degrees, wait 5 steps without touching it; otherwise move it to the wooden desk",
           "wait", obj="copper bowl", obj_attrs=["heated"], dest="wooden desk", constraints=["if heated copper bowl is above 60 degrees", "without touching it"], has_branch=True, nested_preds=["wait", "move"], stage_kind="conditional_branch"),
        _s("S182", "appworld", ["universal_quantifier", "multi_complement", "negative_condition"],
           "Export every paid Venmo invoice from 2023 to tax_2023.csv via the CSV writer excluding personal gifts",
           "export", obj="Venmo invoice", obj_attrs=["paid"], tool="CSV writer", dest="tax_2023.csv", quant="forall", constraints=["from 2023", "excluding personal gifts"], exclusions=["personal gifts"]),
        _s("S183", "scienceworld", ["multi_event_nesting", "multi_complement", "temporal_dependency"],
           "Before activating the blast furnace, inspect the crucible with the magnifying glass and verify that no plastic remains inside",
           "inspect", obj="crucible", tool="magnifying glass", constraints=["before activating blast furnace", "no plastic remains inside"], nested_preds=["inspect", "verify"], stage_kind="info_query"),
        _s("S184", "appworld", ["complex_svo", "numeric_quantifier", "multi_complement"],
           "The team lead approved exactly 3 travel reimbursements from June via Expensify before 17:00",
           "approve", subj="team lead", obj="travel reimbursements", tool="Expensify", quant="exists_k", q_count=3, constraints=["exactly 3", "from June", "before 17:00"]),
        _s("S185", "scienceworld", ["state_vs_action_confusion", "multi_attributive", "numeric_quantifier"],
           "Move 2 frozen liquid nitrogen vials from the freezer into the insulated aluminum carrier using cryogenic tongs",
           "move", obj="liquid nitrogen vials", obj_attrs=["frozen"], tool="cryogenic tongs", dest="insulated aluminum carrier", quant="exists_k", q_count=2, constraints=["from freezer"]),
        _s("S186", "appworld", ["conditional_branch", "universal_quantifier", "negative_condition"],
           "Disable every weekend alarm except 'Airport Shuttle' unless the supervisor has an active trip on Sunday",
           "disable", obj="alarm", obj_attrs=["weekend"], quant="forall", constraints=["except 'Airport Shuttle'", "unless supervisor has an active trip on Sunday"], exclusions=["airport shuttle"], has_branch=True, stage_kind="conditional_branch"),
        _s("S187", "general", ["multi_event_nesting", "multi_param_interaction", "negative_condition"],
           "Audit all candidate skills, reject any skill with unverified scope claims, and promote only 100-percent replay-verified skills",
           "promote", obj="skills", obj_attrs=["verified"], quant="forall", constraints=["reject unverified scope claims", "100-percent replay-verified"], nested_preds=["audit", "reject", "promote"]),
        _s("S188", "scienceworld", ["multi_adverbial", "multi_complement", "state_vs_action_confusion"],
           "Carefully measure the cooled metallic alloy in the foundry using the calibrated thermometer after turning off the burner",
           "measure", obj="metallic alloy", obj_attrs=["cooled"], tool="calibrated thermometer", dest="foundry", constraints=["after turning off the burner"]),
        _s("S189", "appworld", ["complex_svo", "negative_condition", "temporal_dependency"],
           "Neither Maya nor Leo replied to the urgent meeting invitation sent before noon",
           "reply", subj="Maya and Leo", obj="meeting invitation", obj_attrs=["urgent"], constraints=["neither Maya nor Leo", "before noon"]),
        _s("S190", "scienceworld", ["universal_quantifier", "conditional_branch", "multi_param_interaction"],
           "Test every unknown powder in the workshop: if it dissolves in water, move it to the green box; otherwise move it to the orange box",
           "move", obj="powder", obj_attrs=["unknown"], dest="green box", quant="forall", constraints=["if it dissolves in water"], has_branch=True, nested_preds=["test", "move"], stage_kind="conditional_branch"),
        _s("S191", "appworld", ["numeric_quantifier", "multi_adverbial", "negative_condition"],
           "Delete at most 4 spam threads from Gmail without emptying the entire trash folder",
           "delete", obj="spam threads", quant="exists_k", q_count=4, constraints=["at most 4", "from Gmail", "without emptying trash folder"]),
        _s("S192", "general", ["complex_svo", "state_vs_action_confusion"],
           "The deprecated legacy skills were quarantined by the migration controller",
           "quarantine", subj="migration controller", obj="skills", obj_attrs=["deprecated", "legacy"]),
        _s("S193", "scienceworld", ["multi_event_nesting", "numeric_quantifier", "temporal_dependency"],
           "Open the locked cabinet, pick up 2 glass beakers, rinse both under the sink, and place them on the drying rack",
           "move", obj="glass beakers", dest="drying rack", quant="exists_k", q_count=2, nested_preds=["open", "pick_up", "clean", "move"]),
        _s("S194", "appworld", ["multi_complement", "universal_quantifier", "negative_condition"],
           "Forward all unread vendor receipts from Gmail to accounting@company.local via the mail API except drafts",
           "send", obj="vendor receipts", obj_attrs=["unread"], tool="mail API", dest="accounting@company.local", quant="forall", constraints=["from Gmail", "except drafts"], exclusions=["drafts"]),
        _s("S195", "scienceworld", ["state_vs_action_confusion", "negative_condition"],
           "The unopened seed jar has not yet been moved to the greenhouse",
           "assert_state", obj="seed jar", obj_attrs=["unopened"], dest="greenhouse", constraints=["not yet been moved"], stage_kind="info_query"),
        _s("S196", "appworld", ["conditional_branch", "multi_param_interaction", "numeric_quantifier"],
           "If more than 2 artists share the same name, filter by genre before following; otherwise follow directly",
           "filter", obj="artists", quant="exists_k", q_count=2, constraints=["more than 2", "share the same name", "before following"], has_branch=True, nested_preds=["filter", "follow"], stage_kind="conditional_branch"),
        _s("S197", "general", ["multi_adverbial", "universal_quantifier", "multi_param_interaction"],
           "Continuously replay every affected historical task after each skill update without allowing any regression",
           "replay", obj="historical task", obj_attrs=["affected"], quant="forall", constraints=["after each skill update", "without allowing any regression"]),
        _s("S198", "scienceworld", ["complex_svo", "multi_complement", "state_vs_action_confusion"],
           "The melted wax solidified inside the cold aluminum mold within 3 steps",
           "solidify", subj="melted wax", obj="melted wax", dest="cold aluminum mold", constraints=["within 3 steps"]),
        _s("S199", "appworld", ["multi_event_nesting", "numeric_quantifier", "negative_condition"],
           "Query all Venmo requests from Robert, ignore any cancelled request, and refund exactly 1 active request over 50 dollars",
           "refund", obj="request", obj_attrs=["active"], quant="exists_1", constraints=["from Robert", "ignore any cancelled request", "over 50 dollars"], exclusions=["cancelled request"], nested_preds=["query", "refund"]),
        _s("S200", "scienceworld", ["multi_event_nesting", "universal_quantifier", "conditional_branch", "multi_complement", "negative_condition"],
           "Locate all unknown substances in the foundry, measure each using the thermometer, and put every substance below 0 degrees into the blue box unless it is toxic",
           "move", obj="substance", obj_attrs=["unknown"], tool="thermometer", dest="blue box", quant="forall", constraints=["below 0 degrees", "unless it is toxic"], exclusions=["toxic"], has_branch=True, nested_preds=["locate", "measure", "move"], stage_kind="conditional_branch"),
    ]
    samples.extend(b10)
    assert len(samples) == 200, len(samples)
    return samples


def main() -> None:
    repo = Path(__file__).resolve().parents[3]
    out_dir = Path(__file__).resolve().parent
    samples = build_200_samples()

    # 强制核验：200 条样本内部去重 + 与 golden_60_cases.py 66 条严格 0 重叠！
    import sys
    sys.path.insert(0, str(repo))
    from v700_clean.tests.golden_60_cases import GOLDEN_66_CASES

    def _norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.strip().lower()).rstrip(".")

    g66_texts = {_norm(c["text"]) for c in GOLDEN_66_CASES}
    s200_texts = [_norm(c["text"]) for c in samples]
    assert len(set(s200_texts)) == 200, "Duplicate sentences inside 200 samples!"
    overlap = g66_texts & set(s200_texts)
    assert not overlap, f"Overlap with golden 66 cases detected: {overlap}"

    # 强制核验 12 类必测现象全部有覆盖
    required_12 = {
        "complex_svo", "multi_attributive", "multi_adverbial", "multi_complement",
        "numeric_quantifier", "universal_quantifier", "negative_condition",
        "conditional_branch", "multi_event_nesting", "temporal_dependency",
        "multi_param_interaction", "state_vs_action_confusion",
    }
    phenom_counts: Dict[str, int] = {k: 0 for k in sorted(required_12)}
    for s in samples:
        for p in s["phenomena"]:
            if p in phenom_counts:
                phenom_counts[p] += 1
    assert all(v >= 15 for v in phenom_counts.values()), f"Insufficient coverage: {phenom_counts}"

    out_fp = out_dir / "phase1f_a_independent_200.json"
    raw = json.dumps({"version": "phase1f-a-v1-frozen", "count": len(samples), "phenomenon_counts": phenom_counts, "samples": samples}, ensure_ascii=False, indent=2) + "\n"
    out_fp.write_text(raw, encoding="utf-8")
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    print(f"FROZEN phase1f_a_independent_200.json | count={len(samples)} | overlap_with_66=0 | sha256={sha}")
    print("Phenomenon counts:", json.dumps(phenom_counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
