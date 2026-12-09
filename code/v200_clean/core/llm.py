"""v200_clean 统一 LLM 客户端与无提示事实保真上下文压缩器（直连单卡 GPU3 9B-4bit vLLM）。"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_LLM_URL = os.environ.get("V200_LLM_URL", "http://127.0.0.1:8614/v1/chat/completions")
DEFAULT_LLM_MODEL = os.environ.get("V200_LLM_MODEL", "qwen3.5-9b-local")
DEFAULT_CTX_LIMIT = int(os.environ.get("V200_CTX_LIMIT", "32768"))

THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)


def strip_think(text: str) -> str:
    if not text:
        return ""
    s = THINK_RE.sub("", text)
    if "</think>" in s:
        s = s.split("</think>", 1)[1]
    return s.strip()


def estimate_tokens(text: str) -> int:
    """保守估算 token 数（兼容 JSON / 代码 / UUID 密集的 AppWorld 输出，避免静默超 32K 报 HTTP 400）。"""
    if not text:
        return 0
    return max(1, (len(text) + 1) // 2)


def estimate_messages_tokens(messages: List[Dict[str, str]]) -> int:
    return sum(estimate_tokens(m.get("content", "")) + 6 for m in messages)


def parse_json_object(text: str) -> Optional[Dict[str, Any]]:
    """稳健提取单个 JSON 对象（支持 ```json``` 围栏或首尾大括号匹配）。"""
    s = strip_think(text or "")
    if not s:
        return None
    if "```" in s:
        for blk in re.findall(r"```(?:json)?\s*(.*?)```", s, re.S | re.I):
            try:
                obj = json.loads(blk.strip())
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    i, j = s.find("{"), s.rfind("}")
    if i != -1 and j > i:
        try:
            obj = json.loads(s[i : j + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


class UsageTracker:
    """线程安全的 Token 与调用次数计量器。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.latency_s = 0.0

    def record(self, prompt_tokens: int, completion_tokens: int, latency_s: float) -> None:
        with self._lock:
            self.calls += 1
            self.prompt_tokens += int(prompt_tokens)
            self.completion_tokens += int(completion_tokens)
            self.latency_s += float(latency_s)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "calls": self.calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.prompt_tokens + self.completion_tokens,
                "latency_s": round(self.latency_s, 2),
            }

    def diff_since(self, before: Dict[str, Any]) -> Dict[str, Any]:
        cur = self.snapshot()
        return {
            "calls": cur["calls"] - before["calls"],
            "prompt_tokens": cur["prompt_tokens"] - before["prompt_tokens"],
            "completion_tokens": cur["completion_tokens"] - before["completion_tokens"],
            "total_tokens": cur["total_tokens"] - before["total_tokens"],
            "latency_s": round(cur["latency_s"] - before["latency_s"], 2),
        }


