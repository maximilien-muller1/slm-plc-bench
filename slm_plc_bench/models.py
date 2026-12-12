"""Models compared in the benchmark. Adding a model means adding one entry here."""

from slm_plc_bench.llm import OLLAMA_URL, ModelConfig

CLAUDE_URL = "https://api.anthropic.com/v1/"           # OpenAI-compatible layer of the Claude API

MODELS = {
    # Local models, 4-bit weights (Q4_K_M, Ollama's default).
    "qwen-1.5b": ModelConfig("qwen-1.5b", "qwen2.5-coder:1.5b", OLLAMA_URL),
    "qwen-7b": ModelConfig("qwen-7b", "qwen2.5-coder:7b", OLLAMA_URL),
    "qwen-14b": ModelConfig("qwen-14b", "qwen2.5-coder:14b", OLLAMA_URL),
    "qwen-32b": ModelConfig("qwen-32b", "qwen2.5-coder:32b", OLLAMA_URL),
    # Same models with 8-bit weights: about twice the memory and, since generation is bound by
    # memory bandwidth, slower. Question: does the precision lost in Q4 cost task success?
    "qwen-7b-q8": ModelConfig("qwen-7b-q8", "qwen2.5-coder:7b-instruct-q8_0", OLLAMA_URL),
    "qwen-32b-q8": ModelConfig("qwen-32b-q8", "qwen2.5-coder:32b-instruct-q8_0", OLLAMA_URL),
    # Cloud models; prices in USD per million tokens.
    "claude-haiku": ModelConfig(
        "claude-haiku", "claude-haiku-5-5", CLAUDE_URL, "ANTHROPIC_API_KEY",
        price_in_per_mtok=0.10, price_out_per_mtok=0.50, send_temperature=False),
    "claude-sonnet": ModelConfig(
        "claude-sonnet", "claude-sonnet-5-5", CLAUDE_URL, "ANTHROPIC_API_KEY",
        price_in_per_mtok=2.0, price_out_per_mtok=10.0, send_temperature=False),
}
