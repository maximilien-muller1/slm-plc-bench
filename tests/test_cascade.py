from slm_plc_bench.cascade import cascade_one, run_cascade   # la cascade simulée


def rec(valid, passed, cost=0.0, latency=1.0):
    """Une ligne de résultat minimale."""
    return {"valid": valid, "passed": passed, "cost_usd": cost, "latency_s": latency}


CLOUD_OK = rec(True, True, cost=0.01, latency=3.0)     # le cloud réussit, coûte 0,01 $ et 3 s


def test_correct_local_answer_never_calls_cloud():
    out = cascade_one(rec(True, True), CLOUD_OK, "tests")
    assert out["passed"] and not out["escalated"]
    assert out["cost_usd"] == 0.0 and out["latency_s"] == 1.0   # rien de payé au cloud


def test_wrong_local_answer_escalates_with_tests_trigger():
    out = cascade_one(rec(True, False), CLOUD_OK, "tests")      # valide mais faux
    assert out["passed"] and out["escalated"]
    assert out["cost_usd"] == 0.01 and out["latency_s"] == 4.0  # local + cloud : les deux appels comptent


def test_compiler_trigger_lets_valid_but_wrong_code_through():
    out = cascade_one(rec(True, False), CLOUD_OK, "compiler")   # ça compile, donc accepté...
    assert not out["escalated"] and not out["passed"]           # ...alors que c'est faux
    assert out["silent_failure"]                                # l'erreur passe sans alerte


def test_invalid_code_escalates_with_both_triggers():
    for trigger in ("tests", "compiler"):
        assert cascade_one(rec(False, False), CLOUD_OK, trigger)["escalated"]


def test_run_cascade_counts_saved_cloud_calls():
    local = {("t1", 0): rec(True, True), ("t2", 0): rec(True, False)}   # 1 réussi, 1 raté
    cloud = {("t1", 0): CLOUD_OK, ("t2", 0): CLOUD_OK}
    s = run_cascade(local, cloud, "tests")
    assert s["success"] == 1.0                         # le cloud rattrape l'échec local
    assert s["cloud_calls_saved"] == 0.5               # 1 appel cloud évité sur 2
