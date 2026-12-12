"""Model calls: local models (Ollama) and cloud models (API) through the same code path.

Both Ollama and the Claude API expose an OpenAI-compatible endpoint, so a single client
library serves every model and the comparison stays fair: same prompt, same parameters.
"""

import os
import time
from dataclasses import dataclass

from openai import OpenAI


@dataclass
class Completion:
    """Result of one model call."""

    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float                                   # wall-clock time of the whole call
    cost_usd: float = 0.0                              # 0 for local models
    finish_reason: str = ""                            # "length" means the answer was cut by max_tokens


@dataclass
class ModelConfig:
    """Everything needed to call one model."""

    name: str                                          # short name used in results, e.g. "qwen-7b"
    model_id: str                                      # name expected by the server, e.g. "qwen2.5-coder:7b"
    base_url: str
    api_key_env: str | None = None                     # environment variable holding the key; None = no key
    price_in_per_mtok: float = 0.0                     # USD per million input tokens
    price_out_per_mtok: float = 0.0                    # USD per million output tokens
    send_temperature: bool = True                      # Claude 5.x rejects temperatures < 1 through this endpoint


OLLAMA_URL = "http://localhost:11434/v1"
client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")   # default local client, used by the speed measurements
_clients = {OLLAMA_URL: client}                        # one client per server, created once


def get_client(cfg: ModelConfig) -> OpenAI:
    """Return the client for this model's server, creating it on first use."""
    if cfg.base_url not in _clients:
        key = os.environ.get(cfg.api_key_env or "", "")   # keys come from the environment, never from the code
        if cfg.api_key_env and not key:
            raise RuntimeError(f"environment variable {cfg.api_key_env} is not set")
        _clients[cfg.base_url] = OpenAI(base_url=cfg.base_url, api_key=key or "none")
    return _clients[cfg.base_url]


def cost_usd(cfg: ModelConfig, prompt_tokens: int, completion_tokens: int) -> float:
    """Cost of one call: tokens times price per million."""
    return (prompt_tokens * cfg.price_in_per_mtok + completion_tokens * cfg.price_out_per_mtok) / 1_000_000


def call_model(cfg: ModelConfig, messages: list[dict], temperature: float = 0.0, max_tokens: int = 4000) -> Completion:
    """Call any model (local or cloud) and measure latency, tokens and cost."""
    kwargs = {"model": cfg.model_id, "messages": messages, "max_tokens": max_tokens}
    if cfg.send_temperature:
        kwargs["temperature"] = temperature
    start = time.perf_counter()
    response = get_client(cfg).chat.completions.create(**kwargs)
    latency = time.perf_counter() - start
    usage = response.usage
    return Completion(
        text=response.choices[0].message.content or "",
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        latency_s=latency,
        cost_usd=cost_usd(cfg, usage.prompt_tokens, usage.completion_tokens),
        finish_reason=response.choices[0].finish_reason or "",
    )


def complete(model: str, messages: list[dict], temperature: float = 0.0) -> Completion:
    """Shortcut: call a local Ollama model by its Ollama name."""
    return call_model(ModelConfig(name=model, model_id=model, base_url=OLLAMA_URL), messages, temperature)


def throughput(completion_tokens: int, latency_s: float) -> float:
    """Generation speed in tokens per second."""
    if latency_s <= 0:
        raise ValueError("latency must be positive")
    return completion_tokens / latency_s
