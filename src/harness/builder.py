"""AgentBuilder: monta um agente a partir de uma definição (`AgentSpec`).

Teste (sem custo): `uv run --with pytest python -m pytest tests/integration/agents/test_agents.py tests/integration/streaming/test_streaming_e2e.py`.
"""

from __future__ import annotations

import logging
from typing import Any

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_quickjs import CodeInterpreterMiddleware

from src.harness.memory.build_memory import MemoryBuilder
from src.storage.factory import Storage
from src.harness.model.llm_gateway import LLMGateway
from src.harness.model.model_config import ModelConfig
from src.harness.prompts.agent_prompts import AgentPrompts
from src.harness.prompts.profile_scope import harness_profile_scope
from src.harness.prompts.skill_selection import SelectableSkillsMiddleware
from src.harness.prompts.user_instructions import UserInstructionsMiddleware
from src.harness.prompts.workspace import WorkspaceAccess
from src.harness.spec import AgentSpec
from src.harness.subagents.base import SubagentContext
from src.harness.subagents.limits import RelayReportMiddleware
from src.harness.subagents.build_subagents import SubagentBuilder
from src.harness.toolkit.build_toolkit import ToolkitBuilder

load_dotenv()

logger = logging.getLogger(__name__)


class AgentBuilder:
    """Monta o agente peça por peça: cada método `build_*` cuida de uma parte e lê o `spec`.

    - modelo    -> LLMGateway (regras por provedor + métricas em gateway.history)
    - prompt    -> AgentPrompts (system prompt, regras .md, backend, permissões)
    - tools     -> ToolkitBuilder
    - subagents -> SubagentBuilder (o principal os chama com a tool `task`)
    - memory    -> MemoryBuilder (resumo do contexto) e o teto de chamadas ao modelo
    `build()` junta tudo em `create_deep_agent`, com o perfil do harness do spec.
    """

    def __init__(
        self,
        spec: AgentSpec,
        config: ModelConfig,
        memory: MemoryBuilder | None = None,
        toolkit: ToolkitBuilder | None = None,
    ) -> None:
        """`config` pode diferir de `spec.model` (troca de modelo). `memory` e `toolkit` permitem compartilhar a
        sessão e o canal lateral entre reconstruções; omitidos, são criados a partir do `spec`."""
        self.spec = spec
        self.config = config
        self.gateway = LLMGateway(config)
        self.prompts = AgentPrompts(spec.prompts, WorkspaceAccess(spec.workspace))
        self.memory = memory or MemoryBuilder(spec.memory, Storage.open(spec.storage).database)
        self.toolkit = toolkit or ToolkitBuilder(spec.toolkit_config(), groups=spec.group_factories())
        self.subagents = SubagentBuilder(spec.subagents)
        self._subagent_models: dict[str, Any] = {}

    def build_model(self) -> Any:
        """Modelo de chat criado pelo gateway (com as regras do provedor aplicadas)."""
        return self.gateway.build()

    def build_prompt(self) -> dict[str, Any]:
        """Argumentos de prompt do `create_deep_agent`."""
        return {
            "system_prompt": self.prompts.system_prompt,
            "memory": self.prompts.memory_files,
            "skills": self.prompts.skills,
            "backend": self.prompts.backend,
            "permissions": self.prompts.permissions,
        }

    def build_tools(self) -> list[Any]:
        """Tools habilitadas; elas publicam no canal lateral `self.toolkit.channel`."""
        return self.toolkit.build()

    def build_subagents(self) -> list[dict[str, Any]]:
        """Subagents do spec, cada um só com as tools e o modelo que declarou, no mesmo canal lateral."""
        return self.subagents.build(self.subagent_context())

    def subagent_context(self) -> SubagentContext:
        """O que os subagents recebem do agente: modelos, tools, teto padrão e a data de hoje."""
        return SubagentContext(model_for=self.subagent_model, model_spec=self.config.spec, toolkit=self.toolkit,
                               call_limit=self.spec.subagent_call_limit, today_prompt=self.prompts.today_block)

    def subagent_model(self, spec: str | None) -> Any:
        """Modelo de um subagent: o do agente quando ele não declara outro (ou quando o modelo foi injetado nos
        testes); senão um modelo próprio, com as regras do provedor, o mesmo timeout e as mesmas tentativas."""
        try:
            if spec is None or spec == self.config.spec or self.gateway.injected:
                return self.build_model()
            if spec not in self._subagent_models:
                config = ModelConfig.from_spec(spec, timeout=self.config.timeout, max_retries=self.config.max_retries)
                self._subagent_models[spec] = LLMGateway(config).build()
            return self._subagent_models[spec]
        except Exception:
            logger.exception("failed to build the subagent model %s", spec)
            raise

    def build_dynamic(self) -> list[Any]:
        """Subagents dinâmicos: a tool `eval` (REPL JavaScript), de dentro da qual o principal despacha os
        subagents registrados com `task()`. Sem `ptc`: o código não enxerga as tools do agente."""
        if not self.spec.dynamic_subagents:
            return []
        return [CodeInterpreterMiddleware(subagents=True, max_subagent_concurrency=self.spec.dynamic_concurrency)]

    def build_instructions(self) -> list[Any]:
        """Preferências, contexto e modos do turno enviados pela interface web (sem eles o prompt não muda)."""
        return [UserInstructionsMiddleware(modes={mode.id: mode.prompt for mode in self.spec.modes})]

    def build_relay(self) -> list[Any]:
        """Entrega direta do relatório dos subagents marcados com `relay`; vazio se nenhum for."""
        names = tuple(definition.name for definition in self.spec.subagents if definition.relay)
        return [RelayReportMiddleware(names)] if names else []

    def build_skills(self) -> list[Any]:
        """Skills que o usuário pode desligar a cada turno; vazio se o agente não tiver skills."""
        if not self.prompts.skills:
            return []
        return [SelectableSkillsMiddleware(backend=self.prompts.backend, sources=self.prompts.skills)]

    def build_memory(self) -> dict[str, Any]:
        """Middlewares de memória: o resumo do contexto e o teto de chamadas ao modelo."""
        summarizer = self.memory.summarization(self.build_model(), self.prompts.backend, self.spec.prompts.summary_prompt)
        limit = ModelCallLimitMiddleware(run_limit=self.spec.model_call_limit, exit_behavior="end")
        return {"middleware": [summarizer, limit]}

    def build(self) -> tuple[Any, LLMGateway]:
        """Cria o agente e devolve (agent, gateway). Levanta a exceção original se a criação falhar."""
        try:
            arguments = {
                "model": self.build_model(),
                "tools": self.build_tools(),
                "subagents": self.build_subagents(),
                **self.build_prompt(),
                **self._with_extras(self.build_memory()),
            }
            with harness_profile_scope(self.config.spec, self.spec.profile):
                agent = create_deep_agent(**arguments)
        except Exception as error:
            logger.debug("failed to build agent %s: %s", self.spec.id, error)
            raise
        return agent, self.gateway

    def _with_extras(self, memory_args: dict[str, Any]) -> dict[str, Any]:
        """Acrescenta aos middlewares de memória os subagents dinâmicos (se ligados), as preferências e as skills."""
        return {**memory_args, "middleware": [*self.build_relay(), *memory_args["middleware"], *self.build_dynamic(), *self.build_instructions(),
                                              *self.build_skills()]}
