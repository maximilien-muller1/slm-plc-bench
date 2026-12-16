# Usage and internals

Details moved out of the main README: every command, the LangGraph agent, the verifier as an MCP server, the statistics and the repository layout.

## Commands

Cloud models need an `ANTHROPIC_API_KEY` environment variable.

| Command | What it does |
|---|---|
| `python -m scripts.run_experiment --prompt few-shot --models qwen-32b claude-haiku` | Benchmark run (also `--strategy repair` or `best-of-n`) |
| `python -m scripts.run_experiment --prompt rag --models qwen-14b` | Retrieval-augmented prompt; `--prompt random` is the control |
| `python -m scripts.show_retrieval` | The task retrieved for each task, with the words that weigh most |
| `python -m scripts.rag_analysis results/*.jsonl --model qwen-14b` | Per task: example shown, success of each prompt, share of the example reused in the answer |
| `python -m scripts.stats results/*.jsonl --rejudge --compare "A" "B"` | Paired comparison of two configurations, per run and per task; `--rejudge` judges every saved answer with the current verifier |
| `python -m scripts.cascade results/*.jsonl --rejudge` | Simulated local-to-cloud cascades from recorded runs |
| `python -m scripts.rescore results/*.jsonl` | Re-judge recorded answers with the current verifier |
| `python -m scripts.audit_judge results/*.jsonl` | Second judge: accepted answers that break a rule of their specification on random inputs |
| `python -m scripts.run_agent --local qwen-32b --cloud claude-haiku` | LangGraph agent, verifier as an MCP server |
| `python -m scripts.plot_results results/*.jsonl` | Charts in `docs/` |
| `bash scripts/run_all.sh` | The full benchmark and every analysis (about 2 hours on an M4 Max) |

## Strategies, cascade and agent

- **Strategies** ([`slm_plc_bench/experiment.py`](../slm_plc_bench/experiment.py)): single answer with a zero-shot or few-shot prompt, repair loop with the verifier's error as feedback, best-of-N sampling.
- **Retrieval-augmented prompts** ([`slm_plc_bench/rag.py`](../slm_plc_bench/rag.py)): the most similar of the 14 other tasks (BM25 on the specifications, leave-one-out) or, as a control, one drawn at random, shown with its verified code as an earlier solved exchange.
- **Cascade and agent** ([`slm_plc_bench/cascade.py`](../slm_plc_bench/cascade.py), [`slm_plc_bench/agent.py`](../slm_plc_bench/agent.py)): a local model answers first and the task goes to the cloud only when a trigger rejects the answer, either the test scenarios or the compiler alone. The agent is a LangGraph state graph whose verify step calls the verifier as an MCP server ([`slm_plc_bench/mcp_server.py`](../slm_plc_bench/mcp_server.py)); by default it makes one local attempt before escalating.

```mermaid
flowchart LR
    G["generate<br/>(local model first)"] --> V["verify<br/>(MCP tool)"]
    V -->|accepted or cloud tried| E(("end"))
    V -->|rejected and attempts left| R["repair<br/>(add feedback)"]
    V -->|rejected and no attempt left| X["escalate<br/>(switch to cloud)"]
    R --> G
    X --> G
```

## Use the verifier from any MCP client

```bash
python -m slm_plc_bench.mcp_server          # tools: list_tasks, get_task, compile_code, check_code
```

To give these tools to Claude Desktop, add to its `claude_desktop_config.json` (adapt the paths):

```json
{"mcpServers": {"slm-plc-bench": {
  "command": "/path/to/slm-plc-bench/.venv/bin/python",
  "args": ["-m", "slm_plc_bench.mcp_server"],
  "env": {"PYTHONPATH": "/path/to/slm-plc-bench"}}}}
```

## Statistics

[`slm_plc_bench/metrics.py`](../slm_plc_bench/metrics.py): Wilson 95 % confidence intervals, and exact McNemar tests on paired runs. Repeats at temperature 0 are nearly identical, so comparisons count each task once (solved when most of its repeats are). Full significance tables are in [results.md](results.md).

## Repository layout

```
slm_plc_bench/        benchmark package
  st/                 Structured Text lexer, parser, type checks and simulator
  verify.py           answer -> verdict (extract, compile, interface, scenarios)
  properties.py       second judge: spec rules checked at every scan on random inputs
  experiment.py       single run, repair loop, best-of-N
  rag.py              BM25 retrieval of a solved task, random control
  cascade.py          simulated local-to-cloud cascade
  agent.py            LangGraph agent
  mcp_server.py       the verifier as MCP tools
  metrics.py          Wilson intervals, exact McNemar test
tasks/                15 tasks: spec.md, task.json, reference.st, mutants/
scripts/              experiment runner and analyses (all re-read the JSONL logs)
tests/                pytest suite, run on every push
docs/                 detailed results, project history, usage, charts
results/              run logs (JSONL, not versioned) and the summary of the main run
```
