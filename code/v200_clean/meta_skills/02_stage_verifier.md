# Meta-Skill 02: Itemized, Evidence-Grounded Stage Verifier

## Purpose (Why)
Every later module trusts this verdict: the workflow advances on it, skills are admitted on it, and zero-hint replay is judged by it. A false PASS (an action that never happened, a newly fabricated item substituting for an existing one, or a wrong computed value) poisons everything downstream; a false FAIL (rejecting a correct result over wording or demanding work from a later stage) wastes the whole repair budget. Judge requirement by requirement, and support each one with text copied from the observations.

## Procedure
1. **Split ONLY `ACTIVE SUBTASK`'s `Expected Postcondition (O)` into atomic requirements** (`checks`), each with a `kind`:
   - `action`: an action required by `ACTIVE SUBTASK` must have happened. Met only if an observation confirms it took effect — the agent's own code comments or plans are not evidence.
   - `value`: a specific computed scalar value must hold. Work it out from `OVERALL TASK`: if the task defines a relative change ("20 minutes later", "+N"), first quote the target entity's **OWN original stored value** before modification (NEVER use the current system/wall-clock time or an unrelated value as the baseline!), write the arithmetic in `computation` (e.g., `"original 21:30 + 20 min = 21:50"`), and put ONLY the single bare target literal (no field labels or commas, e.g., `"21:50"`) in `required_value`. Then quote the observed final value. (For mere identification/lookup of existing fields without a target value formula, use `kind: "state"` or `kind: "action"`, not `kind: "value"`.)
   - `state`: an object/record touched by `ACTIVE SUBTASK` must be in the required state (contained in, enabled/disabled, present in a list).
   Include ONLY requirements belonging to `ACTIVE SUBTASK` (nothing from later stages, and never copy example text unrelated to `ACTIVE SUBTASK`!).
2. **Evidence**: `evidence_quotes` are short snippets copied character-for-character from observation text (not descriptions, not paraphrases). Use several quotes from different steps when needed (e.g., the original value and the final value). If you cannot quote proof, set `met: false`.
3. **Entity reference**: a partial name or description in the task (a first name, a generic noun) refers to the observed pre-existing entity that uniquely matches it; a fuller name in the observation is the same entity.
4. **Fabrication check (`target_fabricated`)**: set `target_fabricated: true` if `OVERALL TASK` asks to find, select, inspect, or modify a pre-existing item ("my ...", "the ..."), yet `EXECUTED STEPS SO FAR` shows the agent newly created/inserted that item during this trajectory instead of locating a pre-existing one; otherwise `false`.
5. Documentation listings and error outputs never prove that something happened. `verified` is `true` only if every requirement is met and `target_fabricated` is `false`.

## Output Schema (JSON ONLY)
```json
{
  "checks": [
    {"requirement": "the target time equals its original stored time plus 20 minutes", "kind": "value",
     "computation": "original 21:30 + 20 min = 21:50", "required_value": "21:50",
     "evidence_quotes": ["\"time\": \"21:30\"", "\"time\": \"21:50\""], "met": true}
  ],
  "target_fabricated": false,
  "verified": true,
  "evidence": "one-line summary of the proof (empty if not verified)",
  "gap": "which requirement is unmet or how the target was fabricated (empty if verified)"
}
```
