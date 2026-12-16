"""Second judge: rules taken from the task specifications, checked at every scan on random input sequences.

The scenarios of a task only check outputs at the end of each step, along a few hand-written input
sequences. A program can pass them and still break the specification elsewhere. Here every rule stated
in a spec is written as a condition on the trace (inputs and outputs after each scan) and checked on
many random sequences. Rules cover only what the specification states; situations it leaves open
(two buttons changing in the same scan, a reset held while a fault occurs) are skipped.

Rules exist for 11 of the 15 tasks; the four others (09, 10, 11, 13) have none yet.
"""

import random

from slm_plc_bench.st.runtime import Simulator
from slm_plc_bench.tasks import Task

TOL = 3                                                # scans: the specs accept "a few scan cycles" of timing deviation
DURATIONS = [1, 1, 2, 3, 5, 10, 20, 50, 100, 200, 400, 700]   # scans an input setting is held


def random_sequences(task: Task, n: int = 60, segments: int = 14, seed: int = 1) -> list:
    """Plausible random inputs: each BOOL toggles with probability 0.4 per segment, parameters
    (INT, DINT) keep one value per sequence, REAL inputs take values around the task's thresholds."""
    rng = random.Random(f"{seed}:{task.id}")
    values: dict[str, set] = {}
    for scenario in task.scenarios:                    # parameter values the task itself uses
        for step in scenario["steps"]:
            for name, value in step.get("set", {}).items():
                values.setdefault(name, set()).add(value)
    sequences = []
    for _ in range(n):
        state = {name: rng.choice(sorted(values[name])) for name, typ in task.inputs.items()
                 if typ in ("INT", "DINT") and name in values}
        state.update({name: False for name, typ in task.inputs.items() if typ == "BOOL"})
        steps = []
        for _ in range(segments):
            for name, typ in task.inputs.items():
                if typ == "BOOL" and rng.random() < 0.4:
                    state[name] = not state[name]
                elif typ == "REAL":
                    state[name] = rng.choice([0.0, 50.0, 80.0, 84.0, 85.0, 86.0, 87.0, 89.0, 95.0])
            steps.append((dict(state), rng.choice(DURATIONS)))
        sequences.append(steps)
    return sequences


