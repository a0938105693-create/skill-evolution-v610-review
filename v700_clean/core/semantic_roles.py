"""Phase 2A-R (R2): 细粒度十要素事件语义角色层与带语义条件的动作等价判定器。

解决科研负责人指出的两项核心科学问题：
1. **十要素语义角色解耦（`StructuredEventRoles`）**：
   显式区分 `entity_head`（核心实体头）、`identifying_modifiers`（限定性实体修饰）、
   `mutable_attributes`（可变状态/属性）、`agent`（施事）、`patient`（受事）、
   `recipient`（接收者）、`source`（来源）、`destination`（目标）、`instrument`（工具）、
   `quantity_or_measure`（数量与度量值），避免单一 `object` 槽位承担全部复合名词与双宾语压力；
2. **带语义条件的动作等价判定（`are_predicates_semantically_equivalent`）**：
   禁止无条件平铺同义词表归并（例如严禁无条件把 `move/pour/transfer`、`locate/retrieve`、
   `inspect/measure`、`disable/deactivate` 混为一谈）；必须结合**操作效果签名（effect_class）**、
   **参数角色条件**、**前后置状态类型**与**环境域约束**进行条件等价判定。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from v700_clean.core.event_semantics import norm_token


# ==============================================================================
# 1. 通用英语前修饰语语言学分类（Quirk et al.：可变状态/分词属性 vs 限定性实体类别修饰）
# ==============================================================================

# 可变物理/生命周期状态形容词与过去分词（应归入 mutable_attributes / obj_attrs，不属于实体固有类别）
_MUTABLE_STATE_WORDS: frozenset[str] = frozenset({
    # 物理状态与温度/损坏状态
    "heated", "cooled", "overheated", "melted", "frozen", "boiled", "molten", "steaming", "warm", "hot", "cold",
    "cracked", "broken", "damaged", "corroded", "bent", "torn", "stained", "wet", "dry", "dried", "roasted", "raw",
    "moist", "saturated", "sealed", "unsealed", "open", "opened", "unopened", "closed", "locked", "unlocked",
    "empty", "full", "occupied", "unoccupied", "clean", "dirty", "sterilized", "contaminated", "polarized",
    "connected", "disconnected", "active", "inactive", "lit", "unlit", "charged", "discharged", "magnetized",
    "ripe", "unripe", "grown", "living", "dead", "wilted", "fresh", "rotten", "spoiled",
    # 数字/记录/工作流生命周期状态
    "unread", "read", "unpaid", "paid", "disputed", "refunded", "cancelled", "canceled", "delayed", "shipped",
    "pending", "completed", "archived", "deleted", "draft", "outdated", "expired", "stale", "deprecated",
    "verified", "unverified", "validated", "invalid", "valid", "malformed", "corrupted", "unindexed", "indexed",
    "encrypted", "decrypted", "compressed", "uncompressed", "unlicensed", "licensed", "enabled", "disabled",
    "muted", "unmuted", "pinned", "flagged", "starred", "shared", "private", "public", "duplicate", "duplicated",
    "missing", "remaining", "qualified", "qualifying", "matching", "unmatched", "recurring", "temporary",
    "newly", "already", "currently", "recent", "older", "old", "new", "urgent", "important", "unknown", "extra",
    # 显式材质形容词（在多重物理材质修饰堆叠时常作为状态/材质属性）
    "metallic", "ceramic", "wooden", "plastic", "glass", "copper", "iron", "steel", "stainless", "aluminum",
    "silver", "gold", "rubber", "paper", "cardboard", "clay",
})

# 明确属于实体固有身份/角色/机构/所有格/专有分类的限定修饰（不应从核心实体名词中剥离）
_ENTITY_IDENTITY_CLASSIFIERS: frozenset[str] = frozenset({
    "corporate", "thermal", "audit", "quarterly", "annual", "monthly", "weekly", "daily",
    "overnight", "senior", "junior", "external", "internal", "personal", "local", "remote",
    "greenhouse", "misting", "irrigation", "playlist", "security", "billing", "customer",
    "direct", "current", "digital", "cold", "water", "coffee", "flower", "seed", "banana",
    "bee", "light", "blue", "red", "green", "orange", "yellow", "white", "black",
    "dslr", "led", "csv", "json", "gpg", "iam", "ci", "pr", "api", "utc", "r&b", "venmo",
    "spotify", "gmail", "amazon", "splitwise", "phone", "todoist", "blast", "production",
    "staging", "dropbox", "vault", "system", "contact", "alarm", "payment", "pull", "database",
    "server", "software", "hardware", "lab", "research", "clinical", "medical", "financial",
})


def classify_premodifier_token(token: str) -> str:
    """将单个前置修饰词分为 `mutable_attribute` 或 `identifying_modifier`。"""
    t = norm_token(token).strip("'\"")
    if not t:
        return "identifying_modifier"
    # 所有格（如 Maya's）或全大写/混合缩写（如 DSLR, LED, Venmo）始终为限定性实体身份修饰
    if "'s" in t or t.endswith("'") or any(ch.isupper() for ch in str(token)):
        return "identifying_modifier"
    if t in _MUTABLE_STATE_WORDS and t not in ("cold", "water", "clay"):
        return "mutable_attribute"
    if t in _ENTITY_IDENTITY_CLASSIFIERS:
        return "identifying_modifier"
    # 典型状态分词形态（un-... / ...ed 且长度 >= 5）归为可变状态属性
    if (t.startswith("un") or t.endswith("ed")) and len(t) >= 5 and t not in ("red", "bed", "led", "feed", "seed"):
        return "mutable_attribute"
    return "identifying_modifier"


def compose_canonical_entity(entity_head: str, identifying_modifiers: Sequence[str]) -> str:
    """由 `identifying_modifiers + entity_head` 组合规范实体名（不丢限定身份修饰，不重复拼接）。"""
    head = norm_token(entity_head).replace("_", " ")
    if not head or head in ("default in env", "default_in_env"):
        return "default_in_env"
    head_words = head.split()
    kept_mods: List[str] = []
    for m in identifying_modifiers:
        mn = norm_token(m).replace("_", " ")
        if not mn or mn in ("default in env", "default_in_env", "a", "an", "the"):
            continue
        # 若实体头已包含该修饰词则不重复叠加
        if mn not in head_words and mn not in head:
            kept_mods.append(mn)
    return " ".join(kept_mods + [head]).strip()


# ==============================================================================
# 2. 十要素细粒度事件语义角色结构
# ==============================================================================

@dataclass
class StructuredEventRoles:
    """Phase 2A-R (R2) 十要素事件语义角色表示。"""
    entity_head: str = "default_in_env"
    identifying_modifiers: List[str] = field(default_factory=list)
    mutable_attributes: List[str] = field(default_factory=list)
    agent: str = "agent"
    patient: str = "default_in_env"
    recipient: str = "default_in_env"
    source: str = "default_in_env"
    destination: str = "default_in_env"
    instrument: str = "default_in_env"
    quantity_or_measure: str = "default_in_env"

    def normalized_patient(self) -> str:
        """返回融合限定性实体修饰与实体头的规范受事短语。"""
        p = norm_token(self.patient).replace("_", " ")
        if p and p not in ("default in env", "default_in_env"):
            # 若 patient 只是裸词头且 identifying_modifiers 非空，自动补齐限定修饰（不修改可变状态属性）
            if self.identifying_modifiers and len(p.split()) == 1:
                composed = compose_canonical_entity(self.entity_head if norm_token(self.entity_head) not in ("", "default_in_env") else p, self.identifying_modifiers)
                if composed and composed != "default_in_env":
                    return composed
            return p
        return compose_canonical_entity(self.entity_head, self.identifying_modifiers)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_head": self.entity_head,
            "identifying_modifiers": list(self.identifying_modifiers),
            "mutable_attributes": list(self.mutable_attributes),
            "agent": self.agent,
            "patient": self.patient,
            "recipient": self.recipient,
            "source": self.source,
            "destination": self.destination,
            "instrument": self.instrument,
            "quantity_or_measure": self.quantity_or_measure,
        }

    @classmethod
    def from_candidate_dict(cls, cand: Dict[str, Any]) -> "StructuredEventRoles":
        """从 9B 结构化候选 JSON（兼容新 10 角色字段与旧扁平字段）构建 `StructuredEventRoles`。"""
        roles_raw = cand.get("semantic_roles") if isinstance(cand.get("semantic_roles"), dict) else {}

        def _get_str(rkey: str, fallback_key: Optional[str] = None, default: str = "default_in_env") -> str:
            v = roles_raw.get(rkey)
            if v is None and fallback_key:
                v = cand.get(fallback_key)
            s = str(v or "").strip()
            return s if s else default

        def _get_list(rkey: str, fallback_key: Optional[str] = None) -> List[str]:
            raw = roles_raw.get(rkey)
            if raw is None and fallback_key:
                raw = cand.get(fallback_key)
            if not isinstance(raw, list):
                return []
            out: List[str] = []
            for item in raw:
                s = str(item or "").strip()
                if s and norm_token(s) not in ("default_in_env", "none", "null"):
                    out.append(s)
            return out

        raw_obj = _get_str("patient", "object", "default_in_env")
        head = _get_str("entity_head", None, raw_obj)
        id_mods = _get_list("identifying_modifiers", None)
        mut_attrs = _get_list("mutable_attributes", "obj_attrs")

        # 统一把 mut_attrs 中误拆分进去的多词短语拆成原子小写词元（保留原始顺序）
        clean_mut: List[str] = []
        for a in mut_attrs:
            for tok in re.split(r"[\s]+", a.strip()):
                tn = norm_token(tok)
                if tn and tn != "default_in_env" and tn not in clean_mut:
                    clean_mut.append(tn)

        return cls(
            entity_head=head,
            identifying_modifiers=id_mods,
            mutable_attributes=clean_mut,
            agent=_get_str("agent", "subject", "agent"),
            patient=raw_obj,
            recipient=_get_str("recipient", None, "default_in_env"),
            source=_get_str("source", None, "default_in_env"),
            destination=_get_str("destination", "destination", "default_in_env"),
            instrument=_get_str("instrument", "instrument", "default_in_env"),
            quantity_or_measure=_get_str("quantity_or_measure", None, "default_in_env"),
        )


# ==============================================================================
# 3. 带语义条件的动作效果本体与条件等价判定器（禁止无条件平铺同义词合并！）
# ==============================================================================

@dataclass(frozen=True)
class ActionEffectProfile:
    """每个动作谓词的效果类别、前置/后置语义签名及适用环境域。"""
    canonical_verb: str
    effect_class: str          # e.g. epistemic_locate | acquire_possession | relocate_solid | transfer_liquid | measure_numeric | inspect_qualitative | financial_refund | digital_toggle_off | physical_power_off ...
    changes_world_state: bool  # True = 世界/状态变更; False = 只读/信息查询
    env_domains: frozenset[str] = frozenset({"scienceworld", "appworld", "general"})


# 规范动词效果签名表（严格区分不同状态效果的动作！）
ACTION_EFFECT_PROFILES: Dict[str, ActionEffectProfile] = {
    # 只读/发现/查询类（changes_world_state=False）—— 严禁与 acquire/pick_up/retrieve 混同！
    "locate": ActionEffectProfile("locate", "epistemic_locate", False),
    "find": ActionEffectProfile("locate", "epistemic_locate", False),
    "search": ActionEffectProfile("search", "epistemic_search", False),
    "query": ActionEffectProfile("query", "epistemic_search", False),
    "list": ActionEffectProfile("list", "epistemic_search", False),
    "scan": ActionEffectProfile("search", "epistemic_search", False),
    "read": ActionEffectProfile("read", "epistemic_read", False),
    "inspect": ActionEffectProfile("inspect", "inspect_qualitative", False),
    "examine": ActionEffectProfile("examine", "inspect_qualitative", False),
    "check": ActionEffectProfile("inspect", "inspect_qualitative", False),
    "verify": ActionEffectProfile("verify", "epistemic_verify", False),
    "validate": ActionEffectProfile("verify", "epistemic_verify", False),
    "assert_state": ActionEffectProfile("assert_state", "static_state_assertion", False),
    "calculate": ActionEffectProfile("calculate", "epistemic_compute", False),
    "compute": ActionEffectProfile("calculate", "epistemic_compute", False),
    "determine": ActionEffectProfile("calculate", "epistemic_compute", False),
    "filter": ActionEffectProfile("filter", "epistemic_filter", False),
    "sort": ActionEffectProfile("sort", "epistemic_filter", False),
    "count": ActionEffectProfile("count", "epistemic_compute", False),

    # 量化测量类（需传感/量具，与定性 inspect 严格区分！）
    "measure": ActionEffectProfile("measure", "measure_numeric", False),
    "weigh": ActionEffectProfile("measure", "measure_numeric", False),

    # 获取/拾取/持有类（changes_world_state=True：将目标纳入库存或本地句柄，与 locate 严格区分！）
    "pick_up": ActionEffectProfile("pick_up", "acquire_possession", True),
    "pick": ActionEffectProfile("pick_up", "acquire_possession", True),
    "grab": ActionEffectProfile("pick_up", "acquire_possession", True),
    "collect": ActionEffectProfile("pick_up", "acquire_possession", True),
    "gather": ActionEffectProfile("pick_up", "acquire_possession", True),
    "harvest": ActionEffectProfile("pick_up", "acquire_possession", True),
    "retrieve": ActionEffectProfile("retrieve", "acquire_data_or_item", True),
    "fetch": ActionEffectProfile("retrieve", "acquire_data_or_item", True),
    "receive": ActionEffectProfile("retrieve", "acquire_data_or_item", True),
    "obtain": ActionEffectProfile("retrieve", "acquire_data_or_item", True),
    "download": ActionEffectProfile("download", "acquire_data_or_item", True),

    # 空间搬运 vs 液体倾倒 vs 数据/资金转移（严格区分物理态与效果！）
    "move": ActionEffectProfile("move", "relocate_solid", True),
    "put": ActionEffectProfile("move", "relocate_solid", True),
    "place": ActionEffectProfile("move", "relocate_solid", True),
    "store": ActionEffectProfile("move", "relocate_solid", True),
    "insert": ActionEffectProfile("move", "relocate_solid", True),
    "deposit": ActionEffectProfile("move", "relocate_solid", True),
    "scoop": ActionEffectProfile("move", "relocate_solid", True),
    "fill": ActionEffectProfile("fill", "contain_fill", True),
    "pour": ActionEffectProfile("pour", "transfer_liquid", True),
    "siphon": ActionEffectProfile("pour", "transfer_liquid", True),
    "transfer": ActionEffectProfile("transfer", "transfer_ownership_or_resource", True),

    # 灌溉/植物/容器/物理装置类
    "water": ActionEffectProfile("water", "irrigate_plant_or_soil", True, frozenset({"scienceworld", "general"})),
    "moisten": ActionEffectProfile("water", "irrigate_plant_or_soil", True, frozenset({"scienceworld", "general"})),
    "saturate": ActionEffectProfile("water", "irrigate_plant_or_soil", True, frozenset({"scienceworld", "general"})),
    "plant": ActionEffectProfile("plant", "plant_seed", True, frozenset({"scienceworld", "general"})),
    "open": ActionEffectProfile("open", "open_enclosure", True),
    "close": ActionEffectProfile("close", "close_enclosure", True),
    "mix": ActionEffectProfile("mix", "mix_substances", True, frozenset({"scienceworld", "general"})),
    "stir": ActionEffectProfile("mix", "mix_substances", True, frozenset({"scienceworld", "general"})),
    "heat": ActionEffectProfile("heat", "thermal_heat", True),
    "boil": ActionEffectProfile("boil", "thermal_boil", True),
    "melt": ActionEffectProfile("melt", "thermal_melt", True),
    "cool": ActionEffectProfile("cool", "thermal_cool", True),
    "freeze": ActionEffectProfile("freeze", "thermal_freeze", True),
    "connect": ActionEffectProfile("connect", "electrical_connect", True),
    "disconnect": ActionEffectProfile("disconnect", "electrical_disconnect", True),
    "teleport": ActionEffectProfile("teleport", "agent_relocate", True, frozenset({"scienceworld"})),
    "wait": ActionEffectProfile("wait", "temporal_wait", True),
    "focus_on": ActionEffectProfile("focus_on", "focus_target", True, frozenset({"scienceworld"})),
    "focus": ActionEffectProfile("focus_on", "focus_target", True, frozenset({"scienceworld"})),
    "clean": ActionEffectProfile("clean", "clean_or_sanitize", True),
    "rinse": ActionEffectProfile("clean", "clean_or_sanitize", True),

    # 电器开关 vs 软件功能开关（严格区分环境域！physical_power != digital_toggle）
    "activate": ActionEffectProfile("activate", "power_on_device", True),
    "turn_on": ActionEffectProfile("activate", "power_on_device", True),
    "deactivate": ActionEffectProfile("deactivate", "power_off_device", True),
    "turn_off": ActionEffectProfile("deactivate", "power_off_device", True),
    "enable": ActionEffectProfile("enable", "digital_toggle_on", True, frozenset({"appworld", "general"})),
    "disable": ActionEffectProfile("disable", "digital_toggle_off", True, frozenset({"appworld", "general"})),

    # 金融/通讯/集合/记录修改类
    "refund": ActionEffectProfile("refund", "financial_refund", True),
    "reimburse": ActionEffectProfile("refund", "financial_refund", True),
    "pay": ActionEffectProfile("pay", "financial_pay", True),
    "charge": ActionEffectProfile("charge", "financial_charge", True),
    "request": ActionEffectProfile("request", "financial_or_info_request", True),
    "send": ActionEffectProfile("send", "transmit_message_or_asset", True),
    "forward": ActionEffectProfile("send", "transmit_message_or_asset", True),
    "transmit": ActionEffectProfile("send", "transmit_message_or_asset", True),
    "deliver": ActionEffectProfile("deliver", "transmit_message_or_asset", True),
    "email": ActionEffectProfile("email", "send_email", True),
    "reply": ActionEffectProfile("reply", "reply_message", True),
    "message": ActionEffectProfile("message", "send_chat_message", True),
    "text": ActionEffectProfile("message", "send_chat_message", True),
    "notify": ActionEffectProfile("notify", "send_notification", True),
    "alert": ActionEffectProfile("notify", "send_notification", True),
    "mute": ActionEffectProfile("mute", "silence_channel", True),
    "silence": ActionEffectProfile("mute", "silence_channel", True),
    "delete": ActionEffectProfile("delete", "remove_record", True),
    "purge": ActionEffectProfile("delete", "remove_record", True),
    "erase": ActionEffectProfile("delete", "remove_record", True),
    "remove": ActionEffectProfile("remove", "remove_from_container", True),
    "discard": ActionEffectProfile("discard", "remove_record", True),
    "clear": ActionEffectProfile("clear", "clear_container_or_zone", True),
    "create": ActionEffectProfile("create", "create_entity", True),
    "spawn": ActionEffectProfile("create", "create_entity", True),
    "add": ActionEffectProfile("add", "add_to_collection", True),
    "append": ActionEffectProfile("add", "add_to_collection", True),
    "update": ActionEffectProfile("update", "modify_entity", True),
    "shift": ActionEffectProfile("shift", "modify_time_setting", True),
    "cancel": ActionEffectProfile("cancel", "cancel_order_or_sub", True),
    "follow": ActionEffectProfile("follow", "social_follow", True),
    "unfollow": ActionEffectProfile("unfollow", "social_unfollow", True),
    "login": ActionEffectProfile("login", "auth_login", True),
    "log_in": ActionEffectProfile("login", "auth_login", True),
    "sign_in": ActionEffectProfile("login", "auth_login", True),
    "logout": ActionEffectProfile("logout", "auth_logout", True),
    "export": ActionEffectProfile("export", "persist_to_file", True),
    "write": ActionEffectProfile("write", "persist_to_file", True),
    "save": ActionEffectProfile("save", "persist_to_file", True),
    "complete": ActionEffectProfile("complete", "commit_task_done", True),
    "submit": ActionEffectProfile("submit", "commit_task_done", True),
    "redact": ActionEffectProfile("redact", "sanitize_secrets", True),
    "rotate": ActionEffectProfile("rotate", "rotate_credential", True),
    "quarantine": ActionEffectProfile("quarantine", "isolate_invalid", True),
    "load": ActionEffectProfile("load", "ingest_records", True),
    "migrate": ActionEffectProfile("migrate", "migrate_records", True),
    "clone": ActionEffectProfile("clone", "copy_resource", True),
    "copy": ActionEffectProfile("copy", "copy_resource", True),
    "snapshot": ActionEffectProfile("snapshot", "copy_resource", True),
    "test": ActionEffectProfile("test", "execute_verification_suite", False),
    "replay": ActionEffectProfile("replay", "execute_verification_suite", False),
    "merge": ActionEffectProfile("merge", "commit_change", True),
    "commit": ActionEffectProfile("commit", "commit_change", True),
    "deploy": ActionEffectProfile("deploy", "promote_release", True),
    "promote": ActionEffectProfile("promote", "promote_release", True),
    "publish": ActionEffectProfile("publish", "promote_release", True),
    "apply": ActionEffectProfile("apply", "apply_migration", True),
    "decrypt": ActionEffectProfile("decrypt", "crypto_decrypt", True),
    "split": ActionEffectProfile("split", "partition_dataset", True),
    "archive": ActionEffectProfile("archive", "archive_artifact", True),
    "plan": ActionEffectProfile("plan", "formulate_plan", False),
    "select": ActionEffectProfile("select", "epistemic_select", False),
    "dispute": ActionEffectProfile("dispute", "mark_disputed", True),
    "mark": ActionEffectProfile("mark", "mark_status", True),
    "share": ActionEffectProfile("share", "grant_access_or_send", True),
}

_LIQUID_OR_BULK_SUBSTANCES: frozenset[str] = frozenset({
    "water", "paint", "liquid", "mercury", "solution", "acid", "base", "milk", "oil", "juice", "soil", "sand",
})
_DIGITAL_TOGGLE_TARGETS: frozenset[str] = frozenset({
    "alarm", "alarms", "notification", "notifications", "alert", "alerts", "reminder", "reminders",
    "setting", "feature", "flag", "sync", "auto", "subscription", "account", "rule",
})
_PHYSICAL_APPLIANCE_TARGETS: frozenset[str] = frozenset({
    "stove", "oven", "freezer", "fridge", "sink", "furnace", "burner", "heater", "lamp", "bulb", "battery", "motor",
})


def canonicalize_verb_minimal(raw: str) -> str:
    """仅做形态与明确同一效果类（如 put->move, reimburse->refund, pick->pick_up）的安全规约。"""
    s = re.sub(r"[^a-z0-9_]+", "_", norm_token(raw)).strip("_")
    prof = ACTION_EFFECT_PROFILES.get(s)
    return prof.canonical_verb if prof else s


def are_predicates_semantically_equivalent(
    pred_a: str,
    pred_b: str,
    *,
    env_domain: str = "general",
    object_text: str = "",
    destination_text: str = "",
    instrument_text: str = "",
    precondition: str = "",
    postcondition: str = "",
) -> Tuple[bool, str]:
    """带语义条件（操作效果、参数角色、前后置条件、环境域）的动作等价判定。

    返回 `(is_equivalent, rationale)`：
    - 绝不无条件合并 `move`/`pour`/`transfer`、`locate`/`retrieve`、`inspect`/`measure` 或物理电器上的 `disable`/`deactivate`！
    """
    pa = canonicalize_verb_minimal(pred_a)
    pb = canonicalize_verb_minimal(pred_b)
    if pa == pb:
        return True, f"exact_canonical:{pa}"

    prof_a = ACTION_EFFECT_PROFILES.get(pa)
    prof_b = ACTION_EFFECT_PROFILES.get(pb)
    pair = {pa, pb}
    dom = norm_token(env_domain)
    obj_l = norm_token(object_text).replace("_", " ")
    dst_l = norm_token(destination_text).replace("_", " ")
    inst_l = norm_token(instrument_text).replace("_", " ")
    post_l = norm_token(postcondition).replace("_", " ")
    ctx = f"{obj_l} {dst_l} {inst_l} {post_l}"

    # 1. 严禁混淆只读/发现类与状态/库存获取类！（locate != retrieve / pick_up；inspect != measure）
    if pair & {"locate"} and pair & {"retrieve", "pick_up", "download"}:
        return False, "forbidden_merge:epistemic_locate_vs_acquire_possession"
    if pair == {"inspect", "measure"} or pair == {"examine", "measure"}:
        return False, "forbidden_merge:qualitative_inspect_vs_numeric_measure"
    if pair == {"move", "transfer"} and dom == "scienceworld":
        return False, "forbidden_merge:physical_move_vs_ownership_transfer"

    # 2. `move` vs `pour` / `fill`：仅当对象是液体/散料且存在容器目标（containment change）时条件等价！
    if pair in ({"move", "pour"}, {"move", "fill"}, {"pour", "fill"}):
        is_fluid_or_soil = any(w in obj_l or w in ctx for w in _LIQUID_OR_BULK_SUBSTANCES)
        has_container = bool(dst_l and dst_l != "default in env") or any(w in ctx for w in ("pot", "jug", "cup", "beaker", "jar", "sink", "container", "bucket"))
        if is_fluid_or_soil and has_container:
            return True, "conditional_equiv:fluid_or_bulk_containment_change"
        return False, "rejected_merge:move_vs_pour_requires_fluid_or_bulk_into_container"

    # 3. `disable` vs `deactivate`（或 `enable` vs `activate`）：
    #    仅在 appworld/general 的数字开关对象上等价；严禁在 ScienceWorld 物理电器（stove/furnace 等）上等价！
    if pair in ({"disable", "deactivate"}, {"enable", "activate"}):
        is_physical_appliance = (dom == "scienceworld") or any(w in obj_l for w in _PHYSICAL_APPLIANCE_TARGETS)
        is_digital_toggle = (dom in ("appworld", "general")) and (
            any(w in ctx for w in _DIGITAL_TOGGLE_TARGETS) or not is_physical_appliance
        )
        if is_digital_toggle and not is_physical_appliance:
            return True, "conditional_equiv:digital_toggle_state_change"
        return False, "rejected_merge:disable_vs_deactivate_disallowed_on_physical_appliances"

    # 4. `delete` vs `remove` / `discard` / `clear`：当操作对象是集合/列表/区域元素且后置状态为移出/清空时等价
    if pair <= {"delete", "remove", "discard", "clear"}:
        if dom in ("appworld", "general") or any(w in ctx for w in ("zone", "list", "playlist", "track", "file", "record", "backup", "item", "meeting", "email", "reminder", "empty", "clear")):
            return True, "conditional_equiv:collection_or_zone_removal"
        return False, "rejected_merge:delete_vs_remove_unverified_effect"

    # 5. `send` vs `deliver` / `transfer` / `share` / `email` / `message` / `reply` / `notify`：
    #    需要明确存在接收者或通讯载体，且效果同为信息/资产传递
    if pair <= {"send", "deliver", "transfer", "share"}:
        if dst_l not in ("", "default in env") or any(w in ctx for w in ("to ", "email", "venmo", "splitwise", "reviewer", "professor", "supervisor", "recipient", "sent")):
            return True, "conditional_equiv:directed_asset_or_message_delivery"
        return False, "rejected_merge:send_vs_transfer_missing_target"

    # 6. `export` / `write` / `save`：仅当持久化到磁盘文件（csv/json/file/manifest/report/backup）时等价
    if pair <= {"export", "write", "save"}:
        if any(w in ctx for w in ("csv", "json", "file", "backup", "report", "manifest", "disk", "path", "~/")):
            return True, "conditional_equiv:file_persistence"
        return False, "rejected_merge:export_vs_write_missing_file_target"

    # 7. `list` / `search` / `query` / `retrieve`（在 AppWorld/数据检索上下文中读取分页/集合记录，且无物理拾取含义）
    if pair <= {"list", "search", "query", "retrieve", "read"} and dom in ("appworld", "general"):
        if any(w in ctx for w in ("page", "list", "email", "order", "song", "artist", "alarm", "expense", "receipt", "log", "pr", "pull request", "file", "record", "sensor", "clock", "year", "request", "playlist", "contact")):
            return True, "conditional_equiv:digital_record_retrieval"
        return False, "rejected_merge:query_vs_retrieve_outside_digital_records"

    # 8. `inspect` / `examine` / `verify`：同属只读检查/核验类（绝不含 measure！）
    if pair <= {"inspect", "examine", "verify"}:
        return True, "conditional_equiv:qualitative_inspection_or_verification"

    # 9. `create` / `clear`（仅当后置条件同时提及 create/clear 同一播放列表或容器时）
    if pair == {"create", "clear"} and ("playlist" in ctx or "clear" in post_l or "create" in post_l):
        return True, "conditional_equiv:create_or_clear_target_container"

    # 10. 同效果类（相同 effect_class 且 changes_world_state 一致）
    if prof_a is not None and prof_b is not None:
        if prof_a.effect_class == prof_b.effect_class and prof_a.changes_world_state == prof_b.changes_world_state:
            if dom in prof_a.env_domains and dom in prof_b.env_domains:
                return True, f"same_effect_class:{prof_a.effect_class}"

    return False, f"distinct_action_effects:{pa}_vs_{pb}"
