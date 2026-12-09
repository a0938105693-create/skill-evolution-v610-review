"""AppWorld 环境适配器：100% 对齐 Codex (official_minimal.ipynb / AWM) 基准配置。

关键对齐项：
1. 逐字复用 AppWorld 官方 `official_minimal.ipynb` 的 `PROMPT_TEMPLATE`（含完整 1-shot 多轮示例 + 全部 17 条官方规则）；
2. 原生纯 Python 代码块交互（零 JSON 转义包装！），`max_steps=50`；
3. 严格防作弊硬锁：仅在 `world.task_completed() == True` 或步数打满并锁死 `_stopped = True` 后，一次性调用 `world.evaluate()`。
"""
from __future__ import annotations

import contextlib
import json
import os
import queue
import re
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from v200_clean.envs.base import BaseEnvAdapter

_AW_LOCK = threading.Lock()
_POOL_LOCK = threading.Lock()
_POOL_KEY = ""
_POOL_Q: Optional["queue.Queue[str]"] = None


def _get_remote_pool() -> Optional["queue.Queue[str]"]:
    global _POOL_KEY, _POOL_Q
    raw = str(os.environ.get("V200_AW_REMOTE_URLS") or "").strip()
    if not raw:
        return None
    with _POOL_LOCK:
        if raw != _POOL_KEY or _POOL_Q is None:
            q: "queue.Queue[str]" = queue.Queue()
            for u in raw.split(","):
                if u.strip():
                    q.put(u.strip())
            _POOL_KEY = raw
            _POOL_Q = q
        return _POOL_Q
_CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"
APPWORLD_ROOT_DEFAULT = "/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/benchmarks/appworld"

_CODE_FENCE_RE = re.compile(r"```(?:python)?\s*\n?(.*?)```", re.S | re.I)
_SUBTASK_DONE_COMMENT_RE = re.compile(r"#\s*SUBTASK_DONE\b", re.I)


def load_codex_aw_protocol() -> Dict[str, Any]:
    return json.loads((_CONFIG_DIR / "codex_aw_protocol.json").read_text(encoding="utf-8"))


def _load_official_prompt_template() -> str:
    nb = json.loads((_CONFIG_DIR / "codex_aw_official_minimal.ipynb").read_text(encoding="utf-8"))
    cell4 = "".join(nb["cells"][4]["source"])
    ns: Dict[str, Any] = {}
    exec(compile(cell4, "codex_aw_official_minimal_cell4", "exec"), ns)
    return str(ns["PROMPT_TEMPLATE"])


_OFFICIAL_PROMPT_TEMPLATE: Optional[str] = None


def get_official_prompt_template() -> str:
    global _OFFICIAL_PROMPT_TEMPLATE
    if _OFFICIAL_PROMPT_TEMPLATE is None:
        _OFFICIAL_PROMPT_TEMPLATE = _load_official_prompt_template()
    return _OFFICIAL_PROMPT_TEMPLATE


def _render_official_messages(supervisor: Dict[str, Any], instruction: str) -> List[Dict[str, str]]:
    """逐字复现 official_minimal.ipynb Cell 6 的模板渲染与 role 切分逻辑（零第三方 jinja2 依赖）。"""
    prompt = get_official_prompt_template().lstrip()
    repl = {
        "{{ supervisor.first_name }}": str(supervisor.get("first_name", "")),
        "{{ supervisor.last_name }}": str(supervisor.get("last_name", "")),
        "{{ supervisor.email }}": str(supervisor.get("email", "")),
        "{{ supervisor.phone_number }}": str(supervisor.get("phone_number", "")),
        "{{ instruction }}": str(instruction or ""),
    }
    for k, v in repl.items():
        prompt = prompt.replace(k, v)
    messages: List[Dict[str, str]] = []
    last_start = 0
    for match in re.finditer(r"(USER|ASSISTANT|SYSTEM):\n", prompt):
        last_end = match.span()[0]
        if len(messages) > 0:
            messages[-1]["content"] = prompt[last_start:last_end].strip()
        messages.append({"role": match.group(1).lower(), "content": ""})
        last_start = match.span()[1]
    if messages:
        messages[-1]["content"] = prompt[last_start:].strip()
    return messages


def extract_python_code(raw_text: str) -> str:
    """安全提取可执行 Python 代码（兼容纯代码或偶发 ```python``` 围栏）。"""
    txt = str(raw_text or "").strip()
    if not txt:
        return ""
    blocks = _CODE_FENCE_RE.findall(txt)
    if blocks:
        return "\n\n".join(b.strip() for b in blocks if b.strip()).strip()
    return txt


