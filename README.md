# slm-plc-bench

[![tests](https://github.com/maximilien-muller1/slm-plc-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/maximilien-muller1/slm-plc-bench/actions/workflows/tests.yml)

**Can small, local language models write reliable PLC code, and at what cost compared to large models?**

`slm-plc-bench` is a benchmark for generating **IEC 61131-3 Structured Text** (the language of industrial controllers) with language models. It compares **small open-weight models running locally** with **cloud models**. Every generated program is compiled and simulated against test scenarios, so the comparison measures code that actually works, not code that only looks right.

## Key findings

15 tasks × 3 repeats, Qwen2.5-Coder 1.5B / 7B / 14B / 32B (local, Ollama) vs Claude Haiku 5.5 and Sonnet 5.5 (API).

1. **Valid is not correct.** The 32B model writes code that compiles 87 % of the time but behaves correctly 47 % of the time. A cascade that trusts the compiler lets 18 wrong answers out of 45 reach "production" without any alert.
2. **The gap between local and cloud is large and real.** The best local configuration (32B with a few-shot prompt) solves 53 % of runs; Claude Haiku solves 89 %. This gap is significant even when each task counts once (exact McNemar p = 0.03). The 7B and 14B stay at 13 % with the default prompt.
3. **A local-first cascade keeps the quality and halves the cloud calls.** 32B first, Haiku only when the test scenarios fail: **96 % success, 47 % of cloud calls avoided**, cost per solved task ÷1.8, latency ×2. The same design run for real, as a **LangGraph agent calling the verifier through MCP**, gave 93 % with the same 47 % escalation, confirming the simulation.
4. **Cheap tricks do not fix small models.** Feeding verifier errors back gives no gain (the models return the same code); a solved example in the prompt helps the 14B (13 → 33 %) and the 32B (47 → 53 %) but the 7B copies its structure; none of these changes is significant at task level.
5. **8-bit weights buy nothing here.** The 32B scores 44 % in Q8 vs 47 % in the default 4-bit (Q4_K_M), for 38 GB of memory instead of 24 GB and 40 % more latency. Q4 is the right trade-off.
6. **The judge and the statistics were checked, not trusted.** Re-judging found one false negative (an IEC typed literal, `DINT#1`, now accepted). A naming clash (`tOn : TON`, invalid because ST is case-insensitive) costs Sonnet 5 runs: with format errors fixed it reaches 98 %, so the Haiku/Sonnet ranking depends on a convention. Counting the 3 repeats of a task as independent runs overstated significance (p = 0.004 became p = 0.25 at task level).

Interview-style summary (in French): [`notes/pitch.md`](notes/pitch.md).

## Why

Industrial engineering assistants built on large cloud models are expensive and depend on the network. Customer sites often need on-premise deployment. The question is when a small local model is good enough, and when it should hand the task over to a large one.

## What is in the repository

- **Tasks** ([`tasks/`](tasks/)): 15 industrial automation tasks in natural language, from easy to hard: motor start/stop with a normally closed stop, tank filling with hysteresis, parts counter, motor feedback timeout with a latched fault, blinker, two-hand safety control, alarm with acknowledgement, star-delta starter, traffic light, pump alternation, delayed high-level alarm, contact debounce, up/down counter with limits, running-time counter for maintenance, guard-door interlock. Each has a reference solution, test scenarios and plausible wrong programs (**51 mutants** in total) that the scenarios must reject.
- **Verifier** ([`slm_plc_bench/verify.py`](slm_plc_bench/verify.py), [`slm_plc_bench/st/`](slm_plc_bench/st/)): extraction, parsing, type checks, interface check, then cycle-by-cycle simulation with simulated timers. No vendor software needed.
- **Strategies** ([`slm_plc_bench/experiment.py`](slm_plc_bench/experiment.py), [`slm_plc_bench/cascade.py`](slm_plc_bench/cascade.py)): single shot, zero-shot or few-shot prompt, repair loop (full or compiler-only feedback), best-of-N verifier-guided sampling, local-to-cloud cascade.
- **Analysis scripts** ([`scripts/`](scripts/)): experiment runner (JSONL logs), lenient re-scoring, confidence intervals and McNemar tests, cascade simulation. All analyses re-read the logs; none calls a model again.
- **MCP server and LangGraph agent** ([`slm_plc_bench/mcp_server.py`](slm_plc_bench/mcp_server.py), [`slm_plc_bench/agent.py`](slm_plc_bench/agent.py)): the verifier is exposed as Model Context Protocol tools (`list_tasks`, `get_task`, `compile_code`, `check_code`); a LangGraph agent generates with a local model, calls the verifier through MCP, and repairs or escalates to the cloud.
- **Tests**: about 120 pytest tests, run on every push by GitHub Actions, including tests of the tests (every reference passes, every mutant fails).

## Use the verifier from any MCP client

```bash
pip install -r requirements-agent.txt
python -m slm_plc_bench.mcp_server          # stdio MCP server
python -m scripts.run_agent --local qwen-32b --cloud claude-haiku --trigger tests --prompt few-shot
```

To give the tools to Claude Desktop, add to its `claude_desktop_config.json` (adapt the paths):

```json
{"mcpServers": {"slm-plc-bench": {
  "command": "/path/to/slm-plc-bench/.venv/bin/python",
  "args": ["-m", "slm_plc_bench.mcp_server"],
  "cwd": "/path/to/slm-plc-bench"}}}
```


## Detailed results

### Main run: 15 tasks × 3 repeats (12 December 2026)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/success_by_model-dark.png">
  <img alt="Task success by model and prompt, with 95 % confidence intervals" src="docs/success_by_model.png">
</picture>

| Model | Memory in use | Zero-shot success | Few-shot success | Median latency | Cost per solved task |
|---|---|---|---|---|---|
| qwen2.5-coder:1.5b | 1.7 GB | 0 % | 7 % | 1.1 s | $0 |
| qwen2.5-coder:7b | 5.7 GB | 13 % | 13 % | 4.1 s | $0 |
| qwen2.5-coder:14b | 12 GB | 13 % | 33 % | 7.2 s | $0 |
| qwen2.5-coder:32b | 24 GB | 47 % | 53 % | 10.6 s | $0 |
| qwen2.5-coder:7b, Q8 | 8.9 GB | 0 % | | 4.0 s | $0 |
| qwen2.5-coder:32b, Q8 | 38 GB | 44 % | 40 % | 14.6 s | $0 |
| Claude Haiku 5.5 | cloud | 89 % (91 % re-judged, 96 % format fixed) | | 5.7 s | $0.00086 |
| Claude Sonnet 5.5 | cloud | 87 % (98 % format fixed) | | 5.9 s | $0.0098 |

*Memory in use*: size reported by Ollama for the loaded model with a 32k-token context (weights plus KV cache). Local models are Q4_K_M unless marked Q8. *Re-judged*: the same answers judged by the corrected verifier. *Format fixed*: a forgotten `END_FUNCTION_BLOCK` added or a variable named like a type (`tOn`) renamed, then judged again ([`scripts/rescore.py`](scripts/rescore.py)). Latencies are on an M4 Max under sustained load (the GPU throttles at about 80 °C).

**Cascade and agent** (local model first, Claude Haiku only when the trigger rejects the answer):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cost_per_success-dark.png">
  <img alt="Cost per solved task: cloud alone vs local-to-cloud cascade" src="docs/cost_per_success.png">
</picture>

| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Cost per success | Median latency |
|---|---|---|---|---|---|---|
| Claude Haiku alone | | 89 % [77, 95] | 100 % | 0 | $0.00086 | 5.7 s |
| **32B → Haiku** (simulated) | tests | **96 % [85, 99]** | **53 %** | 0 | **$0.00049** | 12.0 s |
| 32B few-shot → Haiku (simulated) | tests | 91 % [79, 96] | 47 % | 0 | $0.00047 | 14.7 s |
| **32B few-shot → Haiku, LangGraph agent + MCP** (real, 15 runs) | tests | **93 % [70, 99]** | **47 %** | 0 | $0.00047 | 14.0 s |
| 32B → Haiku (simulated) | compiler | 60 % [45, 73] | 13 % | **18** | $0.00023 | 10.6 s |
| 32B few-shot → Haiku, agent (real) | compiler | 67 % [42, 85] | 13 % | 5 | $0.00021 | 10.8 s |

*Silent failures*: wrong local answers accepted by the trigger. The *tests* trigger assumes test scenarios exist for every request.

**Which differences are real?** Repeats of a task at temperature 0 are nearly identical, so the comparison counts a task as solved when most of its repeats are, then applies an exact McNemar test on the 15 tasks ([`scripts/stats.py`](scripts/stats.py)):

| Comparison | Per run (45) | Per task (15) | Verdict |
|---|---|---|---|
| 32B few-shot vs Claude Haiku | 1 vs 17, p < 0.001 | 0 vs 6, p = 0.031 | significant |
| 14B vs Claude Haiku | 0 vs 34, p < 0.001 | 0 vs 12, p < 0.001 | significant |
| 14B zero-shot vs few-shot | 0 vs 9, p = 0.004 | 0 vs 3, p = 0.25 | not significant |
| 7B Q4 vs 7B Q8 | 6 vs 0, p = 0.031 | 2 vs 0, p = 0.50 | not significant |
| 32B Q4 vs 32B Q8 | 5 vs 4, p = 1 | 2 vs 1, p = 1 | no difference |

**Checking the judge.** Every answer was re-judged with the current verifier: one Haiku answer had been rejected for an IEC typed literal (`DINT#1`), which the simulator now accepts. The other parse errors of Claude are all the same naming clash (`tOn : TON`). Local parse errors include `CASE` statements, which the prompt explicitly forbids, and members that do not exist (`R_TRIG.ET`). The 7B's few-shot failures show it copying the example: `IF ButtonEdge.Q AND NOT Cancel` in the example becomes `IF PartEdge.Q AND NOT Reset` in its parts counter, with the reset in the wrong place.

## Earlier runs on the first 5 tasks

The sections below are kept as the project's history; the repair loop and best-of-N were only run on these 5 tasks.

### Step 4: first benchmark (5 tasks × 3 repeats, single shot, 5 December 2026)

| Model | Runs on | Valid code | Task success | Median latency | Total cost | Cost per success |
|---|---|---|---|---|---|---|
| qwen2.5-coder:1.5b | laptop | 20 % | **0 %** | 0.8 s | $0 | n/a |
| qwen2.5-coder:7b | laptop | 100 % | **20 %** | 2.2 s | $0 | $0 |
| Claude Haiku 5.5 | API | 93 % | **87 %** | 3.6 s | $0.010 | $0.0007 |
| Claude Sonnet 5.5 | API | 80 % | **80 %** | 2.4 s | $0.104 | $0.0087 |

*Valid* = the code compiles and has the required interface. *Success* = it also passes every test scenario.

What the numbers say:
- **A large gap between local and cloud models in single shot.** The 1.5B model rarely writes valid Structured Text; the cloud models get the logic right almost every time.
- **The 7B model is the dangerous case: 100 % valid, 20 % correct.** Its code compiles and looks right but behaves wrongly. Example: it reads the normally closed stop button as normally open, so the motor can never run. This is exactly one of the mutants written in step 2, which shows the mutants mimic real model errors.
- **Haiku vs Sonnet is not a significant difference** (13 vs 12 successes out of 15), but Haiku is about **12× cheaper per successful task** on these tasks.

### Error analysis before the final run

The first trial gave Claude Haiku 40 %. Reading every failure showed that not all of them were model errors:

| Cause | Example | Fix |
|---|---|---|
| Protocol | an answer cut at `max_tokens` (2,000) | limit raised to 4,000, `finish_reason` logged, truncated answers counted |
| Judge | a scenario required the motor to restart when the emergency stop is released while Start is still held, which the spec did not state (and which is unsafe) | the scenario now tests only what the spec says |
| Convention | Haiku often omitted `END_FUNCTION_BLOCK`, which CODESYS-style editors add automatically | the shared prompt now states the rule, for every model |
| Model | Sonnet named a timer `tOn` while `TON` is a type: Structured Text is case-insensitive | kept as a real error |

After these fixes, Haiku scored 100 % on the same trial. Every remaining failure in the table above was checked by hand and is a real model error.

### Step 6: can a local model be made good enough? (8 December 2026)

**Lever 1: generation strategies on the same 7B model** (5 tasks × 3 repeats)

| Strategy | Success | Median total latency | Note |
|---|---|---|---|
| Single shot, temperature 0 (step 4) | 20 % | 2.2 s | |
| Repair loop, 3 attempts, failing scenario sent back | 20 % | 7.3 s | 12/12 failing loops stopped because the model returned the same code |
| Repair loop, compiler error only | 20 % | 7.0 s | identical to full feedback: the content of the feedback is ignored |
| Repair loop, retries at temperature 0.7 | 20 % | 7.3 s | 9/12 failing loops still repeated the code |
| **Best-of-5, temperature 0.8 (verifier-guided sampling)** | **33 %** | 15.5 s | +13 points for ~7× the latency |

The 1.5B model stays at 0 % with every strategy.

**Lever 2: model size** (single shot, temperature 0, all models local except Haiku)

| Model | Memory (Q4) | Valid code | Success | Success, missing `END_FUNCTION_BLOCK` added | Median latency |
|---|---|---|---|---|---|
| qwen2.5-coder:1.5b | ~1 GB | 20 % | 0 % | | 0.8 s |
| qwen2.5-coder:7b | 4.7 GB | 100 % | 20 % | 20 % | 2.2 s |
| qwen2.5-coder:14b | 9.0 GB | 40 % | 20 % | **40 %** | 5.3 s |
| qwen2.5-coder:32b | 19 GB | 100 % | **60 %** | 60 % | 9.3 s |
| Claude Haiku 5.5 (API) | | 93 % | 87 % | | 3.6 s |

The last success column re-judges the same answers after adding a forgotten `END_FUNCTION_BLOCK` ([`scripts/rescore.py`](scripts/rescore.py)), to separate format errors from logic errors.

What the numbers say:
- **Self-repair does not work for small models here.** They do not use the feedback: they return the same code, whatever the feedback says. Reading the 1.5B answers explains why: it invents keywords (`START`, `PROCEDURE`), uses `TIME(0)` as a function and never uses a timer block. It lacks knowledge of the language, so pointing at an error does not help.
- **Sampling helps a little, size helps a lot.** Best-of-5 brings the 7B from 20 % to 33 %; going to 32B brings it to 60 % in a single shot.
- **The 14B looked worse than the 7B because of format, not logic.** 6 of its 15 answers omit `END_FUNCTION_BLOCK` (the CODESYS convention) despite the prompt; with the line added, it rises from 20 % to 40 %, and success increases with size (0 → 20 → 40 → 60 %). A free automatic post-fix recovers these answers.
- **No local model solves task 04** (motor feedback with timeout and latched fault), the hardest one.
- **The cheap cloud model still wins on this benchmark:** Haiku reaches 87 % for under $0.001 per successful task, while the best local model needs 19 GB of memory for 60 %.

**Checking the judge.** Failures were read by hand: the 1.5B and 7B failures are real errors (invented syntax, wrong logic), and across all Haiku and Sonnet runs only one behaviour failure remains, which contradicts an explicit line of the spec. One 14B answer uses `METHOD`, which is valid in IEC 61131-3 (3rd edition) but outside the subset the prompt allows: it is counted as a failure and listed as a limitation.

### Step 5: how much of this is chance? (8 December 2026)

95 % confidence intervals (Wilson) on 15 runs per configuration ([`scripts/stats.py`](scripts/stats.py)):

| Configuration | Success | 95 % CI |
|---|---|---|
| Claude Haiku, single shot | 13/15 (87 %) | [62 %, 96 %] |
| Claude Sonnet, single shot | 12/15 (80 %) | [55 %, 93 %] |
| Qwen 32B, single shot | 9/15 (60 %) | [36 %, 80 %] |
| Qwen 7B, best-of-5 | 5/15 (33 %) | [15 %, 58 %] |
| Qwen 7B, single shot or repair loop | 3/15 (20 %) | [7 %, 45 %] |
| Qwen 14B, single shot | 3/15 (20 %) | [7 %, 45 %] |
| Qwen 1.5B, every strategy | 0/15 (0 %) | [0 %, 20 %] |

Paired comparisons on the same 15 runs (exact McNemar test):

| Comparison | Runs won only by A / only by B | p | Verdict |
|---|---|---|---|
| Qwen 7B single vs best-of-5 | 0 / 2 | 0.50 | not significant |
| Qwen 32B vs Claude Haiku | 2 / 6 | 0.29 | not significant |
| Qwen 1.5B vs Qwen 32B | 0 / 9 | 0.004 | significant |
| Qwen 7B vs Claude Haiku | Haiku wins at least 10 more runs | ≤ 0.02 | significant |

What survives: **small local models (≤ 14B) are clearly below the cloud models, and the 32B is clearly above the 1.5B.** What does not, yet: best-of-5 vs single shot, and 32B vs Haiku. A non-significant result is not proof of equality; it means 5 tasks are too few to tell. The intervals are also optimistic: repeats of the same task at temperature 0 are nearly identical, so the effective sample size is closer to 5 than 15. More tasks is the main next step for the benchmark.

### Step 7: local first, cloud only when needed (12 December 2026)

A cascade sends every request to a local model first and escalates to Claude Haiku only when a trigger rejects the local answer. It is simulated from the recorded runs ([`scripts/cascade.py`](scripts/cascade.py)): for the same task and repeat, the cloud call would receive exactly the same prompt.

| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Cost / success | Median latency |
|---|---|---|---|---|---|---|
| Claude Haiku alone | | 87 % [62, 96] | 100 % | 0 | $0.00074 | 3.6 s |
| Qwen 7B → Haiku | tests | 87 % [62, 96] | 80 % | 0 | $0.00067 | 5.7 s |
| Qwen 7B → Haiku | compiler | 20 % [7, 45] | 0 % | **12** | $0 | 2.2 s |
| Qwen 14B → Haiku | tests | 87 % [62, 96] | 80 % | 0 | $0.00064 | 7.5 s |
| Qwen 14B → Haiku | compiler | 67 % [42, 85] | 60 % | 3 | $0.00050 | 7.5 s |
| **Qwen 32B → Haiku** | **tests** | **100 % [80, 100]** | **40 %** | 0 | **$0.00031** | 10.3 s |
| Qwen 32B → Haiku | compiler | 60 % [36, 80] | 0 % | 6 | $0 | 9.3 s |
| Qwen 32B few-shot → Haiku (step 8) | tests | 87 % [62, 96] | **20 %** | 0 | **$0.00020** | 9.1 s |
| Qwen 32B few-shot → Haiku (step 8) | compiler | 80 % [55, 93] | 0 % | 3 | $0 | 9.1 s |

*Trigger*: the local answer is kept if it passes the test scenarios (*tests*) or only if it compiles (*compiler*). *Silent failures*: wrong local answers accepted by the trigger, which would reach production without any alert.

What the numbers say:
- **With a behavioural check, 32B → Haiku avoids 60 % of cloud calls and solves every run**: the two models fail on different tasks, so the cascade does better than either alone. Cost per success is 2.4× lower than Haiku alone, at about 3× the latency.
- **Complementarity matters as much as local accuracy.** With the few-shot prompt, the 32B escalates only 20 % of runs (80 % of cloud calls avoided, cost per success 3.7× lower than Haiku alone), but the cascade drops to 87 %: the few-shot 32B now fails the blinker, the task Haiku also struggles with. The zero-shot 32B is weaker alone but fails on different tasks than Haiku, so its cascade reaches 100 %.
- **A cascade is only as good as its trigger.** With a compiler check only, the 7B never escalates (its code always compiles) and 12 wrong answers out of 15 pass silently. Valid-but-wrong code is the worst case for a cascade.
- Caveats: the *tests* trigger assumes test scenarios exist for every request, which is rarely true in practice; 100 % vs 87 % is 15 vs 13 successes and is not significant (exact McNemar p = 0.5); local inference is counted as free, which ignores hardware and energy.

### Step 8: one solved example in the prompt (few-shot, 12 December 2026)

Step 6 showed that small models fail because they do not know the language. The few-shot prompt adds one solved example before the task: a timed conveyor that uses `R_TRIG`, `TON`, `T#3s` and `END_FUNCTION_BLOCK`, without solving any of the 5 benchmark tasks (checked by a test).

| Model | Zero-shot: valid / success | Few-shot: valid / success | Paired runs won (zero / few) | Exact McNemar p |
|---|---|---|---|---|
| qwen2.5-coder:1.5b | 20 % / 0 % | 60 % / 0 % | 0 / 0 | 1 |
| qwen2.5-coder:7b | 100 % / 20 % | 100 % / **0 %** | 3 / 0 | 0.25 |
| qwen2.5-coder:14b | 40 % / 20 % | **100 %** / 40 % | 0 / 3 | 0.25 |
| qwen2.5-coder:32b | 100 % / 60 % | 100 % / **80 %** [55, 93] | 3 / 6 | 0.51 |

What the numbers say:
- **The example fixes format, not reasoning, for small models.** The 14B never forgets `END_FUNCTION_BLOCK` any more (40 → 100 % valid), which matches the lenient re-scoring of step 6 (40 %). The 1.5B now writes more valid code (20 → 60 %) but still never correct code.
- **The 32B benefits most:** it now solves tank filling and the motor feedback timeout, the task no local model had solved, and reaches 80 %, close to Haiku (87 %). It loses the blinker, though, so the trade is 6 runs won for 3 lost.
- **The same example hurts the 7B (20 → 0 %),** which loses the parts counter it solved before. A prompt change has to be measured per model; it cannot be assumed to help.
- None of these per-model changes is significant on 15 runs, and the effects go in both directions: few-shot is a model-specific setting, not a universal fix.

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

## Limitations
- 15 tasks written for this project: only large differences are statistically solid, and the task set has not been reviewed by an automation engineer.
- The local models run at temperature 0 and give almost the same answer at every repeat, so significance is computed per task. The Claude API's OpenAI-compatible endpoint rejects temperatures below 1 for these models, so Claude runs at its default temperature.
- The verifier is a simulator for a subset of IEC 61131-3, not a vendor compiler. Code outside the subset (e.g. `METHOD`, `CASE`) is rejected even when a vendor compiler would accept it; the prompt states the subset.
- The *tests* trigger of the cascade assumes test scenarios exist for every request; local inference is counted as free (no hardware or energy cost).
- The agent was run once per task (15 runs); the repair loop and best-of-N only on the first 5 tasks.

## Related work

Generating IEC 61131-3 Structured Text with language models is an active research topic: ST is rare in public training data, and a program that compiles can still behave wrongly when it runs.

- **Koziolek et al.** (ABB, 2023, [arXiv:2305.15809](https://arxiv.org/abs/2305.15809)): 100 natural-language prompts in 10 control-logic categories, an exploratory study evaluated by hand.
- **LLM4PLC** (Fakih et al., ICSE-SEIP 2024, [arXiv:2401.05443](https://arxiv.org/abs/2401.05443)): an iterative pipeline that guides generation with grammar checkers, compilers and model checkers, plus LoRA fine-tuning.
- **Agents4PLC** (Liu et al., 2024, [arXiv:2410.14209](https://arxiv.org/abs/2410.14209)): a multi-agent system built with LangGraph, evaluated on a benchmark of human-verified formal specifications and reference code.
- **Haag et al.** (Siemens, 2024, [arXiv:2410.22159](https://arxiv.org/abs/2410.22159)): compiler and LLM-judge feedback used to train a model for ST.
- **PLCWorld** (2026, [arXiv:2610.02982](https://arxiv.org/abs/2610.02982)): 100 tasks run in closed loop against a simulated plant, scoring task success and safety violations separately.
- **CycleBench** (2026, [arXiv:2610.28675](https://arxiv.org/abs/2610.28675)): 301 tasks and 684 scenarios, with every output compared after every scan; 84 % of outcomes compile but only 72 % behave correctly.

This project is similar in spirit to CycleBench's scan-by-scan evaluation, at a much smaller scale (15 tasks). Its focus is different: **small open-weight models running locally versus cloud models**, measured by **cost per solved task**, with a **local-to-cloud cascade** and **mutation testing of the test scenarios themselves**. Its tasks are new and unpublished, which limits the risk that models have memorized them; the price is a small benchmark in which only large differences are statistically significant.

## Roadmap

- [x] Step 0: project setup, local model served with Ollama through an OpenAI-compatible API
- [x] Step 1: measuring local inference (throughput, time to first token, prefill vs decode, temperature) for 1.5B and 7B models
- [x] Structured Text verifier and simulator: parser, semantic checks (declarations, types) and cycle-by-cycle execution with simulated timers
- [x] Step 2: 5 tasks (motor start/stop, tank filling, parts counter, motor feedback timeout, blinker), each with a reference solution, test scenarios and 17 mutants (plausible wrong programs the scenarios must reject)
- [x] Step 3: verifier that judges a raw model answer (extract, compile, interface, scenarios) and separates *valid* from *correct*
- [x] Step 4: benchmark runner (local models + Claude API through one client), JSONL logging, first results and error analysis
- [x] Step 5: Wilson confidence intervals and exact McNemar tests on paired runs
- [x] Step 6: repair loop (full or compiler-only feedback), verifier-guided sampling (best-of-N), model size (1.5B to 32B), lenient re-scoring
- [x] Step 7: simulated cascade (local model first, escalation to Claude Haiku) with a tests or compiler trigger
- [x] Step 8: few-shot prompt variant (one solved example teaching the syntax)
- [x] Step 9: key findings, interview summary ([`notes/pitch.md`](notes/pitch.md))
- [x] Step 10: 10 more tasks (15 in total, 51 mutants), quantization variants (Q8 vs Q4), verifier as an MCP server, LangGraph agent, charts, continuous integration 
- [ ] **Next:** more tasks again, and grammar-constrained generation
- [ ] Light fine-tuning (LoRA) of a small model on Structured Text

## Stack

Python · Ollama · Claude API (OpenAI-compatible endpoint) · pytest · Git

Runs on an Apple Silicon laptop (M4 Max, 64 GB) for the local models.

## Author

Maximilien Muller, 4th-year engineering student in Data Science & AI at ESIEE Paris.
