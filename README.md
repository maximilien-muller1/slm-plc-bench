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

15 tasks × 3 repeats. Qwen2.5-Coder 1.5B to 32B running locally with Ollama, compared with Claude Haiku 5.5 and Claude Sonnet 5.5 through the API. Every answer is judged by the final version of the verifier.

- **Valid is not correct, and passing the tests was not enough either.** The 32B model writes valid code (it compiles and has the required interface) 87 % of the time, but code that behaves correctly only 40 % of the time; a cascade that trusts the compiler accepts 21 wrong programs out of 45 without any alert. A second judge, which checks the rules of each specification at every scan on random inputs, then showed that the first test scenarios missed 8 stated cases: 30 accepted local runs out of 224 were wrong, among them a motor that starts when Stop is pressed. None of Claude's 80 was. The scenarios were completed and every answer judged again.
- **The gap between local and cloud is real.** The best local configuration (the 14B with retrieval) solves 53 % of runs, Claude Haiku 91 %. The gap holds when each task counts once (exact McNemar test, p = 0.031).
- **A local-first cascade keeps the quality and saves cloud calls, as long as the tests are complete.** Running the 32B first and escalating to Haiku only when the test scenarios fail gives **98 % success with 60 % of the tasks sent to the cloud**, at $0.00054 per solved task instead of $0.00084. This trigger is only as good as its tests: with the first scenarios, the same cascade would have accepted 3 wrong programs, and the LangGraph agent run for real with them accepted 2 (12 of 15 tasks correct).
- **A solved example makes the 14B usable; retrieval adds less than it seems.** Placing the most similar solved task before the request (BM25 over the 14 other tasks, never the task itself) takes the 14B from 0 % to 53 % (p = 0.008 when each task counts once). But a solved task drawn at random already gives 33 %, and retrieval beats it on only 4 tasks against 1 (p = 0.38). The 7B (13 % → 27 %) and the 32B (40 % → 47 %) gain less, not significantly.

| Model | Runs | Memory in use | Zero-shot | Few-shot | Random solved task | RAG | API cost per solved task |
|---|---|---|---|---|---|---|---|
| Qwen2.5-Coder 1.5B | local | 1.7 GB | 0 % | 0 % | 0 % | 0 % | $0 |
| Qwen2.5-Coder 7B | local | 5.7 GB | 13 % | 13 % | 13 % | 27 % | $0 |
| Qwen2.5-Coder 14B | local | 12 GB | 0 % | 27 % | 33 % | 53 % | $0 |
| Qwen2.5-Coder 32B | local | 24 GB | 40 % | 40 % | 47 % | 47 % | $0 |
| Claude Haiku 5.5 | cloud | | 91 % | | | | $0.00084 |
| Claude Sonnet 5.5 | cloud | | 87 % | | | | $0.0098 |
| **Cascade 32B → Haiku** | local, then cloud | 24 GB | **98 %** | 91 % | | 91 % | **$0.00054** |

Success rate by prompt. Few-shot: one hand-written example. Random solved task and RAG: one of the 14 other benchmark tasks with its verified code, drawn at random or retrieved with BM25. Local models run on a MacBook Pro M4 Max (64 GB) with 4-bit weights (Q4_K_M); memory in use includes a 32k-token context. The cascade's cost is for the zero-shot prompt ($0.00060 with few-shot, $0.00057 with RAG).

Full tables, confidence intervals, few-shot, RAG and quantization results, the judge audit and significance tests: [docs/results.md](docs/results.md).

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

