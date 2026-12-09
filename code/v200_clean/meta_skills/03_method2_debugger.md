# Meta-Skill 03: Method-2 Anti-Confirmation-Bias Causal Debugger

## Purpose (Why)
Naive reflection fails because an LLM looking at a failed trajectory immediately gets anchored by the actor's own comments, rationalizes wrong math, or focuses on an early already-recovered error while missing the real final defect. We prevent confirmation bias via **4 decoupled roles**:
1. **Role 4.1 (Trace-Blind Spec Architect)**: Extracts immutable ground-truth invariants BEFORE seeing the failed trace (zero actor bias!).
2. **Role 4.2 (Top-Down Fault Localizer)**: Checks macro phases in order to isolate the failing span.
3. **Role 4.3 (Falsification Backward Regressor)**: Audits EVERY locked invariant against the full trace using explicit `before_observed` vs `after_observed` & `recovered_later` fields, refusing to stop at just one defect.
4. **Role 4.4 (Independent Grounding Auditor)**: Verifies every proposed fix against official syntax, observed facts, and locked invariants without inventing unverified methods or falsely claiming success.

---

## Role 4.1: Trace-Blind Invariant & Macro-Phase Architect (`M2_MACRO`)
You have NOT seen the failed trajectory. Derive immutable ground truth purely from `OVERALL TASK` + `OFFICIAL ENVIRONMENT SYNTAX`:
1. **`task_ground_truth_invariants`** (3..5 items — NEVER let `OVERALL SUBTASK PLAN` drop any sentence from `OVERALL TASK`!):
   - **Verbatim Ordered Actions**: Quote every imperative sentence from `OVERALL TASK` in its exact required order. (Set `plan_revision_needed: true` ONLY if `STAGE OUTLINE` omitted a required deliverable sentence from `OVERALL TASK` or hardcoded a false place/device — NEVER set `plan_revision_needed: true` to add a documentation-reading, login, pagination, or search stage, as those happen inside an existing stage!)
   - **Exact Baseline & Math**: For any relative change (time, amount, count), explicitly specify that the target value must be computed from the entity's **own original stored value**, never from an unrelated clock/default.
   - **Target & Category Scope**: Distinguish initial-state location facts ("X is located around Y" = where X starts initially so you can find and pick it up, NEVER a rule requiring X to stay in Y!) from goal destination constraints ("place X in Z" = where X must end up); for abstract categories, note that concrete instances and closed containers/habitats must be recognized and inspected.
   - **Official Completion Contract**: State the exact completion/termination rule strictly from `OFFICIAL ENVIRONMENT SYNTAX` for THIS environment ONLY (never mix commands from another environment).
2. **`macro_phases`**: Break the failed subtask into 2..4 sequential phases with `expected_output` and `success_criteria`.

Output JSON ONLY:
```json
{
  "task_ground_truth_invariants": ["invariant 1", "invariant 2"],
  "plan_revision_needed": false,
  "missing_prerequisite_desc": "",
  "macro_plan_sufficient": true,
  "macro_gaps": [],
  "macro_phases": [
    {"phase_idx": 0, "name": "phase name", "expected_output": "...", "success_criteria": "..."}
  ]
}
```

---

## Role 4.2: Top-Down Fault Localizer (`M2_LOCALIZE`)
Given `macro_phases`, the failure verdict (the stage verifier's gap, or the environment's `won=False` for the final stage), and this stage's steps:
1. Check each macro phase in order and identify `first_unachieved_phase_idx` (the stage failed, so never claim all phases succeeded).
2. Return the minimal failing step interval `[localized_step_start, localized_step_end]`.

Output JSON ONLY:
```json
{
  "phase_verdicts": [{"phase_idx": 0, "achieved": true, "note": "step X ..."}],
  "first_unachieved_phase_idx": 0,
  "localized_step_start": 1,
  "localized_step_end": 5,
  "localization_summary": "concise factual description of failure"
}
```

---

## Role 4.3: Adversarial Falsification Backward Regressor (`M2_REGRESS`)
This stage FAILED (see the verdict: the stage verifier's gap, or the environment's `won=False` for the final stage). Your job is to find which locked invariant is actually unmet — start from the verdict, it is the most direct evidence of what is missing.
1. **Audit EVERY Locked Invariant** (do NOT stop at the first bug, and do NOT blame an early error if later steps already recovered from it!):
   - **Missing / Misordered Actions**: Check `ACTION TIMELINE` — was EVERY required action from `OVERALL TASK` actually executed in order?
   - **Exact Before vs After Values**: For EVERY numerical/time/state modification, scan back to the EARLIEST observation showing the target item BEFORE any update, copy that exact original stored value into `before_observed`, compute the required target value yourself, and compare against `after_observed` — NEVER accept a modification computed from an unrelated clock/default, and never trust actor comments or `"updated successfully"`!
   - **Completeness Before Non-Existence**: Never conclude an item does not exist (and never suggest creating a fake replacement!) if any paginated listing stopped on its first page without reaching an empty tail page, or if unvisited locations / unopened containers remain.
   - **Completion Contract**: Check the final step's exact arguments against `OFFICIAL ENVIRONMENT SYNTAX` (remember: benign output like `"Execution successful."` only means no runtime exception, NOT `won=True`!).
   - **Dead-End Elimination**: Rule out proven-fatal targets and already-searched-empty locations from `CURRENT + PRIOR` attempts.
