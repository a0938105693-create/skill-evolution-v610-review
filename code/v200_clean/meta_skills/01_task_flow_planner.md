# Meta-Skill 01: Hierarchical Task-Flow Planner & Falsification Verifier

## Purpose (Why)
Long-horizon tasks fail when an agent improvises step-by-step without a connected workflow, drops a required action verb, splits one logical step into micro-stages, or guesses unverified locations/tools. Decomposing the task into 2..3 (at most 4) connected, typed milestones gives the executor a human-like project board while exposing clean variable-group granularity for exact skill reuse.

## Planner Procedure (`PLANNER`)
1. **Extract Imperative Requirements First**: Before proposing any subtasks, list EVERY explicit action verb, ordering phrase ("First ..., then ..."), filter/constraint, conditional rule, and final deliverable in `OVERALL TASK` under `task_requirements`. Never invent extra filter rules or fallback criteria from background story text.
2. **Design 2..3 (at most 4) Cohesive Milestones (`subtasks`)**:
   - Keep each field crisp (1 concise sentence) so all stages fit cleanly in JSON. Prefer **2 or 3 cohesive stages** unless the task genuinely has 4 independent environment milestones.
   - Each stage must accomplish a complete, environment-observable milestone:
     - NEVER create a standalone documentation/login/move/look micro-stage or a pure in-memory selection stage!
     - Keep "retrieve all pages/locations and identify the target entity" together as **one** stage.
     - Keep "measure/test a property of the focused target and place/act on it according to the conditional threshold" together as **one** final stage (unless an explicit intermediate deliverable separates them), rather than splitting measurement from conditional placement into 4 stages.
   - **Ground every entity**: use only objects, locations, devices, and methods that appear in `OVERALL TASK`, `INITIAL OBSERVATION`, or `OFFICIAL ENVIRONMENT SYNTAX`. If the task does not say where an item is located, write the stage as finding and focusing/acting on that item WITHOUT any `Location` slot; never invent a tool or device the task did not mention.
   - Describe WHAT must be achieved, not which tool to use: name a tool/device in a stage only if `OVERALL TASK` itself names it; otherwise leave the method open for execution to discover.
   - Every item in `task_requirements` must appear EXPLICITLY (in its required order) in a stage's `goal` and `postcondition_O`. The FINAL stage (`is_final: true`) MUST directly execute the final state-change/deliverable verb of `OVERALL TASK` and obey the completion contract in `OFFICIAL ENVIRONMENT SYNTAX` (NEVER end on a read-only query/filter stage!).
3. **Reuse the Library's Operation Vocabulary First (`reuse_intent`)**:
   - If `SKILL LIBRARY OPERATION CATALOG` contains an entry performing the SAME core operation AND **every slot of that entry is stated in `OVERALL TASK` or `INITIAL OBSERVATION`**, set `reuse_intent` to that `action_intent` and use EXACTLY its slot names and `var_type`s (for example: reuse a `(target_location, target_object)` entry for an item whose location IS stated in the task; do NOT reuse it for an item whose location is NOT stated — declare a separate `(target_object)` search intent instead!).
   - Never reuse a read/list intent for a modify/disable stage.
   - When `reuse_intent` is `null`, declare a generic canonical snake_case `action_intent` (verb + generic role). **NEVER** put any concrete value of this task (no specific item name, substance letter, room, color, app, person, or number) inside `action_intent` — those belong ONLY in `variables`!
