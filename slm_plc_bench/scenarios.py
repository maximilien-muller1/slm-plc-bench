"""Run a task's test scenarios on the simulator."""

import math

from slm_plc_bench.st import Simulator


def same(expected, actual) -> bool:
    """Compare two values; REAL values are compared with a tolerance."""
    if isinstance(expected, float) or isinstance(actual, float):
        return math.isclose(float(expected), float(actual), rel_tol=1e-6, abs_tol=1e-9)
    return expected == actual


def run_scenario(fb, scenario: dict, cycle_ms: int = 10) -> str | None:
    """Return None if the scenario passes, otherwise a message describing the first failure.

    Each step sets some inputs (the others keep their previous value), runs a number of scan
    cycles (`cycles`, or `for_ms` converted to cycles) and then checks the expected outputs.
    """
    sim = Simulator(fb, cycle_ms=cycle_ms)             # a fresh instance: every scenario starts from power-up
    inputs = {}
    for index, step in enumerate(scenario["steps"], start=1):
        inputs.update(step.get("set", {}))
        sim.set_inputs(inputs)
        if "for_ms" in step:
            cycles = max(1, step["for_ms"] // cycle_ms)
        else:
            cycles = step.get("cycles", 1)
        for _ in range(cycles):
            sim.scan()
        for name, expected in step.get("expect", {}).items():
            actual = sim.read(name)
            if not same(expected, actual):
                return (f"scenario '{scenario['name']}', step {index}: "
                        f"expected {name} = {expected}, got {actual} (inputs: {inputs})")
    return None
