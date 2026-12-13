# Results: 15 tasks × 3 repeats (12 and 13 December 2026)

Every saved answer is judged by the final version of the verifier (`--rejudge`), so all configurations share the same judge. Raw log of the 12 December run, with the verdicts recorded at the time: [`results/SUMMARY.md`](../results/SUMMARY.md). Earlier experiments on the first 5 tasks: [history.md](history.md).


<picture>
  <source media="(prefers-color-scheme: dark)" srcset="success_by_model-dark.png">
  <img alt="Task success by model and prompt, with 95 % confidence intervals" src="success_by_model.png">
</picture>

| Model | Memory in use | Zero-shot success | Few-shot success | Median latency | Cost per solved task |
|---|---|---|---|---|---|
| qwen2.5-coder:1.5b | 1.7 GB | 0 % | 7 % | 1.1 s | $0 |
| qwen2.5-coder:7b | 5.7 GB | 13 % | 13 % | 4.1 s | $0 |
| qwen2.5-coder:14b | 12 GB | 13 % | 33 % | 7.2 s | $0 |
| qwen2.5-coder:32b | 24 GB | 47 % | 53 % | 10.6 s | $0 |
| qwen2.5-coder:7b, Q8 | 8.9 GB | 0 % | | 4.0 s | $0 |
| qwen2.5-coder:32b, Q8 | 38 GB | 44 % | 40 % | 14.6 s | $0 |
| Claude Haiku 5.5 | cloud | 91 % (96 % format fixed) | | 5.7 s | $0.00084 |
| Claude Sonnet 5.5 | cloud | 87 % (98 % format fixed) | | 5.9 s | $0.0098 |

