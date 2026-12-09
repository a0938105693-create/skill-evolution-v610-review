"""Phase 1A: v610 历史技能库兼容无损迁移工具（Requirement 1 & Requirement 7）。

核心铁律：
1. 所有 51 条历史技能必须迁移到 `SkillLifecycleStatus.LEGACY_UNVERIFIED`，严禁直接当作可信正式技能；
2. 新旧 Schema 迁移 100% 无损保留原始证据（`legacy_raw_json` + `legacy_sha256` + 全部原始槽位/工作流/gotchas/verified_task_ids）；
3. 零修改原始 `experiments/` 下的任何历史技能库文件（只读输入）。
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from v700_clean.core.event_semantics import (
    ComplementSlot,
    DomainType,
    EnvContextSlot,
    EventSemanticFrame,
    ObjectModifierSlot,
    QuantifierKind,
    SkillKind,
    SkillLifecycleStatus,
    SkillRecord,
    SlotScope,
    StageKind,
    SubjectWithAttrSlot,
    compile_five_tuple_from_slots,
    is_runtime_or_placeholder_value,
    norm_token,
)
from v700_clean.core.security import detect_secrets

# 全部 6 份 v610/v600/v525 历史技能库相对路径（总计 51 条技能）
LEGACY_SKILL_LIBRARY_RELPATHS: Tuple[str, ...] = (
    "experiments/pilot10_sw_v525/skill_library.json",
    "experiments/pilot10_aw_v525/skill_library.json",
    "experiments/pilot10_sw_v600/skill_library.json",
    "experiments/pilot10_aw_v600/skill_library.json",
    "experiments/pilot10_sw_v610/skill_library.json",
    "experiments/pilot10_aw_v610/skill_library.json",
)


def _classify_legacy_slot_role(slot_name: str, var_type: str) -> str:
    """将旧版平铺槽位名映射到最匹配的事件语义角色（同时完整保留原槽位名）。"""
    sn = norm_token(slot_name)
    vt = norm_token(var_type)
    if any(k in sn for k in ("dest", "destination", "container", "target_location", "location", "output_path", "box")):
        return "destination"
    if any(k in sn for k in ("tool", "instrument", "app", "device", "thermometer")):
        return "instrument"
    if any(k in sn for k in ("threshold", "min_", "max_", "limit", "direction", "constraint")):
        return "constraint"
    if any(k in sn for k in ("genre", "attr", "property", "type", "status")):
        return "obj_attr_pred"
    if any(k in sn for k in ("source_object", "source_entity", "target_entity", "target_item", "target_artist", "object", "entity", "item", "recipient", "search_name")):
        return "object"
    if "location" in vt:
        return "destination"
    return "extra_arg"


def _legacy_var_to_slot_scope(slot_name: str, raw_var: Dict[str, Any], verified_tasks: List[str]) -> Tuple[SlotScope, List[str]]:
    """将旧版 VariableSpec 字典无损转换为 SlotScope，并记录旧缺陷。"""
    defects: List[str] = []
    val = str(raw_var.get("value") or "").strip()
    level = str(raw_var.get("level") or "concrete").strip().lower()
    dom_desc = str(raw_var.get("domain_desc") or "").strip()
    var_type = str(raw_var.get("var_type") or "Any").strip()
    ver_vals = [str(x).strip() for x in (raw_var.get("verified_values") or []) if str(x or "").strip()]
    role = _classify_legacy_slot_role(slot_name, var_type)

    if level == "range":
        bad_ph = [x for x in ver_vals if is_runtime_or_placeholder_value(x)]
        if bad_ph:
            defects.append(f"legacy_placeholder_in_range:{slot_name}:{bad_ph}")
        clean_inst = [x for x in ver_vals if not is_runtime_or_placeholder_value(x)]
        if len({norm_token(x) for x in clean_inst}) < 2:
            defects.append(f"legacy_range_fewer_than_2_clean_instances:{slot_name}")
        prov = {v: list(verified_tasks) for v in clean_inst} if verified_tasks else {}
        return (
            SlotScope(
                canonical_value=f"$var.{slot_name}",
                domain_type=DomainType.DOMAIN_SET,
                semantic_role=role,
                raw_phrase=dom_desc or val,
                var_type=var_type,
                domain_desc=dom_desc or f"legacy_unverified_range({slot_name})",
                verified_subcategories=(),
                unverified_subcategories=(),
                exclusions=(),
                verified_instances=tuple(clean_inst),
                provenance=prov,
                is_task_arg=True,
                slot_name=slot_name,
            ),
            defects,
        )

    # concrete 槽位：若旧值是运行期变量名/占位符（如 artist_list=artist_list），标为 runtime_discovered 防止污染
    if is_runtime_or_placeholder_value(val):
        defects.append(f"legacy_runtime_or_placeholder_concrete_slot:{slot_name}={val}")
        return (
            SlotScope(
                canonical_value="runtime_discovered",
                domain_type=DomainType.RUNTIME_DISCOVERED,
                semantic_role=role,
                raw_phrase=val,
                var_type=var_type,
                domain_desc=dom_desc,
                verified_instances=(),
                provenance={},
                is_task_arg=False,
                slot_name=slot_name,
            ),
            defects,
        )

    clean_inst = [x for x in (ver_vals or ([val] if val else [])) if not is_runtime_or_placeholder_value(x)]
    prov = {v: list(verified_tasks) for v in clean_inst} if verified_tasks else {}
    return (
        SlotScope(
            canonical_value=val or "default_in_env",
            domain_type=DomainType.CONCRETE if val else DomainType.DEFAULT_IN_ENV,
            semantic_role=role,
            raw_phrase=val,
            var_type=var_type,
            domain_desc=dom_desc,
            verified_instances=tuple(clean_inst),
            provenance=prov,
            is_task_arg=bool(val),
            slot_name=slot_name,
        ),
        defects,
    )


def migrate_legacy_skill(raw_skill: Dict[str, Any], source_library: str) -> SkillRecord:
    """将单条 v610/v600/v525 旧技能无损迁移为 `SkillRecord(status=LEGACY_UNVERIFIED)`。"""
    raw_copy = copy.deepcopy(raw_skill)
    raw_sha = hashlib.sha256(json.dumps(raw_copy, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    sid = str(raw_copy.get("skill_id") or "")
    name = str(raw_copy.get("name") or sid)
    level = int(raw_copy.get("level", 0))
    gran = raw_copy.get("granularity") or {}
    env_domain = str(gran.get("env_domain") or "unknown_env").strip()
    action_intent = str(gran.get("action_intent") or "unknown_action").strip()
    legacy_vars = gran.get("variables") or {}
    ver_tasks = [str(x) for x in (raw_copy.get("verified_task_ids") or []) if str(x).strip()]

    detected_defects: List[str] = []
    if not legacy_vars:
        detected_defects.append("legacy_empty_variables")

    # 装配 S0 + 六大语法槽位（无损保留所有旧槽位到对应规范槽或 extra_slots）
    slot0 = EnvContextSlot(
        env_domain=SlotScope(
            canonical_value=env_domain,
            domain_type=DomainType.CONCRETE,
            semantic_role="env_domain",
            var_type="EnvDomain",
            is_task_arg=False,
        ),
        default_precond_note=str(raw_copy.get("precondition_I") or "default_in_env"),
    )
    slot1 = SubjectWithAttrSlot()
    slot2 = [SlotScope.default_env("adverbial")]
    slot3 = SlotScope(
        canonical_value=action_intent,
        domain_type=DomainType.CONCRETE,
        semantic_role="predicate",
        raw_phrase=action_intent,
        var_type="Predicate",
        is_task_arg=False,
    )

    obj_slot = SlotScope.default_env("object")
    obj_attr_pred = SlotScope.default_env("obj_attr_pred")
    tool_slot = SlotScope.default_env("instrument")
    dest_slot = SlotScope.default_env("destination")
    constraint_slot = SlotScope.default_env("constraint")
    extra_slots: Dict[str, SlotScope] = {}

    for vname, vdict in sorted(legacy_vars.items()):
        sc, vdefs = _legacy_var_to_slot_scope(vname, vdict if isinstance(vdict, dict) else {}, ver_tasks)
        detected_defects.extend(vdefs)
        if sc.semantic_role == "object" and obj_slot.domain_type == DomainType.DEFAULT_IN_ENV:
            obj_slot = sc
        elif sc.semantic_role == "destination" and dest_slot.domain_type == DomainType.DEFAULT_IN_ENV:
            dest_slot = sc
        elif sc.semantic_role == "instrument" and tool_slot.domain_type == DomainType.DEFAULT_IN_ENV:
            tool_slot = sc
        elif sc.semantic_role == "obj_attr_pred" and obj_attr_pred.domain_type == DomainType.DEFAULT_IN_ENV:
            obj_attr_pred = sc
        elif sc.semantic_role == "constraint" and constraint_slot.domain_type == DomainType.DEFAULT_IN_ENV:
            constraint_slot = sc
        else:
            extra_slots[vname] = sc

    slot4 = ObjectModifierSlot(
        obj_attrs=[obj_attr_pred],
        obj_attr_pred=obj_attr_pred,
        quantifier=QuantifierKind.EXISTS_1,
        quant_count=None,
    )
    slot6 = ComplementSlot(
        instrument_or_tool=tool_slot,
        target_or_destination=dest_slot,
        result_predicative=SlotScope.default_env("result_predicative"),
        extra_constraint=constraint_slot,
    )

    pre_I = str(raw_copy.get("precondition_I") or "default_in_env")
    post_O = str(raw_copy.get("postcondition_O") or "")
    ver_J = str(raw_copy.get("verification_criteria_J") or "")
    ft = compile_five_tuple_from_slots(
        slot0, slot1, slot2, slot3, slot4, obj_slot, slot6,
        precondition_I=pre_I, postcondition_O=post_O, verification_J=ver_J,
    )

    stage_kind = StageKind.CONDITIONAL_BRANCH if "conditional" in norm_token(action_intent) else StageKind.STATE_CHANGE
    frame = EventSemanticFrame(
        slot0_env_context=slot0,
        slot1_subject_with_attr=slot1,
        slot2_adverbials=slot2,
        slot3_predicate=slot3,
        slot4_object_modifier=slot4,
        slot5_object=obj_slot,
        slot6_complement=slot6,
        five_tuple=ft,
        polarity_tag=action_intent,
        stage_kind=stage_kind,
        extra_slots=extra_slots,
    )

    wf = list(raw_copy.get("workflow") or [])
    gotchas = list(raw_copy.get("gotchas") or [])

    # 记录历史缺陷快照（供审计，不篡改原始证据）
    wf_text = json.dumps(wf, ensure_ascii=False)
    if "${$var." in wf_text:
        detected_defects.append("legacy_corrupted_template_syntax")
    for nd in wf:
        if isinstance(nd, dict) and nd.get("id") and nd.get("next") == nd.get("id"):
            detected_defects.append(f"legacy_self_loop:{nd.get('id')}")
    if detect_secrets(wf_text + json.dumps(gotchas, ensure_ascii=False), include_email_pii=True):
        detected_defects.append("legacy_secret_or_pii_present")

    # 强制置为 LEGACY_UNVERIFIED（Requirement 1）
    return SkillRecord(
        skill_id=sid,
        name=name,
        kind=SkillKind.ATOMIC_SKILL,
        abstraction_level=level,
        version=1,
        status=SkillLifecycleStatus.LEGACY_UNVERIFIED,
        scope=frame,
        outputs=dict(raw_copy.get("outputs") or {}),
        workflow=wf,
        gotchas=gotchas,
        exemplars=[],
        verified_task_ids=ver_tasks,
        stage_verified_probes=[],
        parent_ids=list(raw_copy.get("parent_or_children_ids") or []) if level == 0 else [],
        child_ids=list(raw_copy.get("parent_or_children_ids") or []) if level >= 1 else [],
        legacy_migration_meta={
            "legacy_source_library": source_library,
            "legacy_source_task_id": str(raw_copy.get("source_task_id") or ""),
            "legacy_source_subtask_idx": raw_copy.get("source_subtask_idx"),
            "legacy_replay_verified_flag": bool(raw_copy.get("replay_verified", False)),
            "legacy_sha256": raw_sha,
            "legacy_raw_json": raw_copy,
            "detected_legacy_defects": sorted(set(detected_defects)),
        },
    )


def verify_lossless_migration(raw_skill: Dict[str, Any], migrated: SkillRecord) -> Tuple[bool, List[str]]:
    """验证旧技能迁移 100% 符合 Requirement 1 & 7：强制 LEGACY_UNVERIFIED、零证据丢失、可逆序列化。"""
    errs: List[str] = []
    if migrated.status != SkillLifecycleStatus.LEGACY_UNVERIFIED:
        errs.append(f"status_not_legacy_unverified:{migrated.status}")
    if migrated.is_trusted_formal():
        errs.append("legacy_skill_marked_trusted_formal")
    meta = migrated.legacy_migration_meta or {}
    raw_sha_expected = hashlib.sha256(json.dumps(raw_skill, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    if meta.get("legacy_sha256") != raw_sha_expected:
        errs.append("legacy_sha256_mismatch")
    if meta.get("legacy_raw_json") != raw_skill:
        errs.append("legacy_raw_json_differs")
    if migrated.skill_id != str(raw_skill.get("skill_id") or ""):
        errs.append("skill_id_mismatch")
    if migrated.verified_task_ids != [str(x) for x in (raw_skill.get("verified_task_ids") or []) if str(x).strip()]:
        errs.append("verified_task_ids_lost")
    if len(migrated.workflow) != len(raw_skill.get("workflow") or []):
        errs.append("workflow_length_mismatch")
    if len(migrated.gotchas) != len(raw_skill.get("gotchas") or []):
        errs.append("gotchas_length_mismatch")
    # 校验全部原始变量名均无损保留在规范槽位或 extra_slots 中
    raw_var_names = set((raw_skill.get("granularity") or {}).get("variables", {}).keys())
    migrated_var_names = {
        sl.slot_name for sl in migrated.scope.get_canonical_slot_map().values() if sl.slot_name
    } | set(migrated.scope.extra_slots.keys())
    missing_vars = sorted(raw_var_names - migrated_var_names)
    if missing_vars:
        errs.append(f"missing_migrated_variables:{missing_vars}")
    # 校验 JSON 往返反序列化无损
    roundtrip = SkillRecord.from_dict(migrated.to_dict())
    if roundtrip.to_dict() != migrated.to_dict():
        errs.append("roundtrip_serialization_mismatch")
    return len(errs) == 0, errs


def migrate_all_legacy_libraries(repo_root: Path) -> Dict[str, Any]:
    """只读扫描全部 6 份历史技能库并将全部 51 条旧技能迁移至 `LEGACY_UNVERIFIED`。"""
    migrated_records: List[SkillRecord] = []
    per_library_counts: Dict[str, int] = {}
    lossless_failures: List[Dict[str, Any]] = []
    total_with_defects = 0

    for rel in LEGACY_SKILL_LIBRARY_RELPATHS:
        fp = repo_root / rel
        if not fp.exists():
            raise FileNotFoundError(f"Missing legacy skill library: {fp}")
        data = json.loads(fp.read_text(encoding="utf-8"))
        raw_skills = data.get("skills") or []
        if isinstance(raw_skills, dict):
            raw_list = list(raw_skills.values())
        else:
            raw_list = list(raw_skills)
        per_library_counts[rel] = len(raw_list)
        for rs in raw_list:
            rec = migrate_legacy_skill(rs, source_library=rel)
            ok, errs = verify_lossless_migration(rs, rec)
            if not ok:
                lossless_failures.append({"source": rel, "skill_id": rec.skill_id, "errors": errs})
            if (rec.legacy_migration_meta or {}).get("detected_legacy_defects"):
                total_with_defects += 1
            migrated_records.append(rec)

    return {
        "total_migrated": len(migrated_records),
        "per_library_counts": per_library_counts,
        "all_legacy_unverified": all(r.status == SkillLifecycleStatus.LEGACY_UNVERIFIED for r in migrated_records),
        "trusted_formal_count": sum(1 for r in migrated_records if r.is_trusted_formal()),
        "lossless_failures": lossless_failures,
        "records_with_detected_legacy_defects": total_with_defects,
        "records": migrated_records,
    }
