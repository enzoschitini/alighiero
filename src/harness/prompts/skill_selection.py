"""Skills desligadas pelo usuário para um turno: saem da lista do system prompt e não podem ser lidas.

Teste (sem custo): `uv run --with pytest python -m pytest tests/integration/agents/test_skill_selection.py`; confere a lista,
o aviso ao modelo e o bloqueio de leitura.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable
from typing import Any

from deepagents.middleware.skills import SkillsMiddleware
from langchain.agents.middleware import ModelRequest
from langchain_core.messages import ToolMessage
from langgraph.config import get_config

DISABLED_SKILLS_KEY = "disabled_skills"
_SKILL_FILE = re.compile(r"/skills/([^/\s'\"]+)/SKILL\.md")
_NOTICE = ("## Skills desligadas pelo usuário\n"
           "Não leia nem siga estas skills neste pedido, mesmo que uma regra mande; faça o trabalho sem elas: {names}.")
_BLOCKED = "A skill {name} foi desligada pelo usuário. Continue sem ela."

logger = logging.getLogger(__name__)


class SelectableSkillsMiddleware(SkillsMiddleware):
    """`SkillsMiddleware` que respeita `config["configurable"]["disabled_skills"]`. Recebe `backend` e `sources`.

    Usa o nome do middleware original para substituí-lo na pilha do agente.
    """

    @property
    def name(self) -> str:
        """Nome do middleware substituído."""
        return SkillsMiddleware.__name__

    def disabled(self) -> set[str]:
        """Nomes desligados neste turno; vazio fora de um turno ou em caso de erro."""
        try:
            values = get_config().get("configurable", {}).get(DISABLED_SKILLS_KEY) or []
            return {str(value) for value in values}
        except Exception:
            logger.exception("failed to read the disabled skills")
            return set()

    def modify_request(self, request: ModelRequest) -> ModelRequest:
        """Lista no system prompt só as skills ligadas e avisa quais foram desligadas."""
        try:
            off = self.disabled()
            skills = request.state.get("skills_metadata") or []
            hidden = [skill["name"] for skill in skills if skill["name"] in off]
            if not hidden:
                return super().modify_request(request)
            kept = [skill for skill in skills if skill["name"] not in off]
            filtered = super().modify_request(request.override(state={**request.state, "skills_metadata": kept}))
            blocks = list(filtered.system_message.content_blocks) if filtered.system_message else []
            blocks.append({"type": "text", "text": "\n\n" + _NOTICE.format(names=", ".join(hidden))})
            message = type(filtered.system_message)(content=blocks)
            return filtered.override(system_message=message, state=request.state)
        except Exception:
            logger.exception("failed to filter the skills of this turn")
            return super().modify_request(request)

    def wrap_tool_call(self, request: Any, handler: Callable[[Any], Any]) -> Any:
        """Recusa a leitura de uma skill desligada."""
        return self._refusal(request) or handler(request)

    async def awrap_tool_call(self, request: Any, handler: Callable[[Any], Awaitable[Any]]) -> Any:
        """Versão assíncrona."""
        return self._refusal(request) or await handler(request)

    def _refusal(self, request: Any) -> ToolMessage | None:
        """Resposta que substitui a tool quando ela leria uma skill desligada; senão None."""
        try:
            call = request.tool_call
            match = _SKILL_FILE.search(str((call.get("args") or {}).get("file_path", "")))
            if call.get("name") != "read_file" or not match or match.group(1) not in self.disabled():
                return None
            return ToolMessage(content=_BLOCKED.format(name=match.group(1)), tool_call_id=call["id"],
                               name=call["name"], status="error")
        except Exception:
            logger.exception("failed to check the skill being read")
            return None
