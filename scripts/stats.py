"""Intervalles de confiance et comparaisons appariées sur des résultats existants (aucun appel de modèle).

Exemples :
  python -m scripts.stats results/*.jsonl
  python -m scripts.stats results/*.jsonl --compare "qwen-7b single" "qwen-7b bestof5"
"""

import argparse                                        # lire les options
import json                                            # lire le JSONL

from slm_plc_bench.metrics import mcnemar_exact, wilson_interval


def label(record: dict) -> str:
    """Nom d'une configuration : modèle + stratégie (ex. « qwen-7b bestof5 »)."""
    strategy = record.get("strategy", "single")        # les fichiers de l'étape 4 n'ont pas ce champ
    if strategy == "repair":
        strategy = f"repair-{record['feedback']}"      # retour complet ou compilateur seul
        if record.get("retry_temperature") is not None:
            strategy += f"-rt{record['retry_temperature']}"   # relance à température > 0
    elif strategy == "best_of_n":
        strategy = f"bestof{record['n']}"              # nombre de tirages
    if record.get("prompt") == "few-shot":
        strategy += "-fewshot"                         # étape 8 : prompt avec un exemple résolu
    return f"{record['model']} {strategy}"


def load(files: list[str]) -> dict:
    """configuration -> {(tâche, répétition): réussi ?}. Fichiers lus dans l'ordre du nom (= de la date) :
    si une configuration a été relancée, le run le plus récent remplace l'ancien."""
    runs = {}
    for path in sorted(files):                         # horodatage dans le nom : tri = ordre chronologique
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                key = (record["task"], record["repeat"])   # identifie l'essai, pour apparier deux configurations
                runs.setdefault(label(record), {})[key] = bool(record["passed"])
    return runs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--compare", nargs=2, metavar=("A", "B"))   # deux configurations à comparer
    args = parser.parse_args()
    runs = load(args.files)

    print("| Configuration | Successes | Success | 95 % CI (Wilson) |")
    print("|---|---|---|---|")
    for name in sorted(runs, key=lambda k: -sum(runs[k].values()) / len(runs[k])):   # du meilleur au moins bon
        outcomes = runs[name].values()
        s, n = sum(outcomes), len(outcomes)            # succès et essais
        low, high = wilson_interval(s, n)
        print(f"| {name} | {s}/{n} | {s / n:.0%} | [{low:.0%}, {high:.0%}] |")

    if args.compare:
        a, b = args.compare
        common = runs[a].keys() & runs[b].keys()       # seulement les essais présents des deux côtés
        a_only = sum(runs[a][k] and not runs[b][k] for k in common)   # A réussit, B échoue
        b_only = sum(runs[b][k] and not runs[a][k] for k in common)   # B réussit, A échoue
        p = mcnemar_exact(a_only, b_only)
        print(f"\n{a} vs {b} on {len(common)} paired runs: "
              f"{a_only} won only by A, {b_only} won only by B, McNemar exact p = {p:.3f}")
        print("p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).")


if __name__ == "__main__":
    main()
