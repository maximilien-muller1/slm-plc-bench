"""Tests of the retrieval-augmented prompts: BM25, leave-one-out, random control, prompt structure."""

import math
from pathlib import Path

from pytest import approx

from scripts.stats import label
from slm_plc_bench import experiment
from slm_plc_bench.llm import Completion, ModelConfig
from slm_plc_bench.prompts import task_messages
from slm_plc_bench.rag import BM25, examples_for, random_tasks, similar_tasks, tokenize
from slm_plc_bench.tasks import load_tasks
from slm_plc_bench.verify import rejudge, verify

TASKS = load_tasks(Path(__file__).parent.parent / "tasks")
BY_ID = {t.id: t for t in TASKS}


def test_tokenize_lowercases_and_splits():
    assert tokenize("Motor ON, T#3s!") == ["motor", "on", "t", "3s"]


def test_idf_gives_rare_words_more_weight():
    bm25 = BM25(["pump tank level", "pump motor", "pump valve"])
    assert bm25.idf["pump"] == approx(math.log(1 + 0.5 / 3.5))   # in every document: almost no weight
    assert bm25.idf["level"] > bm25.idf["pump"]


def test_repeating_a_word_helps_less_and_less():
    bm25 = BM25(["pump valve", "pump pump"], b=0)       # b = 0: no length effect, only saturation
    once, twice = bm25.word_score("pump", 0), bm25.word_score("pump", 1)
    assert once < twice < 2 * once


def test_bm25_ranks_the_document_sharing_rare_words_first():
    scores = BM25(["the pump starts", "the timer counts seconds", "the the the"]).scores("a timer for seconds")
    assert scores.index(max(scores)) == 1


def test_explain_lists_the_words_behind_a_score():
    bm25 = BM25(["the pump starts", "the timer counts seconds"])
    words = [w for w, _ in bm25.explain("timer seconds pump", 1)]
    assert set(words) == {"timer", "seconds"}


def test_similar_tasks_never_returns_the_task_itself():
    for task in TASKS:
        found = similar_tasks(task, TASKS, k=3)
        assert len(found) == 3 and task.id not in [t.id for t in found]


def test_similar_tasks_finds_the_obvious_neighbours():
    assert similar_tasks(BY_ID["03_parts_counter"], TASKS)[0].id == "13_up_down_counter"
    assert similar_tasks(BY_ID["05_blinker"], TASKS)[0].id == "09_traffic_light"


def test_random_control_is_reproducible_and_leave_one_out():
    for task in TASKS:
        drawn = random_tasks(task, TASKS)
        assert drawn == random_tasks(task, TASKS)       # the same example at every repeat
        assert drawn[0].id != task.id


def test_examples_for_each_prompt():
    task = TASKS[0]
    assert examples_for(task, TASKS, "zero-shot") == []
    assert examples_for(task, TASKS, "few-shot") == []
    assert examples_for(task, TASKS, "rag") == similar_tasks(task, TASKS)
    assert examples_for(task, TASKS, "random") == random_tasks(task, TASKS)


def test_example_is_shown_as_a_solved_exchange():
    task = TASKS[0]
    example = similar_tasks(task, TASKS)[0]
    messages = task_messages(task, "rag", [example])
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert example.spec in messages[1]["content"]
    assert example.reference.strip() in messages[2]["content"]
    assert task.spec in messages[3]["content"]


def test_no_task_ever_sees_its_own_solution():
    for task in TASKS:
        for prompt in ("rag", "random"):
            messages = task_messages(task, prompt, examples_for(task, TASKS, prompt))
            assert all(task.reference.strip() not in m["content"] for m in messages)


def test_run_one_records_the_examples(monkeypatch):
    seen = []

    def fake_call(cfg, messages, temperature=0.0):
        seen.append(messages)
        return Completion("no code", 10, 5, 1.0)
    monkeypatch.setattr(experiment, "call_model", fake_call)
    task = TASKS[0]
    example = similar_tasks(task, TASKS)[0]
    record = experiment.run_one(ModelConfig("fake", "fake", "url"), task, 0, prompt="rag", examples=[example])
    assert record["prompt"] == "rag" and record["examples"] == [example.id]
    assert len(seen[0]) == 4


def test_labels_of_the_new_prompts():
    assert label({"model": "qwen-7b", "prompt": "rag"}) == "qwen-7b single-rag"
    assert label({"model": "qwen-7b", "prompt": "random"}) == "qwen-7b single-random"
    assert label({"model": "qwen-7b", "prompt": "few-shot"}) == "qwen-7b single-fewshot"


def test_no_task_is_solved_by_copying_another_tasks_code():
    """A retrieved example copied verbatim must never pass: success with RAG has to come from adapting it."""
    for task in TASKS:
        for other in TASKS:
            if other.id != task.id:
                assert not verify(f"```st\n{other.reference}\n```", task).passed, (task.id, other.id)


def test_rejudge_applies_the_current_verifier():
    task, copied = BY_ID["01_motor_start_stop"], BY_ID["04_motor_feedback_timeout"]
    old = {"task": task.id, "passed": True, "valid": True, "stage": "simulation",
           "answer": f"```st\n{copied.reference}\n```"}             # accepted before task 01 checked long runs
    assert rejudge(old, task)["passed"] is False
    assert rejudge({"task": task.id, "passed": True}, task)["passed"] is True   # no saved answer: kept as is
