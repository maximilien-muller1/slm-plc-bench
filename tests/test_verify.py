"""Tests of the verifier: every stage of the chain, on references, mutants and broken answers."""

from pathlib import Path

import pytest

from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import extract_code, verify

TASKS_DIR = Path(__file__).parent.parent / "tasks"
TASKS = {t.id: t for t in load_tasks(TASKS_DIR)}
MOTOR = TASKS["01_motor_start_stop"]


def as_model_answer(code: str) -> str:
    """Wrap code the way a model would: text around a fenced code block."""
    return f"Sure! Here is the function block:\n```structuredtext\n{code}\n```\nHope this helps."


@pytest.mark.parametrize("task", TASKS.values(), ids=lambda t: t.id)
def test_reference_answer_passes(task):
    verdict = verify(as_model_answer(task.reference), task)
    assert verdict.passed, verdict.message


def test_answer_without_code_is_invalid():
    verdict = verify("I cannot write PLC code.", MOTOR)
    assert (verdict.valid, verdict.stage) == (False, "extract")


def test_syntax_error_is_invalid():
    broken = MOTOR.reference.replace("Motor := FALSE;", "Motor := FALSE", 1)   # missing semicolon
    verdict = verify(as_model_answer(broken), MOTOR)
    assert (verdict.valid, verdict.stage) == (False, "parse")


def test_wrong_interface_is_invalid():
    renamed = MOTOR.reference.replace("Motor", "MotorOn")     # compiles, but the required output is missing
    verdict = verify(as_model_answer(renamed), MOTOR)
    assert (verdict.valid, verdict.stage) == (False, "interface")


def test_mutant_is_valid_but_fails():
    mutant = (TASKS_DIR / MOTOR.id / "mutants" / "start_priority.st").read_text(encoding="utf-8")
    verdict = verify(as_model_answer(mutant), MOTOR)
    assert verdict.valid and not verdict.passed
    assert verdict.stage == "simulation"
    assert 0 < verdict.scenarios_passed < verdict.scenarios_total


def test_extract_code_without_fence():
    raw = "Here: FUNCTION_BLOCK FB_X\nEND_FUNCTION_BLOCK and some text"
    assert extract_code(raw) == "FUNCTION_BLOCK FB_X\nEND_FUNCTION_BLOCK"


def test_case_insensitive_name_clash_has_a_clear_message():
    code = MOTOR.reference.replace("END_VAR\n\nIF", "END_VAR\nVAR\n    tOn : TON;\nEND_VAR\n\nIF", 1)
    verdict = verify(as_model_answer(code), MOTOR)
    assert verdict.stage == "parse"
    assert "case-insensitive" in verdict.message


@pytest.mark.parametrize("literal, type_name, expected", [
    ("DINT#1", "DINT", 1), ("INT#16#FF", "INT", 255), ("16#FF", "INT", 255),
    ("2#1010", "INT", 10), ("REAL#1.5", "REAL", 1.5), ("BOOL#TRUE", "BOOL", True),
])
def test_typed_and_based_literals_are_valid_iec(literal, type_name, expected):
    """Valid IEC 61131-3 literals: a judge that rejects them would reject correct code (a false negative)."""
    from slm_plc_bench.st import Simulator, compile_st
    source = f"FUNCTION_BLOCK X\nVAR_OUTPUT o : {type_name}; END_VAR\no := {literal};\nEND_FUNCTION_BLOCK"
    simulator = Simulator(compile_st(source), 10)
    simulator.scan()
    assert simulator.read("o") == expected
