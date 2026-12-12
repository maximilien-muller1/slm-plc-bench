"""Re-judge recorded answers without calling the models again.

Three columns per model:
- Original:  the verdict recorded during the run;
- Re-judged: the same answers judged by the CURRENT verifier (useful after fixing a false negative of the judge);
- Lenient:   judged again after two FORMAT fixes, to separate format errors from logic errors:
    1. add a forgotten END_FUNCTION_BLOCK (a CODESYS convention);
    2. rename a variable spelled like a type or keyword in another case
       (`tOn : TON;` is invalid because Structured Text is case-insensitive).

Example: python -m scripts.rescore results/*.jsonl
"""

import argparse
import json
import re
from collections import defaultdict

from slm_plc_bench.st.lexer import KEYWORDS            # keywords and type names known to the simulator
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import extract_code, verify

MISSING_END = "missing END_FUNCTION_BLOCK"             # parser message for a forgotten end of block
RESERVED = "is a reserved word or type name"           # parser message for `tOn : TON`
DECLARATION = re.compile(r"^\s*([A-Za-z_]\w*)\s*:", re.MULTILINE)   # "name :" at the start of a line


def fix_format(code: str, message: str) -> str | None:
    """The code with its format error fixed, or None if there is nothing to fix."""
    if MISSING_END in message:
        return code + "\nEND_FUNCTION_BLOCK"
    if RESERVED in message:
        fixed = code
        for name in set(DECLARATION.findall(code)):
            if name.upper() in KEYWORDS and name != name.upper():   # e.g. tOn, but not TON in upper case
                fixed = re.sub(rf"\b{name}\b", f"{name}_v", fixed)  # case-sensitive: the type TON is left alone
        return fixed if fixed != code else None
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    tasks = {t.id: t for t in load_tasks("tasks")}
    stats = defaultdict(lambda: {"n": 0, "original": 0, "rejudged": 0, "lenient": 0, "fixed": 0})
    changed = []                                       # answers whose verdict changes with the current verifier
    for path in args.files:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                if record["task"] not in tasks or "answer" not in record:
                    continue                           # early records without a saved answer
                task = tasks[record["task"]]
                now = verify(record["answer"], task)
                lenient = now.passed
                code = extract_code(record["answer"])
                if not now.passed and code is not None:
                    fixed = fix_format(code, now.message)
                    if fixed is not None:
                        lenient = verify(f"```st\n{fixed}\n```", task).passed
                        stats[record["model"]]["fixed"] += 1
                s = stats[record["model"]]
                s["n"] += 1
                s["original"] += record["passed"]
                s["rejudged"] += now.passed
                s["lenient"] += lenient
                if now.passed != record["passed"]:
                    changed.append(f"{record['model']} {record['task']} #{record['repeat']}: "
                                   f"{record['stage']} -> {'PASS' if now.passed else now.stage}")
    print("| Model | n | Original | Re-judged (current verifier) | Lenient (format fixed) | Format fixes |")
    print("|---|---|---|---|---|---|")
    for model, s in sorted(stats.items()):
        n = s["n"]
        print(f"| {model} | {n} | {s['original'] / n:.0%} | {s['rejudged'] / n:.0%} | {s['lenient'] / n:.0%} | {s['fixed']} |")
    if changed:
        print("\nVerdicts changed by the current verifier:")
        print("\n".join(f"- {c}" for c in changed))


if __name__ == "__main__":
    main()
