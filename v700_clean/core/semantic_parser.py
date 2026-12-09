"""Phase 1B: 事件语义解析与参数语义角色校验（Event Semantic Parser & Role Validator）。

职责边界（严格遵循 §4.2）：
- LLM 负责提出候选结构化解析（或由确定性句法/语义解析器对标准命令与自然语言事件陈述执行可复现解析）；
- 程序负责：
  1. 六大语法槽位零省略补全与严格角色分离（主语 vs 受事宾语、状态修饰 vs 核心动作谓词、工具/手段 vs 目的地/容器、量词与多重硬约束）；
  2. 拒绝运行期未验证实体/占位符成为显式形参（Requirement 5）；
  3. 拒绝缺失验证字段默认放行（Requirement 4）；
  4. 确定性编译五元组 `<D_S, I, G, O, C, J>` 与 `stage_kind`、`conditional_branches`。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from v700_clean.core.event_semantics import (
    ComplementSlot,
    ConditionalBranchSpec,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SlotScope,
    StageKind,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    is_runtime_or_placeholder_value,
    norm_token,
    strict_bool_gate,
)
from v700_clean.core.security import detect_secrets

# ==============================================================================
# 1. 通用语言学词法表（领域无关的动词规约、静态形容词态、量词、工具/目的地/约束介词）
# ==============================================================================

# 英语动词词形 -> 规范核心事件谓词（统一时态/三单/常见近义动词，不硬编码具体任务答案）
_VERB_LEMMA_MAP: Dict[str, str] = {
    # 物理/操作类
    "pick": "pick_up",
    "grab": "pick_up",
    "collect": "pick_up",
    "gather": "pick_up",
    "retrieve": "retrieve",
    "fetch": "retrieve",
    "get": "retrieve",
    "find": "locate",
    "locate": "locate",
    "search": "search",
    "query": "query",
    "list": "list",
    "show": "list",
    "check": "inspect",
    "inspect": "inspect",
    "examine": "examine",
    "read": "read",
    "focus": "focus_on",
    "move": "move",
    "put": "move",
    "place": "move",
    "store": "move",
    "insert": "move",
    "deposit": "move",
    "transfer": "transfer",
    "send": "send",
    "sent": "send",
    "pay": "pay",
    "paid": "pay",
    "refund": "refund",
    "refunded": "refund",
    "request": "request",
    "requested": "request",
    "email": "email",
    "emailed": "email",
    "message": "message",
    "messaged": "message",
    "invite": "invite",
    "invited": "invite",
    "reply": "reply",
    "replied": "reply",
    "call": "call",
    "called": "call",
    "notify": "notify",
    "notified": "notify",
    "follow": "follow",
    "followed": "follow",
    "unfollow": "unfollow",
    "unfollowed": "unfollow",
    "like": "like",
    "liked": "like",
    "unlike": "unlike",
    "filter": "filter",
    "filtered": "filter",
    "sort": "sort",
    "sorted": "sort",
    "group": "group",
    "count": "count",
    "calculate": "calculate",
    "compute": "calculate",
    "measure": "measure",
    "measured": "measure",
    "test": "test",
    "tested": "test",
    "verify": "verify",
    "verified": "verify",
    "heat": "heat",
    "heated": "heat",
    "boil": "boil",
    "boiled": "boil",
    "melt": "melt",
    "melted": "melt",
    "freeze": "freeze",
    "froze": "freeze",
    "cool": "cool",
    "cooled": "cool",
    "mix": "mix",
    "mixed": "mix",
    "pour": "pour",
    "poured": "pour",
    "water": "water",
    "watered": "water",
    "plant": "plant",
    "planted": "plant",
    "grow": "grow",
    "grew": "grow",
    "pollinate": "pollinate",
    "pollinates": "pollinate",
    "pollinated": "pollinate",
    "attract": "attract",
    "attracts": "attract",
    "attracted": "attract",
    "open": "open",
    "opened": "open",
    "close": "close",
    "closed": "close",
    "activate": "activate",
    "activated": "activate",
    "deactivate": "deactivate",
    "deactivated": "deactivate",
    "enable": "enable",
    "enabled": "enable",
    "disable": "disable",
    "disabled": "disable",
    "turn": "toggle",
    "switch": "toggle",
    "connect": "connect",
    "connected": "connect",
    "disconnect": "disconnect",
    "disconnected": "disconnect",
    "use": "use",
    "used": "use",
    "teleport": "teleport",
    "teleported": "teleport",
    "navigate": "navigate",
    "wait": "wait",
    "create": "create",
    "created": "create",
    "add": "add",
    "added": "add",
    "remove": "remove",
    "removed": "remove",
    "delete": "delete",
    "deleted": "delete",
    "update": "update",
    "updated": "update",
    "modify": "modify",
    "modified": "modify",
    "shift": "shift",
    "shifted": "shift",
    "set": "set",
    "mark": "mark",
    "marked": "mark",
    "export": "export",
    "exported": "export",
    "download": "download",
    "upload": "upload",
    "log": "login",
    "login": "login",
    "authenticate": "login",
    "archive": "archive",
    "archived": "archive",
    "cancel": "cancel",
    "cancelled": "cancel",
    "canceled": "cancel",
    "approve": "approve",
    "approved": "approve",
    "reject": "reject",
    "rejected": "reject",
    "assign": "assign",
    "assigned": "assign",
    "deliver": "deliver",
    "delivered": "deliver",
    "charge": "charge",
    "charged": "charge",
    "block": "block",
    "blocked": "block",
    "clean": "clean",
    "cleaned": "clean",
    "wash": "clean",
    "washed": "clean",
    "cook": "cook",
    "cooked": "cook",
    "slice": "slice",
    "sliced": "slice",
    "submit": "submit",
    "complete": "complete",
    "buy": "buy",
    "bought": "buy",
    "sell": "sell",
    "sold": "sell",
    "borrow": "borrow",
    "borrowed": "borrow",
    "lend": "lend",
    "lent": "lend",
    "review": "review",
    "reviewed": "review",
    "report": "report",
    "reported": "report",
}

# 动词短语组合规则（保留复合谓词精确语义）
_PHRASAL_VERBS: Dict[Tuple[str, str], str] = {
    ("pick", "up"): "pick_up",
    ("focus", "on"): "focus_on",
    ("look", "at"): "look_at",
    ("look", "around"): "look_around",
    ("log", "in"): "login",
    ("log", "into"): "login",
    ("sign", "in"): "login",
    ("turn", "on"): "activate",
    ("turn", "off"): "deactivate",
    ("switch", "on"): "activate",
    ("switch", "off"): "deactivate",
    ("put", "down"): "place",
    ("set", "up"): "create",
    ("shut", "down"): "deactivate",
    ("check", "out"): "checkout",
    ("pay", "back"): "refund",
    ("send", "back"): "refund",
    ("reply", "to"): "reply",
}

# 常见处于名词前的状态/属性分词修饰语（用于区分状态定语 vs 动作谓词！）
_PARTICIPLE_AND_STATE_MODIFIERS: frozenset[str] = frozenset({
    "heated", "boiled", "melted", "frozen", "cooled", "chilled", "warm", "hot", "cold",
    "open", "opened", "closed", "locked", "unlocked", "broken", "damaged", "repaired",
    "clean", "cleaned", "dirty", "washed", "sliced", "cooked", "raw", "ripe", "grown", "mature",
    "enabled", "disabled", "active", "inactive", "muted", "unmuted", "archived", "deleted",
    "read", "unread", "sent", "received", "pending", "completed", "cancelled", "canceled",
    "paid", "unpaid", "refunded", "overdue", "expired", "upcoming", "recent", "latest",
    "followed", "unfollowed", "liked", "disliked", "saved", "public", "private", "shared",
    "conductive", "non-conductive", "nonconductive", "insulating", "metallic", "liquid", "solid", "gaseous",
    "classical", "rock", "jazz", "pop", "r&b", "electronic", "acoustic",
    "living", "non-living", "nonliving", "unknown", "known", "existing", "pre-existing",
    "qualified", "selected", "verified", "valid", "invalid", "empty", "full", "available",
})

# 纯只读/信息查询谓词集合（用于准确标定 stage_kind）
_INFO_QUERY_PREDICATES: frozenset[str] = frozenset({
    "list", "search", "query", "inspect", "examine", "read", "look_at", "look_around",
    "count", "calculate", "locate", "verify", "filter", "sort", "group",
})

# 英文基数词 -> 整数
_WORD_NUMBERS: Dict[str, int] = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

# 冠词与冗余指示词
_LEADING_DETERMINERS = re.compile(r"^(?:the|a|an|this|that|these|those|my|our|their|its|his|her)\s+", re.I)


def _canonicalize_verb(word: str) -> Optional[str]:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return None
    if w in _VERB_LEMMA_MAP:
        return _VERB_LEMMA_MAP[w]
    # 处理规则三单 / 过去式后缀（如 follows -> follow, disables -> disable）
    if w.endswith("ies") and len(w) > 4 and (w[:-3] + "y") in _VERB_LEMMA_MAP:
        return _VERB_LEMMA_MAP[w[:-3] + "y"]
    if w.endswith("es") and len(w) > 3 and w[:-2] in _VERB_LEMMA_MAP:
        return _VERB_LEMMA_MAP[w[:-2]]
    if w.endswith("s") and len(w) > 3 and w[:-1] in _VERB_LEMMA_MAP:
        return _VERB_LEMMA_MAP[w[:-1]]
    if w.endswith("ed") and len(w) > 4:
        if w[:-2] in _VERB_LEMMA_MAP:
            return _VERB_LEMMA_MAP[w[:-2]]
        if w[:-1] in _VERB_LEMMA_MAP:
            return _VERB_LEMMA_MAP[w[:-1]]
    return None


def _strip_det(phrase: str) -> str:
    s = str(phrase or "").strip().strip(".,;:!?")
    s = _LEADING_DETERMINERS.sub("", s).strip()
    return s


def _extract_quantifier_and_attrs(np: str) -> Tuple[QuantifierKind, Optional[int], List[str], str]:
    """从名词短语中分离量词（exists_1 / exists_k / forall）、前置状态/属性定语与核心名词宾语。"""
    s = str(np or "").strip().strip(".,;:!?")
    quant = QuantifierKind.EXISTS_1
    q_count: Optional[int] = None

    # 1. 检测全称量词
    m_all = re.match(r"^(?:all|every|each)\s+(?:of\s+)?(?:the\s+)?(.+)$", s, re.I)
    if m_all:
        quant = QuantifierKind.FORALL
        s = m_all.group(1).strip()
    else:
        # 2. 检测定数量词（如 "3 banana seeds", "two metal pots", "at least 2 cups"）
        m_num = re.match(r"^(?:exactly\s+|at\s+least\s+)?(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(.+)$", s, re.I)
        if m_num:
            raw_n = m_num.group(1).lower()
            n_val = int(raw_n) if raw_n.isdigit() else _WORD_NUMBERS[raw_n]
            if n_val >= 2:
                quant = QuantifierKind.EXISTS_K
                q_count = n_val
            s = m_num.group(2).strip()
        else:
            m_sev = re.match(r"^(?:several|multiple)\s+(.+)$", s, re.I)
            if m_sev:
                quant = QuantifierKind.EXISTS_K
                q_count = 2
                s = m_sev.group(1).strip()

    s = _strip_det(s)

    # 3. 剥离核心名词前的状态/属性定语（如 "heated cup" -> attr=["heated"], head="cup"）
    tokens = s.split()
    attrs: List[str] = []
    # 保护特殊复合固定名（如 "unknown substance M" 保留 "unknown" 作为属性、核心对象 "substance M"；若只剩 1 词则不剥离）
    while len(tokens) >= 2:
        t0 = tokens[0].lower().strip(",")
        if t0 in _PARTICIPLE_AND_STATE_MODIFIERS:
            attrs.append(t0)
            tokens.pop(0)
        elif t0 == "non" and len(tokens) >= 3 and f"non-{tokens[1].lower()}" in _PARTICIPLE_AND_STATE_MODIFIERS:
            attrs.append(f"non-{tokens[1].lower()}")
            tokens = tokens[2:]
        else:
            break

    head = " ".join(tokens).strip()
    return quant, q_count, attrs, head


def _split_constraints_and_adverbials(text: str) -> Tuple[str, List[str], List[str], List[str], List[ConditionalBranchSpec]]:
    """剥离条件分支、排斥/硬约束、状语与结果补语，保证 100% 保留全部关键约束不丢失。"""
    s = str(text or "").strip().rstrip(".")
    constraints: List[str] = []
    exclusions: List[str] = []
    adverbials: List[str] = []
    branches: List[ConditionalBranchSpec] = []

    # 0. 条件分支：if <cond> [then] <act1> else/otherwise <act2>
    m_cond = re.search(
        r"\bif\s+([^,;]+?)\s*(?:,?\s*then\s+|,\s*)([^;]+?)\s*(?:;|\s*,?\s*(?:otherwise|else)\s+)(.+)$",
        s,
        re.I,
    )
    if m_cond:
        cond_txt = m_cond.group(1).strip()
        b1 = m_cond.group(2).strip()
        b2 = m_cond.group(3).strip()
        branches.append(ConditionalBranchSpec(condition=cond_txt, outcome_or_action=b1))
        branches.append(ConditionalBranchSpec(condition=f"not ({cond_txt})", outcome_or_action=b2))
        constraints.append(f"if {cond_txt}")
        # 保留主句前缀（如有）或用条件动作作为核心语义主体
        prefix = s[: m_cond.start()].strip(" ,;:")
        s = prefix if prefix else b1

    # 1. 显式禁止/否定约束（do not ..., never ..., must not ..., without ...）
    neg_patterns = [
        (r"\b(?:without)\s+([^,;]+?)(?=$|,|;|\s+(?:except|excluding|before|after|using|via|with|into|to|on|onto|only\s+if)\b)", "adverbial_and_constraint"),
        (r"\b(?:do\s+not|don't|never|must\s+not|not\s+to)\s+([^,;]+?)(?=$|,|;)", "constraint"),
    ]
    for pat, kind in neg_patterns:
        for m in list(re.finditer(pat, s, re.I)):
            phrase = m.group(0).strip()
            constraints.append(phrase)
            if kind == "adverbial_and_constraint":
                adverbials.append(phrase)
        s = re.sub(pat, " ", s, flags=re.I)

    # 2. 排斥子句（except ..., excluding ..., other than ..., besides ...）
    excl_pat = r"\b(?:except(?:\s+for)?|excluding|other\s+than|besides)\s+([^,;]+?)(?=$|,|;|\s+(?:before|after|without|using|via|until|only\s+if)\b)"
    for m in list(re.finditer(excl_pat, s, re.I)):
        raw_ex = _strip_det(m.group(1).strip().strip("'\""))
        if raw_ex:
            exclusions.append(raw_ex)
            constraints.append(m.group(0).strip())
    s = re.sub(excl_pat, " ", s, flags=re.I)

    # 3. 数值/时间/条件硬约束（with at least N ..., over N ..., above/below N ..., >= N, <= N, before DATE, after DATE, only if ...）
    hard_c_pats = [
        r"\bonly\s+(?:if|when)\s+([^,;]+?)(?=$|,|;)",
        r"\b(?:with\s+)?(?:at\s+least|at\s+most|more\s+than|less\s+than|over|under|above|below|>=|<=|>|<)\s+[\d.\-]+\s*[a-zA-Z°%$]*\s*[a-zA-Z_]*(?=$|,|;|\s+(?:and|before|after|to|into|in|on|via|using)\b)",
        r"\b(?:before|after|since|until|during|between)\s+(?:\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}|[A-Za-z0-9_\s'-]{2,35}?)(?=$|,|;|\s+(?:using|via|with|into|to|on|and)\b)",
    ]
    for pat in hard_c_pats:
        for m in list(re.finditer(pat, s, re.I)):
            val = m.group(0).strip()
            if val and val not in constraints:
                constraints.append(val)
                if re.match(r"^(?:before|after|since|until|during|only\s+if|only\s+when)\b", val, re.I):
                    adverbials.append(val)
        s = re.sub(pat, " ", s, flags=re.I)

    s = re.sub(r"\s+", " ", s).strip(" ,;:")
    return s, constraints, exclusions, adverbials, branches


def _extract_result_predicative(text: str) -> Tuple[str, str]:
    """抽取结果补语（as <state>, into <state> when mark/set/convert, to become <state>）。"""
    # 如 "mark the email as unread" -> result_predicative="unread"
    m = re.search(r"\b(?:as|to\s+become|until\s+it\s+(?:is|becomes))\s+([a-zA-Z0-9_\-\s]+?)(?=$|,|;|\s+(?:using|via|with|in|on|to|into)\b)", text, re.I)
    if m:
        res = _strip_det(m.group(1).strip())
        rest = (text[: m.start()] + " " + text[m.end() :]).strip()
        return re.sub(r"\s+", " ", rest), res
    return text, ""


def _extract_tool_and_destination(predicate: str, tail: str) -> Tuple[str, str, str]:
    """精确区分工具/手段补语 (instrument_or_tool) 与目的地/容器补语 (target_or_destination)。

    核心区分原则（零任务硬编码，基于标准英语介词语义角色）：
    - `using X`, `via X`, `by means of X`, `with X`（工具/手段介词）-> `instrument_or_tool`；
    - `to X`, `into X`, `onto X`, `inside X`, `at X`, `on X`（有向目标/容器/位置介词；
      注意 `use TOOL on TARGET` 时 `on TARGET` 是受事目标而非工具！；`measure OBJ with TOOL in LOC` 时 `with TOOL` 是工具、`in LOC` 是目的地/位置）-> `target_or_destination`；
    - 避免把受事宾语与工具/目的地混淆。
    """
    s = str(tail or "").strip()
    tool = ""
    dest = ""

    # 1. 优先抽取明确的工具/手段短语：using / via / through / with（排除 `with at least...` 已在约束层剥离）
    tool_pat = re.compile(
        r"\b(?:using|via|through|by\s+using|with)\s+([^,;]+?)(?=$|,|;|\s+(?:into|onto|to|inside|in|on|at|from|as|for)\b)",
        re.I,
    )
    m_tool = tool_pat.search(s)
    if m_tool:
        tool = _strip_det(m_tool.group(1).strip())
        s = (s[: m_tool.start()] + " " + s[m_tool.end() :]).strip()
        s = re.sub(r"\s+", " ", s)

    # 2. 抽取明确的目的地/接收者/容器短语：into / onto / inside / to / at / in / on
    #    特殊语法校验：当谓词为 `use` 且形如 `use <tool> on <target>` 时，首宾语是工具、`on <target>` 是受事对象，交由上层处理！
    if predicate != "use":
        dest_pat = re.compile(
            r"\b(?:into|onto|inside|to|at|in|on)\s+([^,;]+?)(?=$|,|;|\s+(?:using|via|through|with|from|as|for)\b)",
            re.I,
        )
        m_dest = dest_pat.search(s)
        if m_dest:
            dest = _strip_det(m_dest.group(1).strip())
            s = (s[: m_dest.start()] + " " + s[m_dest.end() :]).strip()
            s = re.sub(r"\s+", " ", s)

    # 3. 处理剥离目的地后尾部残余的 `using/via/with`（如 `put X into box using tongs`）
    if not tool:
        m_tool2 = tool_pat.search(s)
        if m_tool2:
            tool = _strip_det(m_tool2.group(1).strip())
            s = (s[: m_tool2.start()] + " " + s[m_tool2.end() :]).strip()
            s = re.sub(r"\s+", " ", s)

    # 4. 剥离 `from <source>`（若尚未确定目的地且谓词是检索/取物，source 作为来源修饰保留在余段或单独处理）
    s = re.sub(r"\s+", " ", s).strip(" ,;:")
    return s, tool, dest


def _find_subject_and_predicate(clause: str) -> Tuple[str, str, str]:
    """区分祈使句（省略主语 -> agent）与陈述句（显式施事主语 -> subject），准确切分 (subject, predicate, remainder)。"""
    words = clause.split()
    if not words:
        return "agent", "unspecified", ""

    # 情形 A：句首就是核心动词（祈使句，主语省略为 agent）
    # 先检双词短语动词（pick up, focus on, log into, turn off 等）
    if len(words) >= 2:
        p2 = _PHRASAL_VERBS.get((words[0].lower(), words[1].lower()))
        if p2:
            return "agent", p2, " ".join(words[2:]).strip()
    v0 = _canonicalize_verb(words[0])
    if v0:
        return "agent", v0, " ".join(words[1:]).strip()

    # 情形 B：显式主语 + 谓语动词（如 "Robert sent a Venmo payment to the supervisor", "The bee pollinates the banana flower"）
    # 扫描第一个不被冠词/形容词前置的动词位置（跳过索引 0，避免把修饰主语的词误作主语动词）
    for i in range(1, min(len(words), 7)):
        # 检查助动词 + 动词（如 "must disable", "should send", "will refund"）
        if words[i].lower() in ("must", "should", "will", "shall", "can", "needs", "need") and i + 1 < len(words):
            subj = _strip_det(" ".join(words[:i]))
            sub_words = words[i + 1 :]
            if sub_words and sub_words[0].lower() == "to":
                sub_words = sub_words[1:]
            if len(sub_words) >= 2 and (sub_words[0].lower(), sub_words[1].lower()) in _PHRASAL_VERBS:
                return subj or "agent", _PHRASAL_VERBS[(sub_words[0].lower(), sub_words[1].lower())], " ".join(sub_words[2:]).strip()
            vc = _canonicalize_verb(sub_words[0]) if sub_words else None
            if vc:
                return subj or "agent", vc, " ".join(sub_words[1:]).strip()

        # 检查 "is/are/was <state>" 状态句（区别于主动动作句！）
        if words[i].lower() in ("is", "are", "was", "were") and i + 1 < len(words):
            subj = _strip_det(" ".join(words[:i]))
            pred_state = " ".join(words[i + 1 :]).strip()
            return subj or "agent", "assert_state", pred_state

        # 双词短语动词
        if i + 1 < len(words):
            p2 = _PHRASAL_VERBS.get((words[i].lower(), words[i + 1].lower()))
            if p2:
                subj = _strip_det(" ".join(words[:i]))
                return subj or "agent", p2, " ".join(words[i + 2 :]).strip()

        vi = _canonicalize_verb(words[i])
        if vi:
            # 防止把名词前状态分词（如 "the heated cup" 中 i=1 的 heated）误判成谓语：
            # 若其后仍有真正的谓语动词，则继续向后找！
            if words[i].lower() in _PARTICIPLE_AND_STATE_MODIFIERS and any(
                _canonicalize_verb(w) is not None for w in words[i + 1 : min(len(words), i + 5)]
            ):
                continue
            subj = _strip_det(" ".join(words[:i]))
            return subj or "agent", vi, " ".join(words[i + 1 :]).strip()

    return "agent", "unspecified", clause


def parse_event_text_to_frame(
    text: str,
    env_domain: str,
    default_precond_note: str = "default_in_env",
    provenance_task_id: Optional[str] = None,
) -> EventSemanticFrame:
    """确定性事件语义解析器：将任务/子任务自然语言陈述解析为完整零省略的 `EventSemanticFrame`。

    设计目标：
    - 精确区分核心谓词、施事主语、受事宾语、前置状态定语 vs 核心动作、工具 vs 目的地、量词与多重约束；
    - 全过程纯程序确定性、零外部 LLM 依赖、零单题硬编码。
    """
    raw_text = str(text or "").strip()
    core_clause, constraints, exclusions, adverbials, branches = _split_constraints_and_adverbials(raw_text)
    core_clause, result_pred = _extract_result_predicative(core_clause)

    subj_str, pred_str, remainder = _find_subject_and_predicate(core_clause)

    # 处理系表状态陈述句（"The cup is heated", "The alarm is disabled" -> stage_kind=INFO_QUERY, predicate=assert_state）
    if pred_str == "assert_state":
        obj_str = subj_str
        subj_str = "agent"
        res_state = _strip_det(remainder)
        s0 = EnvContextSlot(
            env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"),
            default_precond_note=default_precond_note,
        )
        s1 = SubjectWithAttrSlot()
        s2 = [SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="adverbial") for a in adverbials] or [SlotScope.default_env("adverbial")]
        s3 = SlotScope(canonical_value="assert_state", domain_type=DomainType.CONCRETE, semantic_role="predicate", raw_phrase="is " + res_state)
        s4 = ObjectModifierSlot(
            obj_attrs=[SlotScope(canonical_value=res_state or "default_in_env", domain_type=DomainType.CONCRETE if res_state else DomainType.DEFAULT_IN_ENV, semantic_role="obj_attr")],
            obj_attr_pred=SlotScope(canonical_value=res_state or "default_in_env", domain_type=DomainType.CONCRETE if res_state else DomainType.DEFAULT_IN_ENV, semantic_role="obj_attr_pred"),
        )
        prov = {obj_str: [provenance_task_id]} if (provenance_task_id and obj_str) else {}
        s5 = SlotScope(
            canonical_value=obj_str or "default_in_env",
            domain_type=DomainType.CONCRETE if obj_str else DomainType.DEFAULT_IN_ENV,
            semantic_role="object",
            verified_instances=(obj_str,) if (provenance_task_id and obj_str) else (),
            provenance=prov,
            is_task_arg=bool(obj_str and not is_runtime_or_placeholder_value(obj_str)),
            slot_name="target_entity",
        )
        s6 = ComplementSlot(
            result_predicative=SlotScope(canonical_value=res_state or "default_in_env", domain_type=DomainType.CONCRETE if res_state else DomainType.DEFAULT_IN_ENV, semantic_role="result_predicative"),
            extra_constraint=SlotScope(
                canonical_value="; ".join(constraints) if constraints else "default_in_env",
                domain_type=DomainType.CONCRETE if constraints else DomainType.DEFAULT_IN_ENV,
                semantic_role="constraint",
                exclusions=tuple(exclusions),
            ),
        )
        ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, s5, s6)
        return EventSemanticFrame(
            slot0_env_context=s0,
            slot1_subject_with_attr=s1,
            slot2_adverbials=s2,
            slot3_predicate=s3,
            slot4_object_modifier=s4,
            slot5_object=s5,
            slot6_complement=s6,
            five_tuple=ft,
            polarity_tag="assert_state",
            stage_kind=StageKind.INFO_QUERY,
            conditional_branches=branches,
        )

    # 处理 `use <tool> on <target> [in <loc>]` 特殊工具动词结构：
    # 明确把 `<tool>` 放进 `slot6.instrument_or_tool`，把 `<target>` 放进 `slot5.object`！
    tool_str = ""
    dest_str = ""
    obj_phrase = remainder
    if pred_str == "use":
        m_use = re.match(r"^(.+?)\s+on\s+(.+)$", remainder, re.I)
        if m_use:
            tool_str = _strip_det(m_use.group(1))
            rest_after_on = m_use.group(2).strip()
            obj_phrase, extra_tool, dest_str = _extract_tool_and_destination("apply_tool", rest_after_on)
            if not tool_str and extra_tool:
                tool_str = extra_tool
        else:
            obj_phrase, tool_str, dest_str = _extract_tool_and_destination(pred_str, remainder)
    else:
        # 处理 "from <source> to/into <dest>" 或 "in <loc>"
        # 注意："pick up X from Y" 中 from Y 记为来源约束/位置；"send X to Y via Z" 中 via Z 为工具、to Y 为目的地
        obj_phrase, tool_str, dest_str = _extract_tool_and_destination(pred_str, remainder)
        m_from = re.search(r"\bfrom\s+([^,;]+)$", obj_phrase, re.I)
        if m_from:
            src_val = _strip_det(m_from.group(1))
            obj_phrase = obj_phrase[: m_from.start()].strip()
            if src_val:
                constraints.append(f"from {src_val}")

    # 当动词是 teleport/navigate/login 时，唯一目标常在 `dest_str` 里（如 "teleport to kitchen", "log into Venmo"）
    if pred_str in ("teleport", "navigate", "login") and not obj_phrase and dest_str:
        obj_phrase = dest_str

    quant, q_count, obj_attrs_list, obj_head = _extract_quantifier_and_attrs(obj_phrase)

    # 剥离主语定语（如有）
    _, _, subj_attrs_list, subj_head = _extract_quantifier_and_attrs(subj_str)
    if not subj_head:
        subj_head = "agent"

    def _mk_arg_slot(val: str, role: str, sname: str, excl: Sequence[str] = ()) -> SlotScope:
        v = str(val or "").strip()
        if not v or norm_token(v) == "default_in_env":
            return SlotScope(
                canonical_value="default_in_env",
                domain_type=DomainType.DEFAULT_IN_ENV,
                semantic_role=role,
                exclusions=tuple(excl),
                is_task_arg=False,
            )
        if is_runtime_or_placeholder_value(v):
            return SlotScope.runtime_discovered(semantic_role=role, raw_phrase=v)
        prov = {v: [provenance_task_id]} if provenance_task_id else {}
        return SlotScope(
            canonical_value=v,
            domain_type=DomainType.CONCRETE,
            semantic_role=role,
            raw_phrase=v,
            exclusions=tuple(excl),
            verified_instances=(v,) if provenance_task_id else (),
            provenance=prov,
            is_task_arg=True,
            slot_name=sname,
        )

    s0 = EnvContextSlot(
        env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"),
        default_precond_note=default_precond_note,
    )
    s1 = SubjectWithAttrSlot(
        subject=SlotScope.default_agent()
        if norm_token(subj_head) == "agent"
        else SlotScope(
            canonical_value=subj_head,
            domain_type=DomainType.CONCRETE,
            semantic_role="subject",
            raw_phrase=subj_str,
            var_type="Agent",
            is_task_arg=False,
        ),
        subj_attrs=[SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="subj_attr") for a in subj_attrs_list]
        or [SlotScope.default_env("subj_attr")],
    )
    s2 = [SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="adverbial") for a in adverbials] or [
        SlotScope.default_env("adverbial")
    ]
    s3 = SlotScope(
        canonical_value=pred_str,
        domain_type=DomainType.CONCRETE,
        semantic_role="predicate",
        raw_phrase=pred_str,
        var_type="Predicate",
        is_task_arg=False,
    )
    attr_slots = [SlotScope(canonical_value=a, domain_type=DomainType.CONCRETE, semantic_role="obj_attr") for a in obj_attrs_list] or [
        SlotScope.default_env("obj_attr")
    ]
    s4 = ObjectModifierSlot(
        obj_attrs=attr_slots,
        obj_attr_pred=SlotScope(
            canonical_value=obj_attrs_list[0],
            domain_type=DomainType.CONCRETE,
            semantic_role="obj_attr_pred",
        )
        if obj_attrs_list
        else SlotScope.default_env("obj_attr_pred"),
        quantifier=quant,
        quant_count=q_count,
    )
    s5 = _mk_arg_slot(obj_head, role="object", sname="target_object", excl=exclusions)
    s6 = ComplementSlot(
        instrument_or_tool=_mk_arg_slot(tool_str, role="instrument", sname="tool_instrument"),
        target_or_destination=_mk_arg_slot(dest_str, role="destination", sname="target_destination"),
        result_predicative=SlotScope(
            canonical_value=result_pred,
            domain_type=DomainType.CONCRETE,
            semantic_role="result_predicative",
        )
        if result_pred
        else SlotScope.default_env("result_predicative"),
        extra_constraint=SlotScope(
            canonical_value="; ".join(dict.fromkeys(constraints)),
            domain_type=DomainType.CONCRETE,
            semantic_role="constraint",
            exclusions=tuple(exclusions),
        )
        if constraints
        else SlotScope.default_env("constraint"),
    )

    if branches:
        skind = StageKind.CONDITIONAL_BRANCH
    elif pred_str in ("submit", "complete"):
        skind = StageKind.FINAL_COMMIT
    elif pred_str in _INFO_QUERY_PREDICATES:
        skind = StageKind.INFO_QUERY
    else:
        skind = StageKind.STATE_CHANGE

    ft = compile_five_tuple_from_slots(s0, s1, s2, s3, s4, s5, s6)
    return EventSemanticFrame(
        slot0_env_context=s0,
        slot1_subject_with_attr=s1,
        slot2_adverbials=s2,
        slot3_predicate=s3,
        slot4_object_modifier=s4,
        slot5_object=s5,
        slot6_complement=s6,
        five_tuple=ft,
        polarity_tag=pred_str,
        stage_kind=skind,
        conditional_branches=branches,
    )


# ==============================================================================
# 2. LLM 候选解析结果程序硬核验与编译（LLM 提候选 + 程序硬校验 §4.2）
# ==============================================================================

def compile_and_validate_llm_frame_candidate(
    candidate: Dict[str, Any],
    env_domain: str,
    strict_verified: bool = False,
) -> Tuple[Optional[EventSemanticFrame], List[str]]:
    """接收 LLM 提出的结构化事件语义候选 JSON，执行 fail-closed 程序硬核验并确定性编译五元组。"""
    errors: List[str] = []
    if not isinstance(candidate, dict):
        return None, ["candidate_not_dict"]

    # 强制必填核心槽位存在（绝不静默默认放行）
    for req_key in ("subject", "predicate", "object"):
        if req_key not in candidate or not str(candidate.get(req_key) or "").strip():
            errors.append(f"missing_required_candidate_key:{req_key}")
    if errors:
        return None, errors

    # 敏感凭据拦截
    if detect_secrets(str(candidate), include_email_pii=False):
        return None, ["secret_detected_in_frame_candidate"]

    # 如候选附带显式验证标志，走 fail-closed 布尔门禁
    if "verified" in candidate or "approved" in candidate:
        req_bools = [k for k in ("verified", "approved") if k in candidate]
        ok_b, b_errs = strict_bool_gate(candidate, required_true_keys=req_bools)
        if not ok_b:
            return None, b_errs

    def _build_slot(raw: Any, role: str, sname: str, default_val: str = "default_in_env") -> SlotScope:
        if isinstance(raw, dict):
            sl = SlotScope.from_dict({**raw, "semantic_role": raw.get("semantic_role") or role, "slot_name": raw.get("slot_name") or sname})
            return sl
        val = str(raw or "").strip()
        if not val or norm_token(val) == default_val:
            return SlotScope.default_agent() if default_val == "agent" else SlotScope.default_env(role)
        if norm_token(val) == "runtime_discovered":
            return SlotScope.runtime_discovered(role)
        return SlotScope(
            canonical_value=val,
            domain_type=DomainType.CONCRETE,
            semantic_role=role,
            raw_phrase=val,
            is_task_arg=(role in ("object", "instrument", "destination")),
            slot_name=sname,
        )

    s0 = EnvContextSlot(
        env_domain=SlotScope(canonical_value=env_domain, domain_type=DomainType.CONCRETE, semantic_role="env_domain"),
        default_precond_note=str(candidate.get("default_precond_note") or "default_in_env"),
    )
    s1 = SubjectWithAttrSlot(
        subject=_build_slot(candidate.get("subject"), "subject", "", default_val="agent"),
        subj_attrs=[_build_slot(x, "subj_attr", "") for x in (candidate.get("subj_attrs") or ["default_in_env"])],
    )
    s2 = [_build_slot(x, "adverbial", "") for x in (candidate.get("adverbials") or ["default_in_env"])]
    s3 = SlotScope(
        canonical_value=str(candidate["predicate"]).strip(),
        domain_type=DomainType.CONCRETE,
        semantic_role="predicate",
        is_task_arg=False,
    )
    obj_attrs_raw = candidate.get("obj_attrs") or ["default_in_env"]
    obj_attrs = [_build_slot(x, "obj_attr", "") for x in obj_attrs_raw]
    q_raw = str(candidate.get("quantifier") or "exists_1")
    try:
        q_enum = QuantifierKind(q_raw)
    except ValueError:
        return None, [f"invalid_quantifier:{q_raw}"]
    s4 = ObjectModifierSlot(
        obj_attrs=obj_attrs,
        obj_attr_pred=_build_slot(candidate.get("obj_attr_pred") or obj_attrs[0].canonical_value, "obj_attr_pred", ""),
        quantifier=q_enum,
        quant_count=candidate.get("quant_count"),
    )
    s5 = _build_slot(candidate.get("object"), "object", "target_object")
    s6 = ComplementSlot(
        instrument_or_tool=_build_slot(candidate.get("instrument_or_tool"), "instrument", "tool_instrument"),
        target_or_destination=_build_slot(candidate.get("target_or_destination"), "destination", "target_destination"),
        result_predicative=_build_slot(candidate.get("result_predicative"), "result_predicative", ""),
        extra_constraint=_build_slot(candidate.get("extra_constraint"), "constraint", ""),
    )

    try:
        skind = StageKind(str(candidate.get("stage_kind") or StageKind.STATE_CHANGE.value))
    except ValueError:
        return None, [f"invalid_stage_kind:{candidate.get('stage_kind')}"]

    branches = [ConditionalBranchSpec.from_dict(b) for b in (candidate.get("conditional_branches") or []) if isinstance(b, dict)]
    ft = compile_five_tuple_from_slots(
        s0, s1, s2, s3, s4, s5, s6,
        precondition_I=str(candidate.get("precondition_I") or ""),
        postcondition_O=str(candidate.get("postcondition_O") or ""),
        verification_J=str(candidate.get("verification_J") or ""),
        interaction_constraints=candidate.get("interaction_constraints") or (),
    )
    frame = EventSemanticFrame(
        slot0_env_context=s0,
        slot1_subject_with_attr=s1,
        slot2_adverbials=s2,
        slot3_predicate=s3,
        slot4_object_modifier=s4,
        slot5_object=s5,
        slot6_complement=s6,
        five_tuple=ft,
        polarity_tag=str(candidate.get("polarity_tag") or s3.canonical_value),
        stage_kind=skind,
        conditional_branches=branches,
        interaction_constraints=[str(x) for x in (candidate.get("interaction_constraints") or [])],
    )
    v_errs = frame.validate(strict_verified=strict_verified)
    if v_errs:
        return None, v_errs
    return frame, []
