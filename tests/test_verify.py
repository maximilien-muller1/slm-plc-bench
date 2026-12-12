from pathlib import Path                               # chemins vers tasks/
import pytest                                          # paramétrage
from slm_plc_bench.tasks import load_tasks             # les tâches
from slm_plc_bench.verify import extract_code, verify  # ce qu'on teste

TASKS_DIR = Path(__file__).parent.parent / "tasks"     # dossier tasks/
TASKS = {t.id: t for t in load_tasks(TASKS_DIR)}       # dictionnaire id -> tâche
MOTOR = TASKS["01_motor_start_stop"]                   # tâche servant aux tests ciblés


def as_model_answer(code: str) -> str:
    """Emballe du code comme le ferait un modèle : du texte autour et un bloc de code."""
    return f"Sure! Here is the function block:\n```structuredtext\n{code}\n```\nHope this helps."


@pytest.mark.parametrize("task", TASKS.values(), ids=lambda t: t.id)   # une fois par tâche
def test_reference_answer_passes(task):
    verdict = verify(as_model_answer(task.reference), task)   # la référence, déguisée en réponse de modèle
    assert verdict.passed, verdict.message


def test_answer_without_code_is_invalid():
    verdict = verify("I cannot write PLC code.", MOTOR)       # réponse sans code
    assert (verdict.valid, verdict.stage) == (False, "extract")


def test_syntax_error_is_invalid():
    broken = MOTOR.reference.replace("Motor := FALSE;", "Motor := FALSE", 1)   # point-virgule oublié
    verdict = verify(as_model_answer(broken), MOTOR)
    assert (verdict.valid, verdict.stage) == (False, "parse")


def test_wrong_interface_is_invalid():
    renamed = MOTOR.reference.replace("Motor", "MotorOn")     # sortie renommée : le code compile mais l'interface est fausse
    verdict = verify(as_model_answer(renamed), MOTOR)
    assert (verdict.valid, verdict.stage) == (False, "interface")


def test_mutant_is_valid_but_fails():
    mutant = (TASKS_DIR / MOTOR.id / "mutants" / "start_priority.st").read_text(encoding="utf-8")
    verdict = verify(as_model_answer(mutant), MOTOR)          # code correct en forme, faux sur le fond
    assert verdict.valid and not verdict.passed
    assert verdict.stage == "simulation"
    assert 0 < verdict.scenarios_passed < verdict.scenarios_total   # il réussit une partie des scénarios, pas tous


def test_extract_code_without_fence():
    raw = "Here: FUNCTION_BLOCK FB_X\nEND_FUNCTION_BLOCK and some text"
    assert extract_code(raw) == "FUNCTION_BLOCK FB_X\nEND_FUNCTION_BLOCK"

def test_case_insensitive_name_clash_has_a_clear_message():
    code = MOTOR.reference.replace("END_VAR\n\nIF", "END_VAR\nVAR\n    tOn : TON;\nEND_VAR\n\nIF", 1)   # variable nommée comme le type TON
    verdict = verify(as_model_answer(code), MOTOR)
    assert verdict.stage == "parse"
    assert "case-insensitive" in verdict.message                # le message explique le piège et la correction


@pytest.mark.parametrize("literal, type_name, expected", [
    ("DINT#1", "DINT", 1), ("INT#16#FF", "INT", 255), ("16#FF", "INT", 255),
    ("2#1010", "INT", 10), ("REAL#1.5", "REAL", 1.5), ("BOOL#TRUE", "BOOL", True),
])
def test_typed_and_based_literals_are_valid_iec(literal, type_name, expected):
    """Littéraux valides selon IEC 61131-3 : un juge qui les refuse rejetterait du code correct (faux négatif)."""
    from slm_plc_bench.st import Simulator, compile_st
    source = f"FUNCTION_BLOCK X\nVAR_OUTPUT o : {type_name}; END_VAR\no := {literal};\nEND_FUNCTION_BLOCK"
    simulator = Simulator(compile_st(source), 10)
    simulator.scan()
    assert simulator.read("o") == expected
