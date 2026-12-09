"""v200_clean 核心数据结构：精确变量组粒度、任务层级计划、方法二归因、严格流程技能与轨迹记录。

全部数据结构 100% 领域无关（跨 ScienceWorld / AppWorld 及任意交互环境通用），无任何环境硬编码。
"""
from __future__ import annotations

import dataclasses
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# 1. 精确变量组粒度定义与可比较偏序 (Granularity Signature)
# ==============================================================================
@dataclass
class VariableSpec:
    """单个槽位的强类型变量定义（融合 NSI Type Legend 与可规划范围粒度），支持 concrete 与 range。"""
    slot: str
    value: str                                   # concrete 值或抽象占位符 (如 "$var.target_entity")
    level: str = "concrete"                      # "concrete" | "range"
    domain_desc: str = ""                        # 抽象范围的清晰语义描述 (如 "known_substances")
    verified_values: List[str] = field(default_factory=list)  # 范围内已实际验证过的具体值集合
    var_type: str = "Any"                        # 本体类型 (如 "Object"|"Location"|"Category"|"Person"|"App"|"Resource"|"Number"|"Timestamp"|"File")

    def normalized_type(self) -> str:
        t = str(self.var_type or "Any").strip().lower()
        return t if t else "any"

    def normalized_values(self) -> set[str]:
        vals = {str(v).strip().lower() for v in (self.verified_values or []) if str(v).strip()}
        if self.level == "concrete" and str(self.value or "").strip():
            vals.add(str(self.value).strip().lower())
        return vals

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "VariableSpec":
        return cls(
            slot=str(d.get("slot") or ""),
            value=str(d.get("value") or ""),
            level=str(d.get("level") or "concrete"),
            domain_desc=str(d.get("domain_desc") or ""),
            verified_values=[str(x) for x in (d.get("verified_values") or []) if str(x).strip()],
            var_type=str(d.get("var_type") or "Any"),
        )


@dataclass
class GranularitySignature:
    """精确描述的强类型变量组粒度签名：可直接按槽位与本体类型比对 EQUAL / SUBSUMES / SUBSUMED_BY / OVERLAP / DISJOINT。"""
    action_intent: str                           # 规范操作意图 (snake_case，如 "measure_temperature")
    env_domain: str                              # "scienceworld" | "appworld"
    variables: Dict[str, VariableSpec] = field(default_factory=dict)

    def abstraction_level(self) -> int:
        return 1 if any(v.level == "range" for v in self.variables.values()) else 0

    def typed_inputs(self) -> Dict[str, str]:
        return {k: (v.var_type or "Any") for k, v in self.variables.items()}

    def compact_str(self) -> str:
        parts = []
        for k in sorted(self.variables.keys()):
            v = self.variables[k]
            t_tag = f":{v.var_type}" if v.var_type and v.var_type.lower() != "any" else ""
            if v.level == "range":
                vals = ",".join(sorted(v.verified_values)[:4])
                parts.append(f"{k}{t_tag}∈{v.domain_desc or v.value}[{vals}]")
            else:
                parts.append(f"{k}{t_tag}={v.value}")
        return f"{self.action_intent}(" + ", ".join(parts) + ")"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_intent": self.action_intent,
            "env_domain": self.env_domain,
            "variables": {k: v.to_dict() for k, v in self.variables.items()},
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "GranularitySignature":
        raw_vars = d.get("variables") or {}
        vars_map: Dict[str, VariableSpec] = {}
        for k, v in raw_vars.items():
            if isinstance(v, VariableSpec):
                vars_map[k] = v
            elif isinstance(v, dict):
                vv = dict(v)
                vv.setdefault("slot", k)
                vars_map[k] = VariableSpec.from_dict(vv)
            else:
                vars_map[k] = VariableSpec(slot=k, value=str(v), level="concrete", verified_values=[str(v)])
        return cls(
            action_intent=str(d.get("action_intent") or "").strip().lower(),
            env_domain=str(d.get("env_domain") or "").strip().lower(),
            variables=vars_map,
        )


def _canonical_type_group(var_type: str) -> str:
    """将常见同义/父子本体类型归约到可比较的大类（100% 领域无关：Location 与 Entity/Number 仍严格互斥）。"""
    t = str(var_type or "Any").strip().lower()
    if not t or t == "any":
        return "any"
    if t in {"object", "item", "entity", "container", "device", "substance", "tool", "organism", "record", "resource"}:
        return "entity"
    if t in {"number", "float", "int", "integer"}:
        return "number"
    if t in {"location", "room", "place", "area"}:
        return "location"
    if t in {"boolean", "bool"}:
        return "boolean"
    if t in {"string", "str", "text", "label", "name", "app", "person"}:
        return "string"
    return t


