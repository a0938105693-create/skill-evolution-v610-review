"""ScienceWorld 环境适配器：100% 对齐 Codex (SkillPyramid / CFGM) 基准配置。

关键对齐项：
1. `simplifications="easy"`、`max_steps=30`、严格通关判定 `score >= 100.0`（对应 Codex `strict` 口径）；
2. 系统提示词逐字加载自 Codex `system_prompt_scienceworld.md`（含瞬移/容器敞开说明与 `Thought:/Action:` 原生纯文本格式）；
3. 彻底废除旧版 ALFWorld 遗留护栏劫持与 `bucket[:6]` 动作截断，动作原样送入模拟器执行。
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from v200_clean.envs.base import BaseEnvAdapter

_SW_LOCK = threading.Lock()
_CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"

_ACTION_LINE_RE = re.compile(r"(?:^|\n)\s*Action\s*:\s*(.+)", re.I)
_SUBTASK_DONE_RE = re.compile(r"(?:^|\n)\s*SubtaskDone\s*:\s*(YES|TRUE|DONE)\b", re.I)


def load_codex_sw_plan() -> Dict[str, Any]:
    return json.loads((_CONFIG_DIR / "codex_sw_plan.json").read_text(encoding="utf-8"))


def load_codex_sw_system_prompt() -> str:
    return (_CONFIG_DIR / "codex_sw_system_prompt.md").read_text(encoding="utf-8").strip()


class ScienceWorldEnvAdapter(BaseEnvAdapter):
    env_domain = "scienceworld"

    def __init__(
        self,
        task_name: str,
        variation_idx: int,
        simplifications: str = "easy",
        max_steps: int = 30,
    ) -> None:
        self.task_name = str(task_name)
        self.variation_idx = int(variation_idx)
        self.simplifications = str(simplifications)
        self.max_steps = int(max_steps)
        self.task_id = f"scienceworld-{self.task_name}-{self.variation_idx}"
        self.task_instruction = ""
        self._env = None
        self._step_idx = 0
        self._last_obs = ""
        self._best_score = 0.0
        self._sys_template = load_codex_sw_system_prompt()

    def _ensure_env(self) -> None:
        if self._env is None:
            from scienceworld import ScienceWorldEnv
            self._env = ScienceWorldEnv("", "", envStepLimit=self.max_steps)

    def reset(self) -> Tuple[str, Dict[str, Any]]:
        self._step_idx = 0
        self._best_score = 0.0
        with _SW_LOCK:
            self._ensure_env()
            self._env.load(self.task_name, self.variation_idx, self.simplifications, generateGoldPath=False)
            raw_obs, info = self._env.reset()
            self.task_instruction = re.sub(r"\s+", " ", str(self._env.get_task_description() or "")).strip()
            look_txt = str(self._env.look() or "").strip()
            raw_s = str(raw_obs or "").strip()
            obs = f"{raw_s}\n{look_txt}".strip() if (look_txt and look_txt not in raw_s) else (raw_s or look_txt)
            self._last_obs = obs
            return obs, {
                "task_id": self.task_id,
                "task": self.task_instruction,
                "done": False,
                "won": False,
                "score": 0.0,
                "raw_score": 0.0,
            }

    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        self._step_idx += 1
        act = str(action or "").strip()
        with _SW_LOCK:
            raw_obs, _reward, done_flag, info = self._env.step(act)
            info_d = dict(info or {})
            raw_score = float(info_d.get("score", 0.0) or 0.0)
            score = max(0.0, raw_score)
            self._best_score = max(self._best_score, score)
            won = bool(raw_score >= 100.0)
            penalty_term = bool(done_flag and raw_score < 0.0)
            done = bool(done_flag) or won or (self._step_idx >= self.max_steps)
            obs = str(raw_obs or "").strip()
            if penalty_term:
                obs = f"{obs}\n[Environment Terminated: episode failed immediately with penalty (wrong focus target)]".strip()
            self._last_obs = obs
            return obs, {
                "task_id": self.task_id,
                "done": done,
                "won": won,
                "score": score,
                "raw_score": raw_score,
                "best_score": self._best_score,
                "terminated_with_penalty": penalty_term,
            }

    def close(self) -> None:
        with _SW_LOCK:
            if self._env is not None:
                try:
                    self._env.close()
                except Exception:
                    pass
                self._env = None

    def syntax_guide(self) -> str:
        # 去掉 {{skill_reference}} 占位，作为规划器/方法二共享的官方环境说明
        return self._sys_template.replace("{{skill_reference}}", "").strip()

    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        sys_txt = self._sys_template.replace("{{skill_reference}}", extra_guidance.strip() if extra_guidance else "")
        if subtask_mode:
            sys_txt += (
                "\n\nTask-Flow Execution Protocol:\n"
                "Follow the [TASK FLOW BOARD] step by step from the [ACTIVE] stage toward the final stage.\n"
                "Use pure native format ONLY (no extra status fields needed — stage completion is tracked automatically from real observations):\n"
                "Thought: <your brief grounded reasoning>\n"
                "Action: <your exact ScienceWorld action>"
            )
        user_txt = f"Task: {self.task_instruction}\n\nInitial Observation:\n{self._last_obs}"
        return [
            {"role": "system", "content": sys_txt.strip()},
            {"role": "user", "content": user_txt},
        ]

    def parse_actor_output(
        self,
        raw_text: str,
        subtask_mode: bool = False,
    ) -> Tuple[Optional[str], bool]:
        txt = str(raw_text or "").strip()
        if not txt:
            return None, False
        done_claimed = bool(_SUBTASK_DONE_RE.search(txt)) if subtask_mode else False
        matches = list(_ACTION_LINE_RE.finditer(txt))
        if not matches:
            return None, done_claimed
        act = matches[-1].group(1).strip()
        # 清洗偶发引号/反引号/尾随 SubtaskDone
        act = re.split(r"\s+SubtaskDone\s*:", act, maxsplit=1, flags=re.I)[0].strip()
        act = act.strip("`\"'").strip()
        if not act:
            return None, done_claimed
        return act, done_claimed

    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        base = f"Observation: {obs}"
        if runtime_note:
            return f"{base}\n\n{runtime_note}"
        return base

    def format_retry_prompt(self, attempt: int) -> str:
        return (
            f"Format error (attempt {attempt}): missing executable `Action:` line. "
            "Respond with:\nThought: <your thoughts>\nAction: <one valid ScienceWorld command>"
        )

    _NOOP_MARKERS = ("No known action matches", "Unknown action", "I'm not sure what you mean", "I'm not sure how to")

    def is_error_observation(self, obs: str) -> bool:
        s = str(obs or "")
        return any(m in s for m in self._NOOP_MARKERS) or "Ambiguous request" in s

    def compact_replay_actions(self, actions: List[str], observations: List[str]) -> List[str]:
        """ScienceWorld 中无法识别的指令不改变环境状态，重放时去掉以节省 30 步上限；
        歧义提示后紧跟的编号选择与原指令成对保留。"""
        out: List[str] = []
        n = len(actions)
        i = 0
        while i < n:
            act, obs = actions[i], (observations[i] if i < len(observations) else "")
            if "Ambiguous request" in obs:
                if i + 1 < n and str(actions[i + 1]).strip().isdigit():
                    out.extend([act, actions[i + 1]])
                    i += 2
                    continue
                i += 1
                continue
            if any(m in obs for m in self._NOOP_MARKERS):
                i += 1
                continue
            out.append(act)
            i += 1
        return out
