"""Tests de l'agent : routage (sans LangGraph), outils MCP (en mémoire), et graphe complet (si LangGraph est installé)."""

import asyncio                                         # le client MCP est asynchrone
import json

import pytest

from slm_plc_bench.agent import is_accepted, route     # parties pures de l'agent
from slm_plc_bench.llm import Completion, ModelConfig
from slm_plc_bench.tasks import load_tasks
from pathlib import Path

TASKS = {t.id: t for t in load_tasks(Path(__file__).parent.parent / "tasks")}
TANK = TASKS["02_tank_fill"]
MUTANT = sorted((Path(__file__).parent.parent / "tasks" / "02_tank_fill" / "mutants").glob("*.st"))[0].read_text()
LOCAL = ModelConfig("fake-local", "x", "url")
CLOUD = ModelConfig("fake-cloud", "x", "url", price_in_per_mtok=1.0, price_out_per_mtok=1.0)


def state(**kw):
    base = {"accepted": False, "model": "local", "local_attempts": 1}
    return {**base, **kw}


def test_route_decisions():
    assert route(state(accepted=True), 1, True) == "done"           # accepté : fin
    assert route(state(), 2, True) == "repair"                      # essais locaux restants
    assert route(state(), 1, True) == "escalate"                    # plus d'essai local : cloud
    assert route(state(), 1, False) == "done"                       # pas de cloud : fin
    assert route(state(model="cloud"), 1, True) == "done"           # le cloud a échoué : fin (pas de boucle)


def test_trigger_decision():
    assert is_accepted({"passed": True}, "tests") and not is_accepted({"passed": False, "ok": True}, "tests")
    assert is_accepted({"ok": True, "passed": False}, "compiler")   # le compilateur ne voit pas la logique


def run(coro):
    return asyncio.run(coro)


def call_tool(name, args):
    from mcp import Client
    from slm_plc_bench.mcp_server import server

    async def go():
        async with Client(server) as client:
            return json.loads((await client.call_tool(name, args)).content[0].text)
    return run(go())


def test_mcp_check_code_matches_the_benchmark_judge():
    ok = call_tool("check_code", {"task_id": TANK.id, "code": TANK.reference})
    assert ok["passed"] and ok["scenarios_passed"] == ok["scenarios_total"]
    wrong = call_tool("check_code", {"task_id": TANK.id, "code": MUTANT})
    assert wrong["valid"] and not wrong["passed"] and wrong["stage"] == "simulation"


def test_mcp_compile_code_does_not_run_scenarios():
    assert call_tool("compile_code", {"task_id": TANK.id, "code": MUTANT})["ok"]   # faux mais compile
    assert not call_tool("compile_code", {"task_id": TANK.id, "code": "nothing"})["ok"]


def test_mcp_unknown_task_is_a_readable_error():
    assert "unknown task" in call_tool("get_task", {"task_id": "nope"})["error"]


def fake_call(local_answer, cloud_answer):
    """Faux modèles : le local et le cloud récitent une réponse fixe."""
    def call(cfg, messages, temperature=0.0):
        text = local_answer if cfg is LOCAL else cloud_answer
        return Completion(f"```st\n{text}\n```", 10, 5, 1.0, cost_usd=0.01 if cfg is CLOUD else 0.0)
    return call


def run_agent(trigger, local_answer, cloud_answer):
    pytest.importorskip("langgraph")                   # le graphe a besoin de LangGraph (installé en CI)
    from mcp import Client
    from slm_plc_bench.agent import build_graph, run_task
    from slm_plc_bench.mcp_server import server

    async def go():
        async with Client(server) as client:
            graph = build_graph(client, LOCAL, CLOUD, trigger, 1, call=fake_call(local_answer, cloud_answer))
            return await run_task(client, graph, TANK.id)
    return run(go())


def test_agent_escalates_wrong_local_code_with_tests_trigger():
    record = run_agent("tests", MUTANT, TANK.reference)
    assert record["escalated"] and record["passed"] and not record["silent_failure"]
    assert record["trace"][0] == "generate:fake-local" and "escalate" in record["trace"]
    assert record["cost_usd"] == 0.01                  # seul l'appel cloud est payant


def test_agent_keeps_correct_local_code():
    record = run_agent("tests", TANK.reference, MUTANT)
    assert record["passed"] and not record["escalated"] and record["cost_usd"] == 0.0


def test_agent_with_compiler_trigger_lets_wrong_code_through():
    record = run_agent("compiler", MUTANT, TANK.reference)
    assert not record["escalated"] and not record["passed"] and record["silent_failure"]
