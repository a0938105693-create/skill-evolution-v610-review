"""主流程：层级规划 → Attempt 1 整题执行（pass@1）→ 逐子任务攻克 → 阶段级技能入库 → 向上抽象。

严格按你的流程：
1. Agent 1+2 层级规划与串链核验（规划器读技能库操作词表，同一操作复用已有意图名与槽位）；
2. Attempt 1：带当前技能库、零提示、整题按任务流图执行一次 —— 这就是训练期的 pass@1；
3. 未通关时，从第一个未核验阶段 k 开始逐阶段攻克：
   - 每次只重跑阶段 k：重置环境 → 确定性重放已核验前缀动作恢复状态 → 执行阶段 k；
   - 阶段 k 失败 → 方法二只对阶段 k 归因（带核验器缺口）→ 带修复计划重跑阶段 k；每个阶段独立预算；
   - 阶段 k 核验通过 → 当场蒸馏该阶段技能 → 单阶段零提示回放通过即入库（阶段级累积，不等整题通关）→ 推进到 k+1；
   - 方法二判定更早阶段 j 有缺陷 → 回退到 j，撤回本题从 j 起入库的技能；
4. 末阶段以环境真实通关为准；通关后补齐未入库阶段的技能；
5. 新入库的 L0 触发向上抽象：库内同意图的已验证 L0 直接作为范围内实例，不足再去训练池探索。
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from v200_clean.agents.abstractor import explore_and_abstract_skill_l0_to_l1
from v200_clean.agents.distiller import distill_subtask_skill, verify_and_admit_skill_by_replay
from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.agents.method2 import run_method2_diagnosis
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.core.llm import LLMClient
from v200_clean.core.schemas import EpisodeTrace, Method2Diagnosis, SkillGotcha, SkillNode, TaskPlan, compare_granularity
from v200_clean.envs.base import BaseEnvAdapter


def _stage_actions(trace: EpisodeTrace, k: int, env: BaseEnvAdapter) -> List[str]:
    sts = [s for s in trace.steps if s.subtask_idx == k and not s.prefix_replayed]
    return env.compact_replay_actions([s.action for s in sts], [s.observation for s in sts])


def _stage_success(trace: EpisodeTrace, k: int, is_final: bool) -> Tuple[bool, str, str]:
    if trace.meta.get("prefix_broken"):
        return False, "", "Prefix replay did not reproduce the verified state."
    sp = next((x for x in trace.subtask_spans if x.subtask_idx == k), None)
    if is_final:
        ok_f = bool(trace.won) and sp is not None and sp.achieved
        return ok_f, (trace.steps[-1].observation[:300] if ok_f and trace.steps else ""), (
            "" if ok_f else (f"Environment did not register success (score={trace.score})." if not trace.won
                             else "Final stage was not reached in order (an earlier stage lacks evidence).")
        )
    if sp is None:
        return False, "", "Stage was not reached."
    ok = sp.achieved and not trace.terminated_without_win
    return ok, sp.evidence if ok else "", "" if ok else (sp.gap or "Stage postcondition not verified.")


def run_ours_on_task(
    task_id: str,
    env_factory: Callable[[], BaseEnvAdapter],
    env_factory_by_id: Callable[[str], BaseEnvAdapter],
    library: SkillLibrary,
    llm: LLMClient,
    train_pool_catalog: List[Dict[str, str]],
    abstracted_intents: Set[str],
    max_attempts: int = 4,
    per_stage_m2_budget: int = 6,
    post_solve_m2_budget: int = 1,
    max_total_attempts: int = 28,
    max_plan_revisions: int = 2,
    enable_abstraction: bool = True,
    max_probe_tasks: int = 2,
    trace_dump_dir: Optional[Path] = None,
    seed: int = 42,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    usage_start = llm.usage.snapshot()

    # ---------------- 1. 层级规划 ----------------
    env0 = env_factory()
    try:
        init_obs, _ = env0.reset()
        env_syntax = env0.syntax_guide()
        plan = build_and_verify_task_plan(env0, init_obs, llm, max_revisions=2, library=library, seed=seed)
    finally:
        env0.close()
    M = len(plan.subtasks)

    traces: List[EpisodeTrace] = []
    m2_diags: List[Dict[str, Any]] = []
    stage_log: List[Dict[str, Any]] = []
    admitted_l0: List[Dict[str, Any]] = []
    replay_failures: List[Dict[str, Any]] = []
    reused_skills: Dict[int, str] = {}
    new_l0: List[Tuple[SkillNode, int]] = []

    prefix_actions: Dict[int, List[str]] = {}
    prefix_evidence: Dict[int, str] = {}
    success_trace: Dict[int, EpisodeTrace] = {}
    diag_by_stage: Dict[int, Method2Diagnosis] = {}
    stage_m2_used: Dict[int, int] = {}
    stage_best_score: Dict[int, float] = {}
    stage_bonus_budget: Dict[int, int] = {}      # 分数严格爬坡时的自适应耐心续命额度（每阶段最多 +3）
    failed_by_stage: Dict[int, List[EpisodeTrace]] = {}
    admitted_stage: Set[int] = set()
    verified_task_rules: List[SkillGotcha] = []  # AutoManual 式持久化任务因果规则记忆（跨重试、跨阶段、跨 Replan 永不清空！）
    verified_discoveries: List[str] = []         # 经审校的本题观测事实/工作语法/位置账本（跨重试、跨 Replan 保留，严禁写入通用技能！）
    tried_hypotheses: List[Dict[str, Any]] = []  # 已证伪修复假设账本（跨重试与 Replan 保留，杜绝在失败选项间来回震荡！）
    plan_revisions = 0
    effective_total_cap = max_total_attempts

    def _record_verified_rule(dg: Method2Diagnosis) -> None:
        cand_g: Optional[SkillGotcha] = None
        if dg.gotcha_draft is not None and str(dg.gotcha_draft.rule or "").strip():
            cand_g = dg.gotcha_draft
        elif dg.audit_passed and dg.repair_steps:
            cand_g = SkillGotcha(
                trigger=dg.root_cause[:140] or "retrying stage",
                why_it_fails=dg.root_cause[:180],
                rule="; ".join(dg.repair_steps[:2])[:260],
            )
        if cand_g is not None:
            sig = cand_g.rule.strip().lower()[:40]
            if sig and not any(sig in x.rule.strip().lower() or x.rule.strip().lower()[:40] in cand_g.rule.strip().lower() for x in verified_task_rules):
                verified_task_rules.append(cand_g)
                if len(verified_task_rules) > 10:
                    verified_task_rules.pop(0)
        for d in (dg.verified_discoveries or []):
            ds = str(d or "").strip()
            if not ds:
                continue
            dsig = ds.lower()[:45]
            if not any(dsig in x.lower() or x.lower()[:45] in ds.lower() for x in verified_discoveries):
                verified_discoveries.append(ds[:220])
                if len(verified_discoveries) > 12:
                    verified_discoveries.pop(0)

    def _rules_summary_for_replan() -> str:
        parts: List[str] = []
        if verified_discoveries:
            parts.append(
                "Verified task observations/syntax/locations already discovered (MUST reuse directly): "
                + " | ".join(d[:140] for d in verified_discoveries[-6:])
            )
        if verified_task_rules:
            parts.append(
                "Verified environment rules already discovered on this task (MUST preserve & design stages around them): "
                + " | ".join(f"[{g.trigger[:60]} -> {g.rule[:140]}]" for g in verified_task_rules[-5:])
            )
        return " ".join(parts)

    def _env_for_compact() -> BaseEnvAdapter:
        return env_factory()

    compact_env = _env_for_compact()  # 仅用于调用环境适配器的纯函数（不 reset、不 step）

    superseded: List[Dict[str, str]] = []

    def _admit_stage(k: int, src: EpisodeTrace) -> None:
        """阶段级入库：库内已有覆盖技能且未经方法二修复 → 记为复用；
        库内已有同粒度 L0 但本题靠方法二修复才通过 → 生成新版本并替换旧版本（不重复入库）；
        否则蒸馏新技能。新技能须通过对齐门禁 + 审校 + 单阶段零提示回放才入库。"""
        if k in admitted_stage:
            return
        st = plan.subtasks[k]
        bound = (src.meta.get("bound_skills") or {}).get(str(k))
        if bound and k not in diag_by_stage and bound in library.skills:
            reused_skills[k] = bound
            admitted_stage.add(k)
            return
        if not any(s_.subtask_idx == k and not s_.prefix_replayed for s_ in src.steps):
            # 该阶段的后置条件在它开始前就已成立（零步完成）：没有可提炼的过程
            admitted_stage.add(k)
            return
        prev = next(
            (sk for sk in library.skills.values()
             if sk.level == 0 and sk.replay_verified and compare_granularity(sk.granularity, st.granularity)["relation"] == "EQUAL"),
            None,
        )
        cand = distill_subtask_skill(env_syntax=env_syntax, subtask=st, winning_trace=src, llm=llm,
                                     m2_diag=diag_by_stage.get(k), seed=seed + 700 + k, previous_skill=prev, library=library,
                                     accumulated_rules=verified_task_rules if (k in diag_by_stage) else None)
        ok, final_sk, rep_tr = verify_and_admit_skill_by_replay(
            env_factory=env_factory, plan=plan, subtask=st, candidate_skill=cand, winning_trace=src,
            library=library, llm=llm, prefix_actions=prefix_actions, prefix_evidence=prefix_evidence,
            allow_diff_refine=True, seed=seed + 800 + k, env_syntax=env_syntax,
        )
        admitted_stage.add(k)
        if ok:
            if prev is not None and prev.skill_id in library.skills:
                library.skills.pop(prev.skill_id, None)
                for other in library.skills.values():
                    other.parent_or_children_ids = [final_sk.skill_id if x == prev.skill_id else x for x in other.parent_or_children_ids]
                final_sk.verified_task_ids = list(dict.fromkeys(prev.verified_task_ids + final_sk.verified_task_ids))
                superseded.append({"old": prev.skill_id, "new": final_sk.skill_id})
            library.add(final_sk)
            admitted_l0.append({
                "skill_id": final_sk.skill_id, "subtask_idx": k, "name": final_sk.name,
                "granularity": final_sk.granularity.compact_str(), "workflow_nodes": len(final_sk.workflow),
                "replay_steps": rep_tr.total_steps, "supersedes": prev.skill_id if prev is not None else None,
            })
            new_l0.append((final_sk, k))
            if not st.is_final:
                rep_acts = _stage_actions(rep_tr, k, compact_env)
                if rep_acts and len(rep_acts) < len(prefix_actions.get(k, [])):
                    prefix_actions[k] = rep_acts
        else:
            replay_failures.append({"subtask_idx": k, "name": cand.name, "replay_steps": rep_tr.total_steps,
                                    "replay_score": rep_tr.score, "quality_issues": cand.quality_issues[:6]})

    # ---------------- 2. Attempt 1：整题按流程执行（训练期 pass@1） ----------------
    env1 = env_factory()
    try:
        tr1 = execute_plan_step_by_step(env=env1, plan=plan, llm=llm, library=library,
                                        is_replay_verification=True, temperature=0.0, seed=seed)
    finally:
        env1.close()
    traces.append(tr1)
    pass_at_1 = bool(tr1.won)
    bound_attempt1 = dict(tr1.meta.get("bound_skills") or {})
    solved = bool(tr1.won)                 # 任务是否已被环境判定通关（训练成绩）
    solved_at_exec: Optional[int] = 1 if solved else None

    def _absorb_verified(tr: EpisodeTrace, k_from: int) -> int:
        """从阶段 k_from 起收集该轨迹中连续有观测证据的阶段，记为已核验前缀并当场入库；返回第一个未核验阶段。"""
        kk = k_from
        while kk < M:
            ok_, ev_, _ = _stage_success(tr, kk, plan.subtasks[kk].is_final)
            if not ok_:
                break
            success_trace[kk] = tr
            prefix_evidence[kk] = ev_
            if not plan.subtasks[kk].is_final:
                prefix_actions[kk] = _stage_actions(tr, kk, compact_env)
            _admit_stage(kk, tr)
            kk += 1
        return kk

    k = _absorb_verified(tr1, 0)
    stage_log.append({"exec": 1, "type": "full_flow", "won": tr1.won, "score": tr1.score, "steps": tr1.total_steps,
                      "verified_stages": list(range(k)), "bound": bound_attempt1})
    if k < M:
        _, _, last_gap = _stage_success(tr1, k, plan.subtasks[k].is_final)
        last_fail = tr1
        failed_by_stage.setdefault(k, []).append(tr1)

    # ---------------- 3. 逐子任务攻克 ----------------
    # 未通关：逐阶段攻克直到环境通关；已通关但某阶段拿不出观测证据（执行者凭先验跳过）：
    # 继续用该阶段自身的方法二预算把它真正做出来（不再重规划），做不出就如实不入库。
    stage_attempts = 0
    need_diag = k < M
    stop_reason = ""
    while k < M:
        if need_diag:
            eff_stage_budget = post_solve_m2_budget if solved else (per_stage_m2_budget + stage_bonus_budget.get(k, 0))
            if stage_m2_used.get(k, 0) >= eff_stage_budget:
                if solved:
                    stop_reason = f"task solved; stage {k} has no observable evidence and could not be mastered within its budget"
                    break
                if plan_revisions >= max_plan_revisions:
                    stop_reason = f"stage {k} exhausted its Method-2 budget after {plan_revisions} replan(s)"
                    break
                # 换一种拆法：先撤回本题废弃计划产出的半成品 L0（保留所有前序已通关题目的技能），再带上失败证据重新规划
                gone = library.retract(task_id, 0)
                admitted_l0[:] = [a for a in admitted_l0 if a["skill_id"] not in gone]
                new_l0[:] = [(s_, i_) for s_, i_ in new_l0 if s_.skill_id not in gone]
                done_txt = "; ".join(f"stage {j} '{plan.subtasks[j].name}' achieved: {prefix_evidence.get(j, '')[:120]}" for j in range(k))
                fail_txt = " | ".join(str(d.get("root_cause", ""))[:200] for d in m2_diags if d.get("stage") == k)[-600:]
                env_rev = env_factory()
                try:
                    obs_rev, _ = env_rev.reset()
                    plan = build_and_verify_task_plan(
                        env_rev, obs_rev, llm, max_revisions=1, library=library, seed=seed + 550 + 17 * plan_revisions,
                        extra_constraint_note=(
                            f"Previous plan: {[x.name for x in plan.subtasks]}. {done_txt}. "
                            f"Stage {k} '{plan.subtasks[k].name}' (goal: {plan.subtasks[k].goal}) could not be achieved after several repairs. "
                            f"Observed failure causes: {last_gap[:300]} {fail_txt}. "
                            f"{_rules_summary_for_replan()} "
                            "Re-plan the task so the stalled stage is decomposed into clearer, independently verifiable milestones grounded in what was observed."
                        ),
                    )
                finally:
                    env_rev.close()
                plan_revisions += 1
                M = len(plan.subtasks)
                effective_total_cap = max(effective_total_cap, stage_attempts + 10)
                prefix_actions.clear(); prefix_evidence.clear(); success_trace.clear()
                diag_by_stage.clear(); stage_m2_used.clear(); stage_best_score.clear(); stage_bonus_budget.clear()
                failed_by_stage.clear(); admitted_stage.clear(); reused_skills.clear()
                stage_log.append({"exec": len(traces), "type": "replan", "new_plan": [x.name for x in plan.subtasks]})
                k = 0
                need_diag = False
                continue
            if stage_attempts >= effective_total_cap:
                stop_reason = "total stage-attempt cap reached"
                break
            env_m2 = env_factory()
            try:
                env_m2.reset()
                diag = run_method2_diagnosis(env=env_m2, plan=plan, failed_trace=last_fail,
                                             prior_traces=failed_by_stage.get(k, [])[:-1], llm=llm,
                                             seed=seed + 100 * (stage_attempts + 1), stage_idx=k, verifier_gap=last_gap,
                                             accumulated_rules=verified_task_rules,
                                             accumulated_discoveries=verified_discoveries,
                                             prior_diagnoses=tried_hypotheses)
            finally:
                env_m2.close()
            stage_m2_used[k] = stage_m2_used.get(k, 0) + 1
            m2_diags.append({"stage": k, **diag.to_dict()})
            _record_verified_rule(diag)
            tried_hypotheses.append({
                "stage": diag.failed_subtask_idx,
                "root_cause": diag.root_cause,
                "repair_steps": list(diag.repair_steps),
                "resulting_score": None,
            })

            if diag.plan_revision_needed and diag.missing_prerequisite_desc and plan_revisions < max_plan_revisions and not solved:
                gone = library.retract(task_id, 0)
                admitted_l0[:] = [a for a in admitted_l0 if a["skill_id"] not in gone]
                new_l0[:] = [(s_, i_) for s_, i_ in new_l0 if s_.skill_id not in gone]
                env_rev = env_factory()
                try:
                    obs_rev, _ = env_rev.reset()
                    plan = build_and_verify_task_plan(
                        env_rev, obs_rev, llm, max_revisions=1, library=library, seed=seed + 500 + 17 * plan_revisions,
                        extra_constraint_note=(
                            f"Method-2 found a flaw in the previous plan: {diag.missing_prerequisite_desc}. "
                            f"{_rules_summary_for_replan()} Revise the plan to fix it."
                        ),
                    )
                finally:
                    env_rev.close()
                plan_revisions += 1
                M = len(plan.subtasks)
                effective_total_cap = max(effective_total_cap, stage_attempts + 10)
                stage_log.append({"exec": len(traces), "type": "replan", "new_plan": [x.name for x in plan.subtasks]})
                prefix_actions.clear(); prefix_evidence.clear(); success_trace.clear()
                diag_by_stage.clear(); stage_m2_used.clear(); stage_best_score.clear(); stage_bonus_budget.clear()
                failed_by_stage.clear(); admitted_stage.clear(); reused_skills.clear()
                k = 0
                need_diag = False
                continue
            if diag.failed_subtask_idx < k:
                j = diag.failed_subtask_idx
                gone = library.retract(task_id, j)
                admitted_l0[:] = [a for a in admitted_l0 if a["skill_id"] not in gone]
                new_l0[:] = [(s_, i_) for s_, i_ in new_l0 if s_.skill_id not in gone]
                for jj in list(prefix_actions) + list(prefix_evidence) + list(success_trace) + list(diag_by_stage) + list(failed_by_stage) + list(stage_best_score) + list(stage_bonus_budget):
                    if jj >= j:
                        prefix_actions.pop(jj, None); prefix_evidence.pop(jj, None); success_trace.pop(jj, None)
                        diag_by_stage.pop(jj, None); failed_by_stage.pop(jj, None)
                        stage_best_score.pop(jj, None); stage_bonus_budget.pop(jj, None)
                for jj in list(admitted_stage):
                    if jj >= j:
                        admitted_stage.discard(jj)
                k = j
            diag_by_stage[k] = diag

        if stage_attempts >= effective_total_cap:
            stop_reason = "total stage-attempt cap reached"
            break
        st = plan.subtasks[k]
        retry_no = len(failed_by_stage.get(k, []))
        env_r = env_factory()
        try:
            res = execute_plan_step_by_step(
                env=env_r, plan=plan, llm=llm, library=library,
                repair_diag=diag_by_stage.get(k),
                accumulated_rules=verified_task_rules or None,
                accumulated_discoveries=verified_discoveries or None,
                prefix_actions={j: a for j, a in prefix_actions.items() if j < k},
                prefix_evidence={j: e for j, e in prefix_evidence.items() if j < k},
                start_stage_idx=k,
                stop_after_subtask_idx=None if st.is_final else k,
                is_replay_verification=False,
                temperature=0.0 if retry_no == 0 else 0.15,
                seed=seed + 37 * (stage_attempts + 1),
            )
        finally:
            env_r.close()
        stage_attempts += 1
        traces.append(res)
        if res.won and not solved:
            solved = True
            solved_at_exec = len(traces)
        ok, ev, gap = _stage_success(res, k, st.is_final)
        stage_log.append({"exec": len(traces), "type": "stage", "stage": k, "with_m2": k in diag_by_stage,
                          "success": ok, "won": res.won, "score": res.score, "steps": res.total_steps,
                          "stage_steps": sum(1 for s in res.steps if s.subtask_idx == k and not s.prefix_replayed),
                          "gap": gap[:200]})
        if res.meta.get("prefix_broken"):
            # 前缀未能复现已核验状态：从第 0 阶段重新攻克（不使用失效前缀）
            prefix_actions.clear(); prefix_evidence.clear(); success_trace.clear()
            k = 0
            need_diag = False
            continue
        if ok:
            k = _absorb_verified(res, k)   # 若本次执行顺带通关，后续有证据的阶段一并核验入库
            need_diag = False
            if k < M and res.won:
                # 通关了但阶段 k 拿不出证据：转入对阶段 k 的方法二攻克
                _, _, last_gap = _stage_success(res, k, plan.subtasks[k].is_final)
                last_fail = res
                failed_by_stage.setdefault(k, []).append(res)
                need_diag = True
        else:
            if tried_hypotheses and tried_hypotheses[-1].get("resulting_score") is None and k in diag_by_stage:
                tried_hypotheses[-1]["resulting_score"] = res.score
            prev_best = stage_best_score.get(k, -1.0)
            if stage_m2_used.get(k, 0) > 0 and res.score > prev_best:
                stage_bonus_budget[k] = min(3, stage_bonus_budget.get(k, 0) + 1)
                effective_total_cap = max(effective_total_cap, stage_attempts + 5)
            stage_best_score[k] = max(prev_best, res.score)
            last_fail, last_gap = res, gap
            failed_by_stage.setdefault(k, []).append(res)
            need_diag = True
    fully_verified = k >= M
    won = solved

    try:
        compact_env.close()
    except Exception:
        pass
    solve_usage = llm.usage.diff_since(usage_start)
    solve_wall = round(time.perf_counter() - t0, 2)

    # ---------------- 5. 向上抽象（每题最多成功抽象/实际探测 1 个意图，库内总上限 12 族） ----------------
    abstraction_logs: List[Dict[str, Any]] = []
    if enable_abstraction and new_l0 and len(abstracted_intents) < 12:
        ordered = sorted(new_l0, key=lambda x: (0 if library.same_intent_l0(x[0]) else 1, x[1]))
        for l0_sk, sub_idx in ordered:
            if l0_sk.skill_id not in library.skills or library.is_covered_by_l1(l0_sk):
                continue
            key = f"{l0_sk.granularity.env_domain}::{l0_sk.granularity.action_intent}"
            if key in abstracted_intents and not library.same_intent_l0(l0_sk):
                continue
            src = success_trace.get(sub_idx) or traces[-1]
            res_abs = explore_and_abstract_skill_l0_to_l1(
                base_l0=l0_sk, base_winning_trace=src, base_plan=plan, base_subtask_idx=sub_idx,
                train_pool_catalog=train_pool_catalog, env_factory_by_id=env_factory_by_id, library=library, llm=llm,
                max_probe_tasks=max_probe_tasks, max_m2_retries_per_probe=1, seed=seed + 900 + sub_idx,
                base_prefix_actions={j: a for j, a in prefix_actions.items() if j < sub_idx},
                base_prefix_evidence={j: e for j, e in prefix_evidence.items() if j < sub_idx},
            )
            res_abs["base_l0_id"] = l0_sk.skill_id
            abstraction_logs.append(res_abs)
            if res_abs.get("abstracted"):
                abstracted_intents.add(key)
                break
            if res_abs.get("probes"):
                break

    executions = len(traces)
    admitted_l0 = [a for a in admitted_l0 if a["skill_id"] in library.skills]
    total_usage = llm.usage.diff_since(usage_start)
    result = {
        "method": "ours_v200",
        "task_id": task_id,
        "task_instruction": plan.task_instruction,
        "won": won,
        "pass_at_1": pass_at_1,
        "won_at_4": bool(won and solved_at_exec is not None and solved_at_exec <= int(max_attempts)),
        "attempts_used": executions,
        "attempts_to_solve": solved_at_exec,
        "all_stages_verified": fully_verified,
        "stage_attempts": stage_attempts,
        "stage_m2_used": {str(k_): v for k_, v in stage_m2_used.items()},
        "stop_reason": stop_reason,
        "best_score": max([t.score for t in traces] + [0.0]),
        "total_env_steps": sum(t.total_steps for t in traces),
        "solve_llm_calls": solve_usage["calls"],
        "solve_tokens": solve_usage["total_tokens"],
        "solve_wall_sec": solve_wall,
        "total_llm_calls_with_distill_abs": total_usage["calls"],
        "total_tokens_with_distill_abs": total_usage["total_tokens"],
        "total_wall_sec": round(time.perf_counter() - t0, 2),
        "plan_verified": plan.verified_chaining,
        "plan_revisions": plan.revision_rounds + plan_revisions,
        "num_subtasks": M,
        "bound_skills_attempt1": bound_attempt1,
        "skill_hit_stages_attempt1": len(bound_attempt1),
        "reused_skills": {str(k_): v for k_, v in reused_skills.items()},
        "standard_catalog": [
            {"subtask_idx": s.subtask_idx, "name": s.name, "granularity": s.granularity.compact_str(),
             "I": s.precondition_I, "O": s.postcondition_O, "J": s.verification_criteria_J}
            for s in plan.subtasks
        ],
        "stage_log": stage_log,
        "attempt_summaries": [
            {"attempt": i + 1, "won": t.won, "score": t.score, "steps": t.total_steps,
             "start_stage": t.meta.get("start_stage_idx", 0), "bound_skills": t.meta.get("bound_skills", {}),
             "spans": [{"idx": sp.subtask_idx, "name": sp.subtask_name, "ok": sp.achieved, "range": [sp.t_start, sp.t_end]}
                       for sp in t.subtask_spans]}
            for i, t in enumerate(traces)
        ],
        "m2_diagnoses": m2_diags,
        "admitted_l0": admitted_l0,
        "replay_failures": replay_failures,
        "superseded": superseded,
        "abstraction_logs": abstraction_logs,
        "library_snapshot_counts": {
            "total": len(library.skills),
            "l0": sum(1 for s in library.skills.values() if s.level == 0),
            "l1": sum(1 for s in library.skills.values() if s.level >= 1),
            "intents": len({s.granularity.action_intent for s in library.skills.values()}),
        },
    }
    if trace_dump_dir is not None:
        trace_dump_dir.mkdir(parents=True, exist_ok=True)
        safe_tid = task_id.replace("/", "_").replace(" ", "_")
        (trace_dump_dir / f"{safe_tid}_ours.json").write_text(
            json.dumps({"task_id": task_id, "plan": plan.to_dict(), "traces": [t.to_dict() for t in traces],
                        "m2_diagnoses": m2_diags, "stage_log": stage_log}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return result