class AppWorldEnvAdapter(BaseEnvAdapter):
    env_domain = "appworld"

    def __init__(
        self,
        task_id: str,
        max_steps: int = 50,
        appworld_root: str = "",
        remote_url: str = "",
    ) -> None:
        self.task_id = str(task_id).strip()
        self.max_steps = int(max_steps)
        self.appworld_root = appworld_root or os.environ.get("APPWORLD_ROOT") or APPWORLD_ROOT_DEFAULT
        self.remote_url = remote_url or os.environ.get("V200_AW_REMOTE_URL", "")
        self.task_instruction = ""
        self._supervisor: Dict[str, Any] = {}
        self._datetime_str = ""
        self._world = None
        self._step_idx = 0
        self._stopped = False
        self._eval_cache: Optional[Dict[str, Any]] = None
        self._leased_url: Optional[str] = None
        self._leased_pool: Optional["queue.Queue[str]"] = None

    def reset(self) -> Tuple[str, Dict[str, Any]]:
        os.environ["APPWORLD_ROOT"] = self.appworld_root
        from appworld import AppWorld

        pool = _get_remote_pool() if not self.remote_url else None
        if pool is not None:
            self._close_unlocked()
            leased = pool.get()
            self._leased_url = leased
            self._leased_pool = pool
            try:
                exp_name = f"v200_{self.task_id}_{uuid.uuid4().hex[:8]}"
                self._world = AppWorld(task_id=self.task_id, experiment_name=exp_name, remote_environment_url=leased)
                self._step_idx = 0
                self._stopped = False
                self._eval_cache = None
                self.task_instruction = str(self._world.task.instruction or "").strip()
                self._supervisor = dict(self._world.task.supervisor)
                self._datetime_str = str(self._world.task.datetime)
                try:
                    apps_out = self._world.execute("print(apis.api_docs.show_app_descriptions())") or ""
                except Exception:
                    apps_out = ""
            except Exception:
                self._close_unlocked()
                raise
        else:
            with _AW_LOCK:
                self._close_unlocked()
                exp_name = f"v200_{self.task_id}_{uuid.uuid4().hex[:8]}"
                kwargs: Dict[str, Any] = {"task_id": self.task_id, "experiment_name": exp_name}
                if self.remote_url:
                    kwargs["remote_environment_url"] = self.remote_url
                self._world = AppWorld(**kwargs)
                self._step_idx = 0
                self._stopped = False
                self._eval_cache = None
                self.task_instruction = str(self._world.task.instruction or "").strip()
                self._supervisor = dict(self._world.task.supervisor)
                self._datetime_str = str(self._world.task.datetime)
                try:
                    apps_out = self._world.execute("print(apis.api_docs.show_app_descriptions())") or ""
                except Exception:
                    apps_out = ""

        obs = (
            f"Supervisor: {self._supervisor.get('first_name', '')} {self._supervisor.get('last_name', '')} "
            f"(email={self._supervisor.get('email', '')}, phone={self._supervisor.get('phone_number', '')})\n"
            f"Current Datetime: {self._datetime_str}\n"
            f"Available Apps:\n{apps_out.strip()}"
        )
        return obs, {
            "task_id": self.task_id,
            "task": self.task_instruction,
            "done": False,
            "won": False,
            "score": 0.0,
            "completed": False,
        }

    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        if self._stopped:
            raise RuntimeError("AppWorld episode already permanently stopped and scored.")
        self._step_idx += 1
        code = extract_python_code(action)
        lock_ctx = contextlib.nullcontext() if (self._leased_url or self.remote_url) else _AW_LOCK
        with lock_ctx:
            if not code:
                stdout = "[No executable Python code provided.]"
            else:
                stdout = self._world.execute(code) or "(Execution successful; no stdout. Use print(...) to inspect values.)"
            # 仅防极端单步 50K+ 输出撑爆 32K 窗口，默认保留高达 10,000 字符完整 JSON/文档
            if len(stdout) > 10000:
                stdout = stdout[:7000] + f"\n... [truncated {len(stdout) - 9000} chars] ...\n" + stdout[-2000:]
            completed = bool(self._world.task_completed())
            done = completed or (self._step_idx >= self.max_steps)
            won = False
            score = 0.0
            eval_meta: Optional[Dict[str, Any]] = None
            if done:
                self._stopped = True
                ev = self._world.evaluate()
                p_cnt = int(getattr(ev, "pass_count", 0) or 0)
                n_tst = int(getattr(ev, "num_tests", 0) or 0)
                won = bool(getattr(ev, "success", False))
                score = round(100.0 * p_cnt / n_tst, 2) if n_tst > 0 else (100.0 if won else 0.0)
                eval_meta = {
                    "success": won,
                    "pass_count": p_cnt,
                    "num_tests": n_tst,
                    "test_pass_rate": round(p_cnt / n_tst, 4) if n_tst > 0 else 0.0,
                }
                self._eval_cache = eval_meta
            return stdout, {
                "task_id": self.task_id,
                "done": done,
                "won": won,
                "score": score,
                "completed": completed,
                "eval_result": eval_meta,
            }

    def _close_unlocked(self) -> None:
        if self._world is not None:
            try:
                self._world.close()
            except Exception:
                pass
            self._world = None
        if self._leased_url is not None and self._leased_pool is not None:
            try:
                self._leased_pool.put(self._leased_url)
            except Exception:
                pass
            self._leased_url = None
            self._leased_pool = None

    def close(self) -> None:
        lock_ctx = contextlib.nullcontext() if (self._leased_url or self.remote_url) else _AW_LOCK
        with lock_ctx:
            self._stopped = True
            self._close_unlocked()

    def syntax_guide(self) -> str:
        return (
            "AppWorld Python REPL Official Interface:\n"
            "- Write pure executable Python code (thoughts in `# comments`, variables persist across turns in the same episode REPL).\n"
            "- `apis` is ALREADY pre-loaded in the REPL namespace; NEVER write `import apis` or `from apis import ...` (the sandbox forbids importing `apis`).\n"
            "- Access tokens returned by `apis.<app>.login(...)` (dict with `'access_token'` key) stay valid and persist across turns throughout the episode; they do NOT expire between code blocks.\n"
            "- Always wrap expressions in `print(...)` to view results (never write `x = print(...)`).\n"
            "- Public API discovery: `apis.api_docs.show_app_descriptions()`, "
            "`apis.api_docs.show_api_descriptions(app_name='<app>')`, "
            "`apis.api_docs.show_api_doc(app_name='<app>', api_name='<api>')`.\n"
            "- Always inspect `show_api_doc` before calling unfamiliar endpoints; loop `page_index = 0, 1, 2, ...` until empty list `[]` for paginated APIs.\n"
            "- Supervisor personal info, account passwords/credentials, addresses, and payment cards are in `supervisor` app.\n"
            "- Friends, family, coworkers, roommates refer to contacts in the `phone` app.\n"
            "- Current date/time: use `datetime.now()` or `phone` app; use full day bounds `00:00:00` to `23:59:59`.\n"
            "- File system references mean the `file_system` app APIs (NOT Python `os`).\n"
            "- Finish by calling `apis.supervisor.complete_task()` (pass `answer=<scalar>` ONLY when the task explicitly asks for a specific information answer; omit `answer` completely for action/modification tasks!).\n"
            "- Important: REPL stdout `'Execution successful.'` ONLY means the Python code ran without raising an exception — it does NOT mean the task evaluator passed the task."
        )

    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        msgs = _render_official_messages(self._supervisor, self.task_instruction)
        additions: List[str] = []
        if subtask_mode:
            additions.append(
                "Task-Flow Execution Protocol:\n"
                "- Write pure executable Python code (no markdown fences; brief thoughts as `# comments`).\n"
                "- Follow the [TASK FLOW BOARD] step by step from the [ACTIVE] stage toward the final stage.\n"
                "- Always `print(...)` key retrieved data, computed results, and API responses so progress is visible in stdout "
                "(do NOT write empty comment-only blocks or special completion tags — stage transitions are tracked automatically from your printed outputs).\n"
                "- Call `apis.supervisor.complete_task(...)` ONLY once all task requirements across the entire flow are verified."
            )
        if extra_guidance and extra_guidance.strip():
            additions.append(extra_guidance.strip())
        if additions and msgs and msgs[-1]["role"] == "user":
            msgs[-1]["content"] = msgs[-1]["content"] + "\n\n" + "\n\n".join(additions)
        return msgs

    def parse_actor_output(
        self,
        raw_text: str,
        subtask_mode: bool = False,
    ) -> Tuple[Optional[str], bool]:
        code = extract_python_code(raw_text)
        if not code:
            return None, False
        done_claimed = bool(_SUBTASK_DONE_COMMENT_RE.search(code)) if subtask_mode else False
        return code, done_claimed

    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        if runtime_note:
            return f"{obs}\n\n{runtime_note}"
        return obs

    def format_retry_prompt(self, attempt: int) -> str:
        return (
            f"Format error (attempt {attempt}): output valid executable Python code only "
            "(no extra prose outside comments, wrap outputs in `print(...)`)."
        )

    def is_error_observation(self, obs: str) -> bool:
        s = str(obs or "")
        return "Traceback" in s or "Execution failed" in s

    def guard_non_final_stage_action(self, action: str) -> Tuple[str, str]:
        """AppWorld 非最终阶段隔离执行协议保护：剥离误调用的 complete_task()，避免中间阶段提前结束整个 episode。"""
        code = extract_python_code(action)
        if "complete_task(" not in code:
            return action, ""
        kept_lines = []
        for ln in code.splitlines():
            if "complete_task(" in ln and not ln.lstrip().startswith("#"):
                kept_lines.append("# [BLOCKED IN NON-FINAL STAGE] " + ln)
            else:
                kept_lines.append(ln)
        cleaned = "\n".join(kept_lines).strip()
        warn = (
            "[STAGE SCOPE NOTICE] Removed premature `apis.supervisor.complete_task(...)` because this is an INTERMEDIATE stage "
            "(NOT the final stage). Verify this stage's postcondition and print the result so the flow can advance to the next stage."
        )
        return cleaned, warn