def compare_variable_slot(a: Optional[VariableSpec], b: Optional[VariableSpec]) -> str:
    """单槽位强类型粒度比对：返回 EQUAL / SUBSUMES / SUBSUMED_BY / OVERLAP / DISJOINT。
    强类型签名契约：两侧任一缺失必填槽位（a is None 或 b is None）严格不兼容（DISJOINT），彻底杜绝未绑定的自由变量。"""
    if a is None and b is None:
        return "EQUAL"
    if a is None or b is None:
        return "DISJOINT"
    # 强类型代数保护：若两侧本体大类不一致（如 Location vs Entity），数学上严格不可比 (DISJOINT)！
    ta, tb = _canonical_type_group(a.var_type), _canonical_type_group(b.var_type)
    if ta != "any" and tb != "any" and ta != tb:
        return "DISJOINT"
    va = a.normalized_values()
    vb = b.normalized_values()
    a_is_range = a.level == "range"
    b_is_range = b.level == "range"

    if not a_is_range and not b_is_range:
        return "EQUAL" if va == vb else "DISJOINT"

    # range 槽位覆盖具体值：两侧都声明了同一明确类型时，范围按类型定义，直接覆盖；
    # 任一侧类型未声明（历史技能）时，退回按已验证值集合 / 域描述判断，保持精确。
    typed_same = ta != "any" and tb != "any" and ta == tb
    if a_is_range and not b_is_range:
        if typed_same or (vb and vb.issubset(va)):
            return "SUBSUMES"
        if a.domain_desc and b.domain_desc and a.domain_desc.lower() == b.domain_desc.lower():
            return "SUBSUMES"
        return "DISJOINT"

    if b_is_range and not a_is_range:
        if typed_same or (va and va.issubset(vb)):
            return "SUBSUMED_BY"
        if a.domain_desc and b.domain_desc and a.domain_desc.lower() == b.domain_desc.lower():
            return "SUBSUMED_BY"
        return "DISJOINT"

    # 两者皆为 range
    if va == vb and a.domain_desc.lower() == b.domain_desc.lower():
        return "EQUAL"
    if vb and vb.issubset(va) and len(va) > len(vb):
        return "SUBSUMES"
    if va and va.issubset(vb) and len(vb) > len(va):
        return "SUBSUMED_BY"
    if va & vb:
        return "OVERLAP"
    if a.domain_desc and b.domain_desc and a.domain_desc.lower() == b.domain_desc.lower():
        return "EQUAL"
    return "DISJOINT"


def compare_granularity(a: GranularitySignature, b: GranularitySignature) -> Dict[str, Any]:
    """跨技能精确变量组粒度比较：给出全局关系与逐槽位差分。"""
    if a.env_domain != b.env_domain or a.action_intent != b.action_intent:
        return {"relation": "DISJOINT", "reason": "different_env_or_intent", "slot_relations": {}}
    all_slots = sorted(set(a.variables.keys()) | set(b.variables.keys()))
    slot_rels: Dict[str, str] = {}
    for sk in all_slots:
        slot_rels[sk] = compare_variable_slot(a.variables.get(sk), b.variables.get(sk))
    rel_set = set(slot_rels.values())
    if not rel_set or rel_set == {"EQUAL"}:
        overall = "EQUAL"
    elif "DISJOINT" in rel_set:
        overall = "DISJOINT"
    elif rel_set <= {"EQUAL", "SUBSUMES"}:
        overall = "SUBSUMES"
    elif rel_set <= {"EQUAL", "SUBSUMED_BY"}:
        overall = "SUBSUMED_BY"
    else:
        overall = "PARTIAL_OVERLAP"
    return {"relation": overall, "slot_relations": slot_rels}


def match_granularity_for_call(skill_gran: GranularitySignature, subtask_gran: GranularitySignature) -> Dict[str, Any]:
    """函数调用型形参覆盖比对（专用于技能检索绑定）：
    - 必须同环境、同意图；
    - 技能声明的所有必填形参 `skill_gran.variables` 必须非空且全部包含在 `subtask_gran.variables` 中（缺任一形参严格 DISJOINT，绝不产生未绑定 $var.）；
    - 若子任务额外附带了背景常量槽位，只需技能的所有必填形参均满足 EQUAL / SUBSUMES 即可进入后续语义门禁核验。"""
    if skill_gran.env_domain != subtask_gran.env_domain or skill_gran.action_intent != subtask_gran.action_intent:
        return {"relation": "DISJOINT", "reason": "different_env_or_intent", "slot_relations": {}}
    sk_keys = set(skill_gran.variables.keys())
    st_keys = set(subtask_gran.variables.keys())
    if not sk_keys or not sk_keys.issubset(st_keys):
        return {"relation": "DISJOINT", "reason": "missing_required_slots", "slot_relations": {}}
    slot_rels: Dict[str, str] = {}
    for sk in sorted(sk_keys):
        slot_rels[sk] = compare_variable_slot(skill_gran.variables[sk], subtask_gran.variables[sk])
    rel_set = set(slot_rels.values())
    if rel_set == {"EQUAL"}:
        overall = "EQUAL"
    elif rel_set <= {"EQUAL", "SUBSUMES"}:
        overall = "SUBSUMES"
    else:
        overall = "DISJOINT"
    return {"relation": overall, "slot_relations": slot_rels}


