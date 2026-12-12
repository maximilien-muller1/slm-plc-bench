"""Le vérificateur exposé comme serveur MCP (Model Context Protocol).

MCP est un protocole standard pour donner des OUTILS à un assistant IA : n'importe quel client MCP
(l'agent LangGraph de ce projet, Claude Desktop, un IDE...) peut lister les tâches, lire une spécification
et faire vérifier du Structured Text, sans connaître le code Python qui est derrière.

Lancement (transport stdio, celui qu'utilisent les clients locaux) :
    python -m slm_plc_bench.mcp_server
"""

from pathlib import Path                               # chemin du dossier tasks/

try:                                                   # SDK MCP 2.x : la classe s'appelle MCPServer
    from mcp.server.mcpserver import MCPServer
except ImportError:                                    # SDK MCP 1.x : même API sous le nom FastMCP
    from mcp.server.fastmcp import FastMCP as MCPServer

from slm_plc_bench.prompts import interface_text       # l'interface écrite en Structured Text
from slm_plc_bench.st import STError, compile_st       # le compilateur du simulateur
from slm_plc_bench.tasks import load_tasks             # les tâches du benchmark
from slm_plc_bench.verify import check_interface, extract_code, verify   # le juge complet

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"   # indépendant du dossier courant du client
TASKS = {t.id: t for t in load_tasks(TASKS_DIR)}       # id -> tâche, chargées une seule fois

server = MCPServer("slm-plc-bench",
                   instructions="Tools to read IEC 61131-3 Structured Text tasks and check candidate code "
                                "by compilation and cycle-by-cycle simulation.")


def _unknown(task_id: str) -> dict:
    """Réponse d'erreur lisible par le client, plutôt qu'une exception (le format des erreurs varie selon les versions du SDK)."""
    return {"error": f"unknown task '{task_id}'. Known tasks: {', '.join(sorted(TASKS))}"}


@server.tool()
def list_tasks() -> dict:
    """List the benchmark tasks (id, difficulty, function block name)."""
    return {"tasks": [{"id": t.id, "difficulty": t.difficulty, "fb_name": t.fb_name} for t in TASKS.values()]}


@server.tool()
def get_task(task_id: str) -> dict:
    """Return the natural-language specification and the required interface of a task."""
    if task_id not in TASKS:
        return _unknown(task_id)
    task = TASKS[task_id]
    return {"id": task.id, "spec": task.spec, "interface": interface_text(task)}


@server.tool()
def compile_code(task_id: str, code: str) -> dict:
    """Compile Structured Text and check the required interface, WITHOUT running the test scenarios.

    This is the check available in practice for any new request (no tests needed)."""
    if task_id not in TASKS:
        return _unknown(task_id)
    task = TASKS[task_id]
    extracted = extract_code(code)                     # accepte du code brut ou une réponse avec ```st
    if extracted is None:
        return {"ok": False, "stage": "extract", "message": "no FUNCTION_BLOCK ... END_FUNCTION_BLOCK found"}
    try:
        check_interface(compile_st(extracted), task)   # lexer + parser + types + interface
    except STError as error:
        return {"ok": False, "stage": error.stage, "message": str(error)}
    return {"ok": True, "stage": "ok", "message": "compiles and has the required interface"}


@server.tool()
def check_code(task_id: str, code: str) -> dict:
    """Compile Structured Text AND run the task's test scenarios on the simulator (full verification)."""
    if task_id not in TASKS:
        return _unknown(task_id)
    verdict = verify(code, TASKS[task_id])             # le même juge que le benchmark
    return {"valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
            "message": verdict.message, "scenarios_passed": verdict.scenarios_passed,
            "scenarios_total": verdict.scenarios_total}


if __name__ == "__main__":
    server.run()                                       # stdio par défaut
