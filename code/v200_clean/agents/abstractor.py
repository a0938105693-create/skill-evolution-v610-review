"""Agent 6: 向上可规划粒度抽象与范围内泛化探索 (Plannable Generalization & L0 -> L1)。

严格流程：
1. Abstraction Planner 智能体检查已验证 L0 技能的精确变量组，规划将 1~2 个具体变量范围化（形成可比较的 L1 抽象范围），并从训练池中挑选覆盖不同变量值的兄弟探索任务；
2. 对范围内探索任务逐一挂载候选抽象技能探索执行——遇错即调用方法二进行因果定位修复；
3. 从基础 L0 与范围内所有已解任务提取共同不变流程 + 显式条件分支 + 合并避坑规则，合成候选 L1 技能；
4. 对范围内覆盖任务执行零提示多任务回放验证，验证通过后正式入库为 L1 泛化技能（支持精确变量范围比较 `L1 SUBSUMES L0`）。
"""
from __future__ import annotations

import copy
import json
import re
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from v200_clean.agents.distiller import (
    _auto_parameterize_slots,
    _parse_gotchas,
    _parse_procedure,
    _parse_workflow,
    _skill_view,
    _slug,
    _workflow_to_flat_procedure,
    finalize_skill_quality,
    review_skill_quality,
)
from v200_clean.agents.executor import SkillLibrary, execute_plan_step_by_step
from v200_clean.agents.method2 import run_method2_diagnosis
from v200_clean.agents.planner import build_and_verify_task_plan
from v200_clean.core.llm import LLMClient, format_steps_with_budget
from v200_clean.core.prompts import (
    ABSTRACTION_PLANNER_SYSTEM,
    INVARIANT_SYNTH_SYSTEM,
    SIBLING_STAGE_MATCHER_SYSTEM,
)
from v200_clean.core.schemas import (
    EpisodeTrace,
    GranularitySignature,
    is_placeholder_slot_value,
    is_ungrounded_runtime_slot_value,
    SkillNode,
    SubtaskSpec,
    TaskPlan,
    VariableSpec,
    compare_granularity,
)
from v200_clean.envs.base import BaseEnvAdapter


def _verified_prefix(trace: EpisodeTrace, upto: int, env: BaseEnvAdapter) -> Tuple[Dict[int, List[str]], Dict[int, str], int]:
    """取一条轨迹中从第 0 阶段起连续核验通过、且在 upto 之前的阶段作为可确定性重放的前缀。"""
    pref: Dict[int, List[str]] = {}
    ev: Dict[int, str] = {}
    k = 0
    spans = {sp.subtask_idx: sp for sp in trace.subtask_spans}
    while k < upto and k in spans and spans[k].achieved:
        sts = [s for s in trace.steps if s.subtask_idx == k]
        pref[k] = env.compact_replay_actions([s.action for s in sts], [s.observation for s in sts])
        ev[k] = spans[k].evidence
        k += 1
    return pref, ev, k


