"""Credenciais por provedor: diz se um modelo pode ser usado com as chaves configuradas no ambiente.

Uma chave só conta se a variável existe E tem valor (espaços em branco não contam). Os seletores de modelo mostram
apenas os modelos cujo provedor tem chave, e o LLMGateway recusa montar um modelo sem ela (trava final, que cobre
também o "provider:model" digitado à mão, os modelos dos subagents e o parser).

Teste (sem custo): `uv run python -m pytest tests/unit/harness/model/test_credentials.py`.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[3]

# Variáveis aceitas por provedor (basta uma preenchida). Provedor novo com chave: acrescente aqui.
PROVIDER_KEYS: dict[str, tuple[str, ...]] = {
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "google_genai": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "groq": ("GROQ_API_KEY",),
}

_dotenv_loaded = False


class MissingCredentialsError(RuntimeError):
    """O provedor do modelo exige uma chave de API que não está configurada (ou está vazia)."""


def _environment(environ: Mapping[str, str] | None) -> Mapping[str, str]:
    """O ambiente a consultar: o dado, ou os.environ completado pelo .env da raiz (carregado uma vez)."""
    global _dotenv_loaded
    if environ is not None:
        return environ
    if not _dotenv_loaded:
        load_dotenv(_ROOT / ".env", override=False)
        _dotenv_loaded = True
    return os.environ


def required_keys(provider: str) -> tuple[str, ...]:
    """Variáveis que liberam o provedor; vazio quando o provedor não usa chave conhecida (ex.: um modelo local)."""
    return PROVIDER_KEYS.get(provider.strip().lower(), ())


def has_credentials(provider: str, environ: Mapping[str, str] | None = None) -> bool:
    """True se o provedor não exige chave ou se alguma das suas variáveis está definida e preenchida."""
    keys = required_keys(provider)
    if not keys:
        return True
    env = _environment(environ)
    return any(str(env.get(key) or "").strip() for key in keys)


def ensure_credentials(provider: str, environ: Mapping[str, str] | None = None) -> None:
    """Levanta MissingCredentialsError se o provedor exige uma chave que não está preenchida."""
    if not has_credentials(provider, environ):
        names = " or ".join(required_keys(provider))
        raise MissingCredentialsError(f"no API key for provider '{provider}': set {names} in .env")
