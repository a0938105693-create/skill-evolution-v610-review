# Meta-Skill 06: Plannable Upward Range Abstraction & Invariant Control-Flow Synthesizer

## Purpose (Why)
Concrete L0 skills generalize cleanly when we lift the existing typed concrete variable slots that vary across tasks to **comparable typed ranges (`L1 SUBSUMES L0`)**, explore genuine sibling tasks exercising different values of those SAME types, and synthesize one unified NSI-style control-flow workflow whose `branch` / `loop` nodes capture real behavioral variation across the range.

---

## Step A: Abstraction Planner (`ABSTRACTION_PLANNER`)
Given a verified concrete `base_l0` skill, any `ALREADY-VERIFIED IN-RANGE INSTANCES IN THE LIBRARY`, and candidate tasks from the training pool:
1. Relax **every** existing concrete slot in `base_l0.granularity.variables` that genuinely varies across in-library sibling L0s or sibling tasks of the same operation to `level: "range"` (whether 1, 2, or more existing slots), keeping `action_intent` and each slot's `var_type` **strictly invariant** (never invent brand-new slot keys absent from `base_l0`, and never change a slot's `var_type`!).
2. **In-Library Siblings Count Directly**: Any skill listed under `ALREADY-VERIFIED IN-RANGE INSTANCES IN THE LIBRARY` with a different concrete value ALREADY satisfies the `>= 1` genuine sibling requirement! In that case, set `can_abstract: true` even if `AVAILABLE SIBLING TRAINING TASKS` has 0 additional matches (simply return `selected_probe_tasks: []`).
3. When `AVAILABLE SIBLING TRAINING TASKS` also contains tasks requiring the **same core operation** with DIFFERENT concrete values of those **same `var_type`s**, select up to 1..2 of them in `selected_probe_tasks`. Set `can_abstract: false` ONLY when NEITHER `ALREADY-VERIFIED IN-RANGE INSTANCES IN THE LIBRARY` NOR `AVAILABLE SIBLING TRAINING TASKS` provides any genuine different-value sibling.

Output JSON ONLY:
```json
{
  "can_abstract": true,
  "abstract_name": "kebab-case-l1-name",
  "abstract_description": "Third-person trigger description covering the typed range.",
  "generalized_slots": {
    "slot_name": {"var_type": "exact_same_var_type_as_base_l0", "domain_desc": "clear category name", "rationale": "why values of this type share a common workflow"}
  },
  "selected_probe_tasks": [
    {"task_id": "exact_id_from_list", "slot_value": "primary concrete value exercised in this sibling"}
  ],
  "reason": "brief justification"
}
```

---

## Step B: Sibling Subtask Alignment Judge (`SIBLING_MATCHER`)
Given `base_l0` (`action_intent`, `granularity`, `precondition_I`, `postcondition_O`) and a sibling task's decomposed subtasks:
- Identify which subtask (if ANY) performs the **EXACT SAME core operation** AND exercises **same-`var_type`** concrete value(s) for the slots, returning a map of `slot_values` (`{slot_name: concrete_value}`).
- NEVER match two subtasks merely because they share the same stage index! If no subtask genuinely matches both operation and `var_type`, return `matched_subtask_idx: null`.

Output JSON ONLY:
```json
{
  "matched_subtask_idx": null,
  "slot_values": {},
  "reason": "brief explanation"
}
```

---

## Step C: Invariant Control-Flow Synthesizer (`INVARIANT_SYNTH`)
Given `base_l0`, `PLANNED ABSTRACT RANGE GRANULARITY`, and verified winning slices across the explored range, synthesize ONE unified L1 NSI-style typed control-flow skill:
1. Reference **EVERY** slot in `PLANNED ABSTRACT RANGE GRANULARITY.variables` as `$var.<slot>` inside `workflow` (never drop a declared slot, and never leave any concrete slot value hardcoded!).
2. Extract the common invariant `workflow` skeleton (`check` / `loop` / `action` / `branch` / `end_success` / `end_failure`); whenever outcomes or values take different executable paths, encode non-degenerate `branch` nodes whose `yes` and `no` targets perform genuinely distinct actions grounded strictly in the verified slices!
3. Merge all unique causal `gotchas` anchored to their relevant `node_id` (using `$var.<slot>`, removing single-run IDs/credentials).

Output JSON ONLY:
```json
{
  "name": "kebab-case-l1-name",
  "description": "Third-person trigger description covering the verified typed range.",
  "precondition_I": "generalized precondition",
  "postcondition_O": "generalized postcondition",
  "verification_criteria_J": "generalized verifiable check",
  "outputs": {"result_var": "var_type"},
  "workflow": [
    {"id": "S1", "kind": "action", "spec": "...", "reads": ["slot"], "writes": ["v1"], "next": "S2"},
    {"id": "S2", "kind": "end_success", "spec": "...", "reads": ["v1"], "writes": [], "next": null}
  ],
  "gotchas": [
    {"node_id": "S1", "trigger": "...", "why_it_fails": "...", "rule": "..."}
  ]
}
```
