"""Monta os subagents de um agente (ou de um subagent completo) a partir das definições declaradas."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

from src.harness.subagents.base import SubagentContext, SubagentDef

logger = logging.getLogger(__name__)


class SubagentBuilder:
    """Gestão dos subagents. Parâmetro: `definitions`, as classes declaradas pelo agente."""

    def __init__(self, definitions: Sequence[type[SubagentDef]]) -> None:
        self.definitions = tuple(definitions)

    def build(self, context: SubagentContext) -> list[dict[str, Any]]:
        """Specs prontos para o `subagents=`. Cada subagent monta o modelo e as tools que declarou com o que o
        `context` oferece, no mesmo canal lateral (as fontes dele aparecem no painel). Nome repetido, grupo ou
        tool desconhecidos são erro."""
        try:
            names = [definition.name for definition in self.definitions]
            if len(names) != len(set(names)):
                raise ValueError(f"subagent repetido: {names}")
            return [definition().spec(context) for definition in self.definitions]
        except Exception:
            logger.exception("failed to build the subagents")
            raise
