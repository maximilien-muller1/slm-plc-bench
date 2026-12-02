# slm-plc-bench

> 🚧 **Work in progress.** The project is being built step by step. The sections below describe the target scope; only the steps checked in the roadmap are done. No benchmark results on PLC code have been published yet.

**Can small, local language models write reliable PLC code, and at what cost compared to large models?**

`slm-plc-bench` is a benchmark for generating **IEC 61131-3 Structured Text** (the language of industrial controllers) with language models. It compares **small open-weight models running locally** with **large cloud models**. Every generated program is checked automatically, so the comparison measures code that actually works, not code that only looks right.

## Why

Industrial engineering assistants built on large cloud models are expensive and depend on the network. Customer sites often need on-premise deployment. The question is when a small local model is good enough, and when it should hand the task over to a large one.

## What the project will include

### 1. A task set
Industrial automation tasks written in natural language, each with a reference solution and test scenarios:
- motor start/stop with stop priority
- start fault detection with a timer (`TON`)
- tank filling with high/low level sensors
- event counter with edge detection (`R_TRIG`)
- blinking signal

### 2. Automatic verification
- syntax and type checking of the generated Structured Text
- cycle-by-cycle simulation against the test scenarios (no vendor software required)
- tests of the tests: each scenario must reject plausible wrong programs

### 3. Models compared
- small local models served with **Ollama** (e.g. `qwen2.5-coder:1.5b`, larger variants up to ~7B)
- a large model through an OpenAI-compatible API, as the reference

### 4. Generation strategies
- **single shot**: one attempt
- **repair loop**: the verifier's error messages are fed back to the model
- **cascade**: the small model first, escalation to the large model only when verification fails

### 5. Metrics
- task success rate and output validity
- **cost per successful task**
- latency (p50 / p95) and memory usage
- confidence intervals and paired statistical tests (McNemar) between configurations

### 6. Planned extensions
- grammar-constrained / structured generation
- quantization levels and inference engines (llama.cpp, vLLM)
- an agent version with **LangGraph** and tools exposed through **MCP**

## Results so far

### Step 1: local inference on an M4 Max (64 GB), Ollama, temperature 0

| | qwen2.5-coder:1.5b | qwen2.5-coder:7b |
|---|---|---|
| Model size (default Ollama quantization) | 0.99 GB | 4.7 GB |
| Generation speed (Ollama eval rate) | 210 tokens/s | 86 tokens/s |
| Share of the memory-bandwidth ceiling | 38 % | 74 % |
| Prefill speed, 40-token prompt | 916 tokens/s | 206 tokens/s |
| Model load time | 0.55 s | 0.78 s |
| Time to first token, ~55-token prompt | | 0.12–0.13 s |
| Time to first token, 3,072-token prompt | | ~4.0 s |

Main findings:
- **The 7B model is 2.4× slower, not 4.7×** (the size ratio). The bandwidth rule (bandwidth / model size) holds for the 7B, but the 1.5B is held back by fixed per-token costs that do not shrink with model size, so quantizing it further should help less than expected.
- **Burst speed is not sustained speed:** in back-to-back calls the 7B drops from ~81 to ~56 tokens/s because macOS halves GPU power after 3–4 s of load (confirmed with `powermetrics`). Fanless industrial PCs would show the same effect, so the benchmark reports which regime it measures.
- **Prefix caching can silently fake results:** Ollama reused the KV cache of long prompts (TTFT 0.04 s instead of ~4 s). Each prompt now starts with a unique ID.
- **Temperature 0 is not deterministic** (2 different answers out of 5), so every task will be repeated and reported with confidence intervals.

Detailed protocol and analysis: [`notes/etape1_mesures.md`](notes/etape1_mesures.md) (in French).

## Roadmap

- [x] Step 0: project setup, local model served with Ollama through an OpenAI-compatible API
- [x] Step 1: measuring local inference (throughput, time to first token, prefill vs decode, temperature) for 1.5B and 7B models
- [x] Structured Text verifier and simulator: parser, semantic checks (declarations, types) and cycle-by-cycle execution with simulated timers
- [ ] **Step 2 (in progress):** task format, task loader and scenario runner done; 5 tasks written (motor start/stop, tank filling, parts counter, motor feedback timeout, blinker), each with a reference solution, test scenarios and mutation tests (plausible wrong programs the scenarios must reject)
- [ ] Benchmark runner and result logging
- [ ] Single shot vs repair loop vs cascade
- [ ] Metrics, statistics and report
- [ ] Extensions (constrained generation, quantization, agents)

## Stack

Python · Ollama · OpenAI-compatible API · pytest · Git

Runs on an Apple Silicon laptop (M4 Max, 64 GB) for the local models.

## Author

Maximilien Muller, 4th-year engineering student in Data Science & AI at ESIEE Paris.
