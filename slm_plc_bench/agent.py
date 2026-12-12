"""Agent LangGraph : un modèle local génère le code, le vérificateur (appelé comme outil MCP) le juge,
et l'agent corrige ou escalade vers un modèle cloud selon le résultat.

C'est la cascade de l'étape 7, mais exécutée pour de vrai, sous forme de graphe d'états :

    generate ──► verify ──► accepté ? ──────────────► FIN
                   │
                   ├─ essais locaux restants ──► repair ──► generate (même modèle, avec le retour d'erreur)
                   └─ sinon ───────────────────► escalate ─► generate (modèle cloud, prompt de départ)

Deux déclencheurs, comme à l'étape 7 :
- "tests"    : l'outil MCP check_code (compilation + scénarios) décide ;
- "compiler" : l'outil MCP compile_code (compilation seule) décide, ce qui est réaliste mais laisse passer du code faux.
"""

import asyncio                                         # les appels MCP sont asynchrones
import json                                            # les outils MCP renvoient du JSON
from types import SimpleNamespace                      # pour réutiliser feedback_message avec un dict
from typing import TypedDict

from slm_plc_bench.experiment import feedback_message  # le même retour d'erreur que la boucle de correction
from slm_plc_bench.llm import ModelConfig, call_model  # appel d'un modèle (local ou cloud)

TOOLS = {"tests": "check_code", "compiler": "compile_code"}   # déclencheur -> outil MCP qui décide


class AgentState(TypedDict, total=False):
    """L'état qui circule entre les nœuds du graphe."""
    task_id: str
    cloud_messages: list[dict]                         # prompt de départ pour le cloud (zero-shot, comme à l'étape 7)
    messages: list[dict]                               # conversation en cours
    model: str                                         # "local" ou "cloud"
    answer: str                                        # dernière réponse du modèle
    check: dict                                        # dernier résultat de l'outil MCP
    accepted: bool                                     # le déclencheur accepte-t-il la réponse ?
    local_attempts: int                                # nombre de générations du modèle local
    escalated: bool
    cost_usd: float                                    # cumulés sur tous les appels
    latency_s: float
    trace: list[str]                                   # chemin parcouru dans le graphe, pour l'analyse


def tool_result(result) -> dict:
    """Le dict JSON renvoyé par un outil MCP (premier bloc de texte de la réponse)."""
    return json.loads(result.content[0].text)


def is_accepted(check: dict, trigger: str) -> bool:
    """Décision du déclencheur à partir du résultat de l'outil."""
    return bool(check.get("passed") if trigger == "tests" else check.get("ok"))


def route(state: AgentState, max_local_attempts: int, has_cloud: bool) -> str:
    """Après verify : fin, correction locale ou escalade. Fonction pure, testable sans LangGraph."""
    if state["accepted"]:
        return "done"                                  # réponse acceptée : on s'arrête
    if state["model"] == "local" and state["local_attempts"] < max_local_attempts:
        return "repair"                                # le local a encore droit à un essai
    if state["model"] == "local" and has_cloud:
        return "escalate"                              # on passe la main au cloud
    return "done"                                      # plus rien à tenter


def build_graph(client, local: ModelConfig, cloud: ModelConfig | None, trigger: str = "tests",
                max_local_attempts: int = 1, call=call_model):
    """Construit et compile le graphe. client = session MCP ouverte ; call = fonction d'appel de modèle (remplaçable en test)."""
    from langgraph.graph import END, START, StateGraph   # importé ici : le reste du module marche sans LangGraph

    async def generate(state: AgentState) -> dict:
        cfg = local if state["model"] == "local" else cloud
        completion = await asyncio.to_thread(call, cfg, state["messages"], 0.0)   # appel bloquant dans un thread
        return {
            "answer": completion.text,
            "cost_usd": state["cost_usd"] + completion.cost_usd,
            "latency_s": state["latency_s"] + completion.latency_s,
            "local_attempts": state["local_attempts"] + (state["model"] == "local"),
            "trace": state["trace"] + [f"generate:{cfg.name}"],
        }

    async def verify(state: AgentState) -> dict:
        tool = TOOLS[trigger]                          # check_code ou compile_code
        check = tool_result(await client.call_tool(tool, {"task_id": state["task_id"], "code": state["answer"]}))
        return {"check": check, "accepted": is_accepted(check, trigger),
                "trace": state["trace"] + [f"{tool}:{check.get('stage')}"]}

    def repair(state: AgentState) -> dict:
        verdict = SimpleNamespace(stage=state["check"]["stage"], message=state["check"]["message"])
        return {"messages": state["messages"] + [
            {"role": "assistant", "content": state["answer"]},                    # ce que le modèle a écrit
            {"role": "user", "content": feedback_message(verdict, "full")},       # ce que l'outil a trouvé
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
    """Une tâche de bout en bout : lecture via MCP, graphe, puis vérification COMPLÈTE de la réponse finale."""
    from slm_plc_bench.prompts import build_messages   # le même prompt que le benchmark

    task = tool_result(await client.call_tool("get_task", {"task_id": task_id}))
    state = await graph.ainvoke({
        "task_id": task_id,
        "messages": build_messages(task["spec"], task["interface"], local_prompt),
        "cloud_messages": build_messages(task["spec"], task["interface"], "zero-shot"),
        "model": "local", "local_attempts": 0, "escalated": False,
        "cost_usd": 0.0, "latency_s": 0.0, "trace": [],
    }, config={"recursion_limit": 50})
    final = tool_result(await client.call_tool("check_code", {"task_id": task_id, "code": state["answer"]}))
    return {                                           # "passed" = vérité (scénarios), même si le déclencheur était le compilateur
        "task": task_id, "passed": final["passed"], "valid": final["valid"], "stage": final["stage"],
        "message": final["message"], "accepted": state["accepted"], "escalated": state["escalated"],
        "silent_failure": state["accepted"] and not final["passed"],
        "local_attempts": state["local_attempts"], "cost_usd": state["cost_usd"],
        "latency_s": round(state["latency_s"], 3), "trace": state["trace"], "answer": state["answer"],
    }
