"""Une expérience : chaque modèle × chaque tâche × N répétitions, jugée par le vérificateur."""

import statistics                                      # médiane
from collections import defaultdict                    # dictionnaire qui crée ses listes tout seul

from slm_plc_bench.llm import ModelConfig, call_model  # appel d'un modèle
from slm_plc_bench.prompts import task_messages        # les messages d'une tâche
from slm_plc_bench.tasks import Task                   # une tâche
from slm_plc_bench.verify import verify                # le juge


def run_one(cfg: ModelConfig, task: Task, repeat: int, temperature: float = 0.0) -> dict:
    """Un essai : appel du modèle, jugement, et une ligne de résultat (dictionnaire)."""
    completion = call_model(cfg, task_messages(task), temperature)   # le modèle répond
    verdict = verify(completion.text, task)            # le vérificateur juge
    return {                                           # tout ce qu'on veut analyser ensuite
        "model": cfg.name, "task": task.id, "difficulty": task.difficulty, "repeat": repeat,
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
