"""Contrato dos subagents: um arquivo = um papel = uma subclasse de `SubagentDef`.

Teste (sem custo): `uv run --with pytest python -m pytest tests/test_subagents.py`; monta subagents leves e
completos com modelos falsos e confere modelo, tools, data de hoje e teto de chamadas.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ModelFallbackMiddleware, ToolCallLimitMiddleware

from src.harness.subagents.limits import FinalAnswerMiddleware
from src.harness.toolkit.base import ToolGroup
from src.harness.toolkit.build_toolkit import ToolkitBuilder
from src.harness.toolkit.side_channel import SideChannel

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SubagentContext:
    """O que o agente principal entrega para montar os subagents dele.

    Parâmetros:
        model_for: recebe o "provedor:modelo" declarado pelo subagent (None = o do agente) e devolve o modelo pronto.
        model_spec: "provedor:modelo" do agente principal.
        toolkit: grupos de tools e canal lateral do agente.
        call_limit: teto de chamadas ao modelo por tarefa, quando o subagent não declara o seu.
        today_prompt: bloco com a data de hoje, anexado ao prompt de cada subagent.
    """

    model_for: Callable[[str | None], Any]
    model_spec: str
    toolkit: ToolkitBuilder
    call_limit: int
    today_prompt: str = ""

    def tools(self, config: Mapping[str, dict],
              extra_groups: Mapping[str, Callable[[SideChannel], ToolGroup]] | None = None) -> list[Callable]:
        """Tools de `config`, com os grupos do agente mais `extra_groups`, todas no mesmo canal lateral."""
        try:
            groups = {**self.toolkit.groups, **(extra_groups or {})}
            return ToolkitBuilder(config, channel=self.toolkit.channel, groups=groups).build()
        except Exception:
            logger.exception("failed to build the subagent tools")
            raise


class SubagentDef:
    """Subagent leve: um agente simples com prompt, tools e modelo próprios. `spec()` devolve o `CompiledSubAgent`.

    Roda em contexto isolado: só vê a `description` da tarefa que recebeu, usa só as tools do `toolkit` que
    declara e devolve apenas a última mensagem. Recebe a data de hoje no fim do prompt.

    Por que um agente já compilado e não o dict declarativo (`system_prompt=`, `tools=`): o `HarnessProfile` do
    agente principal se aplica também aos subagents declarativos, e o `base_system_prompt` dele SUBSTITUI o
    `system_prompt` do subagent. Compilado, ele fica fora do perfil.
    """

    name: str = ""                 # o principal chama com task(subagent_type=<name>)
    description: str = ""          # o que o principal lê para decidir quando delegar
    system_prompt: str = ""        # instruções do subagent
    toolkit: dict[str, dict] = {}  # {grupo: {"enabled": bool, "tools": [nomes] | None}}, independente do principal
    tool_groups: dict[str, Callable[[SideChannel], ToolGroup]] = {}   # grupos só dele, além dos do agente
    model: str | None = None       # "provedor:modelo" próprio; None = o do agente principal
    call_limit: int | None = None  # teto de chamadas por tarefa; None = o do agente (`AgentSpec.subagent_call_limit`)

    tool_limits: dict[str, int] = {}   # {tool: máximo de usos por tarefa}
    force_answer: bool = False     # na última chamada permitida, sem tools: responde com o que tem
    relay: bool = False            # a resposta dele é entregue ao usuário sem o principal reescrever

    def prompt(self, context: SubagentContext) -> str:
        """Instruções do subagent seguidas da data de hoje."""
        return f"{self.system_prompt}{context.today_prompt}"

    def limit(self, context: SubagentContext) -> int:
        """Teto de chamadas ao modelo por tarefa."""
        return self.call_limit or context.call_limit

    def middleware(self, call_limit: int) -> list[Any]:
        """Teto de chamadas ao modelo por tarefa delegada (o do agente principal não vale para o subagent)."""
        limits: list[Any] = [ModelCallLimitMiddleware(run_limit=call_limit, exit_behavior="end")]
        limits += [ToolCallLimitMiddleware(tool_name=name, run_limit=uses, exit_behavior="continue")
                   for name, uses in self.tool_limits.items()]
        if self.force_answer:
            limits.append(FinalAnswerMiddleware(call_limit))
        return limits

    def fallback(self, context: SubagentContext) -> list[Any]:
        """Com modelo próprio, refaz a chamada com o modelo do agente se o próprio falhar (ex.: saiu do ar)."""
        try:
            if not self.model or self.model == context.model_spec:
                return []
            return [ModelFallbackMiddleware(context.model_for(None))]
        except Exception:
            logger.exception("failed to build the model fallback of %s", self.name)
            raise

    def spec(self, context: SubagentContext) -> dict[str, Any]:
        """O `CompiledSubAgent` para o `subagents=` do agente."""
        try:
            runnable = create_agent(
                context.model_for(self.model),
                tools=context.tools(self.toolkit, self.tool_groups),
                system_prompt=self.prompt(context),
                middleware=[*self.middleware(self.limit(context)), *self.fallback(context)],
                name=self.name,
            )
            return {"name": self.name, "description": self.description, "runnable": runnable}
        except Exception:
            logger.exception("failed to build the subagent %s", self.name)
            raise
