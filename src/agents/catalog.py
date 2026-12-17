"""Catálogo de agentes: o único lugar de `agents` que as interfaces consultam.

Agente novo: criar a pasta dele e acrescentar uma linha em `AGENTS`.
Teste (sem custo): `uv run --with pytest python -m pytest tests/integration/agents/test_agents.py -k agent`.
"""

from collections.abc import Callable

from src.agents.laura import agent as laura
from src.agents.laura_deep import agent as laura_deep
from src.harness.spec import AgentSpec, reject

DEFAULT_AGENT = "laura"
AGENTS: dict[str, Callable[[], AgentSpec]] = {"laura": laura.build_spec, "laura-deep": laura_deep.build_spec}


def load_agent(agent_id: str) -> AgentSpec:
    """Definição do agente `agent_id`. Levanta `AgentSpecError` se não existir ou for inválida."""
    factory = AGENTS.get(agent_id)
    if factory is None:
        reject(f"unknown agent: {agent_id!r} (available: {', '.join(sorted(AGENTS))})")
    spec = factory()
    if spec.id != agent_id:
        reject(f"agent {agent_id!r} declares a different id: {spec.id!r}")
    return spec
