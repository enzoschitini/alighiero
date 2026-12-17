"""Ferramentas da Laura Quick: os grupos compartilhados reduzidos à busca direta, sem abrir páginas nem arquivos.

Teste (sem custo): `uv run --with pytest python -m pytest tests/integration/agents/test_two_agents.py`.
"""

from collections.abc import Callable
from typing import Literal

from src.agents.shared.tools.tavily import TavilyTools
from src.agents.shared.tools.vector_db import VectorDbTools


class SimpleTavilyTools(TavilyTools):
    """Grupo da web só com `internet_search`, com os três parâmetros básicos."""

    def tools(self) -> dict[str, Callable]:
        """As tools oferecidas ao agente."""
        return {"internet_search": self.internet_search}

    def internet_search(
        self,
        query: str,
        max_results: int = 5,
        topic: Literal["general", "news", "finance"] = "general",
    ) -> str:
        """Busca na web e devolve título, URL e trecho de cada resultado.

        Args:
            query: o que pesquisar.
            max_results: quantidade máxima de resultados.
            topic: "general", "news" ou "finance".
        """
        return super().internet_search(query, max_results, topic)


class SimpleVectorDbTools(VectorDbTools):
    """Grupo da base de conhecimento com a busca e as estatísticas."""

    def tools(self) -> dict[str, Callable]:
        """As tools oferecidas ao agente."""
        return {"similarity_search": self.similarity_search, "knowledge_base_stats": self.knowledge_base_stats}
