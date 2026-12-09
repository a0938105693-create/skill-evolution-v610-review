"""Agent 5: NSI 式强类型控制流技能作者 + 静态信息流校验 + 独立证伪质检审校 + 零提示回放认证与 Diff 精炼。"""
from __future__ import annotations

import copy
import json
import re
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.core.llm import LLMClient, format_steps_with_budget
from v200_clean.core.prompts import (
    DISTILL_PROCEDURE_SYSTEM,
    REFINE_PROCEDURE_DIFF_SYSTEM,
    SKILL_REVIEWER_SYSTEM,
)
from v200_clean.core.schemas import (
    EpisodeTrace,
    Method2Diagnosis,
    ProcedureStep,
    SkillGotcha,
    SkillNode,
    SubtaskSpec,
    TaskPlan,
    VariableSpec,
    WorkflowNode,
    check_granularity_alignment,
    is_placeholder_slot_value,
    validate_skill_infoflow,
)
from v200_clean.envs.base import BaseEnvAdapter


def _slug(s: str, default: str = "skill") -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", str(s or "").strip().lower()).strip("-")
    return clean[:52] or default


def _parse_workflow(raw_list: List[Any]) -> List[WorkflowNode]:
    """解析 NSI 式控制流节点列表；兼容偶发退化的扁平步骤列表。"""
    valid_kinds = {"check", "loop", "action", "branch", "end_success", "end_failure"}
    out: List[WorkflowNode] = []
    for idx, item in enumerate(raw_list or [], 1):
        if isinstance(item, dict):
            spec = str(item.get("spec") or item.get("action") or item.get("step") or "").strip()
            if not spec:
                continue
            nid = str(item.get("id") or f"S{len(out) + 1}").strip()
            kind = str(item.get("kind") or "action").strip().lower()
            if kind not in valid_kinds:
                kind = "action"
            reads = [str(x).strip() for x in (item.get("reads") or []) if str(x).strip()]
            writes = [str(x).strip() for x in (item.get("writes") or []) if str(x).strip()]
            nxt = item.get("next")
            out.append(WorkflowNode(id=nid, kind=kind, spec=spec, reads=reads, writes=writes, next=nxt))
        elif isinstance(item, str) and item.strip():
            out.append(WorkflowNode(id=f"S{len(out) + 1}", kind="action", spec=item.strip()))
    # 若缺少显式顺序 next 链接，自动顺序补齐非终结节点链接
    for i, nd in enumerate(out):
        if nd.next is None and nd.kind not in ("end_success", "end_failure") and i + 1 < len(out):
            nd.next = out[i + 1].id
    return out


def _workflow_to_flat_procedure(nodes: List[WorkflowNode]) -> List[ProcedureStep]:
    """同步派生扁平步骤视图以兼容统计与旧工具。"""
    steps: List[ProcedureStep] = []
    for nd in nodes:
        if nd.kind in ("end_success", "end_failure"):
            continue
        steps.append(
            ProcedureStep(
                step_no=len(steps) + 1,
                action=f"[{nd.kind.upper()}] {nd.spec}",
                when="always",
                check_after=", ".join(nd.writes) if nd.writes else "",
            )
        )
    return steps


def _parse_procedure(raw_list: List[Any]) -> List[ProcedureStep]:
    out: List[ProcedureStep] = []
    for item in raw_list or []:
        if isinstance(item, dict):
            act = str(item.get("action") or item.get("spec") or item.get("step") or "").strip()
            if not act:
                continue
            out.append(
                ProcedureStep(
                    step_no=len(out) + 1,
                    action=act,
                    when=str(item.get("when") or "always").strip(),
                    check_after=str(item.get("check_after") or item.get("done_when") or "").strip(),
                )
            )
        elif isinstance(item, str) and item.strip():
            out.append(ProcedureStep(step_no=len(out) + 1, action=item.strip(), when="always", check_after=""))
    return out


