# Run of 2026-12-12 20:23, 15 tasks

## Memory of the loaded models

```
NAME                  ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:1.5b    d7372fd82851    1.7 GB    100% GPU     32768      llamacpp    4 minutes from now    
```

```
NAME                  ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL                   
qwen2.5-coder:7b      dae161e27b0e    5.7 GB    100% GPU     32768      llamacpp    4 minutes from now         
qwen2.5-coder:1.5b    d7372fd82851    1.7 GB    100% GPU     32768      llamacpp    About a minute from now    
```

```
NAME                 ID              SIZE     PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:14b    9ec8897f747e    12 GB    100% GPU     32768      llamacpp    4 minutes from now    
```

```
NAME                 ID              SIZE     PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:32b    b92d6a0bd47e    24 GB    100% GPU     32768      llamacpp    4 minutes from now    
```

```
NAME                              ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:7b-instruct-q8_0    7e480bd46127    8.9 GB    100% GPU     32768      llamacpp    4 minutes from now    
```

```
NAME                               ID              SIZE     PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:32b-instruct-q8_0    17c822ec821d    38 GB    100% GPU     32768      llamacpp    4 minutes from now    
```

## Agent (LangGraph + MCP)

### trigger: tests, cloud: claude-haiku
Success 14/15 = 93% [70%, 99%] | sent to cloud 47% | silent failures 0 | total cost $0.0066 | cost/success $0.00047 | median latency 14.0 s
### trigger: compiler, cloud: claude-haiku
Success 10/15 = 67% [42%, 85%] | sent to cloud 13% | silent failures 5 | total cost $0.0021 | cost/success $0.00021 | median latency 10.8 s

## Success and confidence intervals

| Configuration | Successes | Success | 95 % CI (Wilson) |
|---|---|---|---|
| qwen-32b+claude-haiku agent-tests-fewshot-fewshot | 14/15 | 93% | [70%, 99%] |
| claude-haiku single | 40/45 | 89% | [77%, 95%] |
| claude-sonnet single | 39/45 | 87% | [74%, 94%] |
| qwen-32b+claude-haiku agent-compiler-fewshot-fewshot | 10/15 | 67% | [42%, 85%] |
| qwen-32b single-fewshot | 24/45 | 53% | [39%, 67%] |
| qwen-32b single | 21/45 | 47% | [33%, 61%] |
| qwen-32b-q8 single | 20/45 | 44% | [31%, 59%] |
| qwen-32b-q8 single-fewshot | 18/45 | 40% | [27%, 55%] |
| qwen-7b bestof5 | 5/15 | 33% | [15%, 58%] |
| qwen-14b single-fewshot | 15/45 | 33% | [21%, 48%] |
| qwen-7b repair-full | 3/15 | 20% | [7%, 45%] |
| qwen-7b repair-compiler | 3/15 | 20% | [7%, 45%] |
| qwen-7b repair-full-rt0.7 | 3/15 | 20% | [7%, 45%] |
| qwen-7b single | 6/45 | 13% | [6%, 26%] |
| qwen-14b single | 6/45 | 13% | [6%, 26%] |
| qwen-7b single-fewshot | 6/45 | 13% | [6%, 26%] |
| qwen-1.5b single-fewshot | 3/45 | 7% | [2%, 18%] |
| qwen-1.5b single | 0/45 | 0% | [0%, 8%] |
| qwen-1.5b repair-full | 0/15 | 0% | [0%, 20%] |
| qwen-1.5b repair-compiler | 0/15 | 0% | [0%, 20%] |
| qwen-1.5b bestof5 | 0/15 | 0% | [0%, 20%] |
| qwen-7b-q8 single | 0/45 | 0% | [0%, 8%] |
qwen-7b single vs qwen-7b single-fewshot on 45 paired runs: 6 won only by A, 6 won only by B, McNemar exact p = 1.000
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-14b single vs qwen-14b single-fewshot on 45 paired runs: 0 won only by A, 9 won only by B, McNemar exact p = 0.004
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-32b single vs qwen-32b single-fewshot on 45 paired runs: 9 won only by A, 12 won only by B, McNemar exact p = 0.664
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-7b single vs qwen-7b-q8 single on 45 paired runs: 6 won only by A, 0 won only by B, McNemar exact p = 0.031
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-32b single vs qwen-32b-q8 single on 45 paired runs: 5 won only by A, 4 won only by B, McNemar exact p = 1.000
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-32b single-fewshot vs claude-haiku single on 45 paired runs: 1 won only by A, 17 won only by B, McNemar exact p = 0.000
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).
qwen-14b single vs claude-haiku single on 45 paired runs: 0 won only by A, 34 won only by B, McNemar exact p = 0.000
p < 0.05: difference unlikely to be chance. p >= 0.05: not enough evidence (not proof of equality).

