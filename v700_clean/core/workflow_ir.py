"""Phase 1D: 严格拒绝式工作流解析、控制流/信息流图校验与防破坏参数化审计。

核心修复（对应 Phase 0 `M1-04`, `M1-05`, `M1-06` 与 Probe 2/3/4/5）：
1. `parse_workflow_strict`：严禁非法节点静默降级为 `"action"`、严禁缺失 `next` 时自动串行改图（修复 Probe 3）；
2. `validate_workflow_graph_and_infoflow`：
   - `end_success` 不可达、未声明 `reads`、先读后写、无出口死循环（含自环 `S5->S5`）、非法 `loop`/`branch` 边、未产出 `outputs`、破损模板 `${$var.` 全部作为 **硬错误 `errors`** 拒绝（修复 Probe 4 与 AW `L0_535800` / `L0_999efa`）；
3. `validate_granularity_and_hardcoding`：
   - 同时扫描 `CONCRETE` 与 `DOMAIN_SET` (`range`) 的 `verified_instances` 硬编码（修复 Probe 5 与 SW `L1_08ef8e`），并扫描 `gotchas` 与敏感凭据/PII；
4. `safe_parameterize_text`：
   - 取代盲目全局正则替换，保护复合名词修饰语（如 `"glass table"` 不被破坏）与已有模板语法 `${...}` / `$var.`（修复 Probe 2）。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

from v700_clean.core.event_semantics import (
    DomainType,
    SkillRecord,
    is_runtime_or_placeholder_value,
    norm_token,
)
from v700_clean.core.security import detect_secrets

VALID_NODE_KINDS: frozenset[str] = frozenset({"action", "check", "branch", "loop", "end_success", "end_failure"})
TERMINAL_NODE_KINDS: frozenset[str] = frozenset({"end_success", "end_failure"})

_VAR_REF_RE = re.compile(r"\$var\.([a-zA-Z_][a-zA-Z0-9_]*)")
_CORRUPTED_TEMPLATE_RE = re.compile(r"\$\{\s*\$var\.|\$var\.\$var\.")

# 常见紧随修饰词后的容器/家具/载体名词（用于防止将 `"glass table"` 的定语 `"glass"` 误替换为 `$var.source_entity table`）
_COMPOUND_HEAD_FOLLOWERS: frozenset[str] = frozenset({
    "table", "desk", "counter", "shelf", "cabinet", "box", "jar", "pot", "bottle", "cup",
    "bowl", "plate", "rack", "stand", "door", "wall", "floor", "room", "panel", "case",
    "holder", "tray", "bin", "basket", "drawer", "bench", "surface", "frame", "window",
})


@dataclass
class WorkflowNodeV7:
    id: str
    kind: str
    spec: str
    reads: List[str] = field(default_factory=list)
    writes: List[str] = field(default_factory=list)
    next: Union[str, Dict[str, str], None] = None

    def targets(self) -> List[str]:
        if isinstance(self.next, str) and self.next.strip():
            return [self.next.strip()]
        if isinstance(self.next, dict):
            return [str(v).strip() for v in self.next.values() if isinstance(v, str) and v.strip()]
        return []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "spec": self.spec,
            "reads": list(self.reads),
            "writes": list(self.writes),
            "next": self.next,
        }


# ==============================================================================
# 1. 严格拒绝式工作流解析（零静默降级、零自动串链，修复 Probe 3）
# ==============================================================================

def parse_workflow_strict(raw_list: Any) -> Tuple[List[WorkflowNodeV7], List[str]]:
    """严格解析工作流节点列表：任何非法 kind、缺失必要 next、非法 branch/loop/terminal 结构均直接报错拒绝。"""
    errors: List[str] = []
    nodes: List[WorkflowNodeV7] = []

    if not isinstance(raw_list, list) or len(raw_list) == 0:
        return [], ["empty_or_non_list_workflow"]

    seen_ids: Set[str] = set()
    for idx, item in enumerate(raw_list):
        if not isinstance(item, dict):
            errors.append(f"node_not_dict:index={idx}:type={type(item).__name__}")
            continue

        raw_id = item.get("id")
        nid = str(raw_id or "").strip()
        if not nid:
            errors.append(f"missing_node_id:index={idx}")
            continue
        if nid in seen_ids:
            errors.append(f"duplicate_node_id:{nid}")
        seen_ids.add(nid)

        raw_kind = item.get("kind")
        kind = str(raw_kind or "").strip().lower()
        if kind not in VALID_NODE_KINDS:
            # 严禁静默降级为 "action"！
            errors.append(f"invalid_node_kind:{nid}:{raw_kind!r}")
            continue

        spec = str(item.get("spec") or "").strip()
        if not spec:
            errors.append(f"empty_node_spec:{nid}")
            continue

        reads_raw = item.get("reads")
        writes_raw = item.get("writes")
        if reads_raw is not None and not isinstance(reads_raw, list):
            errors.append(f"invalid_reads_type:{nid}")
            reads: List[str] = []
        else:
            reads = [str(x).strip() for x in (reads_raw or []) if str(x or "").strip()]

        if writes_raw is not None and not isinstance(writes_raw, list):
            errors.append(f"invalid_writes_type:{nid}")
            writes: List[str] = []
        else:
            writes = [str(x).strip() for x in (writes_raw or []) if str(x or "").strip()]

        nxt = item.get("next")
        # 严格校验各节点类型的控制流连接契约（严禁缺失 next 时自动串行连接！）
        if kind in TERMINAL_NODE_KINDS:
            if nxt is not None and nxt != "" and nxt != {}:
                errors.append(f"terminal_node_must_have_null_next:{nid}:{nxt!r}")
        elif kind in ("action", "check"):
            if not isinstance(nxt, str) or not nxt.strip():
                errors.append(f"missing_required_next:{nid}:kind={kind}")
        elif kind == "branch":
            if not isinstance(nxt, dict) or len(nxt) < 2:
                errors.append(f"branch_requires_dict_with_ge_2_edges:{nid}")
            else:
                bad_v = [k for k, v in nxt.items() if not isinstance(v, str) or not v.strip()]
                if bad_v:
                    errors.append(f"branch_has_empty_targets:{nid}:{bad_v}")
        elif kind == "loop":
            if not isinstance(nxt, dict) or not isinstance(nxt.get("body"), str) or not nxt.get("body", "").strip() or not isinstance(nxt.get("done"), str) or not nxt.get("done", "").strip():
                errors.append(f"loop_requires_body_and_done_edges:{nid}")

        nodes.append(WorkflowNodeV7(id=nid, kind=kind, spec=spec, reads=reads, writes=writes, next=nxt))

    return nodes, errors


# ==============================================================================
# 2. 强控制流 + 信息流图校验（无出口死循环、end_success 可达、拓扑先写后读，修复 Probe 4）
# ==============================================================================

def validate_workflow_graph_and_infoflow(
    nodes: Sequence[WorkflowNodeV7],
    declared_inputs: Set[str],
    declared_outputs: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """纯图论确定性控制流与信息流硬门禁：所有致命缺陷一律记入 `errors`（`valid = len(errors) == 0`）。"""
    errors: List[str] = []
    if not nodes:
        return {"valid": False, "errors": ["empty_workflow_nodes"]}

    id_map: Dict[str, WorkflowNodeV7] = {nd.id: nd for nd in nodes}
    adj: Dict[str, List[str]] = {nd.id: [] for nd in nodes}
    rev_adj: Dict[str, List[str]] = {nd.id: [] for nd in nodes}

    # 1. 边有效性、破损模板与退化分支检查
    for nd in nodes:
        if _CORRUPTED_TEMPLATE_RE.search(nd.spec):
            errors.append(f"corrupted_template_syntax:{nd.id}")

        tgts = nd.targets()
        for t in tgts:
            if t not in id_map:
                errors.append(f"dangling_edge:{nd.id}->{t}")
            else:
                adj[nd.id].append(t)
                rev_adj[t].append(nd.id)

        if nd.kind == "branch":
            uniq_t = list(dict.fromkeys(t for t in tgts if t in id_map))
            if len(uniq_t) < 2:
                errors.append(f"degenerate_branch:{nd.id}:fewer_than_2_distinct_targets")
            else:
                sigs = []
                for t in uniq_t:
                    tn = id_map[t]
                    norm_s = re.sub(r"\s+", " ", tn.spec.strip().lower())
                    sigs.append((tn.kind, norm_s, json.dumps(tn.next, sort_keys=True) if isinstance(tn.next, dict) else str(tn.next or "")))
                if len(set(sigs)) == 1:
                    errors.append(f"degenerate_branch:{nd.id}:identical_branch_targets")

        if nd.kind == "loop" and isinstance(nd.next, dict):
            if str(nd.next.get("body") or "").strip() == str(nd.next.get("done") or "").strip():
                errors.append(f"degenerate_loop_body_equals_done:{nd.id}")

    # 2. 正向可达性（从入口 nodes[0] 出发）
    entry_id = nodes[0].id
    reachable: Set[str] = set()
    q = [entry_id]
    while q:
        cur = q.pop(0)
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt_id in adj.get(cur, []):
            if nxt_id not in reachable:
                q.append(nxt_id)

    for nd in nodes:
        if nd.id not in reachable:
            errors.append(f"unreachable_node:{nd.id}")

    # 3. `end_success` 可达性（硬错误，非 warning！）
    reachable_success = [nid for nid in reachable if id_map[nid].kind == "end_success"]
    if not reachable_success:
        errors.append("no_reachable_end_success_node")

    # 4. 无出口死循环 / 不可终止陷阱检测（反向 BFS 从所有可达终结节点出发）
    #    任何可达节点若无法到达任一终结节点（如自环 S5->S5 或闭合环），直接拦截！
    can_terminate: Set[str] = {nid for nid in reachable if id_map[nid].kind in TERMINAL_NODE_KINDS}
    rq = list(can_terminate)
    while rq:
        cur = rq.pop(0)
        for prev_id in rev_adj.get(cur, []):
            if prev_id in reachable and prev_id not in can_terminate:
                can_terminate.add(prev_id)
                rq.append(prev_id)

    trapped = sorted(nid for nid in reachable if nid not in can_terminate)
    for nid in trapped:
        errors.append(f"infinite_loop_or_dead_end_no_exit:{nid}")

    # 5. 拓扑数据流分析（前向可达定义集合）：严禁未声明读 & 严禁先读后写！
    #    使用固定点交集/路径传播：节点处可用变量 = 入口参数 ∪ 沿所有入口到该节点可达路径上游已写变量（保守：至少一条入路已写则检出未定义前读；若无任何上游定义则报 undeclared/read_before_write）
    init_defs = {norm_token(x).replace("$var.", "") for x in declared_inputs if norm_token(x)}
    all_writes_anywhere = {
        norm_token(w).replace("$var.", "")
        for nd in nodes
        if nd.id in reachable
        for w in nd.writes
        if norm_token(w)
    }

    # 计算从入口到每个可达节点在执行该节点之前“可能已经定义”的最大集合（若连任何入口前驱路径都未写入就读取，必为先读后写或未声明读！）
    in_defs: Dict[str, Set[str]] = {nid: set() for nid in reachable}
    out_defs: Dict[str, Set[str]] = {nid: set() for nid in reachable}
    in_defs[entry_id] = set(init_defs)
    changed = True
    iters = 0
    while changed and iters < len(nodes) * 4 + 5:
        changed = False
        iters += 1
        for nid in reachable:
            nd = id_map[nid]
            nd_writes = {norm_token(w).replace("$var.", "") for w in nd.writes if norm_token(w)}
            new_out = in_defs[nid] | nd_writes
            if new_out != out_defs[nid]:
                out_defs[nid] = new_out
                changed = True
            for nxt_id in adj.get(nid, []):
                if nxt_id in reachable:
                    merged = in_defs[nxt_id] | new_out
                    if merged != in_defs[nxt_id]:
                        in_defs[nxt_id] = merged
                        changed = True

    for nd in nodes:
        if nd.id not in reachable:
            continue
        avail = in_defs[nd.id]
        # 检查显式 reads
        for r in nd.reads:
            rl = norm_token(r).replace("$var.", "")
            if not rl:
                continue
            if rl not in avail:
                if rl in all_writes_anywhere:
                    errors.append(f"read_before_write:{nd.id}:{r}")
                else:
                    errors.append(f"undeclared_read:{nd.id}:{r}")
        # 检查 spec 中的 `$var.<name>` 引用
        for ref in _VAR_REF_RE.findall(nd.spec):
            rl = norm_token(ref)
            if rl not in avail:
                if rl in all_writes_anywhere:
                    errors.append(f"var_ref_before_write:{nd.id}:$var.{ref}")
                else:
                    errors.append(f"undeclared_var_ref:{nd.id}:$var.{ref}")

    # 6. 校验 skill 声明的 outputs 均由可达节点真实 writes 产出
    for out_k in sorted(declared_outputs or ()):
        ok_norm = norm_token(out_k).replace("$var.", "")
        if ok_norm and ok_norm not in (all_writes_anywhere | init_defs):
            errors.append(f"unproduced_declared_output:{out_k}")

    return {"valid": len(errors) == 0, "errors": errors}


# ==============================================================================
# 3. 粒度对齐、range 硬编码扫描与敏感凭据门禁（修复 Probe 5 & Req 9）
# ==============================================================================

def validate_skill_workflow_strict(skill: SkillRecord) -> List[str]:
    """对完整 `SkillRecord` 执行一站式严格工作流解析 + 信息流/控制流 + 粒度硬编码 + 敏感凭据门禁。"""
    nodes, parse_errors = parse_workflow_strict(skill.workflow)
    if parse_errors:
        return parse_errors

    arg_slots = skill.scope.task_arg_slots()
    declared_inputs = set(arg_slots.keys())
    declared_outputs = set(skill.outputs.keys())

    flow_res = validate_workflow_graph_and_infoflow(nodes, declared_inputs=declared_inputs, declared_outputs=declared_outputs)
    errors: List[str] = list(flow_res["errors"])

    # 1. 扫描 workflow 与 gotchas 文本（剥离合法 `$var.<slot>` 后检测硬编码具体值与 range 已验证值！）
    specs_text = "\n".join(nd.spec for nd in nodes)
    gotchas_text = "\n".join(
        json.dumps(g, ensure_ascii=False) if isinstance(g, dict) else str(g)
        for g in (skill.gotchas or [])
    )
    referenced_vars = {norm_token(x) for x in _VAR_REF_RE.findall(specs_text)}
    specs_no_vars_low = _VAR_REF_RE.sub(" ", specs_text).lower()
    gotchas_no_vars_low = _VAR_REF_RE.sub(" ", gotchas_text).lower()

    for sname, sl in arg_slots.items():
        if norm_token(sname) not in referenced_vars:
            errors.append(f"unused_task_arg_slot:{sname}")

        # 收集所有禁止在流程体与 gotchas 里写死的实例值（同时覆盖 CONCRETE 与 DOMAIN_SET/range —— 修复 Probe 5！）
        forbidden_literals: List[str] = []
        if sl.domain_type == DomainType.CONCRETE and sl.canonical_value and not is_runtime_or_placeholder_value(sl.canonical_value):
            forbidden_literals.append(sl.canonical_value)
        if sl.domain_type == DomainType.DOMAIN_SET:
            for inst in sl.verified_instances:
                if inst and not is_runtime_or_placeholder_value(inst):
                    forbidden_literals.append(inst)

        for lit in dict.fromkeys(forbidden_literals):
            lit_low = lit.strip().lower()
            if len(lit_low) < 3:
                continue
            pat = re.compile(rf"(?<![a-z0-9_]){re.escape(lit_low)}(?![a-z0-9_])")
            if pat.search(specs_no_vars_low):
                errors.append(f"hardcoded_slot_value_in_workflow:{sname}:{lit}")
            if pat.search(gotchas_no_vars_low):
                errors.append(f"hardcoded_slot_value_in_gotchas:{sname}:{lit}")

    # 2. 敏感凭据与硬编码个人邮箱扫描（Requirement 9）
    if detect_secrets(specs_text, include_email_pii=True):
        errors.append("secret_or_pii_in_workflow")
    if detect_secrets(gotchas_text, include_email_pii=True):
        errors.append("secret_or_pii_in_gotchas")

    return errors


# ==============================================================================
# 4. 语法边界安全的参数化辅助与校验（取代盲正则替换，修复 Probe 2）
# ==============================================================================

def safe_parameterize_text(text: str, slot_values: Dict[str, str]) -> Tuple[str, List[str]]:
    """安全参数化：拒绝破坏已有模板 `${...}`/`$var.`，并拒绝误伤复合名词修饰语（如 `"glass table"`）。

    返回 `(parameterized_text, warnings_or_skips)`。
    """
    out = str(text or "")
    notes: List[str] = []

    # 按值长度降序，优先替换完整长短语（如先替换 "blue box" 再处理短词）
    items = sorted(
        [(k, str(v).strip()) for k, v in slot_values.items() if str(v or "").strip() and len(str(v).strip()) >= 3],
        key=lambda kv: -len(kv[1]),
    )

    for slot_name, val in items:
        pat = re.compile(rf"(?<![a-zA-Z0-9_$])({re.escape(val)})(?![a-zA-Z0-9_])", re.I)

        def _repl(m: re.Match[str]) -> str:
            start, end = m.span()
            prefix = out[:start]
            suffix = out[end:]
            # 保护 1：禁止破坏 `${...}` 模板（修复 AW `apis.${$var.spotify_app}` 缺陷）
            if prefix.endswith("${") and suffix.startswith("}"):
                notes.append(f"protected_template_expr:{slot_name}:{val}")
                return m.group(0)
            # 保护 2：若处于 `$var.` 后，禁止二次替换
            if re.search(r"\$var\.[a-zA-Z0-9_]*$", prefix):
                return m.group(0)
            # 保护 3：若紧跟常见名词中心词（如 `"glass table"`），说明此处作为复合名词定语而非独立实参，禁止误伤（修复 Probe 2）
            m_next = re.match(r"^\s+([a-zA-Z]+)\b", suffix)
            if m_next and m_next.group(1).lower() in _COMPOUND_HEAD_FOLLOWERS:
                notes.append(f"protected_compound_noun_modifier:{val} {m_next.group(1)}")
                return m.group(0)
            return f"$var.{slot_name}"

        out = pat.sub(_repl, out)

    return out, notes
