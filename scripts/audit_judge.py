"""Audit the judge: check every answer that passes the scenarios against the spec rules.

Example: python -m scripts.audit_judge results/*.jsonl
For each configuration, counts the accepted runs whose code breaks a rule of
slm_plc_bench/properties.py on random inputs, then shows, for each such answer, the scans
just before the first broken rule. A broken rule means the scenarios missed a case the
specification states: add a scenario for it, and a mutant that the new scenario rejects.
"""

import argparse
from collections import defaultdict

from scripts.cascade import load_records
from slm_plc_bench.properties import RULES, violations
from slm_plc_bench.st import compile_st
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import extract_code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+")
    parser.add_argument("--sequences", type=int, default=60, help="random input sequences per answer")
    args = parser.parse_args()

    tasks = {t.id: t for t in load_tasks("tasks")}
    runs = load_records(args.files, tasks)             # every answer judged by the current scenarios
    cache, broken_runs = {}, defaultdict(list)
    for name, records in sorted(runs.items()):
        for (task_id, repeat), record in sorted(records.items()):
            if not record["passed"] or task_id[:2] not in RULES or "answer" not in record:
                continue
            code = extract_code(record["answer"])
            key = (task_id, code)
            if key not in cache:                       # repeats at temperature 0 often give the same code
                cache[key] = violations(compile_st(code), tasks[task_id], n=args.sequences)
            if cache[key]:
                broken_runs[name].append((task_id, repeat, key))

    print("| Configuration | Accepted runs | Breaking a spec rule |\n|---|---|---|")
    for name, records in sorted(runs.items()):
        accepted = sum(r["passed"] for r in records.values())
        if accepted:
            print(f"| {name} | {accepted} | {len(broken_runs[name])} |")

    shown = set()
    for name, items in sorted(broken_runs.items()):
        for task_id, repeat, key in items:
            if key in shown:
                continue
            shown.add(key)
            owners = sorted(f"{n} #{r}" for n, its in broken_runs.items() for t, r, k in its if k == key)
            for rule, (sequence, t, tr) in sorted(cache[key].items(), key=lambda kv: kv[1][1])[:1]:
                print(f"\n{task_id}: {rule} (scan {t} of random sequence {sequence}); runs: {', '.join(owners)}")
                for j in range(max(0, t - 3), t + 1):
                    print(f"  scan {j}: inputs {tr[j][0]} -> outputs {tr[j][1]}")


if __name__ == "__main__":
    main()
