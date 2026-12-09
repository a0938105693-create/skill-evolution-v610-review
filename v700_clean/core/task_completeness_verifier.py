"""Phase 2A-R Module B（任务级）: 复杂长程任务结构完整性、需求可追溯性与环境可达性 9 项硬门禁验证器。

Phase 2A-R 关键修复与升级（严格对应科研负责人指令 §二、§五）：
1. **修复 Bug R1（合法零依赖边 DAG 支持）**：
   - 移除 `if len(events) >= 2 and not deps` 的错误拒绝；允许完全独立/并行的多事件任务以 `dependencies=[]` 通过 `T2_dag_acyclic`；
   - 保持严格 Kahn 拓扑无环检查、悬空边与自环拦截，并由 `T5_io_contracts_complete` 严格校验消费上游产出的必要数据依赖边！
2. **修复 Bug R2（彻底废除最终验收条件兜底映射 `events[-1]`）**：
   - 每条 `final_acceptance_criteria` 必须由显式事件（或事件集合）提供动作/状态与核心实体双重语义支撑；
   - 拒绝仅靠通用词（如 `final`, `file`, `task`）偶然重叠而放行；无支撑时硬拒绝并记录完整证据与缺失原因！
3. **升级 Gate T6（`R_i -> E_j` 需求到事件可追溯覆盖验证）**：
   - 结合确定性指令子句拆解 + Stage 1 声明需求 `requirements` + 独立语义覆盖交叉核验（基于 `semantic_roles.are_predicates_semantically_equivalent` 带条件动作等价），突破有限关键词表局限；
4. **升级 Gate T7 & 新增 Gate T9（环境事实冲突 -> `UNSUPPORTED_ENVIRONMENT`，严禁静默目标替换！）**：
   - 先核验**原始指令**所需环境能力；若与真实环境事实冲突（如 AppWorld `calendar`/`bank`、ScienceWorld `litmus paper/pH`），强制返回 `PlanStatus.UNSUPPORTED_ENVIRONMENT` 与 `EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT`，即使模型擅自替换为 `todoist`/`venmo` 也绝不签发 `PLAN_VERIFIED`！
   - 严格区分三态：`PLAN_VERIFIED` / `ENVIRONMENT_GROUNDED` / `TASK_EXECUTION_SUCCESS`（未实测能力显式标 `UNKNOWN`）。
"""
from __future__ import annotations

import re
from collections import deque
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import (
    ComplementSlot,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SlotScope,
    StageKind,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    norm_token,
)
from v700_clean.core.security import detect_secrets
from v700_clean.core.semantic_roles import (
    ACTION_EFFECT_PROFILES,
    StructuredEventRoles,
    are_predicates_semantically_equivalent,
    canonicalize_verb_minimal,
)
from v700_clean.core.task_compiler import (
    CompiledTaskStructure,
    CompletenessEvidence,
    DependencyEdge,
    EnvGroundingStatus,
    EventIOContract,
    ExecutionStatus,
    PlanStatus,
    TaskConditionalBranch,
    TaskContract,
    TaskEventNode,
    ValidationCounterexample,
    ValidationReport,
    _COND_TRIGGER_RE,
    _SPLIT_BRANCH_RE,
    _normalize_predicate_token,
)

# 官方 AppWorld 合法应用全集（直接从实时环境 `show_app_descriptions()` 核定）
OFFICIAL_APPWORLD_APPS: frozenset[str] = frozenset({
    "api_docs", "supervisor", "amazon", "phone", "file_system",
    "spotify", "venmo", "gmail", "splitwise", "simple_note", "todoist",
})

# 官方 AppWorld 明确不存在的应用及其典型任务指令触发模式（环境事实冲突检测）
UNSUPPORTED_APPWORLD_APPS: frozenset[str] = frozenset({
    "calendar", "bank", "slack", "paypal", "expensify", "whatsapp", "instagram", "twitter",
})
_UNSUPPORTED_AW_INSTRUCTION_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("calendar", re.compile(r"\b(?:search|check|list|query|open|read|from|in|on)\s+(?:the\s+|my\s+|personal\s+)?calendar\b|\bcalendar\s+(?:app|api|meetings?|events?|schedule)\b", re.I)),
    ("bank", re.compile(r"\bbank\s+(?:transactions?|account|app|api|statements?|balance)\b|\blog\s+into\s+(?:the\s+)?bank\b", re.I)),
    ("slack", re.compile(r"\b(?:on|in|via|from)\s+slack\b|\bslack\s+(?:channel|message|app|api)\b", re.I)),
    ("paypal", re.compile(r"\b(?:on|in|via|from)\s+paypal\b|\bpaypal\s+(?:account|app|api|payment)\b", re.I)),
)

# ScienceWorld 官方 30 类任务明确不存在的实验器材/任务冲突模式（如 CT10 litmus paper / pH）
_UNSUPPORTED_SW_INSTRUCTION_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("litmus_paper_ph_task", re.compile(r"\blitmus\s+paper\b|\btest\s+the\s+ph\b|\bacid\s+box\b|\bbase\s+box\b", re.I)),
)

# ScienceWorld 中已知不可 activate 的容器/门/巢穴对象
_SW_NON_ACTIVATABLE_OBJECTS: frozenset[str] = frozenset({
    "bee hive", "beehive", "hive", "door", "box", "jar", "pot", "flower pot", "cabinet", "closet", "cupboard", "drawer", "refrigerator door",
})

# 仅在通用过滤中排除的虚词/泛词（绝不允许单靠这些词匹配最终验收条件！）
_GENERIC_FILLER_WORDS: frozenset[str] = frozenset({
    "the", "a", "an", "of", "to", "in", "on", "at", "for", "with", "and", "or", "by", "from", "into", "onto",
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "that", "this", "these", "those",
    "all", "every", "each", "any", "both", "its", "their", "our", "your", "final", "task", "item", "items",
    "state", "states", "result", "results", "data", "status", "system", "object", "target", "cleanly",
    "properly", "correctly", "valid", "matching", "required", "correct", "without", "across", "only", "first",
    "second", "then", "also", "still", "more", "than", "over", "under", "within", "using", "via", "after", "before",
})