# ==============================================================================
# 2. 层级任务规划与标准子技能目录 (Task Plan & Subtask Spec)
# ==============================================================================
@dataclass
class SubtaskSpec:
    """变量化、可独立验证完成标准的子任务规格（对应底层标准子技能目录项）。"""
    subtask_idx: int
    name: str                                    # kebab-case 或 snake_case 简短名称
    goal: str                                    # 本子任务要完成的具体目标
    granularity: GranularitySignature            # 精确变量组粒度
    precondition_I: str                          # 进入本子任务前必须满足的前置状态
    postcondition_O: str                         # 本子任务完成后必须成立的可观测后置状态/变量产物
    verification_criteria_J: str                 # 基于公开环境输出的可核验完成标准
    is_final: bool = False                       # 是否为最终交卷/通关阶段
    outputs: Dict[str, str] = field(default_factory=dict)  # 强类型输出契约 {var_name: var_type}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subtask_idx": self.subtask_idx,
            "name": self.name,
            "goal": self.goal,
            "granularity": self.granularity.to_dict(),
            "outputs": dict(self.outputs),
            "precondition_I": self.precondition_I,
            "postcondition_O": self.postcondition_O,
            "verification_criteria_J": self.verification_criteria_J,
            "is_final": self.is_final,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SubtaskSpec":
        return cls(
            subtask_idx=int(d.get("subtask_idx", 0)),
            name=str(d.get("name") or f"subtask_{d.get('subtask_idx', 0)}"),
            goal=str(d.get("goal") or ""),
            granularity=GranularitySignature.from_dict(d.get("granularity") or {}),
            precondition_I=str(d.get("precondition_I") or ""),
            postcondition_O=str(d.get("postcondition_O") or ""),
            verification_criteria_J=str(d.get("verification_criteria_J") or ""),
            is_final=bool(d.get("is_final", False)),
            outputs=dict(d.get("outputs") or {}),
        )


@dataclass
class TaskPlan:
    """经过智能体自检串链验证的完整层级任务分解方案。"""
    task_id: str
    task_instruction: str
    env_domain: str
    subtasks: List[SubtaskSpec]
    verified_chaining: bool = False
    verification_notes: str = ""
    revision_rounds: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_instruction": self.task_instruction,
            "env_domain": self.env_domain,
            "subtasks": [s.to_dict() for s in self.subtasks],
            "verified_chaining": self.verified_chaining,
            "verification_notes": self.verification_notes,
            "revision_rounds": self.revision_rounds,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TaskPlan":
        return cls(
            task_id=str(d.get("task_id") or ""),
            task_instruction=str(d.get("task_instruction") or ""),
            env_domain=str(d.get("env_domain") or ""),
            subtasks=[SubtaskSpec.from_dict(x) for x in (d.get("subtasks") or [])],
            verified_chaining=bool(d.get("verified_chaining", False)),
            verification_notes=str(d.get("verification_notes") or ""),
            revision_rounds=int(d.get("revision_rounds", 0)),
        )


# ==============================================================================
# 3. 严格流程技能结构 (融合 Anthropic/OpenAI 规范 + NSI 严格流程检查)
# ==============================================================================
@dataclass
class ProcedureStep:
    """严格流程的单个可执行步骤（带条件分支与步后可观测验收检查）。"""
    step_no: int
    action: str                                  # 清晰祈使指令与参数化命令/API 骨架
    when: str = "always"                         # "always" 或明确可观测条件分支
    check_after: str = ""                        # 执行后必须确认的公开观测验收门禁

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ProcedureStep":
        return cls(
            step_no=int(d.get("step_no", 1)),
            action=str(d.get("action") or ""),
            when=str(d.get("when") or "always"),
            check_after=str(d.get("check_after") or ""),
        )


