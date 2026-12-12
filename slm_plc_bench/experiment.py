"""Une expérience : chaque modèle × chaque tâche × N répétitions, jugée par le vérificateur."""

import statistics                                      # médiane
from collections import defaultdict                    # dictionnaire qui crée ses listes tout seul

from slm_plc_bench.llm import ModelConfig, call_model  # appel d'un modèle
from slm_plc_bench.prompts import task_messages        # les messages d'une tâche
from slm_plc_bench.tasks import Task                   # une tâche
from slm_plc_bench.verify import extract_code, verify  # le juge + extraction du code


def run_one(cfg: ModelConfig, task: Task, repeat: int, temperature: float = 0.0, prompt: str = "zero-shot") -> dict:
    """Un essai : appel du modèle, jugement, et une ligne de résultat (dictionnaire)."""
    completion = call_model(cfg, task_messages(task, prompt), temperature)   # le modèle répond
    verdict = verify(completion.text, task)            # le vérificateur juge
    return {                                           # tout ce qu'on veut analyser ensuite
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "prompt": prompt,                              # zero-shot ou few-shot (étape 8)
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": completion.prompt_tokens, "completion_tokens": completion.completion_tokens,
        "latency_s": round(completion.latency_s, 3), "cost_usd": completion.cost_usd,
        "finish_reason": completion.finish_reason,     # "length" = réponse coupée : un échec du protocole, pas du modèle
        "answer": completion.text,                     # la réponse brute, pour l'analyse des erreurs
    }


def summarize(records: list[dict]) -> list[dict]:
    """Une ligne de synthèse par modèle."""
    by_model = defaultdict(list)                       # nom du modèle -> ses résultats
    for record in records:
        by_model[record["model"]].append(record)
    rows = []
    for model, items in by_model.items():
        n = len(items)                                 # nombre d'essais
        successes = sum(r["passed"] for r in items)    # True compte pour 1, False pour 0
        cost = sum(r["cost_usd"] for r in items)       # coût total
        rows.append({
            "model": model, "n": n,
            "validity": sum(r["valid"] for r in items) / n,
            "success": successes / n,
            "latency_median_s": statistics.median(r["latency_s"] for r in items),
            "cost_usd": cost,
            "truncated": sum(r.get("finish_reason") == "length" for r in items),   # réponses coupées par max_tokens
            "cost_per_success_usd": cost / successes if successes else float("inf"),   # coût total / succès (pas / essais)
        })
    return rows