def _parse_gotchas(raw_list: List[Any]) -> List[SkillGotcha]:
    out: List[SkillGotcha] = []
    for item in raw_list or []:
        if isinstance(item, dict) and str(item.get("rule") or "").strip():
            out.append(
                SkillGotcha(
                    trigger=str(item.get("trigger") or "during execution").strip(),
                    why_it_fails=str(item.get("why_it_fails") or item.get("error") or "").strip(),
                    rule=str(item.get("rule") or "").strip(),
                    node_id=str(item.get("node_id") or "").strip(),
                )
            )
    return out


def _skill_view(skill: SkillNode) -> Dict[str, Any]:
    d = skill.to_dict()
    d.pop("evidence_slice", None)
    d.pop("replay_context", None)
    d.pop("procedure", None)
    return d


def review_skill_quality(
    skill: SkillNode,
    llm: LLMClient,
    seed: int = 42,
    env_syntax: str = "",
    task_instruction: str = "",
    is_final: Optional[bool] = None,
) -> Tuple[bool, List[str]]:
    """入库前质检：确定性信息流 + 确定性粒度对齐 + 审校智能体（只按 4 类阻断缺陷拒收）。"""
    infoflow = validate_skill_infoflow(skill)
    align = check_granularity_alignment(skill)
    stage_hdr = f"STAGE IS FINAL: {is_final}\n" if is_final is not None else ""
    task_hdr = f"OVERALL TASK CONTEXT:\n{task_instruction}\n\n" if task_instruction else ""
    res = llm.chat_json(
        SKILL_REVIEWER_SYSTEM,
        (
            (f"OFFICIAL ENVIRONMENT SYNTAX:\n{env_syntax}\n\n" if env_syntax else "")
            + task_hdr
            + stage_hdr
            + f"SKILL TO REVIEW (level=L{skill.level}):\n{json.dumps(_skill_view(skill), ensure_ascii=False, indent=2)}\n\n"
            + "Report only blocking defects of the 4 listed categories. Output ONLY JSON."
        ),
        required_keys=["blocking_issues", "approved"],
        max_tokens=800,
        temperature=0.0,
        seed=seed,
    )
    blocking = []
    if not bool(res.get("approved", False)):
        for b in res.get("blocking_issues") or []:
            if isinstance(b, dict) and str(b.get("detail") or "").strip():
                blocking.append(f"[{b.get('category', 'issue')}@{b.get('node_id', '')}] {str(b.get('detail')).strip()}")
            elif isinstance(b, str) and b.strip():
                blocking.append(b.strip())
    issues = list(infoflow.get("errors") or []) + align + blocking
    return (len(issues) == 0), issues


def _auto_parameterize_slots(skill: SkillNode) -> None:
    """将技能作者偶发残留的具体槽位字面量确定性参数化为 $var.<slot>（不改动审校门禁本身）。"""
    if not skill.workflow:
        return
    pairs: List[Tuple[str, str]] = []
    for sk, vs in skill.granularity.variables.items():
        if vs.level != "concrete":
            continue
        val = str(vs.value or "").strip()
        if len(val) >= 3 and not is_placeholder_slot_value(val):
            pairs.append((val, f"$var.{sk}"))
    pairs.sort(key=lambda x: -len(x[0]))
    for ov, ph in pairs:
        pat = re.compile(rf"(?<![a-zA-Z0-9_.$]){re.escape(ov)}(?![a-zA-Z0-9_])", re.I)
        for nd in skill.workflow:
            nd.spec = pat.sub(lambda _, p=ph: p, nd.spec)
    # 若某个多词具体槽位（带末尾类别名词的多词短语）仍未被引用，尝试将其去掉末尾词的修饰前缀（长度>=4）参数化
    full_body = "\n".join(nd.spec for nd in skill.workflow)
    for sk, vs in skill.granularity.variables.items():
        if vs.level != "concrete" or f"$var.{sk}" in full_body:
            continue
        val = str(vs.value or "").strip()
        parts = val.split()
        if len(parts) >= 2 and not is_placeholder_slot_value(val):
            mod_phrase = " ".join(parts[:-1]).strip()
            if len(mod_phrase) >= 4:
                pat_m = re.compile(rf"(?<![a-zA-Z0-9_.$]){re.escape(mod_phrase)}(?![a-zA-Z0-9_])", re.I)
                for nd in skill.workflow:
                    nd.spec = pat_m.sub(f"$var.{sk}", nd.spec)
                full_body = "\n".join(nd.spec for nd in skill.workflow)
    # 若工作流误对节点内部局部工作变量（出现在 reads/writes 中但不属于输入槽位）加了 $var. 前缀，还原为普通局部变量名
    slot_names = set(skill.granularity.variables.keys())
    runtime_vars = {
        v.strip().replace("$var.", "")
        for nd in skill.workflow
        for v in (list(nd.reads or []) + list(nd.writes or []))
        if str(v or "").strip()
    } - slot_names
    for rv in sorted(runtime_vars, key=lambda s: -len(s)):
        pat_rv = re.compile(rf"\$var\.{re.escape(rv)}(?![a-zA-Z0-9_])")
        for nd in skill.workflow:
            nd.spec = pat_rv.sub(rv, nd.spec)
    skill.procedure = _workflow_to_flat_procedure(skill.workflow)


