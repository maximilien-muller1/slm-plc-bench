"""Tests of the model client. The live test needs a local Ollama server and is skipped without one (e.g. in CI)."""

import urllib.request

import pytest

from slm_plc_bench.llm import complete, throughput


def ollama_running() -> bool:
    """True if a local Ollama server answers."""
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=1)
        return True
    except OSError:
        return False


@pytest.mark.skipif(not ollama_running(), reason="needs a local Ollama server")
def test_complete_returns_text_and_tokens():
    result = complete("qwen2.5-coder:1.5b", [{"role": "user", "content": "Say hello"}])
    assert result.text != ""
    assert result.prompt_tokens > 0
    assert result.completion_tokens > 0
    assert result.latency_s > 0


def test_throughput_simple_case():
    assert throughput(100, 2.0) == 50.0


def test_throughput_rejects_zero_latency():
    with pytest.raises(ValueError):
        throughput(100, 0.0)
