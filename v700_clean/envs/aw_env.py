"""Phase 1E: AppWorld 环境适配器 v700 修复版。

修复清单（对应 Phase 0 `EX-01` & Probe 7）：
1. `guard_non_final_stage_action` 彻底重写为 **Python `ast.NodeTransformer`**，精确拦截 `*.complete_task(...)`
   调用语句（含 `if/else/for/while/try` 缩进块与多行调用）并替换为安全 `print(...)` 语句，
   经 `compile()` 保证 0 `IndentationError` / `SyntaxError`，且不误伤文档查询与字符串字面量（修复 Probe 7）；
2. `extract_python_code` 严格化：无代码围栏时不再盲目放行纯自然语言，仅当通过 `ast.parse` 且含有效可执行语句时才接受，否则返回 `None` 触发中性格式重试；
3. 新增 `compact_replay_actions`：前缀重放时自动跳过执行报错步与纯 `api_docs.show_api_*` 文档阅读步；
4. 强化 `is_error_observation` 与 `is_doc_or_noop_observation`：识别 `Traceback`、`Execution failed`、语法错与 API 软错误 JSON，并标记文档输出不得充当状态变更证据；
5. 统一脱敏钩子 `sanitize_for_memory` 拦截明文密码与 JWT Token。
"""
from __future__ import annotations

import ast
import json
import os
import re
import threading
from typing import Any, Dict, List, Optional, Tuple

from v700_clean.envs.base import BaseEnvAdapter

_AW_LOCK = threading.Lock()
_CODE_FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)
_SUBTASK_DONE_COMMENT_RE = re.compile(r"#\s*SUBTASK_DONE\b", re.I)


def extract_python_code_strict(raw_text: str) -> Optional[str]:
    """严格提取可执行 Python 代码：优先代码围栏；无围栏时仅放行语法合法且非纯散文的可执行 Python AST。"""
    txt = str(raw_text or "").strip()
    if not txt:
        return None
    blocks = [m.group(1).strip() for m in _CODE_FENCE_RE.finditer(txt) if m.group(1).strip()]
    if blocks:
        return "\n\n".join(blocks)

    # 无围栏兜底：严禁放行纯自然语言句子！必须通过 ast.parse 且不能只是孤立字符串/名称表达式
    try:
        tree = ast.parse(txt, mode="exec")
    except SyntaxError:
        return None
    if not tree.body:
        return None
    # 若整个代码仅由孤立 Name/Constant Expr 组成（如单句 "done" 或 "hello"），视为自然语言拒绝
    non_trivial = any(
        not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, (ast.Name, ast.Constant)))
        for stmt in tree.body
    )
    return txt if non_trivial else None


def _is_complete_task_call(node: ast.AST) -> bool:
    """判定一个 AST 节点是否为 `complete_task(...)` 或 `*.complete_task(...)` 调用（不误伤 `show_api_doc`）。"""
    if not isinstance(node, ast.Call):
        return False
    fn = node.func
    if isinstance(fn, ast.Attribute) and fn.attr == "complete_task":
        return True
    if isinstance(fn, ast.Name) and fn.id == "complete_task":
        return True
    return False


class _CompleteTaskGuardTransformer(ast.NodeTransformer):
    """AST 级非末阶段终局调用拦截器：保持 100% 合法 Python 缩进与语法（修复 Probe 7）。"""

    def __init__(self) -> None:
        self.intercepted = 0

    def _make_notice_stmt(self) -> ast.Expr:
        return ast.Expr(
            value=ast.Call(
                func=ast.Name(id="print", ctx=ast.Load()),
                args=[
                    ast.Constant(
                        value="[STAGE_GUARD] Skipped premature task-completion call during non-final stage execution."
                    )
                ],
                keywords=[],
            )
        )

    def visit_Expr(self, node: ast.Expr) -> ast.AST:
        if _is_complete_task_call(node.value):
            self.intercepted += 1
            return ast.copy_location(self._make_notice_stmt(), node)
        # 检查如 `print(apis.supervisor.complete_task(...))` 嵌套调用
        if any(_is_complete_task_call(sub) for sub in ast.walk(node.value)):
            self.intercepted += 1
            return ast.copy_location(self._make_notice_stmt(), node)
        return self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> ast.AST:
        if any(_is_complete_task_call(sub) for sub in ast.walk(node.value)):
            self.intercepted += 1
            return ast.copy_location(self._make_notice_stmt(), node)
        return self.generic_visit(node)


