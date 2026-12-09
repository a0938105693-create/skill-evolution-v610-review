"""Agent 4: 方法二 —— 聚焦单个失败阶段的 4 步层级因果归因。

与你给的流程一一对应：
  4.1 先不看轨迹，从任务原文与环境语法定出该阶段的硬性不变量，并把该阶段拆成 2~4 个宏观阶段（各有标准输出与成功标准），
      检查宏观阶段联合起来是否足以完成该阶段；
  4.2 逐个宏观阶段对照本阶段切片，找到第一个没达成的宏观阶段，区间过长时递归下钻；
  4.3 逆向归因：列出完成所需条件，逐条对照观测核对（前后值、检索完整性、完成契约、已证伪的死路），给出修复步骤；
  4.4 独立接地审校：只允许环境语法或轨迹里真实出现过的指令，不允许宣称"已成功"。

输入只给该阶段需要的信息：阶段规格、阶段核验器给出的"差什么"（或环境分数）、前序阶段的事实、本阶段本次切片、本阶段历次失败的动作线。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from v200_clean.core.llm import LLMClient, format_steps_with_budget
from v200_clean.core.prompts import (
    M2_BACKWARD_REGRESS_SYSTEM,
    M2_GROUNDING_AUDIT_SYSTEM,
    M2_LOCALIZE_SYSTEM,
    M2_MACRO_PHASE_SYSTEM,
)
from v200_clean.core.schemas import (
    EpisodeTrace,
    Method2Diagnosis,
    SkillGotcha,
    StepRecord,
    TaskPlan,
)
from v200_clean.envs.base import BaseEnvAdapter


def _locate_failed_subtask_idx(plan: TaskPlan, failed_trace: EpisodeTrace) -> int:
    for sp in failed_trace.subtask_spans:
        if not sp.achieved:
            return min(max(0, sp.subtask_idx), len(plan.subtasks) - 1)
    return len(plan.subtasks) - 1


def _code_line(action: str) -> str:
    return " ; ".join(
        ln.strip() for ln in str(action or "").splitlines() if ln.strip() and not ln.strip().startswith("#")
    ) or str(action or "").strip()


def _build_action_timeline(steps: List[StepRecord], env: Optional[BaseEnvAdapter] = None) -> str:
    """紧凑动作索引（折叠连续重复步，只标注报错），让模型先看清"做了哪些动作、顺序如何"。"""
    if not steps:
        return "(no actions)"
    lines: List[str] = []
    i = 0
    while i < len(steps):
        st = steps[i]
        act = _code_line(st.action)
        j = i + 1
        while j < len(steps) and _code_line(steps[j].action) == act:
            j += 1
        err = " [ERROR]" if (env is not None and env.is_error_observation(st.observation)) else ""
        if st.done and not st.score >= 100:
            err += " [EPISODE ENDED]"
        rng = f"Steps {st.step_idx}..{steps[j - 1].step_idx} (x{j - i})" if j - i > 1 else f"Step {st.step_idx}"
        lines.append(f"  {rng}: {act[:140]}{err}")
        i = j
    return "\n".join(lines)


def _dedup_consecutive_steps(steps: List[StepRecord]) -> List[StepRecord]:
    out: List[StepRecord] = []
    prev = None
    for st in steps:
        key = (str(st.action or "").strip(), str(st.observation or "").strip()[:300])
        if key != prev:
            out.append(st)
            prev = key
    return out


def _stage_steps(trace: EpisodeTrace, k: int) -> List[StepRecord]:
    return [s for s in trace.steps if s.subtask_idx == k and not s.prefix_replayed]


def run_method2_diagnosis(
    env: BaseEnvAdapter,
    plan: TaskPlan,
    failed_trace: EpisodeTrace,
    prior_traces: Optional[List[EpisodeTrace]],
    llm: LLMClient,
    seed: int = 42,
    stage_idx: Optional[int] = None,
    verifier_gap: str = "",
    accumulated_rules: Optional[List[SkillGotcha]] = None,
    accumulated_discoveries: Optional[List[str]] = None,
    prior_diagnoses: Optional[List[Dict[str, Any]]] = None,
) -> Method2Diagnosis:
    """对失败阶段 k 执行 4 步层级因果归因，返回经审校的诊断。"""
    usage_before = llm.usage.snapshot()
    syntax = env.syntax_guide()
    init_obs_ctx = failed_trace.initial_obs[:2000]
    k_fail = stage_idx if stage_idx is not None else _locate_failed_subtask_idx(plan, failed_trace)
    k_fail = min(max(0, k_fail), len(plan.subtasks) - 1)
    z = plan.subtasks[k_fail]

    if not verifier_gap:
        sp = next((x for x in failed_trace.subtask_spans if x.subtask_idx == k_fail), None)
        verifier_gap = (sp.gap if sp else "") or ""
    if z.is_final:
        verdict = f"FINAL-STAGE RESULT: environment evaluator says won=False (score={failed_trace.score})."
        if verifier_gap:
            verdict += f" Note: {verifier_gap}"
    else:
        verdict = f"STAGE VERIFIER VERDICT: postcondition NOT achieved. Gap reported by the verifier: {verifier_gap or '(not specified)'}"

    plan_outline = "\n".join(
        f"  [{s.subtask_idx}] {s.name} (final={s.is_final}): goal={s.goal} | O={s.postcondition_O}" for s in plan.subtasks
    )
    stage_brief = (
        f"[{z.subtask_idx}] {z.name} (final={z.is_final})\n  Goal: {z.goal}\n  Precondition (I): {z.precondition_I}\n"
        f"  Postcondition (O): {z.postcondition_O}\n  Verification (J): {z.verification_criteria_J}"
    )

    stage_slice = _stage_steps(failed_trace, k_fail)
    earlier = [s for s in failed_trace.steps if s.subtask_idx < k_fail or s.prefix_replayed]
    earlier_txt = (
        format_steps_with_budget(_dedup_consecutive_steps(earlier), llm=llm, max_tokens_budget=7500, keep_recent_verbatim=8)
        if earlier else "(this is the first stage)"
    )
    stage_timeline = _build_action_timeline(stage_slice, env)
    stage_txt = format_steps_with_budget(_dedup_consecutive_steps(stage_slice), llm=llm, max_tokens_budget=6000, keep_recent_verbatim=10)

    prior_blocks = []
    for i, tr in enumerate((prior_traces or [])[-3:], 1):
        ps = _stage_steps(tr, k_fail)
        if ps:
            last_ok = next((s.observation.replace("\n", " ")[:160] for s in reversed(ps) if not env.is_error_observation(s.observation)), "")
            tail_note = f"\n  [Last non-error obs]: {last_ok}" if last_ok else ""
            prior_blocks.append(f"--- earlier failed attempt #{i} on this stage (score={tr.score}) ---\n{_build_action_timeline(ps, env)}{tail_note}")
    prior_txt = "\n\n".join(prior_blocks) if prior_blocks else "(none — first attempt on this stage)"

    rules_txt = ""
    if accumulated_rules:
        r_lines = [f"  - When {g.trigger}: {g.rule} (Why: {g.why_it_fails[:120]})" for g in accumulated_rules[-8:]]
        rules_txt += (
            "ACCUMULATED VERIFIED RULES FROM EARLIER ATTEMPTS ON THIS TASK (proven facts — DO NOT contradict or forget; build ON TOP of them!):\n"
            + "\n".join(r_lines)
            + "\n\n"
        )
    if accumulated_discoveries:
        d_lines = [f"  - {d[:200]}" for d in accumulated_discoveries[-10:]]
        rules_txt += (
            "ACCUMULATED VERIFIED DISCOVERIES ON THIS TASK (confirmed observations/syntax/locations — reuse directly without re-discovering!):\n"
            + "\n".join(d_lines)
            + "\n\n"
        )
    if prior_diagnoses:
        h_lines = []
        for idx_h, h in enumerate(prior_diagnoses[-6:], 1):
            rc_h = str(h.get("root_cause") or "")[:140]
            rep_h = "; ".join(str(x)[:100] for x in (h.get("repair_steps") or [])[:2])
            sc_h = h.get("resulting_score")
            sc_s = f" -> retry STILL FAILED (score={sc_h})" if sc_h is not None else " -> STILL FAILED"
            h_lines.append(f"  - Tried #{idx_h} (stage {h.get('stage')}){sc_s} | Diagnosis: {rc_h} | Tried fix: {rep_h}")
        rules_txt += (
            "PRIOR FALSIFIED REPAIR HYPOTHESES ON THIS TASK (ALREADY TRIED AND DID NOT WIN — DO NOT repeat or oscillate back to these; inspect OVERALL TASK wording & unexplored APIs/actions for a genuinely new fix!):\n"
            + "\n".join(h_lines)
            + "\n\n"
        )

    common_ctx = (
        f"OFFICIAL ENVIRONMENT SYNTAX:\n{syntax}\n\n"
        f"OVERALL TASK:\n{plan.task_instruction}\n\n"
        f"INITIAL OBSERVATION:\n{init_obs_ctx}\n\n"
        f"STAGE OUTLINE:\n{plan_outline}\n\n"
        f"FAILED STAGE:\n{stage_brief}\n\n"
    )

    # ---------------- 4.1 不看轨迹：不变量 + 宏观阶段 ----------------
    task_invariants: List[str] = []
    macro_phases: List[Dict[str, Any]] = []
    plan_rev_needed = False
    missing_prereq = ""
    macro_sufficient = True
    macro_feedback = ""
    for m_round in range(2):
        p1 = common_ctx
        if macro_feedback:
            p1 += f"FIX THESE MACRO GAPS:\n{macro_feedback}\n\n"
        p1 += (
            "Without looking at any trajectory: (1) derive 3..5 strict task_ground_truth_invariants for this stage from OVERALL TASK and "
            "OFFICIAL ENVIRONMENT SYNTAX; (2) decompose the FAILED STAGE into 2..4 sequential macro phases with expected_output and "
            "success_criteria and check that together they achieve the stage postcondition; (3) say whether the stage outline itself is flawed. Output ONLY JSON."
        )
        r1 = llm.chat_json(M2_MACRO_PHASE_SYSTEM, p1, required_keys=["task_ground_truth_invariants", "macro_phases"],
                           max_tokens=950, temperature=0.0, seed=seed + m_round)
        task_invariants = [str(x).strip() for x in (r1.get("task_ground_truth_invariants") or []) if str(x).strip()]
        macro_phases = [m for m in (r1.get("macro_phases") or []) if isinstance(m, dict)]
        plan_rev_needed = bool(r1.get("plan_revision_needed", False))
        missing_prereq = str(r1.get("missing_prerequisite_desc") or "").strip()
        macro_sufficient = bool(r1.get("macro_plan_sufficient", True))
        gaps = [str(x).strip() for x in (r1.get("macro_gaps") or []) if str(x).strip()]
        if macro_sufficient or not gaps:
            break
        macro_feedback = f"Previous macro phases had gaps: {gaps}"
    if not macro_phases:
        macro_phases = [{"phase_idx": 0, "name": z.name, "expected_output": z.postcondition_O, "success_criteria": z.verification_criteria_J}]
    invariants_txt = "\n".join(f"  {i + 1}. {inv}" for i, inv in enumerate(task_invariants)) or "  (follow OVERALL TASK strictly)"

    # ---------------- 4.2 逐宏观阶段定位 + 递归下钻 ----------------
    p2 = (
        common_ctx
        + f"MACRO PHASES TO CHECK IN ORDER:\n{json.dumps(macro_phases, ensure_ascii=False, indent=2)}\n\n"
        + f"{verdict}\n\n"
        + f"THIS STAGE'S STEPS IN THE FAILED ATTEMPT:\n{stage_txt}\n\n"
        + "Identify the FIRST macro phase that was not achieved (or achieved wrongly) and the minimal failing step interval. Output ONLY JSON."
    )
    r2 = llm.chat_json(M2_LOCALIZE_SYSTEM, p2, required_keys=["first_unachieved_phase_idx"], max_tokens=650, temperature=0.0, seed=seed + 10)
    try:
        p_idx = int(r2.get("first_unachieved_phase_idx", 0) or 0)
    except (TypeError, ValueError):
        p_idx = 0
    p_idx = min(max(0, p_idx), len(macro_phases) - 1)
    target_phase = macro_phases[p_idx]
    lo = stage_slice[0].step_idx if stage_slice else 1
    hi = stage_slice[-1].step_idx if stage_slice else max(1, failed_trace.total_steps)

    def _as_int(v: Any, d: int) -> int:
        try:
            return int(v)
        except (TypeError, ValueError):
            return d

    s_start = min(max(lo, _as_int(r2.get("localized_step_start"), lo)), hi)
    s_end = min(max(s_start, _as_int(r2.get("localized_step_end"), hi)), hi)
    loc_summary = str(r2.get("localization_summary") or "").strip()
    if (s_end - s_start + 1) > 12:
        sub = [st for st in stage_slice if s_start <= st.step_idx <= s_end]
        sub_txt = format_steps_with_budget(sub, llm=llm, max_tokens_budget=5000, keep_recent_verbatim=8)
        r2b = llm.chat_json(
            M2_LOCALIZE_SYSTEM,
            common_ctx
            + f"RECURSIVE DRILL-DOWN on macro phase {p_idx}: {json.dumps(target_phase, ensure_ascii=False)}\n\n"
            + f"STEP SLICE {s_start}..{s_end}:\n{sub_txt}\n\n"
            + "Narrow to the core failing interval if a specific transition failed; if the whole slice was a search/loop failure keep the full span. Output ONLY JSON.",
            required_keys=["localized_step_start", "localized_step_end"], max_tokens=450, temperature=0.0, seed=seed + 15,
        )
        ns, ne = _as_int(r2b.get("localized_step_start"), s_start), _as_int(r2b.get("localized_step_end"), s_end)
        if s_start <= ns <= ne <= s_end:
            s_start, s_end = ns, ne
            loc_summary = str(r2b.get("localization_summary") or loc_summary).strip()

    # ---------------- 4.3 逆向归因 ----------------
    p3 = (
        common_ctx
        + f"LOCKED STAGE INVARIANTS (ground truth, derived without the trajectory):\n{invariants_txt}\n\n"
        + rules_txt
        + (f"NOTE FROM 4.1: the stage outline may be flawed ({missing_prereq}); judge against OVERALL TASK, not the outline wording.\n\n" if plan_rev_needed and missing_prereq else "")
        + f"{verdict}\n\n"
        + f"LOCALIZED: macro phase {p_idx} ({target_phase.get('name', '')}), steps {s_start}..{s_end}: {loc_summary}\n\n"
        + f"FACTS FROM EARLIER STAGES (marked verified, but may still hide an unpaginated/incomplete list or wrong target):\n{earlier_txt}\n\n"
        + f"THIS STAGE — ACTION TIMELINE:\n{stage_timeline}\n\n"
        + f"THIS STAGE — DETAILED STEPS:\n{stage_txt}\n\n"
        + f"EARLIER FAILED ATTEMPTS ON THIS STAGE (rule out their dead ends and build on what already succeeded):\n{prior_txt}\n\n"
        + (
            f"MANDATORY UPSTREAM CHECK (k_fail={k_fail} > 0): Explicitly verify whether all frozen earlier stages 0..{k_fail - 1} retrieved complete data (e.g., all paginated pages) and accurate targets. "
            f"If any earlier stage j < {k_fail} is incomplete or wrong, set upstream_stages_complete=false and earliest_defective_stage_idx=j; otherwise set true and null. Output ONLY JSON."
            if k_fail > 0
            else "Follow all steps of your procedure. Set upstream_stages_complete=true and earliest_defective_stage_idx=null. Output ONLY JSON."
        )
    )
    req_r3 = ["upstream_stages_complete", "backward_checklist", "root_cause", "repair_steps"] if k_fail > 0 else ["backward_checklist", "root_cause", "repair_steps"]
    r3 = llm.chat_json(M2_BACKWARD_REGRESS_SYSTEM, p3, required_keys=req_r3,
                       max_tokens=1300, temperature=0.0, seed=seed + 20)

    def _unpack(r: Dict[str, Any]):
        cl = [c for c in (r.get("backward_checklist") or []) if isinstance(c, dict)]
        rc = str(r.get("root_cause") or "").strip()
        rp = [str(x).strip() for x in (r.get("repair_steps") or []) if str(x).strip()]
        gd = r.get("gotcha_draft") if isinstance(r.get("gotcha_draft"), dict) else None
        vd = [str(x).strip() for x in (r.get("verified_discoveries") or []) if str(x).strip()][:4]
        up_ok = bool(r.get("upstream_stages_complete", True))
        e_idx = r.get("earliest_defective_stage_idx")
        if e_idx is None:
            e_idx = r.get("earlier_defective_subtask_idx")
        return cl, rc, rp, gd, vd, up_ok, e_idx

    checklist, root_cause, raw_repair, raw_gotcha, raw_discoveries, upstream_ok, raw_early = _unpack(r3)
    # 结构性自检 1：阶段确实失败了，若检查表里没有任何"违反/未检查"项或没有修复步骤，带着核验结论重查一次
    has_unmet = any(str(c.get("status", "")).upper() in ("VIOLATED", "UNCHECKED") for c in checklist)
    if not has_unmet or not raw_repair:
        r3b = llm.chat_json(
            M2_BACKWARD_REGRESS_SYSTEM,
            p3 + f"\n\nYour previous checklist marked every condition SATISFIED or gave no repair steps, yet the stage failed ({verdict}). "
            "Re-check each invariant against the exact observations and find the condition that is actually unmet. Output ONLY JSON.",
            required_keys=req_r3, max_tokens=1300, temperature=0.0, seed=seed + 23,
        )
        c2, rc2, rp2, gd2, vd2, up2, ei2 = _unpack(r3b)
        if rp2:
            checklist, root_cause, raw_repair = c2 or checklist, rc2 or root_cause, rp2
            raw_gotcha = gd2 or raw_gotcha
            raw_discoveries = vd2 or raw_discoveries
            upstream_ok = up2
            if ei2 is not None:
                raw_early = ei2
    # 结构性自检 2：明确判定上游阶段不完整（upstream_stages_complete=false）却漏填具体阶段号时，追问一次明确回滚目标
    if k_fail > 0 and (not upstream_ok) and not (isinstance(raw_early, int) and not isinstance(raw_early, bool) and 0 <= raw_early < k_fail):
        r3c = llm.chat_json(
            M2_BACKWARD_REGRESS_SYSTEM,
            p3 + f"\n\nYou reported upstream_stages_complete=false (root_cause: {root_cause[:300]}), but omitted an integer earliest_defective_stage_idx in 0..{k_fail - 1}. "
            f"Specify the exact integer earliest_defective_stage_idx in 0..{k_fail - 1} and repair_steps for that stage. Output ONLY JSON.",
            required_keys=["earliest_defective_stage_idx", "repair_steps"], max_tokens=800, temperature=0.0, seed=seed + 26,
        )
        ei3 = r3c.get("earliest_defective_stage_idx")
        if isinstance(ei3, int) and not isinstance(ei3, bool) and 0 <= ei3 < k_fail:
            raw_early = ei3
            rp3 = [str(x).strip() for x in (r3c.get("repair_steps") or []) if str(x).strip()]
            if rp3:
                raw_repair = rp3
    root_cause = root_cause or loc_summary or "Stage postcondition not satisfied."

    if isinstance(raw_early, int) and not isinstance(raw_early, bool) and 0 <= raw_early < k_fail:
        k_fail = raw_early
        z = plan.subtasks[k_fail]

    # ---------------- 4.4 独立接地审校 ----------------
    p4 = (
        f"OFFICIAL ENVIRONMENT SYNTAX:\n{syntax}\n\n"
        f"OVERALL TASK:\n{plan.task_instruction}\n\n"
        f"FAILED STAGE TO REPAIR: [{z.subtask_idx}] {z.name} (final={z.is_final}) | O={z.postcondition_O}\n\n"
        f"LOCKED STAGE INVARIANTS:\n{invariants_txt}\n\n"
        + rules_txt
        + f"INITIAL OBSERVATION:\n{init_obs_ctx}\n\n"
        f"{verdict}\n\n"
        f"FACTS FROM EARLIER STAGES:\n{earlier_txt}\n\n"
        f"THIS STAGE — DETAILED STEPS:\n{stage_txt}\n\n"
        f"EARLIER FAILED ATTEMPTS ON THIS STAGE:\n{prior_txt}\n\n"
        f"PROPOSED DIAGNOSIS:\n  root_cause: {root_cause}\n"
        f"  backward_checklist: {json.dumps(checklist, ensure_ascii=False)}\n"
        f"  repair_steps: {json.dumps(raw_repair, ensure_ascii=False)}\n"
        f"  verified_discoveries: {json.dumps(raw_discoveries, ensure_ascii=False)}\n"
        f"  gotcha_draft: {json.dumps(raw_gotcha, ensure_ascii=False)}\n\n"
        "Audit with your 4 rules and return cleaned_root_cause, cleaned_repair_steps, cleaned_discoveries, and cleaned_gotcha_draft. Output ONLY JSON."
    )
    r4 = llm.chat_json(M2_GROUNDING_AUDIT_SYSTEM, p4, required_keys=["approved", "cleaned_repair_steps"],
                       max_tokens=1050, temperature=0.0, seed=seed + 30)
    audit_ok = bool(r4.get("approved", True))
    audit_notes = str(r4.get("audit_notes") or "").strip()
    cleaned_rc = str(r4.get("cleaned_root_cause") or "").strip()
    cleaned_steps = [str(x).strip() for x in (r4.get("cleaned_repair_steps") or []) if str(x).strip()]
    if cleaned_steps:
        raw_repair = cleaned_steps
        if cleaned_rc:
            root_cause = cleaned_rc

    if "cleaned_discoveries" in r4 and isinstance(r4.get("cleaned_discoveries"), list):
        audited_discoveries = [str(x).strip() for x in (r4.get("cleaned_discoveries") or []) if str(x).strip()][:4]
    else:
        audited_discoveries = raw_discoveries if audit_ok else []

    if "cleaned_gotcha_draft" in r4:
        audited_gotcha = r4.get("cleaned_gotcha_draft") if isinstance(r4.get("cleaned_gotcha_draft"), dict) else None
    else:
        audited_gotcha = raw_gotcha if audit_ok else None

    gotcha_obj: Optional[SkillGotcha] = None
    if audited_gotcha and str(audited_gotcha.get("rule") or "").strip():
        gotcha_obj = SkillGotcha(
            trigger=str(audited_gotcha.get("trigger") or f"during {z.name}").strip(),
            why_it_fails=str(audited_gotcha.get("why_it_fails") or root_cause[:160]).strip(),
            rule=str(audited_gotcha.get("rule") or "").strip(),
        )

    diff = llm.usage.diff_since(usage_before)
    return Method2Diagnosis(
        failed_subtask_idx=k_fail,
        macro_phases=macro_phases,
        macro_plan_sufficient=macro_sufficient,
        plan_revision_needed=plan_rev_needed,
        missing_prerequisite_desc=missing_prereq,
        first_unachieved_phase_idx=p_idx,
        localized_step_range=(s_start, s_end),
        backward_checklist=checklist,
        root_cause=root_cause,
        repair_steps=raw_repair[:5],
        gotcha_draft=gotcha_obj,
        verified_discoveries=audited_discoveries,
        audit_passed=audit_ok,
        audit_notes=audit_notes,
        m2_llm_calls=diff["calls"],
    )