@dataclass
class WorkflowNode:
    """NSI 式控制流技能节点（去硬编码 DSL、100% 领域无关，支持 check / loop / action / branch / end_success / end_failure）。"""
    id: str                                      # 节点编号，如 "S1", "S2"
    kind: str                                    # "check" | "loop" | "action" | "branch" | "end_success" | "end_failure"
    spec: str                                    # 清晰可执行的节点逻辑/命令/判断/循环头
    reads: List[str] = field(default_factory=list)   # 读取的输入参数或上游写入变量名
    writes: List[str] = field(default_factory=list)  # 写入的工作变量或输出变量名
    next: Any = None                             # 下游节点 ID，或 {"yes":"S3","no":"S4"} / {"body":"S2","done":"S5"} / None

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "WorkflowNode":
        return cls(
            id=str(d.get("id") or "S1").strip(),
            kind=str(d.get("kind") or "action").strip().lower(),
            spec=str(d.get("spec") or d.get("action") or "").strip(),
            reads=[str(x).strip() for x in (d.get("reads") or []) if str(x).strip()],
            writes=[str(x).strip() for x in (d.get("writes") or []) if str(x).strip()],
            next=d.get("next"),
        )


@dataclass
class SkillGotcha:
    """节点锚定的因果避坑规则（说明锚定节点、触发条件、为什么会错、正确规避方式）。"""
    trigger: str
    why_it_fails: str
    rule: str
    node_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillGotcha":
        return cls(
            trigger=str(d.get("trigger") or ""),
            why_it_fails=str(d.get("why_it_fails") or ""),
            rule=str(d.get("rule") or ""),
            node_id=str(d.get("node_id") or ""),
        )


