"""Per task, compare the prompts of one model and measure how much the retrieved example is copied.

Every saved answer is judged again by the current verifier, so that old and new runs share the same judge.

Example: python -m scripts.rag_analysis results/*.jsonl --model qwen-14b
"""

import argparse
import difflib
import statistics

from scripts.cascade import load_records
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import extract_code

PROMPTS = {"zero-shot": "single", "few-shot": "single-fewshot", "random": "single-random", "rag": "single-rag"}


def copy_ratio(answer: str, example_code: str) -> float:
    """Share of the answer's tokens that follow the example's code: 1.0 = copied, 0.0 = nothing in common."""
    code = extract_code(answer) or ""
    return difflib.SequenceMatcher(None, code.split(), example_code.split(), autojunk=False).ratio()


def median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def fmt(value: float | None, pattern: str) -> str:
    return "-" if value is None else format(value, pattern)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--model", default="qwen-14b")
    args = parser.parse_args()

    tasks = {t.id: t for t in load_tasks("tasks")}
    runs = load_records(args.files, tasks)             # configuration -> {(task, repeat): re-judged record}
    runs = {prompt: runs.get(f"{args.model} {suffix}", {}) for prompt, suffix in PROMPTS.items()}

    print(f"## {args.model}: solved repeats per task\n")
    print("| Task | Example retrieved | zero-shot | few-shot | random | rag | Copy of the example (rag) |")
    print("|---|---|---|---|---|---|---|")
    copied = {True: [], False: []}                     # copy ratio of rag answers, by outcome
    for task_id in sorted(tasks):
        cells = []
        for prompt in PROMPTS:
            records = [r for (t, _), r in runs[prompt].items() if t == task_id]
            cells.append(f"{sum(r['passed'] for r in records)}/{len(records)}" if records else "-")
        rag = [r for (t, _), r in runs["rag"].items() if t == task_id]
        example = rag[0]["examples"][0] if rag and rag[0].get("examples") else "-"
        ratios = []
        for record in rag:
            if record.get("examples"):
                ratio = copy_ratio(record["answer"], tasks[record["examples"][0]].reference)
                ratios.append(ratio)
                copied[record["passed"]].append(ratio)
        print(f"| {task_id} | {example} | " + " | ".join(cells) + f" | {fmt(median(ratios), '.2f')} |")

    print("\n| Prompt | Solved | Median prompt tokens | Median latency (s) |")
    print("|---|---|---|---|")
    for prompt, records in runs.items():
        records = list(records.values())
        if records:
            print(f"| {prompt} | {sum(r['passed'] for r in records)}/{len(records)} "
                  f"| {statistics.median(r['prompt_tokens'] for r in records):.0f} "
                  f"| {statistics.median(r['latency_s'] for r in records):.1f} |")
    print(f"\nMedian copy of the example: {fmt(median(copied[True]), '.2f')} in solved rag answers, "
          f"{fmt(median(copied[False]), '.2f')} in failed ones.")


if __name__ == "__main__":
    main()
