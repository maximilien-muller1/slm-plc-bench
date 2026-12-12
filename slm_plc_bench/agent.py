"""LangGraph agent: a local model writes the code, the verifier (called as an MCP tool) judges it,
and the agent repairs or escalates to a cloud model depending on the result.

This is the cascade of `cascade.py`, run for real as a state graph:

    generate --> verify --> accepted? -----------------------> END
                   |
                   +-- local attempts left --> repair ----> generate (same model, with the error)
                   +-- otherwise ------------> escalate --> generate (cloud model, initial prompt)

Two triggers decide whether an answer is accepted:
- "tests": the MCP tool check_code (compilation and scenarios);
- "compiler": the MCP tool compile_code (compilation only), realistic but it lets wrong code through.
"""

import asyncio
import json
from types import SimpleNamespace
from typing import TypedDict

from slm_plc_bench.experiment import feedback_message
from slm_plc_bench.llm import ModelConfig, call_model

TOOLS = {"tests": "check_code", "compiler": "compile_code"}   # trigger -> MCP tool that decides


class AgentState(TypedDict, total=False):
    """State passed between the nodes of the graph."""
    task_id: str
    cloud_messages: list[dict]                         # initial prompt for the cloud model (zero-shot)
    messages: list[dict]                               # current conversation
    model: str                                         # "local" or "cloud"
    answer: str                                        # latest answer
    check: dict                                        # latest MCP tool result
    accepted: bool
    local_attempts: int
    escalated: bool
    cost_usd: float                                    # totals over all calls
    latency_s: float
    trace: list[str]                                   # path taken through the graph, for analysis


def tool_result(result) -> dict:
    """The JSON dict returned by an MCP tool (first text block of the result)."""
    return json.loads(result.content[0].text)


def is_accepted(check: dict, trigger: str) -> bool:
    """The trigger's decision, from the tool result."""
    return bool(check.get("passed") if trigger == "tests" else check.get("ok"))


def route(state: AgentState, max_local_attempts: int, has_cloud: bool) -> str:
    """After verify: stop, repair locally or escalate. A pure function, testable without LangGraph."""
    if state["accepted"]:
        return "done"
    if state["model"] == "local" and state["local_attempts"] < max_local_attempts:
        return "repair"
    if state["model"] == "local" and has_cloud:
        return "escalate"
    return "done"                                      # a failed cloud answer ends the run: no endless loop


def build_graph(client, local: ModelConfig, cloud: ModelConfig | None, trigger: str = "tests",
                max_local_attempts: int = 1, call=call_model):
    """Build and compile the graph.

    client: an open MCP client session; call: the model-calling function (replaced by a fake in tests).
    """
    from langgraph.graph import END, START, StateGraph   # imported here so the rest of the module works without LangGraph

    async def generate(state: AgentState) -> dict:
        cfg = local if state["model"] == "local" else cloud
        completion = await asyncio.to_thread(call, cfg, state["messages"], 0.0)   # blocking call, run in a thread
        return {
            "answer": completion.text,
            "cost_usd": state["cost_usd"] + completion.cost_usd,
            "latency_s": state["latency_s"] + completion.latency_s,
            "local_attempts": state["local_attempts"] + (state["model"] == "local"),
            "trace": state["trace"] + [f"generate:{cfg.name}"],
        }

    async def verify(state: AgentState) -> dict:
        tool = TOOLS[trigger]
        check = tool_result(await client.call_tool(tool, {"task_id": state["task_id"], "code": state["answer"]}))
        return {"check": check, "accepted": is_accepted(check, trigger),
                "trace": state["trace"] + [f"{tool}:{check.get('stage')}"]}

    def repair(state: AgentState) -> dict:
        verdict = SimpleNamespace(stage=state["check"]["stage"], message=state["check"]["message"])
        return {"messages": state["messages"] + [
            {"role": "assistant", "content": state["answer"]},
            {"role": "user", "content": feedback_message(verdict, "full")},
        ], "trace": state["trace"] + ["repair"]}

    def escalate(state: AgentState) -> dict:
        return {"model": "cloud", "messages": state["cloud_messages"], "escalated": True,
                "trace": state["trace"] + ["escalate"]}

    graph = StateGraph(AgentState)
    graph.add_node("generate", generate)
    graph.add_node("verify", verify)
    graph.add_node("repair", repair)
    graph.add_node("escalate", escalate)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "verify")
    graph.add_conditional_edges("verify", lambda s: route(s, max_local_attempts, cloud is not None),
                                {"done": END, "repair": "repair", "escalate": "escalate"})
    graph.add_edge("repair", "generate")
    graph.add_edge("escalate", "generate")
    return graph.compile()


async def run_task(client, graph, task_id: str, local_prompt: str = "zero-shot") -> dict:
    """One task end to end: read it through MCP, run the graph, then fully check the final answer."""
    from slm_plc_bench.prompts import build_messages

    task = tool_result(await client.call_tool("get_task", {"task_id": task_id}))
    state = await graph.ainvoke({
        "task_id": task_id,
        "messages": build_messages(task["spec"], task["interface"], local_prompt),
        "cloud_messages": build_messages(task["spec"], task["interface"], "zero-shot"),
        "model": "local", "local_attempts": 0, "escalated": False,
        "cost_usd": 0.0, "latency_s": 0.0, "trace": [],
    }, config={"recursion_limit": 50})
    # "passed" is always the full check, even when the trigger was the compiler only.
    final = tool_result(await client.call_tool("check_code", {"task_id": task_id, "code": state["answer"]}))
    return {
        "task": task_id, "passed": final["passed"], "valid": final["valid"], "stage": final["stage"],
        "message": final["message"], "accepted": state["accepted"], "escalated": state["escalated"],
        "silent_failure": state["accepted"] and not final["passed"],
        "local_attempts": state["local_attempts"], "cost_usd": state["cost_usd"],
        "latency_s": round(state["latency_s"], 3), "trace": state["trace"], "answer": state["answer"],
    }
