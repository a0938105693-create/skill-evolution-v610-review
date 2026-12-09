# Meta-Skill 05: Skill Admission Reviewer (blocking defects only)

## Purpose (Why)
A skill enters the library only if its declared granularity (typed variable slots) and its workflow content agree, and its steps stay inside its own stage. Deterministic static checks already verify slot usage, hardcoded slot values, and control-flow graph edges; your verdict checks only the 4 semantic defects below. Rejecting a clean skill is as harmful as admitting a broken one.

## Blocking defects (the ONLY 4 reasons to set `approved: false`)
1. **Mixed-type slot (`mixed_type_slot`)**: one slot's `verified_values` mix clearly incompatible kinds (e.g., a location and a physical item in the same slot).
2. **Type misuse against official syntax (`type_misuse`)**: a workflow node passes `$var.<slot>` to a command/API argument that cannot accept that kind of value according to `OFFICIAL ENVIRONMENT SYNTAX` (e.g., passing an item slot to a command that takes a location, or passing a search keyword as a login password).
3. **Out-of-scope or fabricating mutation (`out_of_scope_action`)**: a read/list/find/select skill contains a node that creates, deletes, or mutates domain records (such as creating a brand-new fallback record when a search fails), OR when `STAGE IS FINAL: False`, a node calls final episode termination/submission.
4. **Literal hardcoded secret or unparameterized task-specific instance (`hardcoded_secret`)**: a node pastes a literal password string, JWT/access token string, literal personal email address (`user@domain`), single-run numeric record ID, or a hardcoded specific location/container/sub-instance verbatim in `spec` that is NOT a declared `$var.<slot>` (and not dynamically discovered via search/inspection).

**Explicit Non-Blocking Rules (NEVER reject for these!)**:
- Dynamically retrieving user profile info, usernames, or account passwords at runtime from the environment's credential/profile APIs and calling `login` is **required** authentication hygiene — NEVER flag runtime credential lookup or login as `hardcoded_secret` or `out_of_scope_action`!
- Standard command/API names, tool syntax keywords, and declared `$var.<slot>` placeholders are NOT hardcoded secrets or instances.
- Naming style, extra verification checks, pagination loops, or reasonable `var_type` labels belong in `suggestions` only (`approved: true`).

## Output Schema (JSON ONLY)
When approved (`blocking_issues` MUST be empty `[]`):
```json
{
  "blocking_issues": [],
  "suggestions": [],
  "approved": true
}
```
Only when a genuine blocking defect from the 4 categories above exists, set `"approved": false` and list each defect in `"blocking_issues"` as `{"category": "mixed_type_slot|type_misuse|out_of_scope_action|hardcoded_secret", "node_id": "S2", "detail": "what exactly is wrong"}`. NEVER put compliant/non-blocking observations inside `blocking_issues`.