def _repair_skill(
    skill: SkillNode,
    issues: List[str],
    env_syntax: str,
    context_txt: str,
    llm: LLMClient,
    seed: int,
) -> None:
    """把质检问题清单交回技能作者智能体修一次（只改 workflow / gotchas，严格对齐已声明的 granularity.variables）。"""
    slot_keys = sorted(skill.granularity.variables.keys())
    res = llm.chat_json(
        DISTILL_PROCEDURE_SYSTEM,
        (
            f"OFFICIAL ENVIRONMENT SYNTAX:\n{env_syntax}\n\n"
            f"CURRENT SKILL DRAFT:\n{json.dumps(_skill_view(skill), ensure_ascii=False, indent=2)}\n\n"
            f"{context_txt}"
            f"ISSUES FOUND BY THE ADMISSION CHECKS (fix every one; EVERY declared slot in {slot_keys} MUST appear at least once as $var.<slot> in a workflow node `spec`, and do NOT write $var.<x> for anything outside {slot_keys} unless declared in node `writes`):\n- "
            + "\n- ".join(issues)
            + "\n\nReturn the corrected skill in the same JSON format. Output ONLY JSON."
        ),
        required_keys=["workflow"],
        max_tokens=1400,
        temperature=0.0,
        seed=seed,
    )
    wf = _parse_workflow(res.get("workflow") or [])
    if wf:
        skill.workflow = wf
        skill.procedure = _workflow_to_flat_procedure(wf)
        _auto_parameterize_slots(skill)
    gs = _parse_gotchas(res.get("gotchas") or [])
    if gs:
        skill.gotchas = gs


def finalize_skill_quality(
    skill: SkillNode,
    llm: LLMClient,
    env_syntax: str,
    context_txt: str,
    seed: int,
    task_instruction: str = "",
    is_final: Optional[bool] = None,
) -> List[str]:
    """质检 → 有问题则最多修复 2 轮 → 再质检；结果写入 skill.quality_issues（为空才允许进入回放）。"""
    ok, issues = review_skill_quality(skill, llm, seed=seed, env_syntax=env_syntax, task_instruction=task_instruction, is_final=is_final)
    for r_i in range(2):
        if ok:
            break
        _repair_skill(skill, issues, env_syntax, context_txt, llm, seed=seed + 1 + 2 * r_i)
        ok, issues = review_skill_quality(skill, llm, seed=seed + 2 + 2 * r_i, env_syntax=env_syntax, task_instruction=task_instruction, is_final=is_final)
    skill.quality_issues = [] if ok else issues
    return skill.quality_issues