def scenario_steps(task: Task, scenario: dict) -> list:
    """A scenario as (inputs, number of scans) steps, the format of random_sequences."""
    return [(step.get("set", {}),
             max(1, step["for_ms"] // task.cycle_ms) if "for_ms" in step else step.get("cycles", 1))
            for step in scenario["steps"]]


def trace(fb, task: Task, steps: list) -> list:
    """Run (inputs, number of scans) steps from power-up; return (inputs, outputs) after every scan."""
    sim = Simulator(fb, cycle_ms=task.cycle_ms)
    inputs, out = {}, []
    for setting, scans in steps:
        inputs.update(setting)
        sim.set_inputs(inputs)
        for _ in range(scans):
            sim.scan()
            out.append((dict(inputs), {name: sim.read(name) for name in task.outputs}))
    return out


# Helpers on a trace: tr[t] = (inputs, outputs) after scan t.

def rose(tr, t, name, side=0):
    """name went FALSE -> TRUE at scan t (side 0: input, 1: output)."""
    return t > 0 and tr[t][side][name] and not tr[t - 1][side][name]


def fell(tr, t, name, side=1):
    return t > 0 and not tr[t][side][name] and tr[t - 1][side][name]


def recent(tr, t, condition, scans=1):
    """condition(inputs) held at some scan of [t - scans, t]."""
    return any(condition(tr[j][0]) for j in range(max(0, t - scans), t + 1))


def held(tr, t, condition, scans):
    """condition(inputs, outputs) held at every scan of (t - scans, t]."""
    return t + 1 >= scans and all(condition(*tr[j]) for j in range(t - scans + 1, t + 1))


def note(found, rule, t):
    found.setdefault(rule, t)                          # keep the first scan where the rule broke


def motor_rules(tr, found, out, stopped):
    """Start / stop latch: stop conditions win, and the output only switches on with Start."""
    for t, (i, o) in enumerate(tr):
        if stopped(i) and o[out]:
            note(found, "stop has priority", t)
        if rose(tr, t, out, 1) and not recent(tr, t, lambda x: x["Start"]):
            note(found, "switches on without Start", t)


def r01(tr, found):
    stopped = lambda i: (not i["Stop"]) or i["EStop"]  # Stop is normally closed: FALSE while pressed
    motor_rules(tr, found, "Motor", stopped)
    for t in range(1, len(tr)):
        if tr[t - 1][1]["Motor"] and not tr[t][1]["Motor"] and not stopped(tr[t][0]):
            note(found, "does not stay on", t)


def r02(tr, found):
    for t, (i, o) in enumerate(tr):
        if i["LevelHigh"] and o["Pump"]:
            note(found, "pump on above the high sensor", t)
        if not i["Enable"] and o["Pump"]:
            note(found, "pump on while disabled", t)
        if i["Enable"] and not i["LevelLow"] and not i["LevelHigh"] and not o["Pump"]:
            note(found, "pump off below the low sensor", t)
        if (t > 0 and i["Enable"] and tr[t - 1][0]["Enable"] and i["LevelLow"] and not i["LevelHigh"]
                and o["Pump"] != tr[t - 1][1]["Pump"]):
            note(found, "pump state changes between the sensors", t)


def r03(tr, found):
    for t, (i, o) in enumerate(tr):
        if o["BatchDone"] != (i["Target"] > 0 and o["Count"] >= i["Target"]):
            note(found, "BatchDone wrong", t)
        if t == 0 or (i["Reset"] and i["Sensor"]) or (tr[t - 1][0]["Reset"] and i["Sensor"]):
            continue                                   # power-up, and a part in front of the sensor during a reset
        before = tr[t - 1][1]["Count"]
        if i["Reset"] and o["Count"] != 0:
            note(found, "Reset does not clear Count", t)
        elif not i["Reset"] and rose(tr, t, "Sensor") and o["Count"] != before + 1:
            note(found, "a part is not counted once", t)
        elif not i["Reset"] and not rose(tr, t, "Sensor") and o["Count"] != before:
            note(found, "counts without a part", t)


def r04(tr, found):
    stopped = lambda i: (not i["Stop"]) or i["EStop"]
    motor_rules(tr, found, "Motor", stopped)
    no_feedback = lambda i, o: o["Motor"] and not i["Feedback"]
    for t, (i, o) in enumerate(tr):
        if o["Fault"] and o["Motor"]:
            note(found, "runs during a fault", t)
        reset_seen = recent(tr, t, lambda x: x["Reset"], 600)   # a reset held while the fault occurs is not specified
        if (t > 0 and tr[t - 1][1]["Motor"] and not o["Motor"] and not stopped(i) and not o["Fault"]
                and not reset_seen):
            note(found, "does not stay on", t)
        if rose(tr, t, "Fault", 1) and not held(tr, t - 1, no_feedback, 500 - TOL):
            note(found, "fault before 5 s without feedback", t)
        if held(tr, t, lambda x, y: no_feedback(x, y) and not x["Reset"], 500 + TOL) and not o["Fault"]:
            note(found, "no fault after 5 s without feedback", t)
        if fell(tr, t, "Fault") and not recent(tr, t, lambda x: x["Reset"]):
            note(found, "fault not latched until Reset", t)


def r05(tr, found):
    phase = None                                       # current lamp state and how long it has lasted
    for t, (i, o) in enumerate(tr):
        if not i["Enable"]:
            if o["Lamp"]:
                note(found, "lamp on while disabled", t)
            phase = None
            continue
        if phase is None:                              # Enable has just become TRUE
            if not o["Lamp"]:
                note(found, "first phase is not ON", t)
            phase, length, first = o["Lamp"], 1, True
            continue
        if o["Lamp"] == phase:
            length += 1
        else:
            if (not first or phase) and abs(length - 50) > TOL:
                note(found, "phase is not 500 ms", t)
            phase, length, first = o["Lamp"], 1, False
        if length > 50 + TOL:
            note(found, "phase is not 500 ms", t)


def r06(tr, found):
    armed, first, second, failed, over, released, long_release = False, None, None, False, False, 0, False
    for t, (i, o) in enumerate(tr):
        left, right = i["Left"], i["Right"]
        if o["Press"] and not (left and right):
            note(found, "press without both hands", t)
        if not left and not right:                     # both released: a new stroke may start
            armed, first, second, failed, over = True, None, None, False, False
            released += 1
        else:
            if first is None:
                long_release = released > TOL          # a release of a scan or two may be ignored
            released = 0
            first = t if first is None else first      # first button of this attempt
            if left and right and second is None:
                second = t                             # second button
            if second is not None and not (left and right):
                over = True                            # a hand left: this attempt is finished
            if second is None and t - first > 50 + TOL:
                failed = True                          # second hand too late
        if fell(tr, t, "Press"):
            armed = False
        if rose(tr, t, "Press", 1):
            if not armed or failed or over:
                note(found, "new stroke without releasing both hands", t)
            elif second is None or second - first > 50 + TOL:
                note(found, "second hand later than 500 ms accepted", t)
        if (armed and long_release and not failed and not over and left and right and second is not None
                and second - first <= 50 - TOL and t - second >= TOL and not o["Press"]
                and not any(fell(tr, j, "Press") for j in range(second, t + 1))):
            note(found, "valid two-hand press refused", t)


def r07(tr, found):
    for t, (i, o) in enumerate(tr):
        if t == 0:
            continue                                   # a fault already present at power-up is not specified
        ack, raised = rose(tr, t, "Ack"), rose(tr, t, "Fault")
        if i["Fault"] and not o["Light"]:
            note(found, "light off during a fault", t)
        if o["Horn"] and not o["Light"]:
            note(found, "horn without light", t)
        if raised and not ack and not o["Horn"]:
            note(found, "a new fault does not raise the horn", t)
        if fell(tr, t, "Horn") and not ack:
            note(found, "horn stops without an Ack press", t)
        if ack and not raised and o["Horn"]:
            note(found, "an Ack press does not silence the horn", t)
        if not i["Fault"] and not o["Horn"] and o["Light"]:
            note(found, "light stays on after ack and end of fault", t)


def r08(tr, found):
    for t, (i, o) in enumerate(tr):
        if o["Star"] and o["Delta"]:
            note(found, "star and delta together", t)
        if i["Stop"] and (o["Main"] or o["Star"] or o["Delta"]):
            note(found, "stop does not switch everything off", t)
        if rose(tr, t, "Delta", 1) and not held(tr, t - 1, lambda x, y: y["Main"] and not y["Star"], 20 - TOL):
            note(found, "no 200 ms changeover pause", t)
        if fell(tr, t, "Star") and not i["Stop"] and not held(tr, t - 1, lambda x, y: y["Star"], 500 - TOL):
            note(found, "star shorter than 5 s", t)
        if held(tr, t, lambda x, y: y["Star"], 500 + TOL):
            note(found, "star longer than 5 s", t)
        if t > 0 and o["Star"] and tr[t - 1][1]["Delta"]:
            note(found, "a start while running restarts the sequence", t)


def r12(tr, found):
    for t, (i, o) in enumerate(tr):
        if t > 0 and o["Clean"] != tr[t - 1][1]["Clean"]:
            if not held(tr, t, lambda x, y: x["Raw"] == o["Clean"], 10 - TOL):
                note(found, "changes before Raw is stable for 100 ms", t)
        if held(tr, t, lambda x, y: x["Raw"] == i["Raw"], 10 + TOL) and o["Clean"] != i["Raw"]:
            note(found, "does not follow Raw stable for 100 ms", t)


def r14(tr, found):
    running, counted = 0, 0                            # scans of the current run, seconds of finished runs
    for t, (i, o) in enumerate(tr):
        if o["ServiceDue"] != (i["LimitSeconds"] > 0 and o["RunSeconds"] >= i["LimitSeconds"]):
            note(found, "ServiceDue wrong", t)
        if i["ResetService"]:
            running, counted = 0, 0
            if o["RunSeconds"] != 0 and t > 0 and tr[t - 1][0]["ResetService"] and tr[t - 1][1]["RunSeconds"] != 0:
                note(found, "a held ResetService does not keep RunSeconds at 0", t)
            continue
        if i["Running"]:
            running += 1
        elif running:
            counted += running // 100                  # a partial second before a stop may be lost
            running = 0
        upper = counted + running // 100 + 2
        lower = counted + max(0, (running - TOL * max(1, running // 100)) // 100) - 1
        if not lower <= o["RunSeconds"] <= upper:
            note(found, "RunSeconds is not the complete seconds of running", t)
        if t > 0 and not i["Running"] and o["RunSeconds"] > tr[t - 1][1]["RunSeconds"]:
            note(found, "counts while stopped", t)


def r15(tr, found):
    motor_rules(tr, found, "Machine", lambda i: i["Stop"])
    for t, (i, o) in enumerate(tr):
        if not i["DoorClosed"] and o["Machine"]:
            note(found, "runs with the door open", t)
        if o["DoorFault"] and o["Machine"]:
            note(found, "runs during a door fault", t)
        if t == 0:
            continue
        was_on = tr[t - 1][1]["Machine"]
        if was_on and not i["DoorClosed"] and not i["Stop"] and not o["DoorFault"]:
            note(found, "door opened while running sets no fault", t)   # a Stop in the same scan is not specified
        if rose(tr, t, "DoorFault", 1) and not (was_on and not i["DoorClosed"]):
            note(found, "fault without the door opened while running", t)
        if fell(tr, t, "DoorFault") and not (recent(tr, t, lambda x: x["Reset"]) and i["DoorClosed"]):
            note(found, "fault cleared without Reset and closed door", t)
        if was_on and not o["Machine"] and not i["Stop"] and i["DoorClosed"] and not o["DoorFault"]:
            note(found, "does not stay on", t)


RULES = {"01": r01, "02": r02, "03": r03, "04": r04, "05": r05, "06": r06, "07": r07, "08": r08,
         "12": r12, "14": r14, "15": r15}


def violations(fb, task: Task, n: int = 60, seed: int = 1) -> dict:
    """Broken rules of a compiled function block: rule -> (sequence, first scan, trace).
    Checked on n random sequences plus the task's own scenarios; {} if the task has no rules."""
    rule_set = RULES.get(task.id[:2])
    if rule_set is None:
        return {}
    broken = {}
    for k, steps in enumerate(random_sequences(task, n, seed=seed) + [scenario_steps(task, s) for s in task.scenarios]):
        tr = trace(fb, task, steps)
        found = {}
        rule_set(tr, found)
        for rule, t in found.items():
            broken.setdefault(rule, (k, t, tr))
    return broken
