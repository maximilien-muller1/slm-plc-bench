"""Simulate local-to-cloud cascades from recorded results (no model is called).

Examples:
  python -m scripts.cascade results/*.jsonl
  python -m scripts.cascade results/*.jsonl --local "qwen-32b single" --cloud "claude-sonnet single"
"""

import argparse
import json

from slm_plc_bench.cascade import TRIGGERS, run_cascade, summarize_cascade
from scripts.stats import label
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import rejudge


def load_records(files: list[str], tasks: dict | None = None) -> dict:
    """configuration -> {(task, repeat): full record}. The most recent run of a configuration wins.

    With `tasks` (id -> Task), every saved answer is judged again by the current verifier."""
    runs = {}
    for path in sorted(files):                         # timestamped names: sorted = chronological
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                if tasks and record["task"] in tasks:
                    record = rejudge(record, tasks[record["task"]])
                runs.setdefault(label(record), {})[(record["task"], record["repeat"])] = record
    return runs


def row(name: str, trigger: str, s: dict) -> str:
    """One row of the Markdown table."""
    cps = "n/a" if s["cost_per_success_usd"] == float("inf") else f"{s['cost_per_success_usd']:.5f}"
    low, high = s["ci"]
    return (f"| {name} | {trigger} | {s['success']:.0%} [{low:.0%}, {high:.0%}] | {s['escalation_rate']:.0%} | "
            f"{s['silent_failures']} | {s['cost_usd']:.4f} | {cps} | {s['latency_median_s']:.1f} |")


def alone(runs: dict) -> dict:
    """A single model, presented as a cascade that never escalates, for comparison."""
    outcomes = [{"passed": r["passed"], "cost_usd": r["cost_usd"], "latency_s": r["latency_s"],
                 "escalated": False, "silent_failure": False} for r in runs.values()]
    return summarize_cascade(outcomes)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--local", nargs="+", default=["qwen-7b single", "qwen-14b single", "qwen-32b single",
                                                            "qwen-32b single-fewshot", "qwen-32b single-rag"])
    parser.add_argument("--cloud", default="claude-haiku single")
    parser.add_argument("--rejudge", action="store_true", help="judge every saved answer again with the current verifier")
    args = parser.parse_args()
    runs = load_records(args.files, {t.id: t for t in load_tasks("tasks")} if args.rejudge else None)

    print("| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Total cost ($) | Cost / success ($) | Median latency (s) |")
    print("|---|---|---|---|---|---|---|---|")
    print(row(f"{args.cloud} alone", "-", alone(runs[args.cloud])))   # baseline: everything to the cloud
    for local in args.local:
        if local not in runs:                          # configuration not run yet
            continue
        print(row(f"{local} alone", "-", alone(runs[local])))      # baseline: everything local
        for trigger in TRIGGERS:
            print(row(f"{local} → {args.cloud}", trigger, run_cascade(runs[local], runs[args.cloud], trigger)))
    print("\nSent to cloud = share of runs escalated. Silent failures = wrong local answers accepted by the trigger.")


if __name__ == "__main__":
    main()
