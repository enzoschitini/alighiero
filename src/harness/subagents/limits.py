"""Cortes de custo e tempo nas tarefas delegadas: responder na última chamada, uma rodada só e entrega direta.

Teste (sem custo): `uv run --with pytest python -m pytest tests/unit/harness/subagents/test_limits.py`.
"""

from __future__ import annotations

import logging
from typing import Any

from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

RELAY_NODE = "RelayReportMiddleware.before_model"
REVIEW_MARK = "[revisar]"
LIMIT_NOTICE = "Model call limit"
LAST_STEP = "This is your last step: no more tools. Answer now, in the requested format, with what you already have."

logger = logging.getLogger(__name__)


class FinalAnswerMiddleware(AgentMiddleware):
    """Na última chamada permitida, tira as tools: a tarefa termina com os achados e não com o aviso de teto."""

    def __init__(self, call_limit: int) -> None:
        """Guarda o teto de chamadas da tarefa."""
        super().__init__()
        self.call_limit = call_limit

    def wrap_model_call(self, request: Any, handler: Any) -> Any:
        """Sem tools e com o aviso quando só resta uma chamada."""
        try:
            done = sum(isinstance(message, AIMessage) for message in request.messages)
            if done >= self.call_limit - 1:
                request = request.override(tools=[], messages=[*request.messages, HumanMessage(LAST_STEP)])
        except Exception:
            logger.exception("failed to force the final answer")
            raise
        return handler(request)


class SingleRoundMiddleware(AgentMiddleware):
    """Depois que a primeira rodada de `task` voltou, a tool `task` some: não há segunda rodada.

    Chamada recusada (ex.: argumento inválido) não conta como rodada: o modelo pode mandá-la de novo.
    Também esconde as tools de `hidden`, com qualquer modelo (o perfil do harness só vale para o modelo dele).
    """

    def __init__(self, hidden: tuple[str, ...] = ()) -> None:
        """Guarda as tools que o modelo nunca vê."""
        super().__init__()
        self.hidden = frozenset(hidden)

    def wrap_model_call(self, request: Any, handler: Any) -> Any:
        """Esconde as tools sem uso e, quando alguma tarefa já rodou, também `task`."""
        try:
            hidden = set(self.hidden)
            if any(isinstance(message, ToolMessage) and message.name == "task" and message.status != "error"
                   for message in request.messages):
                hidden.add("task")
            request = request.override(
                tools=[tool for tool in request.tools if getattr(tool, "name", None) not in hidden])
        except Exception:
            logger.exception("failed to limit the research to one round")
            raise
        return handler(request)


class RelayReportMiddleware(AgentMiddleware):
    """Entrega o relatório do subagent como resposta, sem o modelo principal reescrevê-lo.

    Vale quando a última rodada foi uma única `task` para um dos subagents de `names`. O principal pede para ficar
    com o relatório (salvar em arquivo, transformar) escrevendo `[revisar]` no briefing.
    """

    def __init__(self, names: tuple[str, ...]) -> None:
        """Guarda os subagents cuja resposta é entregue direto."""
        super().__init__()
        self.names = frozenset(names)

    @hook_config(can_jump_to=["end"])
    def before_model(self, state: Any, runtime: Any) -> dict[str, Any] | None:
        """Copia o relatório para a resposta e encerra o turno."""
        try:
            report = self._report(state.get("messages") or [])
        except Exception:
            logger.exception("failed to relay the report")
            raise
        return None if report is None else {"messages": [AIMessage(report)], "jump_to": "end"}

    def _report(self, messages: list[Any]) -> str | None:
        """O texto a entregar, ou None para o modelo principal seguir normalmente."""
        if len(messages) < 2:
            return None
        call, result = messages[-2], messages[-1]
        calls = getattr(call, "tool_calls", None)
        if not isinstance(result, ToolMessage) or not calls or len(calls) != 1 or calls[0]["name"] != "task":
            return None
        args = calls[0]["args"]
        if args.get("subagent_type") not in self.names or REVIEW_MARK in str(args.get("description", "")):
            return None
        report = str(result.text).strip()
        if result.status == "error" or not report or report.startswith(LIMIT_NOTICE):
            return None
        return report
