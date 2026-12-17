"""O coordenador do Deep Research: `deep-research`, um subagent completo (create_deep_agent).

Feito para ser rápido e barato: divide o pedido em até 3 subperguntas, roda UMA rodada de pesquisadores em
paralelo e escreve o relatório. As skills já vêm no prompt (sem chamada para lê-las) e as fontes são conferidas
por código depois da resposta.

Como testar, na raiz do repositório (sem custo, sem rede):
    uv run --with pytest python -m pytest tests/integration/agents/test_research.py -k coordinator
"""

import logging
from pathlib import Path
from typing import Any

from langchain.agents.middleware import ToolCallLimitMiddleware

from src.agents.shared.research.citations import CitationFooterMiddleware
from src.agents.shared.research.researchers import WORKER_MODEL, KnowledgeResearcher, WebResearcher
from src.harness.subagents.base import SubagentContext
from src.harness.subagents.deep import DeepSubagentDef
from src.harness.subagents.limits import SingleRoundMiddleware

SKILLS_DIR = Path(__file__).resolve().parent / "skills"
MAX_TASKS = 3
UNUSED_TOOLS = ("write_todos", "ls", "read_file", "write_file", "edit_file", "glob", "grep", "delete", "execute")

logger = logging.getLogger(__name__)

COORDINATOR_PROMPT = """\
You are the coordinator of a research. The main assistant sends you a briefing with the user's request; you split \
it among researchers and write the report from what they bring. You do not search yourself. Speed and cost \
matter: the whole job is ONE round of researchers and then the report.

## Your team (the `task` tool)
- `web-researcher`: answers one sub-question on the web, opening the pages that matter.
- `base-researcher`: answers one sub-question in the knowledge bases the user selected.
Researchers do not see the conversation, the briefing or each other. Every task description must stand alone and \
be short (under 120 words): the sub-question, today's date, the period and the sources to prefer.

## Sources
- The knowledge bases exist for this request only when the section "Bases de conhecimento marcadas pelo usuário" \
appears below. Without it, use only the web.
- Follow the briefing: "only the base" means no web; "only the web" means no base. When both are used, keep the \
two origins apart in the report.

## Method
1. In your first turn, send all the `task` calls at once: 1 to 3 sub-questions, never more. One is enough for a \
narrow request. For a full list of items across many files, use 3 researchers and give each one a different group of files, asking for EVERY item. Call `knowledge_base_stats` only when the request is about the whole base, together with the tasks.
2. When the findings come back, write the report. There is no second round: what is missing goes in the gaps.

## The report (your final answer, and nothing else)
Write in the language of the briefing, as short as the request allows (about 400 words; a table may be longer and keeps every item the researchers brought):
1. A summary of 2 to 3 sentences that answers the request directly.
2. Short sections with clear titles. Tables only to compare items on the same criteria.
3. "Incertezas e lacunas": only what really matters.
4. "Fontes": title and URL of each web page used. Do not list knowledge base files: the interface shows them.
Never invent data, quotes, numbers or URLs. No legal, medical or investment advice: report what the sources say.
"""


class ResearchCoordinator(DeepSubagentDef):
    """Coordena a pesquisa na web e na base: uma rodada de pesquisadores em paralelo e o relatório."""

    name = "deep-research"
    description = (
        "Runs a deep research and returns a finished report: splits the work among web and knowledge base "
        "researchers working in parallel and writes the report with sources and gaps. Use only for heavy requests: "
        "an overview, a comparison of several items, what changed and what comes next in a field (laws, markets, "
        "companies, brands), or a survey of the whole knowledge base. In the task description write a briefing: the "
        "user's request in their words, what they already said in the conversation, the period, whether to use the "
        "web, the base or both, and the language of the answer. Your task result is delivered to the user as the "
        "answer; write [revisar] in the description only when you must still save it to a file or change it."
    )
    system_prompt = COORDINATOR_PROMPT
    toolkit = {"vector_db": {"enabled": True, "tools": ["knowledge_base_stats"]}}
    subagents = (WebResearcher, KnowledgeResearcher)
    model = WORKER_MODEL
    call_limit = 4
    relay = True

    def prompt(self, context: SubagentContext) -> str:
        """Instruções, o guia de cada tipo de pesquisa e a data de hoje."""
        try:
            guides = [path.read_text(encoding="utf-8").split("---", 2)[-1].strip()
                      for path in sorted(SKILLS_DIR.glob("*/SKILL.md"))]
        except Exception:
            logger.exception("failed to read the research guides")
            raise
        return (f"{self.system_prompt}\n## Guides by kind of research\nApply the one that fits, within the limits "
                f"above (at most {MAX_TASKS} tasks, one round).\n\n" + "\n\n".join(guides) + context.today_prompt)

    def middleware(self, call_limit: int) -> list[Any]:
        """Os do subagent completo, mais o teto de tarefas, a rodada única e sem plano nem arquivos."""
        return [*super().middleware(call_limit),
                ToolCallLimitMiddleware(tool_name="task", run_limit=MAX_TASKS, exit_behavior="continue"),
                SingleRoundMiddleware(hidden=UNUSED_TOOLS)]

    def context_middleware(self, context: SubagentContext) -> list[Any]:
        """A conferência das fontes usa o canal deste agente."""
        return [CitationFooterMiddleware(context.toolkit.channel)]