@dataclass
class SkillNode:
    """强类型可比较粒度 × NSI 式控制流工作流技能节点（支持 L0 具体技能与 L1 向上范围泛化技能）。"""
    skill_id: str
    name: str                                    # kebab-case 技能名
    description: str                             # 第三人称精确触发描述（含适用/不适用边界）
    level: int                                   # 0=L0具体技能, 1=L1范围抽象技能
    granularity: GranularitySignature
    precondition_I: str
    postcondition_O: str
    verification_criteria_J: str
    procedure: List[ProcedureStep] = field(default_factory=list)   # 兼容历史扁平步骤
    workflow: List[WorkflowNode] = field(default_factory=list)     # NSI 式强类型控制流节点图
    outputs: Dict[str, str] = field(default_factory=dict)          # 声明式强类型输出契约 {var_name: var_type}
    gotchas: List[SkillGotcha] = field(default_factory=list)
    verified_task_ids: List[str] = field(default_factory=list)
    replay_verified: bool = False
    parent_or_children_ids: List[str] = field(default_factory=list)  # L1 指向所泛化的 L0 列表
    quality_issues: List[str] = field(default_factory=list)  # 入库前质检发现的阻断问题（为空才允许回放入库）
    source_task_id: str = ""                     # L0 来源任务
    source_stage_idx: int = -1                   # L0 来源阶段
    evidence_slice: str = ""                     # 成功切片文本（仅供向上抽象使用，不渲染给执行器）
    replay_context: Dict[str, Any] = field(default_factory=dict)  # 确定性单阶段回放脚手架（仅供多题回放认证使用）

    def render_for_actor(self, concrete_bindings: Optional[Dict[str, str]] = None) -> str:
        """面向 9B 执行器渲染 NSI 式强类型控制流 SOP（含 Typed Interface + Control Flow + 节点锚定 Gotchas）。"""
        import re

        bindings = dict(concrete_bindings or {})
        literal_rebinds: List[Tuple[str, str]] = []
        for sk, new_val in bindings.items():
            if not new_val or new_val.startswith("$var."):
                continue
            old_spec = self.granularity.variables.get(sk)
            if old_spec is not None and old_spec.level == "concrete":
                old_val = str(old_spec.value or "").strip()
                if old_val and len(old_val) >= 3 and old_val.lower() != new_val.lower() and not old_val.startswith("$var."):
                    literal_rebinds.append((old_val, new_val))
        literal_rebinds.sort(key=lambda x: -len(x[0]))

        def _bind(text: str) -> str:
            s = str(text or "")
            for sk, val in sorted(bindings.items(), key=lambda kv: -len(kv[0])):
                if val:
                    s = re.sub(rf"\$var\.{re.escape(sk)}(?![a-zA-Z0-9_])", lambda _, v=val: v, s)
            for old_v, new_v in literal_rebinds:
                s = re.sub(rf"(?<![a-zA-Z0-9_]){re.escape(old_v)}(?![a-zA-Z0-9_])", lambda _, v=new_v: v, s, flags=re.I)
            return s

        in_parts = []
        for sk, vs in sorted(self.granularity.variables.items()):
            bval = bindings.get(sk) or vs.value
            in_parts.append(f"{sk}: {vs.var_type} = {bval}")
        out_parts = [f"{k}: {v}" for k, v in sorted(self.outputs.items())]

        lines = [
            f"### Verified Skill: {self.name} (L{self.level})",
            f"Scope: {self.granularity.compact_str()}",
            f"Typed Interface: Inputs({', '.join(in_parts) or 'none'}) -> Outputs({', '.join(out_parts) or 'verified state'})",
            f"Precondition (I): {_bind(self.precondition_I)}",
            f"Target Output (O): {_bind(self.postcondition_O)}",
            f"Done Check (J): {_bind(self.verification_criteria_J)}",
        ]
        if self.workflow:
            lines.append("Control-Flow Workflow:")
            for nd in self.workflow:
                rw = ""
                if nd.writes:
                    rw = f" -> writes: {', '.join(nd.writes)}"
                if isinstance(nd.next, dict):
                    edges = ", ".join(f"{k}->{v}" for k, v in nd.next.items())
                    nxt_s = f" [{edges}]"
                elif isinstance(nd.next, str) and nd.next.strip():
                    nxt_s = f" -> {nd.next.strip()}"
                else:
                    nxt_s = ""
                lines.append(f"  {nd.id} [{nd.kind.upper()}] {_bind(nd.spec)}{rw}{nxt_s}")
        else:
            lines.append("Strict Procedure:")
            for st in self.procedure:
                cond = f" [If: {_bind(st.when)}]" if st.when and st.when.lower() != "always" else ""
                chk = f" -> Verify: {_bind(st.check_after)}" if st.check_after else ""
                lines.append(f"  {st.step_no}.{cond} {_bind(st.action)}{chk}")
        if self.gotchas:
            lines.append("Gotchas (Avoid these traps):")
            for g in self.gotchas[:4]:
                nt = f"[{g.node_id}] " if g.node_id else ""
                lines.append(f"  - {nt}When {_bind(g.trigger)}: {_bind(g.rule)} (Why: {_bind(g.why_it_fails)})")
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "level": self.level,
            "granularity": self.granularity.to_dict(),
            "outputs": dict(self.outputs),
            "precondition_I": self.precondition_I,
            "postcondition_O": self.postcondition_O,
            "verification_criteria_J": self.verification_criteria_J,
            "workflow": [w.to_dict() for w in self.workflow],
            "procedure": [p.to_dict() for p in self.procedure],
            "gotchas": [g.to_dict() for g in self.gotchas],
            "verified_task_ids": list(self.verified_task_ids),
            "replay_verified": self.replay_verified,
            "parent_or_children_ids": list(self.parent_or_children_ids),
            "source_task_id": self.source_task_id,
            "source_stage_idx": self.source_stage_idx,
            "quality_issues": list(self.quality_issues),
            "evidence_slice": self.evidence_slice,
            "replay_context": dict(self.replay_context),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillNode":
        return cls(
            skill_id=str(d.get("skill_id") or ""),
            name=str(d.get("name") or ""),
            description=str(d.get("description") or ""),
            level=int(d.get("level", 0)),
            granularity=GranularitySignature.from_dict(d.get("granularity") or {}),
            outputs=dict(d.get("outputs") or {}),
            precondition_I=str(d.get("precondition_I") or ""),
            postcondition_O=str(d.get("postcondition_O") or ""),
            verification_criteria_J=str(d.get("verification_criteria_J") or ""),
            workflow=[WorkflowNode.from_dict(x) for x in (d.get("workflow") or [])],
            procedure=[ProcedureStep.from_dict(x) for x in (d.get("procedure") or [])],
            gotchas=[SkillGotcha.from_dict(x) for x in (d.get("gotchas") or [])],
            verified_task_ids=list(d.get("verified_task_ids") or []),
            replay_verified=bool(d.get("replay_verified", False)),
            parent_or_children_ids=list(d.get("parent_or_children_ids") or []),
            quality_issues=list(d.get("quality_issues") or []),
            source_task_id=str(d.get("source_task_id") or ""),
            source_stage_idx=int(d.get("source_stage_idx", -1)),
            evidence_slice=str(d.get("evidence_slice") or ""),
            replay_context=dict(d.get("replay_context") or {}),
        )


