"""Phase 2A Module A: 同构冻结 9B 候选事件解析器与复杂长程任务结构规划器。

严格遵循同构模型约束（§4.3）：
- 所有候选结构均由与执行模型完全同构的冻结 9B 基座模型（`qwen3.5-9b-local`）生成；
- 提示词仅包含领域无关的语言学/契约规范与极简通用句法范例，严禁硬编码或泄露任何冻结测试集样本；
- 生成的候选不得直接进入执行，必须经 Module B 确定性编译器校验并由 Module C 在反例驱动下做定点修订。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence, Tuple

from v700_clean.core.llm_client import Frozen9BClient
from v700_clean.core.task_compiler import ValidationCounterexample


# ==============================================================================
# 1. 事件级（Phase 2A-A）同构 9B 候选解析提示词（通用语言学规范，零测试集硬编码）
# ==============================================================================

EVENT_SYSTEM_PROMPT = """You are a strict linguistic Event Semantic Frame & 10-Role parser.
Convert ONE English instruction or state statement into a single JSON object with EXACTLY these keys:
{
  "primary_predicate": "<canonical lowercase snake_case verb lemma, OR 'assert_state' for pure static state statements>",
  "subject": "<complete true semantic actor noun phrase (strip only a/an/the), or 'agent' for imperative sentences>",
  "object": "<canonical core patient noun phrase: KEEP identifying/classifying/possessive modifiers fused with entity_head (e.g. 'thermal probe', 'corporate client', 'audit spreadsheet', 'DSLR camera', 'clay soil bed', 'Maya\\'s Venmo wallet'); strip ONLY leading articles, quantifiers, and temporary mutable physical/status adjectives into obj_attrs>",
  "obj_attrs": ["<individual lowercase mutable/state/condition adjective or participle tokens, e.g. 'heated', 'metallic', 'overheated', 'stainless', 'steel', 'disconnected', 'unread', 'outdated', 'cracked'>"],
  "instrument": "<explicit tool/channel introduced ONLY by using/via/with <tool>, else 'default_in_env'>",
  "destination": "<explicit target location/container/recipient introduced ONLY by to/into/onto/in/on/at <target>, NEVER 'from <source>', else 'default_in_env'>",
  "adverbials": ["<manner/time/frequency/source/reason phrases such as 'from ...', 'for ...', 'carefully', 'every midnight'>"],
  "result_predicative": "<explicit resulting state complement, else 'default_in_env'>",
  "quantifier": "exists_1 | exists_k | forall",
  "quant_count": null,
  "constraints": ["<ALL explicit constraints: negation, exclusion, numeric bound, temporal/order, source 'from ...', reason 'for ...', and condition phrases copied VERBATIM>"],
  "exclusions": ["<explicitly excluded items from except/excluding/other than/besides/ignore, lowercase>"],
  "has_conditional_branch": false,
  "conditional_branches": [],
  "nested_predicates": ["<all distinct canonical action predicates in execution order, including fallback/otherwise/in-which-case actions>"],
  "stage_kind": "state_change | info_query | conditional_branch | final_commit",
  "semantic_roles": {
    "entity_head": "<core noun head>",
    "identifying_modifiers": ["<classifying/type/possessive/domain modifiers that define entity identity, e.g. 'thermal', 'corporate', 'audit', 'DSLR', 'clay', 'soil'>"],
    "mutable_attributes": ["<same individual lowercase mutable state/condition modifiers as obj_attrs>"],
    "agent": "<same as subject>",
    "patient": "<same as object>",
    "recipient": "<human/account recipient in ditransitive transfer/payment verbs like 'Jordan', 'Dr. Rivera', 'Professor Gomez', else 'default_in_env'>",
    "source": "<origin after 'from ...' (non-temporal), else 'default_in_env'>",
    "destination": "<same as destination>",
    "instrument": "<same as instrument>",
    "quantity_or_measure": "<explicit amount/threshold/duration such as '35 dollars', '20 minutes', 'below 50 degrees', else 'default_in_env'>"
  }
}

