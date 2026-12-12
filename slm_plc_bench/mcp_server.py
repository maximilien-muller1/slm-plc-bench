"""The verifier exposed as an MCP (Model Context Protocol) server.

MCP is a standard way to give tools to an AI assistant: any MCP client (the LangGraph agent of
this project, Claude Desktop, an IDE...) can list the tasks, read a specification and have
Structured Text checked, without knowing the Python code behind it.

Run it with the stdio transport used by local clients:
    python -m slm_plc_bench.mcp_server
"""

from pathlib import Path

try:                                                   # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer
except ImportError:                                    # SDK 1.x: same API under the name FastMCP
    from mcp.server.fastmcp import FastMCP as MCPServer

from slm_plc_bench.prompts import interface_text
from slm_plc_bench.st import STError, compile_st
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import check_interface, extract_code, verify

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"   # independent of the client's working directory
TASKS = {t.id: t for t in load_tasks(TASKS_DIR)}

server = MCPServer("slm-plc-bench",
                   instructions="Tools to read IEC 61131-3 Structured Text tasks and check candidate code "
                                "by compilation and cycle-by-cycle simulation.")


def _unknown(task_id: str) -> dict:
    """A readable error for the client; returned rather than raised, since error formats differ between SDK versions."""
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
    extracted = extract_code(code)                     # accepts raw code or an answer with a ```st block
    if extracted is None:
        return {"ok": False, "stage": "extract", "message": "no FUNCTION_BLOCK ... END_FUNCTION_BLOCK found"}
    try:
        check_interface(compile_st(extracted), task)
    except STError as error:
        return {"ok": False, "stage": error.stage, "message": str(error)}
    return {"ok": True, "stage": "ok", "message": "compiles and has the required interface"}


@server.tool()
def check_code(task_id: str, code: str) -> dict:
    """Compile Structured Text AND run the task's test scenarios on the simulator (full verification)."""
    if task_id not in TASKS:
        return _unknown(task_id)
    verdict = verify(code, TASKS[task_id])             # the same judge as the benchmark
    return {"valid": verdict.valid, "passed": verdict.passed, "stage": verdict.stage,
            "message": verdict.message, "scenarios_passed": verdict.scenarios_passed,
            "scenarios_total": verdict.scenarios_total}


if __name__ == "__main__":
    server.run()
