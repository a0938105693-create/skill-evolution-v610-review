"""Phase 1E: v700 统一环境抽象基类（新增 env_domain_name 只读属性、文档/无效果观测识别与脱敏钩子）。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from v700_clean.core.security import redact_secrets


class BaseEnvAdapter(ABC):
    env_domain: str = ""
    max_steps: int = 30
    task_id: str = ""
    task_instruction: str = ""

    @property
    def env_domain_name(self) -> str:
        """只读环境作用域标识，供 EventSemanticFrame.slot0_env_context 参数化注入（核心内核 0 硬编码）。"""
        return self.env_domain

    @abstractmethod
    def reset(self) -> Tuple[str, Dict[str, Any]]:
        """重置环境并返回 (initial_observation, info)。"""

    @abstractmethod
    def step(self, action: str) -> Tuple[str, Dict[str, Any]]:
        """执行动作并返回 (observation, info)。"""

    @abstractmethod
    def close(self) -> None:
        """安全释放环境资源。"""

    @abstractmethod
    def syntax_guide(self) -> str:
        """返回客观准确的官方环境语法与终止契约说明（零单题提示）。"""

    @abstractmethod
    def build_initial_messages(
        self,
        extra_guidance: str = "",
        subtask_mode: bool = False,
    ) -> List[Dict[str, str]]:
        """构造初始对话消息列表。"""

    @abstractmethod
    def parse_actor_output(
        self,
        raw_text: str,
        subtask_mode: bool = False,
    ) -> Tuple[Optional[str], bool]:
        """解析 Actor 输出，返回 (executable_action_or_None, subtask_done_claimed)。"""

    @abstractmethod
    def format_observation_turn(self, obs: str, runtime_note: str = "") -> str:
        """格式化环境观测反馈。"""

    @abstractmethod
    def format_retry_prompt(self, attempt: int) -> str:
        """中性格式重试提示。"""

    def is_error_observation(self, obs: str) -> bool:
        """该观测是否表示动作无效或执行失败。"""
        return False

    def is_doc_or_noop_observation(self, action: str, obs: str) -> bool:
        """该步观测是否属于报错反馈或纯文档查询（不得充当状态变更验收证据）。"""
        return self.is_error_observation(obs)

    def compact_replay_actions(self, actions: List[str], observations: List[str]) -> List[str]:
        """压缩已验证前缀中的无效报错/纯文档查询步。"""
        return list(actions)

    def guard_non_final_stage_action(self, action: str) -> Tuple[str, str]:
        """非最终阶段单阶段隔离执行时的安全协议护栏，返回 (safe_action, warning)。"""
        return action, ""

    def sanitize_for_memory(self, text: str, redact_email_pii: bool = False) -> str:
        """写入日志、跨重试记忆或技能草稿前统一脱敏敏感凭据（Requirement 9）。"""
        clean, _ = redact_secrets(text, redact_email_pii=redact_email_pii)
        return clean