def is_placeholder_slot_value(val: str) -> bool:
    """判断一个具体槽位值是否为未接地的运行时占位符/类型表达式（而非任务参数真值）。"""
    v = str(val or "").strip()
    if not v:
        return True
    vl = v.lower()
    if vl in {"none", "null", "n/a", "na", "unknown", "dynamic", "tbd", "any", "placeholder", "conditional", "varies", "depends"}:
        return True
    if v.startswith("$var.") or (v.startswith("{{") and v.endswith("}}")) or (v.startswith("<") and v.endswith(">")):
        return True
    if (v.startswith("{") and v.endswith("}")) or (v.startswith("[") and v.endswith("]")):
        return True
    if re.match(r"^(?:list|dict|set|tuple|optional)\s*\[.*\]$", vl):
        return True
    if re.match(r"^(?:any|found|some|unknown|generic|variable|arbitrary)_[a-z0-9_]+$", vl):
        return True
    return False


def is_bad_concrete_slot_value(val: str) -> bool:
    """具体槽位严禁出现类型注解（如 List[...]）或模糊词（如 conditional/dynamic）；兼容历史 v500 的 {{...}} 模板引用。"""
    v = str(val or "").strip()
    if v.startswith("{{") and v.endswith("}}"):
        return False
    return is_placeholder_slot_value(v)


def is_ungrounded_runtime_slot_value(val: str, var_type: str = "Any") -> bool:
    """纯语法/类型结构判定：具体槽位是否被错填成了上游运行时派生描述（如 Number 无数字、"X's contact ID"、"The amount of ..."）。"""
    v = str(val or "").strip()
    if not v or v.startswith("$var.") or (v.startswith("{{") and v.endswith("}}")):
        return False
    vt = str(var_type or "Any").strip().lower()
    if vt in {"number", "integer", "int", "float"} and not re.search(r"\d", v):
        return True
    if re.search(r"\b(?:from\s+(?:stage|subtask|step)|retrieved\s+from|obtained\s+from|returned\s+by|determined\s+at)\b", v, re.I):
        return True
    if re.search(r"'s\s+(?:\w+\s+)?(?:id|token|email|address|amount|time|value|number|url|path)\b", v, re.I):
        return True
    if len(v.split()) >= 5 and re.match(r"^the\s+\w+\s+of\s+", v, re.I):
        return True
    return False


def check_granularity_alignment(skill: SkillNode) -> List[str]:
    """技能粒度 ↔ 流程内容的确定性对齐检查（纯结构、零领域词）：
    1. 具体槽位的取值不得为未接地占位符，也不得在流程节点里写死（应写成 $var.槽位）；
    2. 范围槽位（level='range'）必须至少拥有 2 个不同的真实已验证取值；
    3. 流程中引用的 $var.X 必须是已声明槽位；
    4. 每个槽位至少在流程中被引用一次；
    5. 意图名中不得包含槽位的具体取值。"""
    import re

    issues: List[str] = []
    slots = skill.granularity.variables
    specs = [nd.spec for nd in skill.workflow] or [p.action for p in skill.procedure]
    body = "\n".join(specs)
    referenced = set(re.findall(r"\$var\.([a-zA-Z_][a-zA-Z0-9_]*)", body))
    local_writes = {
        w.strip().replace("$var.", "")
        for nd in (skill.workflow or [])
        for w in (nd.writes or [])
        if str(w or "").strip()
    } | {str(k).strip() for k in (skill.outputs or {}).keys() if str(k).strip()}
    allowed_refs = set(slots.keys()) | local_writes
    # 先剥离合法的 $var.<slot> 占位引用，避免当具体值恰好与槽位名有重叠词时误报"写死在流程里"
    body_no_vars_low = re.sub(r"\$var\.[a-zA-Z_][a-zA-Z0-9_]*", " ", body).lower()
    for ref in sorted(referenced):
        if ref not in allowed_refs:
            issues.append(f"workflow references undeclared variable $var.{ref}")
    intent_low = skill.granularity.action_intent.lower()
    for name, vs in slots.items():
        if vs.level == "concrete":
            val = str(vs.value or "").strip()
            if is_bad_concrete_slot_value(val) or is_ungrounded_runtime_slot_value(val, vs.var_type):
                issues.append(
                    f"slot '{name}' has placeholder/runtime-derived value '{val}'; replace with concrete task parameter(s) or move runtime data to outputs/precondition_I"
                )
            elif len(val) >= 3 and not is_placeholder_slot_value(val):
                if re.search(rf"(?<![a-z0-9_]){re.escape(val.lower())}(?![a-z0-9_])", body_no_vars_low):
                    issues.append(f"value '{val}' of slot '{name}' is hardcoded in the workflow; write $var.{name} instead")
                tok = re.sub(r"[^a-z0-9]+", "_", val.lower()).strip("_")
                if len(tok) >= 3 and tok in intent_low:
                    issues.append(f"action_intent '{skill.granularity.action_intent}' contains the concrete value '{val}'")
        elif vs.level == "range":
            bad_ph = [str(x) for x in (vs.verified_values or []) if is_placeholder_slot_value(str(x))]
            if bad_ph:
                issues.append(f"range slot '{name}' contains placeholder value(s) {bad_ph} in verified_values")
            real_vals = {
                str(x).strip().lower()
                for x in (vs.verified_values or [])
                if not is_placeholder_slot_value(str(x))
            }
            if skill.level >= 1 and len(real_vals) < 2:
                issues.append(
                    f"range slot '{name}' has fewer than 2 distinct verified values ({sorted(real_vals)}); keep single-value slots concrete"
                )
        if name not in referenced:
            issues.append(f"slot '{name}' is declared but never used as $var.{name} in the workflow")
    return issues