# 终局验收条件中的核心动作/状态词干 -> 规范动作集合（严格匹配动作/完成态动词，绝不把 csv/json/email/archive 等普通数据名词误当动作！）
_CRITERION_ACTION_STEMS: Tuple[Tuple[re.Pattern[str], str, frozenset[str]], ...] = (
    (re.compile(r"\bdeliver(?:ed|y)?\b|\bupload(?:ed)?\b", re.I), "deliver", frozenset({"deliver", "send", "upload", "email", "message", "export"})),
    (re.compile(r"\bverif(?:ied|y|ication)\b|\bvalidat(?:ed|e)\b|\bsmoke\s+pass", re.I), "verify", frozenset({"verify", "inspect", "examine", "test", "replay", "query"})),
    (re.compile(r"\bfocus(?:ed|ing)?\b", re.I), "focus_on", frozenset({"focus_on"})),
    (re.compile(r"\bpollinat(?:ed|ion)\b", re.I), "open_pollinate", frozenset({"open", "pollinate", "wait"})),
    (re.compile(r"\bgrow(?:n|ing|th)?\b", re.I), "grow", frozenset({"wait", "plant", "water", "grow"})),
    (re.compile(r"\bwater(?:ed|ing)\b", re.I), "water", frozenset({"water", "pour"})),
    (re.compile(r"\bboil(?:ed|ing)?\b", re.I), "boil", frozenset({"boil", "heat", "activate", "measure"})),
    (re.compile(r"\bmelt(?:ed|ing)?\b", re.I), "melt", frozenset({"melt", "heat", "activate", "wait"})),
    (re.compile(r"\bmix(?:ed|ing)?\b", re.I), "mix", frozenset({"mix", "pour"})),
    (re.compile(r"\bmeasur(?:ed|e|ing)\b", re.I), "measure", frozenset({"measure"})),
    (re.compile(r"\brefund(?:ed|ing)?\b|\breimburs(?:ed|e)?\b", re.I), "refund", frozenset({"refund", "pay", "send"})),
    (re.compile(r"\bpaid\b|\bpay(?:ing)?\b", re.I), "pay", frozenset({"pay", "refund", "request"})),
    (re.compile(r"\bemailed\b|\brepl(?:ied|y)\b|\bnotifi(?:ed|cation)\b|\balert(?:ed)?\s+(?:sent|triggered|notified)\b|\btrigger(?:ed|ing)?\s+(?:an\s+)?alert\b|\bcomment(?:ed)?\b", re.I), "notify_or_send", frozenset({"email", "reply", "message", "notify", "send", "trigger", "alert", "comment", "communicate"})),
    (re.compile(r"\bexport(?:ed)?\b|\bwritten\b|\bsaved\b", re.I), "export", frozenset({"export", "write", "save"})),
    (re.compile(r"\bdisabl(?:ed|e)\b", re.I), "disable", frozenset({"disable", "deactivate"})),
    (re.compile(r"\bdeactivat(?:ed|e)\b|\bturned\s+off\b", re.I), "deactivate", frozenset({"deactivate"})),
    (re.compile(r"\bshift(?:ed)?\b", re.I), "shift", frozenset({"shift", "update", "move"})),
    (re.compile(r"\bcancel(?:led|ed)?\b", re.I), "cancel", frozenset({"cancel"})),
    (re.compile(r"\bdelet(?:ed|e)\b|\bremov(?:ed|e)\b|\bclear(?:ed)?\b", re.I), "remove", frozenset({"delete", "remove", "clear"})),
    (re.compile(r"\bfollow(?:ed|ing)?\b", re.I), "follow", frozenset({"follow"})),
    (re.compile(r"\badded\b", re.I), "add", frozenset({"add", "create", "clear"})),
    (re.compile(r"\bplac(?:ed|e)\b|\bmoved\b", re.I), "move", frozenset({"move", "pour"})),
    (re.compile(r"\bpublish(?:ed)?\b|\bdeploy(?:ed)?\b|\bpromot(?:ed|ion)\b|\bcommit(?:ted)?\b|\bmerg(?:ed|e)\b", re.I), "release_commit", frozenset({"publish", "deploy", "promote", "commit", "merge"})),
    (re.compile(r"\bredact(?:ed)?\b", re.I), "redact", frozenset({"redact", "clean"})),
    (re.compile(r"\bquarantin(?:ed|e)\b", re.I), "quarantine", frozenset({"quarantine"})),
    (re.compile(r"\bload(?:ed)?\b|\bingest(?:ed)?\b", re.I), "load", frozenset({"load", "read", "retrieve"})),
    (re.compile(r"\bmigrat(?:ed|ion)\b", re.I), "migrate", frozenset({"migrate", "apply", "move"})),
    (re.compile(r"\brotat(?:ed|e)\b", re.I), "rotate", frozenset({"rotate"})),
    (re.compile(r"\barchived\b", re.I), "archive", frozenset({"archive"})),
    (re.compile(r"\bdownload(?:ed)?\b", re.I), "download", frozenset({"download", "retrieve"})),
    (re.compile(r"\bretriev(?:ed|e)\b|\bfetch(?:ed)?\b", re.I), "retrieve", frozenset({"retrieve", "search", "list", "query", "read", "locate"})),
    (re.compile(r"\bdecrypt(?:ed)?\b", re.I), "decrypt", frozenset({"decrypt"})),
    (re.compile(r"\b(?:is|are|been|be|file|data|archive)\s+encrypted\b", re.I), "encrypt", frozenset({"encrypt"})),
    (re.compile(r"\bplant(?:ed|ing)?\b", re.I), "plant", frozenset({"plant", "move"})),
    (re.compile(r"\bsplit\b", re.I), "split", frozenset({"split"})),
    (re.compile(r"\breplay(?:ed)?\b|\btest(?:ed|s)?\b|\baudit(?:ed|s)?\b", re.I), "test_replay", frozenset({"test", "replay", "verify", "inspect"})),
    (re.compile(r"\bcomplete_task\b|\btask\s+(?:is\s+)?completed\b|\btask\s+done\b", re.I), "complete", frozenset({"complete", "submit"})),
)


def _singularize_s(w: str) -> str:
    """仅剥离规则英文复数单尾 s（避免把 cross 误切为 cro 或 status 误切为 statu）。"""
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


# ==============================================================================
# 1. 环境可达性与指令级环境事实冲突预检（R3: UNSUPPORTED_ENVIRONMENT）
# ==============================================================================

def audit_instruction_env_grounding(
    instruction: str,
    env_domain: str,
    initial_obs: str = "",
) -> Tuple[EnvGroundingStatus, List[str]]:
    """先于候选规划核验原始指令与目标环境事实是否冲突，杜绝通过目标替换伪造 PLAN_VERIFIED。"""
    dom = norm_token(env_domain)
    ins = str(instruction or "")
    conflicts: List[str] = []

    if dom == "appworld":
        for bad_app, pat in _UNSUPPORTED_AW_INSTRUCTION_PATTERNS:
            m = pat.search(ins)
            if m:
                conflicts.append(
                    f"AppWorld does not support required app '{bad_app}' (matched '{m.group(0)}'; official apps: {sorted(OFFICIAL_APPWORLD_APPS)})."
                )
        if conflicts:
            return EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT, conflicts
        return (
            EnvGroundingStatus.ENVIRONMENT_GROUNDED if initial_obs else EnvGroundingStatus.UNKNOWN,
            [],
        )

    if dom == "scienceworld":
        for bad_name, pat in _UNSUPPORTED_SW_INSTRUCTION_PATTERNS:
            m = pat.search(ins)
            if m:
                conflicts.append(
                    f"ScienceWorld official 30-task simulator does not support '{bad_name}' (matched '{m.group(0)}')."
                )
        if conflicts:
            return EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT, conflicts
        return (
            EnvGroundingStatus.ENVIRONMENT_GROUNDED if initial_obs else EnvGroundingStatus.UNKNOWN,
            [],
        )

    # `general` 或未绑定真实模拟器的环境能力显式标记 UNKNOWN，绝不伪称 ENVIRONMENT_GROUNDED
    return EnvGroundingStatus.UNKNOWN, []


# ==============================================================================
# 2. 确定性指令子句需求提取器（升级 Gate T6，构建可追溯 R_i -> E_j 基础）
# ==============================================================================

_CLAUSE_VERB_HEAD_RE = re.compile(
    r"^\s*(?:first\s+|next\s+|then\s+|finally\s+|and\s+then\s+|and\s+|by\s+|if\s+[^,]+?,\s*|otherwise\s+|or\s+|to\s+complete\s+the\s+task,?\s*)?"
    r"([a-zA-Z]+(?:ing)?(?:\s+up|\s+on|\s+off|\s+into|\s+in|\s+out)?)\b\s*(.*)$",
    re.I,
)
_KNOWN_IMPERATIVE_VERBS: frozenset[str] = frozenset(ACTION_EFFECT_PROFILES.keys()) | frozenset({
    "authenticate", "collecting", "filling", "planting", "watering", "opening", "waiting", "focusing",
    "picking", "placing", "activating", "deactivating", "measuring", "mixing", "pouring", "verifying",
    "retrieving", "putting", "dipping", "observing", "aligning", "dropping", "computing", "triggering",
    "scanning", "commenting", "writing", "saving", "building", "checking", "determining", "identifying",
    "executing", "locking", "rolling", "rollback", "clearing", "running", "summarizing", "auditing",
})

