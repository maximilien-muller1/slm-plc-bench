"""Lance l'agent LangGraph sur les tâches ; le vérificateur tourne comme serveur MCP dans un processus séparé.

Exemples :
  python -m scripts.run_agent --local qwen-32b --cloud claude-haiku --trigger tests --prompt few-shot
  python -m scripts.run_agent --local qwen-7b --cloud claude-haiku --trigger compiler
"""

import argparse                                        # options
import asyncio                                         # le client MCP est asynchrone
import json                                            # JSONL
import statistics                                      # médiane
import sys                                             # chemin de l'interpréteur Python courant
import time                                            # horodatage du fichier
from pathlib import Path

from mcp import Client, StdioServerParameters          # client MCP (SDK 2.x)

from slm_plc_bench.agent import build_graph, run_task, tool_result
from slm_plc_bench.metrics import wilson_interval
from slm_plc_bench.models import MODELS

ROOT = Path(__file__).resolve().parent.parent          # racine du projet


async def main_async(args) -> None:
    local = MODELS[args.local]
    cloud = None if args.cloud == "none" else MODELS[args.cloud]
    server = StdioServerParameters(command=sys.executable, args=["-m", "slm_plc_bench.mcp_server"],
                                   cwd=str(ROOT))      # le serveur MCP est un AUTRE processus, joint par stdio
    tag = f"agent-{args.trigger}" + ("-fewshot" if args.prompt == "few-shot" else "")
    out = ROOT / "results" / f"{time.strftime('%Y%m%d-%H%M%S')}-{tag}.jsonl"
    records = []
    async with Client(server) as client:
        task_ids = args.tasks or [t["id"] for t in tool_result(await client.call_tool("list_tasks", {}))["tasks"]]
        graph = build_graph(client, local, cloud, args.trigger, args.max_local_attempts)
        with out.open("w", encoding="utf-8") as handle:
            for repeat in range(args.repeats):
                for task_id in task_ids:
                    record = await run_task(client, graph, task_id, args.prompt)
                    record.update({"model": f"{args.local}+{args.cloud}", "strategy": tag, "prompt": args.prompt,
                                   "repeat": repeat, "trigger": args.trigger})
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")
                    handle.flush()
                    status = "PASS" if record["passed"] else f"fail ({record['stage']})"
                    print(f"[agent] {task_id} #{repeat}: {status}, path={' > '.join(record['trace'])}, "
                          f"{record['latency_s']:.1f} s, ${record['cost_usd']:.4f}")

    n = len(records)
    s = sum(r["passed"] for r in records)
    low, high = wilson_interval(s, n)
    cost = sum(r["cost_usd"] for r in records)
    print(f"\nResults: {out}")
    print(f"Success {s}/{n} = {s / n:.0%} [{low:.0%}, {high:.0%}] | sent to cloud {sum(r['escalated'] for r in records) / n:.0%}"
          f" | silent failures {sum(r['silent_failure'] for r in records)} | total cost ${cost:.4f}"
          f" | cost/success ${cost / s if s else float('nan'):.5f} | median latency {statistics.median(r['latency_s'] for r in records):.1f} s")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", default="qwen-32b", choices=list(MODELS))
    parser.add_argument("--cloud", default="claude-haiku", choices=list(MODELS) + ["none"])
    parser.add_argument("--trigger", choices=["tests", "compiler"], default="tests")
    parser.add_argument("--prompt", choices=["zero-shot", "few-shot"], default="zero-shot")
    parser.add_argument("--max-local-attempts", type=int, default=1)   # 1 = pas de correction locale (étape 6 : elle n'aide pas)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--tasks", nargs="*")          # par défaut : toutes les tâches du serveur MCP
    asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    main()