def validate_skill_infoflow(skill: SkillNode) -> Dict[str, Any]:
    """纯图论静态信息流与控制流校验（灵感源自 ICML'26 NSI `infoflow2graph`，100% 领域无关！）：
    1. 校验控制流节点非空、类型合法、所有 `next` 边目标存在；
    2. 校验条件分支节点非退化（不同分支目标不得塌缩为同一节点或完全相同的动作节点）；
    3. BFS 校验从入口节点可达至少一个 `end_success` 节点；
    4. 校验信息流变量定义完备性（节点 `reads` 均来源于 `granularity.variables` 或上游 `writes`）。
    """
    import re

    valid_kinds = {"check", "loop", "action", "branch", "end_success", "end_failure"}
    errors: List[str] = []
    warnings: List[str] = []
    nodes = skill.workflow or []
    if not nodes:
        if skill.procedure:
            return {"valid": True, "errors": [], "warnings": ["legacy_flat_procedure_only"]}
        return {"valid": False, "errors": ["empty_workflow"], "warnings": []}

    id_map: Dict[str, WorkflowNode] = {}
    for nd in nodes:
        if nd.id in id_map:
            errors.append(f"duplicate_node_id:{nd.id}")
        id_map[nd.id] = nd
        if nd.kind not in valid_kinds:
            errors.append(f"invalid_node_kind:{nd.id}:{nd.kind}")

    # 检查边目标、分支非退化性与可达性 (BFS)
    adj: Dict[str, List[str]] = {nd.id: [] for nd in nodes}
    for nd in nodes:
        nxt = nd.next
        targets: List[str] = []
        if isinstance(nxt, str) and nxt.strip():
            targets.append(nxt.strip())
        elif isinstance(nxt, dict):
            for v in nxt.values():
                if isinstance(v, str) and v.strip():
                    targets.append(v.strip())
        for t in targets:
            if t not in id_map:
                errors.append(f"dangling_edge:{nd.id}->{t}")
            else:
                adj[nd.id].append(t)
        if nd.kind == "branch":
            uniq_t = list(dict.fromkeys(t for t in targets if t in id_map))
            if len(uniq_t) < 2:
                errors.append(f"degenerate_branch:{nd.id}:fewer_than_2_distinct_targets")
            else:
                sigs = []
                for t in uniq_t:
                    tn = id_map[t]
                    norm_spec = re.sub(r"\s+", " ", tn.spec.strip().lower())
                    sigs.append((tn.kind, norm_spec, json.dumps(tn.next, sort_keys=True) if isinstance(tn.next, dict) else str(tn.next or "")))
                if len(set(sigs)) == 1:
                    errors.append(f"degenerate_branch:{nd.id}:identical_branch_actions")

    visited: set[str] = set()
    q = [nodes[0].id]
    while q:
        cur = q.pop(0)
        if cur in visited:
            continue
        visited.add(cur)
        for t in adj.get(cur, []):
            if t not in visited:
                q.append(t)

    has_success_exit = any(id_map[nid].kind == "end_success" for nid in visited)
    if not has_success_exit:
        # 若最后节点虽未显式标 end_success 但图连通，仅记 warning 供审校器修正
        warnings.append("no_explicit_end_success_node_reachable")

    # 检查变量信息流：declared = granularity.variables U all writes
    declared = {k.lower() for k in skill.granularity.variables.keys()}
    for nd in nodes:
        for w in nd.writes:
            declared.add(w.lower())
    for nd in nodes:
        for r in nd.reads:
            rl = r.lower().replace("$var.", "")
            if rl not in declared:
                warnings.append(f"undeclared_read:{nd.id}:{r}")

    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}


