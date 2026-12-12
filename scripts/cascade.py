"""Simule des cascades local → cloud à partir des résultats existants (aucun appel de modèle).

Exemple :
  python -m scripts.cascade results/*.jsonl
  python -m scripts.cascade results/*.jsonl --local "qwen-32b single" --cloud "claude-sonnet single"
"""

import argparse                                        # options
import json                                            # lire le JSONL

from slm_plc_bench.cascade import TRIGGERS, run_cascade, summarize_cascade
from scripts.stats import label                        # même nom de configuration qu'à l'étape 5


def load_records(files: list[str]) -> dict:
    """configuration -> {(tâche, répétition): ligne complète}. Le run le plus récent remplace l'ancien."""
    runs = {}
    for path in sorted(files):                         # nom horodaté : tri = ordre chronologique
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                runs.setdefault(label(record), {})[(record["task"], record["repeat"])] = record
    return runs


def row(name: str, trigger: str, s: dict) -> str:
    """Une ligne du tableau Markdown."""
    cps = "n/a" if s["cost_per_success_usd"] == float("inf") else f"{s['cost_per_success_usd']:.5f}"
    low, high = s["ci"]
    return (f"| {name} | {trigger} | {s['success']:.0%} [{low:.0%}, {high:.0%}] | {s['escalation_rate']:.0%} | "
            f"{s['silent_failures']} | {s['cost_usd']:.4f} | {cps} | {s['latency_median_s']:.1f} |")


def alone(runs: dict) -> dict:
    """Un modèle seul, présenté comme une cascade sans escalade (pour comparer sur la même ligne)."""
    outcomes = [{"passed": r["passed"], "cost_usd": r["cost_usd"], "latency_s": r["latency_s"],
                 "escalated": False, "silent_failure": False} for r in runs.values()]
    return summarize_cascade(outcomes)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--local", nargs="+", default=["qwen-7b single", "qwen-14b single", "qwen-32b single", "qwen-32b single-fewshot"])
    parser.add_argument("--cloud", default="claude-haiku single")
    args = parser.parse_args()
    runs = load_records(args.files)

    print("| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Total cost ($) | Cost / success ($) | Median latency (s) |")
    print("|---|---|---|---|---|---|---|---|")
    print(row(f"{args.cloud} alone", "-", alone(runs[args.cloud])))   # référence : tout au cloud
    for local in args.local:
        if local not in runs:                          # configuration pas encore lancée : on la saute
            continue
        print(row(f"{local} alone", "-", alone(runs[local])))      # référence : tout en local
        for trigger in TRIGGERS:                       # les deux déclencheurs
            print(row(f"{local} → {args.cloud}", trigger, run_cascade(runs[local], runs[args.cloud], trigger)))
    print("\nSent to cloud = share of runs escalated. Silent failures = wrong local answers accepted by the trigger.")


if __name__ == "__main__":
    main()