def distill_subtask_skill(
    env_syntax: str,
    subtask: SubtaskSpec,
    winning_trace: EpisodeTrace,
    llm: LLMClient,
    m2_diag: Optional[Method2Diagnosis] = None,
    seed: int = 42,
    previous_skill: Optional[SkillNode] = None,
    library: Optional[SkillLibrary] = None,
    accumulated_rules: Optional[List[SkillGotcha]] = None,
) -> SkillNode:
    """从成功轨迹切片提炼 NSI 式强类型控制流 L0 技能节点（融合方法二因果修复与节点锚定避坑规则）。
    previous_skill：库里同粒度的旧版本（本题需要方法二修复才通过时传入，产出替换它的新版本）。"""
    sub_steps = [s for s in winning_trace.steps_for_subtask(subtask.subtask_idx) if not s.prefix_replayed]
    if not sub_steps:
        sub_steps = [s for s in winning_trace.steps if not s.prefix_replayed] or list(winning_trace.steps)
    slice_txt = format_steps_with_budget(sub_steps, llm=llm, max_tokens_budget=9000, keep_recent_verbatim=10)
    slot_keys = sorted(subtask.granularity.variables.keys())

    m2_block = ""
    if m2_diag is not None and m2_diag.failed_subtask_idx == subtask.subtask_idx:
        m2_block = (
            "\nCONTRASTIVE METHOD-2 CAUSAL FIX (MUST integrate into workflow checks/branches & node-anchored gotchas!):\n"
            f"  Root Cause Fixed: {m2_diag.root_cause}\n"
            f"  Repair Steps That Worked: {json.dumps(m2_diag.repair_steps, ensure_ascii=False)}\n"
            f"  Gotcha Draft: {json.dumps(m2_diag.gotcha_draft.to_dict() if m2_diag.gotcha_draft else None, ensure_ascii=False)}\n"
        )
    if accumulated_rules:
        m2_block += (
            "\nGENERALIZABLE ENVIRONMENT RULES DISCOVERED WHILE MASTERING THIS TASK (keep only generalizable rules relevant to this stage; NEVER hardcode task-specific IDs/locations):\n"
            + "\n".join(f"  - When {g.trigger}: {g.rule} (Why: {g.why_it_fails[:120]})" for g in accumulated_rules[-4:])
            + "\n"
        )

    user_p = (
        f"OFFICIAL ENVIRONMENT SYNTAX:\n{env_syntax}\n\n"
        f"OVERALL TASK CONTEXT:\n{winning_trace.task_instruction}\n\n"
        f"SUBTASK SPECIFICATION (Typed Granularity & I/O/J):\n{json.dumps(subtask.to_dict(), ensure_ascii=False, indent=2)}\n"
        f"{m2_block}\n"
        + (f"PREVIOUS VERSION OF THIS SKILL (it was not sufficient in this task; produce an improved version that keeps what still holds):\n{json.dumps(_skill_view(previous_skill), ensure_ascii=False, indent=2)}\n\n" if previous_skill is not None else "")
        + f"WINNING TRAJECTORY SLICE FOR THIS SUBTASK:\n{slice_txt}\n\n"
        f"Distill a clean, noise-pruned, NSI-style typed control-flow workflow (`check`/`loop`/`action`/`branch`/`end_success`) "
        f"strictly scoped to precondition_I -> postcondition_O. Reference EVERY input slot in {slot_keys} as `$var.<slot>` (never hardcode their concrete values), "
        "and declare any local runtime variables you produce in node `writes`. Output ONLY JSON."
    )
    res = llm.chat_json(
        DISTILL_PROCEDURE_SYSTEM,
        user_p,
        required_keys=["name", "workflow"],
        max_tokens=1500,
        temperature=0.0,
        seed=seed,
    )
    wf = _parse_workflow(res.get("workflow") or res.get("procedure") or [])
    proc = _workflow_to_flat_procedure(wf) if wf else _parse_procedure(res.get("procedure") or [])
    gotchas = _parse_gotchas(res.get("gotchas") or [])
    if m2_diag is not None and m2_diag.gotcha_draft is not None:
        if not any(m2_diag.gotcha_draft.rule.lower()[:30] in g.rule.lower() for g in gotchas):
            gotchas.append(copy.deepcopy(m2_diag.gotcha_draft))

    raw_out = res.get("outputs") if isinstance(res.get("outputs"), dict) else subtask.outputs
    out_map = {str(k).strip(): str(v).strip() for k, v in (raw_out or {}).items() if str(k).strip()}

    sk_name = _slug(res.get("name") or subtask.name, f"skill-{subtask.subtask_idx}")
    desc = str(res.get("description") or f"Executes {subtask.goal}.").strip()
    sk = SkillNode(
        skill_id=f"L0_{sk_name}_{uuid.uuid4().hex[:6]}",
        name=sk_name,
        description=desc,
        level=0,
        granularity=copy.deepcopy(subtask.granularity),
        outputs=out_map,
        precondition_I=subtask.precondition_I,
        postcondition_O=subtask.postcondition_O,
        verification_criteria_J=subtask.verification_criteria_J,
        workflow=wf,
        procedure=proc,
        gotchas=gotchas,
        verified_task_ids=[winning_trace.task_id],
        replay_verified=False,
        source_task_id=winning_trace.task_id,
        source_stage_idx=subtask.subtask_idx,
        evidence_slice=format_steps_with_budget(sub_steps, llm=None, max_tokens_budget=2500, keep_recent_verbatim=8),
    )
    _auto_parameterize_slots(sk)
    if previous_skill is not None:
        for g in previous_skill.gotchas:
            if not any(g.rule.lower()[:30] in x.rule.lower() for x in sk.gotchas):
                sk.gotchas.append(copy.deepcopy(g))
    if accumulated_rules:
        for g in accumulated_rules[-4:]:
            if len(sk.gotchas) >= 4:
                break
            if not any(g.rule.lower()[:30] in x.rule.lower() for x in sk.gotchas):
                sk.gotchas.append(copy.deepcopy(g))
    finalize_skill_quality(
        sk, llm, env_syntax,
        f"OVERALL TASK CONTEXT:\n{winning_trace.task_instruction}\n\nSUBTASK SPECIFICATION:\n{json.dumps(subtask.to_dict(), ensure_ascii=False)}\n\nWINNING SLICE:\n{slice_txt[:6000]}\n\n",
        seed=seed + 5,
        task_instruction=winning_trace.task_instruction,
        is_final=subtask.is_final,
    )
    return sk


