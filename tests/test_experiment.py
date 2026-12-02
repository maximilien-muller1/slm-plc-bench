from pathlib import Path                               # chemins
from slm_plc_bench.experiment import summarize         # synthèse
from slm_plc_bench.llm import ModelConfig, cost_usd    # calcul du coût
from slm_plc_bench.prompts import task_messages        # construction du prompt
from slm_plc_bench.tasks import load_tasks             # les tâches

TASKS = load_tasks(Path(__file__).parent.parent / "tasks")


def test_cost_uses_both_prices():
    cfg = ModelConfig("x", "x", "url", price_in_per_mtok=2.0, price_out_per_mtok=10.0)
    assert cost_usd(cfg, 1_000_000, 100_000) == 2.0 + 1.0   # 1 M tokens lus à 2 $ + 0,1 M générés à 10 $


def test_prompt_contains_spec_and_interface():
    task = TASKS[0]
    system, user = task_messages(task)                 # 2 messages : règles puis tâche
    assert system["role"] == "system" and user["role"] == "user"
    assert task.spec in user["content"]                # la spécification est envoyée telle quelle
    assert f"FUNCTION_BLOCK {task.fb_name}" in user["content"]   # l'interface aussi


def test_cost_per_success_divides_by_successes():
    records = [                                        # 2 essais à 1 $, dont 1 réussi
        {"model": "m", "valid": True, "passed": True, "latency_s": 1.0, "cost_usd": 1.0},
        {"model": "m", "valid": True, "passed": False, "latency_s": 3.0, "cost_usd": 1.0},
    ]
    row = summarize(records)[0]
    assert row["success"] == 0.5
    assert row["cost_per_success_usd"] == 2.0          # 2 $ dépensés pour 1 succès, pas 1 $
