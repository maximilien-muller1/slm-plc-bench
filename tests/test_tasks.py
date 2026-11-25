from pathlib import Path                               # pour construire le chemin vers tasks/
import pytest                                          # pour paramétrer le test
from slm_plc_bench.st import compile_st                # compile la solution de référence
from slm_plc_bench.scenarios import run_scenario       # ton moteur de scénarios
from slm_plc_bench.tasks import load_tasks             # ton chargeur de tâches

TASKS = load_tasks(Path(__file__).parent.parent / "tasks")   # dossier tasks/ à la racine du projet, quel que soit l'endroit d'où on lance pytest


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)   # le test est lancé une fois PAR tâche, nommé par son id
def test_reference_passes_all_scenarios(task):
    fb = compile_st(task.reference)                    # la référence doit compiler
    for scenario in task.scenarios:                    # chaque scénario...
        failure = run_scenario(fb, scenario, task.cycle_ms)
        assert failure is None, failure                # ...doit passer ; sinon pytest affiche le message d'échec