*Memory in use*: size reported by Ollama for the loaded model with a 32k-token context (weights plus KV cache). Local models are Q4_K_M unless marked Q8. *Format fixed*: a forgotten `END_FUNCTION_BLOCK` added or a variable named like a type (`tOn`) renamed, then judged again ([`scripts/rescore.py`](../scripts/rescore.py)). Latencies are on an M4 Max under sustained load (the GPU throttles at about 80 °C). Retrieval-augmented prompts are in the [Retrieval](#retrieval-rag) section below.

**Cascade and agent** (local model first, Claude Haiku only when the trigger rejects the answer):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cost_per_success-dark.png">
  <img alt="Cost per solved task: cloud alone vs local-to-cloud cascade" src="cost_per_success.png">
</picture>

| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Cost per success | Median latency |
|---|---|---|---|---|---|---|
| Claude Haiku alone | | 91 % [79, 96] | 100 % | 0 | $0.00084 | 5.7 s |
| **32B → Haiku** (simulated) | tests | **98 % [88, 100]** | **53 %** | 0 | **$0.00048** | 12.0 s |
| 32B few-shot → Haiku (simulated) | tests | 91 % [79, 96] | 47 % | 0 | $0.00047 | 14.7 s |
| 32B RAG → Haiku (simulated) | tests | 91 % [79, 96] | 53 % | 0 | $0.00057 | 16.4 s |
| **32B few-shot → Haiku, LangGraph agent + MCP** (real, 15 runs) | tests | **93 % [70, 99]** | **47 %** | 0 | $0.00047 | 14.0 s |
| 32B → Haiku (simulated) | compiler | 60 % [45, 73] | 13 % | **18** | $0.00023 | 10.6 s |
| 32B RAG → Haiku (simulated) | compiler | 53 % [39, 67] | 7 % | **21** | $0.00007 | 13.0 s |
| 32B few-shot → Haiku, agent (real) | compiler | 67 % [42, 85] | 13 % | 5 | $0.00021 | 10.8 s |

*Silent failures*: wrong local answers accepted by the trigger. The *tests* trigger assumes test scenarios exist for every request.

**Why the cascade beats Haiku alone** (98 % against 91 %): Haiku fails the blinker (task 05) at every repeat, while the 32B solves it. Haiku's phase variable starts at `FALSE`, so when `Enable` is already true at the first scan the lamp starts OFF, although the specification says the first phase is ON. The code compiles; only the simulation catches it. The two models fail on different tasks, so the cascade covers Haiku's blind spot.

**Which differences are real?** Repeats of a task at temperature 0 are nearly identical, so the comparison counts a task as solved when most of its repeats are, then applies an exact McNemar test on the 15 tasks ([`scripts/stats.py`](../scripts/stats.py)):

| Comparison | Per run (45) | Per task (15) | Verdict |
|---|---|---|---|
| 32B few-shot vs Claude Haiku | 0 vs 17, p < 0.001 | 0 vs 6, p = 0.031 | significant |
| 14B vs Claude Haiku | 0 vs 35, p < 0.001 | 0 vs 12, p < 0.001 | significant |
| 14B zero-shot vs few-shot | 0 vs 9, p = 0.004 | 0 vs 3, p = 0.25 | not significant |
| 7B Q4 vs 7B Q8 | 6 vs 0, p = 0.031 | 2 vs 0, p = 0.50 | not significant |
| 32B Q4 vs 32B Q8 | 5 vs 4, p = 1 | 2 vs 1, p = 1 | no difference |

With 15 tasks, the per-task test needs a difference of about 6 tasks to 0, or 8 to 1, to reach p < 0.05.

**Checking the judge.** Every answer was re-judged with the final verifier. One verdict changed: a Haiku answer had been rejected for an IEC typed literal (`DINT#1`), which the simulator now accepts. The other parse errors of Claude are all the same naming clash (`tOn : TON`). Local parse errors include `CASE` statements, which the prompt explicitly forbids, and members that do not exist (`R_TRIG.ET`). The 7B's few-shot failures show it copying the example: `IF ButtonEdge.Q AND NOT Cancel` in the example becomes `IF PartEdge.Q AND NOT Reset` in its parts counter, with the reset in the wrong place.

## Retrieval (RAG)

**Protocol.** Each task gets one solved task as an earlier exchange of the conversation: its specification, then its verified code. Four prompts, on the same 15 tasks × 3 repeats:

| Prompt | Shown before the request |
|---|---|
| Zero-shot | nothing |
| Few-shot | one fixed, hand-written example |
| Random | one of the 14 other tasks, drawn with a fixed seed |
| RAG | the most similar of the 14 other tasks: BM25 on the specifications (k1 = 1.5, b = 0.75), never the task itself (leave-one-out) |

The random and RAG prompts have the same shape and length (a real task with verified code), so their difference measures the retrieval itself, not the presence of an example. Code: [`slm_plc_bench/rag.py`](../slm_plc_bench/rag.py). The task retrieved for each task, with the words that weigh most in the match: `python -m scripts.show_retrieval`.

| Model | Zero-shot | Few-shot | Random | RAG |
|---|---|---|---|---|
| qwen2.5-coder:1.5b | 0 % [0, 8] | 7 % [2, 18] | 0 % [0, 8] | 0 % [0, 8] |
| qwen2.5-coder:7b | 13 % [6, 26] | 13 % [6, 26] | 13 % [6, 26] | 33 % [21, 48] |
| qwen2.5-coder:14b | 13 % [6, 26] | 33 % [21, 48] | 40 % [27, 55] | 53 % [39, 67] |
| qwen2.5-coder:32b | 47 % [33, 61] | 53 % [39, 67] | 47 % [33, 61] | 47 % [33, 61] |

| Comparison (exact McNemar) | Per run (45) | Per task (15) | Verdict |
|---|---|---|---|
| 7B zero-shot vs RAG | 0 vs 9, p = 0.004 | 0 vs 3, p = 0.25 | not significant |
| 7B random vs RAG | 3 vs 12, p = 0.035 | 1 vs 4, p = 0.38 | not significant |
| 14B zero-shot vs RAG | 3 vs 21, p < 0.001 | 1 vs 7, p = 0.070 | not significant |
| 14B zero-shot vs random | 0 vs 12, p < 0.001 | 0 vs 4, p = 0.125 | not significant |
| 14B random vs RAG | 6 vs 12, p = 0.24 | 2 vs 4, p = 0.69 | not significant |
| 32B random vs RAG | 6 vs 6, p = 1 | 2 vs 2, p = 1 | no difference |

The per-run p-values of the 7B look significant, but its repeats are near-copies of each other, not independent runs: the per-task test is the one to read.

**What the models do with the example** (`python -m scripts.rag_analysis results/*.jsonl --model qwen-14b`):

- For the 14B, retrieval beats the random control on 4 tasks (10, 11, 12, 14) and loses 2 (07, 15). On two of the four wins (10 and 14), the retrieved task is 06, the two-hand control, which BM25 matched on common words (*two, both, first*; *also, may, before*): with 14 short documents, the IDF weighting does not discount such words enough. Most of the 14B's gain does not come from relevance.
- For the 7B, a random example changes nothing (13 %, as zero-shot). The retrieved one wins 4 tasks against the control (09, 11, 12, 13), each time with a related task, and loses one: task 10, where BM25 picked task 06 on common words. The weaker model seems to need a close example, where the 14B profits from any.
- Solved answers reuse more of the example than failed ones (median share of the example found in the answer, difflib on tokens: 0.39 against 0.26 for the 14B, 0.45 against 0.32 for the 7B): the model succeeds when the example is close enough to adapt. No task's verified code passes another task verbatim (all 210 pairs are checked by [`tests/test_rag.py`](../tests/test_rag.py)), so every success needs adaptation.
- The 32B gains nothing. Against zero-shot, retrieval wins tasks 02, 11 and 14 and loses 05, 07 and 15. The alarm acknowledgement (07) fails with any example, fixed, random or retrieved, while the zero-shot prompt solves it.
- The example doubles the prompt (median 395 tokens zero-shot, 830 with RAG). Latency does not change for the 7B and 14B; the 32B's latencies (10.6 s zero-shot, 12.8 s RAG, 14.1 s random) are mixed with thermal throttling, the random run being the last of a long session.

**RAG in the cascade.** Retrieval does not help the cascade: 32B RAG → Haiku solves 91 % of runs at $0.00057 per success, against 98 % at $0.00048 without retrieval. With the compiler as trigger it is worse: the RAG answers compile more often (93 % accepted, against 87 %) without being correct more often, so 21 wrong programs are accepted silently instead of 18. The example makes the code look right more often than it makes it right.

**Checking the judge before the run.** Before the RAG runs, every task's verified code was run against every other task. Task 04's code (a motor with a feedback timeout), copied verbatim, passed task 01 (motor start/stop): no scenario of task 01 kept the motor running long enough for task 04's missing-feedback fault to stop it. Task 01 now checks that the motor is still on after a minute, with a new mutant that stops it after a timer (52 mutants in total), and the cross-check is a test. Re-judging every earlier answer with the stricter task changed no verdict.

**Choices fixed before the runs.** One example (k = 1), like the few-shot prompt; the random seed and the BM25 parameters were not changed afterwards. The common-word matches of BM25 were left as they are: tuning the retriever on the 15 test tasks would fit it to them.

**Reading.** On this benchmark, a solved example helps the 7B and the 14B. For the 14B, most of the gain comes from seeing any real Structured Text that the verifier accepts; the 7B gains only from a related example; the 32B gains nothing. None of these differences is significant on 15 tasks: they are leads, not conclusions. A larger library (vendor function blocks, documentation) and embeddings instead of BM25 are the natural next steps; the protocol (same-shape random control, leave-one-out, per-task test) would stay the same.
