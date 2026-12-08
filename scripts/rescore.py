"""Re-juge des résultats existants en mode tolérant, sans rappeler les modèles.

Tolérance unique : si la seule faute est un END_FUNCTION_BLOCK oublié (convention CODESYS),
on l'ajoute et on rejuge. Cela sépare les erreurs de FORMAT des erreurs de LOGIQUE.

Exemple : python -m scripts.rescore results/20261208-213519-single.jsonl
"""

import argparse                                        # lire les fichiers passés en argument
import json                                            # lire le JSONL
from collections import defaultdict                    # compteurs par modèle

from slm_plc_bench.tasks import load_tasks             # les tâches, pour rejuger
from slm_plc_bench.verify import extract_code, verify  # le même juge qu'à l'étape 4

MISSING_END = "missing END_FUNCTION_BLOCK"             # le message du parser pour cette faute précise


def lenient_verdict(record: dict, task):
    """Le verdict tolérant : identique au strict, sauf pour un END_FUNCTION_BLOCK oublié."""
    if record["stage"] != "parse" or MISSING_END not in record["message"]:
        return record["passed"], False                 # rien à corriger : même résultat, pas de « réparation »
    code = extract_code(record["answer"])              # le code dans le bloc ```
    if code is None:
        return False, False
    fixed = f"```st\n{code}\nEND_FUNCTION_BLOCK\n```"  # on ajoute la ligne manquante
    return verify(fixed, task).passed, True            # nouveau jugement, et on note qu'on a réparé


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")            # un ou plusieurs fichiers JSONL
    args = parser.parse_args()

    tasks = {t.id: t for t in load_tasks("tasks")}     # id -> tâche
    stats = defaultdict(lambda: {"n": 0, "strict": 0, "lenient": 0, "fixed": 0})   # compteurs par modèle
    for path in args.files:
        with open(path, encoding="utf-8") as handle:
            for line in handle:                        # une ligne = un essai
                record = json.loads(line)
                passed, fixed = lenient_verdict(record, tasks[record["task"]])
                s = stats[record["model"]]
                s["n"] += 1
                s["strict"] += record["passed"]        # verdict d'origine
                s["lenient"] += passed                 # verdict tolérant
                s["fixed"] += fixed                    # nombre de réponses réparées
    print("| Model | n | Strict success | Lenient success | END_FUNCTION_BLOCK added |")
    print("|---|---|---|---|---|")
    for model, s in stats.items():
        print(f"| {model} | {s['n']} | {s['strict'] / s['n']:.0%} | {s['lenient'] / s['n']:.0%} | {s['fixed']} |")


if __name__ == "__main__":
    main()
