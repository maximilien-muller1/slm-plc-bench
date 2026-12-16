"""The spec rules must accept every reference and catch every mutant, otherwise they cannot audit the judge."""

import glob

import pytest

from slm_plc_bench.properties import RULES, violations
from slm_plc_bench.st import compile_st
from slm_plc_bench.tasks import load_tasks

TASKS = [t for t in load_tasks("tasks") if t.id[:2] in RULES]
MUTANTS = [(t, path) for t in TASKS for path in sorted(glob.glob(f"tasks/{t.id}/mutants/*.st"))]


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_reference_follows_every_rule(task):
    assert violations(compile_st(task.reference), task, n=30) == {}


@pytest.mark.parametrize("task, path", MUTANTS, ids=lambda x: x if isinstance(x, str) else x.id)
def test_every_mutant_breaks_a_rule(task, path):
    assert violations(compile_st(open(path).read()), task, n=30)
