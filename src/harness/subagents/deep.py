"""Subagent completo: um agente Deep Agents inteiro, com plano, rascunho, skills e subagents próprios.

Teste (sem custo): `uv run --with pytest python -m pytest tests/integration/agents/test_research.py`.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from deepagents import GeneralPurposeSubagentProfile, HarnessProfile, create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain.agents.middleware import ModelCallLimitMiddleware, TodoListMiddleware

from src.harness.prompts.profile_scope import harness_profile_scope
from src.harness.prompts.user_instructions import UserInstructionsMiddleware
from src.harness.subagents.base import SubagentContext, SubagentDef
from src.harness.subagents.build_subagents import SubagentBuilder

logger = logging.getLogger(__name__)


class DeepSubagentDef(SubagentDef):
    """Subagent para tarefas longas: monta um `create_deep_agent` em vez de um agente simples.

    Além do que um `SubagentDef` declara:
        subagents: os subagents dele (em geral leves), chamados com a própria tool `task`.
        skills_dir: pasta com `<skill>/SKILL.md`, montada só leitura em `/skills/`; None = sem skills.

    Ganha a lista de tarefas (`write_todos`, que aparece na tela), arquivos de rascunho em memória (somem ao fim
    da tarefa), o contexto do turno escolhido pelo usuário (bases marcadas, preferências) e um teto de chamadas
    próprio. Não enxerga o disco do agente principal e não tem o subagent general-purpose nem shell.
    """

    subagents: tuple[type[SubagentDef], ...] = ()
    skills_dir: Path | None = None
    call_limit: int | None = 20
    SKILLS_MOUNT = "/skills/"

    def backend(self) -> Any:
        """Rascunho em memória, mais as skills montadas só leitura quando houver."""
        if self.skills_dir is None:
            return StateBackend()
        return CompositeBackend(default=StateBackend(),
                                routes={self.SKILLS_MOUNT: FilesystemBackend(root_dir=Path(self.skills_dir),
                                                                             virtual_mode=True)})

    def permissions(self) -> list[FilesystemPermission]:
        """As skills não podem ser alteradas."""
        return [FilesystemPermission(operations=["write"], paths=[f"{self.SKILLS_MOUNT}**"], mode="deny")]

    def profile(self) -> HarnessProfile:
        """Sem o subagent general-purpose e sem shell: só os subagents declarados."""
        return HarnessProfile(excluded_tools=frozenset({"execute"}),
                              general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False))

    def middleware(self, call_limit: int) -> list[Any]:
        """Plano na tela, contexto do turno e o teto de chamadas desta tarefa."""
        return [TodoListMiddleware(), UserInstructionsMiddleware(),
                ModelCallLimitMiddleware(run_limit=call_limit, exit_behavior="end")]

    def context_middleware(self, context: SubagentContext) -> list[Any]:
        """Middlewares que dependem do contexto do agente (ex.: o canal das fontes)."""
        return []

    def spec(self, context: SubagentContext) -> dict[str, Any]:
        """O `CompiledSubAgent` com o agente completo e os subagents dele já montados."""
        try:
            if self.skills_dir is not None and not Path(self.skills_dir).is_dir():
                raise ValueError(f"skills_dir is not a folder: {self.skills_dir}")
            workers = SubagentBuilder(self.subagents).build(context)
            arguments = {
                "model": context.model_for(self.model),
                "tools": context.tools(self.toolkit, self.tool_groups),
                "system_prompt": self.prompt(context),
                "middleware": [*self.middleware(self.limit(context)), *self.context_middleware(context),
                               *self.fallback(context)],
                "subagents": workers,
                "skills": [self.SKILLS_MOUNT] if self.skills_dir is not None else None,
                "backend": self.backend(),
                "permissions": self.permissions(),
                "name": self.name,
            }
            with harness_profile_scope(self.model or context.model_spec, self.profile()):
                runnable = create_deep_agent(**arguments)
            return {"name": self.name, "description": self.description, "runnable": runnable}
        except Exception:
            logger.exception("failed to build the deep subagent %s", self.name)
            raise