- **Tasks** ([`tasks/`](tasks/)): 15 industrial automation tasks, from a motor start/stop to a star-delta starter or a traffic light. Each one has a specification, a reference solution, test scenarios and **mutants**: plausible wrong programs that the scenarios must reject (60 in total).
- **Verifier** ([`slm_plc_bench/verify.py`](slm_plc_bench/verify.py)): a Structured Text compiler and simulator for a subset of IEC 61131-3, with simulated time. No vendor software is needed.
- **Second judge** ([`slm_plc_bench/properties.py`](slm_plc_bench/properties.py)): the rules each specification states, checked at every scan on random input sequences (11 of the 15 tasks so far). [`scripts/audit_judge.py`](scripts/audit_judge.py) runs it on every answer the scenarios accept; it found the 8 cases the first scenarios missed.
- **Retrieval** ([`slm_plc_bench/rag.py`](slm_plc_bench/rag.py)): BM25 over the specifications of the 14 other tasks finds the closest solved task, shown with its verified code before the request; a task drawn at random is the control. A test checks that no task's code, copied verbatim, passes another task, so a success needs adaptation.
- **Strategies, cascade and agent**: zero-shot, few-shot and retrieval-augmented prompts, repair loop, best-of-N, and a local-to-cloud cascade run as a LangGraph agent that calls the verifier through MCP. Details in [docs/usage.md](docs/usage.md).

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

Cloud models need an `ANTHROPIC_API_KEY` environment variable. Every other command (cascade, agent, re-scoring, charts, full run) and the MCP server setup: [docs/usage.md](docs/usage.md).

## Limitations

- 15 tasks written for this project: only large differences are statistically solid, and the task set has not been reviewed by an automation engineer. The tasks, scenarios and references were written with the help of Claude, which may favour Claude's style.
- Scenarios check outputs at the end of each step, so they can miss cases: the first version missed 8. The second judge covers 11 of the 15 tasks; it still flags 5 accepted runs (3 distinct answers), discussed in [docs/results.md](docs/results.md#auditing-the-judge).
- The local models run at temperature 0: their three repeats give the exact same answer in 95 % of cases, so significance is computed per task, and the 95 % intervals in the tables, computed over 45 runs, understate the uncertainty for the local models and the cascade. The Claude API's OpenAI-compatible endpoint rejects temperatures below 1 for these models, so Claude runs at its default temperature.
- The verifier is a simulator for a subset of IEC 61131-3, not a vendor compiler. Code outside the subset (e.g. `METHOD`, `CASE`) is rejected even when a vendor compiler would accept it; the prompt states the subset.
- The *tests* trigger of the cascade assumes complete test scenarios exist for every request, which is rarely true in practice; local inference is counted as free (no hardware or energy cost).
- The agent was run once per task (15 runs); the repair loop and best-of-N only on the first 5 tasks.
- The RAG library is the benchmark itself, used leave-one-out: 14 short documents, on which BM25 matched two tasks on common words rather than meaning.
- Latencies come from one laptop under sustained load, where the GPU throttles.

## Related work

Generating IEC 61131-3 Structured Text with language models is an active research topic: ST is rare in public training data, and a program that compiles can still behave wrongly when it runs.

- **LLM4PLC** (Fakih et al., ICSE-SEIP 2024, [arXiv:2401.05443](https://arxiv.org/abs/2401.05443)): an iterative pipeline that guides generation with grammar checkers, compilers and model checkers.
- **Agents4PLC** (Liu et al., 2024, [arXiv:2410.14209](https://arxiv.org/abs/2410.14209)): a multi-agent system built with LangGraph.
- **CycleBench** (2026, [arXiv:2610.28675](https://arxiv.org/abs/2610.28675)): 301 tasks, every generated program compared with a reference after every scan; execution success trails compilation success by about 12 points.

This project is similar in spirit to CycleBench's scan-by-scan evaluation, at a much smaller scale. Its focus is different: **small open-weight models running locally versus cloud models**, measured by **cost per solved task**, with a **local-to-cloud cascade** and **mutation testing of the test scenarios themselves**. Its tasks were written for this project, so their exact solutions are unlikely to be in the models' training data, although the problems themselves are classic automation exercises.

## Project history and next steps

The benchmark was built step by step, from measuring local inference speed to the cascade; the early experiments on the first 5 tasks (repair loop, best-of-N, inference speed and time to first token) are in [docs/history.md](docs/history.md).

Next steps: more tasks reviewed by an automation engineer, rules of the second judge for the four remaining tasks, retrieval with embeddings over a larger library of function blocks, grammar-constrained generation (many local failures are syntax errors), light fine-tuning (LoRA) of a small model on Structured Text, and a realistic cascade trigger that does not need hand-written tests.

## License

[MIT](LICENSE)

## Author

Maximilien Muller, engineering student in Data Science & AI at ESIEE Paris.