_GERUND_TO_BASE: Dict[str, str] = {
    "authenticate": "login", "collecting": "pick_up", "filling": "fill", "planting": "plant",
    "watering": "water", "opening": "open", "waiting": "wait", "focusing": "focus_on",
    "focusing_on": "focus_on", "picking": "pick_up", "picking_up": "pick_up", "placing": "move",
    "activating": "activate", "deactivating": "deactivate", "measuring": "measure", "mixing": "mix",
    "pouring": "pour", "verifying": "verify", "retrieving": "retrieve", "putting": "move",
    "dipping": "use", "observing": "inspect", "aligning": "calculate", "dropping": "remove",
    "computing": "calculate", "triggering": "notify", "scanning": "search", "commenting": "notify",
    "writing": "export", "saving": "export", "building": "connect", "checking": "inspect",
    "determining": "calculate", "identifying": "filter", "executing": "test", "locking": "plan",
    "clearing": "clear", "running": "test", "summarizing": "notify", "auditing": "search",
    "log_into": "login", "logging_into": "login", "turning_off": "deactivate", "turning_on": "activate",
}


def extract_deterministic_instruction_requirements(instruction: str, env_domain: str) -> List[Dict[str, Any]]:
    """确定性拆分原始指令中的显式动作子句，生成可追溯的需求清单 `R_det_1 .. R_det_k`。"""
    text = str(instruction or "").strip()
    if not text:
        return []
    # 按句号、分号、", and "、", then "、" by <V-ing>"、" otherwise " 等显式边界切分动作子句
    norm_s = re.sub(r"\s+", " ", text)
    # 保护 "by <V-ing>" 展开为子句边界
    norm_s = re.sub(r"\s+by\s+([a-z]+ing\b)", r"; \1", norm_s, flags=re.I)
    norm_s = re.sub(r"\s+otherwise\s+", "; otherwise ", norm_s, flags=re.I)
    parts = re.split(r"[.;]\s+|,\s+and\s+(?:then\s+)?|,\s+then\s+|,\s+(?=[a-z]+(?:ing)?\s+(?:the|a|an|all|every|each|both|two|any|its|it|them|unknown|liquid|blue|yellow|delayed|cancelled|unpaid|qualifying|hourly|production|staging|snapshot)\b)", norm_s, flags=re.I)

    reqs: List[Dict[str, Any]] = []
    seen_sig: Set[Tuple[str, str]] = set()
    for raw_c in parts:
        clause = raw_c.strip(" ,.;")
        if len(clause.split()) < 2:
            continue
        # 若含 "and <verb>" 复合二连动作，尝试进一步拆开
        sub_clauses = [clause]
        m_and = re.search(r"\s+and\s+(focus\s+on|complete\s+the\s+task|deactivate|disable|verify|export|reply|email|notify|pay|refund|move|pick\s+up|open|water|plant|mix|measure|publish|promote|archive|commit)\b", clause, re.I)
        if m_and:
            sub_clauses = [clause[: m_and.start()].strip(" ,"), clause[m_and.start() + 5 :].strip(" ,")]

        for sc in sub_clauses:
            m = _CLAUSE_VERB_HEAD_RE.match(sc)
            if not m:
                continue
            raw_v = re.sub(r"\s+", "_", norm_token(m.group(1)))
            rest = m.group(2).strip()
            # 防止把 "plant or toy" 中的名词误识为动词
            if raw_v == "plant" and re.match(r"^(?:or|and)\s+", rest, re.I):
                continue
            if raw_v in _GERUND_TO_BASE:
                verb = _GERUND_TO_BASE[raw_v]
            elif raw_v in _KNOWN_IMPERATIVE_VERBS:
                verb = canonicalize_verb_minimal(raw_v)
            else:
                # 兜底检测子句内显式强动作头（如 "Your task is to measure the temperature..." / "If ... move ..."）
                m_in = re.search(
                    r"\b(focus\s+on|complete\s+the\s+task|measure|deactivate|disable|refund|water\s+(?:both|the|all)|plant\s+(?:the\s+)?seeds?|open\s+(?:the\s+)?bee\s+hive|mix\s+(?:the|them)|export|verify)\b",
                    sc,
                    re.I,
                )
                if not m_in:
                    continue
                hit_v = re.sub(r"\s+", "_", norm_token(m_in.group(1)).split()[0])
                if m_in.group(1).lower().startswith("focus"):
                    verb = "focus_on"
                elif m_in.group(1).lower().startswith("complete"):
                    verb = "complete"
                else:
                    verb = canonicalize_verb_minimal(hit_v)
                rest = sc[m_in.end() :].strip()

            # 过滤纯目标引导动词（如 "Grow a banana fruit" / "Boil water" / "Create green paint" / "Melt an ice cube" 已被后续具体步骤展开）
            if len(parts) >= 3 and len(reqs) == 0 and verb in ("grow", "boil", "melt", "create") and ("by " in text.lower() or "will require" in text.lower()):
                continue

            obj_tokens = [w for w in norm_token(rest).replace("'", "").split() if len(w) >= 3 and w not in _GENERIC_FILLER_WORDS][:5]
            obj_hint = " ".join(obj_tokens) if obj_tokens else norm_token(rest)[:30]
            sig = (verb, obj_hint[:20])
            if sig in seen_sig:
                continue
            seen_sig.add(sig)
            reqs.append({
                "req_id": f"R_det_{len(reqs) + 1}",
                "source": "deterministic_clause",
                "clause": sc[:140],
                "required_action": verb,
                "required_object_hint": obj_hint,
                "critical": True,
            })
    return reqs


def _event_satisfies_requirement(
    req: Dict[str, Any],
    ev: TaskEventNode,
    env_domain: str,
) -> Tuple[bool, str]:
    """独立核验候选事件 `ev` 是否真正满足需求 `req`（绝不盲信模型自填的 covers_req_ids）。"""
    req_act = canonicalize_verb_minimal(str(req.get("required_action") or req.get("predicate") or ""))
    req_obj = str(req.get("required_object_hint") or req.get("required_object") or req.get("clause") or "")
    ev_pred = canonicalize_verb_minimal(ev.frame.slot3_predicate.canonical_value)
    ev_obj = ev.frame.slot5_object.canonical_value
    ev_dst = ev.frame.slot6_complement.target_or_destination.canonical_value
    ev_inst = ev.frame.slot6_complement.instrument_or_tool.canonical_value
    ev_blob = norm_token(f"{ev.title} {ev_pred} {ev_obj} {ev_dst} {ev_inst} {ev.precondition} {ev.postcondition} {ev.intermediate_state}").replace("_", " ")

    if not req_act:
        return True, "no_action_specified"

    eq, why = are_predicates_semantically_equivalent(
        ev_pred,
        req_act,
        env_domain=env_domain,
        object_text=f"{ev_obj} {req_obj}",
        destination_text=ev_dst,
        instrument_text=ev_inst,
        precondition=ev.precondition,
        postcondition=ev.postcondition,
    )
    if not eq:
        # 特殊允许：如指令 "complete the task" 对应 predicate="complete"/"submit"，或 "water" 对应 pour water
        if req_act == "water" and ev_pred == "pour" and "water" in ev_blob:
            eq, why = True, "conditional_equiv:pour_water"
        elif req_act == "plant" and ev_pred == "move" and "seed" in ev_blob and "pot" in ev_blob:
            eq, why = True, "conditional_equiv:move_seed_to_pot"
        elif req_act == "filter" and ev_pred in ("locate", "inspect", "search") and ("filter" in ev_blob or "heated" in ev_blob or "qualif" in ev_blob):
            eq, why = True, "conditional_equiv:filtered_selection"
        else:
            return False, why

    # 校验客体/上下文非空重叠（若需求明确给出客体线索，至少命中 1 个核心内容词）
    req_words = {
        w.rstrip("s") if len(w) > 3 else w
        for w in norm_token(req_obj).replace("_", " ").replace("-", " ").split()
        if len(w) >= 3 and w not in _GENERIC_FILLER_WORDS
    }
    ev_words = {
        w.rstrip("s") if len(w) > 3 else w
        for w in ev_blob.replace("-", " ").split()
        if len(w) >= 3
    }
    if req_words and not (req_words & ev_words):
        # 对 complete / wait / login 等无特定名词客体动作放宽客体重叠，其余严格要求客体相关
        if req_act not in ("complete", "submit", "wait", "login"):
            return False, f"action_matched_but_object_mismatch:{sorted(req_words)[:4]}"
    return True, why