## Cascade

| Configuration | Trigger | Success [95 % CI] | Sent to cloud | Silent failures | Total cost ($) | Cost / success ($) | Median latency (s) |
|---|---|---|---|---|---|---|---|
| claude-haiku single alone | - | 89% [77%, 95%] | 0% | 0 | 0.0343 | 0.00086 | 5.7 |
| qwen-7b single alone | - | 13% [6%, 26%] | 0% | 0 | 0.0000 | 0.00000 | 4.1 |
| qwen-7b single → claude-haiku single | tests | 89% [77%, 95%] | 87% | 0 | 0.0318 | 0.00080 | 9.2 |
| qwen-7b single → claude-haiku single | compiler | 42% [29%, 57%] | 33% | 24 | 0.0151 | 0.00079 | 4.1 |
| qwen-14b single alone | - | 13% [6%, 26%] | 0% | 0 | 0.0000 | 0.00000 | 7.2 |
| qwen-14b single → claude-haiku single | tests | 89% [77%, 95%] | 87% | 0 | 0.0302 | 0.00076 | 11.4 |
| qwen-14b single → claude-haiku single | compiler | 51% [37%, 65%] | 47% | 18 | 0.0176 | 0.00077 | 7.7 |
| qwen-32b single alone | - | 47% [33%, 61%] | 0% | 0 | 0.0000 | 0.00000 | 10.6 |
| qwen-32b single → claude-haiku single | tests | 96% [85%, 99%] | 53% | 0 | 0.0211 | 0.00049 | 12.0 |
| qwen-32b single → claude-haiku single | compiler | 60% [45%, 73%] | 13% | 18 | 0.0061 | 0.00023 | 10.6 |
| qwen-32b single-fewshot alone | - | 53% [39%, 67%] | 0% | 0 | 0.0000 | 0.00000 | 11.4 |
| qwen-32b single-fewshot → claude-haiku single | tests | 91% [79%, 96%] | 47% | 0 | 0.0192 | 0.00047 | 14.7 |
| qwen-32b single-fewshot → claude-haiku single | compiler | 67% [52%, 79%] | 13% | 15 | 0.0051 | 0.00017 | 11.4 |

Sent to cloud = share of runs escalated. Silent failures = wrong local answers accepted by the trigger.

## Format errors (lenient re-scoring)

| Model | n | Strict success | Lenient success | END_FUNCTION_BLOCK added |
|---|---|---|---|---|
| qwen-7b | 90 | 13% | 13% | 6 |
| qwen-32b-q8 | 90 | 42% | 42% | 0 |
| qwen-32b | 90 | 50% | 50% | 0 |
| qwen-7b-q8 | 45 | 0% | 0% | 0 |
| qwen-14b | 90 | 23% | 27% | 6 |
| qwen-1.5b | 90 | 3% | 3% | 0 |
| claude-haiku | 45 | 89% | 89% | 0 |
| claude-sonnet | 45 | 87% | 87% | 0 |

