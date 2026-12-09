"""100% 公平对称的 4 类基线执行器（与我方共享同一单卡 9B、同一 Codex 环境适配器、同一最大步数与重试预算）：

1. `raw_9b`        : 原始 9B 单次执行 (pass@1, T=0.0)
2. `pass_at_n`     : 多次采样基线 (Pass@K, 第1轮 T=0.0, 后续轮 T=0.6 换 seed，代表采样类方法探索效率)
3. `reflexion`     : 整段轨迹反思基线 (Reflexion, 每轮失败后对完整轨迹做一次反思总结并重头再跑)
4. `error_pattern` : 错误模式提炼与累积基线 (融合 EvoSkillBank 失败三要素 + SkillPyramid `## Caution / ## Cause` 失败教训)
"""
from __future__ import annotations

import json
import time
from typing import Any, Callable, Dict, List, Optional

from v200_clean.core.llm import LLMClient, estimate_messages_tokens, format_steps_with_budget
from v200_clean.core.prompts import BASELINE_ERROR_PATTERN_SYSTEM, BASELINE_REFLEXION_SYSTEM
from v200_clean.core.schemas import EpisodeTrace, StepRecord
from v200_clean.envs.base import BaseEnvAdapter


def run_single_native_episode(
    env: BaseEnvAdapter,
    llm: LLMClient,
    extra_guidance: str = "",
    temperature: float = 0.0,
    seed: int = 42,
) -> EpisodeTrace:
    """用与 Codex 完全一致的原生单轮循环执行 1 次完整 episode（零额外护栏劫持）。"""
    t0 = time.perf_counter()
    usage_start = llm.usage.snapshot()
    init_obs, info = env.reset()

    messages = env.build_initial_messages(extra_guidance=extra_guidance, subtask_mode=False)
    init_len = len(messages)
    max_actor_tokens = 900 if env.env_domain == "appworld" else 280

    steps: List[StepRecord] = []
    step_idx = 0
    done = bool(info.get("done", False))
    won = bool(info.get("won", False))
    score = float(info.get("score", 0.0))

    while step_idx < env.max_steps and not done:
        # 仅超 18K token（保守估算）时调用同一个无提示事实保真压缩器（全臂对称）
        if estimate_messages_tokens(messages) > 18000 and len(messages) > init_len + 16:
            head = messages[:init_len]
            tail = messages[-16:]
            summary_txt = format_steps_with_budget(steps[:-8], llm=llm, max_tokens_budget=4000, keep_recent_verbatim=2)
            messages = head + [{"role": "user", "content": f"[SUMMARY OF EARLIER STEPS]\n{summary_txt}"}] + tail

        raw_resp, _ = llm.chat(messages, max_tokens=max_actor_tokens, temperature=temperature, seed=seed + step_idx)
        action, _ = env.parse_actor_output(raw_resp, subtask_mode=False)

        fmt_retry = 0
        while action is None and fmt_retry < 2:
            fmt_retry += 1
            fix_msgs = messages + [
                {"role": "assistant", "content": raw_resp[:400] if raw_resp else "(empty)"},
                {"role": "user", "content": env.format_retry_prompt(fmt_retry)},
            ]
            raw_resp, _ = llm.chat(fix_msgs, max_tokens=max_actor_tokens, temperature=0.0, seed=seed + step_idx + 100 * fmt_retry)
            action, _ = env.parse_actor_output(raw_resp, subtask_mode=False)

        if action is None:
            break

        obs, info = env.step(action)
        step_idx += 1
        done = bool(info.get("done", False))
        won = bool(info.get("won", False))
        score = float(info.get("score", 0.0))
        steps.append(
            StepRecord(
                step_idx=step_idx,
                subtask_idx=0,
                raw_response=raw_resp,
                action=action,
                observation=obs,
                done=done,
                score=score,
            )
        )
        messages.append({"role": "assistant", "content": raw_resp})
        messages.append({"role": "user", "content": env.format_observation_turn(obs)})

    diff = llm.usage.diff_since(usage_start)
    return EpisodeTrace(
        task_id=env.task_id,
        env_domain=env.env_domain,
        task_instruction=env.task_instruction,
        initial_obs=init_obs,
        steps=steps,
        won=won,
        score=score,
        total_steps=step_idx,
        llm_calls=diff["calls"],
        prompt_tokens=diff["prompt_tokens"],
        completion_tokens=diff["completion_tokens"],
        wall_sec=time.perf_counter() - t0,
    )