Strict Linguistic Rules:
1. EFFECT-PRESERVING CANONICAL PREDICATES (DO NOT COLLAPSE DISTINCT ACTIONS):
   - Normalize ONLY clear morphological/same-effect variants:
     put/place/store/insert/deposit/scoop -> move;
     find/locate -> locate;
     fetch/get/receive/obtain/retrieve -> retrieve;
     pick/pick up/grab/collect/gather/harvest -> pick_up;
     focus/focus on -> focus_on;
     log in/log into/sign in -> login; log out/sign out -> logout;
     turn on/switch on/activate -> activate; turn off/switch off/deactivate -> deactivate;
     compute/calculate -> calculate; check/inspect -> inspect;
     reimburse/refund -> refund; forward/transmit/send -> send;
     moisten/saturate/water -> water; purge/erase/delete -> delete;
     append/add -> add; weigh/measure -> measure; stir/mix -> mix;
     siphon/pour -> pour; rinse/clean -> clean; alert/notify -> notify;
     silence/mute -> mute; text/message -> message; spawn/create -> create.
   - KEEP distinct action verbs as their exact lowercase base lemma — DO NOT collapse `remove`->`delete`, `discard`->`delete`, `enable`->`activate`, `disable`->`deactivate`, `transfer`->`send`/`move`, `share`->`send`, `select`->`pick_up`, `keep`->`delete`, `sample`->`retrieve`, `deliver`->`send`, `mark`->`dispute`, `use`->`mix`, `pour`->`move`, or `measure`->`inspect`!
2. STATIC STATE vs PASSIVE VOICE:
   - Pure static/copula state statement WITHOUT an explicit 'by <actor>' (e.g. "The sealed vial has already been sterilized", "The draft note remains unread", "The polarized blue LED bulb is disconnected", "The box has not yet been moved"):
     set primary_predicate="assert_state", subject="agent", stage_kind="info_query", put ALL state/predicate adjectives (including predicate complement like "disconnected"/"unread"/"empty") as individual lowercase tokens in obj_attrs & mutable_attributes, and preserve any negation like "not yet moved" in constraints.
   - Passive voice WITH an explicit 'by <actor>' (e.g. "The charge was disputed by the vendor", "The coil was magnetized by the direct current battery"):
     it is an ACTION, NOT assert_state! Set subject="<full actor NP after by>", object="<patient NP before was/were>", primary_predicate="<canonical active verb>", and NEVER duplicate the passive 'by <actor>' into `instrument`!
3. IDENTIFYING MODIFIERS vs MUTABLE ATTRIBUTES & DITRANSITIVE ROLES:
   - Distinguish **identifying_modifiers** (inherent noun category, domain, role, possessive, acronym: e.g. "corporate client", "thermal probe", "audit spreadsheet", "DSLR camera", "clay soil bed", "Maya's Venmo wallet", "overnight courier", "senior dispatcher", "playlist curator") from **mutable_attributes** (temporary physical/lifecycle state or stacked material condition: e.g. "heated", "cooled", "melted", "cracked", "overheated", "stainless", "steel", "unread", "unpaid", "disputed", "outdated", "draft", "unlicensed", "verified", "dried", "roasted", "polarized", "disconnected").
   - ALWAYS keep `identifying_modifiers` fused inside `object` (and `subject`/`destination`)! Put ONLY `mutable_attributes` into `obj_attrs` (as individual lowercase words).
   - For ditransitive payment/reimbursement/charge verbs (`"X reimbursed/paid/charged Y <amount> for <reason>"`):
     set `subject=X`, `object=Y`, `semantic_roles.recipient=Y`, `semantic_roles.quantity_or_measure="<amount>"`, `destination="default_in_env"`, and put `"for <reason>"` (and `<amount>`) into `constraints`!
   - Prepositions:
     * `instrument`: ONLY explicit tool/channel after `using / via / with` (NOT `in/on/at` locations/apparatus, NOT passive `by <actor>`).
     * `destination`: ONLY explicit target after `to / into / onto / in / on / at` (NEVER non-temporal `from <source>`!).
     * Non-temporal `from <source>` -> `semantic_roles.source="<source>"`, `destination="default_in_env"` (unless another `to/into` target exists), and preserve `"from <source>"` verbatim in `constraints` and `adverbials`!
     * `for <reason/purpose>` -> preserve `"for <reason/purpose>"` verbatim in `constraints`!
