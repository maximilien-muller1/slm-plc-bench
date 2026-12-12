"""Compare les réponses d'un modèle en zero-shot et en few-shot, tâche par tâche (analyse d'erreurs).

Exemple : python -m scripts.compare_prompts results/*.jsonl --model qwen-7b --show 03_parts_counter
"""

import argparse

from scripts.cascade import load_records               # configuration -> {(tâche, répétition): ligne}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--model", default="qwen-7b")
    parser.add_argument("--show", nargs="*", default=[])   # tâches dont on affiche le code des deux variantes
    args = parser.parse_args()
    runs = load_records(args.files)
    zero, few = runs.get(f"{args.model} single", {}), runs.get(f"{args.model} single-fewshot", {})

    print(f"## {args.model}: zero-shot vs few-shot (repeat 0)\n")
    print("| Task | Zero-shot | Few-shot | Few-shot failure |")
    print("|---|---|---|---|")
    for task, repeat in sorted(k for k in zero if k[1] == 0):
        z, f = zero[(task, repeat)], few.get((task, repeat))
        if f is None:
            continue
        mark = lambda r: "PASS" if r["passed"] else r.get("stage", "fail")
        print(f"| {task} | {mark(z)} | {mark(f)} | {'' if f['passed'] else f.get('message', '')[:120]} |")

    for task in args.show:                             # le code complet, pour lire ce qui a changé
        for name, variant in (("zero-shot", zero), ("few-shot", few)):
            record = variant.get((task, 0))
            if record:
                print(f"\n### {task}, {name} ({'PASS' if record['passed'] else record.get('stage', 'fail')})\n")
                print(record.get("answer", ""))


if __name__ == "__main__":
    main()