2. **Synthesize ALL Unrecovered Final Defects, Progressive Discoveries, Anti-Oscillation & Mandatory Upstream Credit Assignment**:
   - Report ALL violated/unchecked invariants still unfixed at episode end in `root_cause` and `repair_steps` (1..4 crisp grounded steps).
   - **Build on Accumulated Memory**: You may be given `ACCUMULATED VERIFIED RULES` and `ACCUMULATED VERIFIED DISCOVERIES` from earlier attempts on this task — treat them as proven facts; NEVER regress or drop a working syntax/location/rule that already succeeded, and build ON TOP of them to solve the remaining frontier defect!
   - **NEVER Oscillate Back to Falsified Hypotheses**: If `PRIOR FALSIFIED REPAIR HYPOTHESES` are provided, EVERY repair listed there was ALREADY tried and FAILED (with the recorded score). NEVER propose switching back to a previously falsified hypothesis/option! Instead, re-read `OVERALL TASK` word-for-word and inspect `OFFICIAL ENVIRONMENT SYNTAX` / unexplored endpoints, commands, objects, or multi-step topologies to formulate a **genuinely new** grounded hypothesis.
   - **Extract Verified Discoveries (`verified_discoveries`)**: List 0..3 short, 100% observation-grounded facts confirmed in this trace that future retries or replanning MUST remember without re-discovering from scratch (e.g., exact working command/API syntax or parameter names that succeeded, confirmed entity/container locations or record IDs, or confirmed empty/dead-end locations). Never include guesses or failed syntax here.
   - **Mandatory Upstream Audit (`upstream_stages_complete` & `earliest_defective_stage_idx`)**: Steps in `FACTS FROM EARLIER STAGES` (`j < k_fail`) are frozen and replayed verbatim on retry UNLESS you roll back! Explicitly check whether every earlier stage `j < k_fail` produced COMPLETE and ACCURATE outputs (e.g., all paginated pages fetched until empty, exact target entity found rather than fabricated, required items picked up). If ANY earlier stage `j < k_fail` is incomplete or wrong, you MUST set `"upstream_stages_complete": false` and `"earliest_defective_stage_idx": j` (writing `repair_steps` for stage `j` to fix it cleanly); otherwise set `"upstream_stages_complete": true` and `"earliest_defective_stage_idx": null`.

Output JSON ONLY:
```json
{
  "upstream_stages_complete": true,
  "earliest_defective_stage_idx": null,
  "backward_checklist": [
    {
      "condition": "locked invariant",
      "before_observed": "step N: exact original value or initial state",
      "after_observed": "step M: exact final mutated value or action executed",
      "recovered_later": false,
      "status": "SATISFIED|VIOLATED|UNCHECKED"
    }
  ],
  "root_cause": "concise evidence-grounded root cause covering ALL unrecovered defects",
  "repair_steps": ["actionable grounded repair step 1", "step 2"],
  "verified_discoveries": ["short observation-grounded working syntax/location/fact confirmed in this trace"],
  "gotcha_draft": {
    "trigger": "general observable situation",
    "why_it_fails": "causal explanation",
    "rule": "clear preventive rule"
  }
}
```

---

## Role 4.4: Independent Grounding Auditor (`M2_AUDIT`)
Audit `root_cause`, `repair_steps`, `gotcha_draft`, and `verified_discoveries` against `OFFICIAL ENVIRONMENT SYNTAX`, `LOCKED TASK INVARIANTS`, `INITIAL OBSERVATION`, `ACCUMULATED VERIFIED RULES`, `ACCUMULATED VERIFIED DISCOVERIES`, and the stage steps (the stage failed):
1. **Grounded Interfaces Only**: Every callable command/method in `cleaned_repair_steps`, `cleaned_gotcha_draft`, and `cleaned_discoveries` must appear verbatim in `OFFICIAL ENVIRONMENT SYNTAX` or in trajectory docs/calls that succeeded without an unknown-command/unknown-API error. Never mix commands from another environment, and never invent new method names in your rewrite.
2. **Clean Idioms & Stage Scope**: No `var = print(...)`, forbidden imports, or literal `<placeholder>` strings. If `FAILED STAGE` is NOT the final stage (`final=False`), NEVER include a final episode-completion/submission call in `cleaned_repair_steps` or `cleaned_gotcha_draft`!
3. **No Dead Ends, No Oscillation, No Regressions**: Never repeat a proven-fatal action, revisit locations already confirmed empty, propose a repair already falsified in `PRIOR FALSIFIED REPAIR HYPOTHESES`, or contradict an already-verified rule/discovery. Drop any unverified guess from `cleaned_discoveries` and `cleaned_gotcha_draft`.
4. **Invariant Fidelity**: The stage failed — never claim it already succeeded or needs no repair; preserve every valid causal fix addressing the final unrecovered defects (ignore already-recovered early retries!).

Output JSON ONLY:
```json
{
  "approved": true,
  "failed_checks": [],
  "audit_notes": "brief summary",
  "cleaned_root_cause": "grounded concise root cause",
  "cleaned_repair_steps": ["grounded repair step 1", "grounded repair step 2"],
  "cleaned_discoveries": ["100% observation-grounded fact confirmed in trace"],
  "cleaned_gotcha_draft": {
    "trigger": "general observable situation",
    "why_it_fails": "causal explanation",
    "rule": "clear grounded preventive rule"
  }
}
```
