"""Lance l'expérience et enregistre chaque essai dans results/.

Exemple : python -m scripts.run_experiment --models qwen-1.5b qwen-7b claude-sonnet --repeats 3
"""

import argparse                                        # lire les options de la ligne de commande
import json                                            # écrire les résultats
import time                                            # horodater le fichier
from pathlib import Path                               # chemins

from slm_plc_bench.experiment import format_table, run_one, summarize
from slm_plc_bench.models import MODELS                # les modèles disponibles
from slm_plc_bench.tasks import load_tasks             # les 5 tâches


def main() -> None:
    parser = argparse.ArgumentParser()                 # options : --models et --repeats
    parser.add_argument("--models", nargs="+", default=["qwen-1.5b", "qwen-7b"], choices=list(MODELS))
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    tasks = load_tasks("tasks")                        # on lance depuis la racine du projet
    out = Path("results") / f"{time.strftime('%Y%m%d-%H%M%S')}.jsonl"   # un fichier par expérience, horodaté
    records = []
    with out.open("w", encoding="utf-8") as handle:    # JSONL : une ligne JSON par essai
        for name in args.models:
            cfg = MODELS[name]
            for repeat in range(args.repeats):
                for task in tasks:
                    record = run_one(cfg, task, repeat)
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")   # écrit tout de suite : rien n'est perdu si ça plante
                    handle.flush()
                    status = "PASS" if record["passed"] else f"fail ({record['stage']})"
                    print(f"[{name}] {task.id} #{repeat}: {status}, {record['latency_s']:.1f} s, ${record['cost_usd']:.4f}")
    print(f"\nResults: {out}\n")
    print(format_table(summarize(records)))


if __name__ == "__main__":
    main()