# ==============================================================================
# 3. Bug R2 修复：最终验收条件严格语义支撑检验（禁止兜底映射到 events[-1]！）
# ==============================================================================

def _verify_final_acceptance_criterion_support(
    fc: str,
    events: Sequence[TaskEventNode],
    env_domain: str,
    cond_branches: Sequence[TaskConditionalBranch] = (),
) -> Dict[str, Any]:
    """严格检验单条最终验收条件 `fc` 是否有明确事件（或事件集合）的语义支撑（零 events[-1] 兜底！）。"""
    fc_norm = norm_token(fc).replace("_", " ").replace("-", " ")
    # 1. 提取必须实现的动作/状态线索
    req_action_cues: List[Tuple[str, frozenset[str]]] = []
    for pat, label, allowed_preds in _CRITERION_ACTION_STEMS:
        if pat.search(fc):
            req_action_cues.append((label, allowed_preds))

    # 2. 提取非泛词实体/核心内容词（排除 final/task/state 单独误匹配；若条件含 "if <cond>"，拆出主干实体与条件词）
    fc_main = re.split(r"\b(?:if|unless|when|otherwise|only\s+if)\b", fc_norm, maxsplit=1)[0].strip() or fc_norm
    raw_tokens = [w.strip("().,:;\"'") for w in fc_main.split()]
    entity_tokens = [
        _singularize_s(w)
        for w in raw_tokens
        if len(w) >= 3 and w not in _GENERIC_FILLER_WORDS and not w.isdigit() and w not in ("cross", "0%", "percent")
    ]
    # 保留核心实体名词，仅剔除纯动词形态词（避免把 alert/steam/playlist/csv/circuit 误删成空集）
    pure_entity_tokens = [
        w for w in entity_tokens
        if w not in ("delivered", "verified", "validated", "focused", "pollinated", "grown", "boiled", "melted",
                     "mixed", "measured", "refunded", "paid", "emailed", "replied", "notified", "exported",
                     "saved", "disabled", "deactivated", "shifted", "cancelled", "canceled", "deleted", "removed",
                     "cleared", "followed", "added", "placed", "moved", "published", "deployed", "promoted",
                     "committed", "merged", "redacted", "quarantined", "loaded", "migrated", "rotated", "archived",
                     "decrypted", "encrypted", "planted", "watered", "grow", "growing", "replayed", "tested", "completed", "triggered")
    ]

    # 若存在条件分支，收集每个事件关联的分支条件文本（仅在事件已匹配动作线索时作为上下文辅助，绝不绕过动作核验！）
    branch_ctx_by_eid: Dict[str, str] = {}
    for cb in cond_branches:
        b_txt = f"{cb.condition} {cb.true_event} {cb.false_event}"
        for beid in cb.branch_event_ids:
            branch_ctx_by_eid[beid] = branch_ctx_by_eid.get(beid, "") + " " + b_txt

    matched_event_ids: List[str] = []
    matched_action_labels: Set[str] = set()
    matched_entity_tokens: Set[str] = set()

    for ev in events:
        ev_pred = canonicalize_verb_minimal(ev.frame.slot3_predicate.canonical_value)
        ev_io_str = " ".join(list(ev.io_contract.inputs) + list(ev.io_contract.outputs))
        ev_text = norm_token(
            f"{ev.title} {ev_pred} {ev.frame.slot5_object.canonical_value} "
            f"{ev.frame.slot6_complement.target_or_destination.canonical_value} "
            f"{ev_io_str} "
            f"{ev.precondition} {ev.postcondition} {ev.intermediate_state} {branch_ctx_by_eid.get(ev.event_id, '')}"
        ).replace("_", " ").replace("-", " ")
        ev_word_set = {
            _singularize_s(w)
            for w in ev_text.split()
            if len(w) >= 3
        }

        ev_hit_actions: Set[str] = set()
        for label, allowed_preds in req_action_cues:
            pred_match = ev_pred in allowed_preds or any(
                are_predicates_semantically_equivalent(
                    ev_pred,
                    ap,
                    env_domain=env_domain,
                    object_text=ev.frame.slot5_object.canonical_value,
                    destination_text=ev.frame.slot6_complement.target_or_destination.canonical_value,
                    postcondition=ev.postcondition,
                )[0]
                for ap in allowed_preds
            )
            if pred_match:
                ev_hit_actions.add(label)

        ev_hit_entities = {t for t in pure_entity_tokens if t in ev_word_set or any(t in ew or ew in t for ew in ev_word_set if len(ew) >= 4)}

        # 事件支撑判据：
        # - 若 fc 有显式动作/状态要求，事件必须至少命中 1 个所需动作（绝不能仅靠 "file"/"final" 关键词混过！）；
        #   对于多动作联合条件或单动作带对象条件，收集全部实现对应动作的支撑事件并在联合层核验全部动作与核心实体覆盖！
        # - 若 fc 无显式动作要求（纯状态描述），事件必须覆盖 >= 60% 核心实体/状态词！
        if req_action_cues:
            if ev_hit_actions and (not pure_entity_tokens or len(ev_hit_entities) >= 1 or len(req_action_cues) >= 2):
                matched_event_ids.append(ev.event_id)
                matched_action_labels.update(ev_hit_actions)
                matched_entity_tokens.update(ev_hit_entities)
        else:
            if pure_entity_tokens and (len(ev_hit_entities) / len(pure_entity_tokens)) >= 0.6:
                matched_event_ids.append(ev.event_id)
                matched_entity_tokens.update(ev_hit_entities)

    missing_actions = [lbl for lbl, _ in req_action_cues if lbl not in matched_action_labels]
    entity_cov = (len(matched_entity_tokens) / len(pure_entity_tokens)) if pure_entity_tokens else 1.0
    supported = bool(matched_event_ids) and len(missing_actions) == 0 and entity_cov >= 0.45

    missing_reason = ""
    if not supported:
        reasons: List[str] = []
        if missing_actions:
            reasons.append(f"missing_required_action_events={missing_actions}")
        if pure_entity_tokens and entity_cov < 0.45:
            missing_ents = [t for t in pure_entity_tokens if t not in matched_entity_tokens]
            reasons.append(f"insufficient_entity_support(cov={entity_cov:.2f}, missing={missing_ents[:5]})")
        if not matched_event_ids and not reasons:
            reasons.append("no_supporting_event_found")
        missing_reason = "; ".join(reasons)

    # R2-3: 五维显式终局证据分项核验（必要操作 / 最终状态 / 文件或数据产物 / 环境原生终止条件 / 条件分支结果）
    artifact_hits: List[str] = []
    native_term_hits: List[str] = []
    final_state_hits: List[str] = []
    for ev in events:
        if ev.event_id in matched_event_ids:
            ep = canonicalize_verb_minimal(ev.frame.slot3_predicate.canonical_value)
            if ev.postcondition or ev.intermediate_state:
                final_state_hits.append(f"{ev.event_id}:{ev.postcondition or ev.intermediate_state}")
            if ev.io_contract.outputs:
                artifact_hits.extend(f"{ev.event_id}:{o}" for o in ev.io_contract.outputs)
            if ep in ("focus_on", "complete", "submit"):
                native_term_hits.append(f"{ev.event_id}:{ep}")
    branch_hits = [
        f"{b.condition}=>{b.true_event}|{b.false_event}"
        for b in cond_branches
        if any(eid in matched_event_ids for eid in b.branch_event_ids) or any(t in norm_token(f"{b.condition} {b.true_event} {b.false_event}") for t in pure_entity_tokens[:2])
    ]

    return {
        "criterion": fc,
        "supported": supported,
        "matched_event_ids": matched_event_ids,
        "action_cues_required": [lbl for lbl, _ in req_action_cues],
        "action_cues_matched": sorted(matched_action_labels),
        "entity_tokens_required": pure_entity_tokens,
        "entity_tokens_matched": sorted(matched_entity_tokens),
        "evidence_dimensions": {
            "necessary_operation": list(matched_event_ids),
            "final_state": final_state_hits[:4],
            "file_or_data_artifact": artifact_hits[:6],
            "env_native_termination": native_term_hits,
            "conditional_branch_outcome": branch_hits[:3],
        },
        "missing_reason": missing_reason,
    }


