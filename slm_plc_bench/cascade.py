"""Cascade simulée : un modèle local répond d'abord ; si le déclencheur refuse sa réponse, on escalade vers le cloud.

Simulée = on ne rappelle aucun modèle : on combine des résultats déjà enregistrés pour le MÊME essai
(même tâche, même répétition). C'est valable parce que, dans une vraie cascade, l'appel au cloud
recevrait exactement le même prompt que dans l'expérience de l'étape 4."""

import statistics                                      # médiane

from slm_plc_bench.metrics import wilson_interval      # intervalle de confiance (étape 5)

TRIGGERS = ("tests", "compiler")                       # les deux façons de décider si on garde la réponse locale


def cascade_one(local: dict, cloud: dict, trigger: str) -> dict:
    """Combine le résultat local et le résultat cloud d'un même essai.

    trigger = "tests"    : on garde la réponse locale si elle passe les scénarios (il faut des tests pour chaque demande).
    trigger = "compiler" : on garde la réponse locale si elle compile (toujours disponible, mais moins fiable)."""
    accept = local["passed"] if trigger == "tests" else local["valid"]   # le déclencheur décide
    if accept:                                         # réponse locale gardée : le cloud n'est jamais appelé
        return {
            "passed": local["passed"],                 # avec "compiler", une réponse acceptée peut être FAUSSE
            "cost_usd": local["cost_usd"],             # 0 pour un modèle local
            "latency_s": local["latency_s"],
            "escalated": False,
            "silent_failure": not local["passed"],     # acceptée mais fausse : l'erreur part en production sans alerte
        }
    return {                                           # escalade : on a DÉJÀ attendu (et payé) le modèle local
        "passed": cloud["passed"],                     # le résultat final est celui du cloud
        "cost_usd": local["cost_usd"] + cloud["cost_usd"],     # les deux appels sont payés
        "latency_s": local["latency_s"] + cloud["latency_s"],  # les deux appels se suivent
        "escalated": True,
        "silent_failure": False,                       # l'échec éventuel du cloud est visible (il a été vérifié)
    }


def summarize_cascade(outcomes: list[dict]) -> dict:
    """Synthèse d'une cascade sur tous les essais."""
    n = len(outcomes)
    successes = sum(o["passed"] for o in outcomes)
    cost = sum(o["cost_usd"] for o in outcomes)
    escalated = sum(o["escalated"] for o in outcomes)
    low, high = wilson_interval(successes, n)
    return {
        "n": n,
        "success": successes / n,
        "ci": (low, high),                             # intervalle de confiance à 95 %
        "escalation_rate": escalated / n,              # part des essais envoyés au cloud
        "cloud_calls_saved": 1 - escalated / n,        # part des appels cloud évités par rapport au cloud seul
        "silent_failures": sum(o["silent_failure"] for o in outcomes),   # le vrai risque du déclencheur "compiler"
        "cost_usd": cost,
        "cost_per_success_usd": cost / successes if successes else float("inf"),
        "latency_median_s": statistics.median(o["latency_s"] for o in outcomes),
    }


def run_cascade(local_runs: dict, cloud_runs: dict, trigger: str) -> dict:
    """local_runs, cloud_runs : (tâche, répétition) -> ligne JSONL. Seuls les essais présents des deux côtés comptent."""
    keys = sorted(local_runs.keys() & cloud_runs.keys())   # essais appariés
    return summarize_cascade([cascade_one(local_runs[k], cloud_runs[k], trigger) for k in keys])
