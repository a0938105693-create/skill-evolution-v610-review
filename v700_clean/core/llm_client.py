"""Phase 2A: 同构冻结 9B 基座模型 OpenAI 兼容客户端（线程安全 + 精确 Token/耗时统计）。"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_LLM_URL = os.environ.get("V700_LLM_URL", "http://127.0.0.1:8614/v1/chat/completions")
DEFAULT_LLM_MODEL = os.environ.get("V700_LLM_MODEL", "qwen3.5-9b-local")

_THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)


def strip_think_tags(text: str) -> str:
    s = str(text or "")
    s = _THINK_RE.sub("", s)
    if "<think>" in s and "</think>" not in s:
        s = s.split("<think>", 1)[0]
    return s.strip()


def extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """确定性提取单个 JSON 对象（支持 markdown 围栏与首尾配对大括号扫描）。"""
    s = strip_think_tags(raw_text)
    if not s:
        return None
    # 1. 直接解析
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    # 2. 代码块围栏
    m_fence = re.search(r"```(?:json)?\s*\n(\{.*?\})\s*```", s, re.S | re.I)
    if m_fence:
        try:
            obj = json.loads(m_fence.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    # 3. 括号平衡扫描（防止截断 JSON 时误抽出内层子字典！）
    stripped = s.lstrip()
    if stripped.startswith("{") and not stripped.rstrip().endswith("}"):
        # 顶层 JSON 已被 max_tokens 截断，严禁错把内层子对象当作顶层结果返回
        return None
    start = s.find("{")
    while start != -1:
        depth = 0
        in_str = False
        esc = False
        closed = False
        for i in range(start, len(s)):
            ch = s[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        closed = True
                        cand = s[start : i + 1]
                        try:
                            obj = json.loads(cand)
                            if isinstance(obj, dict):
                                return obj
                        except Exception:
                            break
        if not closed:
            # 该顶层对象未闭合（疑似截断），直接停止，不向内层钻取
            return None
        start = s.find("{", start + 1)
    return None


@dataclass
class LLMUsageStats:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    wall_sec: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def record(self, prompt_t: int, comp_t: int, dt: float) -> None:
        with self._lock:
            self.calls += 1
            self.prompt_tokens += int(prompt_t)
            self.completion_tokens += int(comp_t)
            self.total_tokens += int(prompt_t) + int(comp_t)
            self.wall_sec += float(dt)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "calls": self.calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.total_tokens,
                "wall_sec": round(self.wall_sec, 3),
            }

    def diff_since(self, snap: Dict[str, Any]) -> Dict[str, Any]:
        cur = self.snapshot()
        return {
            "calls": cur["calls"] - snap["calls"],
            "prompt_tokens": cur["prompt_tokens"] - snap["prompt_tokens"],
            "completion_tokens": cur["completion_tokens"] - snap["completion_tokens"],
            "total_tokens": cur["total_tokens"] - snap["total_tokens"],
            "wall_sec": round(cur["wall_sec"] - snap["wall_sec"], 3),
        }


class Frozen9BClient:
    """同构冻结 9B 推理客户端（严禁切往任何外部更强教师模型）。"""

    def __init__(
        self,
        url: str = DEFAULT_LLM_URL,
        model: str = DEFAULT_LLM_MODEL,
        timeout: int = 90,
        enable_thinking: bool = False,
    ) -> None:
        self.url = str(url)
        self.model = str(model)
        self.timeout = int(timeout)
        self.enable_thinking = bool(enable_thinking)
        self.usage = LLMUsageStats()

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1200,
        temperature: float = 0.0,
        seed: int = 42,
        retries: int = 2,
    ) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
        """调用冻结 9B 输出 JSON，返回 `(parsed_dict_or_None, raw_text, call_usage)`。"""
        raw_text = ""
        call_p = 0
        call_c = 0
        t_start = time.perf_counter()

        for attempt in range(retries + 1):
            payload: Dict[str, Any] = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt if attempt == 0 else (user_prompt + "\n\n[FORMAT REMINDER] Output ONLY one valid JSON object with no markdown commentary.")},
                ],
                "max_tokens": int(max_tokens),
                "temperature": float(temperature),
                "seed": int(seed + attempt * 17),
                "chat_template_kwargs": {"enable_thinking": self.enable_thinking},
            }
            req = urllib.request.Request(
                self.url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            t0 = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                dt = time.perf_counter() - t0
                choice = (body.get("choices") or [{}])[0]
                raw_text = str((choice.get("message") or {}).get("content") or "")
                usg = body.get("usage") or {}
                pt = int(usg.get("prompt_tokens") or 0)
                ct = int(usg.get("completion_tokens") or 0)
                self.usage.record(pt, ct, dt)
                call_p += pt
                call_c += ct
                parsed = extract_json_object(raw_text)
                if parsed is not None:
                    return parsed, raw_text, {
                        "calls": attempt + 1,
                        "prompt_tokens": call_p,
                        "completion_tokens": call_c,
                        "total_tokens": call_p + call_c,
                        "wall_sec": round(time.perf_counter() - t_start, 3),
                    }
            except Exception as exc:
                dt = time.perf_counter() - t0
                raw_text = f"[LLM_ERROR] {type(exc).__name__}: {exc}"
                self.usage.record(0, 0, dt)
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))

        return None, raw_text, {
            "calls": retries + 1,
            "prompt_tokens": call_p,
            "completion_tokens": call_c,
            "total_tokens": call_p + call_c,
            "wall_sec": round(time.perf_counter() - t_start, 3),
        }

    def chat_messages(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 800,
        temperature: float = 0.0,
        seed: int = 42,
        retries: int = 2,
    ) -> Tuple[str, Dict[str, Any]]:
        """Phase 2A-R2: 同构冻结 9B 多轮对话接口（用于真实环境计划引导执行，不改动 chat_json 契约）。"""
        raw_text = ""
        call_p = 0
        call_c = 0
        t_start = time.perf_counter()
        last_err = ""

        for attempt in range(retries + 1):
            payload: Dict[str, Any] = {
                "model": self.model,
                "messages": list(messages),
                "max_tokens": int(max_tokens),
                "temperature": float(temperature),
                "seed": int(seed + attempt * 19),
                "chat_template_kwargs": {"enable_thinking": self.enable_thinking},
            }
            req = urllib.request.Request(
                self.url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            t0 = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                dt = time.perf_counter() - t0
                choice = (body.get("choices") or [{}])[0]
                raw_text = strip_think_tags(str((choice.get("message") or {}).get("content") or ""))
                usg = body.get("usage") or {}
                pt = int(usg.get("prompt_tokens") or 0)
                ct = int(usg.get("completion_tokens") or 0)
                self.usage.record(pt, ct, dt)
                call_p += pt
                call_c += ct
                if raw_text:
                    return raw_text, {
                        "calls": attempt + 1,
                        "prompt_tokens": call_p,
                        "completion_tokens": call_c,
                        "total_tokens": call_p + call_c,
                        "wall_sec": round(time.perf_counter() - t_start, 3),
                    }
            except Exception as exc:
                dt = time.perf_counter() - t0
                last_err = f"[LLM_ERROR] {type(exc).__name__}: {exc}"
                self.usage.record(0, 0, dt)
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))

        return raw_text or last_err, {
            "calls": retries + 1,
            "prompt_tokens": call_p,
            "completion_tokens": call_c,
            "total_tokens": call_p + call_c,
            "wall_sec": round(time.perf_counter() - t_start, 3),
        }
