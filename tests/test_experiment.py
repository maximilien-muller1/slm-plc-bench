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


# --- Boucle de correction (étape 6) : on remplace le vrai modèle par un faux qui récite des réponses ---

from slm_plc_bench.experiment import run_repair, summarize_repair   # la boucle et sa synthèse
from slm_plc_bench.llm import Completion                           # ce que renvoie un appel

FAKE = ModelConfig("fake", "fake", "url")              # configuration factice : aucun appel réseau
TANK = next(t for t in TASKS if t.id.startswith("02")) # tâche du réservoir


def scripted(*answers):
    """Un faux modèle qui renvoie les réponses dans l'ordre et note les conversations reçues."""
    seen = []                                          # conversations reçues, pour vérifier le retour envoyé
    def call(cfg, messages, temperature=0.0):
        seen.append(messages)
        return Completion(answers[len(seen) - 1], 10, 5, 1.0, cost_usd=0.01, finish_reason="stop")
    return call, seen


def fence(code):
    return f"```st\n{code}\n```"                       # habille le code comme un modèle le ferait


def test_repair_succeeds_on_second_attempt_and_sends_feedback():
    broken = "FUNCTION_BLOCK Oops"                     # 1er essai : code invalide
    call, seen = scripted(fence(broken), fence(TANK.reference))   # 2e essai : la référence, qui passe
    record = run_repair(FAKE, TANK, 0, max_attempts=3, call=call)
    assert record["passed"] and record["success_at"] == 2
    assert record["attempts_used"] == 2 and record["stop_reason"] == "passed"
    assert record["cost_usd"] == 0.02 and record["latency_s"] == 2.0   # les coûts des 2 essais sont cumulés
    second = seen[1]                                   # la conversation envoyée au 2e essai
    assert second[-2]["role"] == "assistant"           # contient la réponse précédente
    assert "rejected at stage" in second[-1]["content"]   # puis le retour du vérificateur


def test_repair_stops_when_model_repeats_itself():
    mutant = (Path(__file__).parent.parent / "tasks" / TANK.id / "mutants").glob("*.st")
    wrong = next(iter(mutant)).read_text()             # un code valide mais faux
    call, _ = scripted(fence(wrong), fence(wrong), fence(TANK.reference))
    record = run_repair(FAKE, TANK, 0, max_attempts=3, call=call)
    assert not record["passed"] and record["stop_reason"] == "repeated"
    assert record["attempts_used"] == 2                # le 3e essai n'est jamais payé


def test_compiler_feedback_hides_the_failing_scenario():
    mutant = (Path(__file__).parent.parent / "tasks" / TANK.id / "mutants").glob("*.st")
    wrong = next(iter(mutant)).read_text()
    call, seen = scripted(fence(wrong), fence(TANK.reference))
    run_repair(FAKE, TANK, 0, feedback="compiler", call=call)
    assert "scenario" not in seen[1][-1]["content"].replace("behaviour tests", "")   # aucun détail de test fuité


def test_summarize_repair_is_cumulative():
    records = [                                        # réussi au 1er, réussi au 3e, échoué
        {"model": "m", "passed": True, "success_at": 1, "attempts_used": 1, "latency_s": 1.0, "cost_usd": 0.0},
        {"model": "m", "passed": True, "success_at": 3, "attempts_used": 3, "latency_s": 3.0, "cost_usd": 0.0},
        {"model": "m", "passed": False, "success_at": None, "attempts_used": 3, "latency_s": 3.0, "cost_usd": 0.0},
    ]
    row = summarize_repair(records, 3)[0]
    assert row["success_at"] == [1 / 3, 1 / 3, 2 / 3]  # 33 % après 1 essai, toujours 33 % après 2, 67 % après 3


def test_best_of_n_keeps_first_passing_sample():
    from slm_plc_bench.experiment import run_best_of_n
    call, seen = scripted("no code", fence(TANK.reference), fence(TANK.reference))
    record = run_best_of_n(FAKE, TANK, 0, n=5, call=call)
    assert record["passed"] and record["success_at"] == 2
    assert len(seen) == 2                              # on s'arrête au premier succès : le 3e tirage n'est pas payé
    assert all(len(m) == 2 for m in seen)              # tirages indépendants : jamais de retour ajouté à la conversation


def test_retry_temperature_applies_from_second_attempt():
    temps = []                                         # températures reçues par le faux modèle
    def call(cfg, messages, temperature=0.0):
        temps.append(temperature)
        return Completion("no code" if len(temps) == 1 else fence(TANK.reference), 10, 5, 1.0)
    run_repair(FAKE, TANK, 0, call=call, retry_temperature=0.7)
    assert temps == [0.0, 0.7]                         # 1er essai à 0, la relance à 0,7


# --- Étape 8 : prompt few-shot ---

def test_few_shot_adds_one_solved_example_before_the_task():
    from slm_plc_bench.prompts import EXAMPLE_ANSWER
    messages = task_messages(TASKS[0], "few-shot")
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]   # règles, exemple, réponse, tâche
    assert messages[2]["content"] == EXAMPLE_ANSWER
    assert TASKS[0].spec in messages[3]["content"]     # la vraie tâche arrive en dernier


def test_few_shot_example_is_correct_code():
    """L'exemple doit être juste : un exemple faux apprendrait des erreurs au modèle."""
    from slm_plc_bench.prompts import EXAMPLE_ANSWER
    from slm_plc_bench.scenarios import run_scenario
    from slm_plc_bench.st import compile_st
    from slm_plc_bench.verify import extract_code
    fb = compile_st(extract_code(EXAMPLE_ANSWER))
    scenario = {"name": "timed_run", "steps": [
        {"set": {"Button": True, "Cancel": False}, "expect": {"Conveyor": True}},   # appui : démarre
        {"set": {"Button": False}, "for_ms": 2900, "expect": {"Conveyor": True}},   # tourne pendant ~3 s
        {"for_ms": 200, "expect": {"Conveyor": False}},                             # puis s'arrête seul
        {"set": {"Button": True}, "expect": {"Conveyor": True}},                    # nouvel appui : redémarre
        {"set": {"Cancel": True}, "expect": {"Conveyor": False}}]}                  # Cancel : arrêt immédiat
    assert run_scenario(fb, scenario, 10) is None


def test_few_shot_example_does_not_solve_a_benchmark_task():
    from slm_plc_bench.prompts import EXAMPLE_ANSWER
    assert all(t.fb_name not in EXAMPLE_ANSWER for t in TASKS)   # aucun nom de bloc du benchmark
