"""Appel des modèles : petits modèles locaux (Ollama) et grands modèles par API, avec le même code."""

import os                                              # lire la clé d'API dans les variables d'environnement
import time                                            # pour mesurer les durées
from dataclasses import dataclass                      # pour des objets structurés simples
from openai import OpenAI                              # client compatible OpenAI : Ollama ET l'API Claude le parlent


@dataclass
class Completion:                                      # ce que renvoie un appel au modèle
    text: str                                          # texte généré
    prompt_tokens: int                                 # nombre de tokens lus (le prompt)
    completion_tokens: int                             # nombre de tokens générés
    latency_s: float                                   # durée totale de l'appel, en secondes
    cost_usd: float = 0.0                              # coût de l'appel en dollars (0 pour un modèle local)
    finish_reason: str = ""                            # "stop" = fin normale, "length" = réponse COUPÉE par max_tokens


@dataclass
class ModelConfig:                                     # tout ce qu'il faut savoir pour appeler un modèle
    name: str                                          # nom court utilisé dans les résultats, ex. "qwen-7b"
    model_id: str                                      # nom attendu par le serveur, ex. "qwen2.5-coder:7b"
    base_url: str                                      # adresse du serveur (local ou API)
    api_key_env: str | None = None                     # variable d'environnement qui contient la clé (None = pas de clé)
    price_in_per_mtok: float = 0.0                     # prix en $ par million de tokens lus
    price_out_per_mtok: float = 0.0                    # prix en $ par million de tokens générés
    send_temperature: bool = True                      # Claude 5.x refuse une température < 1 via cette API : on ne l'envoie pas


OLLAMA_URL = "http://localhost:11434/v1"               # serveur local Ollama
client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")   # client local par défaut (utilisé par tes scripts de l'étape 1)
_clients = {OLLAMA_URL: client}                        # un client par serveur, créé une seule fois


def get_client(cfg: ModelConfig) -> OpenAI:
    """Renvoie le client du serveur de ce modèle, en le créant au premier appel."""
    if cfg.base_url not in _clients:                   # premier appel vers ce serveur
        key = os.environ.get(cfg.api_key_env or "", "")   # la clé vient de l'environnement, JAMAIS du code
        if cfg.api_key_env and not key:                # clé attendue mais absente : message clair
            raise RuntimeError(f"environment variable {cfg.api_key_env} is not set")
        _clients[cfg.base_url] = OpenAI(base_url=cfg.base_url, api_key=key or "none")
    return _clients[cfg.base_url]


def cost_usd(cfg: ModelConfig, prompt_tokens: int, completion_tokens: int) -> float:
    """Coût d'un appel : tokens × prix par million."""
    return (prompt_tokens * cfg.price_in_per_mtok + completion_tokens * cfg.price_out_per_mtok) / 1_000_000


def call_model(cfg: ModelConfig, messages: list[dict], temperature: float = 0.0, max_tokens: int = 4000) -> Completion:
    """Appelle n'importe quel modèle (local ou API) et mesure latence, tokens et coût."""
    kwargs = {"model": cfg.model_id, "messages": messages, "max_tokens": max_tokens}   # paramètres communs
    if cfg.send_temperature:                           # seulement si le modèle accepte la température choisie
        kwargs["temperature"] = temperature
    start = time.perf_counter()                        # chronomètre lancé juste avant l'appel
    response = get_client(cfg).chat.completions.create(**kwargs)   # ** déplie le dictionnaire en arguments nommés
    latency = time.perf_counter() - start              # durée totale de l'appel
    usage = response.usage                             # compteurs de tokens
    return Completion(
        text=response.choices[0].message.content or "",   # "" si le modèle n'a rien renvoyé
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        latency_s=latency,
        cost_usd=cost_usd(cfg, usage.prompt_tokens, usage.completion_tokens),
        finish_reason=response.choices[0].finish_reason or "",   # pour repérer les réponses coupées
    )


def complete(model: str, messages: list[dict], temperature: float = 0.0) -> Completion:
    """Raccourci de l'étape 1 : appelle un modèle LOCAL par son nom Ollama."""
    return call_model(ModelConfig(name=model, model_id=model, base_url=OLLAMA_URL), messages, temperature)


def throughput(completion_tokens: int, latency_s: float) -> float:
    """Débit en tokens par seconde."""
    if latency_s <= 0:                                 # cas impossible en pratique, mais on se protège
        raise ValueError("latency must be positive")  # erreur explicite plutôt qu'une division par zéro
    return completion_tokens / latency_s               # le calcul lui-même
