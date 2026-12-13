"""Judge a model's answer, from raw text to a pass/fail verdict.

The checks run from the cheapest to the most expensive and stop at the first failure:
extract the code, compile it (lexer, parser, type checks), check the required interface,
then run every test scenario on the simulator.
"""

import re
from dataclasses import dataclass

from slm_plc_bench.scenarios import run_scenario
from slm_plc_bench.st import STError, compile_st
from slm_plc_bench.tasks import Task

FENCE = re.compile(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", re.DOTALL)   # a ```lang ... ``` block


@dataclass
class Verdict:
    """Result of judging one answer."""

    valid: bool                                        # compiles and has the required interface
    passed: bool                                       # also passes every scenario
    stage: str                                         # where it stopped: extract, parse, semantic, interface, simulation, ok
    message: str                                       # detailed explanation, also usable as feedback to the model
    scenarios_passed: int = 0
    scenarios_total: int = 0


def rejudge(record: dict, task: Task) -> dict:
    """A result record judged again by the current verifier. Records without a saved answer are kept as they are."""
    if "answer" not in record:
        return record
    verdict = verify(record["answer"], task)
    return {**record, "valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
            "scenarios_passed": verdict.scenarios_passed, "scenarios_total": verdict.scenarios_total,
            "message": verdict.message}


def extract_code(answer: str) -> str | None:
    """Find the FUNCTION_BLOCK in a model answer, or return None."""
    for block in FENCE.findall(answer):
        if "FUNCTION_BLOCK" in block.upper():
            return block.strip()
    # No fenced block: look for the code directly in the text.
    upper = answer.upper()
    start = upper.find("FUNCTION_BLOCK")
    end = upper.rfind("END_FUNCTION_BLOCK")
    if start != -1 and end != -1:
        return answer[start:end + len("END_FUNCTION_BLOCK")]
    return None


def check_interface(fb, task: Task) -> None:
    """Raise STError if a required input or output is missing or has the wrong type."""
    for section, wanted in (("VAR_INPUT", task.inputs), ("VAR_OUTPUT", task.outputs)):
        for name, typ in wanted.items():
            decl = fb.decls.get(name.upper())          # ST is case-insensitive: the simulator stores names in upper case
            if decl is None or decl.section != section:
                raise STError("interface", f"missing {section} {name} : {typ};")
            if decl.type != typ.upper():
                raise STError("interface", f"{name} must be declared as {typ}, not {decl.type}")


def verify(answer: str, task: Task) -> Verdict:
    """Run the full verification chain on one answer."""
    code = extract_code(answer)
    if code is None:
        return Verdict(False, False, "extract", "no FUNCTION_BLOCK ... END_FUNCTION_BLOCK found in the answer")
    try:
        fb = compile_st(code)
        check_interface(fb, task)
    except STError as error:
        return Verdict(False, False, error.stage, str(error))

    total = len(task.scenarios)
    failures = []
    for scenario in task.scenarios:
        try:
            failure = run_scenario(fb, scenario, task.cycle_ms)
        except STError as error:                       # runtime error, e.g. a division by zero
            failure = f"scenario '{scenario['name']}': {error}"
        if failure is not None:
            failures.append(failure)
    passed = total - len(failures)
    if failures:                                       # valid but wrong: report the first failing scenario
        return Verdict(True, False, "simulation",
                       f"{passed}/{total} scenarios passed. First failure: {failures[0]}", passed, total)
    return Verdict(True, True, "ok", "all scenarios passed", passed, total)