# ==============================================================================
# 4. 执行轨迹与方法二层级归因结构 (Trace & Method 2 Diagnosis)
# ==============================================================================
@dataclass
class StepRecord:
    step_idx: int
    subtask_idx: int
    raw_response: str
    action: str
    observation: str
    done: bool = False
    score: float = 0.0
    subtask_done_claimed: bool = False
    prefix_replayed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


@dataclass
class SubtaskSpan:
    subtask_idx: int
    subtask_name: str
    t_start: int
    t_end: int
    achieved: bool
    evidence: str = ""
    gap: str = ""
    bound_skill_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


@dataclass
class EpisodeTrace:
    task_id: str
    env_domain: str
    task_instruction: str
    initial_obs: str
    steps: List[StepRecord] = field(default_factory=list)
    subtask_spans: List[SubtaskSpan] = field(default_factory=list)
    won: bool = False
    score: float = 0.0
    total_steps: int = 0
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    wall_sec: float = 0.0
    meta: Dict[str, Any] = field(default_factory=dict)

    def steps_for_subtask(self, subtask_idx: int) -> List[StepRecord]:
        return [s for s in self.steps if s.subtask_idx == subtask_idx]

    @property
    def terminated_without_win(self) -> bool:
        return bool(self.steps and self.steps[-1].done and not self.won)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "env_domain": self.env_domain,
            "task_instruction": self.task_instruction,
            "initial_obs": self.initial_obs[:1000],
            "steps": [s.to_dict() for s in self.steps],
            "subtask_spans": [sp.to_dict() for sp in self.subtask_spans],
            "won": self.won,
            "score": self.score,
            "total_steps": self.total_steps,
            "llm_calls": self.llm_calls,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "wall_sec": round(self.wall_sec, 2),
            "meta": self.meta,
        }


@dataclass
class Method2Diagnosis:
    """方法二干净多智能体层级归因产出。"""
    failed_subtask_idx: int
    macro_phases: List[Dict[str, Any]]           # 子任务宏观阶段及其标准输出/验收条件
    macro_plan_sufficient: bool                  # 宏观阶段串链是否足以完成该子任务
    plan_revision_needed: bool                   # 若前置宏观规划有缺漏，通知重修计划
    missing_prerequisite_desc: str
    first_unachieved_phase_idx: int
    localized_step_range: Tuple[int, int]        # 递归向下定位到的最小故障区间
    backward_checklist: List[Dict[str, Any]]     # 逆向归因逐项核对表 [{condition, status, evidence}]
    root_cause: str                              # 基于公开证据的根本原因
    repair_steps: List[str]                      # 经过接地审校的可执行修复步骤
    gotcha_draft: Optional[SkillGotcha] = None   # 可写入技能的避坑经验草案
    verified_discoveries: List[str] = field(default_factory=list)  # 经接地审校的任务内已确认事实/语法/位置（仅供本题渐进探索，不写入通用技能）
    audit_passed: bool = True
    audit_notes: str = ""
    m2_llm_calls: int = 0

    def render_for_retry(self) -> str:
        lines = [
            "=== METHOD-2 CAUSAL DIAGNOSIS & REPAIR PLAN ===",
            f"Root Cause: {self.root_cause}",
        ]
        violated = [c for c in self.backward_checklist if str(c.get("status", "")).upper() in ("VIOLATED", "UNCHECKED")]
        if violated:
            lines.append("Unmet Required Conditions (Verified Against Prior Attempt):")
            for c in violated[:6]:
                ev = c.get("evidence") or " | ".join(
                    x for x in (str(c.get("before_observed") or ""), str(c.get("after_observed") or "")) if x
                )
                lines.append(f"  - [{c.get('status')}] {c.get('condition')} (Evidence: {ev})")
        lines.append("Actionable Repair Plan for This Retry:")
        for i, rs in enumerate(self.repair_steps[:5], 1):
            lines.append(f"  {i}. {rs}")
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "failed_subtask_idx": self.failed_subtask_idx,
            "macro_phases": self.macro_phases,
            "macro_plan_sufficient": self.macro_plan_sufficient,
            "plan_revision_needed": self.plan_revision_needed,
            "missing_prerequisite_desc": self.missing_prerequisite_desc,
            "first_unachieved_phase_idx": self.first_unachieved_phase_idx,
            "localized_step_range": list(self.localized_step_range),
            "backward_checklist": self.backward_checklist,
            "root_cause": self.root_cause,
            "repair_steps": self.repair_steps,
            "gotcha_draft": self.gotcha_draft.to_dict() if self.gotcha_draft else None,
            "verified_discoveries": list(self.verified_discoveries),
            "audit_passed": self.audit_passed,
            "audit_notes": self.audit_notes,
            "m2_llm_calls": self.m2_llm_calls,
        }
