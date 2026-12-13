"""Prompts sent to the models. They are identical for every model, so the comparison stays fair."""

from slm_plc_bench.tasks import Task

SYSTEM_PROMPT = """You are an expert PLC programmer. You write IEC 61131-3 Structured Text.
Rules:
- Answer with exactly one FUNCTION_BLOCK inside a single ```st code block, and nothing else.
- The code must be complete: it starts with FUNCTION_BLOCK and ends with END_FUNCTION_BLOCK.
- Use exactly the required interface (names and types of VAR_INPUT and VAR_OUTPUT).
- Allowed types: BOOL, INT, DINT, REAL, TIME. Allowed standard function blocks, declared in VAR:
  TON (inputs IN, PT; outputs Q, ET) and R_TRIG (input CLK; output Q).
- Allowed statements: assignment with :=, IF / ELSIF / ELSE / END_IF, calls of TON / R_TRIG with named arguments.
- No WHILE, FOR, REPEAT or CASE: the code runs once per PLC scan cycle and must never block."""


def interface_text(task: Task) -> str:
    """The required interface, written as Structured Text."""
    inputs = "\n".join(f"    {name} : {typ};" for name, typ in task.inputs.items())
    outputs = "\n".join(f"    {name} : {typ};" for name, typ in task.outputs.items())
    return f"FUNCTION_BLOCK {task.fb_name}\nVAR_INPUT\n{inputs}\nEND_VAR\nVAR_OUTPUT\n{outputs}\nEND_VAR"


# Few-shot variant: one solved example before the task.
# Error analysis showed that small models do not know Structured Text (invented keywords, TIME(0),
# no TON block). The example shows the expected syntax: TON / R_TRIG declared in VAR, calls with
# named arguments, reading .Q, a T#3s literal and the final END_FUNCTION_BLOCK. It solves none of
# the benchmark tasks; a test checks that it does not reuse any of their function block names.

EXAMPLE_SPEC = """Write a function block for a conveyor that runs for a fixed time.

- When `Button` is pressed (rising edge), `Conveyor` switches on, unless `Cancel` is TRUE.
- `Conveyor` switches off automatically after running for 3 seconds, or immediately when `Cancel` is TRUE.
- Do not block the scan cycle: use timer function blocks.

Required interface:
FUNCTION_BLOCK FB_TimedConveyor
VAR_INPUT
    Button : BOOL;
    Cancel : BOOL;
END_VAR
VAR_OUTPUT
    Conveyor : BOOL;
END_VAR

You may add internal variables in a VAR section."""

EXAMPLE_ANSWER = """```st
FUNCTION_BLOCK FB_TimedConveyor
VAR_INPUT
    Button : BOOL;      (* push button *)
    Cancel : BOOL;      (* TRUE = cancel the run *)
END_VAR
VAR_OUTPUT
    Conveyor : BOOL;
END_VAR
VAR
    ButtonEdge : R_TRIG;   (* detects the moment Button is pressed *)
    RunTimer : TON;        (* measures how long the conveyor has been running *)
END_VAR

ButtonEdge(CLK := Button);
IF ButtonEdge.Q AND NOT Cancel THEN
    Conveyor := TRUE;
END_IF;

RunTimer(IN := Conveyor, PT := T#3s);
IF RunTimer.Q OR Cancel THEN
    Conveyor := FALSE;
END_IF;
END_FUNCTION_BLOCK
```"""

PROMPTS = ("zero-shot", "few-shot")


def user_message(spec: str, interface: str) -> str:
    """The request for one task: specification, then the required interface."""
    return (f"{spec}\n\nRequired interface:\n{interface}\n\n"
            "You may add internal variables in a VAR section.")


def build_messages(spec: str, interface: str, prompt: str = "zero-shot", examples: list[Task] = ()) -> list[dict]:
    """Messages sent to a model: rules, optional solved examples, then specification and interface.

    `examples` are benchmark tasks shown with their verified code before the request (the "rag" and
    "random" prompts, see rag.py). Kept separate from task_messages so that the agent, which reads
    tasks through MCP, sends exactly the same prompt as the benchmark."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if prompt == "few-shot":                           # a previous exchange, already solved: question then answer
        messages += [{"role": "user", "content": EXAMPLE_SPEC},
                     {"role": "assistant", "content": EXAMPLE_ANSWER}]
    for example in examples:                           # same form: the example's request, then its verified code
        messages += [{"role": "user", "content": user_message(example.spec, interface_text(example))},
                     {"role": "assistant", "content": f"```st\n{example.reference.strip()}\n```"}]
    return messages + [{"role": "user", "content": user_message(spec, interface)}]


def task_messages(task: Task, prompt: str = "zero-shot", examples: list[Task] = ()) -> list[dict]:
    """Messages for one benchmark task."""
    return build_messages(task.spec, interface_text(task), prompt, examples)
