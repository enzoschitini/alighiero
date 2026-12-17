"""Conferência das fontes de um relatório, feita pelo programa (sem modelo e sem custo).

Compara as URLs citadas com as páginas que as buscas e leituras deste turno publicaram no canal lateral: uma
URL que nenhuma tool trouxe foi lembrada ou inventada pelo modelo, não pesquisada.

Como testar, na raiz do repositório (sem custo, sem rede):
    uv run --with pytest python -m pytest tests/integration/agents/test_research.py -k citation
"""

import logging
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import AIMessage

from src.harness.toolkit.base import ToolGroup
from src.harness.toolkit.side_channel import SideChannel

_URL = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
_TRAILING = ".,;:!?*_"

logger = logging.getLogger(__name__)


def normalize_url(url: str) -> str:
    """Forma comparável de uma URL: sem esquema, `www.`, fragmento, barra final e pontuação colada no fim."""
    try:
        parsed = urlparse(url.strip().rstrip(_TRAILING))
        host = parsed.netloc.lower().removeprefix("www.")
        path = parsed.path.rstrip("/")
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{host}{path}{query}"
    except Exception:
        logger.exception("failed to normalize the url %r", url)
        raise


class CitationChecks(ToolGroup):
    """Grupo com a tool `check_citations`. Parâmetro: `channel`, o canal lateral onde as buscas publicam as fontes."""

    name = "research_checks"

    def __init__(self, channel: SideChannel) -> None:
        """Guarda o canal; sem rede."""
        super().__init__(channel)

    def tools(self) -> dict[str, Callable]:
        """As tools oferecidas ao agente."""
        return {"check_citations": self.check_citations}

    def check_citations(self, report: str) -> str:
        """Confere as URLs citadas num rascunho de relatório contra as páginas que as buscas deste pedido trouxeram.

        Use uma vez, com o rascunho completo, antes de entregar. Uma URL que não veio de nenhuma busca ou leitura
        deve sair do relatório ou ser marcada como não verificada.

        Args:
            report: o rascunho do relatório, com as URLs das fontes.
        """
        try:
            cited = list(dict.fromkeys(match.group(0).rstrip(_TRAILING) for match in _URL.finditer(report or "")))
            if not cited:
                return "O rascunho não cita nenhuma URL. Se ele usa a web, acrescente as fontes."
            seen = self._seen_urls()
            confirmed = [url for url in cited if normalize_url(url) in seen]
            unknown = [url for url in cited if normalize_url(url) not in seen]
            domains = {urlparse(url).netloc.lower().removeprefix("www.") for url in confirmed}
            lines = [f"URLs citadas: {len(cited)}. Vieram das buscas deste pedido: {len(confirmed)}, "
                     f"de {len(domains)} site(s) diferente(s)."]
            if unknown:
                lines.append("Não vieram de nenhuma busca ou leitura (remova-as ou marque o ponto como não verificado):")
                lines += [f"- {url}" for url in unknown]
            else:
                lines.append("Todas as URLs citadas vieram das buscas.")
            if len(domains) == 1 and len(confirmed) > 1:
                lines.append("Todas as fontes são do mesmo site: diga que os pontos têm uma fonte só.")
            return "\n".join(lines)
        except Exception as error:
            logger.exception("failed to check the citations")
            return f"Erro na conferência: {type(error).__name__}: {error}"

    def footnote(self, report: str) -> str:
        """Aviso com as URLs do relatório que nenhuma busca trouxe; vazio quando todas vieram."""
        try:
            cited = list(dict.fromkeys(match.group(0).rstrip(_TRAILING) for match in _URL.finditer(report or "")))
            seen = self._seen_urls() if cited else set()
            unknown = [url for url in cited if normalize_url(url) not in seen]
            if not unknown:
                return ""
            return "\n\n**Links não confirmados pelas buscas:**\n" + "\n".join(f"- {url}" for url in unknown)
        except Exception:
            logger.exception("failed to check the citations of the report")
            return ""

    def _seen_urls(self) -> set[str]:
        """URLs normalizadas publicadas como fonte no turno atual."""
        try:
            seen = set()
            for publication in self.channel.query(kind="sources", turn=self.channel.turn):
                for item in publication.payload if isinstance(publication.payload, list) else [publication.payload]:
                    if isinstance(item, dict) and item.get("url"):
                        seen.add(normalize_url(str(item["url"])))
            return seen
        except Exception:
            logger.exception("failed to read the sources of this turn")
            raise


class CitationFooterMiddleware(AgentMiddleware):
    """Confere as fontes do relatório final por código, sem o modelo reescrever o rascunho numa tool."""

    def __init__(self, channel: SideChannel) -> None:
        """Guarda o conferidor do canal."""
        super().__init__()
        self.checks = CitationChecks(channel)

    def after_agent(self, state: Any, runtime: Any) -> dict[str, Any] | None:
        """Acrescenta o aviso ao relatório, quando há URL sem origem."""
        last = (state.get("messages") or [None])[-1]
        if not isinstance(last, AIMessage) or last.tool_calls:
            return None
        report = str(last.text)
        note = self.checks.footnote(report)
        return {"messages": [AIMessage(report + note, id=last.id)]} if note else None
