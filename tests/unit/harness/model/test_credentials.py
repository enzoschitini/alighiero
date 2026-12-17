"""Credenciais por provedor: só modelos com chave definida E preenchida são oferecidos ou montados."""

import pytest

from src.harness.model import credentials
from src.harness.model.catalog import AVAILABLE_MODELS, enabled_models
from src.harness.model.credentials import MissingCredentialsError, ensure_credentials, has_credentials
from src.harness.model.llm_gateway import LLMGateway
from src.harness.model.model_config import ModelConfig


@pytest.mark.parametrize("value", [None, "", "   ", "\t\n"])
def test_missing_or_blank_key_disables_the_provider(value):
    env = {} if value is None else {"OPENAI_API_KEY": value}
    assert not has_credentials("openai", env)


def test_filled_key_enables_the_provider():
    assert has_credentials("openai", {"OPENAI_API_KEY": "sk-123"})


def test_any_of_the_accepted_variables_is_enough():
    assert has_credentials("google_genai", {"GOOGLE_API_KEY": "", "GEMINI_API_KEY": "g-1"})


def test_provider_without_a_known_key_is_allowed():
    assert has_credentials("ollama", {})


def test_enabled_models_keeps_only_providers_with_a_key():
    models = enabled_models(environ={"ANTHROPIC_API_KEY": "a-1", "OPENAI_API_KEY": " "})
    assert models and {m.provider for m in models} == {"anthropic"}
    assert enabled_models(environ={}) == []
    both = {"ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "o"}
    assert enabled_models(environ=both) == AVAILABLE_MODELS


def test_ensure_credentials_names_the_variable():
    with pytest.raises(MissingCredentialsError, match="ANTHROPIC_API_KEY"):
        ensure_credentials("anthropic", {"ANTHROPIC_API_KEY": ""})


def test_gateway_refuses_to_build_without_a_key(monkeypatch):
    monkeypatch.setattr(credentials, "_dotenv_loaded", True)   # não deixa o .env real repor a chave
    monkeypatch.setenv("ANTHROPIC_API_KEY", "  ")
    with pytest.raises(MissingCredentialsError):
        LLMGateway(ModelConfig.from_spec("anthropic:claude-haiku-5-5")).build()


def test_injected_model_skips_the_check(monkeypatch):
    monkeypatch.setattr(credentials, "_dotenv_loaded", True)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fake = object()
    assert LLMGateway(ModelConfig.from_spec("openai:gpt-5.4"), model=fake).build() is fake


def test_pick_default_falls_back_to_the_first_model_with_a_key():
    from src.harness.model.catalog import pick_default
    from src.harness.model.model_config import ModelConfig

    preferred = ModelConfig(provider="openai", model_id="gpt-6.1-sol")
    assert pick_default(preferred, {"OPENAI_API_KEY": "x"}) == preferred
    picked = pick_default(preferred, {"ANTHROPIC_API_KEY": "x"})
    assert picked.provider == "anthropic" and picked.model_id == "claude-fable-5-2"
    assert pick_default(preferred, {}) == preferred   # sem nenhuma chave: mantém o preferido
