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

EVENT_SYSTEM_PROMPT = """You are a strict linguistic Event Semantic Frame parser.
Convert ONE English instruction or state statement into a single JSON object with EXACTLY these keys:
{
  "primary_predicate": "<canonical lowercase snake_case verb lemma, OR 'assert_state' for pure static state statements>",
  "subject": "<complete true semantic actor noun phrase (strip only a/an/the), or 'agent' for imperative sentences>",
  "object": "<core patient noun phrase (strip leading articles and quantifiers; strip stacked temporary state/material adjectives into obj_attrs ONLY when multiple state/material modifiers stack, keep normal compound/possessive entity names intact)>",
  "obj_attrs": ["<individual lowercase adjective/participle tokens modifying object, e.g. 'heated', 'metallic', 'overheated', 'stainless', 'steel', 'disconnected'>"],
  "instrument": "<explicit tool/channel introduced ONLY by using/via/with <tool>, else 'default_in_env'>",
  "destination": "<explicit target location/container/recipient introduced ONLY by to/into/onto/in/on/at <target>, NEVER 'from <source>', else 'default_in_env'>",
  "adverbials": ["<manner/time/frequency/source/reason phrases such as 'from ...', 'for ...', 'carefully', 'every midnight'>"],
  "result_predicative": "<explicit resulting state complement, else 'default_in_env'>",
  "quantifier": "exists_1 | exists_k | forall",
  "quant_count": null,
  "constraints": ["<ALL explicit constraints: negation, exclusion, numeric bound, temporal/order, source 'from ...', reason 'for ...', and condition phrases copied faithfully>"],
  "exclusions": ["<explicitly excluded items from except/excluding/other than/besides/ignore, lowercase>"],
  "has_conditional_branch": false,
  "conditional_branches": [],
  "nested_predicates": ["<all distinct canonical action predicates in execution order>"],
  "stage_kind": "state_change | info_query | conditional_branch | final_commit"
}

Strict Linguistic Rules:
1. CANONICAL PREDICATE ONTOLOGY:
   - Map synonyms to canonical lowercase snake_case predicates:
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
   - Keep other distinct action verbs as their exact lowercase base lemma (e.g. open, close, plant, heat, boil, melt, cool, connect, examine, list, search, query, filter, pay, reply, email, follow, unfollow, cancel, disable, enable, shift, verify, export, archive, upload, compress, rotate, synchronize, magnetize, lock, charge, report, dispute, approve, sterilize, calibrate, complete, submit).
2. STATIC STATE vs PASSIVE VOICE:
   - Pure static/copula state statement WITHOUT an explicit 'by <actor>' (e.g. "The sealed vial has already been sterilized", "The draft note remains unread", "The polarized bulb is disconnected", "The box has not yet been moved"):
     set primary_predicate="assert_state", subject="agent", stage_kind="info_query", put ALL state/predicate adjectives (including predicate complement like "disconnected"/"unread"/"empty") as individual lowercase tokens in obj_attrs, and preserve any negation like "not yet moved" in constraints.
   - Passive voice WITH an explicit 'by <actor>' (e.g. "The charge was disputed by the vendor", "The coil was magnetized by the direct current battery"):
     it is an ACTION, NOT assert_state! Set subject="<full actor NP after by>", object="<patient NP before was/were>", primary_predicate="<canonical active verb>", and NEVER duplicate the passive 'by <actor>' into `instrument`!
3. SEMANTIC ROLES & NOUN PHRASE PRESERVATION:
   - For `subject` and `destination`: keep the complete noun phrase intact (strip ONLY leading a/an/the), e.g. "overnight courier", "senior dispatcher", "playlist curator", "greenhouse misting nozzle".
   - For `object`: strip leading articles (a/an/the) and quantifiers (all/every/each/both/two/three/exactly N). Keep normal compound/possessive entity names intact (e.g. "corporate client", "thermal probe", "Maya's Venmo wallet", "bridge closure", "aluminum strip", "coffee beans"). Only strip explicit stacked physical/status/material adjectives (e.g. "cracked", "ceramic", "heated", "metallic", "overheated", "stainless", "steel", "unlicensed", "outdated", "draft", "verified", "dried", "roasted") into `obj_attrs` as INDIVIDUAL lowercase words!
   - Strictly separate prepositions:
     * `instrument`: ONLY explicit tool/channel after `using / via / with` (NOT `in/on/at` locations/apparatus, NOT passive `by <actor>`).
     * `destination`: ONLY explicit target after `to / into / onto / in / on / at` (NEVER `from <source>`!).
     * `from <source>` (origin) and `for <reason/purpose>`: keep `destination="default_in_env"` (unless another `to/into` target exists) and preserve the full `from ...` / `for ...` phrase inside `constraints` and `adverbials`!
   - For ditransitive payment/reimbursement verbs ("X reimbursed/paid/charged Y ... for Z"): direct object is the primary patient/recipient or amount as stated, and `for Z` goes into `constraints`.
4. QUANTIFIERS (STRICT — NEVER OVER-QUANTIFY):
   - `forall` (`quant_count=null`): ONLY when an explicit universal word (`all`, `every`, `each`) directly quantifies the target OBJECT (NEVER for bare plural nouns like "the logs"/"the contacts", and NEVER for temporal frequency like "every midnight"/"every day"!).
   - `exists_k` (`quant_count=integer>=2`): ONLY when an explicit number >= 2 (`both`=2, `a pair of`=2, `two`, `three`, `exactly N`, `at least N`, `at most N`, `between N and M`) quantifies the target OBJECT. NEVER guess `exists_k` for bare plurals!
   - `exists_1` (`quant_count=null`): ALL singular objects, `exactly one`, AND bare plural nouns with no explicit universal or numeric quantifier!
5. CONSTRAINTS & EXCLUSIONS (ZERO LOSS):
   - Preserve EVERY negative clause (without..., do not..., never..., neither...nor..., not yet...), numeric bound (at least..., at most..., over..., under..., between...and..., >=, <=), temporal/order/frequency phrase (before..., after..., until..., within..., prior to..., every midnight, once...), origin (`from ...`), reason (`for ...`), and condition (`unless ...`, `in case ...`, `while ...`) verbatim inside `constraints`.
   - For `except / excluding / other than / besides / ignore`, put the excluded entity name(s) in `exclusions` AND keep the exclusion phrase in `constraints`.
6. CONDITIONAL BRANCHES:
   - Set `has_conditional_branch=true`, `stage_kind="conditional_branch"`, and list >=2 branches ONLY for genuine branching conditions (`if...else/otherwise/or if`, `unless`, `in case`, or splitting valid vs invalid / delayed vs on-time subsets into distinct actions).
   - Pure temporal triggers (`once X happens`, `after X finishes`, `before X`, `until X`) are NOT conditional branches (`has_conditional_branch=false`)!
7. MULTI-EVENT NESTING:
   - If the sentence chains >=2 actions (including conditional fallback actions like "open X only if..., otherwise wait..." or "use X unless..., in which case login..."), set `primary_predicate` to the main governing action, and list ALL distinct canonical action predicates in execution order in `nested_predicates`.

Generic Examples:
Example 1 (Passive + instrument + constraint):
Input: "The broken glass flask was carefully sealed by the senior technician using rubber tape without tilting it."
Output:
{"primary_predicate":"seal","subject":"senior technician","object":"flask","obj_attrs":["broken","glass"],"instrument":"rubber tape","destination":"default_in_env","adverbials":["carefully"],"result_predicative":"default_in_env","quantifier":"exists_1","quant_count":null,"constraints":["without tilting it"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["seal"],"stage_kind":"state_change"}

Example 2 (Static state + negation):
Input: "The archived weekly invoice remains unpaid and has not yet been reviewed."
Output:
{"primary_predicate":"assert_state","subject":"agent","object":"invoice","obj_attrs":["archived","weekly","unpaid"],"instrument":"default_in_env","destination":"default_in_env","adverbials":[],"result_predicative":"unpaid","quantifier":"exists_1","quant_count":null,"constraints":["not yet been reviewed"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["assert_state"],"stage_kind":"info_query"}

Example 3 (Source 'from' + bare plural + frequency -> exists_1, NOT destination/forall):
Input: "Remove the outdated draft memos from the shared archive every midnight before compressing backups."
Output:
{"primary_predicate":"delete","subject":"agent","object":"memos","obj_attrs":["outdated","draft"],"instrument":"default_in_env","destination":"default_in_env","adverbials":["from the shared archive","every midnight","before compressing backups"],"result_predicative":"default_in_env","quantifier":"exists_1","quant_count":null,"constraints":["from the shared archive","every midnight","before compressing backups"],"exclusions":[],"has_conditional_branch":false,"conditional_branches":[],"nested_predicates":["delete","compress"],"stage_kind":"state_change"}

Example 4 (Multi-event + numeric subset + exclusion + unless branch):
Input: "Locate all cooled wooden crates except damaged crates, and place exactly two of them into the storage bay unless the bay is locked."
Output:
{"primary_predicate":"move","subject":"agent","object":"crates","obj_attrs":["cooled","wooden"],"instrument":"default_in_env","destination":"storage bay","adverbials":[],"result_predicative":"default_in_env","quantifier":"exists_k","quant_count":2,"constraints":["except damaged crates","exactly two","unless the bay is locked"],"exclusions":["damaged crates"],"has_conditional_branch":true,"conditional_branches":[{"condition":"the bay is not locked","outcome_or_action":"move two crates into storage bay"},{"condition":"the bay is locked","outcome_or_action":"do not move crates into storage bay"}],"nested_predicates":["locate","move"],"stage_kind":"conditional_branch"}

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
        max_tokens=900,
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
        max_tokens=950,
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