def format_table(rows: list[dict]) -> str:
    """Tableau Markdown lisible dans le terminal et collable dans le README."""
    lines = ["| Model | n | Valid | Success | Median latency (s) | Total cost ($) | Cost / success ($) | Truncated |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cps = "n/a" if r["cost_per_success_usd"] == float("inf") else f"{r['cost_per_success_usd']:.4f}"
        lines.append(f"| {r['model']} | {r['n']} | {r['validity']:.0%} | {r['success']:.0%} | "
                     f"{r['latency_median_s']:.1f} | {r['cost_usd']:.4f} | {cps} | {r['truncated']} |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Étape 6 : boucle de correction (le vérificateur renvoie l'erreur au modèle)
# ---------------------------------------------------------------------------

def feedback_message(verdict, mode: str) -> str:
    """Le message renvoyé au modèle après un échec. mode = "full" ou "compiler"."""
    if verdict.stage != "simulation":                  # code invalide (extract, parse, semantic, interface)
        return (f"Your code is rejected at stage '{verdict.stage}': {verdict.message}\n"   # erreur précise du compilateur
                "Fix it and answer again with the complete FUNCTION_BLOCK.")
    if mode == "full":                                 # code valide mais faux, retour complet : on montre le scénario raté
        return (f"Your code compiles but is functionally wrong. {verdict.message}\n"
                "Fix the logic and answer again with the complete FUNCTION_BLOCK.")
    return ("Your code compiles but is functionally wrong (it fails hidden behaviour tests). "   # mode compilateur seul :
            "Re-read the specification carefully, fix the logic and answer again "            # pas de détail sur les tests
            "with the complete FUNCTION_BLOCK.")


def _normalized(code: str | None) -> str:
    """Le code sans espaces ni casse : sert à repérer un modèle qui renvoie le même code."""
    return "".join((code or "").split()).upper()       # supprime tous les blancs, met en majuscules


def run_repair(cfg: ModelConfig, task: Task, repeat: int, max_attempts: int = 3,
               feedback: str = "full", temperature: float = 0.0, call=call_model,
               retry_temperature: float | None = None) -> dict:
    """Jusqu'à max_attempts essais dans la même conversation ; s'arrête au premier succès.

    retry_temperature : température des essais 2, 3... (None = la même qu'au 1er essai).
    À 0, un petit modèle a tendance à recopier son code : un peu de hasard l'aide à en sortir."""
    messages = task_messages(task)                     # conversation de départ : règles + tâche
    seen = set()                                       # codes déjà proposés (normalisés)
    attempts = []                                      # une entrée par essai, pour l'analyse
    tokens_in = tokens_out = 0                         # totaux de tokens
    latency = cost = 0.0                               # totaux de temps et d'argent
    stop = "budget"                                    # raison d'arrêt par défaut : budget épuisé
    for attempt in range(1, max_attempts + 1):         # essais numérotés 1, 2, 3
        temp = temperature if attempt == 1 or retry_temperature is None else retry_temperature   # 1er essai : température de base
        completion = call(cfg, messages, temp)         # le modèle répond (call est remplaçable dans les tests)
        verdict = verify(completion.text, task)        # le vérificateur juge
        tokens_in += completion.prompt_tokens          # on cumule tout : chaque essai coûte
        tokens_out += completion.completion_tokens
        latency += completion.latency_s
        cost += completion.cost_usd
        attempts.append({"stage": verdict.stage, "passed": verdict.passed,   # on garde CHAQUE essai pour l'analyse d'erreurs
                         "message": verdict.message, "temperature": temp,
                         "finish_reason": completion.finish_reason, "answer": completion.text})
        if verdict.passed:                             # réussi : on s'arrête
            stop = "passed"
            break
        key = _normalized(extract_code(completion.text))   # le code proposé, normalisé
        if key and key in seen:                        # même code qu'avant : le modèle tourne en rond
            stop = "repeated"
            break
        seen.add(key)
        messages = messages + [                        # on prolonge la conversation (nouvelle liste, pas de modification en place)
            {"role": "assistant", "content": completion.text},                 # ce que le modèle a écrit
            {"role": "user", "content": feedback_message(verdict, feedback)},  # ce qui ne va pas
        ]
    return {
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "strategy": "repair", "feedback": feedback, "max_attempts": max_attempts,
        "retry_temperature": retry_temperature,
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,   # verdict du DERNIER essai
        "success_at": attempt if verdict.passed else None,   # numéro de l'essai réussi, None si échec
        "attempts_used": len(attempts), "stop_reason": stop, "attempts": attempts,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": tokens_in, "completion_tokens": tokens_out,
        "latency_s": round(latency, 3), "cost_usd": cost,   # totaux de TOUS les essais
        "finish_reason": completion.finish_reason,
        "answer": completion.text,                     # dernière réponse
    }


def run_best_of_n(cfg: ModelConfig, task: Task, repeat: int, n: int = 5,
                  temperature: float = 0.8, call=call_model) -> dict:
    """Échantillonnage guidé par vérification : jusqu'à n réponses INDÉPENDANTES, on garde la première qui passe.

    Différence avec la boucle de correction : pas de conversation, pas de retour au modèle.
    On compte sur le hasard (température > 0) pour obtenir des réponses différentes, et sur le vérificateur pour trier."""
    messages = task_messages(task)                     # toujours la même question
    attempts = []                                      # une entrée par échantillon
    tokens_in = tokens_out = 0
    latency = cost = 0.0
    for attempt in range(1, n + 1):                    # échantillons numérotés 1..n
        completion = call(cfg, messages, temperature)  # nouvelle réponse tirée au hasard
        verdict = verify(completion.text, task)        # le vérificateur trie
        tokens_in += completion.prompt_tokens          # chaque échantillon coûte
        tokens_out += completion.completion_tokens
        latency += completion.latency_s
        cost += completion.cost_usd
        attempts.append({"stage": verdict.stage, "passed": verdict.passed, "message": verdict.message,
                         "finish_reason": completion.finish_reason, "answer": completion.text})
        if verdict.passed:                             # un échantillon correct suffit : on arrête de payer
            break
    return {
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
        "strategy": "best_of_n", "n": n, "temperature": temperature,
        "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
        "success_at": attempt if verdict.passed else None,   # numéro du premier échantillon correct
        "attempts_used": len(attempts), "stop_reason": "passed" if verdict.passed else "budget",
        "attempts": attempts,
        "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
        "message": verdict.message,
        "prompt_tokens": tokens_in, "completion_tokens": tokens_out,
        "latency_s": round(latency, 3), "cost_usd": cost,
        "finish_reason": completion.finish_reason,
        "answer": completion.text,
    }


def summarize_repair(records: list[dict], max_attempts: int = 3) -> list[dict]:
    """Une ligne par modèle : réussite après 1, 2, ..., max_attempts essais."""
    by_model = defaultdict(list)                       # nom du modèle -> ses résultats
    for record in records:
        by_model[record["model"]].append(record)
    rows = []
    for model, items in by_model.items():
        n = len(items)
        successes = [r for r in items if r["passed"]]  # tâches finalement réussies
        cost = sum(r["cost_usd"] for r in items)
        rows.append({
            "model": model, "n": n,
            "success_at": [sum(1 for r in successes if r["success_at"] <= k) / n   # réussite cumulée après k essais
                           for k in range(1, max_attempts + 1)],
            "mean_attempts": sum(r["attempts_used"] for r in items) / n,   # effort moyen (succès et échecs)
            "latency_median_s": statistics.median(r["latency_s"] for r in items),
            "cost_usd": cost,
            "cost_per_success_usd": cost / len(successes) if successes else float("inf"),
        })
    return rows


def format_repair_table(rows: list[dict]) -> str:
    """Tableau Markdown de la boucle de correction."""
    k = len(rows[0]["success_at"]) if rows else 0      # nombre d'essais maximum
    head = " | ".join(f"Success@{i}" for i in range(1, k + 1))   # colonnes Success@1, Success@2, ...
    lines = [f"| Model | n | {head} | Mean attempts | Median total latency (s) | Total cost ($) | Cost / success ($) |",
             "|---|---|" + "---|" * k + "---|---|---|---|"]
    for r in rows:
        cps = "n/a" if r["cost_per_success_usd"] == float("inf") else f"{r['cost_per_success_usd']:.4f}"
        rates = " | ".join(f"{s:.0%}" for s in r["success_at"])
        lines.append(f"| {r['model']} | {r['n']} | {rates} | {r['mean_attempts']:.2f} | "
                     f"{r['latency_median_s']:.1f} | {r['cost_usd']:.4f} | {cps} |")
    return "\n".join(lines)
