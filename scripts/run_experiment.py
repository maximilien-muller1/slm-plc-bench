"""Run an experiment and record every run in results/ (one JSON line per run).

Examples:
  python -m scripts.run_experiment --models qwen-1.5b qwen-7b claude-sonnet --repeats 3
  python -m scripts.run_experiment --strategy repair --feedback full --models qwen-7b --repeats 3
  python -m scripts.run_experiment --strategy repair --retry-temperature 0.7 --models qwen-7b
  python -m scripts.run_experiment --strategy best-of-n --n 5 --temperature 0.8 --models qwen-7b qwen-14b
  python -m scripts.run_experiment --prompt few-shot --models qwen-1.5b qwen-7b qwen-14b qwen-32b
  python -m scripts.run_experiment --prompt rag --models qwen-7b      # retrieved example (or --prompt random)
"""

import argparse
import json
import time
from pathlib import Path

from slm_plc_bench.experiment import (format_repair_table, format_table, run_best_of_n, run_one, run_repair,
                                     summarize, summarize_repair)
from slm_plc_bench.models import MODELS
from slm_plc_bench.rag import examples_for
from slm_plc_bench.tasks import load_tasks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["qwen-1.5b", "qwen-7b"], choices=list(MODELS))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--strategy", choices=["single", "repair", "best-of-n"], default="single")
    parser.add_argument("--feedback", choices=["full", "compiler"], default="full")     # repair loop feedback
    parser.add_argument("--prompt", choices=["zero-shot", "few-shot", "rag", "random"], default="zero-shot")
    parser.add_argument("--k", type=int, default=1)                                     # examples for rag / random
    parser.add_argument("--max-attempts", type=int, default=3)                          # repair loop budget
    parser.add_argument("--retry-temperature", type=float, default=None)                # repair loop, attempts 2+
    parser.add_argument("--n", type=int, default=5)                                     # best-of-n samples
    parser.add_argument("--temperature", type=float, default=0.8)                       # best-of-n temperature
    args = parser.parse_args()
    if args.prompt in ("rag", "random") and args.strategy != "single":
        parser.error("the rag and random prompts are only implemented for the single strategy")

    tasks = load_tasks("tasks")                        # run from the project root
    tag = {"single": "single", "repair": f"repair-{args.feedback}",
           "best-of-n": f"bestof{args.n}-t{args.temperature}"}[args.strategy]
    if args.prompt == "few-shot":
        tag += "-fewshot"
    elif args.prompt in ("rag", "random"):
        tag += f"-{args.prompt}"
    if args.strategy == "repair" and args.retry_temperature is not None:
        tag += f"-rt{args.retry_temperature}"
    out = Path("results") / f"{time.strftime('%Y%m%d-%H%M%S')}-{tag}.jsonl"   # one timestamped file per experiment
    records = []
    with out.open("w", encoding="utf-8") as handle:
        for name in args.models:
            cfg = MODELS[name]
            for repeat in range(args.repeats):
                for task in tasks:
                    if args.strategy == "single":
                        examples = examples_for(task, tasks, args.prompt, args.k)
                        record = run_one(cfg, task, repeat, prompt=args.prompt, examples=examples)
                    elif args.strategy == "repair":
                        record = run_repair(cfg, task, repeat, args.max_attempts, args.feedback,
                                            retry_temperature=args.retry_temperature)
                    else:
                        record = run_best_of_n(cfg, task, repeat, args.n, args.temperature)
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")
                    handle.flush()                     # written at once: nothing is lost if the run is interrupted
                    status = "PASS" if record["passed"] else f"fail ({record['stage']})"
                    if args.strategy != "single":
                        status += f" after {record['attempts_used']} attempt(s), stop={record['stop_reason']}"
                    if record.get("examples"):
                        status += f" (example: {', '.join(record['examples'])})"
                    print(f"[{name}] {task.id} #{repeat}: {status}, {record['latency_s']:.1f} s, ${record['cost_usd']:.4f}")
    print(f"\nResults: {out}\n")
    if args.strategy == "single":
        print(format_table(summarize(records)))
    else:
        budget = args.max_attempts if args.strategy == "repair" else args.n
        print(format_repair_table(summarize_repair(records, budget)))


if __name__ == "__main__":
    main()
