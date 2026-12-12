"""Tests of the experiment strategies, with fake models that recite scripted answers (no network)."""

from pathlib import Path

from slm_plc_bench.experiment import run_best_of_n, run_repair, summarize, summarize_repair
from slm_plc_bench.llm import Completion, ModelConfig, cost_usd
from slm_plc_bench.prompts import EXAMPLE_ANSWER, task_messages
from slm_plc_bench.scenarios import run_scenario
from slm_plc_bench.st import compile_st
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import extract_code

TASKS_DIR = Path(__file__).parent.parent / "tasks"
TASKS = load_tasks(TASKS_DIR)
TANK = next(t for t in TASKS if t.id.startswith("02"))
FAKE = ModelConfig("fake", "fake", "url")


def scripted(*answers):
    """A fake model that returns the answers in order and records the conversations it receives."""
    seen = []

    def call(cfg, messages, temperature=0.0):
        seen.append(messages)
        return Completion(answers[len(seen) - 1], 10, 5, 1.0, cost_usd=0.01, finish_reason="stop")
    return call, seen


def fence(code):
    """Wrap code in a fenced block, as a model would."""
    return f"```st\n{code}\n```"


def a_mutant(task):
    """A valid but wrong program for this task."""
    return sorted((TASKS_DIR / task.id / "mutants").glob("*.st"))[0].read_text()


# --- Single run and summary ---

def test_cost_uses_both_prices():
    cfg = ModelConfig("x", "x", "url", price_in_per_mtok=2.0, price_out_per_mtok=10.0)
    assert cost_usd(cfg, 1_000_000, 100_000) == 2.0 + 1.0


def test_prompt_contains_spec_and_interface():
    task = TASKS[0]
    system, user = task_messages(task)
    assert system["role"] == "system" and user["role"] == "user"
    assert task.spec in user["content"]
    assert f"FUNCTION_BLOCK {task.fb_name}" in user["content"]


def test_cost_per_success_divides_by_successes():
    records = [
        {"model": "m", "valid": True, "passed": True, "latency_s": 1.0, "cost_usd": 1.0},
        {"model": "m", "valid": True, "passed": False, "latency_s": 3.0, "cost_usd": 1.0},
    ]
    row = summarize(records)[0]
    assert row["success"] == 0.5
    assert row["cost_per_success_usd"] == 2.0          # $2 spent for one success, not $1


# --- Repair loop ---

def test_repair_succeeds_on_second_attempt_and_sends_feedback():
    call, seen = scripted(fence("FUNCTION_BLOCK Oops"), fence(TANK.reference))
    record = run_repair(FAKE, TANK, 0, max_attempts=3, call=call)
    assert record["passed"] and record["success_at"] == 2
    assert record["attempts_used"] == 2 and record["stop_reason"] == "passed"
    assert record["cost_usd"] == 0.02 and record["latency_s"] == 2.0   # both attempts are counted
    second = seen[1]
    assert second[-2]["role"] == "assistant"           # the previous answer...
    assert "rejected at stage" in second[-1]["content"]   # ...then the verifier's feedback


def test_repair_stops_when_model_repeats_itself():
    wrong = a_mutant(TANK)
    call, _ = scripted(fence(wrong), fence(wrong), fence(TANK.reference))
    record = run_repair(FAKE, TANK, 0, max_attempts=3, call=call)
    assert not record["passed"] and record["stop_reason"] == "repeated"
    assert record["attempts_used"] == 2                # the third attempt is never paid for


def test_compiler_feedback_hides_the_failing_scenario():
    call, seen = scripted(fence(a_mutant(TANK)), fence(TANK.reference))
    run_repair(FAKE, TANK, 0, feedback="compiler", call=call)
    assert "scenario" not in seen[1][-1]["content"].replace("behaviour tests", "")


def test_summarize_repair_is_cumulative():
    records = [                                        # solved at attempt 1, solved at attempt 3, failed
        {"model": "m", "passed": True, "success_at": 1, "attempts_used": 1, "latency_s": 1.0, "cost_usd": 0.0},
        {"model": "m", "passed": True, "success_at": 3, "attempts_used": 3, "latency_s": 3.0, "cost_usd": 0.0},
        {"model": "m", "passed": False, "success_at": None, "attempts_used": 3, "latency_s": 3.0, "cost_usd": 0.0},
    ]
    row = summarize_repair(records, 3)[0]
    assert row["success_at"] == [1 / 3, 1 / 3, 2 / 3]


def test_retry_temperature_applies_from_second_attempt():
    temps = []

    def call(cfg, messages, temperature=0.0):
        temps.append(temperature)
        return Completion("no code" if len(temps) == 1 else fence(TANK.reference), 10, 5, 1.0)
    run_repair(FAKE, TANK, 0, call=call, retry_temperature=0.7)
    assert temps == [0.0, 0.7]


# --- Best-of-N ---

def test_best_of_n_keeps_first_passing_sample():
    call, seen = scripted("no code", fence(TANK.reference), fence(TANK.reference))
    record = run_best_of_n(FAKE, TANK, 0, n=5, call=call)
    assert record["passed"] and record["success_at"] == 2
    assert len(seen) == 2                              # stops at the first success
    assert all(len(m) == 2 for m in seen)              # independent samples: no feedback is ever added


# --- Few-shot prompt ---

def test_few_shot_adds_one_solved_example_before_the_task():
    messages = task_messages(TASKS[0], "few-shot")
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert messages[2]["content"] == EXAMPLE_ANSWER
    assert TASKS[0].spec in messages[3]["content"]


def test_few_shot_example_is_correct_code():
    """A wrong example would teach the model mistakes."""
    fb = compile_st(extract_code(EXAMPLE_ANSWER))
    scenario = {"name": "timed_run", "steps": [
        {"set": {"Button": True, "Cancel": False}, "expect": {"Conveyor": True}},   # press: starts
        {"set": {"Button": False}, "for_ms": 2900, "expect": {"Conveyor": True}},   # runs for about 3 s
        {"for_ms": 200, "expect": {"Conveyor": False}},                             # then stops by itself
        {"set": {"Button": True}, "expect": {"Conveyor": True}},                    # new press: restarts
        {"set": {"Cancel": True}, "expect": {"Conveyor": False}}]}                  # Cancel: immediate stop
    assert run_scenario(fb, scenario, 10) is None


def test_few_shot_example_does_not_solve_a_benchmark_task():
    assert all(t.fb_name not in EXAMPLE_ANSWER for t in TASKS)
