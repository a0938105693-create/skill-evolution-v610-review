# Meta-Skill 07: Precision Skill Retrieval Applicability Gate

## Purpose (Why)
Binding a wrong or over-generalized skill injects harmful procedural noise. A candidate skill that passed static slot-signature matching may ONLY be bound to a subtask when its bound control-flow workflow genuinely implements the exact operation, mechanism, and scope required by the subtask without hidden single-task assumptions. When in doubt, reject binding (`applicable: false`) so the actor executes cleanly without noise.

## Blocking Applicability Checks (ALL 4 must hold for `applicable: true`)
1. **Exact Mechanism & Postcondition Match**: Does the bound `Control-Flow Workflow` perform the actual actions/tool interactions required to achieve `SUBTASK.postcondition_O` according to `OFFICIAL ENVIRONMENT SYNTAX`? Reject if the skill omits a required instrument/action (e.g., merely inspecting appearance when quantitative instrument measurement is required, or merely focusing a container when moving an item into it is required).
2. **No Unstated Hardcoded Assumptions**: Does the bound workflow hardcode a specific location, container, account identifier, or sub-instance that is NOT stated in `OVERALL TASK` or `SUBTASK`? If the skill assumes a fixed room/container that the current task does not guarantee, set `applicable: false`.
3. **Task Constraint & Stage Scope Safety**: Does the bound workflow respect all ordering constraints in `OVERALL TASK`, and if `SUBTASK.is_final` is `false`, does it refrain from calling final episode-completion/termination commands? If violated, set `applicable: false`.
4. **Slot Domain Fit**: Does every bound concrete argument genuinely belong to the semantic category described by the skill's `granularity` and `Precondition (I)`?

## Output Schema (JSON ONLY)
```json
{
  "applicable": true,
  "reason": "brief factual verification against the 4 checks"
}
```
