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


# --- Étape 8 : un exemple résolu dans le prompt (few-shot) ---
# Diagnostic de l'étape 6 : les petits modèles ne CONNAISSENT pas le Structured Text (mots-clés inventés,
# TIME(0), pas de bloc TON). Un exemple montre la syntaxe attendue : déclaration de TON / R_TRIG dans VAR,
# appel avec arguments nommés, lecture de .Q, littéral T#3s, END_FUNCTION_BLOCK final.
# L'exemple ne résout AUCUNE des 5 tâches (pas de contact fermé, pas d'hystérésis, pas de compteur,
# pas de défaut mémorisé, pas de clignotement) ; il en partage seulement la syntaxe.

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

PROMPTS = ("zero-shot", "few-shot")                    # les deux variantes de prompt


def build_messages(spec: str, interface: str, prompt: str = "zero-shot") -> list[dict]:
    """Les messages envoyés au modèle : règles + (exemple résolu) + spécification + interface.

    Séparée de task_messages pour que l'agent (qui lit la tâche via MCP) envoie EXACTEMENT le même prompt."""
    user = (f"{spec}\n\nRequired interface:\n{interface}\n\n"
            "You may add internal variables in a VAR section.")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]   # les règles, toujours en premier
    if prompt == "few-shot":                           # un faux échange déjà « réussi » : question puis bonne réponse
        messages += [{"role": "user", "content": EXAMPLE_SPEC},
                     {"role": "assistant", "content": EXAMPLE_ANSWER}]
    return messages + [{"role": "user", "content": user}]   # puis la vraie tâche


def task_messages(task: Task, prompt: str = "zero-shot") -> list[dict]:
    """Les messages pour une tâche du benchmark."""
    return build_messages(task.spec, interface_text(task), prompt)