def guard_complete_task_ast(action_code: str) -> Tuple[str, str]:
    """用 Python AST 安全拦截非末阶段的 `complete_task(...)` 调用，并经 `compile()` 二次核验语法有效。"""
    src = str(action_code or "")
    if "complete_task" not in src:
        return src, ""
    try:
        tree = ast.parse(src, mode="exec")
    except SyntaxError:
        # 源码本身已有语法错，不靠字符串破坏，直接原样交给 REPL 报错
        return src, ""

    transformer = _CompleteTaskGuardTransformer()
    new_tree = transformer.visit(tree)
    if transformer.intercepted == 0:
        return src, ""

    ast.fix_missing_locations(new_tree)
    cleaned = ast.unparse(new_tree)
    # 二次编译自检：数学保证永不产生 IndentationError / SyntaxError
    compile(cleaned, "<v700_stage_guard>", "exec")
    warn = (
        f"[STAGE PROTOCOL] Intercepted {transformer.intercepted} premature `complete_task()` call(s) "
        "in a non-final stage via AST rewrite; call `complete_task()` ONLY in the final stage."
    )
    return cleaned, warn


class AppWorldEnvAdapterV7(BaseEnvAdapter):
    env_domain = "appworld"

    _ERROR_MARKERS: Tuple[str, ...] = (
        "traceback (most recent call last)",
        "execution failed",
        "syntaxerror:",
        "indentationerror:",
        "nameerror:",
        "typeerror:",
        "keyerror:",
        "attributeerror:",
        "valueerror:",
        "indexerror:",
        "exception:",
        "status code: 4",
        "status code: 5",
    )

    _DOC_ACTION_RE = re.compile(r"\bapi_docs\.(?:show_app_descriptions|show_api_descriptions|show_api_doc)\s*\(")

    def __init__(
        self,
        task_id: str,
        max_steps: int = 50,
        appworld_root: Optional[str] = None,
        remote_url: Optional[str] = None,
    ) -> None:
        self.task_id = str(task_id)
        self.max_steps = int(max_steps)
        self.appworld_root = appworld_root or os.environ.get("APPWORLD_ROOT", "")
        self.remote_url = remote_url or os.environ.get("APPWORLD_REMOTE_URL", "").strip()
        self.task_instruction = ""
        self._supervisor: Dict[str, Any] = {}
        self._world = None
        self._step_idx = 0
        self._stopped = False
        self._final_score = 0.0
        self._final_won = False

    def reset(self) -> Tuple[str, Dict[str, Any]]:
        self._step_idx = 0
        self._stopped = False
        self._final_score = 0.0
        self._final_won = False
        with _AW_LOCK:
            from appworld import AppWorld
            kw: Dict[str, Any] = {"task_id": self.task_id, "experiment_name": "v700_clean"}
            if self.remote_url:
                kw["remote_environment_url"] = self.remote_url
            self._world = AppWorld(**kw)
            self.task_instruction = str(self._world.task.instruction or "").strip()
            self._supervisor = dict(self._world.task.supervisor or {})
            obs = (
                f"Supervisor: {self._supervisor.get('first_name', '')} {self._supervisor.get('last_name', '')}\n"
                f"Task: {self.task_instruction}"
            )
            return obs, {
                "task_id": self.task_id,
                "task": self.task_instruction,
                "done": False,
                "won": False,
                "score": 0.0,
            }

    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        if self._stopped or self._world is None:
            return "[Environment already stopped]", {
                "task_id": self.task_id,
                "done": True,
                "won": self._final_won,
                "score": self._final_score,
            }
        self._step_idx += 1
        with _AW_LOCK:
            out = str(self._world.execute(action) or "")
            if len(out) > 10000:
                out = out[:7000] + "\n...[truncated]...\n" + out[-2000:]
            completed = bool(self._world.task_completed())
            done = completed or (self._step_idx >= self.max_steps)
            if done:
                self._stopped = True
                ev = self._world.evaluate(suppress_errors=True)
                ev_d = ev.to_dict() if hasattr(ev, "to_dict") else {}
                self._final_won = bool(getattr(ev, "success", ev_d.get("success", False)))
                passes = len(ev_d.get("passes") or [])
                # Phase 2A-R2 修复：AppWorld TestTracker.to_dict() 的失败列表键名为 "failures"（旧版误写 "fails" 导致部分通过虚报 100.0！）
                raw_failures = ev_d.get("failures") if "failures" in ev_d else (ev_d.get("fails") or [])
                fails = len(raw_failures or [])
                total = passes + fails
                if self._final_won:
                    self._final_score = 100.0
                elif total > 0:
                    self._final_score = round(passes / total * 100.0, 2)
                elif hasattr(ev, "pass_percentage") and ev.pass_percentage is not None:
                    self._final_score = round(float(ev.pass_percentage), 2)
                else:
                    self._final_score = 0.0
                self._last_eval_detail = {
                    "pass_count": passes,
                    "fail_count": fails,
                    "total_count": total,
                    "failure_previews": [str(f)[:200] for f in (raw_failures or [])[:5]],
                }
            return out, {
                "task_id": self.task_id,
                "done": done,
                "won": self._final_won,
                "score": self._final_score,
                "eval_detail": getattr(self, "_last_eval_detail", None),
            }

    def close(self) -> None:
        with _AW_LOCK:
            if self._world is not None:
                try:
                    self._world.close()
                except Exception:
                    pass
                self._world = None

    def syntax_guide(self) -> str:
        return (
            "AppWorld Interactive Python Environment Official Syntax:\n"
            "- Execute valid Python code inside ```python ... ``` blocks.\n"
            "- Discover APIs via `apis.api_docs.show_app_descriptions()`, "
            "`apis.api_docs.show_api_descriptions(app_name=...)`, and `apis.api_docs.show_api_doc(app_name=..., api_name=...)`.\n"
            "- Paginated list/search APIs MUST iterate `page_index=0, 1, ...` until an empty list `[]` is returned.\n"
            "- Store retrieved results and access tokens in Python variables across steps instead of only printing them.\n"
            "- Call `apis.supervisor.complete_task()` with NO `answer` argument for action/modification tasks, "
            "or `apis.supervisor.complete_task(answer=...)` ONLY when the task explicitly asks for a specific information answer."
        )

    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        sys_txt = self.syntax_guide()
        if extra_guidance.strip():
            sys_txt += "\n\n" + extra_guidance.strip()
        if subtask_mode:
            sys_txt += "\n\nFollow the [TASK FLOW BOARD] step by step and emit executable Python inside ```python``` blocks."
        user_txt = f"Task: {self.task_instruction}"
        return [
            {"role": "system", "content": sys_txt},
            {"role": "user", "content": user_txt},
        ]

    def parse_actor_output(
        self,
        raw_text: str,
        subtask_mode: bool = False,
    ) -> Tuple[Optional[str], bool]:
        done_claimed = bool(_SUBTASK_DONE_COMMENT_RE.search(str(raw_text or ""))) if subtask_mode else False
        code = extract_python_code_strict(raw_text)
        return code, done_claimed

    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        base = f"Output:\n{obs}"
        return f"{base}\n\n{runtime_note}" if runtime_note else base

    def format_retry_prompt(self, attempt: int) -> str:
        return (
            f"Format error (attempt {attempt}): missing valid executable Python code block. "
            "Respond with executable Python wrapped in ```python ... ```."
        )

    def is_error_observation(self, obs: str) -> bool:
        s = str(obs or "").strip()
        if not s:
            return False
        low = s.lower()
        if any(m in low for m in self._ERROR_MARKERS):
            return True
        # 检测 API 返回的 JSON 软错误对象（如 {"error": "..."} 或 {"status_code": 401, ...}）
        if s.startswith("{") and s.endswith("}"):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    if obj.get("error"):
                        return True
                    sc = obj.get("status_code")
                    if isinstance(sc, int) and sc >= 400:
                        return True
            except Exception:
                pass
        return False

    def is_doc_or_noop_observation(self, action: str, obs: str) -> bool:
        if self.is_error_observation(obs):
            return True
        act = str(action or "")
        # 纯文档查询步（不包含其他 API 调用或状态变更）不得充当后置状态见证
        if self._DOC_ACTION_RE.search(act):
            stripped_calls = re.findall(r"\bapis\.([a-zA-Z0-9_]+)\.", act)
            if stripped_calls and all(app == "api_docs" for app in stripped_calls):
                return True
        return False

    def compact_replay_actions(self, actions: List[str], observations: List[str]) -> List[str]:
        """剔除执行报错步与纯文档查询步，避免前缀重放白耗 50 步上限与上下文窗口。"""
        out: List[str] = []
        for idx, act in enumerate(actions):
            obs = observations[idx] if idx < len(observations) else ""
            if self.is_doc_or_noop_observation(act, obs):
                continue
            out.append(act)
        return out

    def guard_non_final_stage_action(self, action: str) -> Tuple[str, str]:
        return guard_complete_task_ast(action)
