"""Time de pesquisa profunda: Laura -> `deep-research` (create_deep_agent) -> pesquisadores web e base.

Roda a Laura REAL pelo streaming real, com um modelo falso que decide pela situação (os agentes rodam em paralelo
e compartilham o modelo) e as tools reais do Tavily sobre um cliente falso. Offline e sem custo.
"""

from __future__ import annotations

from dataclasses import replace

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from src.agents.shared.research.citations import CitationChecks, normalize_url
from src.agents.shared.research.coordinator import ResearchCoordinator
from src.agents.shared.research.researchers import WORKER_MODEL, WebResearcher
from src.agents.shared.tools.tavily import TavilyTools
from src.harness.builder import AgentBuilder
from src.harness.model.llm_gateway import LLMGateway
from src.harness.model.model_config import ModelConfig
from src.harness.streaming import AgentStreamer, EventKind, Phase
from src.harness.toolkit.build_toolkit import ToolkitBuilder
from src.harness.toolkit.side_channel import SideChannel
from tests.support.fakes import FakeVectorDb, ScriptedChat, deep_spec, tool_call, tool_round

MODEL = ModelConfig.from_spec("openai:gpt-6.1-sol")
INVENTED = "https://inventada.com/x"


class Client:
    """Cliente falso do Tavily: dois resultados por busca e o texto de cada página pedida."""

    def search(self, query, **options):
        return {"results": [{"title": f"Fonte {i}", "url": f"https://exemplo.com/{i}", "content": f"{query} {i}"}
                            for i in (1, 2)]}

    def extract(self, urls, **options):
        return {"results": [{"url": url, "raw_content": "lei publicada em 2026"} for url in urls], "failed_results": []}


class Team(ScriptedChat):
    """Decide pelo system prompt (quem está falando) e pelas tools que já voltaram."""

    systems: list = Field(default_factory=list)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        system = str(messages[0].content) if messages and messages[0].type == "system" else ""
        self.systems.append(system)
        done = {m.name for m in messages if isinstance(m, ToolMessage)}
        last = next((str(m.content) for m in reversed(messages) if isinstance(m, ToolMessage)), "")
        if "coordinator of a research" in system:
            reply = self._coordinator(done, last)
        elif "You are a web researcher" in system:
            reply = (tool_round(tool_call("internet_search", {"query": "lei dados 2026", "time_range": "year"}))
                     if not done else tool_round(tool_call("read_page", {"urls": ["https://exemplo.com/1"]}))
                     if "read_page" not in done else AIMessage("- lei publicada — https://exemplo.com/1 (2026) [read]"))
        elif "knowledge base researcher" in system:
            reply = (tool_round(tool_call("similarity_search", {"query": "politica", "k": 5})) if not done
                     else AIMessage("- política interna — catalogo.pdf (\"trecho\")\nLacunas: nenhuma"))
        elif "Your name is Laura" in system:
            reply = (tool_round(tool_call("task", {"subagent_type": "deep-research", "description": "briefing"}))
                     if not done else AIMessage(f"Laura entrega:\n{last}"))
        else:
            reply = AIMessage("fim")
        return ChatResult(generations=[ChatGeneration(message=reply)])

    @staticmethod
    def _coordinator(done: set, last: str) -> AIMessage:
        if "task" not in done:
            return tool_round(tool_call("task", {"subagent_type": "web-researcher", "description": "o que mudou"}),
                              tool_call("task", {"subagent_type": "base-researcher", "description": "política"}))
        return AIMessage(f"RELATORIO\nVer https://exemplo.com/1. e {INVENTED}")


def build(fake: Team):
    spec = replace(deep_spec(), dynamic_subagents=False)
    builder = AgentBuilder(spec, MODEL)
    builder.gateway = LLMGateway(MODEL, model=fake)
    groups = {"tavily": lambda channel: TavilyTools(channel, client=Client()), "vector_db": FakeVectorDb}
    builder.toolkit = ToolkitBuilder({"tavily": {"enabled": True, "tools": None}}, groups=groups)
    return builder


def test_laura_delegates_and_the_team_works_in_two_levels():
    fake = Team()
    agent, gateway = build(fake).build()
    handle = AgentStreamer(agent, gateway, channel=SideChannel()).start(
        [{"role": "user", "content": "o que mudou nas leis de dados?"}],
        config={"configurable": {"knowledge_base_ids": ["kb_a"]}})
    events = list(handle)
    starts = {(e.kind, e.name): e for e in events if e.phase is Phase.START}

    coordinator = starts[(EventKind.SUBAGENT, "deep-research")]
    web = starts[(EventKind.SUBAGENT, "web-researcher")]
    base = starts[(EventKind.SUBAGENT, "base-researcher")]
    assert (coordinator.depth, coordinator.agent) == (0, "main")
    assert web.parent_id == coordinator.id and web.agent == "deep-research" and web.depth == 1
    assert base.parent_id == coordinator.id
    page = starts[(EventKind.TOOL, "read_page")]
    assert page.parent_id == web.id and page.agent == "web-researcher" and page.depth == 2

    answer = handle.result.answer
    assert handle.result.error is None and answer.startswith("RELATORIO")   # entregue sem a Laura reescrever
    assert answer.endswith(f"**Links não confirmados pelas buscas:**\n- {INVENTED}")
    assert [e.data["text"] for e in events if e.kind is EventKind.RESPONSE and e.phase is Phase.END
            and e.data.get("final")] == [answer]
    assert sum("Your name is Laura" in s for s in fake.systems) == 1
    coordinator_systems = [s for s in fake.systems if "coordinator of a research" in s]
    assert len(coordinator_systems) == 2 and "# Legislation and regulation" in coordinator_systems[0]
    workers = [s for s in fake.systems if "researcher on a research team" in s]
    assert workers and all("Hoje é" in s for s in workers)