def verify_and_admit_skill_by_replay(
    env_factory: Callable[[], BaseEnvAdapter],
    plan: TaskPlan,
    subtask: SubtaskSpec,
    candidate_skill: SkillNode,
    winning_trace: EpisodeTrace,
    library: SkillLibrary,
    llm: LLMClient,
    prefix_actions: Optional[Dict[int, List[str]]] = None,
    prefix_evidence: Optional[Dict[int, str]] = None,
    allow_diff_refine: bool = True,
    seed: int = 42,
    env_syntax: str = "",
) -> Tuple[bool, SkillNode, EpisodeTrace]:
    """单阶段零提示回放门禁：重置环境 → 确定性重放该阶段之前已核验的前缀（只恢复状态）→
    只加载候选技能、无方法二提示地执行该阶段 → 非末阶段由核验器确认后置条件，末阶段以环境通关为准。"""
    k = subtask.subtask_idx
    pref = {j: a for j, a in (prefix_actions or {}).items() if j < k}
    pref_ev = {j: e for j, e in (prefix_evidence or {}).items() if j < k}

    def _run_zero_hint_replay(sk: SkillNode, run_seed: int) -> Tuple[bool, EpisodeTrace]:
        env = env_factory()
        try:
            rep_trace = execute_plan_step_by_step(
                env=env,
                plan=plan,
                llm=llm,
                library=library,
                override_skills_by_subtask={k: sk},
                repair_diag=None,
                prefix_actions=pref,
                prefix_evidence=pref_ev,
                start_stage_idx=k,
                stop_after_subtask_idx=None if subtask.is_final else k,
                is_replay_verification=True,
                temperature=0.0,
                seed=run_seed,
            )
        finally:
            env.close()
        if rep_trace.meta.get("prefix_broken"):
            return False, rep_trace
        if subtask.is_final:
            return bool(rep_trace.won), rep_trace
        sp = next((x for x in rep_trace.subtask_spans if x.subtask_idx == k), None)
        return bool(sp is not None and sp.achieved and not rep_trace.terminated_without_win), rep_trace

    if candidate_skill.quality_issues:
        return False, candidate_skill, EpisodeTrace(task_id=plan.task_id, env_domain=plan.env_domain,
                                                    task_instruction=plan.task_instruction, initial_obs="",
                                                    meta={"skipped": "quality_issues"})
    def _stamp_replay_ctx(sk: SkillNode) -> None:
        sk.replay_context = {
            "plan": plan.to_dict(),
            "subtask_idx": k,
            "prefix_actions": {str(j): list(a) for j, a in pref.items()},
            "prefix_evidence": {str(j): str(e) for j, e in pref_ev.items()},
        }

    ok, rep_trace = _run_zero_hint_replay(candidate_skill, seed)
    if ok:
        candidate_skill.replay_verified = True
        _stamp_replay_ctx(candidate_skill)
        return True, candidate_skill, rep_trace

    if not allow_diff_refine:
        return False, candidate_skill, rep_trace

    win_slice = [x for x in winning_trace.steps_for_subtask(k) if not x.prefix_replayed] or winning_trace.steps
    fail_slice = [x for x in rep_trace.steps_for_subtask(k) if not x.prefix_replayed] or rep_trace.steps
    win_txt = format_steps_with_budget(win_slice, llm=llm, max_tokens_budget=5500, keep_recent_verbatim=8)
    fail_txt = format_steps_with_budget(fail_slice, llm=llm, max_tokens_budget=5500, keep_recent_verbatim=8)

    diff_user = (
        f"SUBTASK SPECIFICATION:\n{json.dumps(subtask.to_dict(), ensure_ascii=False)}\n\n"
        f"CURRENT DISTILLED SKILL THAT FAILED ZERO-HINT REPLAY:\n{json.dumps(_skill_view(candidate_skill), ensure_ascii=False, indent=2)}\n\n"
        f"ORIGINAL WINNING TRAJECTORY SLICE:\n{win_txt}\n\n"
        f"FAILED ZERO-HINT REPLAY TRAJECTORY SLICE:\n{fail_txt}\n\n"
        "Compare the two traces, pinpoint the exact missing check/loop/branch/action or gotcha, and output the repaired `workflow` and `gotchas` in JSON."
    )
    ref = llm.chat_json(
        REFINE_PROCEDURE_DIFF_SYSTEM,
        diff_user,
        required_keys=["workflow"],
        max_tokens=1400,
        temperature=0.0,
        seed=seed + 10,
    )
    new_wf = _parse_workflow(ref.get("workflow") or ref.get("procedure") or [])
    new_gotchas = _parse_gotchas(ref.get("gotchas") or [])
    if new_wf:
        candidate_skill.workflow = new_wf
        candidate_skill.procedure = _workflow_to_flat_procedure(new_wf)
        _auto_parameterize_slots(candidate_skill)
    if new_gotchas:
        for ng in new_gotchas:
            if not any(ng.rule.lower()[:30] in g.rule.lower() for g in candidate_skill.gotchas):
                candidate_skill.gotchas.append(ng)
    if finalize_skill_quality(
        candidate_skill, llm, env_syntax, f"WINNING SLICE:\n{win_txt[:5000]}\n\n",
        seed=seed + 15, task_instruction=winning_trace.task_instruction, is_final=subtask.is_final,
    ):
        return False, candidate_skill, rep_trace
    ok2, rep_trace2 = _run_zero_hint_replay(candidate_skill, seed + 11)
    candidate_skill.replay_verified = bool(ok2)
    if ok2:
        _stamp_replay_ctx(candidate_skill)
    return bool(ok2), candidate_skill, rep_trace2