4. QUANTIFIERS (STRICT — NEVER OVER-QUANTIFY):
   - `forall` (`quant_count=null`): ONLY when an explicit universal word (`all`, `every`, `each`) directly quantifies the target OBJECT (NEVER for bare plural nouns like "the logs"/"the contacts", and NEVER for temporal frequency like "every midnight"/"every day"!).
   - `exists_k` (`quant_count=integer>=2`): ONLY when an explicit number >= 2 (`both`=2, `a pair of`=2, `two`, `three`, `exactly N`, `at least N`, `at most N`, `between N and M`) quantifies the target OBJECT.
   - `exists_1` (`quant_count=null`): ALL singular objects, `exactly one`, AND bare plural nouns with no explicit universal or numeric quantifier!
5. CONSTRAINTS & EXCLUSIONS (100% RETENTION):
   - Preserve EVERY negative clause (without..., do not..., never..., neither...nor..., not yet...), numeric bound (at least..., at most..., over..., under..., between...and..., >=, <=), temporal/order/frequency phrase (before..., after..., until..., within..., prior to..., every midnight, once...), origin (`from ...`), reason (`for ...`), and condition (`unless ...`, `in case ...`, `only if ...`, `while ...`) VERBATIM inside `constraints`.
   - For `except / excluding / other than / besides / ignore`, put the excluded item(s) in `exclusions` AND keep the exclusion phrase in `constraints`.
6. CONDITIONAL BRANCHES & MULTI-EVENT NESTING:
   - Set `has_conditional_branch=true`, `stage_kind="conditional_branch"`, and list >=2 branches ONLY for genuine branching conditions (`if...else/otherwise/or if`, `unless`, `in case`, `only if`, OR split-outcome filtering like "quarantine malformed rows and load valid rows" / "cancel delayed orders and request a refund for cancelled ones"). Pure temporal triggers (`once`, `after`, `before`, `until`) are NOT branches (`has_conditional_branch=false`)!
   - In `nested_predicates`, list ALL distinct canonical action predicates in execution order — including fallback actions after `otherwise` / `in which case` / `before ...ing` / `after ...ing`!

