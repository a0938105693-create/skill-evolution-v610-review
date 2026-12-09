"""Agent 3: 逐子任务受控执行器 + 独立完成标准核验智能体 + 精确变量组技能检索。

设计原则：
1. Actor 保持与基线 100% 一致的原生命令/Python 交互格式（零护栏劫持、零动作截断、零 JSON 写代码）；
2. 非末阶段完成必须经独立 Subtask Completion Verifier 核验公开观测证据；末阶段以环境真实通关为准；
3. 仅在训练期方法二重试时允许复用已验证前序子任务的动作前缀（零提示回放验证时硬断言关闭前缀与 M2 提示）；
4. 上下文超预算时仅调用无提示事实保真压缩器，确保关键信息永不静默丢失。
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from v200_clean.core.llm import (
    LLMClient,
    estimate_messages_tokens,
    format_steps_with_budget,
)
from v200_clean.core.prompts import RETRIEVAL_VERIFIER_SYSTEM, SUBTASK_VERIFIER_SYSTEM
from v200_clean.core.schemas import (
    check_granularity_alignment,
    EpisodeTrace,
    is_placeholder_slot_value,
    is_ungrounded_runtime_slot_value,
    match_granularity_for_call,
    Method2Diagnosis,
    SkillGotcha,
    SkillNode,
    StepRecord,
    SubtaskSpan,
    SubtaskSpec,
    TaskPlan,
    compare_granularity,
    validate_skill_infoflow,
)
from v200_clean.envs.base import BaseEnvAdapter


class SkillLibrary:
    """简洁、可精确粒度比较的技能库（L0 具体子技能 + L1 范围抽象技能）。"""

    def __init__(self) -> None:
        self.skills: Dict[str, SkillNode] = {}

    def add(self, skill: SkillNode) -> None:
        self.skills[skill.skill_id] = skill

    def list_all(self) -> List[SkillNode]:
        return list(self.skills.values())

    def match_for_subtask(
        self,
        subtask: SubtaskSpec,
        llm: Optional[LLMClient] = None,
        task_instruction: str = "",
        env_syntax: str = "",
        seed: int = 42,
    ) -> Optional[SkillNode]:
        """三层宁缺毋滥的精准粒度检索控制器（零错命噪声）：
        1. 候选技能自身健康校验：必须通过 `replay_verified`、静态信息流校验 `validate_skill_infoflow` 与粒度-内容对齐检查 `check_granularity_alignment`（自动剔除混入伪值/单值冒充的坏技能）；
        2. 强类型槽位签名严格一致：`set(sk.variables) == set(subtask.variables)`，偏序满足 `L1 -> EQUAL|SUBSUMES` 或 `L0 -> EQUAL`，且具体参数绑定渲染后工作流中无任何残留未绑定 `$var.`；
        3. 智能体语义适用性门禁（当传入 `llm` 时）：核查操作机制、后置条件、无隐藏单题地点/容器硬编码、无越界提前终止，不完全吻合一律不绑。
        """
        sub_vars = subtask.granularity.variables
        sub_keys = set(sub_vars.keys())
        bindings = {k: v.value for k, v in sub_vars.items()}
        if any(is_placeholder_slot_value(v) or is_ungrounded_runtime_slot_value(v, sub_vars[k].var_type) for k, v in bindings.items()):
            return None

        same_env_verified = [
            sk for sk in self.skills.values()
            if sk.replay_verified
            and sk.granularity.env_domain == subtask.granularity.env_domain
            and bool(sk.granularity.variables)
            and set(sk.granularity.variables.keys()).issubset(sub_keys)
            and validate_skill_infoflow(sk).get("valid", False)
            and not check_granularity_alignment(sk)
        ]
        if not same_env_verified:
            return None

        candidates: List[Tuple[int, SkillNode, str]] = []
        for sk in same_env_verified:
            cmp = match_granularity_for_call(sk.granularity, subtask.granularity)
            rel = cmp["relation"]
            score_val = 0
            sk_keys = set(sk.granularity.variables.keys())
            if sk.level >= 1 and rel in ("EQUAL", "SUBSUMES"):
                # 奖励更多形参落在已实证 verified_values 集合内及精确槽位集合一致的 L1
                exact_slot_hits = sum(
                    1 for k in sk_keys
                    if sub_vars[k].normalized_values() and sub_vars[k].normalized_values().issubset(sk.granularity.variables[k].normalized_values())
                )
                exact_arity_bonus = 10 if sk_keys == sub_keys else 0
                score_val = 340 + sk.level * 15 + (10 if rel == "EQUAL" else 0) + exact_arity_bonus + 5 * exact_slot_hits
            elif sk.level == 0 and rel == "EQUAL":
                score_val = 335 + (5 if sk_keys == sub_keys else 0)
            if score_val <= 0:
                continue
            rendered = sk.render_for_actor({k: bindings[k] for k in sk_keys})
            # 仅拦截未绑定的输入形参 $var.<input_slot>（允许节点 writes 产生的局部运行变量名）
            if any(re.search(rf"\$var\.{re.escape(k)}(?![a-zA-Z0-9_])", rendered) for k in sk_keys):
                continue
            candidates.append((score_val, sk, rendered))

        if not candidates:
            return None
        candidates.sort(key=lambda x: -x[0])

        if llm is None:
            return candidates[0][1]

        for idx_c, (_, sk, rendered) in enumerate(candidates[:2]):
            user_p = (
                (f"OFFICIAL ENVIRONMENT SYNTAX:\n{env_syntax[:2500]}\n\n" if env_syntax else "")
                + (f"OVERALL TASK:\n{task_instruction}\n\n" if task_instruction else "")
                + f"TARGET SUBTASK TO EXECUTE:\n{json.dumps(subtask.to_dict(), ensure_ascii=False, indent=2)}\n\n"
                + f"CANDIDATE BOUND SKILL (with concrete slot values substituted):\n{rendered}\n\n"
                + "Verify all 4 applicability checks strictly. If ANY check fails or the skill omits required tool actions / hardcodes unstated locations or containers, set applicable: false. Output ONLY JSON."
            )
            ver = llm.chat_json(
                RETRIEVAL_VERIFIER_SYSTEM,
                user_p,
                required_keys=["applicable"],
                max_tokens=220,
                temperature=0.0,
                seed=seed + 700 + subtask.subtask_idx * 3 + idx_c,
            )
            if bool(ver.get("applicable", False)):
                return sk
        return None

    def operation_catalog(self, env_domain: str) -> List[Dict[str, Any]]:
        """导出本环境的操作词表（全局关联约束的唯一来源）：每个意图一条，含带类型的槽位、已验证值或范围、说明。
        只给规划器看"有哪些操作、槽位叫什么、什么类型"，不含任何步骤内容。"""
        by_intent: Dict[str, Dict[str, Any]] = {}
        for sk in self.skills.values():
            if (
                not sk.replay_verified
                or sk.granularity.env_domain != env_domain
                or not validate_skill_infoflow(sk).get("valid", False)
                or check_granularity_alignment(sk)
            ):
                continue
            it = sk.granularity.action_intent
            ent = by_intent.setdefault(
                it,
                {"action_intent": it, "slots": {}, "levels": set(), "description": sk.description[:160],
                 "end_state": sk.postcondition_O[:160], "n_skills": 0},
            )
            ent["n_skills"] += 1
            ent["levels"].add(sk.level)
            if sk.level >= 1:
                ent["description"] = sk.description[:160]
            for sname, vs in sk.granularity.variables.items():
                if vs.level == "concrete" and (is_placeholder_slot_value(vs.value) or is_ungrounded_runtime_slot_value(vs.value, vs.var_type)):
                    continue
                slot = ent["slots"].setdefault(sname, {"var_type": vs.var_type or "Any", "values": [], "range": ""})
                if vs.level == "range":
                    slot["range"] = vs.domain_desc
                    slot["values"].extend(vs.verified_values)
                elif vs.value:
                    slot["values"].append(vs.value)
        out = []
        for it, ent in sorted(by_intent.items()):
            slots = {}
            for sname, sv in ent["slots"].items():
                vals = list(dict.fromkeys(sv["values"]))[:6]
                slots[sname] = {"var_type": sv["var_type"], "known_values": vals, "range": sv["range"]}
            out.append(
                {
                    "action_intent": it,
                    "typed_slots": slots,
                    "has_L1": 1 in ent["levels"],
                    "n_skills": ent["n_skills"],
                    "description": ent["description"],
                    "end_state": ent.get("end_state", ""),
                }
            )
        return out

    def find_schema(self, env_domain: str, action_intent: str) -> Optional[Dict[str, Any]]:
        for ent in self.operation_catalog(env_domain):
            if ent["action_intent"] == action_intent:
                return ent
        return None

    def same_intent_l0(self, skill: SkillNode) -> List[SkillNode]:
        """同环境、同意图、槽位类型一致的其它已验证 L0（向上抽象的天然范围内实例）。"""
        out = []
        for sk in self.skills.values():
            if sk.skill_id == skill.skill_id or sk.level != 0 or not sk.replay_verified:
                continue
            g, h = sk.granularity, skill.granularity
            if g.env_domain != h.env_domain or g.action_intent != h.action_intent:
                continue
            if set(g.variables.keys()) != set(h.variables.keys()):
                continue
            if all(g.variables[k].normalized_type() == h.variables[k].normalized_type() for k in g.variables):
                out.append(sk)
        return out

    def is_covered_by_l1(self, skill: SkillNode) -> bool:
        for sk in self.skills.values():
            if sk.level >= 1 and sk.replay_verified and compare_granularity(sk.granularity, skill.granularity)["relation"] in ("EQUAL", "SUBSUMES"):
                return True
        return False

    def retract(self, task_id: str, from_stage_idx: int) -> List[str]:
        """方法二判定更早阶段有缺陷时，撤回本题从该阶段起入库的 L0（防止错误技能留在库里）。"""
        gone = [
            sid for sid, sk in self.skills.items()
            if sk.level == 0 and sk.source_task_id == task_id and sk.source_stage_idx >= from_stage_idx
        ]
        for sid in gone:
            del self.skills[sid]
        return gone

    def to_dict(self) -> Dict[str, Any]:
        return {
            "count": len(self.skills),
            "l0_count": sum(1 for s in self.skills.values() if s.level == 0),
            "l1_count": sum(1 for s in self.skills.values() if s.level >= 1),
            "skills": [s.to_dict() for s in self.skills.values()],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.skills.clear()
        for item in (data or {}).get("skills") or []:
            sk = SkillNode.from_dict(item)
            if sk.skill_id:
                self.skills[sk.skill_id] = sk


def _norm_txt(x: str) -> str:
    """格式无关的归一化：小写，只保留字母数字和 : . - ，其余（引号、括号、逗号、换行）视为空格。"""
    t = str(x or "").replace("\\n", " ").replace("\\t", " ").replace('\\"', '"')
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9:.\-]+", " ", t.lower())).strip()


def _quote_step_idx(quote: str, steps: List[StepRecord]) -> Optional[int]:
    """引用片段（允许以 ... 分段）第一次真实出现在哪一步的观测里（忽略引号/括号及 'Observation:' 标签头）；找不到返回 None。"""
    cleaned = re.sub(r'^\s*["\']?\s*(?:step\s+\d+[^:\n]*:\s*)?(?:observation\s*:\s*)', "", str(quote or ""), flags=re.I)
    raw_pieces = re.split(r"\.\.\.|…", cleaned)
    pieces = [p for p in (_norm_txt(x) for x in raw_pieces) if len(p) >= 3]
    if not pieces:
        return None
    for s in steps:
        o = _norm_txt(s.observation)
        if all(p in o for p in pieces):
            return s.step_idx
    return None


def _quote_in_observations(quote: str, steps: List[StepRecord]) -> bool:
    """确定性证据核对：引用必须真实出现在某一步的观测里。"""
    return _quote_step_idx(quote, steps) is not None


def verify_subtask_completion(
    subtask: SubtaskSpec,
    subtask_steps: List[StepRecord],
    llm: LLMClient,
    task_instruction: str = "",
    initial_obs: str = "",
    seed: int = 42,
) -> Tuple[bool, str, str]:
    """逐条可追溯的阶段核验：智能体把后置条件拆成原子要求并逐条引用观测原文；
    代码只做一件确定性检查——引用必须真实出现在观测里。全部要求满足且有真实证据才算通过。"""
    ok, ev, gap, _ = verify_stage_with_anchor(subtask, subtask_steps, llm, task_instruction, initial_obs, seed)
    return ok, ev, gap


def verify_stage_with_anchor(
    subtask: SubtaskSpec,
    subtask_steps: List[StepRecord],
    llm: LLMClient,
    task_instruction: str = "",
    initial_obs: str = "",
    seed: int = 42,
    anchor_from_step: int = 0,
) -> Tuple[bool, str, str, Optional[int]]:
    """同上，并返回证据锚点：每条已满足要求的证据最早出现的步（只看 >= anchor_from_step 的步，
    更早的证据视为阶段开始前就已成立），锚点 = 各要求锚点的最大值，即该阶段在轨迹中真正完成的那一步。"""
    if not subtask_steps:
        return False, "", "No actions executed in this subtask yet.", None
    trace_txt = format_steps_with_budget(subtask_steps, llm=None, max_tokens_budget=9000, keep_recent_verbatim=8)
    task_hdr = f"OVERALL TASK:\n{task_instruction}\n\n" if task_instruction else ""
    init_hdr = f"INITIAL OBSERVATION (ground truth context):\n{initial_obs[:1500]}\n\n" if initial_obs else ""
    user_p = (
        f"{task_hdr}"
        f"{init_hdr}"
        f"ACTIVE SUBTASK ({subtask.name}):\n"
        f"  Goal: {subtask.goal}\n"
        f"  Expected Postcondition (O): {subtask.postcondition_O}\n"
        f"  Verification Criteria (J): {subtask.verification_criteria_J}\n\n"
        f"EXECUTED STEPS SO FAR (earlier-stage steps are included as context; judge only the ACTIVE SUBTASK):\n{trace_txt}\n\n"
        "Split the postcondition into atomic requirements and check each one against the observations, quoting exact observation text. Output ONLY the JSON object."
    )
    res = llm.chat_json(
        SUBTASK_VERIFIER_SYSTEM,
        user_p,
        required_keys=["checks", "target_fabricated", "verified"],
        max_tokens=900,
        temperature=0.0,
        seed=seed,
    )
    checks = [c for c in (res.get("checks") or []) if isinstance(c, dict)]
    gap = str(res.get("gap") or "").strip()
    ev = str(res.get("evidence") or "").strip()
    if not checks:
        return False, "", gap or "Verifier produced no requirement checks.", None
    unmet: List[str] = []
    if bool(res.get("target_fabricated", False)):
        unmet.append("Target entity was newly created/fabricated during execution instead of locating/modifying the pre-existing entity required by OVERALL TASK")
    quotes_ok: List[str] = []
    anchors: List[int] = []
    later_steps = [x for x in subtask_steps if x.step_idx >= anchor_from_step]
    for c in checks:
        req = str(c.get("requirement") or "").strip()
        qs = c.get("evidence_quotes")
        if not isinstance(qs, list):
            qs = [c.get("evidence_quote")] if c.get("evidence_quote") else []
        qs = [str(q) for q in qs if str(q or "").strip()]
        if not bool(c.get("met", False)):
            unmet.append(req)
            continue
        found = [q for q in qs if _quote_in_observations(q, subtask_steps)]
        if not found:
            unmet.append(f"{req} (quoted evidence not found in any observation)")
            continue
        if str(c.get("kind") or "").lower() == "value":
            raw_rv = str(c.get("required_value") or "")
            rv = _norm_txt(raw_rv)
            joined_found = " ".join(_norm_txt(q) for q in found)
            val_ok = bool(rv) and any(rv in _norm_txt(q) for q in found)
            if not val_ok and "," in raw_rv:
                lits = re.findall(r"\d[\d:.\-a-z]*", rv)
                val_ok = bool(lits) and all(lit in joined_found for lit in lits)
            if not val_ok:
                comp = str(c.get("computation") or "").strip()
                unmet.append(f"{req} (required value '{c.get('required_value')}' [{comp}] does not appear in the observed evidence {qs[-1][:80]!r})")
                continue
        quotes_ok.extend(found)
        idxs = [i for i in (_quote_step_idx(q, later_steps) for q in found) if i is not None]
        anchors.append(min(idxs) if idxs else anchor_from_step - 1)
    if unmet:
        return False, "", (gap + " | " if gap else "") + "Unmet: " + "; ".join(unmet)[:700], None
    return True, (ev or " | ".join(quotes_ok))[:400], "", (max(anchors) if anchors else None)


def realign_spans_after_early_win(
    plan: TaskPlan,
    steps: List[StepRecord],
    spans: List[SubtaskSpan],
    win_stage_idx: int,
    llm: LLMClient,
    initial_obs: str = "",
    seed: int = 42,
) -> List[SubtaskSpan]:
    """环境在非末阶段就判定通关时（执行者一口气做完了后面阶段的工作），按证据锚点把该段轨迹重新切分给各阶段：
    阶段 s 的核验证据最早全部成立的那一步就是它的结束步；拿不出观测证据的阶段如实标为未核验（不入库、需单独攻克）。
    末阶段以环境通关为准，拿到剩余的步。"""
    head = [sp for sp in spans if sp.subtask_idx < win_stage_idx]
    win_sp = next((sp for sp in spans if sp.subtask_idx == win_stage_idx), None)
    if win_sp is None:
        return spans
    cursor = win_sp.t_start
    last_step = steps[-1].step_idx if steps else 0
    new_spans: List[SubtaskSpan] = list(head)
    for st in plan.subtasks:
        if st.subtask_idx < win_stage_idx:
            continue
        if st.is_final or st.subtask_idx == plan.subtasks[-1].subtask_idx:
            new_spans.append(SubtaskSpan(subtask_idx=st.subtask_idx, subtask_name=st.name, t_start=cursor, t_end=last_step,
                                         achieved=True, evidence=(steps[-1].observation[:400] if steps else "")))
            break
        ok, ev, gap, anchor = verify_stage_with_anchor(
            st, steps, llm, task_instruction=plan.task_instruction, initial_obs=initial_obs,
            seed=seed + 31 * (st.subtask_idx + 1), anchor_from_step=cursor,
        )
        if ok and anchor is not None:
            end = max(cursor - 1, min(anchor, last_step))
            new_spans.append(SubtaskSpan(subtask_idx=st.subtask_idx, subtask_name=st.name, t_start=cursor, t_end=end,
                                         achieved=True, evidence=ev))
            cursor = end + 1
        else:
            new_spans.append(SubtaskSpan(subtask_idx=st.subtask_idx, subtask_name=st.name, t_start=cursor, t_end=cursor - 1,
                                         achieved=False, evidence="",
                                         gap="The episode was won, but the observations show no evidence that this stage's postcondition was achieved: "
                                             + (gap or "")[:400]))
    # 同步每一步的阶段归属
    for sp in new_spans:
        if sp.subtask_idx < win_stage_idx:
            continue
        for x in steps:
            if sp.t_start <= x.step_idx <= sp.t_end and not x.prefix_replayed:
                x.subtask_idx = sp.subtask_idx
    return new_spans


def _build_task_flow_board(
    plan: TaskPlan,
    current_idx: int,
    completed_evidence: Dict[int, str],
    bound_by_idx: Dict[int, Optional[SkillNode]],
    repair_diag: Optional[Method2Diagnosis] = None,
    accumulated_rules: Optional[List[SkillGotcha]] = None,
    accumulated_discoveries: Optional[List[str]] = None,
) -> str:
    """构造人类项目清单式的【长程任务流图看板 (Task Flow Board)】，训练期与测试期统一格式、压缩时永久置顶。"""
    lines = ["=== [TASK FLOW BOARD] (Follow this connected workflow step by step) ==="]
    for s in plan.subtasks:
        i = s.subtask_idx
        if i < current_idx:
            if i in completed_evidence:
                ev = completed_evidence[i].replace("\n", " ")[:120]
                lines.append(f"  [DONE]   Stage {i + 1}/{len(plan.subtasks)} {s.name} | Confirmed: {ev}")
            else:
                lines.append(f"  [PREV-UNCONFIRMED] Stage {i + 1}/{len(plan.subtasks)} {s.name} (verify/finish if still incomplete)")
        elif i == current_idx:
            lines.append(f"  >>> [ACTIVE] Stage {i + 1}/{len(plan.subtasks)} {s.name}")
            lines.append(f"      Goal: {s.goal}")
            lines.append(f"      Target Output (O): {s.postcondition_O}")
            lines.append(f"      Verify Check (J): {s.verification_criteria_J}")
            if not s.is_final:
                lines.append("      Stage Scope: Intermediate stage — achieve and inspect/print Target Output (O) only; do NOT submit final task completion until the final stage.")
        else:
            lines.append(f"  [NEXT]   Stage {i + 1}/{len(plan.subtasks)} {s.name} — {s.goal[:110]}")

    cur_sub = plan.subtasks[current_idx]
    bound_skill = bound_by_idx.get(current_idx)
    if bound_skill is not None:
        bindings = {k: v.value for k, v in cur_sub.granularity.variables.items() if v.value}
        lines.append("")
        lines.append(bound_skill.render_for_actor(concrete_bindings=bindings))
    if accumulated_discoveries:
        lines.append("")
        lines.append("=== ACCUMULATED VERIFIED DISCOVERIES ON THIS TASK (Observed syntax/locations/facts — reuse directly) ===")
        for d in accumulated_discoveries[-10:]:
            lines.append(f"  - {d[:200]}")
    if accumulated_rules:
        lines.append("")
        lines.append("=== ACCUMULATED VERIFIED RULES LEARNED SO FAR ON THIS TASK (Do NOT repeat solved traps) ===")
        for g in accumulated_rules[-8:]:
            lines.append(f"  - When {g.trigger}: {g.rule}")
    if repair_diag is not None and repair_diag.failed_subtask_idx <= current_idx:
        lines.append("")
        lines.append(repair_diag.render_for_retry())
    return "\n".join(lines)


def _compress_conversation_if_needed(
    messages: List[Dict[str, str]],
    steps: List[StepRecord],
    llm: LLMClient,
    max_input_tokens: int = 12000,
    keep_initial_turns: int = 2,
    keep_recent_pairs: int = 4,
    active_flow_board: str = "",
) -> List[Dict[str, str]]:
    """早触发防 9B 注意力模糊压缩：超过 12K 估算 token 时将更早步压为无提示 5 栏客观事实卡并保留最近 4 轮原文 + 永久置顶流图看板（压后回落至 ~5K，单轮最多触发 1-2 次）！"""
    if estimate_messages_tokens(messages) <= max_input_tokens:
        return messages
    if len(messages) <= keep_initial_turns + keep_recent_pairs * 2:
        return messages
    head = messages[:keep_initial_turns]
    tail = messages[-(keep_recent_pairs * 2) :]
    older_steps = steps[:-keep_recent_pairs] if len(steps) > keep_recent_pairs else []
    summary_txt = format_steps_with_budget(older_steps, llm=llm, max_tokens_budget=2200, keep_recent_verbatim=1)
    body = f"[OBJECTIVE FACT CARD OF EARLIER STEPS (facts only — zero hints)]\n{summary_txt}"
    if active_flow_board and active_flow_board.strip():
        body += f"\n\n[PINNED TASK FLOW BOARD & ACTIVE GUIDANCE]\n{active_flow_board.strip()}"
    compressed_msg = {"role": "user", "content": body}
    return head + [compressed_msg] + tail



def _stage_step_cap(env: BaseEnvAdapter, plan: TaskPlan, st: SubtaskSpec, step_idx: int) -> int:
    """非末阶段的软步数窗口：按剩余阶段均分剩余步数并留足探索裕度（末阶段用完剩余步数）。"""
    if st.is_final:
        return env.max_steps - step_idx
    rem_stages = max(1, len(plan.subtasks) - st.subtask_idx)
    cap = max(8, (env.max_steps - step_idx) // rem_stages + 5)
    return min(cap, max(8, env.max_steps - step_idx - 2))


def execute_plan_step_by_step(
    env: BaseEnvAdapter,
    plan: TaskPlan,
    llm: LLMClient,
    library: Optional[SkillLibrary] = None,
    override_skills_by_subtask: Optional[Dict[int, SkillNode]] = None,
    repair_diag: Optional[Method2Diagnosis] = None,
    accumulated_rules: Optional[List[SkillGotcha]] = None,
    accumulated_discoveries: Optional[List[str]] = None,
    prefix_actions: Optional[Dict[int, List[str]]] = None,
    prefix_evidence: Optional[Dict[int, str]] = None,
    start_stage_idx: int = 0,
    stop_after_subtask_idx: Optional[int] = None,
    is_replay_verification: bool = False,
    allow_early_stop_on_stage_fail: bool = False,
    temperature: float = 0.0,
    seed: int = 42,
) -> EpisodeTrace:
    """统一的长程任务流图执行引擎（训练逐阶段攻克、零提示单阶段回放、冻结 pass@1 测试共用）。

    - 阶段 < start_stage_idx：确定性重放已核验前缀动作（不调用模型、不再核验），只用于恢复环境状态；
    - 阶段 start_stage_idx .. stop_after_subtask_idx：模型按任务流看板逐阶段执行，非末阶段由独立核验器按观测确认；
    - is_replay_verification=True：零提示模式，严禁注入方法二修复提示或累积规则/发现（允许状态恢复前缀）；
    - 冻结 pass@1 测试：start_stage_idx=0、无前缀、无方法二、无累积规则/发现、跑完整条流程。
    """
    if is_replay_verification:
        assert repair_diag is None and not accumulated_rules and not accumulated_discoveries, "零提示回放/冻结测试严禁注入 Method 2 修复提示或任务规则/发现！"

    t0 = os.times().elapsed
    usage_start = llm.usage.snapshot()
    prefix_actions = prefix_actions or {}
    prefix_evidence = prefix_evidence or {}

    init_obs, info = env.reset()
    steps: List[StepRecord] = []
    spans: List[SubtaskSpan] = []
    completed_evidence: Dict[int, str] = {}
    step_idx = 0
    done = bool(info.get("done", False))
    won = bool(info.get("won", False))
    score = float(info.get("score", 0.0))
    prefix_broken = False

    # 为任务流图每个节点按严格粒度匹配已验证技能（宁缺毋滥，不合拍绝不强绑）
    _syn_guide = env.syntax_guide()
    bound_by_idx: Dict[int, Optional[SkillNode]] = {}
    for st in plan.subtasks:
        if override_skills_by_subtask and st.subtask_idx in override_skills_by_subtask:
            bound_by_idx[st.subtask_idx] = override_skills_by_subtask[st.subtask_idx]
        elif library is not None:
            bound_by_idx[st.subtask_idx] = library.match_for_subtask(
                st, llm=llm, task_instruction=plan.task_instruction, env_syntax=_syn_guide, seed=seed,
            )
        else:
            bound_by_idx[st.subtask_idx] = None

    messages = env.build_initial_messages(
        extra_guidance=_build_task_flow_board(plan, start_stage_idx, dict(prefix_evidence), bound_by_idx, repair_diag, accumulated_rules, accumulated_discoveries),
        subtask_mode=True,
    )
    initial_msg_count = len(messages)
    max_actor_tokens = 900 if env.env_domain == "appworld" else 280

    # ---------- 1. 确定性重放已核验前缀（恢复状态） ----------
    for st in plan.subtasks:
        if st.subtask_idx >= start_stage_idx:
            break
        t_start = step_idx + 1
        for pa in prefix_actions.get(st.subtask_idx, []):
            if done or step_idx >= env.max_steps:
                prefix_broken = True
                break
            obs, info = env.step(pa)
            step_idx += 1
            done = bool(info.get("done", False))
            won = bool(info.get("won", False))
            score = float(info.get("score", 0.0))
            steps.append(
                StepRecord(step_idx=step_idx, subtask_idx=st.subtask_idx, raw_response=pa, action=pa,
                           observation=obs, done=done, score=score, prefix_replayed=True)
            )
            asst_txt = pa if env.env_domain == "appworld" else f"Thought: Continue the verified workflow.\nAction: {pa}"
            messages.append({"role": "assistant", "content": asst_txt})
            messages.append({"role": "user", "content": env.format_observation_turn(obs)})
        ev = prefix_evidence.get(st.subtask_idx, "verified earlier")
        completed_evidence[st.subtask_idx] = ev
        spans.append(SubtaskSpan(subtask_idx=st.subtask_idx, subtask_name=st.name, t_start=t_start, t_end=step_idx,
                                 achieved=not prefix_broken, evidence=ev,
                                 bound_skill_id=(bound_by_idx.get(st.subtask_idx).skill_id if bound_by_idx.get(st.subtask_idx) else None)))
        if prefix_broken:
            break
    if done and not won:
        prefix_broken = True

    # ---------- 2. 模型按流程逐阶段执行 ----------
    if not prefix_broken:
        for st in plan.subtasks:
            if st.subtask_idx < start_stage_idx:
                continue
            if done or step_idx >= env.max_steps:
                break
            t_start = step_idx + 1
            sub_steps: List[StepRecord] = []
            bound_sk = bound_by_idx.get(st.subtask_idx)
            active_board = _build_task_flow_board(plan, st.subtask_idx, completed_evidence, bound_by_idx, repair_diag, accumulated_rules, accumulated_discoveries)
            if st.subtask_idx > start_stage_idx or start_stage_idx > 0:
                note = f"[FLOW] Now working on Stage {st.subtask_idx + 1}.\n{active_board}"
                if messages and messages[-1]["role"] == "user":
                    messages[-1]["content"] = messages[-1]["content"] + "\n\n" + note
                else:
                    messages.append({"role": "user", "content": note})

            subtask_achieved = False
            subtask_evidence = ""
            subtask_gap = ""
            steps_in_sub = 0
            sub_step_cap = _stage_step_cap(env, plan, st, step_idx)

            while step_idx < env.max_steps and steps_in_sub < sub_step_cap and not done:
                messages = _compress_conversation_if_needed(
                    messages, steps, llm=llm, max_input_tokens=12000,
                    keep_initial_turns=initial_msg_count, keep_recent_pairs=4, active_flow_board=active_board,
                )
                raw_resp, finish_reason = llm.chat(messages, max_tokens=max_actor_tokens, temperature=temperature, seed=seed + step_idx)
                if finish_reason == "length":
                    raw_resp, finish_reason = llm.chat(
                        messages, max_tokens=1400 if env.env_domain == "appworld" else 560,
                        temperature=temperature, seed=seed + step_idx,
                    )
                action, done_claimed = env.parse_actor_output(raw_resp, subtask_mode=True)
                fmt_retry = 0
                while action is None and fmt_retry < 2:
                    fmt_retry += 1
                    fix_msgs = messages + [
                        {"role": "assistant", "content": raw_resp[:400] if raw_resp else "(empty)"},
                        {"role": "user", "content": env.format_retry_prompt(fmt_retry)},
                    ]
                    raw_resp, _ = llm.chat(fix_msgs, max_tokens=max_actor_tokens, temperature=0.0, seed=seed + step_idx + 100 * fmt_retry)
                    action, done_claimed = env.parse_actor_output(raw_resp, subtask_mode=True)
                if action is None:
                    subtask_gap = "Model failed to output a parseable action."
                    break

                guard_note = ""
                if (not st.is_final) and (stop_after_subtask_idx is not None):
                    action, guard_note = env.guard_non_final_stage_action(action)

                obs, info = env.step(action)
                step_idx += 1
                steps_in_sub += 1
                done = bool(info.get("done", False))
                won = bool(info.get("won", False))
                score = float(info.get("score", 0.0))
                rec = StepRecord(step_idx=step_idx, subtask_idx=st.subtask_idx, raw_response=raw_resp, action=action,
                                 observation=obs, done=done, score=score, subtask_done_claimed=done_claimed)
                steps.append(rec)
                sub_steps.append(rec)
                messages.append({"role": "assistant", "content": raw_resp})

                if done:
                    messages.append({"role": "user", "content": env.format_observation_turn(obs)})
                    if won:
                        subtask_achieved = True
                        subtask_evidence = obs[:400]
                        completed_evidence[st.subtask_idx] = subtask_evidence
                    else:
                        subtask_gap = f"Environment terminated without winning (score={score})."
                    break

                # 原地打转检测（通用）：同一动作 + 同一观测连续重复
                rep = 1
                for prev in reversed(sub_steps[:-1]):
                    if prev.action.strip() == action.strip() and prev.observation.strip() == obs.strip():
                        rep += 1
                    else:
                        break
                if rep >= 5:
                    messages.append({"role": "user", "content": env.format_observation_turn(obs)})
                    subtask_gap = f"Stalled: the same action produced the same observation {rep} times in a row ('{action.strip()[:80]}')."
                    break
                stall_note = (
                    f"[FLOW] The last {rep} actions were identical and produced identical observations. "
                    "Re-check the ACTIVE stage target on the TASK FLOW BOARD and choose a different action."
                ) if rep >= 3 else ""

                # 非末阶段：每 2 个有效步由独立核验器依据全部观测判断是否达成（报错步不触发核验）
                if not st.is_final and not env.is_error_observation(obs):
                    clean_cnt = sum(1 for x in sub_steps if not env.is_error_observation(x.observation))
                    if done_claimed or (clean_cnt >= 2 and clean_cnt % 2 == 0):
                        ok_v, ev_v, gap_v = verify_subtask_completion(
                            st, steps, llm, task_instruction=plan.task_instruction, initial_obs=init_obs, seed=seed + step_idx
                        )
                        if ok_v:
                            subtask_achieved = True
                            subtask_evidence = ev_v
                            completed_evidence[st.subtask_idx] = ev_v
                            messages.append({
                                "role": "user",
                                "content": env.format_observation_turn(
                                    obs, f"[FLOW PROGRESS: Stage {st.subtask_idx + 1} ({st.name}) VERIFIED COMPLETE — {ev_v[:180]}]"
                                ),
                            })
                            break
                        subtask_gap = gap_v
                note_parts = [x for x in (guard_note, stall_note) if x]
                messages.append({"role": "user", "content": env.format_observation_turn(obs, "\n".join(note_parts))})

            if (not st.is_final) and (not subtask_achieved) and (not done) and sub_steps:
                ok_v, ev_v, gap_v = verify_subtask_completion(
                    st, steps, llm, task_instruction=plan.task_instruction, initial_obs=init_obs, seed=seed + step_idx
                )
                if ok_v:
                    subtask_achieved = True
                    subtask_evidence = ev_v
                    completed_evidence[st.subtask_idx] = ev_v
                else:
                    subtask_gap = gap_v or subtask_gap or "Stage step budget reached before postcondition O was verified."

            spans.append(SubtaskSpan(subtask_idx=st.subtask_idx, subtask_name=st.name, t_start=t_start, t_end=step_idx,
                                     achieved=subtask_achieved, evidence=subtask_evidence, gap=subtask_gap,
                                     bound_skill_id=bound_sk.skill_id if bound_sk else None))
            if stop_after_subtask_idx is not None and st.subtask_idx >= stop_after_subtask_idx:
                break
            if (not subtask_achieved) and allow_early_stop_on_stage_fail:
                break

    # 非末阶段即通关：按证据锚点重新切分各阶段（只对模型执行段；不改变通关结果）
    if won and spans:
        last_sp = spans[-1]
        last_st = next((x for x in plan.subtasks if x.subtask_idx == last_sp.subtask_idx), None)
        if last_st is not None and not last_st.is_final and last_sp.subtask_idx >= start_stage_idx:
            spans = realign_spans_after_early_win(plan, steps, spans, last_sp.subtask_idx, llm, initial_obs=init_obs, seed=seed)

    diff = llm.usage.diff_since(usage_start)
    return EpisodeTrace(
        task_id=env.task_id,
        env_domain=env.env_domain,
        task_instruction=env.task_instruction,
        initial_obs=init_obs,
        steps=steps,
        subtask_spans=spans,
        won=won,
        score=score,
        total_steps=step_idx,
        llm_calls=diff["calls"],
        prompt_tokens=diff["prompt_tokens"],
        completion_tokens=diff["completion_tokens"],
        wall_sec=max(0.0, os.times().elapsed - t0),
        meta={
            "is_replay_verification": is_replay_verification,
            "start_stage_idx": start_stage_idx,
            "stop_after_subtask_idx": stop_after_subtask_idx,
            "prefix_broken": prefix_broken,
            "bound_skills": {str(k): v.skill_id for k, v in bound_by_idx.items() if v is not None},
        },
    )
