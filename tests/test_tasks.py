from pathlib import Path                               # pour construire les chemins vers tasks/
import pytest                                          # pour paramétrer les tests
from slm_plc_bench.st import compile_st                # compile du Structured Text
from slm_plc_bench.scenarios import run_scenario       # joue un scénario
from slm_plc_bench.tasks import load_tasks             # charge les tâches

TASKS_DIR = Path(__file__).parent.parent / "tasks"     # dossier tasks/ à la racine du projet
TASKS = load_tasks(TASKS_DIR)                          # toutes les tâches du projet


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)   # un test par tâche
def test_reference_passes_all_scenarios(task):
    fb = compile_st(task.reference)                    # la référence doit compiler
    for scenario in task.scenarios:                    # et passer chaque scénario
        failure = run_scenario(fb, scenario, task.cycle_ms)
        assert failure is None, failure                # sinon pytest affiche le message d'échec


MUTANTS = [                                            # toutes les paires (tâche, fichier mutant)
    (task, path)
    for task in TASKS                                  # pour chaque tâche...
    for path in sorted((TASKS_DIR / task.id / "mutants").glob("*.st"))   # ...chaque fichier .st de son dossier mutants/
]


@pytest.mark.parametrize("task, mutant_path", MUTANTS,
                         ids=[f"{t.id}/{p.stem}" for t, p in MUTANTS])   # nom lisible : tâche/mutant (.stem = nom sans .st)
def test_mutant_is_rejected(task, mutant_path):
    fb = compile_st(mutant_path.read_text(encoding="utf-8"))   # le mutant doit compiler
    failures = [run_scenario(fb, s, task.cycle_ms) for s in task.scenarios]   # résultat de chaque scénario (None = passé)
    assert any(f is not None for f in failures), \
        f"{mutant_path.name} passes every scenario: a test is missing"   # au moins UN scénario doit l'attraper