"""Busca de conversas pelo nome e pelo texto das mensagens."""

from __future__ import annotations

import logging
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

from src.harness.memory.storage.storage_memory import MemoryRecord, SessionInfo

logger = logging.getLogger(__name__)

BEFORE = 30
AFTER = 70


@dataclass(frozen=True)
class SearchHit:
    """Conversa encontrada; `snippet` fica vazio quando o termo já está no nome."""
    session_id: str
    snippet: str = ""


class SessionSearch:
    """Procura um termo ignorando acentos e maiúsculas."""

    def find(self, query: str, sessions: Iterable[SessionInfo], messages: Iterable[MemoryRecord]) -> list[SearchHit]:
        """Conversas que têm o termo no nome ou numa mensagem, na ordem de `sessions`."""
        try:
            wanted = self._fold(" ".join(query.split()))[0]
            if not wanted:
                return []
            grouped: dict[str, list[str]] = {}
            for record in messages:
                grouped.setdefault(record.session_id, []).append(record.content)
            hits = []
            for session in sessions:
                if wanted in self._fold(" ".join((session.title or session.preview).split()))[0]:
                    hits.append(SearchHit(session.id))
                    continue
                snippet = next(filter(None, (self._snippet(text, wanted) for text in grouped.get(session.id, []))), "")
                if snippet:
                    hits.append(SearchHit(session.id, snippet))
            return hits
        except Exception:
            logger.exception("failed to search the conversations")
            raise

    def _snippet(self, content: str, wanted: str) -> str:
        """Trecho em volta da primeira ocorrência, ou vazio se não houver."""
        try:
            text = " ".join(content.translate(str.maketrans("", "", "*#`")).split())
            folded, positions = self._fold(text)
            found = folded.find(wanted)
            if found < 0:
                return ""
            start = max(positions[found] - BEFORE, 0)
            end = min(positions[found + len(wanted) - 1] + 1 + AFTER, len(text))
            return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")
        except Exception:
            logger.exception("failed to cut the snippet")
            raise

    def _fold(self, text: str) -> tuple[str, list[int]]:
        """Texto sem acentos nem maiúsculas e, para cada caractere dele, a posição no original."""
        try:
            folded: list[str] = []
            positions: list[int] = []
            for index, char in enumerate(text):
                for part in unicodedata.normalize("NFD", char.lower()):
                    if not unicodedata.combining(part):
                        folded.append(part)
                        positions.append(index)
            return "".join(folded), positions
        except Exception:
            logger.exception("failed to normalize a text")
            raise
