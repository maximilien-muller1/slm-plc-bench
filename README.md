# slm-plc-bench

[![tests](https://github.com/maximilien-muller1/slm-plc-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/maximilien-muller1/slm-plc-bench/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.13%2B-blue.svg)

**Can small language models running locally write correct PLC code, and when should they hand the task over to a cloud model?**

`slm-plc-bench` is a benchmark for generating **IEC 61131-3 Structured Text**, the language of industrial controllers, with language models. Every generated program is compiled, then **simulated scan cycle by scan cycle against test scenarios**: the benchmark measures code that behaves correctly, not code that merely compiles.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/success_by_model-dark.png">
  <img alt="Task success by model and prompt, with 95 % confidence intervals" src="docs/success_by_model.png">
</picture>

## Key results

15 tasks × 3 repeats. Qwen2.5-Coder 1.5B to 32B running locally with Ollama, compared with Claude Haiku 5.5 and Claude Sonnet 5.5 through the API.

- **Valid is not correct.** The 32B model writes valid code (it compiles and has the required interface) 87 % of the time, but code that behaves correctly only 47 % of the time. A pipeline that trusts the compiler ships the difference: a cascade triggered by the compiler alone accepted 18 wrong programs out of 45 without any alert.
- **The gap between local and cloud is real.** The best local configuration solves 53 % of runs, Claude Haiku 89 %. The gap holds when each task counts once (exact McNemar test, p = 0.031).
- **A local-first cascade keeps the quality and halves the cloud calls.** Running the 32B first and escalating to Haiku only when the test scenarios fail gives **96 % success with 53 % of the tasks sent to the cloud**, at $0.00049 per solved task instead of $0.00086. Run for real as a **LangGraph agent that calls the verifier through MCP**, the few-shot variant solved 14 of 15 tasks and sent 47 % of them to the cloud.
- **Feedback does not fix small models; size does.** In a repair loop, the 7B model returned the same code whatever the verifier's feedback said and stayed at 20 % on the first 5 tasks. Sampling five answers raised it to 33 % for 7× the latency, while the 32B reached 60 % in a single shot. On the 15 tasks, neither the few-shot example nor 8-bit weights brought a significant gain.
- **The judge and the statistics were checked, not trusted.** Re-judging every answer found and fixed one false negative of the verifier (an IEC typed literal, `DINT#1`), and counting the repeats of a task as independent runs was shown to overstate significance.

| Model | Runs | Memory in use | Success, zero-shot | Success, few-shot | API cost per solved task |
|---|---|---|---|---|---|
| Qwen2.5-Coder 1.5B | local | 1.7 GB | 0 % | 7 % | $0 |
| Qwen2.5-Coder 7B | local | 5.7 GB | 13 % | 13 % | $0 |
| Qwen2.5-Coder 14B | local | 12 GB | 13 % | 33 % | $0 |
| Qwen2.5-Coder 32B | local | 24 GB | 47 % | 53 % | $0 |
| Claude Haiku 5.5 | cloud | | 89 % | | $0.00086 |
| Claude Sonnet 5.5 | cloud | | 87 % | | $0.0098 |
| **Cascade 32B → Haiku** | local, then cloud | 24 GB | **96 %** | 91 % | **$0.00049** |

Local models run on a MacBook Pro M4 Max (64 GB) with 4-bit weights (Q4_K_M); memory in use includes a 32k-token context. The cascade's cost is for the zero-shot prompt ($0.00047 with few-shot).

Full tables, confidence intervals, quantization results and significance tests: [docs/results.md](docs/results.md).

## How it works

```mermaid
flowchart LR
    A["Task<br/>natural-language spec"] --> B["Model<br/>local or cloud"]
    B --> C["Extract<br/>the code"]
    C --> D["Compile<br/>lexer, parser, types"]
    D --> E["Check the<br/>interface"]
    E --> F["Simulate<br/>scan by scan"]
    F --> G{"Verdict"}
```

- **Tasks** ([`tasks/`](tasks/)): 15 industrial automation tasks, from a motor start/stop to a star-delta starter, a two-hand safety control or a traffic light. Each one has a specification, the required interface, a reference solution, test scenarios and **mutants**: plausible wrong programs that the scenarios must reject (51 in total). A mutant that passes would mean a missing test.
- **Verifier** ([`slm_plc_bench/verify.py`](slm_plc_bench/verify.py), [`slm_plc_bench/st/`](slm_plc_bench/st/)): a Structured Text compiler and simulator for a subset of IEC 61131-3 (BOOL, INT, DINT, REAL, TIME, `IF`, `TON` timers, `R_TRIG` edge detection), with simulated time. No vendor software is needed.
- **Strategies** ([`slm_plc_bench/experiment.py`](slm_plc_bench/experiment.py)): single answer with a zero-shot or few-shot prompt, repair loop with the verifier's error as feedback, best-of-N sampling.
- **Cascade and agent** ([`slm_plc_bench/cascade.py`](slm_plc_bench/cascade.py), [`slm_plc_bench/agent.py`](slm_plc_bench/agent.py)): a local model answers first and the task goes to the cloud only when a trigger rejects the answer, either the test scenarios or the compiler alone. The agent is a LangGraph state graph whose verify step calls the verifier as an MCP server ([`slm_plc_bench/mcp_server.py`](slm_plc_bench/mcp_server.py)); by default it makes one local attempt before escalating.

```mermaid
flowchart LR
    G["generate<br/>(local model first)"] --> V["verify<br/>(MCP tool)"]
    V -->|accepted or cloud tried| E(("end"))
    V -->|rejected and attempts left| R["repair<br/>(add feedback)"]
    V -->|rejected and no attempt left| X["escalate<br/>(switch to cloud)"]
    R --> G
    X --> G
```

- **Statistics** ([`slm_plc_bench/metrics.py`](slm_plc_bench/metrics.py)): Wilson 95 % confidence intervals, and exact McNemar tests on paired runs. Repeats at temperature 0 are nearly identical, so comparisons count each task once (solved when most of its repeats are).

## Quick start

Requires Python 3.13 or later (tested on 3.13 and 3.15) and, for the local models, [Ollama](https://ollama.com).

```bash
git clone https://github.com/maximilien-muller1/slm-plc-bench.git
cd slm-plc-bench
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-agent.txt

python -m pytest -q                                   # the test suite, no model needed

ollama pull qwen2.5-coder:7b                          # a local model
python -m scripts.run_experiment --models qwen-7b --repeats 3
python -m scripts.stats results/*.jsonl               # success rates and confidence intervals
```

Cloud models need an `ANTHROPIC_API_KEY` environment variable. Other entry points:

| Command | What it does |
|---|---|
| `python -m scripts.run_experiment --prompt few-shot --models qwen-32b claude-haiku` | Benchmark run (also `--strategy repair` or `best-of-n`) |
| `python -m scripts.stats results/*.jsonl --compare "A" "B"` | Paired comparison of two configurations, per run and per task |
| `python -m scripts.cascade results/*.jsonl` | Simulated local-to-cloud cascades from recorded runs |
| `python -m scripts.rescore results/*.jsonl` | Re-judge recorded answers with the current verifier |
| `python -m scripts.run_agent --local qwen-32b --cloud claude-haiku` | LangGraph agent, verifier as an MCP server |
| `python -m scripts.plot_results results/*.jsonl` | Charts in `docs/` |
| `bash scripts/run_all.sh` | The full benchmark and every analysis (about 1.5 hours on an M4 Max) |

### Use the verifier from any MCP client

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

## Repository layout

```
slm_plc_bench/        benchmark package
  st/                 Structured Text lexer, parser, type checks and simulator
  verify.py           answer -> verdict (extract, compile, interface, scenarios)
  experiment.py       single run, repair loop, best-of-N
  cascade.py          simulated local-to-cloud cascade
  agent.py            LangGraph agent
  mcp_server.py       the verifier as MCP tools
  metrics.py          Wilson intervals, exact McNemar test
tasks/                15 tasks: spec.md, task.json, reference.st, mutants/
scripts/              experiment runner and analyses (all re-read the JSONL logs)
tests/                pytest suite, run on every push
docs/                 detailed results, project history, charts
results/              run logs (JSONL, not versioned) and the summary of the main run
```

## Limitations

- 15 tasks written for this project: only large differences are statistically solid, and the task set has not been reviewed by an automation engineer.
- The local models run at temperature 0 and give almost the same answer at every repeat, so significance is computed per task. The Claude API's OpenAI-compatible endpoint rejects temperatures below 1 for these models, so Claude runs at its default temperature.
- The verifier is a simulator for a subset of IEC 61131-3, not a vendor compiler. Code outside the subset (e.g. `METHOD`, `CASE`) is rejected even when a vendor compiler would accept it; the prompt states the subset.
- The *tests* trigger of the cascade assumes test scenarios exist for every request; local inference is counted as free (no hardware or energy cost).
- The agent was run once per task (15 runs); the repair loop and best-of-N only on the first 5 tasks.
- Latencies come from one laptop under sustained load, where the GPU throttles.

## Related work

Generating IEC 61131-3 Structured Text with language models is an active research topic: ST is rare in public training data, and a program that compiles can still behave wrongly when it runs.

- **Koziolek et al.** (ABB, 2023, [arXiv:2305.15809](https://arxiv.org/abs/2305.15809)): 100 natural-language prompts in 10 control-logic categories, an exploratory study evaluated by hand.
- **LLM4PLC** (Fakih et al., ICSE-SEIP 2024, [arXiv:2401.05443](https://arxiv.org/abs/2401.05443)): an iterative pipeline that guides generation with grammar checkers, compilers and model checkers, plus LoRA fine-tuning.
- **Agents4PLC** (Liu et al., 2024, [arXiv:2410.14209](https://arxiv.org/abs/2410.14209)): a multi-agent system built with LangGraph, evaluated on a benchmark of human-verified formal specifications and reference code.
- **Haag et al.** (Siemens, 2024, [arXiv:2410.22159](https://arxiv.org/abs/2410.22159)): compiler and LLM-judge feedback used to train a model for ST.
- **PLCWorld** (2026, [arXiv:2610.02982](https://arxiv.org/abs/2610.02982)): 100 tasks run in closed loop against a simulated plant, scoring task success and safety violations separately.
- **CycleBench** (2026, [arXiv:2610.28675](https://arxiv.org/abs/2610.28675)): 301 tasks and 684 scenarios, with every output compared after every scan; 84 % of outcomes compile but only 72 % behave correctly.

This project is similar in spirit to CycleBench's scan-by-scan evaluation, at a much smaller scale. Its focus is different: **small open-weight models running locally versus cloud models**, measured by **cost per solved task**, with a **local-to-cloud cascade** and **mutation testing of the test scenarios themselves**. Its tasks were written for this project, so their exact solutions are unlikely to be in the models' training data, although the problems themselves are classic automation exercises.

## Project history and next steps

The benchmark was built step by step, from measuring local inference speed to the cascade; the early experiments on the first 5 tasks (repair loop, best-of-N, inference speed and time to first token) are in [docs/history.md](docs/history.md).

Next steps: more tasks reviewed by an automation engineer, grammar-constrained generation (many local failures are syntax errors), light fine-tuning (LoRA) of a small model on Structured Text, and a realistic cascade trigger that does not need hand-written tests.

## License

[MIT](LICENSE)

## Author

Maximilien Muller, engineering student in Data Science & AI at ESIEE Paris.
