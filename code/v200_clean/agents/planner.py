"""Agent 1 (层级任务规划与变量化子任务拆分) + Agent 2 (纯智能体前后串链与完备性核验)。

零补丁程序：规划与串链核验完全由职责清晰的独立智能体分工完成，产出标准子技能目录。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from v200_clean.core.llm import LLMClient
from v200_clean.core.prompts import PLAN_VERIFIER_SYSTEM, PLANNER_SYSTEM
from v200_clean.core.schemas import (
    _canonical_type_group,
    compare_granularity,
    GranularitySignature,
    is_placeholder_slot_value,
    is_ungrounded_runtime_slot_value,
    SubtaskSpec,
    TaskPlan,
    VariableSpec,
)
from v200_clean.envs.base import BaseEnvAdapter


def _slug(s: str, default: str = "subtask") -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", str(s or "").strip().lower()).strip("-")
    return clean[:48] or default


def _snake(s: str, default: str = "execute_subtask") -> str:
    clean = re.sub(r"[^a-z0-9]+", "_", str(s or "").strip().lower()).strip("_")
    return clean[:48] or default


def _parse_subtasks(raw_list: List[Dict[str, Any]], env_domain: str, task_instruction: str) -> List[SubtaskSpec]:
    subtasks: List[SubtaskSpec] = []
    for idx, item in enumerate(raw_list or []):
        if not isinstance(item, dict):
            continue
        g_raw = item.get("granularity") if isinstance(item.get("granularity"), dict) else {}
        intent = _snake(g_raw.get("action_intent") or item.get("name") or f"stage_{idx}")
        vars_map: Dict[str, VariableSpec] = {}
        raw_vars = g_raw.get("variables") if isinstance(g_raw.get("variables"), dict) else {}
        for slot_k, v_obj in raw_vars.items():
            sk = _snake(slot_k, "slot")
            if isinstance(v_obj, dict):
                val = str(v_obj.get("value") or "").strip()
                dom = str(v_obj.get("domain_desc") or "").strip()
                vtype = str(v_obj.get("var_type") or "Any").strip() or "Any"
            else:
                val = str(v_obj or "").strip()
                dom = ""
                vtype = "Any"
            if val.lower() not in {"conditional", "dynamic", "varies", "depends", "tbd"} and is_placeholder_slot_value(val):
                continue
            vars_map[sk] = VariableSpec(
                slot=sk,
                value=val,
                level="concrete",
                domain_desc=dom,
                verified_values=[val],
                var_type=vtype,
            )
        raw_out = item.get("outputs") if isinstance(item.get("outputs"), dict) else {}
        out_map = {str(k).strip(): str(v).strip() for k, v in raw_out.items() if str(k).strip()}
        for ok_k in list(out_map.keys()):
            ok_s = _snake(ok_k, "")
            if ok_s in vars_map and str(vars_map[ok_s].value or "").strip().lower() not in (task_instruction or "").lower():
                vars_map.pop(ok_s, None)
        gran = GranularitySignature(
            action_intent=intent,
            env_domain=env_domain,
            variables=vars_map,
        )
        subtasks.append(
            SubtaskSpec(
                subtask_idx=idx,
                name=_slug(item.get("name") or intent, f"stage-{idx}"),
                goal=str(item.get("goal") or "").strip() or f"Complete stage {idx}",
                granularity=gran,
                precondition_I=str(item.get("precondition_I") or "Initial environment state").strip(),
                postcondition_O=str(item.get("postcondition_O") or "").strip(),
                verification_criteria_J=str(item.get("verification_criteria_J") or "").strip(),
                is_final=False,
                outputs=out_map,
            )
        )

    if not subtasks:
        subtasks = [
            SubtaskSpec(
                subtask_idx=0,
                name="complete-task",
                goal=task_instruction[:200],
                granularity=GranularitySignature(action_intent="complete_task", env_domain=env_domain, variables={}),
                precondition_I="Initial environment state",
                postcondition_O="All task requirements satisfied",
                verification_criteria_J="Environment confirms task completion",
                is_final=True,
            )
        ]
    else:
        for i, st in enumerate(subtasks):
            st.subtask_idx = i
            st.is_final = (i == len(subtasks) - 1)
    return subtasks


def _structural_plan_issues(
    subtasks: List[SubtaskSpec],
    task_text: str,
    init_obs: str,
    catalog_by_intent: Dict[str, Dict[str, Any]] | None = None,
) -> List[str]:
    """确定性结构检查（零领域词）：
    1. 地点接地：若某阶段把某个物体放在某个地点，任务原文的同一句或初始观测（当前所在地点且可见该物体）必须支持；
    2. 词表签名一致：若某阶段复用词表已有意图，其槽位集合必须与该意图一致（若任务未给出其中某个槽位，应声明不带该槽位的新意图）；
    3. 同一计划中出现两个粒度完全相同的阶段，说明有阶段被错标或重复。"""
    issues: List[str] = []
    sentences = [x.strip().lower() for x in re.split(r"[.!?\n]", task_text or "") if x.strip()]
    obs_low = (init_obs or "").lower()
    task_low = (task_text or "").lower()
    cat = catalog_by_intent or {}
    for st in subtasks:
        intent_low = st.granularity.action_intent.lower()
        if "from now" not in task_low:
            stage_blob = " ".join([st.goal, st.postcondition_O] + [str(v.value or "") for v in st.granularity.variables.values()]).lower()
            if any(p in stage_blob for p in ("current_time +", "current_time -", "current time +", "current time -", "now +", "now -")):
                issues.append(
                    f"stage {st.subtask_idx} computes relative to wall-clock 'current_time', but OVERALL TASK does not say 'from now'; "
                    "put only the bare offset in granularity.variables and define postcondition_O relative to the target entity's OWN pre-existing stored value"
                )
        if not st.granularity.variables:
            issues.append(
                f"stage {st.subtask_idx} ('{st.granularity.action_intent}()') has empty granularity.variables; "
                "extract the concrete target entity/app/parameter into variables and keep action_intent generic"
            )
        for sname, vs in st.granularity.variables.items():
            v_str = str(vs.value or "").strip()
            if v_str.lower() in {"conditional", "dynamic", "varies", "depends", "tbd"}:
                issues.append(
                    f"stage {st.subtask_idx} slot '{sname}' has vague placeholder value '{v_str}'; "
                    "declare separate concrete slots for EVERY task-specified target/branch destination (e.g. both branch containers)"
                )
                continue
            if is_ungrounded_runtime_slot_value(v_str, vs.var_type):
                issues.append(
                    f"stage {st.subtask_idx} slot '{sname}:{vs.var_type}' has runtime-derived description '{v_str}' instead of a static task-given constant; "
                    f"REMOVE '{sname}' from granularity.variables completely (do NOT invent a dummy 0/0.0!), put only static constants stated in OVERALL TASK / INITIAL OBSERVATION in granularity.variables, "
                    "and declare runtime-discovered IDs/amounts in `outputs` -> `precondition_I`"
                )
                continue
            if (
                vs.normalized_type() in {"number", "integer", "int", "float"}
                and re.fullmatch(r"[-+]?0+(?:\.0+)?", v_str)
                and not re.search(r"(?<![0-9.])0+(?:\.0+)?(?![0-9])", task_low)
                and "zero" not in task_low
            ):
                issues.append(
                    f"stage {st.subtask_idx} numeric slot '{sname}' uses dummy value '{v_str}' not present in OVERALL TASK or INITIAL OBSERVATION; "
                    f"REMOVE '{sname}' from granularity.variables completely if its value is discovered at runtime (declare it in `outputs` instead)"
                )
                continue
            words = [w for w in re.split(r"[^a-z0-9]+", v_str.lower()) if w]
            full_tok = "_".join(words)
            tail2_tok = "_".join(words[-2:]) if len(words) >= 2 else ""
            if (len(full_tok) >= 3 and full_tok in intent_low) or (len(tail2_tok) >= 4 and tail2_tok in intent_low):
                issues.append(
                    f"stage {st.subtask_idx} action_intent '{st.granularity.action_intent}' contains concrete value '{v_str}'; "
                    "use a generic action_intent without specific task values"
                )
            if len(words) >= 2:
                sname_toks = set(sname.lower().split("_"))
                for mod_w in words[:-1]:
                    if len(mod_w) >= 3 and mod_w not in {"the", "all", "unknown", "target", "any", "except", "other", "last"} and mod_w in sname_toks:
                        issues.append(
                            f"stage {st.subtask_idx} slot name '{sname}' embeds concrete value word '{mod_w}' from '{v_str}'; "
                            "name slots by generic role (e.g., high_container / low_container) so sibling tasks with different values share the same slot name"
                        )
                        break
        places = [v.value for v in st.granularity.variables.values() if _canonical_type_group(v.var_type) == "location" and v.value]
        objs = [v.value for v in st.granularity.variables.values() if _canonical_type_group(v.var_type) == "entity" and v.value]
        for pl in places:
            pl_l = pl.lower()
            for ob in objs:
                ob_l = ob.lower()
                in_task = any(pl_l in sn and ob_l in sn for sn in sentences)
                in_obs = (f"called the {pl_l}" in obs_low) and (ob_l in obs_low)
                if not (in_task or in_obs):
                    issues.append(
                        f"stage {st.subtask_idx} assumes '{ob}' is at '{pl}', but neither the TASK nor the INITIAL OBSERVATION says so; "
                        f"do NOT guess a location — declare an operation that searches for '{ob}' without a Location slot"
                    )
        ent = cat.get(st.granularity.action_intent)
        if ent is not None:
            exp_slots = set(ent["typed_slots"].keys())
            got_slots = set(st.granularity.variables.keys())
            if exp_slots != got_slots:
                issues.append(
                    f"stage {st.subtask_idx} uses catalog intent '{st.granularity.action_intent}' expecting slots {sorted(exp_slots)}, "
                    f"but got {sorted(got_slots)}; if a required slot is unknown in this task, declare a distinct action_intent without that slot"
                )
    for i in range(len(subtasks)):
        for j in range(i + 1, len(subtasks)):
            if compare_granularity(subtasks[i].granularity, subtasks[j].granularity)["relation"] == "EQUAL":
                issues.append(
                    f"stages {i} and {j} have identical granularity ({subtasks[i].granularity.compact_str()}); "
                    "they perform different work, so at least one action_intent/slot set is mislabeled"
                )
    return issues


def _strip_ungrounded_location_slots(
    subtasks: List[SubtaskSpec],
    task_text: str,
    init_obs: str,
    catalog_by_intent: Dict[str, Dict[str, Any]],
) -> None:
    """回退防污染兜底：若多轮修订后计划仍残留既不在任务原文也未在初始观测与目标实体共现的 Location 槽位，剥离该臆测槽位避免污染执行与 L0 签名。"""
    task_low = (task_text or "").lower()
    obs_low = (init_obs or "").lower()
    for st in subtasks:
        objs = [v.value.lower() for v in st.granularity.variables.values() if _canonical_type_group(v.var_type) == "entity" and v.value]
        if not objs:
            continue
        removed = False
        for sname, vs in list(st.granularity.variables.items()):
            if _canonical_type_group(vs.var_type) != "location" or not vs.value:
                continue
            pl_l = vs.value.lower()
            grounded = (pl_l in task_low) or any((f"called the {pl_l}" in obs_low) and (ob in obs_low) for ob in objs)
            if not grounded and len(st.granularity.variables) > 1:
                st.granularity.variables.pop(sname, None)
                removed = True
        if removed and st.granularity.action_intent in catalog_by_intent:
            base_it = re.sub(r"_(?:in_room|in_location|at_location)$", "", st.granularity.action_intent)
            st.granularity.action_intent = _snake(f"{base_it}_search")


def _conform_to_catalog(
    subtasks: List[SubtaskSpec],
    raw_list: List[Any],
    catalog_by_intent: Dict[str, Dict[str, Any]],
) -> None:
    """规划器选择复用已有操作且所需槽位均已提供时，按该操作的槽位名与类型对齐（若缺槽位则不强行抹掉，交结构检查提示）。"""
    for st, item in zip(subtasks, raw_list):
        if not isinstance(item, dict):
            continue
        reuse = str(item.get("reuse_intent") or "").strip()
        ent = catalog_by_intent.get(reuse) or catalog_by_intent.get(st.granularity.action_intent)
        if not ent:
            continue
        aligned: Dict[str, VariableSpec] = {}
        for sname, sdef in ent["typed_slots"].items():
            vs = st.granularity.variables.get(sname)
            if vs is None:
                continue
            vs.var_type = sdef.get("var_type") or vs.var_type
            aligned[sname] = vs
        if len(aligned) == len(ent["typed_slots"]) and aligned:
            st.granularity.action_intent = ent["action_intent"]
            st.granularity.variables = aligned


def build_and_verify_task_plan(
    env: BaseEnvAdapter,
    initial_obs: str,
    llm: LLMClient,
    max_revisions: int = 2,
    extra_constraint_note: str = "",
    library: Any = None,
    seed: int = 42,
) -> TaskPlan:
    """运行 Agent 1 (技能库感知层级规划拆分) -> Agent 2 (前后串链与需求逐条覆盖核验) 闭环。"""
    syntax = env.syntax_guide()
    obs_brief = initial_obs[:3500]
    revision_feedback = ""
    if extra_constraint_note:
        revision_feedback = f"Additional planning constraint:\n{extra_constraint_note}\n"

    # 技能库操作词表（L0 + L1 的意图名、带类型槽位、已知值/范围；不含任何步骤内容）：
    # 同一操作复用已有意图与槽位，是精确粒度可比较、跨题复用与低冗余的前提（全局关联约束）。
    catalog: List[Dict[str, Any]] = []
    if library is not None and hasattr(library, "operation_catalog"):
        catalog = library.operation_catalog(env.env_domain)
    lib_catalog_txt = ""
    if catalog:
        lines = []
        for ent in catalog[:40]:
            slot_s = "; ".join(
                f"{k}:{v['var_type']}" + (f" range={v['range']}" if v.get("range") else "") + (f" seen={v['known_values'][:4]}" if v.get("known_values") else "")
                for k, v in ent["typed_slots"].items()
            )
            lines.append(f"- {ent['action_intent']} ({'L1+L0' if ent['has_L1'] else 'L0'}) | slots: {slot_s} | end state: {ent.get('end_state', '')}")
        lib_catalog_txt = (
            "SKILL LIBRARY OPERATION CATALOG (existing verified operations). Reuse an entry (`reuse_intent`) ONLY when a stage "
            "performs the SAME core operation ending in the same kind of end state AND every slot of that entry has a known grounded "
            "value in OVERALL TASK or INITIAL OBSERVATION (never guess an unstated value just to fill a catalog slot!). "
            "If an operation or its known input slots differ, set `reuse_intent: null` and declare a distinct canonical action_intent:\n"
            + "\n".join(lines)
            + "\n\n"
        )
    catalog_by_intent = {ent["action_intent"]: ent for ent in catalog}

    subtasks: List[SubtaskSpec] = []
    verified = False
    verify_notes = ""
    rounds_used = 0
    best = None  # (问题数, 阶段列表, 是否核验通过, 备注)：多轮修订后取问题最少的计划

    for r in range(max_revisions + 1):
        rounds_used = r
        user_p = (
            f"OFFICIAL ENVIRONMENT SYNTAX:\n{syntax}\n\n"
            f"OVERALL TASK:\n{env.task_instruction}\n\n"
            f"INITIAL OBSERVATION:\n{obs_brief}\n\n"
            f"{lib_catalog_txt}"
        )
        if revision_feedback:
            user_p += f"REVISION FEEDBACK FROM PLAN VERIFIER (fix these issues!):\n{revision_feedback}\n\n"
        user_p += "First list EVERY ordered imperative requirement in `task_requirements`, then decompose into 2 to 4 typed variable-parameterized subtasks covering ALL of them. Output ONLY the JSON object."

        plan_raw = llm.chat_json(
            PLANNER_SYSTEM,
            user_p,
            required_keys=["task_requirements", "subtasks"],
            max_tokens=2200,
            temperature=0.0,
            seed=seed + r,
        )
        raw_list = plan_raw.get("subtasks") or []
        parsed = _parse_subtasks(raw_list, env.env_domain, env.task_instruction)
        _conform_to_catalog(parsed, raw_list, catalog_by_intent)
        # 若某轮输出被截断只剩占位单阶段，保留上一轮有效多阶段计划
        if len(parsed) > 1 or not subtasks:
            subtasks = parsed

        # Agent 2: 纯智能体逐项需求覆盖 + 前后串链 (O_i -> I_{i+1}) + 去猜测核验
        ver_user = (
            f"OFFICIAL ENVIRONMENT SYNTAX:\n{syntax}\n\n"
            f"OVERALL TASK:\n{env.task_instruction}\n\n"
            f"INITIAL OBSERVATION:\n{obs_brief}\n\n"
            f"{lib_catalog_txt}"
            f"PROPOSED SUBTASK PLAN:\n{json.dumps([s.to_dict() for s in subtasks], ensure_ascii=False, indent=2)}\n\n"
            "Follow all steps: extract every atomic requirement from TASK and map each to covered_by_subtask_idx, "
            "verify adjacent chaining (O_i -> I_{i+1}), flag ungrounded guesses or trivial micro-stages, and list in `missed_reuse` "
            "any stage that performs the same operation as a catalog entry but declared a different action_intent. "
            "Output ONLY the JSON object."
        )
        ver_res = llm.chat_json(
            PLAN_VERIFIER_SYSTEM,
            ver_user,
            required_keys=["verified", "task_requirements_coverage", "stage_checks"],
            max_tokens=1400,
            temperature=0.0,
            seed=seed + r,
        )
        verified = bool(ver_res.get("verified", False))
        issues = [str(x).strip() for x in (ver_res.get("issues") or []) if str(x).strip()]
        guidance = str(ver_res.get("revision_guidance") or "").strip()

        # 结构自洽核对：若 Agent 2 自己列出的需求覆盖表中存在未覆盖项 (covered_by_subtask_idx 为空/越界) 或串链断裂，强制打回重修！
        cov = ver_res.get("task_requirements_coverage") or []
        uncovered = []
        for item in cov:
            if not isinstance(item, dict):
                continue
            c_idx = item.get("covered_by_subtask_idx")
            if not isinstance(c_idx, int) or c_idx < 0 or c_idx >= len(subtasks):
                req_txt = str(item.get("requirement") or "").strip()
                if req_txt:
                    uncovered.append(req_txt)
        if uncovered:
            verified = False
            issues.append(f"Uncovered TASK requirements: {uncovered}")
        if ver_res.get("chaining_ok") is False:
            verified = False
            issues.append("Adjacent subtask postcondition->precondition chaining failed.")
        bad_stage = []
        for sc in ver_res.get("stage_checks") or []:
            if not isinstance(sc, dict):
                continue
            failed = [k for k in ("milestone_ok", "grounded_ok", "intent_generic_ok", "reuse_ok", "checkable_ok") if sc.get(k) is False]
            if failed:
                bad_stage.append(f"stage {sc.get('subtask_idx')}: {', '.join(failed)} ({str(sc.get('issue') or '').strip()[:160]})")
        if bad_stage:
            verified = False
            issues.append("Per-stage check failures: " + " | ".join(bad_stage))
        struct = _structural_plan_issues(subtasks, env.task_instruction, initial_obs, catalog_by_intent=catalog_by_intent)
        if struct:
            verified = False
            issues.extend(struct)
        missed = [x for x in (ver_res.get("missed_reuse") or []) if isinstance(x, dict) and x.get("should_reuse_intent") in catalog_by_intent]
        if missed:
            verified = False
            issues.append(
                "Stages should reuse existing catalog operations (same operation => same action_intent and slot names): "
                + "; ".join(f"stage {m.get('subtask_idx')} -> {m.get('should_reuse_intent')}" for m in missed)
            )
        ungrounded = [str(x).strip() for x in (ver_res.get("ungrounded_assumptions") or []) if str(x).strip()]
        if ungrounded:
            verified = False
            issues.append(f"Ungrounded assumptions in plan: {ungrounded}")

        verify_notes = "; ".join(issues) if issues else "Verified full requirement coverage and chaining."
        n_issue = 0 if verified else max(1, len(issues))
        rank_key = (0 if verified else 1, len(struct), n_issue)
        if best is None or rank_key < best[0]:
            best = (rank_key, list(subtasks), verified, verify_notes)
        if verified:
            break
        revision_feedback = (
            f"Issues found: {issues}\n"
            f"Required fix: {guidance or 'Ensure EVERY task verb/mutation/deliverable is explicitly covered by a subtask postcondition, chaining O_i->I_{i+1} holds, and no unverified room/device/API is hardcoded.'}"
        )

    if best is not None:
        _, subtasks, verified, verify_notes = best
    if not verified:
        _strip_ungrounded_location_slots(subtasks, env.task_instruction, initial_obs, catalog_by_intent)
    return TaskPlan(
        task_id=env.task_id,
        task_instruction=env.task_instruction,
        env_domain=env.env_domain,
        subtasks=subtasks,
        verified_chaining=verified,
        verification_notes=verify_notes,
        revision_rounds=rounds_used,
    )
