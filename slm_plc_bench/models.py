"""Les modèles comparés dans le benchmark. Ajouter un modèle = ajouter une ligne ici."""

from slm_plc_bench.llm import OLLAMA_URL, ModelConfig   # la fiche d'un modèle et l'adresse du serveur local

CLAUDE_URL = "https://api.anthropic.com/v1/"           # API Claude, couche compatible OpenAI

MODELS = {                                             # nom court -> fiche du modèle
    "qwen-1.5b": ModelConfig("qwen-1.5b", "qwen2.5-coder:1.5b", OLLAMA_URL),   # petit modèle local, gratuit
    "qwen-7b": ModelConfig("qwen-7b", "qwen2.5-coder:7b", OLLAMA_URL),         # modèle local moyen, gratuit
    "qwen-14b": ModelConfig("qwen-14b", "qwen2.5-coder:14b", OLLAMA_URL),      # modèle local plus gros (~9 Go en Q4)
    "qwen-32b": ModelConfig("qwen-32b", "qwen2.5-coder:32b", OLLAMA_URL),      # le plus gros local (~20 Go en Q4)
    "claude-haiku": ModelConfig(                       # petit modèle cloud, très bon marché
        "claude-haiku", "claude-haiku-5-5", CLAUDE_URL, "ANTHROPIC_API_KEY",
        price_in_per_mtok=0.10, price_out_per_mtok=0.50, send_temperature=False),
    "claude-sonnet": ModelConfig(                      # grand modèle cloud, la référence haute
        "claude-sonnet", "claude-sonnet-5-5", CLAUDE_URL, "ANTHROPIC_API_KEY",
        price_in_per_mtok=2.0, price_out_per_mtok=10.0, send_temperature=False),
}