## qwen-7b: zero-shot vs few-shot (repeat 0)

| Task | Zero-shot | Few-shot | Few-shot failure |
|---|---|---|---|
| 01_motor_start_stop | simulation | simulation | 0/4 scenarios passed. First failure: scenario 'off_at_startup_then_start_latches', step 2: expected Motor = True, got Fa |
| 02_tank_fill | simulation | simulation | 1/3 scenarios passed. First failure: scenario 'full_fill_cycle_with_hysteresis', step 1: expected Pump = True, got False |
| 03_parts_counter | PASS | simulation | 3/4 scenarios passed. First failure: scenario 'reset_clears_count', step 6: expected BatchDone = False, got True (inputs |
| 04_motor_feedback_timeout | simulation | simulation | 0/5 scenarios passed. First failure: scenario 'normal_start_with_feedback', step 2: expected Motor = True, got False (in |
| 05_blinker | simulation | simulation | 0/2 scenarios passed. First failure: scenario 'blinks_500ms_on_500ms_off', step 2: expected Lamp = False, got True (inpu |
| 06_two_hand_control | parse | semantic | semantic error: line 29: R_TRIG has no member ET (outputs: Q) |
| 07_alarm_ack | simulation | simulation | 1/4 scenarios passed. First failure: scenario 'raise_acknowledge_clear', step 4: expected Horn = False, got True (inputs |
| 08_star_delta | parse | simulation | 0/3 scenarios passed. First failure: scenario 'star_pause_then_delta', step 3: expected Star = False, got True (inputs:  |
| 09_traffic_light | parse | parse | parse error: line 16: CASE: CASE is not supported yet, use IF / ELSIF |
| 10_pump_alternation | simulation | PASS |  |
| 11_high_level_alarm | parse | simulation | 0/2 scenarios passed. First failure: scenario 'alarm_after_two_seconds_with_hysteresis', step 3: expected HighAlarm = Tr |
| 12_debounce | simulation | PASS |  |
| 13_up_down_counter | PASS | simulation | 2/4 scenarios passed. First failure: scenario 'count_up_to_the_limit', step 1: expected AtZero = True, got False (inputs |
| 14_run_time_counter | semantic | simulation | 0/2 scenarios passed. First failure: scenario 'counts_running_seconds_across_stops', step 2: expected RunSeconds = 3, go |
| 15_door_interlock | simulation | parse | parse error: line 21: expected ':=' or '(' after MACHINELATCH |

### 03_parts_counter, zero-shot (PASS)

```st
FUNCTION_BLOCK FB_PartsCounter
VAR_INPUT
    Sensor : BOOL;
    Reset : BOOL;
    Target : INT;
END_VAR
VAR_OUTPUT
    Count : INT;
    BatchDone : BOOL;
END_VAR
VAR
    R : R_TRIG;
END_VAR

IF Reset THEN
    Count := 0;
    BatchDone := FALSE;
END_IF;

R(CLK := Sensor);
IF R.Q THEN
    Count := Count + 1;
    IF Target > 0 AND Count >= Target THEN
        BatchDone := TRUE;
    END_IF;
END_IF;

END_FUNCTION_BLOCK
```

### 03_parts_counter, few-shot (simulation)

```st
FUNCTION_BLOCK FB_PartsCounter
VAR_INPUT
    Sensor : BOOL;
    Reset : BOOL;
    Target : INT;
END_VAR
VAR_OUTPUT
    Count : INT;
    BatchDone : BOOL;
END_VAR
VAR
    PartEdge : R_TRIG;   (* detects the rising edge of Sensor *)
END_VAR

PartEdge(CLK := Sensor);
IF PartEdge.Q AND NOT Reset THEN
    Count := Count + 1;
END_IF;

BatchDone := (Count >= Target) AND (Target > 0);
IF Reset THEN
    Count := 0;
END_IF;
END_FUNCTION_BLOCK
```