class LLMClient:
    """干净的单卡 vLLM 客户端，支持原生文本对话与强校验结构化 JSON 输出。"""

    def __init__(
        self,
        url: str = DEFAULT_LLM_URL,
        model: str = DEFAULT_LLM_MODEL,
        timeout: int = 180,
        ctx_limit: int = DEFAULT_CTX_LIMIT,
    ) -> None:
        self.url = url
        self.model = model
        self.timeout = timeout
        self.ctx_limit = ctx_limit
        self.usage = UsageTracker()

    def _shrink_messages_for_ctx(
        self,
        messages: List[Dict[str, str]],
        target_tokens: int,
    ) -> List[Dict[str, str]]:
        """上下文硬兜底裁剪：优先保留首部任务设定与尾部最新观测，绝不因 32K 溢出直接崩溃。"""
        cur = [dict(m) for m in messages]
        # 1. 多轮对话先删中间最旧轮次，保留前 2 条 + 后 6 条（若仍超则压到后 4 条）
        for keep_tail in (6, 4, 2):
            if estimate_messages_tokens(cur) <= target_tokens:
                return cur
            if len(cur) > 2 + keep_tail:
                cur = (
                    cur[:2]
                    + [{"role": "user", "content": "[Earlier intermediate turns omitted due to 32K context window limit.]"}]
                    + cur[-keep_tail:]
                )
        # 2. 若单条消息过长，按比例对最长消息做首尾保真裁剪
        guard = 0
        while estimate_messages_tokens(cur) > target_tokens and guard < 8:
            guard += 1
            idx_max = max(range(len(cur)), key=lambda i: len(cur[i].get("content", "")))
            txt = cur[idx_max].get("content", "")
            if len(txt) < 1200:
                break
            new_len = max(1000, int(len(txt) * 0.7))
            half = new_len // 2
            cur[idx_max]["content"] = (
                txt[:half] + f"\n... [{len(txt) - new_len} chars trimmed for context limit] ...\n" + txt[-half:]
            )
        return cur

    def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1024,
        temperature: float = 0.0,
        seed: Optional[int] = 42,
        retries: int = 4,
    ) -> Tuple[str, str]:
        """发送 OpenAI 兼容 Chat 请求，返回 (clean_text, finish_reason)。"""
        # 上下文安全保护：绝不超 32K 导致 HTTP 400
        cur_messages = [dict(m) for m in messages]
        max_in_budget = max(2048, self.ctx_limit - max(256, min(int(max_tokens), 2048)) - 512)
        if estimate_messages_tokens(cur_messages) > max_in_budget:
            cur_messages = self._shrink_messages_for_ctx(cur_messages, max_in_budget)

        last_err: Optional[Exception] = None
        for attempt in range(retries):
            est_in = estimate_messages_tokens(cur_messages)
            safe_max = max(128, min(int(max_tokens), self.ctx_limit - est_in - 256))
            body: Dict[str, Any] = {
                "model": self.model,
                "messages": cur_messages,
                "max_tokens": safe_max,
                "temperature": float(temperature),
            }
            if seed is not None:
                body["seed"] = int(seed)
            payload = json.dumps(body).encode("utf-8")

            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(
                    self.url,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                dt = time.perf_counter() - t0
                choice = (data.get("choices") or [{}])[0]
                raw = ((choice.get("message") or {}).get("content")) or ""
                clean = strip_think(raw)
                finish = str(choice.get("finish_reason") or "stop")
                u = data.get("usage") or {}
                p_tok = int(u.get("prompt_tokens") or est_in)
                c_tok = int(u.get("completion_tokens") or estimate_tokens(raw))
                self.usage.record(p_tok, c_tok, dt)
                return clean, finish
            except urllib.error.HTTPError as exc:
                err_body = ""
                try:
                    err_body = exc.read().decode("utf-8", errors="replace")[:500]
                except Exception:
                    pass
                last_err = RuntimeError(f"HTTP {exc.code}: {err_body or exc.reason}")
                if exc.code == 400 and any(
                    kw in err_body.lower() for kw in ("context", "max_model_len", "tokens", "too long", "length")
                ):
                    # 真实 tokenizer 比估算略高时，立刻收紧 25% 上下文原地重试
                    next_budget = max(4096, int(estimate_messages_tokens(cur_messages) * 0.72))
                    cur_messages = self._shrink_messages_for_ctx(cur_messages, next_budget)
                    continue
                if attempt + 1 < retries:
                    time.sleep(min(1.5 * (attempt + 1), 6.0))
            except Exception as exc:
                last_err = exc
                if attempt + 1 < retries:
                    time.sleep(min(1.5 * (attempt + 1), 6.0))
        raise RuntimeError(f"LLM request failed after {retries} attempts ({self.url}): {last_err}")

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        required_keys: Optional[List[str]] = None,
        max_tokens: int = 1200,
        temperature: float = 0.0,
        seed: Optional[int] = 42,
        json_retries: int = 2,
    ) -> Dict[str, Any]:
        """调用智能体并返回校验后的 JSON 字典；若被长度截断或格式微瑕，自动扩容/纠错重试。"""
        msgs = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        req = list(required_keys or [])
        cur_max = int(max_tokens)
        raw, finish = self.chat(msgs, max_tokens=cur_max, temperature=temperature, seed=seed)
        obj = parse_json_object(raw)

        # 若因输出长度截断，扩容重试一次
        if finish == "length" and (obj is None or not all(k in obj for k in req)):
            cur_max = min(int(cur_max * 1.6), 3000)
            raw, _ = self.chat(msgs, max_tokens=cur_max, temperature=0.0, seed=seed)
            obj = parse_json_object(raw)

        if obj is not None and all(k in obj for k in req):
            return obj

        for _ in range(json_retries):
            missing = [k for k in req if not (obj and k in obj)]
            fix_msgs = msgs + [
                {"role": "assistant", "content": raw[:800] if raw else "(empty)"},
                {
                    "role": "user",
                    "content": (
                        f"Your previous response was not valid JSON or missed required keys {missing}. "
                        f"Output ONLY ONE valid JSON object containing all required keys: {req}. No markdown commentary."
                    ),
                },
            ]
            raw, _ = self.chat(fix_msgs, max_tokens=cur_max, temperature=0.0, seed=seed)
            obj = parse_json_object(raw)
            if obj is not None and all(k in obj for k in req):
                return obj

        return obj if isinstance(obj, dict) else {}


