"""Les prompts envoyés aux modèles. Identiques pour tous les modèles : la comparaison reste équitable."""

from slm_plc_bench.tasks import Task                   # la description d'une tâche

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
    """L'interface demandée, écrite comme du Structured Text."""
    inputs = "\n".join(f"    {name} : {typ};" for name, typ in task.inputs.items())     # une ligne par entrée
    outputs = "\n".join(f"    {name} : {typ};" for name, typ in task.outputs.items())   # une ligne par sortie
    return f"FUNCTION_BLOCK {task.fb_name}\nVAR_INPUT\n{inputs}\nEND_VAR\nVAR_OUTPUT\n{outputs}\nEND_VAR"


def task_messages(task: Task) -> list[dict]:
    """Les messages envoyés au modèle pour une tâche : règles + spécification + interface."""
    user = (f"{task.spec}\n\nRequired interface:\n{interface_text(task)}\n\n"
            "You may add internal variables in a VAR section.")
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
