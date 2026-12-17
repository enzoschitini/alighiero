"""Cada agente do catálogo responde de verdade com o modelo configurado (API paga, custo baixo: uma pergunta curta).

Pega o que os testes offline não pegam: chave inválida, modelo renomeado pelo provedor, parâmetro recusado.
Rodar: `uv run python -m pytest tests/live -m live`.
"""

from __future__ import annotations

import pytest

from src.agents.catalog import AGENTS

pytestmark = pytest.mark.live

QUESTION = [{"role": "user", "content": "Responda apenas com a palavra OK, sem buscar nada."}]


@pytest.mark.parametrize("agent_id", sorted(AGENTS))
def test_agent_answers_a_trivial_question(live_streamer, agent_id):
    handle = live_streamer(agent_id).start(QUESTION)
    for _ in handle:
        pass
    result = handle.join()

    assert result.error is None, result.error
    assert result.answer.strip()