# ==============================================================================
# M0: 无提示 5 栏客观事实状态卡压缩器（早触发防 9B 注意力模糊，绝不添加任何提示/建议！）
# ==============================================================================
_COMPRESS_SYSTEM = """You are a strict Fact-Preserving Working-Memory Compressor.
Your ONLY job is to compress an older segment of an agent's interaction history into a compact, lossless 5-section Objective Fact Card.

STRICT RULES:
1. Output EXACTLY these 5 compact sections (omit empty lines inside a section, keep it concise):
   - OBSERVED_ENTITIES_AND_LOCATIONS: locations visited (explicitly list locations observed empty of target), containers opened, objects/measurements seen.
   - VERIFIED_INTERFACES_AND_SCHEMAS: exact command/function/endpoint signatures already verified from environment documentation or successful calls (drop unused listings).
   - CONFIRMED_RUNTIME_DATA_AND_VARS: active state/variables, confirmed record IDs, exact original field values (timestamps, amounts, contacts, counts), and retrieval pages/ranges already fetched.
   - EXECUTED_STATE_MUTATIONS: actual create/update/delete/move/action calls already executed and their exact return outputs.
   - OBSERVED_ERRORS_AND_DEAD_ENDS: exact errors, invalid commands, or targets/actions that failed or caused early termination.
2. Preserve EVERY exact ID, number, contact, timestamp, location name, and error message.
3. NEVER give advice, hints, strategy suggestions, or speculate about what to do next! Record ONLY objective facts that ALREADY happened."""


def format_steps_with_budget(
    steps: List[Any],
    llm: Optional[LLMClient] = None,
    max_tokens_budget: int = 8000,
    keep_recent_verbatim: int = 6,
) -> str:
    """将轨迹步骤格式化为上下文块：预算内 100% 原样保留；仅当超长时对较早步做无提示事实保真压缩。"""
    if not steps:
        return "(no steps executed)"

    def _fmt_one(st: Any) -> str:
        sidx = getattr(st, "step_idx", st.get("step_idx") if isinstance(st, dict) else 0)
        sub_i = getattr(st, "subtask_idx", st.get("subtask_idx") if isinstance(st, dict) else 0)
        act = getattr(st, "action", st.get("action") if isinstance(st, dict) else "")
        obs = getattr(st, "observation", st.get("observation") if isinstance(st, dict) else "")
        pref = getattr(st, "prefix_replayed", st.get("prefix_replayed") if isinstance(st, dict) else False)
        tag = " [prefix_replayed]" if pref else ""
        return f"Step {sidx} (subtask {sub_i}{tag}):\n  Action:\n{act}\n  Observation:\n{obs}"

    full_text = "\n\n".join(_fmt_one(s) for s in steps)
    if estimate_tokens(full_text) <= max_tokens_budget:
        return full_text

    # 仅在确实超预算时，保留最近 keep_recent_verbatim 步 100% 原文，压缩更早步
    if len(steps) <= keep_recent_verbatim or llm is None:
        # 若没有 LLM 或步数本身很少但单步 stdout 极长，对每步 obs 做首尾保真裁剪
        trimmed = []
        per_step_char = max(600, int(max_tokens_budget * 1.8) // max(1, len(steps)))
        for s in steps:
            sidx = getattr(s, "step_idx", s.get("step_idx") if isinstance(s, dict) else 0)
            sub_i = getattr(s, "subtask_idx", s.get("subtask_idx") if isinstance(s, dict) else 0)
            act = str(getattr(s, "action", s.get("action") if isinstance(s, dict) else ""))
            obs = str(getattr(s, "observation", s.get("observation") if isinstance(s, dict) else ""))
            if len(obs) > per_step_char:
                half = per_step_char // 2
                obs = obs[:half] + f"\n... [{len(obs) - per_step_char} chars omitted] ...\n" + obs[-half:]
            trimmed.append(f"Step {sidx} (subtask {sub_i}):\n  Action:\n{act}\n  Observation:\n{obs}")
        return "\n\n".join(trimmed)

    older = steps[:-keep_recent_verbatim]
    recent = steps[-keep_recent_verbatim:]
    older_raw = "\n\n".join(_fmt_one(s) for s in older)
    # 若 older_raw 本身超 18K tok，先做首尾保护再交给压缩器
    if estimate_tokens(older_raw) > 18000:
        older_raw = format_steps_with_budget(older, llm=None, max_tokens_budget=15000, keep_recent_verbatim=len(older))
    summary, _ = llm.chat(
        [
            {"role": "system", "content": _COMPRESS_SYSTEM},
            {
                "role": "user",
                "content": f"Compress the following earlier trajectory steps ({len(older)} steps) into the 5-section Objective Fact Card (ZERO hints or advice):\n\n{older_raw}",
            },
        ],
        max_tokens=1100,
        temperature=0.0,
        seed=42,
    )
    recent_txt = "\n\n".join(_fmt_one(s) for s in recent)
    # 严格封顶总预算：若 recent 步本身含超长 JSON/stdout 倾倒，按剩余预算做首尾保真裁剪，杜绝穿透 max_tokens_budget！
    card_block = f"=== OBJECTIVE FACT CARD (Steps 1..{len(older)}, facts only — zero advice) ===\n{summary}"
    rem_budget = max(800, int(max_tokens_budget) - estimate_tokens(card_block) - 120)
    if estimate_tokens(recent_txt) > rem_budget:
        recent_txt = format_steps_with_budget(
            recent,
            llm=None,
            max_tokens_budget=rem_budget,
            keep_recent_verbatim=len(recent),
        )
    return (
        f"{card_block}\n\n"
        f"=== RECENT STEPS (Verbatim) ===\n{recent_txt}"
    )