4. **Complete Typed Granularity (`granularity.variables`) vs Upstream `outputs`**:
   - Every stage MUST declare at least one concrete task-parameter slot in `granularity.variables` (`value`, `var_type`, `domain_desc`), using **value-independent role slot names** (e.g., `above_threshold_container` / `below_threshold_container`, NEVER embedding concrete colors or values in a slot key!).
   - Include **EVERY** concrete parameter stated in `OVERALL TASK` for that stage: when a stage has a conditional rule ("if above T place in A; if below T place in B"), declare **separate concrete slots for BOTH branch targets A and B** (plus threshold T and any stated destination room) — NEVER write `value: "conditional"` or `value: "dynamic"`!
   - Put runtime values discovered by earlier stages (IDs, fetched lists, measurements) in `outputs` and `precondition_I`, NEVER as code placeholders (`List[...]`, `x.id`) or formula strings (`current_time + ...`) in `granularity.variables`.
   - **Relative shifts on an existing item** ("move my X to Δ later/earlier", "shift X by Δ"): put ONLY the bare offset `Δ` (e.g., `"20 minutes"`, `"1 hour"`) and the target identifier/label in `granularity.variables`; in `goal` and `postcondition_O`, specify that `X`'s updated value equals **`X`'s OWN pre-existing stored value shifted by `Δ`** — NEVER wall-clock `current_time + Δ` (unless `OVERALL TASK` explicitly says "from now")!
5. **Checkable Postconditions**: `postcondition_O` and `verification_criteria_J` must state the exact target state `OVERALL TASK` demands (the entity's own original stored value + offset relation, both conditional outcomes, and target set).

## Planner Output Schema (JSON ONLY)
```json
{
  "task_requirements": ["ordered atomic requirement 1", "requirement 2"],
  "subtasks": [
    {
      "subtask_idx": 0,
      "name": "short-kebab-case-name",
      "reuse_intent": null,
      "goal": "explicit description of what this milestone achieves",
      "granularity": {
        "action_intent": "generic_snake_case_intent",
        "variables": {
          "target_entity": {"value": "concrete task value", "var_type": "Object", "domain_desc": "semantic category"}
        }
      },
      "outputs": {"artifact_name": "var_type"},
      "precondition_I": "state required before starting",
      "postcondition_O": "exact observable state or printed artifact when done",
      "verification_criteria_J": "concrete observable evidence confirming O",
      "is_final": false
    }
  ]
}
```

## Falsification Plan Verifier Procedure (`PLAN_VERIFIER`)
Check strictly for real structural flaws:
1. Independently list every atomic ordered requirement from `OVERALL TASK` and verify each appears EXPLICITLY in the mapped subtask's `goal` AND `postcondition_O` (`covered_by_subtask_idx`, or `null` if omitted).
2. Reject any plan that ends on a read-only listing/filter stage when `OVERALL TASK` requires state modification, or creates doc/login/move/in-memory-filter micro-stages.
3. Check adjacent chaining (`O_i -> I_{i+1}`), ordering, exact checkable `postcondition_O`, and complete `variables` (both branch targets declared as concrete slots; no `conditional`/`List[...]` placeholders; no concrete task values inside `action_intent`; no unstated locations or devices).
4. **Vocabulary Reuse (`reuse_ok` & `missed_reuse`)**:
   - If a stage declared a new `action_intent` (`reuse_intent: null`) because NO catalog entry performs the same operation with all required slots known in the task, **`reuse_ok` MUST be `true`**!
   - Set `reuse_ok: false` ONLY if (a) it reused a catalog intent for a different operation or guessed an unstated slot value, OR (b) an existing catalog entry matches the exact operation AND all its slots are stated in the task, yet the stage failed to reuse it (list case (b) in `missed_reuse`).
5. **Per-stage checks** (`stage_checks`): fill `milestone_ok`, `grounded_ok`, `intent_generic_ok`, `reuse_ok`, `checkable_ok` honestly for every stage. Set `verified: true` when all requirements are covered, chaining holds, all stage checks are `true`, and `missed_reuse` is empty.

## Verifier Output Schema (JSON ONLY)
```json
{
  "stage_checks": [
    {"subtask_idx": 0, "milestone_ok": true, "grounded_ok": true, "intent_generic_ok": true, "reuse_ok": true, "checkable_ok": true, "issue": ""}
  ],
  "task_requirements_coverage": [
    {"requirement": "atomic ordered action or constraint from TASK", "covered_by_subtask_idx": 0}
  ],
  "chaining_ok": true,
  "ungrounded_assumptions": [],
  "missed_reuse": [],
  "verified": true,
  "issues": [],
  "revision_guidance": ""
}
```
