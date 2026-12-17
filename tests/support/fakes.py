"""Dublês para testar o agente real sem API: um modelo de chat com roteiro e uma tool de busca falsa."""

from __future__ import annotations

import itertools
from dataclasses import replace

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from src.agents.catalog import load_agent
from src.harness.prompts.agent_prompts import AgentPrompts
from src.harness.prompts.workspace import WorkspaceAccess
from src.harness.subagents.base import SubagentDef
from src.harness.toolkit.base import ToolGroup

SUMMARY_MARKER = "Resuma a conversa abaixo"   # início do SUMMARY_PROMPT (agents/laura/texts.py)
_ids = itertools.count(1)


def _size(message: BaseMessage) -> int:
    size = len(str(message.content))
    if isinstance(message, AIMessage):
        size += len(str(message.tool_calls))
    return size


class ScriptedChat(BaseChatModel):
    """Responde com as `AIMessage` do `script`, uma por chamada ao modelo do agente, na ordem.

    Chamadas de resumo (a mensagem única do SUMMARY_PROMPT) não consomem o roteiro: respondem um texto fixo e
    ficam registradas em `log` com kind="summary". Faz-se passar por openai:gpt-6.1-sol para o agente aplicar o
    mesmo perfil do harness que usa de verdade.
    """

    model_name: str = "gpt-6.1-sol"
    script: list = Field(default_factory=list)
    log: list = Field(default_factory=list)       # (kind, nº de mensagens, caracteres, texto do system prompt)
    cursor: int = 0

    def _get_ls_params(self, stop=None, **kwargs):
        return {"ls_provider": "openai", "ls_model_name": self.model_name, "ls_model_type": "chat"}

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        chars = sum(_size(m) for m in messages)
        system = str(messages[0].content) if messages and messages[0].type == "system" else ""
        is_summary = len(messages) == 1 and isinstance(messages[0], HumanMessage) and SUMMARY_MARKER in str(messages[0].content)
        if is_summary:
            self.log.append(("summary", len(messages), chars, system))
            reply = AIMessage(content="- resumo curto da conversa")
        else:
            self.log.append(("main", len(messages), chars, system))
            reply = self.script[self.cursor] if self.cursor < len(self.script) else AIMessage(content="fim")
            self.cursor += 1
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def calls(self, kind: str) -> list:
        return [entry for entry in self.log if entry[0] == kind]


def tool_call(name: str, args: dict) -> dict:
    return {"name": name, "args": args, "id": f"call_{next(_ids)}", "type": "tool_call"}


def tool_round(*calls: dict) -> AIMessage:
    """Resposta do modelo que pede tools (várias na mesma rodada = em paralelo)."""
    return AIMessage(content="", tool_calls=list(calls))


def read_skill() -> dict:
    return tool_call("read_file", {"file_path": "/prompts/skills/simple-research/SKILL.md"})


def search(query: str) -> dict:
    return tool_call("internet_search", {"query": query})


def internet_search(query: str, max_results: int = 5, topic: str = "general") -> str:
    """Busca na web e devolve título, URL e trecho de cada resultado."""
    return "\n\n".join(
        f"[{i}] Título {i} sobre {query}\nhttps://exemplo.com/{i}\n" + ("trecho de conteúdo da página " * 30)
        for i in range(1, max_results + 1)
    )


def read_page(urls: list[str], question: str = "") -> str:
    """Abre páginas da web e devolve o texto delas."""
    return "\n\n".join(f"[{i}] {url}\n" + ("texto da página aberta " * 30) for i, url in enumerate(urls, 1))


class FakeTavily(ToolGroup):
    """Grupo `tavily` falso (sem API): entra em `ToolkitBuilder(config, groups={"tavily": FakeTavily})`."""

    name = "tavily"

    def tools(self):
        return {"internet_search": internet_search, "read_page": read_page}


def similarity_search(query: str, k: int = 5) -> str:
    """Busca por significado nas bases de conhecimento."""
    return "\n\n".join(f"[{i}] catalogo.pdf (score 0.8)\ntrecho da base sobre {query}" for i in range(1, k + 1))


def read_document(file_name: str, page: int = 1, focus: str = "") -> str:
    """Lê um arquivo das bases marcadas."""
    return f"Arquivo {file_name}, parte {page} de 1.\n\n" + ("texto do arquivo " * 30)


def knowledge_base_stats() -> str:
    """Estatísticas das bases de conhecimento marcadas no chat."""
    return "### Visão geral\n\n| Indicador | Total |\n| --- | --- |\n| Arquivos | 2 |"


class FakeVectorDb(ToolGroup):
    """Grupo `vector_db` falso (sem Pinecone)."""

    name = "vector_db"

    def tools(self):
        return {"similarity_search": similarity_search, "read_document": read_document,
                "knowledge_base_stats": knowledge_base_stats}


FAKE_GROUPS = {"tavily": FakeTavily, "vector_db": FakeVectorDb}   # os grupos da Laura, sem rede


class PlainResearcher(SubagentDef):
    """Subagent simples de uma tool, para testar o encanamento (streaming, tracing, custos) sem o time de pesquisa."""

    name = "pesquisador"
    description = "Pesquisa na web um único ângulo de uma pergunta e devolve os achados com as fontes."
    system_prompt = "Você é um pesquisador. Pesquise o ângulo recebido com `internet_search` e devolva os achados."
    toolkit = {"tavily": {"enabled": True, "tools": ["internet_search"]}}


def laura_spec(**memory):
    """A Laura real com a memória em RAM; `memory` troca ajustes do resumo (ex.: trigger_tokens)."""
    spec = load_agent("laura")
    return replace(spec, memory=replace(spec.memory, database="fake_vectorial", **memory))


def deep_spec(**memory):
    """A Laura Deep real com a memória em RAM."""
    spec = load_agent("laura-deep")
    return replace(spec, memory=replace(spec.memory, database="fake_vectorial", **memory))


def laura_prompts() -> AgentPrompts:
    spec = load_agent("laura")
    return AgentPrompts(spec.prompts, WorkspaceAccess(spec.workspace))

