from pytest import approx                              # comparaison de réels avec tolérance

from slm_plc_bench.metrics import mcnemar_exact, wilson_interval


def test_wilson_zero_successes_is_not_certain():
    low, high = wilson_interval(0, 15)
    assert low == 0.0 and high == approx(0.204, abs=0.001)   # 0/15 ne prouve pas 0 % : jusqu'à ~20 % reste plausible


def test_wilson_contains_observed_rate_and_narrows_with_n():
    low, high = wilson_interval(3, 15)                 # 20 % sur 15 essais
    assert low < 0.2 < high
    low2, high2 = wilson_interval(30, 150)             # 20 % sur 150 essais
    assert high2 - low2 < high - low                   # 10× plus d'essais → intervalle plus étroit


def test_mcnemar_known_values():
    assert mcnemar_exact(0, 0) == 1.0                  # aucun désaccord
    assert mcnemar_exact(2, 0) == 0.5                  # 2 désaccords du même côté : 2 × (1/2)² = 0,5
    assert mcnemar_exact(8, 0) == approx(2 / 256)      # 8 sur 8 du même côté : rare, p ≈ 0,008


def test_by_task_counts_a_task_once_whatever_the_repeats():
    from scripts.stats import by_task
    outcomes = {("t1", 0): True, ("t1", 1): True, ("t1", 2): False,   # 2 sur 3 : tâche réussie
                ("t2", 0): False, ("t2", 1): True, ("t2", 2): False}  # 1 sur 3 : tâche ratée
    assert by_task(outcomes, outcomes.keys()) == {"t1": True, "t2": False}
