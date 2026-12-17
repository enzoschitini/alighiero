"""Modos do turno (ex.: pesquisa profunda): declarados pelo agente, ligados pela interface, só valem no pedido. Offline."""
from dataclasses import replace

import pytest
from langchain_core.messages import AIMessage

from src.frontend.web.server.agents import agent_detail, mode_scope
from src.harness.builder import AgentBuilder
from src.harness.model.llm_gateway import LLMGateway
from src.harness.model.model_config import ModelConfig
from src.harness.prompts.user_instructions import MODES_KEY
from src.harness.spec import AgentSpecError, TurnMode
from tests.support.fakes import ScriptedChat, deep_spec

MODEL = ModelConfig.from_spec("openai:gpt-6.1-sol")
HEADING = "## Deep Research ligado pelo usuário"


def prompt_seen(configurable: dict) -> str:
    fake = ScriptedChat(script=[AIMessage("ok")])
    builder = AgentBuilder(replace(deep_spec(), dynamic_subagents=False), MODEL)
    builder.gateway = LLMGateway(MODEL, model=fake)
    agent, _ = builder.build()
    agent.invoke({"messages": [{"role": "user", "content": "oi"}]}, config={"configurable": configurable})
    return fake.calls("main")[0][3]


def test_the_mode_text_enters_the_prompt_only_when_it_is_on():
    assert HEADING in prompt_seen({MODES_KEY: ["deep-research", "deep-research", "desconhecido"]})
    assert prompt_seen({MODES_KEY: ["deep-research"]}).count(HEADING) == 1
    assert HEADING not in prompt_seen({})


def test_laura_offers_deep_research_to_the_interface():
    modes = agent_detail(deep_spec())["modes"]

    assert modes == [{"id": "deep-research", "label": "Deep research", "hint": modes[0]["hint"]}] and modes[0]["hint"]


def test_the_server_passes_only_a_list_of_modes():
    assert mode_scope(["deep-research", "deep-research"]) == {MODES_KEY: ["deep-research"]}
    assert mode_scope("deep-research") == {} and mode_scope([]) == {}


@pytest.mark.parametrize("changes", [{"id": "Com Espaço"}, {"prompt": "  "}])
def test_an_invalid_mode_is_rejected(changes):
    with pytest.raises(AgentSpecError):
        TurnMode(**{"id": "modo", "label": "Modo", "hint": "dica", "prompt": "texto", **changes})


def test_a_repeated_mode_is_rejected():
    mode = TurnMode(id="modo", label="Modo", hint="dica", prompt="texto")

    with pytest.raises(AgentSpecError):
        replace(deep_spec(), modes=(mode, mode))
