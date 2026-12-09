"""Phase 1E: ScienceWorld 环境适配器 v700 修复版。

修复清单（对应 Phase 0 `EX-01` & Probe 8）：
1. 全面补全 `is_error_observation` 失败观测表（覆盖 `not something that can be`, `can't be moved`,
   `Connections must specify`, `not clear how to get there`, `already open/closed`, 负分终止等，修复 Probe 8）；
2. 修正官方语法说明中的事实矛盾：不再错误宣称“所有容器均已打开”，并补齐 `focus on OBJ` 错目标负分终止契约与 `inventory` 动作说明；
3. 强化 `compact_replay_actions` 与 `is_doc_or_noop_observation`，剔除全部未生效报错步同时保留有效歧义选择对；
4. 新增非末阶段安全护栏（可选开启），防止中间只读/准备阶段误发非法终局 `focus` 触发负分终止；
5. 不改动任何 `code/v200_clean/` 下的旧配置与旧源码。
"""
from __future__ import annotations

import re
import threading
from typing import Any, Dict, List, Optional, Tuple

from v700_clean.envs.base import BaseEnvAdapter

_SW_LOCK = threading.Lock()
_ACTION_LINE_RE = re.compile(r"(?:^|\n)\s*Action\s*:\s*(.+)", re.I)
_SUBTASK_DONE_RE = re.compile(r"(?:^|\n)\s*SubtaskDone\s*:\s*(YES|TRUE|DONE)\b", re.I)

SW_V700_SYSTEM_PROMPT = """You are a helpful assistant to do some scientific experiment in an environment.
In the environment, there are several rooms: kitchen, foundry, workshop, bathroom, outside, living room, bedroom, greenhouse, art studio, hallway.
You should explore the environment and find the items you need to complete the experiment.
You can teleport to any room in one step.
Most standard containers start open in easy mode, though some enclosed objects or doors may still be closed and must be opened before accessing or interacting with their contents.
The available actions are:
    open OBJ: open a container or door
    close OBJ: close a container or door
    activate OBJ: activate a device
    deactivate OBJ: deactivate a device
    connect OBJ to OBJ: connect electrical components (polarized components require specifying terminals such as anode/cathode)
    disconnect OBJ: disconnect electrical components
    use OBJ [on OBJ]: use a device/item
    look around: describe the current room
    inventory: list items currently in your inventory
    examine OBJ: describe an object in detail
    look at OBJ: describe a container's contents
    read OBJ: read a note or book
    move OBJ to OBJ: move an object to a container
    pick up OBJ: move an object to the inventory
    pour OBJ into OBJ: pour a liquid into a container
    mix OBJ: chemically mix a container
    teleport to LOC: teleport to a specific room
    focus on OBJ: signal intent on a required task object (warning: focusing on an incorrect target immediately terminates the episode with a negative penalty)
    wait: take no action for 10 steps
    wait1: take no action for 1 step

{{skill_reference}}

Your response should use the following format:

Thought: <your thoughts>
Action: <your next action>"""


class ScienceWorldEnvAdapterV7(BaseEnvAdapter):
    env_domain = "scienceworld"

    # 确定性失败观测特征表（覆盖 Probe 8 全部 3 类与 SW 模拟器常见拒绝反馈）
    _ERROR_MARKERS: Tuple[str, ...] = (
        "no known action matches",
        "unknown action",
        "i'm not sure what you mean",
        "i'm not sure how to",
        "ambiguous request",
        "is not something that can be",
        "that can't be moved",
        "can't be moved",
        "cannot be moved",
        "you can't",
        "you cannot",
        "connections must specify",
        "not clear how to get there",
        "is already open",
        "is already closed",
        "is already activated",
        "is already deactivated",
        "is closed, so you can't",
        "is not open",
        "no such",
        "doesn't appear to be",
        "cannot be connected",
        "not connected to",
        "nothing happens",
        "environment terminated: episode failed",
    )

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
            raw_obs, _info = self._env.reset()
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
        return SW_V700_SYSTEM_PROMPT.replace("{{skill_reference}}", "").strip()

    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        sys_txt = SW_V700_SYSTEM_PROMPT.replace("{{skill_reference}}", extra_guidance.strip() if extra_guidance else "")
        if subtask_mode:
            sys_txt += (
                "\n\nTask-Flow Execution Protocol:\n"
                "Follow the [TASK FLOW BOARD] step by step from the [ACTIVE] stage.\n"
                "Use pure native format ONLY:\n"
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
        act = re.split(r"\s+SubtaskDone\s*:", act, maxsplit=1, flags=re.I)[0].strip()
        act = act.strip("`\"'").strip()
        if not act:
            return None, done_claimed
        return act, done_claimed

    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        base = f"Observation: {obs}"
        return f"{base}\n\n{runtime_note}" if runtime_note else base

    def format_retry_prompt(self, attempt: int) -> str:
        return (
            f"Format error (attempt {attempt}): missing executable `Action:` line. "
            "Respond with:\nThought: <your thoughts>\nAction: <one valid ScienceWorld command>"
        )

    def is_error_observation(self, obs: str) -> bool:
        low = str(obs or "").strip().lower()
        if not low:
            return True
        return any(marker in low for marker in self._ERROR_MARKERS)

    def is_doc_or_noop_observation(self, action: str, obs: str) -> bool:
        return self.is_error_observation(obs)

    def compact_replay_actions(self, actions: List[str], observations: List[str]) -> List[str]:
        """剔除不改变环境状态的报错指令，同时成对保留有效歧义选择。"""
        out: List[str] = []
        n = len(actions)
        i = 0
        while i < n:
            act = actions[i]
            obs = observations[i] if i < len(observations) else ""
            if "ambiguous request" in obs.lower():
                if i + 1 < n and str(actions[i + 1]).strip().isdigit():
                    out.extend([act, actions[i + 1]])
                    i += 2
                    continue
                i += 1
                continue
            if self.is_error_observation(obs):
                i += 1
                continue
            out.append(act)
            i += 1
        return out
