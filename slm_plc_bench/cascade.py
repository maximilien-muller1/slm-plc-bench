"""Simulated cascade: a local model answers first; if a trigger rejects its answer, the task goes to the cloud.

The cascade is simulated from recorded runs: for the same task and repeat, the cloud call would
receive exactly the same prompt as in the cloud-only experiment, so no model is called again.
"""

import statistics

from slm_plc_bench.metrics import wilson_interval

TRIGGERS = ("tests", "compiler")


def cascade_one(local: dict, cloud: dict, trigger: str) -> dict:
    """Combine the local and the cloud result of the same run.

    trigger = "tests": keep the local answer if it passes the scenarios (needs tests for every request);
    trigger = "compiler": keep it if it compiles (always available, but lets wrong code through).
    """
    accept = local["passed"] if trigger == "tests" else local["valid"]
    if accept:                                         # the cloud is never called
        return {
            "passed": local["passed"],                 # with "compiler", an accepted answer may be wrong
            "cost_usd": local["cost_usd"],
            "latency_s": local["latency_s"],
            "escalated": False,
            "silent_failure": not local["passed"],     # accepted but wrong: it reaches production unnoticed
        }
    return {                                           # escalation: the local call was already made and waited for
        "passed": cloud["passed"],
        "cost_usd": local["cost_usd"] + cloud["cost_usd"],
        "latency_s": local["latency_s"] + cloud["latency_s"],
        "escalated": True,
        "silent_failure": False,
    }


def summarize_cascade(outcomes: list[dict]) -> dict:
    """Summary of a cascade over all runs."""
    n = len(outcomes)
    successes = sum(o["passed"] for o in outcomes)
    cost = sum(o["cost_usd"] for o in outcomes)
    escalated = sum(o["escalated"] for o in outcomes)
    low, high = wilson_interval(successes, n)
    return {
        "n": n,
        "success": successes / n,
        "ci": (low, high),
        "escalation_rate": escalated / n,
        "cloud_calls_saved": 1 - escalated / n,        # compared with sending everything to the cloud
        "silent_failures": sum(o["silent_failure"] for o in outcomes),
        "cost_usd": cost,
        "cost_per_success_usd": cost / successes if successes else float("inf"),
        "latency_median_s": statistics.median(o["latency_s"] for o in outcomes),
    }


def run_cascade(local_runs: dict, cloud_runs: dict, trigger: str) -> dict:
    """local_runs, cloud_runs: (task, repeat) -> result record. Only runs present on both sides count."""
    keys = sorted(local_runs.keys() & cloud_runs.keys())
    return summarize_cascade([cascade_one(local_runs[k], cloud_runs[k], trigger) for k in keys])