class Garbled(Team):
    """A primeira delegação do coordenador sai com um argumento a mais, como o modelo real já fez."""

    offered: list = Field(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={"offered": [getattr(tool, "name", None) for tool in tools]})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        system = str(messages[0].content) if messages and messages[0].type == "system" else ""
        tasks = [m for m in messages if isinstance(m, ToolMessage) and m.name == "task"]
        if "coordinator of a research" not in system or len(tasks) > 1:
            return super()._generate(messages, stop, run_manager, **kwargs)
        if "task" not in self.offered:
            return ChatResult(generations=[ChatGeneration(message=AIMessage("Não consegui pesquisar."))])
        args = {"subagent_type": "base-researcher", "description": "perfumes"}
        reply = (tool_round(tool_call("task", args if tasks else {**args, "lixo to=functions.task": 0}))
                 if not tasks or tasks[-1].status == "error" else AIMessage("RELATORIO dos perfumes"))
        return ChatResult(generations=[ChatGeneration(message=reply)])


def test_a_rejected_delegation_can_be_sent_again():
    agent, gateway = build(Garbled()).build()
    handle = AgentStreamer(agent, gateway, channel=SideChannel()).start(
        [{"role": "user", "content": "tabela de perfumes"}],
        config={"configurable": {"knowledge_base_ids": ["kb_a"]}})
    list(handle)
    assert handle.result.answer.startswith("RELATORIO")


class Recording(ScriptedChat):
    """Guarda as tools que o modelo recebeu em cada chamada."""

    seen: list = Field(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        self.seen.append({getattr(t, "name", None) or t.get("name") or t["function"]["name"] for t in tools})
        return self


def test_the_coordinator_has_its_team_and_no_general_purpose_agent_or_shell():
    fake = Recording(script=[AIMessage("relatório")], model_name=WORKER_MODEL.split(":")[1])
    builder = build(Team())
    builder.gateway = LLMGateway(MODEL, model=fake)
    runnable = ResearchCoordinator().spec(builder.subagent_context())["runnable"]
    runnable.invoke({"messages": [{"role": "user", "content": "briefing"}]})

    offered = fake.seen[-1]
    assert {"task", "knowledge_base_stats"} <= offered
    assert not offered & {"write_todos", "read_file", "ls", "execute", "internet_search"}
    task = runnable.nodes["tools"].bound.tools_by_name["task"].description
    assert "- web-researcher:" in task and "- base-researcher:" in task and "- general-purpose:" not in task


def test_a_subagent_gets_its_own_model_unless_the_model_was_injected(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    builder = AgentBuilder(replace(deep_spec(), dynamic_subagents=False), MODEL)

    assert builder.subagent_model(WORKER_MODEL).model_name == "gpt-5.4-mini"
    assert builder.subagent_model(WORKER_MODEL) is builder.subagent_model(WORKER_MODEL)
    assert builder.subagent_model(None) is builder.build_model()
    builder.gateway = LLMGateway(MODEL, model=Team())
    assert builder.subagent_model(WORKER_MODEL) is builder.build_model()


class Retired(ScriptedChat):
    """Modelo que o provedor tirou do ar: toda chamada falha."""

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise RuntimeError("Error code: 404 - The model has been deprecated")


def test_a_subagent_whose_own_model_fails_falls_back_to_the_agent_model():
    main = ScriptedChat(script=[AIMessage("achado com o modelo do agente")])
    builder = build(Team())
    builder.gateway = LLMGateway(MODEL, model=main)
    context = builder.subagent_context()
    context = replace(context, model_for=lambda spec: Retired() if spec else main)

    worker = WebResearcher().spec(context)["runnable"]
    result = worker.invoke({"messages": [{"role": "user", "content": "subpergunta"}]})

    assert result["messages"][-1].content == "achado com o modelo do agente"


def test_citations_are_checked_against_the_sources_of_this_turn():
    channel = SideChannel()
    channel.publish("tavily", "internet_search", "sources", [{"url": "https://old.com/a"}])
    channel.begin_turn()
    channel.publish("tavily", "read_page", "sources", [{"url": "https://www.gov.br/lei/"}])
    checks = CitationChecks(channel)

    answer = checks.check_citations("Ver (https://gov.br/lei), https://old.com/a e https://gov.br/lei.")

    assert "URLs citadas: 2. Vieram das buscas deste pedido: 1" in answer and "- https://old.com/a" in answer
    assert checks.check_citations("sem links").startswith("O rascunho não cita")
    assert normalize_url("https://WWW.Site.com/a/#x") == "site.com/a"
