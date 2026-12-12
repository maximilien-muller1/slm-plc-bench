"""Measure the time to first token (TTFT) for a short and a long prompt.

The prefill (reading the prompt) is compute-bound, so a long prompt delays the first token.
Each prompt is made unique so that Ollama's prefix cache cannot skip the prefill; the last
measurement sends the same long prompt twice on purpose, to show the cache at work.

Run: python -m scripts.measure_ttft
"""

import time
import uuid

from slm_plc_bench.llm import client, complete

MODEL = "qwen2.5-coder:7b"
SHORT = "Write a Structured Text FUNCTION_BLOCK that counts parts."
LONG = "Context: the conveyor moves parts to a sensor. " * 300 + SHORT


def unique(prompt: str) -> str:
    """Prefix the prompt with a random id, so it shares no prefix with any cached prompt."""
    return f"Request {uuid.uuid4()}.\n" + prompt


def ttft(prompt: str) -> float:
    """Seconds until the first generated token arrives (streaming)."""
    start = time.perf_counter()
    stream = client.chat.completions.create(
        model=MODEL, messages=[{"role": "user", "content": prompt}],
        temperature=0, stream=True)
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            elapsed = time.perf_counter() - start
            stream.close()                             # stop the generation: only the first token matters
            return elapsed
    return float("nan")


if __name__ == "__main__":
    ttft(unique(SHORT))                                # warm-up
    tokens = complete(MODEL, [{"role": "user", "content": unique(LONG)}]).prompt_tokens
    print(f"long prompt: {tokens} tokens")
    for _ in range(3):
        print(f"short {ttft(unique(SHORT)):.2f} s, long {ttft(unique(LONG)):.2f} s")
    first = ttft(LONG)
    second = ttft(LONG)
    print(f"same long prompt twice: {first:.2f} s then {second:.2f} s")   # much faster the second time: prefix cache