def explore_and_abstract_skill_l0_to_l1(
    base_l0: SkillNode,
    base_winning_trace: EpisodeTrace,
    base_plan: TaskPlan,
    base_subtask_idx: int,
    train_pool_catalog: List[Dict[str, str]],
    env_factory_by_id: Callable[[str], BaseEnvAdapter],
    library: SkillLibrary,
    llm: LLMClient,
    max_probe_tasks: int = 2,
    max_m2_retries_per_probe: int = 2,
    seed: int = 42,
    base_prefix_actions: Optional[Dict[int, List[str]]] = None,
    base_prefix_evidence: Optional[Dict[int, str]] = None,
) -> Dict[str, Any]:
    """对一条已验证的 L0 技能执行“抽象规划 -> 范围内探索(含 M2) -> 共性流程归纳 -> 零提示多题回放认证”。"""
    # 排除自身已验证任务
    pool_filtered = [
        x for x in train_pool_catalog
        if x.get("task_id") not in set(base_l0.verified_task_ids)
    ]
    # 库内同意图、同类型的其它已验证 L0：天然的范围内实例（逐步累积带来的举一反三证据）
    lib_sibs = library.same_intent_l0(base_l0)
    sib_ids = {sk.source_task_id for sk in lib_sibs} | set(base_l0.verified_task_ids)
    pool_filtered = [x for x in pool_filtered if x.get("task_id") not in sib_ids]
    if not pool_filtered and not lib_sibs:
        return {"abstracted": False, "reason": "empty_train_pool"}
    lib_diff_slots: Dict[str, Dict[str, str]] = {}
    for k, b_vs in base_l0.granularity.variables.items():
        if is_placeholder_slot_value(b_vs.value) or is_ungrounded_runtime_slot_value(b_vs.value, b_vs.var_type):
            continue
        if any(
            (k in sk.granularity.variables)
            and (not is_placeholder_slot_value(sk.granularity.variables[k].value))
            and (not is_ungrounded_runtime_slot_value(sk.granularity.variables[k].value, sk.granularity.variables[k].var_type))
            and (sk.granularity.variables[k].normalized_values() != b_vs.normalized_values())
            for sk in lib_sibs
        ):
            lib_diff_slots[k] = {
                "var_type": b_vs.var_type or "Any",
                "domain_desc": b_vs.domain_desc or k,
            }

    lib_sib_txt = ""
    if lib_sibs:
        lib_sib_txt = "ALREADY-VERIFIED IN-RANGE INSTANCES IN THE LIBRARY (same action_intent and slot types, different values — ALREADY count as >=1 genuine sibling!):\n" + "\n".join(
            f"- {sk.skill_id}: {sk.granularity.compact_str()}" for sk in lib_sibs[:6]
        ) + "\n\n"

    # Step 1: Abstraction Planner 规划变量范围化并挑选范围内兄弟训练任务
    plan_user = (
        f"VERIFIED BASE L0 SKILL:\n{json.dumps(_skill_view(base_l0), ensure_ascii=False, indent=2)}\n\n"
        f"{lib_sib_txt}"
        f"AVAILABLE SIBLING TRAINING TASKS (strictly from train split):\n"
        f"{json.dumps(pool_filtered[:80], ensure_ascii=False, indent=2)}\n\n"
        f"Propose relaxing all existing concrete variable slots that vary across tasks into explicit comparable ranges, and pick up to {max_probe_tasks} "
        "sibling training tasks genuinely inside that range exercising different concrete values (or [] if in-library instances already provide different values and no pool task matches). Output ONLY JSON."
    )
    prop = llm.chat_json(
        ABSTRACTION_PLANNER_SYSTEM,
        plan_user,
        required_keys=["can_abstract"],
        max_tokens=900,
        temperature=0.0,
        seed=seed,
    )
    if (not bool(prop.get("can_abstract", False))) and (not lib_diff_slots):
        return {"abstracted": False, "reason": str(prop.get("reason") or "planner_declined")}

    gen_slots = prop.get("generalized_slots") if isinstance(prop.get("generalized_slots"), dict) else {}
    # 严格偏序保护：当 base_l0 已有具体变量槽位时，仅放宽已有槽位，严禁凭空造新槽位破坏 L1 SUBSUMES L0
    if base_l0.granularity.variables:
        gen_slots = {k: v for k, v in gen_slots.items() if k in base_l0.granularity.variables}
    for k, v in lib_diff_slots.items():
        gen_slots.setdefault(k, v)
    raw_probes = [
        p for p in (prop.get("selected_probe_tasks") or [])
        if isinstance(p, dict) and str(p.get("task_id") or "") in {x["task_id"] for x in pool_filtered}
    ][:max_probe_tasks]
    raw_probes = raw_probes[: max(0, max_probe_tasks - len(lib_sibs))]
    if not gen_slots or (not raw_probes and not lib_sibs):
        return {"abstracted": False, "reason": "no_valid_slots_or_probe_tasks"}

    # 构造候选 L1 强类型范围粒度签名（严格继承 base_l0 的 var_type，绝不改变本体类型！）
    cand_gran = copy.deepcopy(base_l0.granularity)
    for sk, info_d in gen_slots.items():
        dom_desc = str((info_d or {}).get("domain_desc") or sk).strip() if isinstance(info_d, dict) else str(info_d)
        if sk in cand_gran.variables:
            cur_v = cand_gran.variables[sk]
            init_vals = list(dict.fromkeys(cur_v.verified_values + ([cur_v.value] if cur_v.value else [])))
            cand_gran.variables[sk] = VariableSpec(
                slot=sk,
                value=f"$var.{sk}",
                level="range",
                domain_desc=dom_desc,
                verified_values=init_vals,
                var_type=cur_v.var_type or "Any",
            )
        else:
            vtype = str((info_d or {}).get("var_type") or "Any").strip() if isinstance(info_d, dict) else "Any"
            cand_gran.variables[sk] = VariableSpec(
                slot=sk,
                value=f"$var.{sk}",
                level="range",
                domain_desc=dom_desc,
                verified_values=[],
                var_type=vtype or "Any",
            )

    # 临时候选 L1 技能用于范围内引导探索（将所有被泛化槽位的旧具体值参数化为 $var.<slot>，防误导兄弟任务！）
    draft_l1 = copy.deepcopy(base_l0)
    draft_l1.level = 1
    draft_l1.name = _slug(prop.get("abstract_name") or f"{base_l0.name}-generalized")
    draft_l1.description = str(prop.get("abstract_description") or base_l0.description).strip()
    draft_l1.granularity = cand_gran
    repl_pairs: List[Tuple[str, str]] = []
    for sk in gen_slots.keys():
        if sk in base_l0.granularity.variables:
            old_v = str(base_l0.granularity.variables[sk].value or "").strip()
            if old_v and len(old_v) >= 2 and not old_v.startswith("$var."):
                repl_pairs.append((old_v, f"$var.{sk}"))
    repl_pairs.sort(key=lambda x: -len(x[0]))

    def _param_text(txt: str) -> str:
        s = str(txt or "")
        for ov, ph in repl_pairs:
            s = re.sub(rf"(?<![a-zA-Z0-9_]){re.escape(ov)}(?![a-zA-Z0-9_])", ph, s, flags=re.I)
        return s

    if repl_pairs:
        draft_l1.precondition_I = _param_text(draft_l1.precondition_I)
        draft_l1.postcondition_O = _param_text(draft_l1.postcondition_O)
        draft_l1.verification_criteria_J = _param_text(draft_l1.verification_criteria_J)
        for nd in draft_l1.workflow:
            nd.spec = _param_text(nd.spec)
        for ps in draft_l1.procedure:
            ps.action = _param_text(ps.action)
            ps.when = _param_text(ps.when)
            ps.check_after = _param_text(ps.check_after)
        for gt in draft_l1.gotchas:
            gt.trigger = _param_text(gt.trigger)
            gt.why_it_fails = _param_text(gt.why_it_fails)
            gt.rule = _param_text(gt.rule)

    # Step 2: 在规划的抽象范围内探索兄弟任务（失败即启动方法二！）
    probe_records: List[Dict[str, Any]] = []
    solved_slices: List[Dict[str, Any]] = []
    solved_probe_metas: List[Tuple[str, TaskPlan, int, str, Dict[int, List[str]], Dict[int, str], int]] = []

    for p_idx, p_item in enumerate(raw_probes):
        p_tid = str(p_item["task_id"])
        p_slot_val = str(p_item.get("slot_value") or "").strip()
        env = env_factory_by_id(p_tid)
        try:
            init_obs, _ = env.reset()
            p_plan = build_and_verify_task_plan(env, init_obs, llm, max_revisions=1, library=library, seed=seed + 20 + p_idx)
        finally:
            env.close()

        base_keys = set(base_l0.granularity.variables.keys())
        same_intent = [
            st.subtask_idx for st in p_plan.subtasks
            if st.granularity.action_intent == base_l0.granularity.action_intent
            and base_keys.issubset(set(st.granularity.variables.keys()))
        ]

        # 兄弟任务按同一操作词表规划，同意图阶段直接对上；对不上时由对齐智能体兜底判断
        m_res = {} if same_intent else llm.chat_json(
            SIBLING_STAGE_MATCHER_SYSTEM,
            (
                f"BASE L0 SKILL:\n"
                f"  name: {base_l0.name}\n"
                f"  action_intent: {base_l0.granularity.action_intent}\n"
                f"  granularity: {json.dumps(base_l0.granularity.to_dict(), ensure_ascii=False)}\n"
                f"  generalized_slots: {json.dumps(gen_slots, ensure_ascii=False)}\n"
                f"  precondition_I: {base_l0.precondition_I}\n"
                f"  postcondition_O: {base_l0.postcondition_O}\n\n"
                f"SIBLING TASK ({p_tid}): {p_plan.task_instruction}\n"
                f"SIBLING SUBTASKS:\n{json.dumps([s.to_dict() for s in p_plan.subtasks], ensure_ascii=False, indent=2)}\n\n"
                "Return matched_subtask_idx ONLY if a subtask performs the EXACT SAME core operation with same-type concrete slot value(s); otherwise return null. Output ONLY JSON."
            ),
            required_keys=["matched_subtask_idx"],
            max_tokens=300,
            temperature=0.0,
            seed=seed + 50 + p_idx,
        )
        raw_midx = same_intent[0] if same_intent else m_res.get("matched_subtask_idx")
        if not isinstance(raw_midx, int) or isinstance(raw_midx, bool) or raw_midx < 0 or raw_midx >= len(p_plan.subtasks):
            probe_records.append(
                {
                    "task_id": p_tid,
                    "slot_value": p_slot_val,
                    "matched_subtask": None,
                    "attempts": 0,
                    "succeeded": False,
                    "skip_reason": str(m_res.get("reason") or "no_matching_stage"),
                }
            )
            continue
        matched_sub_idx = raw_midx
        matched_slot_vals = m_res.get("slot_values") if isinstance(m_res.get("slot_values"), dict) else {}
        target_st = p_plan.subtasks[matched_sub_idx]

        # 执行探索（尝试 1 零提示用 draft_l1；若失败则启用方法二最多 max_m2_retries_per_probe 次）
        prior_fails: List[EpisodeTrace] = []
        last_diag = None
        probe_won_stage = False
        win_trace: Optional[EpisodeTrace] = None
        attempts = 0

        for att in range(1, max_m2_retries_per_probe + 2):
            attempts = att
            env_r = env_factory_by_id(p_tid)
            try:
                pref, pref_ev, start_i = ({}, {}, 0)
                if prior_fails:
                    pref, pref_ev, start_i = _verified_prefix(prior_fails[-1], matched_sub_idx, env_r)
                stop_idx = None if target_st.is_final else matched_sub_idx
                tr = execute_plan_step_by_step(
                    env=env_r,
                    plan=p_plan,
                    llm=llm,
                    library=library,
                    override_skills_by_subtask={matched_sub_idx: draft_l1},
                    repair_diag=last_diag if (last_diag and last_diag.failed_subtask_idx >= start_i) else None,
                    prefix_actions=pref,
                    prefix_evidence=pref_ev,
                    start_stage_idx=start_i,
                    stop_after_subtask_idx=stop_idx,
                    is_replay_verification=False,
                    temperature=0.0 if att == 1 else 0.15,
                    seed=seed + 100 * p_idx + att,
                )
            finally:
                env_r.close()

            sp_t = next((x for x in tr.subtask_spans if x.subtask_idx == matched_sub_idx), None)
            stage_ok = bool(tr.won) if target_st.is_final else bool(sp_t and sp_t.achieved and not tr.terminated_without_win)
            if stage_ok:
                probe_won_stage = True
                win_trace = tr
                break
            prior_fails.append(tr)
            if att <= max_m2_retries_per_probe:
                env_m2 = env_factory_by_id(p_tid)
                try:
                    env_m2.reset()
                    fk = next((x.subtask_idx for x in tr.subtask_spans if not x.achieved), matched_sub_idx)
                    last_diag = run_method2_diagnosis(env_m2, p_plan, tr, prior_fails[:-1], llm, seed=seed + 200 + att, stage_idx=fk)
                finally:
                    env_m2.close()

        probe_records.append(
            {
                "task_id": p_tid,
                "slot_value": p_slot_val,
                "matched_subtask": target_st.name,
                "attempts": attempts,
                "succeeded": probe_won_stage,
            }
        )
        if probe_won_stage and win_trace is not None:
            sl_steps = [x for x in win_trace.steps_for_subtask(matched_sub_idx) if not x.prefix_replayed] or win_trace.steps_for_subtask(matched_sub_idx) or win_trace.steps
            solved_slices.append(
                {
                    "task_id": p_tid,
                    "task_instruction": win_trace.task_instruction,
                    "slot_value": p_slot_val,
                    "subtask": target_st.to_dict(),
                    "trace_slice": format_steps_with_budget(sl_steps, llm=llm, max_tokens_budget=3500, keep_recent_verbatim=8),
                    "m2_fix": last_diag.root_cause if last_diag else None,
                }
            )
            c_env = env_factory_by_id(p_tid)
            try:
                p_pref, p_pref_ev, p_start = _verified_prefix(win_trace, matched_sub_idx, c_env)
            finally:
                c_env.close()
            solved_probe_metas.append((p_tid, p_plan, matched_sub_idx, p_slot_val, p_pref, p_pref_ev, p_start))
            # 登记所有槽位上真实出现且非占位符的具体取值（必须真实出现在兄弟任务原文或规划槽位中，拦截伪造值）
            gen_keys = list(gen_slots.keys())
            sib_task_low = (win_trace.task_instruction or "").lower()
            sib_slot_vals_low = {str(v.value or "").strip().lower() for v in target_st.granularity.variables.values() if str(v.value or "").strip()}
            for sk in list(cand_gran.variables.keys()):
                val_to_add = str(matched_slot_vals.get(sk) or "").strip()
                if not val_to_add and sk in target_st.granularity.variables and target_st.granularity.variables[sk].value:
                    val_to_add = target_st.granularity.variables[sk].value
                elif not val_to_add and len(gen_keys) == 1 and sk == gen_keys[0]:
                    val_to_add = p_slot_val
                if (
                    val_to_add
                    and not is_placeholder_slot_value(val_to_add)
                    and not is_ungrounded_runtime_slot_value(val_to_add, cand_gran.variables[sk].var_type)
                    and (val_to_add.lower() in sib_task_low or val_to_add.lower() in sib_slot_vals_low)
                    and val_to_add not in cand_gran.variables[sk].verified_values
                ):
                    cand_gran.variables[sk].verified_values.append(val_to_add)

    lib_replay_targets: List[Tuple[str, TaskPlan, int, Dict[int, List[str]], Dict[int, str], int]] = []
    for sk_s in lib_sibs[:3]:
        solved_slices.append({
            "task_id": sk_s.source_task_id,
            "slot_values": {k: v.value for k, v in sk_s.granularity.variables.items()},
            "subtask": {"granularity": sk_s.granularity.compact_str(), "postcondition_O": sk_s.postcondition_O},
            "trace_slice": sk_s.evidence_slice or "(see skill workflow)",
            "verified_skill_workflow": [w.to_dict() for w in sk_s.workflow],
        })
        for gk in list(cand_gran.variables.keys()):
            if gk in sk_s.granularity.variables:
                v = sk_s.granularity.variables[gk].value
                if (
                    v
                    and not is_placeholder_slot_value(v)
                    and not is_ungrounded_runtime_slot_value(v, sk_s.granularity.variables[gk].var_type)
                    and v not in cand_gran.variables[gk].verified_values
                ):
                    cand_gran.variables[gk].verified_values.append(v)
        if sk_s.source_task_id and sk_s.source_task_id not in {m[0] for m in solved_probe_metas}:
            rc = sk_s.replay_context or {}
            if isinstance(rc.get("plan"), dict) and isinstance(rc.get("subtask_idx"), int):
                pl_rc = TaskPlan.from_dict(rc["plan"])
                idx_rc = int(rc["subtask_idx"])
                if 0 <= idx_rc < len(pl_rc.subtasks):
                    pref_rc = {int(k): list(v) for k, v in (rc.get("prefix_actions") or {}).items()}
                    pev_rc = {int(k): str(v) for k, v in (rc.get("prefix_evidence") or {}).items()}
                    start_rc = idx_rc if len(pref_rc) >= idx_rc else 0
                    lib_replay_targets.append((sk_s.source_task_id, pl_rc, idx_rc, pref_rc, pev_rc, start_rc))
                    continue
            try:
                env_s = env_factory_by_id(sk_s.source_task_id)
                try:
                    io_s, _ = env_s.reset()
                    pl_s = build_and_verify_task_plan(env_s, io_s, llm, max_revisions=1, library=library, seed=seed + 60)
                finally:
                    env_s.close()
                idx_s = next((st.subtask_idx for st in pl_s.subtasks if st.granularity.action_intent == base_l0.granularity.action_intent), None)
                if idx_s is None:
                    m_fb = llm.chat_json(
                        SIBLING_STAGE_MATCHER_SYSTEM,
                        (
                            f"BASE L0 SKILL: {base_l0.granularity.compact_str()} | I: {base_l0.precondition_I} | O: {base_l0.postcondition_O}\n"
                            f"SIBLING TASK ({sk_s.source_task_id}): {pl_s.task_instruction}\n"
                            f"SIBLING SUBTASKS:\n{json.dumps([s.to_dict() for s in pl_s.subtasks], ensure_ascii=False, indent=2)}\n"
                            "Return matched_subtask_idx ONLY if a subtask performs the EXACT SAME core operation. Output ONLY JSON."
                        ),
                        required_keys=["matched_subtask_idx"],
                        max_tokens=250,
                        temperature=0.0,
                        seed=seed + 65,
                    )
                    cand_i = m_fb.get("matched_subtask_idx")
                    if isinstance(cand_i, int) and not isinstance(cand_i, bool) and 0 <= cand_i < len(pl_s.subtasks):
                        idx_s = cand_i
                if idx_s is not None:
                    lib_replay_targets.append((sk_s.source_task_id, pl_s, idx_s, {}, {}, 0))
            except Exception:
                pass

    if not solved_slices:
        return {
            "abstracted": False,
            "reason": "no_in_range_probe_succeeded",
            "probes": probe_records,
        }

    # 实证多值提升准则：只有实际在 >=2 个不同具体值上得到验证的槽位才提升为 level='range'；单值槽位保持 concrete
    lifted_count = 0
    for sk, vs in list(cand_gran.variables.items()):
        base_vs = base_l0.granularity.variables.get(sk)
        clean_vals = []
        seen_low = set()
        for raw_v in (([base_vs.value] if (base_vs and base_vs.value) else []) + list(vs.verified_values)):
            rv = str(raw_v or "").strip()
            if rv and not is_placeholder_slot_value(rv) and rv.lower() not in seen_low:
                seen_low.add(rv.lower())
                clean_vals.append(rv)
        if len(clean_vals) >= 2:
            dom = vs.domain_desc or (base_vs.domain_desc if base_vs else sk) or sk
            cand_gran.variables[sk] = VariableSpec(
                slot=sk, value=f"$var.{sk}", level="range", domain_desc=dom,
                verified_values=clean_vals, var_type=vs.var_type or (base_vs.var_type if base_vs else "Any"),
            )
            lifted_count += 1
        elif base_vs is not None:
            cand_gran.variables[sk] = copy.deepcopy(base_vs)
    if lifted_count == 0:
        return {
            "abstracted": False,
            "reason": "no_slot_verified_on_multiple_values",
            "probes": probe_records,
        }

    # Step 3: 归纳共性不变流程与条件分支 -> 合成 L1 泛化技能
    base_slice_txt = format_steps_with_budget(
        [x for x in base_winning_trace.steps_for_subtask(base_subtask_idx) if not x.prefix_replayed] or base_winning_trace.steps,
        llm=llm,
        max_tokens_budget=3500,
        keep_recent_verbatim=8,
    )
    synth_user = (
        f"BASE VERIFIED L0 SKILL:\n{json.dumps(_skill_view(base_l0), ensure_ascii=False, indent=2)}\n\n"
        f"BASE WINNING SLICE ({base_winning_trace.task_id}):\n{base_slice_txt}\n\n"
        f"PLANNED ABSTRACT RANGE GRANULARITY:\n{json.dumps(cand_gran.to_dict(), ensure_ascii=False, indent=2)}\n\n"
        f"IN-RANGE VERIFIED WINNING SLICES ({len(solved_slices)} sibling tasks):\n"
        f"{json.dumps(solved_slices, ensure_ascii=False, indent=2)}\n\n"
        "Synthesize ONE unified L1 generalized skill capturing the common invariant procedure, explicit conditional branches "
        "where values differ, and merged gotchas. Output ONLY the JSON object."
    )
    s_res = llm.chat_json(
        INVARIANT_SYNTH_SYSTEM,
        synth_user,
        required_keys=["name", "workflow"],
        max_tokens=1600,
        temperature=0.0,
        seed=seed + 300,
    )
    l1_wf = _parse_workflow(s_res.get("workflow") or s_res.get("procedure") or [])
    if not l1_wf:
        l1_wf = copy.deepcopy(draft_l1.workflow)
    l1_proc = _workflow_to_flat_procedure(l1_wf) if l1_wf else copy.deepcopy(draft_l1.procedure)
    l1_gotchas = _parse_gotchas(s_res.get("gotchas") or [])
    for g in base_l0.gotchas:
        if not any(g.rule.lower()[:30] in x.rule.lower() for x in l1_gotchas):
            l1_gotchas.append(copy.deepcopy(g))

    raw_out = s_res.get("outputs") if isinstance(s_res.get("outputs"), dict) else base_l0.outputs
    out_map = {str(k).strip(): str(v).strip() for k, v in (raw_out or {}).items() if str(k).strip()}

    l1_name = _slug(s_res.get("name") or draft_l1.name)
    cand_l1 = SkillNode(
        skill_id=f"L1_{l1_name}_{uuid.uuid4().hex[:6]}",
        name=l1_name,
        description=str(s_res.get("description") or draft_l1.description).strip(),
        level=1,
        granularity=cand_gran,
        outputs=out_map,
        precondition_I=str(s_res.get("precondition_I") or base_l0.precondition_I).strip(),
        postcondition_O=str(s_res.get("postcondition_O") or base_l0.postcondition_O).strip(),
        verification_criteria_J=str(s_res.get("verification_criteria_J") or base_l0.verification_criteria_J).strip(),
        workflow=l1_wf,
        procedure=l1_proc,
        gotchas=l1_gotchas,
        verified_task_ids=list(dict.fromkeys(base_l0.verified_task_ids + [m[0] for m in solved_probe_metas] + [sk.source_task_id for sk in lib_sibs if sk.source_task_id])),
        replay_verified=False,
        parent_or_children_ids=[base_l0.skill_id] + [sk.skill_id for sk in lib_sibs],
    )
    _auto_parameterize_slots(cand_l1)

    # Step 3.5: 独立技能质量审校智能体（在多任务回放前审校粒度类型齐次性与流程范围自洽）+ 严格偏序核验
    if compare_granularity(cand_l1.granularity, base_l0.granularity)["relation"] != "SUBSUMES":
        return {
            "abstracted": False,
            "reason": "granularity_not_subsuming_base_l0",
            "probes": probe_records,
        }
    try:
        _syn = env_factory_by_id(base_winning_trace.task_id).syntax_guide()
    except Exception:
        _syn = ""
    base_is_final = base_plan.subtasks[base_subtask_idx].is_final if 0 <= base_subtask_idx < len(base_plan.subtasks) else None
    q_issues = finalize_skill_quality(
        cand_l1, llm, _syn, f"VERIFIED IN-RANGE SLICES:\n{json.dumps(solved_slices, ensure_ascii=False)[:5000]}\n\n",
        seed=seed + 350, task_instruction=base_winning_trace.task_instruction, is_final=base_is_final,
    )
    if q_issues:
        return {
            "abstracted": False,
            "reason": f"skill_reviewer_rejected: {'; '.join(q_issues)}",
            "probes": probe_records,
        }

    # Step 4: 零提示多任务回放认证（必须同时通过 base 任务 + 至少 1 个范围内兄弟任务的零提示回放！
    # 若首次回放未全过，执行 1 次 Trace-Diff 精炼后再复验）
    from v200_clean.core.prompts import REFINE_PROCEDURE_DIFF_SYSTEM

    replay_results: List[Dict[str, Any]] = []
    base_start = base_subtask_idx if (base_prefix_actions is not None and len(base_prefix_actions) >= base_subtask_idx) else 0
    targets_to_replay: List[Tuple[str, TaskPlan, int, Dict[int, List[str]], Dict[int, str], int]] = [
        (base_winning_trace.task_id, base_plan, base_subtask_idx, base_prefix_actions or {}, base_prefix_evidence or {}, base_start),
    ] + [(m[0], m[1], m[2], m[4], m[5], m[6]) for m in solved_probe_metas] + lib_replay_targets

    def _run_multi_replay(sk: SkillNode, seed_off: int) -> Tuple[bool, int, List[Dict[str, Any]], Optional[EpisodeTrace], int]:
        res_list: List[Dict[str, Any]] = []
        b_ok = False
        s_ok = 0
        first_fail_tr: Optional[EpisodeTrace] = None
        first_fail_sub = 0
        for idx_r, (tid_r, pl_r, sub_i_r, pref_r, pref_ev_r, start_r) in enumerate(targets_to_replay):
            st_r = pl_r.subtasks[sub_i_r]
            env_rep = env_factory_by_id(tid_r)
            try:
                stop_idx = None if st_r.is_final else sub_i_r
                r_tr = execute_plan_step_by_step(
                    env=env_rep,
                    plan=pl_r,
                    llm=llm,
                    library=library,
                    override_skills_by_subtask={sub_i_r: sk},
                    repair_diag=None,
                    prefix_actions=pref_r or None,
                    prefix_evidence=pref_ev_r or None,
                    start_stage_idx=start_r,
                    stop_after_subtask_idx=stop_idx,
                    is_replay_verification=True,
                    allow_early_stop_on_stage_fail=False,
                    temperature=0.0,
                    seed=seed + seed_off + idx_r,
                )
            finally:
                env_rep.close()
            sp_r = next((x for x in r_tr.subtask_spans if x.subtask_idx == sub_i_r), None)
            ok_r = bool(r_tr.won) if st_r.is_final else bool(sp_r and sp_r.achieved and not r_tr.terminated_without_win)
            res_list.append({"task_id": tid_r, "subtask_idx": sub_i_r, "passed": ok_r, "steps": r_tr.total_steps})
            if idx_r == 0:
                b_ok = ok_r
            elif ok_r:
                s_ok += 1
            if (not ok_r) and first_fail_tr is None:
                first_fail_tr = r_tr
                first_fail_sub = sub_i_r
        return b_ok, s_ok, res_list, first_fail_tr, first_fail_sub

    base_passed, siblings_passed, replay_results, fail_tr, fail_sub = _run_multi_replay(cand_l1, 400)
    all_passed = bool(base_passed and siblings_passed >= 1 and replay_results and all(r["passed"] for r in replay_results))
    if (not all_passed) and fail_tr is not None:
        fail_txt = format_steps_with_budget(
            fail_tr.steps_for_subtask(fail_sub) or fail_tr.steps, llm=llm, max_tokens_budget=4000, keep_recent_verbatim=8
        )
        ref = llm.chat_json(
            REFINE_PROCEDURE_DIFF_SYSTEM,
            (
                f"CANDIDATE L1 SKILL THAT FAILED MULTI-TASK REPLAY:\n{json.dumps(_skill_view(cand_l1), ensure_ascii=False, indent=2)}\n\n"
                f"ORIGINAL WINNING BASE SLICE:\n{base_slice_txt}\n\n"
                f"FAILED ZERO-HINT REPLAY SLICE ({fail_tr.task_id}):\n{fail_txt}\n\n"
                "Refine the generalized L1 `workflow` (check/loop/action/branch/end_success) and `gotchas` so it passes zero-hint replay cleanly across the range. Output ONLY JSON."
            ),
            required_keys=["workflow"],
            max_tokens=1400,
            temperature=0.0,
            seed=seed + 450,
        )
        rwf = _parse_workflow(ref.get("workflow") or ref.get("procedure") or [])
        rg = _parse_gotchas(ref.get("gotchas") or [])
        if rwf:
            cand_l1.workflow = rwf
            cand_l1.procedure = _workflow_to_flat_procedure(rwf)
            _auto_parameterize_slots(cand_l1)
        for g in rg:
            if not any(g.rule.lower()[:30] in x.rule.lower() for x in cand_l1.gotchas):
                cand_l1.gotchas.append(g)
        if finalize_skill_quality(
            cand_l1, llm, _syn, f"FAILED REPLAY SLICE:\n{fail_txt[:4000]}\n\n",
            seed=seed + 460, task_instruction=base_winning_trace.task_instruction, is_final=base_is_final,
        ):
            return {"abstracted": False, "reason": f"quality_issues_after_refine: {cand_l1.quality_issues[:3]}", "probes": probe_records}
        base_passed, siblings_passed, replay_results, _, _ = _run_multi_replay(cand_l1, 480)
        all_passed = bool(base_passed and siblings_passed >= 1 and replay_results and all(r["passed"] for r in replay_results))

    if all_passed:
        cand_l1.replay_verified = True
        library.add(cand_l1)
        return {
            "abstracted": True,
            "l1_skill_id": cand_l1.skill_id,
            "l1_scope": cand_l1.granularity.compact_str(),
            "probes": probe_records,
            "replay_results": replay_results,
        }

    return {
        "abstracted": False,
        "reason": f"multi_task_replay_failed(base={base_passed},siblings={siblings_passed}/{max(0, len(replay_results) - 1)})",
        "probes": probe_records,
        "replay_results": replay_results,
    }