def run_baseline_on_task(
    method: str,
    env_factory: Callable[[], BaseEnvAdapter],
    llm: LLMClient,
    max_attempts: int = 4,
    seed: int = 42,
    shared_attempt1: Optional[EpisodeTrace] = None,
) -> Dict[str, Any]:
    """运行指定基线方法并返回完整结果与探索效率指标（首次成功所需执行轮次 attempts_to_solve）。"""
    assert method in ("raw_9b", "pass_at_n", "reflexion", "error_pattern")
    eff_max = 1 if method == "raw_9b" else int(max_attempts)

    traces: List[EpisodeTrace] = []
    memories: List[str] = []
    usage_start = llm.usage.snapshot()
    t0 = time.perf_counter()

    won = False
    attempts_to_solve: Optional[int] = None
    best_score = 0.0

    for att in range(1, eff_max + 1):
        # Attempt 1 在全部方法间 100% 确定性（T=0, 无指导），允许公平复用同 seed 的 attempt1 省算力且零方差偏差
        if att == 1 and shared_attempt1 is not None:
            tr = shared_attempt1
        else:
            guidance = ""
            temp = 0.0
            if method == "pass_at_n" and att > 1:
                temp = 0.6
            elif method == "reflexion" and memories:
                guidance = "=== REFLECTIONS FROM PREVIOUS FAILED ATTEMPTS ===\n" + "\n\n".join(memories[-3:])
                temp = 0.15
            elif method == "error_pattern" and memories:
                guidance = "=== DISTILLED FAILURE CAUTIONS (AVOID THESE ERROR PATTERNS) ===\n" + "\n\n".join(memories[-4:])
                temp = 0.15

            env = env_factory()
            try:
                tr = run_single_native_episode(
                    env=env,
                    llm=llm,
                    extra_guidance=guidance,
                    temperature=temp,
                    seed=seed + 37 * (att - 1),
                )
            finally:
                env.close()

        traces.append(tr)
        best_score = max(best_score, float(tr.score))
        if tr.won:
            won = True
            attempts_to_solve = att
            break

        if att >= eff_max:
            break

        # 失败后按各基线论文机理生成经验/反思
        if method == "reflexion":
            trace_txt = format_steps_with_budget(tr.steps, llm=llm, max_tokens_budget=10000, keep_recent_verbatim=10)
            refl, _ = llm.chat(
                [
                    {"role": "system", "content": BASELINE_REFLEXION_SYSTEM},
                    {
                        "role": "user",
                        "content": (
                            f"TASK: {tr.task_instruction}\n\n"
                            f"FAILED ATTEMPT #{att} (steps={tr.total_steps}, score={tr.score}):\n{trace_txt}\n\n"
                            "Write a concise reflection and concrete plan for the next attempt."
                        ),
                    },
                ],
                max_tokens=400,
                temperature=0.0,
                seed=seed + att,
            )
            memories.append(f"[Attempt {att} Reflection]\n{refl.strip()}")

        elif method == "error_pattern":
            trace_txt = format_steps_with_budget(tr.steps, llm=llm, max_tokens_budget=10000, keep_recent_verbatim=10)
            ep = llm.chat_json(
                BASELINE_ERROR_PATTERN_SYSTEM,
                (
                    f"TASK: {tr.task_instruction}\n\n"
                    f"FAILED ATTEMPT #{att} (steps={tr.total_steps}, score={tr.score}):\n{trace_txt}\n\n"
                    "Distill the structured failure pattern and caution lesson. Output ONLY JSON."
                ),
                required_keys=["caution", "cause"],
                max_tokens=500,
                temperature=0.0,
                seed=seed + att,
            )
            caution = str(ep.get("caution") or "").strip()
            cause = str(ep.get("cause") or "").strip()
            f_step = str(ep.get("failure_step") or "execution").strip()
            miss_pre = ep.get("missing_preconditions") or []
            lesson_txt = (
                f"## Caution (from Attempt {att}, stage={f_step})\n{caution}\n"
                f"Missing Preconditions: {', '.join(str(x) for x in miss_pre[:3])}\n"
                f"## Cause\n{cause}"
            )
            memories.append(lesson_txt)

    diff = llm.usage.diff_since(usage_start)
    return {
        "method": method,
        "task_id": traces[0].task_id if traces else "",
        "won": won,
        "attempts_used": len(traces),
        "attempts_to_solve": attempts_to_solve,
        "best_score": best_score,
        "total_env_steps": sum(t.total_steps for t in traces),
        "llm_calls": diff["calls"] + (shared_attempt1.llm_calls if shared_attempt1 is not None else 0),
        "total_tokens": diff["total_tokens"] + (
            (shared_attempt1.prompt_tokens + shared_attempt1.completion_tokens) if shared_attempt1 is not None else 0
        ),
        "wall_sec": round(time.perf_counter() - t0, 2),
        "memories": memories,
        "attempt_summaries": [
            {"attempt": i + 1, "won": t.won, "score": t.score, "steps": t.total_steps}
            for i, t in enumerate(traces)
        ],
    }