# ==============================================================================
# 4. DAG 无环性与路径检验工具
# ==============================================================================

def _has_path(adj: Dict[str, List[str]], start: str, target: str) -> bool:
    if start == target:
        return True
    visited: Set[str] = {start}
    q: deque[str] = deque([start])
    while q:
        cur = q.popleft()
        for nxt in adj.get(cur, ()):
            if nxt == target:
                return True
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return False


def _kahn_topo_and_cycle_check(event_ids: Sequence[str], edges: Sequence[DependencyEdge]) -> Tuple[List[str], List[str]]:
    """Kahn 拓扑排序检测 DAG 无环性（完美支持 E = ∅ 的合法零依赖边 DAG！）。"""
    id_set = set(event_ids)
    indeg: Dict[str, int] = {eid: 0 for eid in event_ids}
    adj: Dict[str, List[str]] = {eid: [] for eid in event_ids}
    for e in edges:
        if e.src_event_id in id_set and e.dst_event_id in id_set:
            adj[e.src_event_id].append(e.dst_event_id)
            indeg[e.dst_event_id] += 1
    q = deque([eid for eid in event_ids if indeg[eid] == 0])
    topo: List[str] = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    cycle_nodes = [eid for eid in event_ids if eid not in set(topo)]
    return topo, cycle_nodes


# ==============================================================================
# 5. 任务级 9 项确定性硬门禁编译主函数（T1–T9）
# ==============================================================================

