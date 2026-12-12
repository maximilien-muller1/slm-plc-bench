"""Lance l'expérience et enregistre chaque essai dans results/.

Exemples :
  python -m scripts.run_experiment --models qwen-1.5b qwen-7b claude-sonnet --repeats 3
  python -m scripts.run_experiment --strategy repair --feedback full --models qwen-7b --repeats 3
  python -m scripts.run_experiment --strategy repair --retry-temperature 0.7 --models qwen-7b
  python -m scripts.run_experiment --strategy best-of-n --n 5 --temperature 0.8 --models qwen-7b qwen-14b
  python -m scripts.run_experiment --prompt few-shot --models qwen-1.5b qwen-7b qwen-14b qwen-32b
"""

import argparse                                        # lire les options de la ligne de commande
import json                                            # écrire les résultats
import time                                            # horodater le fichier
from pathlib import Path                               # chemins

from slm_plc_bench.experiment import (format_repair_table, format_table, run_best_of_n, run_one, run_repair,
                                     summarize, summarize_repair)
from slm_plc_bench.models import MODELS                # les modèles disponibles
from slm_plc_bench.tasks import load_tasks             # les 5 tâches


def main() -> None:
    parser = argparse.ArgumentParser()                 # options : --models et --repeats
    parser.add_argument("--models", nargs="+", default=["qwen-1.5b", "qwen-7b"], choices=list(MODELS))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--strategy", choices=["single", "repair", "best-of-n"], default="single")   # un essai, boucle de correction, ou n tirages
    parser.add_argument("--feedback", choices=["full", "compiler"], default="full")     # retour complet ou compilateur seul
    parser.add_argument("--prompt", choices=["zero-shot", "few-shot"], default="zero-shot")   # exemple résolu ou non (étape 8)
    parser.add_argument("--max-attempts", type=int, default=3)                          # budget d'essais de la boucle
    parser.add_argument("--retry-temperature", type=float, default=None)                # température des essais 2+ (boucle)
    parser.add_argument("--n", type=int, default=5)                                     # nombre de tirages (best-of-n)
    parser.add_argument("--temperature", type=float, default=0.8)                       # température des tirages (best-of-n)
    args = parser.parse_args()

    tasks = load_tasks("tasks")                        # on lance depuis la racine du projet
    tag = {"single": "single", "repair": f"repair-{args.feedback}",          # la stratégie apparaît dans le nom du fichier
           "best-of-n": f"bestof{args.n}-t{args.temperature}"}[args.strategy]
    if args.prompt == "few-shot":
        tag += "-fewshot"                              # la variante de prompt apparaît aussi dans le nom du fichier
    if args.strategy == "repair" and args.retry_temperature is not None:
        tag += f"-rt{args.retry_temperature}"
    out = Path("results") / f"{time.strftime('%Y%m%d-%H%M%S')}-{tag}.jsonl"   # un fichier par expérience, horodaté
    records = []
    with out.open("w", encoding="utf-8") as handle:    # JSONL : une ligne JSON par essai
        for name in args.models:
            cfg = MODELS[name]
            for repeat in range(args.repeats):
                for task in tasks:
                    if args.strategy == "single":
                        record = run_one(cfg, task, repeat, prompt=args.prompt)   # un seul essai (étapes 4 et 8)
                    elif args.strategy == "repair":   # boucle de correction (étape 6)
                        record = run_repair(cfg, task, repeat, args.max_attempts, args.feedback,
                                            retry_temperature=args.retry_temperature)
                    else:                              # n tirages indépendants triés par le vérificateur
                        record = run_best_of_n(cfg, task, repeat, args.n, args.temperature)
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")   # écrit tout de suite : rien n'est perdu si ça plante
                    handle.flush()
                    status = "PASS" if record["passed"] else f"fail ({record['stage']})"
                    if args.strategy != "single":      # on affiche aussi le nombre d'essais utilisés
                        status += f" after {record['attempts_used']} attempt(s), stop={record['stop_reason']}"
                    print(f"[{name}] {task.id} #{repeat}: {status}, {record['latency_s']:.1f} s, ${record['cost_usd']:.4f}")
    print(f"\nResults: {out}\n")
    if args.strategy == "single":
        print(format_table(summarize(records)))
    else:
        budget = args.max_attempts if args.strategy == "repair" else args.n   # nombre de colonnes Success@k
        print(format_repair_table(summarize_repair(records, budget)))


if __name__ == "__main__":
    main()
