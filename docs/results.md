# Results: 15 tasks × 3 repeats (12 December 2026)

Raw summary of the run: [`results/SUMMARY.md`](../results/SUMMARY.md). Earlier experiments on the first 5 tasks: [history.md](history.md).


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
| Claude Haiku 5.5 | cloud | 89 % (91 % re-judged, 96 % format fixed) | | 5.7 s | $0.00086 |
| Claude Sonnet 5.5 | cloud | 87 % (98 % format fixed) | | 5.9 s | $0.0098 |

*Memory in use*: size reported by Ollama for the loaded model with a 32k-token context (weights plus KV cache). Local models are Q4_K_M unless marked Q8. *Re-judged*: the same answers judged by the corrected verifier. *Format fixed*: a forgotten `END_FUNCTION_BLOCK` added or a variable named like a type (`tOn`) renamed, then judged again ([`scripts/rescore.py`](../scripts/rescore.py)). Latencies are on an M4 Max under sustained load (the GPU throttles at about 80 °C).

**Cascade and agent** (local model first, Claude Haiku only when the trigger rejects the answer):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cost_per_success-dark.png">
  <img alt="Cost per solved task: cloud alone vs local-to-cloud cascade" src="cost_per_success.png">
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

**Which differences are real?** Repeats of a task at temperature 0 are nearly identical, so the comparison counts a task as solved when most of its repeats are, then applies an exact McNemar test on the 15 tasks ([`scripts/stats.py`](../scripts/stats.py)):

| Comparison | Per run (45) | Per task (15) | Verdict |
|---|---|---|---|
| 32B few-shot vs Claude Haiku | 1 vs 17, p < 0.001 | 0 vs 6, p = 0.031 | significant |
| 14B vs Claude Haiku | 0 vs 34, p < 0.001 | 0 vs 12, p < 0.001 | significant |
| 14B zero-shot vs few-shot | 0 vs 9, p = 0.004 | 0 vs 3, p = 0.25 | not significant |
| 7B Q4 vs 7B Q8 | 6 vs 0, p = 0.031 | 2 vs 0, p = 0.50 | not significant |
| 32B Q4 vs 32B Q8 | 5 vs 4, p = 1 | 2 vs 1, p = 1 | no difference |

**Checking the judge.** Every answer was re-judged with the current verifier: one Haiku answer had been rejected for an IEC typed literal (`DINT#1`), which the simulator now accepts. The other parse errors of Claude are all the same naming clash (`tOn : TON`). Local parse errors include `CASE` statements, which the prompt explicitly forbids, and members that do not exist (`R_TRIG.ET`). The 7B's few-shot failures show it copying the example: `IF ButtonEdge.Q AND NOT Cancel` in the example becomes `IF PartEdge.Q AND NOT Reset` in its parts counter, with the reset in the wrong place.