def compile_and_verify_task_candidate(
    task_id: str,
    env_domain: str,
    instruction: str,
    candidate: Optional[Dict[str, Any]],
    initial_obs: str = "",
    strict_env_affordance: bool = True,
    enforce_instruction_grounding: bool = True,
    enable_granularity_gate: bool = False,
    annotated_atomic_ops: Optional[Sequence[Dict[str, Any]]] = None,
) -> CompiledTaskStructure:
    """将 9B 任务结构候选编译为完整 12 要素 `CompiledTaskStructure` 并执行确定性硬门禁（T1–T9，开启粒度门禁时为 T1–T10）。"""
    errors: List[ValidationCounterexample] = []
    warnings: List[str] = []
    gates: Dict[str, bool] = {
        "T1_events_and_frames": True,
        "T2_dag_acyclic": True,
        "T3_parallel_groups_valid": True,
        "T4_conditional_branches_valid": True,
        "T5_io_contracts_complete": True,
        "T6_completeness_and_final_goal": True,
        "T7_env_affordance_grounded": True,
        "T8_security_and_clean_args": True,
        "T9_no_unverified_goal_substitution": True,
    }
    if enable_granularity_gate:
        gates["T10_event_granularity_verified"] = True

    # ---- Step 0 (R3): 先核验原始指令的环境可达性！绝不允许通过替换用户目标伪装 PLAN_VERIFIED ----
    env_status, instr_env_conflicts = (
        audit_instruction_env_grounding(instruction, env_domain, initial_obs=initial_obs)
        if (strict_env_affordance and enforce_instruction_grounding)
        else (EnvGroundingStatus.UNKNOWN, [])
    )
    contract = TaskContract(
        task_id=task_id,
        env_domain=env_domain,
        instruction=instruction,
        status=PlanStatus.UNSUPPORTED_ENVIRONMENT if instr_env_conflicts else PlanStatus.PLAN_UNVERIFIED,
        env_grounding_status=env_status,
        execution_status=ExecutionStatus.BLOCKED_UNVERIFIED,
    )

    if instr_env_conflicts:
        gates["T7_env_affordance_grounded"] = False
        gates["T9_no_unverified_goal_substitution"] = False
        for cmsg in instr_env_conflicts:
            errors.append(
                ValidationCounterexample(
                    gate_id="T9_no_unverified_goal_substitution",
                    field_path="task_contract.env_grounding_status",
                    message=f"UNSUPPORTED_ENVIRONMENT: {cmsg}",
                    evidence=cmsg,
                    required_fix="Report UNSUPPORTED_ENVIRONMENT honestly; do NOT silently substitute unsupported apps or task requirements.",
                )
            )

    if not isinstance(candidate, dict):
        gates["T1_events_and_frames"] = False
        errors.append(
            ValidationCounterexample("T1_events_and_frames", "$root", "Candidate task plan is not a JSON object.", str(type(candidate).__name__), "Output one valid JSON object matching the 12-part task structure schema.")
        )
        final_status = PlanStatus.UNSUPPORTED_ENVIRONMENT if instr_env_conflicts else PlanStatus.PLAN_UNVERIFIED
        contract.status = final_status
        return CompiledTaskStructure(
            task_contract=contract,
            event_list=[],
            dependencies=[],
            parallel_groups=[],
            conditional_branches=[],
            intermediate_states={},
            final_acceptance_criteria=[],
            completeness_evidence=CompletenessEvidence(unsupported_env_conflicts=instr_env_conflicts),
            validation_report=ValidationReport(
                status=final_status,
                passed=False,
                hard_errors=errors,
                warnings=warnings,
                gate_results=gates,
                env_grounding_status=env_status,
                execution_status=ExecutionStatus.BLOCKED_UNVERIFIED,
            ),
        )

    # 若候选主动声明了 unsupported_capabilities，同样严格锁定 UNSUPPORTED_ENVIRONMENT
    cand_unsup = candidate.get("unsupported_capabilities") or []
    if isinstance(cand_unsup, list) and [str(x).strip() for x in cand_unsup if str(x or "").strip()]:
        for uc in cand_unsup:
            s_uc = str(uc or "").strip()
            if s_uc and s_uc not in instr_env_conflicts:
                instr_env_conflicts.append(f"planner_declared_unsupported:{s_uc}")
        env_status = EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT
        contract.env_grounding_status = env_status
        gates["T7_env_affordance_grounded"] = False
        gates["T9_no_unverified_goal_substitution"] = False
        errors.append(
            ValidationCounterexample(
                gate_id="T9_no_unverified_goal_substitution",
                field_path="unsupported_capabilities",
                message=f"Planner identified unsupported environment capabilities: {cand_unsup}.",
                evidence=str(cand_unsup),
                required_fix="Keep status=UNSUPPORTED_ENVIRONMENT; do not execute or substitute user goal.",
            )
        )

    # ---- Gate T8: 全局敏感凭据检测 ----
    if detect_secrets(str(candidate), include_email_pii=False):
        gates["T8_security_and_clean_args"] = False
        errors.append(ValidationCounterexample("T8_security_and_clean_args", "$root", "Plaintext secret/token detected in task plan.", "secret pattern matched", "Remove all hardcoded passwords/tokens from plan fields."))

    # ---- Gate T1: 解析事件列表与每事件 EventSemanticFrame + 十要素角色 ----
    raw_events = candidate.get("events") or candidate.get("event_list") or candidate.get("required_events") or []
    if not isinstance(raw_events, list) or len(raw_events) < 2:
        gates["T1_events_and_frames"] = False
        errors.append(
            ValidationCounterexample(
                "T1_events_and_frames",
                "events",
                f"Complex task must decompose into >=2 events, got {len(raw_events) if isinstance(raw_events, list) else 0}.",
                f"len={len(raw_events) if isinstance(raw_events, list) else 'non-list'}",
                "Decompose all necessary subtasks into separate events with unique event_id (E1, E2, ...).",
            )
        )

    events: List[TaskEventNode] = []
    seen_ids: Set[str] = set()
    event_map: Dict[str, TaskEventNode] = {}
    intermediate_states: Dict[str, str] = {}

    for idx, re_item in enumerate(raw_events if isinstance(raw_events, list) else []):
        if not isinstance(re_item, dict):
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events[{idx}]", "Event item is not a dict.", str(type(re_item).__name__), "Represent every event as a structured JSON object."))
            continue
        eid = str(re_item.get("event_id") or "").strip()
        if not eid:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events[{idx}].event_id", "Missing event_id.", "", f"Assign unique event_id like 'E{idx+1}'."))
            continue
        if eid in seen_ids:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}", f"Duplicate event_id '{eid}'.", eid, "Ensure every event has a unique event_id."))
            continue
        seen_ids.add(eid)

        pred = _normalize_predicate_token(str(re_item.get("predicate") or ""))
        if not pred:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}.predicate", "Missing predicate.", "", "Provide canonical action predicate."))
            pred = "unspecified"

        sroles = StructuredEventRoles.from_candidate_dict(re_item)
        subj = str(re_item.get("subject") or sroles.agent or "agent").strip() or "agent"
        obj = str(re_item.get("object") or sroles.normalized_patient() or "default_in_env").strip() or "default_in_env"
        tool = str(re_item.get("tool") or re_item.get("instrument") or sroles.instrument or "default_in_env").strip() or "default_in_env"
        dest = str(re_item.get("destination") or sroles.destination or "default_in_env").strip() or "default_in_env"
        pre = str(re_item.get("precondition") or "").strip()
        post = str(re_item.get("postcondition") or "").strip()
        s_mid = str(re_item.get("intermediate_state") or "").strip()
        title = str(re_item.get("title") or f"{pred}_{obj}").strip()
        critical = bool(re_item.get("critical", True))
        inputs = [str(x).strip() for x in (re_item.get("inputs") or []) if str(x or "").strip()]
        outputs = [str(x).strip() for x in (re_item.get("outputs") or []) if str(x or "").strip()]
        constraints = [str(x).strip() for x in (re_item.get("constraints") or []) if str(x or "").strip()]
        exclusions = [str(x).strip() for x in (re_item.get("exclusions") or []) if str(x or "").strip()]
        covers_reqs = [str(x).strip() for x in (re_item.get("covers_req_ids") or []) if str(x or "").strip()]
        raw_q = str(re_item.get("quantifier") or "exists_1").strip().lower()
        q_enum = QuantifierKind(raw_q) if raw_q in ("exists_1", "exists_k", "forall") else QuantifierKind.EXISTS_1
        q_cnt = re_item.get("quant_count")
        if q_enum == QuantifierKind.EXISTS_K and (not isinstance(q_cnt, int) or q_cnt < 2):
            q_cnt = 2
        elif q_enum != QuantifierKind.EXISTS_K:
            q_cnt = None

        # Gate T5: I/O 与前后置/中间状态完整性
        if not inputs:
            gates["T5_io_contracts_complete"] = False
            errors.append(ValidationCounterexample("T5_io_contracts_complete", f"events.{eid}.inputs", f"Event {eid} has empty inputs.", "", "List explicit required inputs (initial env artifacts or upstream outputs)."))
        if not outputs:
            gates["T5_io_contracts_complete"] = False
            errors.append(ValidationCounterexample("T5_io_contracts_complete", f"events.{eid}.outputs", f"Event {eid} has empty outputs.", "", "List explicit produced output artifact(s) or state witness."))
        if not pre or not post or not s_mid:
            gates["T5_io_contracts_complete"] = False
            errors.append(
                ValidationCounterexample(
                    "T5_io_contracts_complete",
                    f"events.{eid}.pre_post_smid",
                    f"Event {eid} missing precondition/postcondition/intermediate_state.",
                    f"pre={bool(pre)}, post={bool(post)}, s_mid={bool(s_mid)}",
                    "Fill non-empty precondition, postcondition, and intermediate_state for every event.",
                )
            )

        s0 = EnvContextSlot(env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"))
        s1 = SubjectWithAttrSlot(
            subject=SlotScope.default_agent() if norm_token(subj) == "agent" else SlotScope(canonical_value=subj, domain_type=DomainType.CONCRETE, semantic_role="subject")
        )
        s2 = [SlotScope.default_env("adverbial")]
        s3 = SlotScope(canonical_value=pred, domain_type=DomainType.CONCRETE, semantic_role="predicate")
        s4 = ObjectModifierSlot(quantifier=q_enum, quant_count=q_cnt)
        s5 = SlotScope(
            canonical_value=obj,
            domain_type=DomainType.DEFAULT_IN_ENV if norm_token(obj) == "default_in_env" else DomainType.CONCRETE,
            semantic_role="object",
            exclusions=tuple(exclusions),
            is_task_arg=False,
        )
        s6 = ComplementSlot(
            instrument_or_tool=SlotScope(canonical_value=tool, domain_type=DomainType.DEFAULT_IN_ENV if norm_token(tool) == "default_in_env" else DomainType.CONCRETE, semantic_role="instrument"),
            target_or_destination=SlotScope(canonical_value=dest, domain_type=DomainType.DEFAULT_IN_ENV if norm_token(dest) == "default_in_env" else DomainType.CONCRETE, semantic_role="destination"),
            extra_constraint=SlotScope(canonical_value="; ".join(constraints), domain_type=DomainType.CONCRETE, semantic_role="constraint", exclusions=tuple(exclusions))
            if constraints
            else SlotScope.default_env("constraint"),
        )
        ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, s5, s6, precondition_I=pre or "default_in_env", postcondition_O=post or f"achieved({pred})", verification_J=s_mid or post or f"verified({pred})")
        frame = EventSemanticFrame(
            slot0_env_context=s0,
            slot1_subject_with_attr=s1,
            slot2_adverbials=s2,
            slot3_predicate=s3,
            slot4_object_modifier=s4,
            slot5_object=s5,
            slot6_complement=s6,
            five_tuple=ft,
            polarity_tag=pred,
            stage_kind=StageKind.FINAL_COMMIT if pred in ("complete", "submit") else StageKind.STATE_CHANGE,
        )
        ferrs = frame.validate(strict_verified=False)
        if ferrs:
            gates["T1_events_and_frames"] = False
            errors.append(ValidationCounterexample("T1_events_and_frames", f"events.{eid}.frame", f"Invalid EventSemanticFrame: {ferrs}", str(ferrs), "Fix invalid slot fields."))

        node = TaskEventNode(
            event_id=eid,
            title=title,
            critical=critical,
            frame=frame,
            io_contract=EventIOContract(inputs=inputs, outputs=outputs),
            precondition=pre,
            postcondition=post,
            intermediate_state=s_mid,
            structured_roles=sroles,
            covers_req_ids=covers_reqs,
        )
        events.append(node)
        event_map[eid] = node
        if s_mid:
            intermediate_states[eid] = s_mid

    # ---- Gate T2: 依赖边有效性与 DAG 无环性（Bug R1 修复：允许合法的零依赖边 DAG，同时严查悬空边/自环/环路！） ----
    raw_deps = candidate.get("dependencies") or []
    deps: List[DependencyEdge] = []
    adj: Dict[str, List[str]] = {e.event_id: [] for e in events}
    for idx, d in enumerate(raw_deps if isinstance(raw_deps, list) else []):
        if isinstance(d, (list, tuple)) and len(d) >= 2:
            src, dst = str(d[0]).strip(), str(d[1]).strip()
            edge = DependencyEdge(src_event_id=src, dst_event_id=dst)
        elif isinstance(d, dict):
            src = str(d.get("src_event_id") or d.get("from") or d.get("src") or "").strip()
            dst = str(d.get("dst_event_id") or d.get("to") or d.get("dst") or "").strip()
            edge = DependencyEdge(src_event_id=src, dst_event_id=dst, reason=str(d.get("reason") or ""), artifact_passed=str(d.get("artifact_passed") or ""))
        else:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", "Invalid dependency entry format.", str(d), "Use [src_event_id, dst_event_id] or {src_event_id, dst_event_id}."))
            continue
        if edge.src_event_id not in event_map or edge.dst_event_id not in event_map:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", f"Dangling dependency edge {edge.src_event_id}->{edge.dst_event_id}.", f"{edge.src_event_id}->{edge.dst_event_id}", "Reference only declared event_ids."))
            continue
        if edge.src_event_id == edge.dst_event_id:
            gates["T2_dag_acyclic"] = False
            errors.append(ValidationCounterexample("T2_dag_acyclic", f"dependencies[{idx}]", f"Self-loop dependency on {edge.src_event_id}.", edge.src_event_id, "Remove self-loop dependency."))
            continue
        deps.append(edge)
        adj[edge.src_event_id].append(edge.dst_event_id)

    # 注意（Bug R1 修复）：不再错误地因 `len(events) >= 2 and not deps` 拒绝合法的独立/并行零边 DAG！
    # 必要的数据依赖缺失将由下方的 I/O 契约生产者-消费者检查严格捕获。
    topo, cycle_nodes = _kahn_topo_and_cycle_check([e.event_id for e in events], deps)
    if cycle_nodes:
        gates["T2_dag_acyclic"] = False
        errors.append(
            ValidationCounterexample(
                "T2_dag_acyclic",
                "dependencies",
                f"Cycle detected in dependency DAG involving nodes: {cycle_nodes}.",
                str(cycle_nodes),
                "Break the dependency cycle so the event graph is a strict DAG.",
            )
        )

    # 检查 I/O 数据流生产者-消费者是否都有显式 DAG 路径且无逆序！
    producer_map: Dict[str, str] = {}
    topo_rank = {eid: i for i, eid in enumerate(topo)}
    for ev in events:
        for out_a in ev.io_contract.outputs:
            producer_map.setdefault(norm_token(out_a), ev.event_id)
    if not cycle_nodes:
        for ev in events:
            for in_a in ev.io_contract.inputs:
                prod_eid = producer_map.get(norm_token(in_a))
                if prod_eid and prod_eid != ev.event_id:
                    if not _has_path(adj, prod_eid, ev.event_id):
                        gates["T5_io_contracts_complete"] = False
                        errors.append(
                            ValidationCounterexample(
                                "T5_io_contracts_complete",
                                "dependencies",
                                f"Event {ev.event_id} consumes '{in_a}' produced by {prod_eid}, but no dependency path {prod_eid}->*{ev.event_id} exists.",
                                f"missing edge {prod_eid}->{ev.event_id}",
                                f"Add dependency edge [{prod_eid}, {ev.event_id}] in dependencies.",
                            )
                        )
                    elif topo_rank.get(prod_eid, 999) > topo_rank.get(ev.event_id, -1):
                        gates["T5_io_contracts_complete"] = False
                        errors.append(
                            ValidationCounterexample(
                                "T5_io_contracts_complete",
                                f"events.{ev.event_id}.inputs",
                                f"Event {ev.event_id} consumes '{in_a}' produced later by {prod_eid}.",
                                f"{ev.event_id} reads {in_a} before {prod_eid}",
                                f"Fix dependency direction so {prod_eid} precedes {ev.event_id}.",
                            )
                        )

    # ---- Gate T3: 并行组合法性检查 ----
    raw_par = candidate.get("parallel_groups") or []
    parallel_groups: List[List[str]] = []
    for idx, grp in enumerate(raw_par if isinstance(raw_par, list) else []):
        if not isinstance(grp, list) or len(grp) < 2:
            gates["T3_parallel_groups_valid"] = False
            errors.append(
                ValidationCounterexample(
                    "T3_parallel_groups_valid",
                    f"parallel_groups[{idx}]",
                    f"Invalid parallel group {grp!r}: every sublist must contain >=2 independent event_ids.",
                    str(grp),
                    "DELETE any empty [] or 1-element sublist from parallel_groups completely (use [] if no >=2 independent events remain).",
                )
            )
            continue
        clean_g = [str(x).strip() for x in grp if str(x or "").strip()]
        bad_g = [x for x in clean_g if x not in event_map]
        if bad_g:
            gates["T3_parallel_groups_valid"] = False
            errors.append(ValidationCounterexample("T3_parallel_groups_valid", f"parallel_groups[{idx}]", f"Parallel group references unknown event_ids: {bad_g}.", str(bad_g), "Use only declared event_ids."))
            continue
        conflict_pair = None
        for i in range(len(clean_g)):
            for j in range(i + 1, len(clean_g)):
                u, v = clean_g[i], clean_g[j]
                if _has_path(adj, u, v) or _has_path(adj, v, u):
                    conflict_pair = (u, v)
                    break
            if conflict_pair:
                break
        if conflict_pair:
            gates["T3_parallel_groups_valid"] = False
            errors.append(
                ValidationCounterexample(
                    "T3_parallel_groups_valid",
                    f"parallel_groups[{idx}]",
                    f"Events {conflict_pair} declared parallel have a directed dependency between them.",
                    str(conflict_pair),
                    f"Either REMOVE the spurious dependency edge between {conflict_pair} (if they truly run concurrently) OR remove them from parallel_groups (and delete the sublist if <2 remain).",
                )
            )
            continue
        parallel_groups.append(clean_g)

    # ---- Gate T4: 条件分支检查 ----
    raw_cb = candidate.get("conditional_branches") or []
    cond_branches: List[TaskConditionalBranch] = []
    for idx, cb in enumerate(raw_cb if isinstance(raw_cb, list) else []):
        if isinstance(cb, dict) and str(cb.get("condition") or "").strip():
            cond_branches.append(
                TaskConditionalBranch(
                    condition=str(cb.get("condition")).strip(),
                    true_event=str(cb.get("true_event") or "").strip(),
                    false_event=str(cb.get("false_event") or "").strip(),
                    branch_event_ids=[str(x).strip() for x in (cb.get("branch_event_ids") or []) if str(x or "").strip()],
                )
            )
    cond_hit = _COND_TRIGGER_RE.search(instruction) or _SPLIT_BRANCH_RE.search(instruction)
    if cond_hit and not cond_branches:
        gates["T4_conditional_branches_valid"] = False
        errors.append(
            ValidationCounterexample(
                "T4_conditional_branches_valid",
                "conditional_branches",
                "Task instruction contains explicit conditional branch logic, but conditional_branches is empty.",
                cond_hit.group(0),
                "Add explicit {condition, true_event, false_event, branch_event_ids} entries in conditional_branches.",
            )
        )

    # ---- Gate T6: R_i -> E_j 需求可追溯覆盖 + Bug R2 最终验收条件严审（零兜底！） ----
    # 6A. 合并确定性指令需求 + 规划器显式声明需求，并对每一条做独立覆盖验证（绝不轻信自填！）
    det_reqs = extract_deterministic_instruction_requirements(instruction, env_domain)
    planner_reqs_raw = candidate.get("requirements") if isinstance(candidate.get("requirements"), list) else []
    planner_reqs: List[Dict[str, Any]] = []
    for pr in planner_reqs_raw:
        if isinstance(pr, dict) and str(pr.get("req_id") or "").strip():
            planner_reqs.append({
                "req_id": str(pr.get("req_id")).strip(),
                "source": "planner_stage1",
                "clause": str(pr.get("clause") or ""),
                "required_action": str(pr.get("required_action") or pr.get("predicate") or ""),
                "required_object_hint": str(pr.get("required_object") or pr.get("object") or ""),
                "critical": bool(pr.get("critical", True)),
            })

    all_reqs: List[Dict[str, Any]] = list(planner_reqs) + list(det_reqs)
    req_to_ev: Dict[str, List[str]] = {}
    for rq in all_reqs:
        rid = rq["req_id"]
        matched_eids_r: List[str] = []
        for ev in events:
            ok_r, _ = _event_satisfies_requirement(rq, ev, env_domain)
            if ok_r:
                matched_eids_r.append(ev.event_id)
        req_to_ev[rid] = matched_eids_r
        if rq.get("critical", True) and not matched_eids_r:
            # 对于规划器自填需求或关键不可忽略动作（measure/focus_on/complete/open/deactivate/disable/refund/export/water/plant/mix/verify），立即硬拒绝！
            req_act = canonicalize_verb_minimal(rq.get("required_action", ""))
            is_hard_req = (rq["source"] == "planner_stage1") or (
                req_act in (
                    "focus_on", "complete", "submit", "open", "deactivate", "disable", "refund",
                    "export", "water", "plant", "mix", "measure", "verify", "redact", "rotate",
                    "quarantine", "decrypt", "split", "replay", "promote", "publish", "deploy",
                )
            )
            if is_hard_req:
                gates["T6_completeness_and_final_goal"] = False
                errors.append(
                    ValidationCounterexample(
                        "T6_completeness_and_final_goal",
                        "events",
                        f"Critical requirement {rid} ('{rq['clause']}' -> action='{req_act}') is NOT covered by any candidate event.",
                        f"unmapped_requirement:{rid}:{req_act}",
                        f"Add an explicit event covering requirement {rid} (action='{req_act}', object='{rq['required_object_hint']}') with valid I/O and dependencies.",
                    )
                )

    # 6B. Bug R2 修复：最终验收条件严格语义支撑检验（严禁兜底到 events[-1]！）
    final_criteria = [str(x).strip() for x in (candidate.get("final_acceptance_criteria") or []) if str(x or "").strip()]
    if not final_criteria:
        gates["T6_completeness_and_final_goal"] = False
        errors.append(ValidationCounterexample("T6_completeness_and_final_goal", "final_acceptance_criteria", "Missing final_acceptance_criteria.", "", "List all explicit end-to-end acceptance criteria required by the instruction."))

    crit_map: Dict[str, List[str]] = {}
    crit_evidence: Dict[str, Dict[str, Any]] = {}
    for fc in final_criteria:
        ev_info = _verify_final_acceptance_criterion_support(fc, events, env_domain, cond_branches=cond_branches)
        crit_evidence[fc] = ev_info
        crit_map[fc] = list(ev_info["matched_event_ids"])
        if not ev_info["supported"]:
            gates["T6_completeness_and_final_goal"] = False
            errors.append(
                ValidationCounterexample(
                    gate_id="T6_completeness_and_final_goal",
                    field_path="final_acceptance_criteria",
                    message=f"Final acceptance criterion '{fc}' lacks verified event support ({ev_info['missing_reason']}).",
                    evidence=str(ev_info),
                    required_fix=f"Add or update the required event(s) whose predicate and postcondition actually realize '{fc}' (no fallback to last event allowed).",
                )
            )

    # ---- Gate T7: 候选计划内部的环境可操作性核验（SW 禁止 activate 闭合容器 / AW 禁止虚构 app） ----
    affordance_notes: List[str] = []
    if strict_env_affordance:
        env_l = norm_token(env_domain)
        init_l = norm_token(initial_obs)
        if env_l == "scienceworld":
            for ev in events:
                ep = norm_token(ev.frame.slot3_predicate.canonical_value)
                eo = norm_token(ev.frame.slot5_object.canonical_value).replace("_", " ")
                if ep == "activate" and any(na in eo for na in _SW_NON_ACTIVATABLE_OBJECTS):
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            f"events.{ev.event_id}",
                            f"Unsupported ScienceWorld affordance: cannot 'activate' container/door '{ev.frame.slot5_object.canonical_value}'.",
                            f"predicate=activate, object={ev.frame.slot5_object.canonical_value}",
                            f"Use 'open' instead of 'activate' for '{ev.frame.slot5_object.canonical_value}' (verified in live SW: 'open bee hive').",
                        )
                    )
                if "door is closed" in init_l and "bee hive" in init_l and ep == "activate" and "bee" in eo:
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            f"events.{ev.event_id}",
                            "Initial observation states bee hive door is closed; 'activate' fails in ScienceWorld.",
                            "bee hive door is closed",
                            "Replace 'activate' with 'open' on 'bee hive'.",
                        )
                    )
            affordance_notes.append("checked_sw_affordances:non_activatable_containers_blocked")
        elif env_l == "appworld":
            plan_blob = norm_token(" ".join(f"{e.title} {e.frame.slot5_object.canonical_value} {' '.join(e.io_contract.inputs)} {e.frame.slot6_complement.instrument_or_tool.canonical_value} {e.frame.slot6_complement.target_or_destination.canonical_value}" for e in events))
            for bad_app in UNSUPPORTED_APPWORLD_APPS:
                if re.search(rf"\b{re.escape(bad_app)}(?:_token|_app|_api|\s+app|\s+api|\s+transactions|\s+events|\s+meetings)\b", plan_blob) or any(
                    re.search(rf"\b{re.escape(bad_app)}\b", norm_token(f"{e.frame.slot5_object.canonical_value} {e.frame.slot6_complement.instrument_or_tool.canonical_value} {e.frame.slot6_complement.target_or_destination.canonical_value}"))
                    and norm_token(e.frame.slot3_predicate.canonical_value) in ("login", "search", "list", "query", "delete", "create", "update", "retrieve")
                    for e in events
                ):
                    gates["T7_env_affordance_grounded"] = False
                    errors.append(
                        ValidationCounterexample(
                            "T7_env_affordance_grounded",
                            "events",
                            f"Unsupported AppWorld app '{bad_app}' referenced (official apps: {sorted(OFFICIAL_APPWORLD_APPS)}).",
                            f"unsupported_app:{bad_app}",
                            f"Do not fabricate APIs/tokens for non-existent AppWorld app '{bad_app}'; report UNSUPPORTED_ENVIRONMENT.",
                        )
                    )
            affordance_notes.append(f"checked_aw_official_apps:{len(OFFICIAL_APPWORLD_APPS)}")

    # ---- Gate T10 (R2-2): 三类事件粒度验证与复合展开门禁 ----
    granularity_dict: Dict[str, Any] = {}
    if enable_granularity_gate and events and not instr_env_conflicts:
        from v700_clean.core.event_granularity import verify_event_granularity

        g_rep = verify_event_granularity(
            instruction=instruction,
            env_domain=env_domain,
            events=events,
            raw_events=raw_events if isinstance(raw_events, list) else None,
            annotated_atomic_ops=annotated_atomic_ops,
        )
        granularity_dict = g_rep.to_dict()
        if not g_rep.passed:
            gates["T10_event_granularity_verified"] = False
            errors.extend(g_rep.counterexamples)

    # 汇总三态（PLAN_VERIFIED / PLAN_UNVERIFIED / UNSUPPORTED_ENVIRONMENT）
    if instr_env_conflicts or env_status == EnvGroundingStatus.UNSUPPORTED_ENVIRONMENT:
        final_status = PlanStatus.UNSUPPORTED_ENVIRONMENT
        passed = False
        exec_status = ExecutionStatus.BLOCKED_UNVERIFIED
    elif len(errors) == 0:
        final_status = PlanStatus.PLAN_VERIFIED
        passed = True
        exec_status = ExecutionStatus.NOT_EXECUTED_PLAN_ONLY
    else:
        final_status = PlanStatus.PLAN_UNVERIFIED
        passed = False
        exec_status = ExecutionStatus.BLOCKED_UNVERIFIED

    contract.status = final_status
    contract.env_grounding_status = env_status
    contract.execution_status = exec_status

    raw_clause_map = candidate.get("clause_to_event_map") if isinstance(candidate.get("clause_to_event_map"), dict) else {}
    ev_evidence = CompletenessEvidence(
        clause_to_event_map={str(k): [str(x) for x in (v if isinstance(v, list) else [v])] for k, v in raw_clause_map.items()},
        requirements=all_reqs,
        requirement_to_event_map=req_to_ev,
        criteria_to_event_map=crit_map,
        criteria_evidence=crit_evidence,
        io_producer_map=producer_map,
        env_affordance_checks=affordance_notes,
        unsupported_env_conflicts=instr_env_conflicts,
        granularity_audit=granularity_dict,
    )
    return CompiledTaskStructure(
        task_contract=contract,
        event_list=events,
        dependencies=deps,
        parallel_groups=parallel_groups,
        conditional_branches=cond_branches,
        intermediate_states=intermediate_states,
        final_acceptance_criteria=final_criteria,
        completeness_evidence=ev_evidence,
        validation_report=ValidationReport(
            status=final_status,
            passed=passed,
            hard_errors=errors,
            warnings=warnings,
            gate_results=gates,
            env_grounding_status=env_status,
            execution_status=exec_status,
        ),
    )
