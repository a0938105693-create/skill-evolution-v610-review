"""v200_clean 统一环境抽象接口（ScienceWorld 与 AppWorld 完全对称共享）。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple


class BaseEnvAdapter(ABC):
    env_domain: str = ""
    max_steps: int = 30
    task_id: str = ""
    task_instruction: str = ""

    @abstractmethod
    def reset(self) -> Tuple[str, Dict[str, Any]]:
        """重置环境，返回 (initial_observation, info)。严禁在评测期偷看隐藏评测结果。"""

    @abstractmethod
    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        """执行动作，返回 (observation, info)。info 至少含 done, won, score。"""

    @abstractmethod
    def close(self) -> None:
        """安全释放环境资源。"""

    @abstractmethod
    def syntax_guide(self) -> str:
        """返回面向规划器/方法二/提炼器的官方公开环境语法说明。"""

    @abstractmethod
    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        """构造与 Codex 基准对齐的初始对话消息列表（全基线与我方共享同一套原生底座格式）。"""

    @abstractmethod
    def parse_actor_output(
        self,
        raw_text: str,
        subtask_mode: bool = False,
    ) -> Tuple[Optional[str], bool]:
        """解析 Actor 输出，返回 (executable_action_or_None, subtask_done_claimed)。"""

    @abstractmethod
    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        """将环境反馈格式化为下一轮 user 消息。"""

    @abstractmethod
    def format_retry_prompt(self, attempt: int) -> str:
        """当模型输出格式缺失动作时的中性格式纠正提示（全臂共享）。"""

    def is_error_observation(self, obs: str) -> bool:
        """该观测是否表示动作无效/执行报错（环境知识，由各适配器覆盖）。"""
        return False

    def compact_replay_actions(self, actions: List[str], observations: List[str]) -> List[str]:
        """把一个已核验阶段的动作序列压缩成可确定性重放的前缀：默认原样保留（各适配器可去掉不改变状态的无效指令）。"""
        return list(actions)

    def guard_non_final_stage_action(self, action: str) -> Tuple[str, str]:
        """非最终阶段单阶段隔离攻克时的阶段协议保护：拦截提前终局交卷调用，防止中间阶段误杀整个 episode。
        返回 (cleaned_action, protocol_warning)。默认原样透传。"""
        return action, ""
