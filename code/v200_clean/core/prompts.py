"""v200_clean 全模块智能体元技能加载器（单一事实源：`meta_skills/*.md`，100% 领域无关、零硬编码补丁）。"""
from __future__ import annotations

from pathlib import Path

_META_DIR = Path(__file__).resolve().parent.parent / "meta_skills"


def _read_meta(filename: str) -> str:
    return (_META_DIR / filename).read_text(encoding="utf-8").strip()


def _extract_section(md_text: str, marker: str, end_markers: tuple[str, ...] = ()) -> str:
    """从元技能 Markdown 中提取共用 Purpose + 指定角色章节（保持上下文精简高信噪比）。"""
    lines = md_text.splitlines()
    purpose_lines = []
    in_purpose = False
    for ln in lines:
        if ln.startswith("## Purpose"):
            in_purpose = True
            purpose_lines.append(ln)
            continue
        if in_purpose:
            if ln.startswith("## ") or ln.strip() == "---":
                break
            purpose_lines.append(ln)

    sec_lines = []
    in_sec = False
    for ln in lines:
        if marker in ln and ln.startswith("## "):
            in_sec = True
            sec_lines.append(ln)
            continue
        if in_sec:
            if ln.strip() == "---" or (ln.startswith("## ") and any(em in ln for em in end_markers)):
                break
            sec_lines.append(ln)

    parts = []
    if purpose_lines:
        parts.append("\n".join(purpose_lines).strip())
    if sec_lines:
        parts.append("\n".join(sec_lines).strip())
    return "\n\n".join(parts).strip() if parts else md_text


_M01 = _read_meta("01_task_flow_planner.md")
_M02 = _read_meta("02_stage_verifier.md")
_M03 = _read_meta("03_method2_debugger.md")
_M04 = _read_meta("04_skill_author_nsi.md")
_M05 = _read_meta("05_skill_reviewer.md")
_M06 = _read_meta("06_range_abstractor.md")
_M07 = _read_meta("07_retrieval_verifier.md")

# Agent 1 & 2: 层级任务流图规划与证伪式核验
PLANNER_SYSTEM = _extract_section(_M01, "(`PLANNER`)", ("(`PLAN_VERIFIER`)",))
PLAN_VERIFIER_SYSTEM = _extract_section(_M01, "(`PLAN_VERIFIER`)", ())

# Agent 3: 非末阶段子任务完成与语义数值保真核验
SUBTASK_VERIFIER_SYSTEM = _M02

# Agent 4: 方法二 4 步反确认偏误因果归因
M2_MACRO_PHASE_SYSTEM = _extract_section(_M03, "(`M2_MACRO`)", ("(`M2_LOCALIZE`)",))
M2_LOCALIZE_SYSTEM = _extract_section(_M03, "(`M2_LOCALIZE`)", ("(`M2_REGRESS`)",))
M2_BACKWARD_REGRESS_SYSTEM = _extract_section(_M03, "(`M2_REGRESS`)", ("(`M2_AUDIT`)",))
M2_GROUNDING_AUDIT_SYSTEM = _extract_section(_M03, "(`M2_AUDIT`)", ())

# Agent 5: NSI 式强类型控制流技能作者、Diff 精炼器与证伪式质检审校
DISTILL_PROCEDURE_SYSTEM = _extract_section(_M04, "(`DISTILL_WORKFLOW`)", ("(`REFINE_WORKFLOW_DIFF`)",))
REFINE_PROCEDURE_DIFF_SYSTEM = _M04
SKILL_REVIEWER_SYSTEM = _M05

# Agent 6: 向上可规划强类型范围抽象、兄弟阶段对齐与共性控制流合成
ABSTRACTION_PLANNER_SYSTEM = _extract_section(_M06, "(`ABSTRACTION_PLANNER`)", ("(`SIBLING_MATCHER`)",))
SIBLING_STAGE_MATCHER_SYSTEM = _extract_section(_M06, "(`SIBLING_MATCHER`)", ("(`INVARIANT_SYNTH`)",))
INVARIANT_SYNTH_SYSTEM = _extract_section(_M06, "(`INVARIANT_SYNTH`)", ())

# Agent 7: 宁缺毋滥的精准检索语义适用性门禁
RETRIEVAL_VERIFIER_SYSTEM = _M07

# ==============================================================================
# 公平基线提示词：Reflexion（整段反思）与 Error-Pattern（EvoSkillBank/SkillPyramid 风格）
# ==============================================================================
BASELINE_REFLEXION_SYSTEM = """You are an interactive agent reflecting on a failed task attempt (Reflexion).
Given the task instruction and the complete interaction history of your failed attempt(s), write a concise, concrete reflection (<= 180 words) explaining:
1. What went wrong in the previous attempt(s);
2. A concrete step-by-step plan to solve the task correctly on the next attempt.
Stay strictly grounded in observed environment syntax and outputs."""

BASELINE_ERROR_PATTERN_SYSTEM = """You are a Failure-Pattern Experience Distiller (following EvoSkillBank / SkillPyramid failure-lesson distillation).
Given a failed task attempt (instruction + full interaction history), extract a structured failure experience lesson:
- `failure_step`: the main stage where failure occurred (e.g., planning, exploration, api_discovery, filtering, state_mutation, verification, submission)
- `observed_failures`: 1 to 3 concrete failure behaviors observed in the trace
- `missing_preconditions`: 1 to 3 preconditions that were missing before acting
- `caution`: 1 to 2 concise imperative cautionary rules (`## Caution`) that would prevent this error on retry
- `cause`: short trajectory-grounded explanation (`## Cause`)

Output ONLY one valid JSON object:
{
  "failure_step": "stage label",
  "observed_failures": ["..."],
  "missing_preconditions": ["..."],
  "caution": "concise actionable caution rule",
  "cause": "concrete failure point in the trajectory"
}"""
