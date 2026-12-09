"""敏感凭据检测与脱敏模块（Requirement 9：覆盖日志、记忆、技能与轨迹观测）。

纯确定性程序规则，不依赖外部模型；防止如 T05 (AW 60d0b5b_1) 明文 Venmo 密码 `]^JbJnD.`
或 T06 (AW 07b42fd_1) JWT `access_token` 泄露到跨重试记忆、日志或通用技能内容中。
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class SecretFinding:
    category: str
    matched_preview: str
    span: Tuple[int, int]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "matched_preview": self.matched_preview,
            "span": list(self.span),
        }


# 有序检测规则：高特异性凭据优先，避免误伤常规英文词汇或 `$var.<slot>` 占位符
_SECRET_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    # 1. JWT Token (如 AppWorld Spotify/Venmo login 返回的 eyJ...)
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,}\b"),
        "[REDACTED_JWT]",
    ),
    # 2. 常见云/模型 API Key 前缀
    (
        "api_key_prefix",
        re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
        "[REDACTED_API_KEY]",
    ),
    # 3. Authorization Bearer Token
    (
        "bearer_token",
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"),
        "Bearer [REDACTED_TOKEN]",
    ),
    # 4. 代码/JSON 中的凭据键值赋值 (password='...', "password": "...", access_token="...", api_key="...")
    (
        "credential_assignment",
        re.compile(
            r"""(?i)(\b(?:password|passwd|passcode|access_token|refresh_token|api_key|secret_key|auth_token|client_secret)\b['"]?\s*[:=]\s*['"])((?!\$var\.|\[REDACTED)[^'"]{3,})(['"])"""
        ),
        r"\1[REDACTED_SECRET]\3",
    ),
    # 5. 自然语言句子中的明文密码/密钥陈述（覆盖 T05: "The Venmo password for the supervisor account is `]^JbJnD`."）
    (
        "nl_password_statement",
        re.compile(
            r"""(?i)(\b(?:password|passwd|passcode|pin|secret|access\s+token)\b(?:\s+for\s+[^.!?\n]{1,64}?)?\s+(?:is|equals|=|:)\s*`?['"]?)((?!\$var\.|\[REDACTED|stored\b|required\b|obtained\b|valid\b|retrieved\b|unknown\b|empty\b|missing\b|none\b|null\b|persistent\b)[^\s'"`,;]{4,})(['"`]?)"""
        ),
        r"\1[REDACTED_SECRET]\3",
    ),
]

# 仅在通用技能体/Gotcha 审计时启用的个人标识信息（硬编码邮箱）
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def detect_secrets(text: str, include_email_pii: bool = False) -> List[SecretFinding]:
    """检测文本中是否包含敏感凭据（密码、JWT、API Key、Bearer Token；可选包含硬编码邮箱）。"""
    s = str(text or "")
    if not s:
        return []
    findings: List[SecretFinding] = []
    for cat, pat, _ in _SECRET_PATTERNS:
        for m in pat.finditer(s):
            val = m.group(2) if (m.lastindex and m.lastindex >= 2) else m.group(0)
            preview = val[:4] + "***" if len(val) > 6 else "***"
            findings.append(SecretFinding(category=cat, matched_preview=preview, span=m.span()))
    if include_email_pii:
        for m in _EMAIL_RE.finditer(s):
            val = m.group(0)
            findings.append(SecretFinding(category="hardcoded_email_pii", matched_preview=val[:3] + "***", span=m.span()))
    return findings


def redact_secrets(text: str, redact_email_pii: bool = False) -> Tuple[str, List[SecretFinding]]:
    """确定性脱敏文本中的敏感凭据，返回 `(脱敏后文本, 命中的凭据清单)`。"""
    s = str(text or "")
    findings = detect_secrets(s, include_email_pii=redact_email_pii)
    if not findings:
        return s, []
    out = s
    for _, pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    if redact_email_pii:
        out = _EMAIL_RE.sub("[REDACTED_EMAIL]", out)
    return out, findings


def sanitize_record(obj: Any, redact_email_pii: bool = False) -> Tuple[Any, List[SecretFinding]]:
    """递归脱敏任意日志/记忆/技能字典结构（非破坏性深拷贝，返回脱敏副本与所有命中清单）。"""
    all_findings: List[SecretFinding] = []

    def _walk(node: Any) -> Any:
        if isinstance(node, str):
            clean, fds = redact_secrets(node, redact_email_pii=redact_email_pii)
            all_findings.extend(fds)
            return clean
        if isinstance(node, list):
            return [_walk(x) for x in node]
        if isinstance(node, tuple):
            return tuple(_walk(x) for x in node)
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        return copy.deepcopy(node)

    return _walk(obj), all_findings