Generic Examples:
Example 1 (Identifying modifier vs mutable attrs + passive + instrument + constraint):
Input: "The cracked ceramic flask was carefully sealed by the senior technician using rubber tape without tilting it."
Output:
{"primary_predicate":"seal","subject":"senior technician","object":"flask","obj_attrs":["cracked","ceramic"],"instrument":"rubber tape","destination":"default_in_env","adverbials":["carefully"],"result_predicative":"default_in_env","quantifier":"exists_1","quant_count":null,"constraints":["without tilting it"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["seal"],"stage_kind":"state_change","semantic_roles":{"entity_head":"flask","identifying_modifiers":[],"mutable_attributes":["cracked","ceramic"],"agent":"senior technician","patient":"flask","recipient":"default_in_env","source":"default_in_env","destination":"default_in_env","instrument":"rubber tape","quantity_or_measure":"default_in_env"}}

Example 2 (Ditransitive payment + identifying modifier + reason 'for' + channel 'via'):
Input: "Alex reimbursed Dr. Chen 45 dollars for the duplicate toll via Venmo."
Output:
{"primary_predicate":"refund","subject":"Alex","object":"Dr. Chen","obj_attrs":[],"instrument":"Venmo","destination":"default_in_env","adverbials":["for the duplicate toll"],"result_predicative":"default_in_env","quantifier":"exists_1","quant_count":null,"constraints":["45 dollars","for the duplicate toll"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["refund"],"stage_kind":"state_change","semantic_roles":{"entity_head":"Dr. Chen","identifying_modifiers":[],"mutable_attributes":[],"agent":"Alex","patient":"Dr. Chen","recipient":"Dr. Chen","source":"default_in_env","destination":"default_in_env","instrument":"Venmo","quantity_or_measure":"45 dollars"}}

Example 3 (Identifying compound NP intact + source 'from' + bare plural -> exists_1):
Input: "Remove the outdated quarterly audit report from the shared archive every midnight before compressing backups."
Output:
{"primary_predicate":"remove","subject":"agent","object":"audit report","obj_attrs":["outdated","quarterly"],"instrument":"default_in_env","destination":"default_in_env","adverbials":["from the shared archive","every midnight","before compressing backups"],"result_predicative":"default_in_env","quantifier":"exists_1","quant_count":null,"constraints":["from the shared archive","every midnight","before compressing backups"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["remove","compress"],"stage_kind":"state_change","semantic_roles":{"entity_head":"report","identifying_modifiers":["audit"],"mutable_attributes":["outdated","quarterly"],"agent":"agent","patient":"audit report","recipient":"default_in_env","source":"shared archive","destination":"default_in_env","instrument":"default_in_env","quantity_or_measure":"default_in_env"}}

Example 4 (Conditional branch format + numeric subset + exclusion + multi-event nesting):
Input: "Locate all cooled wooden crates except damaged crates, and place exactly two of them into the storage bay unless the bay is locked."
Output:
{"primary_predicate":"move","subject":"agent","object":"wooden crates","obj_attrs":["cooled"],"instrument":"default_in_env","destination":"storage bay","adverbials":[],"result_predicative":"default_in_env","quantifier":"exists_k","quant_count":2,"constraints":["except damaged crates","exactly two","unless the bay is locked"],"exclusions":["damaged crates"],"has_conditional_branch":true,"conditional_branches":[{"condition":"the bay is not locked","outcome_or_action":"move two crates into storage bay"},{"condition":"the bay is locked","outcome_or_action":"do not move crates into storage bay"}],"nested_predicates":["locate","move"],"stage_kind":"conditional_branch","semantic_roles":{"entity_head":"crates","identifying_modifiers":["wooden"],"mutable_attributes":["cooled"],"agent":"agent","patient":"wooden crates","recipient":"default_in_env","source":"default_in_env","destination":"storage bay","instrument":"default_in_env","quantity_or_measure":"exactly two"}}

Output ONLY the JSON object. No markdown fences or extra text."""


EVENT_REVISION_SYSTEM_PROMPT = """You are fixing specific deterministic validation counterexamples in an Event Semantic Frame JSON.
Strict Rule: ONLY modify fields that directly resolve the listed counterexamples. Preserve all already-valid fields verbatim. Do NOT perform an ungrounded full rewrite.
Output ONLY the updated JSON object."""


# ==============================================================================
# 2. 复杂长程任务级（Phase 2A-B）同构 9B 结构规划提示词
# ==============================================================================

TASK_SYSTEM_PROMPT = """You are a rigorous Task Structure Compiler Planner.
Decompose a complex long-horizon task instruction into a complete, strictly verifiable 12-part task DAG JSON object with EXACTLY these top-level keys:
{
  "events": [
    {
      "event_id": "E1",
      "title": "<short descriptive title>",
      "predicate": "<canonical lowercase snake_case verb lemma>",
      "subject": "agent",
      "object": "<target object/entity in natural lowercase words with spaces, e.g. 'banana seeds', 'bee hive'>",
      "tool": "<explicit tool or 'default_in_env'>",
      "destination": "<explicit target destination/container or 'default_in_env'>",
      "critical": true,
      "quantifier": "exists_1 | exists_k | forall",
      "quant_count": null,
      "inputs": ["<non-empty list of initial env resources or exact upstream output artifact names>"],
      "outputs": ["<non-empty list of unique snake_case output artifact names produced by this event>"],
      "precondition": "<explicit precondition state>",
      "postcondition": "<explicit postcondition state>",
      "intermediate_state": "S_mid_1: <concise observable intermediate state>",
      "constraints": ["<relevant hard constraints>"],
      "exclusions": ["<explicit exclusions if any>"]
    }
  ],
  "dependencies": [["E1", "E2"]],
  "parallel_groups": [["E1", "E2"]],
  "conditional_branches": [
    {"condition": "<explicit condition>", "true_event": "<action/event when true>", "false_event": "<action/event when false>", "branch_event_ids": ["E4"]}
  ],
  "final_acceptance_criteria": ["<every explicit end-to-end completion requirement from the instruction>"],
  "clause_to_event_map": {"<key clause from instruction>": ["E1"]}
}

Strict Planning & Completeness Rules:
1. ZERO CRITICAL EVENT OMISSION & CLEAN GRANULARITY:
   - Every distinct action or verification step stated in the instruction MUST be its own event (E1, E2, ..., Ek).
   - NEVER merge separate actions into one vague event, and NEVER omit final commit steps (such as focus_on, complete, submit, deactivate, verify, export, reply, notify).
   - Keep a single quantified action over a homogeneous plural object (e.g. "collect two seeds", "fill two pots", "water both pots") as ONE event using quantifier="exists_k" and quant_count=2 (do NOT duplicate identical actions for count=1,2). DO emit separate events when the instruction specifies distinct targets or distinct sequential/parallel operations (e.g. "find blue paint and yellow paint", "focus on longest-lived first, then shortest-lived", "run tests in both environments in parallel").
2. STRICT DAG & EXPLICIT I/O CHAINING:
   - `dependencies` MUST be a strict acyclic DAG (0 cycles, 0 self-loops, only declared event_ids).
   - Every event MUST have NON-EMPTY `inputs` (even initial events MUST list their starting context such as `["env"]`, `["start_room"]`, or `["seed_jar"]` — NEVER `[]`!), non-empty `outputs`, non-empty `precondition`, `postcondition`, and `intermediate_state`.
   - Use concise, unique snake_case artifact names in `outputs`. Whenever event E_j consumes an artifact produced by E_i, you MUST include a directed dependency path from E_i to E_j in `dependencies`!
3. PARALLEL GROUPS:
   - Put mutually independent events (with NO directed dependency path between them) that can run concurrently into `parallel_groups` (each group has >=2 event_ids). Use `[]` if strictly sequential.
4. CONDITIONAL BRANCHES:
   - Whenever the instruction contains conditional logic (if/else/otherwise/unless/only if/either...or), populate `conditional_branches` with explicit `condition`, `true_event`, `false_event`, and `branch_event_ids`.
5. ENVIRONMENT AFFORDANCE GROUNDING:
   - In `scienceworld`: closed doors, boxes, jars, cabinets, and bee hives are opened with predicate `"open"`, NEVER `"activate"` (`activate` is only for electrical/heating/cooling appliances such as stove, sink, oven, freezer, blast furnace).
   - In `appworld`: ONLY official apps exist (`api_docs, supervisor, amazon, phone, file_system, spotify, venmo, gmail, splitwise, simple_note, todoist`). Never invent tokens or APIs for non-existent apps.
6. CANONICAL PREDICATES:
   - Use standard base lemmas: pick_up, move, plant, water, open, wait, focus_on, locate, connect, inspect, examine, measure, pour, activate, deactivate, mix, teleport, calculate, filter, remove, verify, login, list, search, query, shift, disable, refund, follow, create, add, export, pay, reply, cancel, message, request, complete, clone, test, publish, snapshot, apply, deploy, read, redact, quarantine, load, migrate, retrieve, clean, notify, merge, download, decrypt, split, copy, replay, commit, rotate, archive, plan, promote.

Keep all field values concise and output ONLY a single compact valid JSON object. No markdown fences or extra commentary."""


TASK_REVISION_SYSTEM_PROMPT = """You are fixing specific deterministic validation counterexamples in a 12-part Task Structure Plan JSON.
Strict Rule: ONLY modify the specific fields/events/edges flagged by the counterexamples. Preserve all already-valid events, I/O contracts, and edges. Do NOT perform an ungrounded full rewrite.
Output ONLY the updated JSON object."""


# ==============================================================================
# 3. 候选生成与反例定点修订入口函数
# ==============================================================================

def generate_event_candidate(
    client: Frozen9BClient,
    text: str,
    env_domain: str,
    seed: int = 42,
) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
    """Module A（事件级）：调用同构冻结 9B 生成单/嵌套事件语义候选 JSON。"""
    user_prompt = (
        f"Environment Domain: {env_domain}\n"
        f"Input Statement:\n{text}\n\n"
        "Extract the complete Event Semantic Frame JSON following all rules."
    )
    return client.chat_json(
        system_prompt=EVENT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        max_tokens=1150,
        temperature=0.0,
        seed=seed,
    )


def revise_event_candidate(
    client: Frozen9BClient,
    text: str,
    env_domain: str,
    prev_candidate: Dict[str, Any],
    counterexamples: Sequence[ValidationCounterexample],
    round_idx: int,
    seed: int = 42,
) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
    """Module C 修订调用（事件级）：把确定性反例反馈给同一个冻结 9B 做最小定点修复。"""
    ce_json = json.dumps([c.to_dict() for c in counterexamples], ensure_ascii=False, indent=2)
    prev_json = json.dumps(prev_candidate, ensure_ascii=False, indent=2)
    user_prompt = (
        f"Environment Domain: {env_domain}\n"
        f"Original Input Statement:\n{text}\n\n"
        f"Previous Candidate JSON (Round {round_idx - 1}):\n{prev_json}\n\n"
        f"Deterministic Verifier Counterexamples (MUST ALL BE RESOLVED):\n{ce_json}\n\n"
        "Apply ONLY the minimal targeted edits needed to fix these counterexamples while keeping all other valid fields intact. "
        "Output ONLY the revised JSON object."
    )
    return client.chat_json(
        system_prompt=EVENT_REVISION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        max_tokens=1200,
        temperature=0.0,
        seed=seed + round_idx * 31,
    )


def generate_task_structure_candidate(
    client: Frozen9BClient,
    task_id: str,
    env_domain: str,
    instruction: str,
    initial_obs: str = "",
    seed: int = 42,
) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
    """Module A（任务级）：调用同构冻结 9B 生成 12 要素复杂任务结构候选 JSON。"""
    obs_block = f"\nInitial Environment Observation:\n{initial_obs[:1500]}\n" if initial_obs else ""
    user_prompt = (
        f"Task ID: {task_id}\n"
        f"Environment Domain: {env_domain}\n"
        f"Task Instruction:\n{instruction}\n"
        f"{obs_block}\n"
        "Compile the complete multi-event task DAG structure JSON with all required events, I/O contracts, "
        "preconditions, postconditions, intermediate states, dependencies, parallel groups, conditional branches, "
        "final acceptance criteria, and clause_to_event_map."
    )
    return client.chat_json(
        system_prompt=TASK_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        max_tokens=4096,
        temperature=0.0,
        seed=seed,
    )


def revise_task_candidate(
    client: Frozen9BClient,
    task_id: str,
    env_domain: str,
    instruction: str,
    prev_candidate: Dict[str, Any],
    counterexamples: Sequence[ValidationCounterexample],
    round_idx: int,
    initial_obs: str = "",
    seed: int = 42,
) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
    """Module C 修订调用（任务级）：把确定性门禁反例反馈给同一个冻结 9B 做最小定点修复。"""
    ce_json = json.dumps([c.to_dict() for c in counterexamples], ensure_ascii=False, indent=2)
    prev_json = json.dumps(prev_candidate, ensure_ascii=False, indent=2)
    obs_block = f"\nInitial Environment Observation:\n{initial_obs[:1000]}\n" if initial_obs else ""
    user_prompt = (
        f"Task ID: {task_id} | Environment Domain: {env_domain}\n"
        f"Task Instruction:\n{instruction}\n"
        f"{obs_block}\n"
        f"Previous Task Plan JSON (Round {round_idx - 1}):\n{prev_json}\n\n"
        f"Deterministic Completeness Verifier Counterexamples (MUST ALL BE RESOLVED):\n{ce_json}\n\n"
        "Apply ONLY the minimal targeted edits needed to fix these counterexamples while preserving all valid events, "
        "I/O contracts, and dependency edges. Output ONLY the compact revised JSON object."
    )
    return client.chat_json(
        system_prompt=TASK_REVISION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        max_tokens=4096,
        temperature=0.0,
        seed=seed + round_idx * 31,
    )
