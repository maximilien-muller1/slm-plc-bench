"""Re-juge des résultats existants, sans rappeler les modèles.

Trois colonnes par modèle :
- Original    : le verdict enregistré pendant le run ;
- Re-judged   : le même code rejugé avec le vérificateur ACTUEL (utile quand on corrige un faux négatif du juge) ;
- Lenient     : rejugé après deux corrections de FORMAT, pour séparer le format de la logique :
    1. ajouter un END_FUNCTION_BLOCK oublié (convention CODESYS) ;
    2. renommer une variable qui porte le nom d'un type ou d'un mot-clé dans une autre casse
       (`tOn : TON;` est interdit : le Structured Text ne distingue pas majuscules et minuscules).

Exemple : python -m scripts.rescore results/*.jsonl
"""

import argparse                                        # fichiers en argument
import json                                            # lire le JSONL
import re                                              # trouver les déclarations à renommer
from collections import defaultdict                    # compteurs par modèle

from slm_plc_bench.st.lexer import KEYWORDS            # mots-clés et noms de types du simulateur
from slm_plc_bench.tasks import load_tasks             # les tâches, pour rejuger
from slm_plc_bench.verify import extract_code, verify  # le juge actuel

MISSING_END = "missing END_FUNCTION_BLOCK"             # message du parser pour l'oubli de fin de bloc
RESERVED = "is a reserved word or type name"           # message du parser pour `tOn : TON`
DECLARATION = re.compile(r"^\s*([A-Za-z_]\w*)\s*:", re.MULTILINE)   # « nom : » en début de ligne


def fix_format(code: str, message: str) -> str | None:
    """Le code avec la faute de format corrigée, ou None s'il n'y a rien à corriger."""
    if MISSING_END in message:
        return code + "\nEND_FUNCTION_BLOCK"           # correction 1 : la ligne oubliée
    if RESERVED in message:
        fixed = code
        for name in set(DECLARATION.findall(code)):    # chaque variable déclarée
            if name.upper() in KEYWORDS and name != name.upper():   # ex. tOn, mais pas TON écrit en majuscules
                fixed = re.sub(rf"\b{name}\b", f"{name}_v", fixed)  # correction 2 : tOn -> tOn_v (sensible à la casse)
        return fixed if fixed != code else None
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    tasks = {t.id: t for t in load_tasks("tasks")}     # id -> tâche
    stats = defaultdict(lambda: {"n": 0, "original": 0, "rejudged": 0, "lenient": 0, "fixed": 0})
    changed = []                                       # réponses dont le verdict change avec le juge actuel
    for path in args.files:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                if record["task"] not in tasks or "answer" not in record:
                    continue                           # anciennes lignes sans réponse enregistrée
                task = tasks[record["task"]]
                now = verify(record["answer"], task)   # rejugé avec le vérificateur actuel
                lenient = now.passed
                code = extract_code(record["answer"])
                if not now.passed and code is not None:
                    fixed = fix_format(code, now.message)
                    if fixed is not None:              # une faute de format : on corrige et on rejuge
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
