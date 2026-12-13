"""Experiments: each model x each task x N repeats, judged by the verifier.

Three strategies are available:
- `run_one`: a single answer per task;
- `run_repair`: a repair loop that sends the verifier's error back to the model;
- `run_best_of_n`: verifier-guided sampling, keeping the first of n independent answers that passes.
"""

import statistics
from collections import defaultdict

from slm_plc_bench.llm import ModelConfig, call_model
from slm_plc_bench.prompts import task_messages
from slm_plc_bench.tasks import Task
from slm_plc_bench.verify import extract_code, verify


def run_one(cfg: ModelConfig, task: Task, repeat: int, temperature: float = 0.0, prompt: str = "zero-shot",
            examples: list[Task] = ()) -> dict:
    """One run: call the model, judge the answer and return one result record."""
    completion = call_model(cfg, task_messages(task, prompt, examples), temperature)
    verdict = verify(completion.text, task)
    return {
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "prompt": prompt, "examples": [example.id for example in examples],
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": completion.prompt_tokens, "completion_tokens": completion.completion_tokens,
        "latency_s": round(completion.latency_s, 3), "cost_usd": completion.cost_usd,
        "finish_reason": completion.finish_reason,     # "length": cut by max_tokens, a protocol failure
        "answer": completion.text,                     # raw answer, kept for error analysis
    }


def summarize(records: list[dict]) -> list[dict]:
    """One summary row per model."""
    by_model = defaultdict(list)
    for record in records:
        by_model[record["model"]].append(record)
    rows = []
    for model, items in by_model.items():
        n = len(items)
        successes = sum(r["passed"] for r in items)
        cost = sum(r["cost_usd"] for r in items)
        rows.append({
            "model": model, "n": n,
            "validity": sum(r["valid"] for r in items) / n,
            "success": successes / n,
            "latency_median_s": statistics.median(r["latency_s"] for r in items),
            "cost_usd": cost,
            "truncated": sum(r.get("finish_reason") == "length" for r in items),
            # Failed runs are paid too, so the total cost is divided by successes, not by runs.
            "cost_per_success_usd": cost / successes if successes else float("inf"),
        })
    return rows


