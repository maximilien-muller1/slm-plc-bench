"""Tests of the statistics: Wilson intervals, exact McNemar test, task-level aggregation."""

from pytest import approx

from slm_plc_bench.metrics import mcnemar_exact, wilson_interval


def test_wilson_zero_successes_is_not_certain():
    low, high = wilson_interval(0, 15)
    assert low == 0.0 and high == approx(0.204, abs=0.001)   # 0/15 does not prove 0 %: up to ~20 % stays plausible


def test_wilson_contains_observed_rate_and_narrows_with_n():
    low, high = wilson_interval(3, 15)
    assert low < 0.2 < high
    low2, high2 = wilson_interval(30, 150)
    assert high2 - low2 < high - low                   # 10x more runs, narrower interval


def test_mcnemar_known_values():
    assert mcnemar_exact(0, 0) == 1.0                  # no disagreement
    assert mcnemar_exact(2, 0) == 0.5                  # 2 disagreements on the same side: 2 x (1/2)^2
    assert mcnemar_exact(8, 0) == approx(2 / 256)


def test_by_task_counts_a_task_once_whatever_the_repeats():
    from scripts.stats import by_task
    outcomes = {("t1", 0): True, ("t1", 1): True, ("t1", 2): False,   # 2 of 3: solved
                ("t2", 0): False, ("t2", 1): True, ("t2", 2): False}  # 1 of 3: not solved
    assert by_task(outcomes, outcomes.keys()) == {"t1": True, "t2": False}
