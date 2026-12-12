"""Measure the generation speed (tokens per second) of local models.

Run: python -m scripts.measure_speed
"""

import statistics
import time

from slm_plc_bench.llm import complete, throughput

MODELS = ["qwen2.5-coder:1.5b"]                        # Ollama names of the models to measure
PROMPTS = [                                            # five different PLC coding requests
    "Write a Structured Text FUNCTION_BLOCK that starts a motor with a start button and stops it with a stop button.",
    "Write a Structured Text FUNCTION_BLOCK that turns a lamp on for 5 seconds after a button press, using a TON timer.",
    "Write a Structured Text FUNCTION_BLOCK that counts parts passing in front of a sensor.",
    "Write a Structured Text FUNCTION_BLOCK that fills a tank between a low and a high level sensor.",
    "Write a Structured Text FUNCTION_BLOCK that makes a warning lamp blink every 500 ms.",
]
REPEATS = 3


def measure(model: str) -> list[float]:
    """Tokens per second for each prompt and repeat."""
    complete(model, [{"role": "user", "content": "Say hello"}])   # warm-up: loads the model, not measured
    speeds = []
    for prompt in PROMPTS:
        for _ in range(REPEATS):
            result = complete(model, [{"role": "user", "content": prompt}])
            speeds.append(throughput(result.completion_tokens, result.latency_s))
            print(result.completion_tokens, round(result.latency_s, 2))
            time.sleep(10)                             # let the GPU cool down: thermal throttling lowers the speed
    return speeds


if __name__ == "__main__":
    for model in MODELS:
        speeds = measure(model)
        print(f"{model}: median {statistics.median(speeds):.1f} tokens/s "
              f"(min {min(speeds):.1f}, max {max(speeds):.1f})")