def format_table(rows: list[dict]) -> str:
    """Markdown table, readable in a terminal and ready for the README."""
    lines = ["| Model | n | Valid | Success | Median latency (s) | Total cost ($) | Cost / success ($) | Truncated |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cps = "n/a" if r["cost_per_success_usd"] == float("inf") else f"{r['cost_per_success_usd']:.4f}"
        lines.append(f"| {r['model']} | {r['n']} | {r['validity']:.0%} | {r['success']:.0%} | "
                     f"{r['latency_median_s']:.1f} | {r['cost_usd']:.4f} | {cps} | {r['truncated']} |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Repair loop: the verifier's error is sent back to the model
# ---------------------------------------------------------------------------

def feedback_message(verdict, mode: str) -> str:
    """Message sent back to the model after a failure.

    mode = "full": a valid but wrong answer is told which scenario failed and how;
    mode = "compiler": it is only told that hidden behaviour tests fail.
    """
    if verdict.stage != "simulation":                  # invalid code: the compiler error is always given
        return (f"Your code is rejected at stage '{verdict.stage}': {verdict.message}\n"
                "Fix it and answer again with the complete FUNCTION_BLOCK.")
    if mode == "full":
        return (f"Your code compiles but is functionally wrong. {verdict.message}\n"
                "Fix the logic and answer again with the complete FUNCTION_BLOCK.")
    return ("Your code compiles but is functionally wrong (it fails hidden behaviour tests). "
            "Re-read the specification carefully, fix the logic and answer again "
            "with the complete FUNCTION_BLOCK.")


def _normalized(code: str | None) -> str:
    """Code without whitespace or case, used to detect a model that returns the same code again."""
    return "".join((code or "").split()).upper()


def run_repair(cfg: ModelConfig, task: Task, repeat: int, max_attempts: int = 3,
               feedback: str = "full", temperature: float = 0.0, call=call_model,
               retry_temperature: float | None = None) -> dict:
    """Up to max_attempts answers in the same conversation; stops at the first success.

    The loop also stops early when the model returns code it has already proposed.
    retry_temperature: temperature of attempts 2, 3, ... (None keeps the first one); at 0 a small
    model tends to repeat itself, and some randomness may help it out.
    `call` can be replaced by a fake model in tests.
    """
    messages = task_messages(task)
    seen = set()
    attempts = []
    tokens_in = tokens_out = 0
    latency = cost = 0.0
    stop = "budget"
    for attempt in range(1, max_attempts + 1):
        temp = temperature if attempt == 1 or retry_temperature is None else retry_temperature
        completion = call(cfg, messages, temp)
        verdict = verify(completion.text, task)
        tokens_in += completion.prompt_tokens          # every attempt is paid for
        tokens_out += completion.completion_tokens
        latency += completion.latency_s
        cost += completion.cost_usd
        attempts.append({"stage": verdict.stage, "passed": verdict.passed,
                         "message": verdict.message, "temperature": temp,
                         "finish_reason": completion.finish_reason, "answer": completion.text})
        if verdict.passed:
            stop = "passed"
            break
        key = _normalized(extract_code(completion.text))
        if key and key in seen:                        # same code as before: the model is going round in circles
            stop = "repeated"
            break
        seen.add(key)
        messages = messages + [
            {"role": "assistant", "content": completion.text},
            {"role": "user", "content": feedback_message(verdict, feedback)},
        ]
    return {
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "strategy": "repair", "feedback": feedback, "max_attempts": max_attempts,
        "retry_temperature": retry_temperature,
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,   # verdict of the last attempt
        "success_at": attempt if verdict.passed else None,
        "attempts_used": len(attempts), "stop_reason": stop, "attempts": attempts,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": tokens_in, "completion_tokens": tokens_out,
        "latency_s": round(latency, 3), "cost_usd": cost,   # totals over all attempts
        "finish_reason": completion.finish_reason,
        "answer": completion.text,
    }


def run_best_of_n(cfg: ModelConfig, task: Task, repeat: int, n: int = 5,
                  temperature: float = 0.8, call=call_model) -> dict:
    """Verifier-guided sampling: up to n independent answers, keep the first one that passes.

    Unlike the repair loop there is no conversation and no feedback: randomness (temperature > 0)
    produces different answers, and the verifier picks a correct one.
    """
    messages = task_messages(task)
    attempts = []
    tokens_in = tokens_out = 0
    latency = cost = 0.0
    for attempt in range(1, n + 1):
        completion = call(cfg, messages, temperature)
        verdict = verify(completion.text, task)
        tokens_in += completion.prompt_tokens
        tokens_out += completion.completion_tokens
        latency += completion.latency_s
        cost += completion.cost_usd
        attempts.append({"stage": verdict.stage, "passed": verdict.passed, "message": verdict.message,
                         "finish_reason": completion.finish_reason, "answer": completion.text})
        if verdict.passed:                             # one correct sample is enough: stop paying
            break
    return {
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "strategy": "best_of_n", "n": n, "temperature": temperature,
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
        "success_at": attempt if verdict.passed else None,
        "attempts_used": len(attempts), "stop_reason": "passed" if verdict.passed else "budget",
        "attempts": attempts,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": tokens_in, "completion_tokens": tokens_out,
        "latency_s": round(latency, 3), "cost_usd": cost,
        "finish_reason": completion.finish_reason,
        "answer": completion.text,
    }


def summarize_repair(records: list[dict], max_attempts: int = 3) -> list[dict]:
    """One row per model: cumulative success after 1, 2, ..., max_attempts attempts."""
    by_model = defaultdict(list)
    for record in records:
        by_model[record["model"]].append(record)
    rows = []
    for model, items in by_model.items():
        n = len(items)
        successes = [r for r in items if r["passed"]]
        cost = sum(r["cost_usd"] for r in items)
        rows.append({
            "model": model, "n": n,
            "success_at": [sum(1 for r in successes if r["success_at"] <= k) / n
                           for k in range(1, max_attempts + 1)],
            "mean_attempts": sum(r["attempts_used"] for r in items) / n,
            "latency_median_s": statistics.median(r["latency_s"] for r in items),
            "cost_usd": cost,
            "cost_per_success_usd": cost / len(successes) if successes else float("inf"),
        })
    return rows


def format_repair_table(rows: list[dict]) -> str:
    """Markdown table for the repair loop and best-of-N."""
    k = len(rows[0]["success_at"]) if rows else 0
    head = " | ".join(f"Success@{i}" for i in range(1, k + 1))
    lines = [f"| Model | n | {head} | Mean attempts | Median total latency (s) | Total cost ($) | Cost / success ($) |",
             "|---|---|" + "---|" * k + "---|---|---|---|"]
    for r in rows:
        cps = "n/a" if r["cost_per_success_usd"] == float("inf") else f"{r['cost_per_success_usd']:.4f}"
        rates = " | ".join(f"{s:.0%}" for s in r["success_at"])
        lines.append(f"| {r['model']} | {r['n']} | {rates} | {r['mean_attempts']:.2f} | "
                     f"{r['latency_median_s']:.1f} | {r['cost_usd']:.4f} | {cps} |")
    return "\n".join(lines)
