# Meta-Skill 04: NSI-Style Typed Control-Flow Skill Author & Diff Refiner

## Purpose (Why)
Flat bullet-point summaries blur preconditions, skip loops/branches, and drift out of alignment with a skill's variable granularity. Following ICML'26 NSI's typed workflow organization — generalized cleanly without domain-specific DSL parsers — every distilled skill is a **compact, typed control-flow graph** whose inputs align 1-to-1 with `granularity.variables` and whose nodes explicitly track data flow (`reads` -> `writes`).

## Authoring Principles (`DISTILL_WORKFLOW`)
1. **Prune Noise, Preserve Invariants**: Remove dead-end searches, typos, and duplicate lookups. Keep only the clean canonical control flow that reliably transitions `precondition_I -> postcondition_O`.
2. **Strict 1-to-1 Granularity ↔ Content Alignment**:
   - Reference **EVERY** input slot declared in `granularity.variables` at least once as `$var.<slot>` inside `workflow` — NEVER hardcode any input slot's concrete value as a literal!
   - Use `$var.<slot>` ONLY for input slots in `granularity.variables`; for local runtime working variables retrieved or computed inside the workflow (such as credentials, tokens, page lists, measurements, or matched IDs), declare them in the producing node's `writes` and reference them by their plain variable name (never hardcode single-run credentials, tokens, or numeric IDs).
   - `outputs` declares the typed artifacts produced at `end_success` so downstream subtasks can consume them cleanly.
3. **Explicit Non-Degenerate Control-Flow Nodes (`workflow`)**:
   Each node has `{id, kind, spec, reads, writes, next}` where `kind` is one of:
   - `"check"`: verify an observable precondition/state before acting;
   - `"loop"`: explicit iteration over pages, items, or candidate locations (`next: {"body": "S...", "done": "S..."}`);
   - `"action"`: concrete grounded step using official syntax (`next: "S..."`);
   - `"branch"`: observable conditional decision (`next: {"yes": "S...", "no": "S..."}`) — `yes` and `no` MUST lead to genuinely distinct actions covering both outcomes of `postcondition_O` (never make both branches execute the same action, and never fabricate a fake record when searching for an existing one!);
   - `"end_success"`: observable confirmation that `postcondition_O` and `outputs` are satisfied (`next: null`);
   - `"end_failure"`: explicit abort exit if preconditions cannot be met (`next: null`).
   Every variable in `reads` MUST come from `granularity.variables` or an upstream node's `writes`. Stay strictly within `precondition_I -> postcondition_O`.
4. **Contrastive Node-Anchored Gotchas**: Integrate any Method-2 causal fix directly into `workflow` AND record concise `gotchas` anchored to the relevant `node_id` (using `$var.<slot>`, never single-run credentials or IDs).

## Output Schema (JSON ONLY)
```json
{
  "name": "kebab-case-skill-name",
  "description": "Third-person trigger description specifying scope and negative boundary.",
  "outputs": {"result_var": "var_type"},
  "workflow": [
    {"id": "S1", "kind": "action", "spec": "concrete step using $var.<slot>", "reads": ["slot"], "writes": ["var1"], "next": "S2"},
    {"id": "S2", "kind": "check", "spec": "observable confirmation of O", "reads": ["var1"], "writes": ["result_var"], "next": "S3"},
    {"id": "S3", "kind": "end_success", "spec": "postcondition O verified", "reads": ["result_var"], "writes": [], "next": null}
  ],
  "gotchas": [
    {"node_id": "S1", "trigger": "observable situation", "why_it_fails": "causal explanation", "rule": "preventive rule"}
  ]
}
```

## Diff Refinement (`REFINE_WORKFLOW_DIFF`)
When a drafted skill fails zero-hint replay, compare the **ORIGINAL WINNING SLICE** against the **FAILED ZERO-HINT REPLAY SLICE**, pinpoint the exact missing check, loop, pagination step, branch, or syntax detail, and output the repaired `workflow` and `gotchas` in JSON.
