"""Tests of the tests: every reference passes its scenarios, every mutant is caught by at least one."""

from pathlib import Path

import pytest

from slm_plc_bench.scenarios import run_scenario
from slm_plc_bench.st import compile_st
from slm_plc_bench.tasks import load_tasks

TASKS_DIR = Path(__file__).parent.parent / "tasks"
TASKS = load_tasks(TASKS_DIR)


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_reference_passes_all_scenarios(task):
    fb = compile_st(task.reference)
    for scenario in task.scenarios:
        failure = run_scenario(fb, scenario, task.cycle_ms)
        assert failure is None, failure


MUTANTS = [
    (task, path)
    for task in TASKS
    for path in sorted((TASKS_DIR / task.id / "mutants").glob("*.st"))
]


@pytest.mark.parametrize("task, mutant_path", MUTANTS,
                         ids=[f"{t.id}/{p.stem}" for t, p in MUTANTS])
def test_mutant_is_rejected(task, mutant_path):
    fb = compile_st(mutant_path.read_text(encoding="utf-8"))   # a mutant must compile: it is wrong, not invalid
    failures = [run_scenario(fb, s, task.cycle_ms) for s in task.scenarios]
    assert any(f is not None for f in failures), \
        f"{mutant_path.name} passes every scenario: a test is missing"
