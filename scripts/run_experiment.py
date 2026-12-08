"""Lance l'expérience et enregistre chaque essai dans results/.

Exemples :
  python -m scripts.run_experiment --models qwen-1.5b qwen-7b claude-sonnet --repeats 3
  python -m scripts.run_experiment --strategy repair --feedback full --models qwen-7b --repeats 3
"""

import argparse                                        # lire les options de la ligne de commande
import json                                            # écrire les résultats
import time                                            # horodater le fichier
from pathlib import Path                               # chemins

from slm_plc_bench.experiment import (format_repair_table, format_table, run_one, run_repair,
                                     summarize, summarize_repair)
from slm_plc_bench.models import MODELS                # les modèles disponibles
from slm_plc_bench.tasks import load_tasks             # les 5 tâches


def main() -> None:
    parser = argparse.ArgumentParser()                 # options : --models et --repeats
    parser.add_argument("--models", nargs="+", default=["qwen-1.5b", "qwen-7b"], choices=list(MODELS))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--strategy", choices=["single", "repair"], default="single")   # un essai, ou boucle de correction
    parser.add_argument("--feedback", choices=["full", "compiler"], default="full")     # retour complet ou compilateur seul
    parser.add_argument("--max-attempts", type=int, default=3)                          # budget d'essais de la boucle
    args = parser.parse_args()

    tasks = load_tasks("tasks")                        # on lance depuis la racine du projet
    tag = "single" if args.strategy == "single" else f"repair-{args.feedback}"   # la stratégie apparaît dans le nom du fichier
    out = Path("results") / f"{time.strftime('%Y%m%d-%H%M%S')}-{tag}.jsonl"   # un fichier par expérience, horodaté
    records = []
    with out.open("w", encoding="utf-8") as handle:    # JSONL : une ligne JSON par essai
        for name in args.models:
            cfg = MODELS[name]
            for repeat in range(args.repeats):
                for task in tasks:
                    if args.strategy == "single":
                        record = run_one(cfg, task, repeat)   # un seul essai (étape 4)
                    else:
                        record = run_repair(cfg, task, repeat, args.max_attempts, args.feedback)   # boucle (étape 6)
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")   # écrit tout de suite : rien n'est perdu si ça plante
                    handle.flush()
                    status = "PASS" if record["passed"] else f"fail ({record['stage']})"
                    if args.strategy == "repair":      # on affiche aussi le nombre d'essais utilisés
                        status += f" after {record['attempts_used']} attempt(s), stop={record['stop_reason']}"
                    print(f"[{name}] {task.id} #{repeat}: {status}, {record['latency_s']:.1f} s, ${record['cost_usd']:.4f}")
    print(f"\nResults: {out}\n")
    if args.strategy == "single":
        print(format_table(summarize(records)))
    else:
        print(format_repair_table(summarize_repair(records, args.max_attempts)))


if __name__ == "__main__":
    main()
