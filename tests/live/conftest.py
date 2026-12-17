"""Fixtures da camada `live`: sobem o agente com o modelo real e pulam o teste quando faltam chaves no `.env`."""

from __future__ import annotations

import pytest

from src.agents.catalog import load_agent
from src.harness.runtime import AgentRuntime
from src.harness.streaming import AgentStreamer


@pytest.fixture
def live_streamer():
    """Fábrica `make(agent_id) -> AgentStreamer` com o modelo real; pula o teste se o agente não subir."""

    def make(agent_id: str) -> AgentStreamer:
        runtime = AgentRuntime.start(load_agent(agent_id))
        if runtime.agent is None:
            pytest.skip(f"agent {agent_id!r} did not start (missing keys in .env?): {runtime.startup_error}")
        return AgentStreamer(runtime.agent, runtime.gateway, options=runtime.stream_options,
                             channel=runtime.toolkit.channel)

    return make
