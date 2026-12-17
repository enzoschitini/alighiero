"""Catálogo de modelos oferecidos pelas interfaces e interpretação da escolha.

Teste (sem custo): `uv run --with pytest python -m pytest tests/unit/harness/model/test_pricing.py`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from src.harness.model.credentials import has_credentials
from src.harness.model.model_config import ModelConfig

# Modelos do catálogo. Os seletores mostram só os de `enabled_models()` (provedor com chave preenchida no .env).
# Para outros, digite "provider:model_id" no próprio seletor.
AVAILABLE_MODELS: list[ModelConfig] = [
    ModelConfig(provider="openai", model_id="gpt-6.1-sol"),
    ModelConfig(provider="openai", model_id="gpt-5.4"),
    ModelConfig(provider="openai", model_id="gpt-5.4-mini"),
    ModelConfig(provider="openai", model_id="gpt-4.1"),
    ModelConfig(provider="openai", model_id="gpt-4o"),
    ModelConfig(provider="anthropic", model_id="claude-fable-5-2"),
    ModelConfig(provider="anthropic", model_id="claude-opus-5-5"),
    ModelConfig(provider="anthropic", model_id="claude-sonnet-5-5"),
    ModelConfig(provider="anthropic", model_id="claude-haiku-5-5"),
]


def enabled_models(models: list[ModelConfig] | None = None,
                   environ: Mapping[str, str] | None = None) -> list[ModelConfig]:
    """Os modelos do catálogo (ou de `models`) cujo provedor tem chave de API definida e preenchida."""
    return [m for m in (AVAILABLE_MODELS if models is None else models) if has_credentials(m.provider, environ)]


def pick_default(preferred: ModelConfig, environ: Mapping[str, str] | None = None) -> ModelConfig:
    """O modelo com que o agente deve subir: o preferido da spec se o provedor dele tem chave; senão o primeiro do
    catálogo com chave (mantendo timeout/max_retries/etc. do preferido). Sem nenhuma chave, devolve o preferido
    (o agente sobe sem modelo e a interface explica o motivo)."""
    if has_credentials(preferred.provider, environ):
        return preferred
    for model in enabled_models(environ=environ):
        return replace(preferred, provider=model.provider, model_id=model.model_id)
    return preferred


def resolve_choice(choice: str, models: list[ModelConfig], current: ModelConfig) -> ModelConfig | None:
    """Converte o que o usuário digitou ("2" ou "provider:model_id") em um ModelConfig.

    Mantém timeout/max_retries/etc. do modelo atual. Devolve None se a entrada é inválida.
    """
    choice = choice.strip()
    if choice.isdigit():
        index = int(choice) - 1
        if not 0 <= index < len(models):
            return None
        picked = models[index]
        return replace(current, provider=picked.provider, model_id=picked.model_id)
    provider, sep, model_id = choice.partition(":")
    if sep and provider.strip() and model_id.strip():
        return replace(current, provider=provider.strip(), model_id=model_id.strip())
    return None
