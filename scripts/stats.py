"""Confidence intervals and paired comparisons on recorded results (no model is called).

Examples:
  python -m scripts.stats results/*.jsonl
  python -m scripts.stats results/*.jsonl --compare "qwen-7b single" "qwen-7b bestof5"
"""

import argparse
import json

from slm_plc_bench.metrics import mcnemar_exact, wilson_interval
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import rejudge


def label(record: dict) -> str:
    """Name of a configuration: model and strategy, e.g. "qwen-7b bestof5"."""
    strategy = record.get("strategy", "single")        # the first runs do not have this field
    if strategy == "repair":
        strategy = f"repair-{record['feedback']}"
        if record.get("retry_temperature") is not None:
            strategy += f"-rt{record['retry_temperature']}"
    elif strategy == "best_of_n":
        strategy = f"bestof{record['n']}"
    suffix = {"few-shot": "fewshot", "rag": "rag", "random": "random"}.get(record.get("prompt"))
    if suffix and not strategy.endswith(suffix):
        strategy += f"-{suffix}"
    return f"{record['model']} {strategy}"


def load(files: list[str], tasks: dict | None = None) -> dict:
    """configuration -> {(task, repeat): passed}.

    Files are read in name order, which is chronological: when a configuration was run again,
    the most recent run replaces the older one. With `tasks` (id -> Task), every saved answer is
    judged again by the current verifier, so that all configurations share the same judge.
    """
    runs = {}
    for path in sorted(files):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                if tasks and record["task"] in tasks:
                    record = rejudge(record, tasks[record["task"]])
                key = (record["task"], record["repeat"])   # identifies a run, to pair two configurations
                runs.setdefault(label(record), {})[key] = bool(record["passed"])
    return runs


def by_task(outcomes: dict, keys) -> dict:
    """task -> solved by the majority of its repeats, so that repeats no longer count as independent runs."""
    votes = {}
    for task, repeat in keys:
        votes.setdefault(task, []).append(outcomes[(task, repeat)])
    return {task: sum(v) > len(v) / 2 for task, v in votes.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--compare", nargs=2, metavar=("A", "B"))
    parser.add_argument("--rejudge", action="store_true", help="judge every saved answer again with the current verifier")
    args = parser.parse_args()
    runs = load(args.files, {t.id: t for t in load_tasks("tasks")} if args.rejudge else None)

    print("| Configuration | Successes | Success | 95 % CI (Wilson) |")
    print("|---|---|---|---|")
    for name in sorted(runs, key=lambda k: -sum(runs[k].values()) / len(runs[k])):
        outcomes = runs[name].values()
        s, n = sum(outcomes), len(outcomes)
        low, high = wilson_interval(s, n)
        print(f"| {name} | {s}/{n} | {s / n:.0%} | [{low:.0%}, {high:.0%}] |")

    if args.compare:
        a, b = args.compare
        common = runs[a].keys() & runs[b].keys()       # only runs present for both configurations
        a_only = sum(runs[a][k] and not runs[b][k] for k in common)
        b_only = sum(runs[b][k] and not runs[a][k] for k in common)
        p = mcnemar_exact(a_only, b_only)
        print(f"\n{a} vs {b} on {len(common)} paired runs: "
              f"{a_only} won only by A, {b_only} won only by B, McNemar exact p = {p:.3f}")
        # Repeats of a task at temperature 0 are nearly identical, so they are not independent runs.
        # More cautious analysis: a task counts as solved when most of its repeats are, then McNemar on tasks.
        ta, tb = by_task(runs[a], common), by_task(runs[b], common)
        a_t = sum(ta[t] and not tb[t] for t in ta)
        b_t = sum(tb[t] and not ta[t] for t in ta)
        print(f"  by task (majority of repeats), {len(ta)} tasks: {a_t} won only by A, {b_t} won only by B, "
              f"McNemar exact p = {mcnemar_exact(a_t, b_t):.3f}  <- use this one")
        print("p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).")


if __name__ == "__main__":
    main()
