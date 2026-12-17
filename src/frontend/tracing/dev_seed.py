"""Gera dados SINTÉTICOS de rastreamento no mesmo formato do `tracing/` (para desenvolver e testar a interface).

    python -m src.frontend.tracing.dev_seed --out PASTA [--runs 25] [--seed 7] [--no-running]

Roda de verdade o agente REAL (create_deep_agent + middlewares) offline, com modelos falsos (`tests/fakes*.py`) e o
`Tracer` ligado; depois reescreve os horários e as durações dos JSONs (espalha os runs em ~10 dias e infla as latências)
mantendo a coerência entre os arquivos. Nada é gravado em `local_database/tracing/`.

Conteúdo (25 runs em 4 sessões): run simples, com várias tools, com 1 e 2 subagents `pesquisador`, com o `redator`,
com erro (do modelo e de tool), cancelado, com chamada de resumo de contexto; 3 configs (modelos, prompts, regras e
limites diferentes), preços fictícios (custo em 2 dos 3 modelos) e, no fim, um run "em andamento" (só o `run.json`).
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import random
import re
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from langchain_core.messages import AIMessage, AIMessageChunk  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult  # noqa: E402

from src.agents.catalog import DEFAULT_AGENT, load_agent  # noqa: E402
from src.harness.builder import AgentBuilder  # noqa: E402
from src.harness.memory.build_memory import MemoryBuilder  # noqa: E402
from src.storage.factory import Storage, StorageSettings  # noqa: E402
from src.harness.model.llm_gateway import LLMGateway  # noqa: E402
from src.harness.model.model_config import ModelConfig  # noqa: E402
from src.harness.prompts.agent_prompts import AgentPrompts, format_today  # noqa: E402
from src.harness.prompts.workspace import WorkspaceAccess  # noqa: E402
from src.harness.runtime import AgentRuntime  # noqa: E402
from src.harness.streaming import AgentStreamer, EventKind, Phase  # noqa: E402
from src.harness.subagents.base import SubagentDef  # noqa: E402
from src.harness.toolkit.build_toolkit import ToolkitBuilder  # noqa: E402
from src.harness.toolkit.side_channel import SideChannel  # noqa: E402
from src.harness.tracing import TraceOptions, Tracer, build_config_snapshot  # noqa: E402
from src.harness.tracing.options import DEFAULT_DIR  # noqa: E402
from src.harness.tracing.snapshot import config_hash  # noqa: E402
from tests.support.fakes import SUMMARY_MARKER, read_skill, search, tool_call, tool_round  # noqa: E402
from tests.support.fakes_stream import StreamingScriptedChat  # noqa: E402

SPEC = load_agent(DEFAULT_AGENT)


class SeedResearcher(SubagentDef):
    """Pesquisador de um ângulo, só para os dados sintéticos (o fake o reconhece pelo começo do prompt)."""

    name = "pesquisador"
    description = "Pesquisa na web um único ângulo de uma pergunta e devolve os achados com as fontes."
    system_prompt = "Você é um pesquisador. Pesquise o ângulo recebido com `internet_search` e devolva os achados."
    toolkit = {"tavily": {"enabled": True, "tools": ["internet_search"]}}


SEED_SUBAGENTS = {"pesquisador": SeedResearcher,
                  **{cls.name: cls for cls in SPEC.subagents if cls.name == "redator"}}
STREAMING = AgentRuntime.stream_options_for(SPEC)

# --------------------------------------------------------------------------- erros fictícios (o `type` aparece nos JSONs)


class RateLimitError(Exception):
    pass


class APITimeoutError(Exception):
    pass


class OverloadedError(Exception):
    pass


class SearchUnavailableError(Exception):
    pass


# ------------------------------------------------------------------------------------------------ modelo falso
_lock = threading.Lock()
_DOMAINS = ["g1.globo.com", "espn.com.br", "reuters.com", "bbc.com", "pt.wikipedia.org", "techcrunch.com", "docs.python.org",
            "github.com", "gov.br", "bloomberg.com", "infomoney.com.br", "folha.uol.com.br", "arxiv.org", "mit.edu"]


def _size(message: Any) -> int:
    size = len(str(message.content))
    if isinstance(message, AIMessage):
        size += len(str(message.tool_calls))
    return size


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "pagina"


def _findings(angle: str, rng: random.Random) -> str:
    base = angle.strip().rstrip(".")
    lines = []
    for i in range(rng.randint(3, 5)):
        dom = rng.choice(_DOMAINS)
        lines.append(f"- {base}: point {i + 1} with a figure of {rng.randint(18, 94)}% "
                     f"({dom}/{_slug(base)}-{i + 1}, 2026-11-{rng.randint(10, 24):02d})")
    return "\n".join(lines) + "\nGaps: " + rng.choice(["none", "official 2026 figures are missing", "one of the sources disagrees"])


class SeedChat(StreamingScriptedChat):
    """Modelo falso com streaming, tokens/cache/reasoning realistas e pequenas esperas (o horário é reescrito depois).

    Principal: segue o `script` (um item `Exception` é levantado). Subagents (`pesquisador`/`redator`): decidem pela situação,
    porque rodam em paralelo e compartilham o modelo. Chamadas de resumo: texto fixo (herdado)."""

    model_name: str = "gpt-6.1-sol"
    provider: str = "openai"
    seed: int = 0
    slow: bool = False
    base_input_tokens: int = 6500   # system prompt + schemas das tools (o fake não os repassa)
    n_calls: int = 0

    def _get_ls_params(self, stop=None, **kwargs):
        return {"ls_provider": self.provider, "ls_model_name": self.model_name, "ls_model_type": "chat"}

    # ---- decisão da resposta
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        system = str(messages[0].content) if messages and messages[0].type == "system" else ""
        if len(messages) == 1 and SUMMARY_MARKER in str(messages[0].content):
            return super()._generate(messages, stop=stop)
        if "Você é um pesquisador" in system:
            reply = self._sub_reply("pesquisador", messages)
        elif "Você é um redator" in system:
            reply = self._sub_reply("redator", messages)
        else:
            with _lock:
                item = self.script[self.cursor] if self.cursor < len(self.script) else AIMessage(content="fim")
                self.cursor += 1
            if isinstance(item, BaseException):
                raise item
            reply = item
        return ChatResult(generations=[ChatGeneration(message=reply)])

    @staticmethod
    def _sub_reply(role: str, messages) -> AIMessage:
        task = next((str(m.content) for m in messages if m.type == "human"), "tema")
        topic = task.split(":", 1)[-1].strip()[:90]
        rng = random.Random(hashlib.sha1(task.encode()).hexdigest())
        if not any(m.type == "tool" for m in messages):
            q = topic.lower().rstrip(".")
            return tool_round(search(q), search(q + " 2026")) if rng.random() < 0.45 else tool_round(search(q))
        if role == "pesquisador":
            return AIMessage(_findings(topic, rng))
        d1, d2 = rng.sample(_DOMAINS, 2)
        return AIMessage(f"{topic}: the essentials in a few lines, with what changed this week and what comes next. "
                         f"Worth following over the next few days.\n\n#agents #ai #data\n\nSources:\nhttps://{d1}/{_slug(topic)}\n"
                         f"https://{d2}/{_slug(topic)}-2\n\nNote: figures from different sources were not reconciled.")

    # ---- streaming com usage
    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        reply = self._generate(messages, stop=stop).generations[0].message   # pode levantar (erro do modelo)
        with _lock:
            self.n_calls += 1
            n = self.n_calls
        rng = random.Random(f"{self.seed}-{n}")
        text = reply.content if isinstance(reply.content, str) else ""
        in_tok = self.base_input_tokens + sum(_size(m) for m in messages) // 4 + rng.randint(-120, 160)
        out_tok = max(6, (len(text) + len(str(reply.tool_calls))) // 4 + rng.randint(0, 12))
        time.sleep(rng.uniform(0.015, 0.05))   # tempo até o 1º token
        if reply.tool_calls:
            chunks = [{"name": c["name"], "args": json.dumps(c["args"], ensure_ascii=False), "id": c["id"], "index": i}
                      for i, c in enumerate(reply.tool_calls)]
            chunk = ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=chunks))
            if run_manager:
                run_manager.on_llm_new_token("", chunk=chunk)
            yield chunk
        else:
            words = text.split(" ")
            for i, w in enumerate(words):
                piece = w + (" " if i < len(words) - 1 else "")
                chunk = ChatGenerationChunk(message=AIMessageChunk(content=piece))
                if run_manager:
                    run_manager.on_llm_new_token(piece, chunk=chunk)
                yield chunk
                time.sleep(0.02 if self.slow else 0.0012)
        cache_read = 0 if n == 1 else int(in_tok * rng.uniform(0.62, 0.93))
        in_details: dict[str, int] = {"cache_read": cache_read}
        if self.provider == "anthropic":
            in_details["cache_creation"] = int(in_tok * 0.9) if n == 1 else int((in_tok - cache_read) * rng.uniform(0.3, 0.8))
        out_details = {"reasoning": rng.randint(0, out_tok // 2)} if self.provider != "anthropic" and rng.random() < 0.7 else {}
        stop_key, stop_val = (("stop_reason", "tool_use" if reply.tool_calls else "end_turn") if self.provider == "anthropic"
                              else ("finish_reason", "tool_calls" if reply.tool_calls else "stop"))
        yield ChatGenerationChunk(message=AIMessageChunk(
            content="", chunk_position="last",
            usage_metadata={"input_tokens": in_tok, "output_tokens": out_tok, "total_tokens": in_tok + out_tok,
                            "input_token_details": in_details, "output_token_details": out_details},
            response_metadata={stop_key: stop_val, "model_name": self.model_name, "model_provider": self.provider,
                               "service_tier": "default"},
        ))


class ChatOpenAI(SeedChat):
    __module__ = "langchain_openai.chat_models.base"


class ChatAnthropic(SeedChat):
    __module__ = "langchain_anthropic.chat_models"


class ChatGoogleGenerativeAI(SeedChat):
    __module__ = "langchain_google_genai.chat_models"


# ---------------------------------------------------------------------------------------------- busca falsa
class FakeTavilyClient:
    """Cliente falso do Tavily: resultados determinísticos pela query, com uma pequena espera."""

    def search(self, query: str, max_results: int = 5, topic: str = "general", **options: Any) -> dict:
        rng = random.Random(hashlib.sha1(query.encode()).hexdigest())
        time.sleep(rng.uniform(0.02, 0.085))
        results = []
        for i, dom in enumerate(rng.sample(_DOMAINS, min(max_results, len(_DOMAINS)))):
            body = " ".join(f"According to the analysis of {query}, indicator {j} changed {rng.randint(1, 40)}% over the period."
                            for j in range(1, rng.randint(4, 14)))
            results.append({"title": f"{query.capitalize()}: what we know ({i + 1})", "url": f"https://{dom}/{_slug(query)}-{i + 1}",
                            "content": body})
        return {"results": results}

    def extract(self, urls: list[str], **options: Any) -> dict:
        return {"results": [{"url": url, "raw_content": f"Text of the page {url}."} for url in urls], "failed_results": []}


class SeedTavily(SPEC.tool_groups["tavily"]):
    def __init__(self, channel: SideChannel) -> None:
        super().__init__(channel, client=FakeTavilyClient())


class SeedTavilyFail(SeedTavily):
    """Variante cuja busca estoura (o run termina em erro, com a tool marcada como falha)."""

    def internet_search(self, query: str, max_results: int = 5, topic: str = "general") -> str:
        """Busca na web e devolve título, URL e trecho de cada resultado.

        Args:
            query: o que pesquisar.
            max_results: quantidade máxima de resultados.
            topic: "general", "news" ou "finance".
        """
        time.sleep(0.06)
        raise SearchUnavailableError("Tavily: 503 Service Unavailable (search service is down)")


# ------------------------------------------------------------------------------------------------- configs
class VariantPrompts(AgentPrompts):
    """`AgentPrompts` com um trecho extra no system prompt e a data fixa da config (o hash não muda a cada dia)."""

    def __init__(self, extra: str, today: datetime) -> None:
        super().__init__(SPEC.prompts, WorkspaceAccess(SPEC.workspace))
        self._extra, self._today = extra, today

    @property
    def system_prompt(self) -> str:
        return self.spec.system_prompt + self.spec.today_prompt.format(today=format_today(self._today)) + self._extra


@dataclass
class Variant:
    key: str
    spec: str
    provider: str
    model_id: str
    extra_prompt: str
    temperature: float | None = None
    thinking: str | None = None
    max_tokens: int | None = None
    prices: dict[str, tuple[float, float]] | None = None   # USD por 1M tokens (entrada, saída): fictícios
    subagents: dict = field(default_factory=lambda: {"pesquisador": {"enabled": True}, "redator": {"enabled": True}})
    limits: dict = field(default_factory=dict)
    drop_rule: int | None = None        # índice da regra removida do snapshot
    edit_rule: int | None = None        # índice da regra alterada no snapshot
    model_cls: type = ChatOpenAI
    first_used: datetime | None = None


VARIANTS = {
    "A": Variant("A", "openai:gpt-6.1-sol", "openai", "gpt-6.1-sol", "", model_cls=ChatOpenAI),
    "B": Variant("B", "anthropic:claude-sonnet-5-5", "anthropic", "claude-sonnet-5-5",
                 "\n\n## Style (v2)\nAlways answer in English, with short bullet points, and cite the sources at the end.\n",
                 temperature=0.3, thinking="low", prices={"claude-sonnet-5-5": (3.0, 15.0)}, drop_rule=3, model_cls=ChatAnthropic),
    "C": Variant("C", "google_genai:gemini-3-flash", "google_genai", "gemini-3-flash",
                 "\n\n## Style (v3)\nBe concise: at most 5 lines per answer, no introduction and without repeating the question.\n",
                 temperature=0.7, max_tokens=4096, prices={"gemini-3-flash": (0.35, 2.8)},
                 subagents={"pesquisador": {"enabled": True}, "redator": {"enabled": False}},
                 limits={"model_call_limit": 14, "subagent_call_limit": 8}, edit_rule=2, model_cls=ChatGoogleGenerativeAI),
}


def _snapshot_for(v: Variant) -> dict[str, Any]:
    """Snapshot declarado da config `v`: o real do repositório com o prompt/regras/limites da variante."""
    cfg = ModelConfig.from_spec(v.spec, temperature=v.temperature, thinking=v.thinking, max_tokens=v.max_tokens, timeout=120, max_retries=2)
    snap = build_config_snapshot(cfg, replace(SPEC, dynamic_subagents=False, subagents=tuple(SEED_SUBAGENTS.values())),
                                 streaming=STREAMING)
    for name, options in v.subagents.items():
        if isinstance(snap.get("subagents"), dict) and name in snap["subagents"]:
            snap["subagents"][name]["enabled"] = options["enabled"]
    prompts = snap.get("prompts")
    if isinstance(prompts, dict):
        prompts["system_prompt"] = VariantPrompts(v.extra_prompt, v.first_used or datetime.now()).system_prompt
        rules = prompts.get("rules")
        if isinstance(rules, list):
            if v.edit_rule is not None and v.edit_rule < len(rules):
                r = dict(rules[v.edit_rule])
                r["text"] = str(r.get("text", "")) + "\n- (v3) Prefer answers of up to 5 lines.\n"
                r["chars"], r["sha256"] = len(r["text"]), hashlib.sha256(r["text"].encode()).hexdigest()[:16]
                rules[v.edit_rule] = r
            if v.drop_rule is not None and v.drop_rule < len(rules):
                dropped = rules.pop(v.drop_rule)
                files = prompts.get("memory_files")
                if isinstance(files, list):
                    prompts["memory_files"] = [f for f in files if not str(f).endswith(str(dropped.get("path", "?")).split("/")[-1])]
    if v.limits and isinstance(snap.get("limits"), dict):
        snap["limits"].update(v.limits)
    return snap


# ------------------------------------------------------------------------------------------------- cenários
@dataclass
class Scenario:
    idx: int
    session: int
    config: str
    kind: str                    # simple | search | multi | research1 | research2 | writer | error_model | error_tool | cancel
    prompt: str
    answer: str = ""
    queries: list[str] = field(default_factory=list)
    angles: list[str] = field(default_factory=list)
    summary: bool = False
    slow_scale: bool = False     # latência inflada (run lento)
    error: str = ""              # tipo de erro do modelo: rate | timeout | overloaded


def _src(*urls: str) -> str:
    return "\n\n**Sources:**\n" + "\n".join(f"- {u}" for u in urls)


PLAN: list[Scenario] = [
    # --- sessão 1 (CLI, config A, há ~9 dias)
    Scenario(1, 1, "A", "simple", "What is an AI agent with tools? Answer in 3 sentences.",
             "An AI agent with tools is a language model that, besides generating text, decides to call external functions (search, files, APIs) to get data or take action. "
             "It works in cycles: it thinks, calls a tool, reads the result and repeats until it has the answer. "
             "This replaces the model's static memory with current, verifiable information."),
    Scenario(2, 1, "A", "search", "What is the dollar exchange rate today?",
             "The dollar is trading near **R$ 5.27**, up 0.3% on the day, according to the main finance portals." + _src("https://www.infomoney.com.br/cotacoes/dolar", "https://www.bloomberg.com/br/dolar"),
             queries=["dollar exchange rate today brazilian real"]),
    Scenario(3, 1, "A", "search", "Who won the latest Real Madrid vs Barcelona clasico?",
             "The latest clasico ended **Real Madrid 2-1 Barcelona**, in Madrid, with a decisive goal in stoppage time. The result narrows the gap between the two in the table." + _src("https://www.espn.com.br/futebol/clasico", "https://www.laliga.com/resultados"),
             queries=["latest clasico Real Madrid Barcelona result", "El Clasico final score"]),
    Scenario(4, 1, "A", "multi", "Give me an overview of what's new in Python 3.14 and what changes for typing users.",
             "## Python 3.14: overview\n\n- **Deferred annotations** become the default (PEP 649/749): lower import cost and fewer quotes around forward references.\n"
             "- **Template strings** (`t\"...\"`) let you process interpolations before building the text.\n- **Experimental JIT interpreter** and incremental GC improvements.\n\n"
             "### For typing\nAnnotations are now evaluated on demand; use `annotationlib` to inspect them. `from __future__ import annotations` still works, but is no longer needed." + _src("https://docs.python.org/3.14/whatsnew/3.14.html", "https://peps.python.org/pep-0649/"),
             queries=["python 3.14 what's new", "PEP 649 annotations deferred", "python 3.14 template strings", "python 3.14 jit performance"]),
    Scenario(5, 1, "A", "research1", "Compare Postgres and SQLite for a local app with few users.",
             "**Recommendation:** SQLite.\n\nFor a local app with few users, SQLite removes the server, backup is copying a file and read performance is excellent. "
             "Postgres pays off with many concurrent writers, extensions (pgvector) or remote access.\n\n| Criterion | SQLite | Postgres |\n|---|---|---|\n| Operation | none | server |\n| Write concurrency | limited | high |\n| Backup | copy a file | pg_dump |" + _src("https://www.sqlite.org/whentouse.html"),
             angles=["When SQLite is enough and what its concurrency limits are"]),
    Scenario(6, 1, "A", "writer", "Write a LinkedIn post about observability for AI agents.",
             "Your agent answered wrong. Do you know in which call?\n\nObservability for agents is not a luxury: it is seeing every prompt, every tool and every cent spent. Without it, debugging turns into guessing.\n\n"
             "#AI #Agents #Observability\n\nSources:\nhttps://techcrunch.com/agent-observability\n\nNote: figures from different sources were not reconciled.",
             angles=["LinkedIn post about observability for AI agents"]),
    Scenario(7, 1, "A", "error_tool", "Search today's news about the Selic rate.", "", queries=["selic news today copom"]),
    Scenario(8, 1, "A", "simple", "Thanks! Can you summarize what we did so far?",
             "Sure. We covered the dollar rate, the latest clasico, what's new in Python 3.14 and the Postgres vs SQLite comparison. "
             "I also left a LinkedIn post ready. The only pending item is the Selic search, which failed because the search service was unavailable."),
    # --- sessão 2 (web, config B, há ~6 dias)
    Scenario(9, 2, "B", "simple", "How does prompt caching work in Anthropic models?",
             "Prompt caching reuses the prompt prefix between calls: you mark cache points (`cache_control`) and the provider stores the processing of that part.\n\n"
             "- The first call **writes** the cache (costs a little more).\n- The next ones **read** the cache (much cheaper and faster), as long as the prefix is identical and within its lifetime.\n"
             "- Changing anything before the cache point invalidates that part."),
    Scenario(10, 2, "B", "research2", "Compare the LangGraph and CrewAI frameworks on two fronts: architecture and maturity.",
             "## LangGraph vs CrewAI\n\n**Architecture.** LangGraph models the agent as a state graph with explicit flow control and checkpoints; CrewAI organizes roles (agents) and tasks in a more declarative process.\n\n"
             "**Maturity.** LangGraph has a bigger ecosystem (LangSmith, managed deployment) and more frequent releases; CrewAI is growing fast, focused on prototyping.\n\n"
             "**When to use:** LangGraph for long flows, with a human in the loop and persistence; CrewAI for teams of simple agents." + _src("https://github.com/langchain-ai/langgraph", "https://github.com/crewAIInc/crewAI"),
             angles=["LangGraph and CrewAI architecture", "LangGraph and CrewAI maturity and ecosystem"]),
    Scenario(11, 2, "B", "search", "How much is the Claude Pro plan today?",
             "The **Pro** plan costs about US$ 20 per month (or around US$ 17 on the annual plan). There are also Max plans, with higher usage limits." + _src("https://www.anthropic.com/pricing"),
             queries=["claude pro monthly price"], summary=True),
    Scenario(12, 2, "B", "multi", "Build a 4-week study plan on RAG with sources.",
             "## 4-week plan: RAG\n\n1. **Week 1:** embeddings and vector search basics (chunking, similarity).\n2. **Week 2:** basic retrieval + generation pipeline; evaluation with test questions.\n"
             "3. **Week 3:** hybrid (BM25 + vector), reranking and metadata filters.\n4. **Week 4:** continuous evaluation, observability and cost/latency.\n\nEach week ends with a mini project and an error report." + _src("https://arxiv.org/abs/2005.11401", "https://github.com/run-llama/llama_index"),
             queries=["RAG retrieval augmented generation tutorial", "RAG chunking strategies", "RAG reranking hybrid bm25", "RAG evaluation ragas"]),
    Scenario(13, 2, "B", "cancel", "Write a detailed 2000-word report on the history of LaLiga.",
             " ".join(["LaLiga was born in 1929, bringing the main Spanish clubs together in a national league competition."] * 5)),
    Scenario(14, 2, "B", "error_model", "List the movie releases for December.", "", queries=["movie releases december 2026"], error="rate"),
    # --- sessão 3 (CLI, config B depois C, há ~3 dias)
    Scenario(15, 3, "B", "search", "What is tomorrow's weather forecast in São Paulo?",
             "Tomorrow in São Paulo: **high of 29 °C**, low of 19 °C, with afternoon showers (60% chance)." + _src("https://www.climatempo.com.br/previsao-do-tempo/cidade/558/saopaulo-sp"),
             queries=["weather forecast são paulo tomorrow"]),
    Scenario(16, 3, "B", "research1", "Survey the current state of AI regulation in the European Union.",
             "**Summary:** the AI Act is in force and is applied in stages. Prohibitions apply since 2025; rules for general-purpose models, in 2026; high-risk systems, in 2027.\n\n"
             "There is an ongoing discussion about simplifying deadlines and reducing the burden on small companies." + _src("https://artificialintelligenceact.eu/", "https://www.europarl.europa.eu/topics/en/article/ai-act"),
             angles=["Application timeline of the European AI Act"], slow_scale=True),
    Scenario(17, 3, "B", "writer", "Write a short post about the Copa Libertadores final.",
             "Libertadores final: ninety minutes worth a generation.\n\nTwo clubs, a packed stadium and the chance to enter the history of the continent. Whoever handles the pressure takes the cup.\n\n"
             "#Libertadores #Football\n\nSources:\nhttps://www.espn.com.br/libertadores/final\n\nNote: kick-off time and venue as per the latest Conmebol notice.",
             angles=["Short post about the Copa Libertadores final"]),
    Scenario(18, 3, "C", "multi", "Summarize the 5 biggest tech news stories of this week.",
             "1. New generation of AI chips announced.\n2. Android update expands privacy features.\n3. Agent startup raises a US$ 120M round.\n4. European debate on rules for general-purpose models.\n5. Python 3.14 gains adoption in production." + _src("https://techcrunch.com/", "https://www.reuters.com/technology/"),
             queries=["biggest tech news this week", "AI chips launch november 2026", "agent startup funding round"]),
    Scenario(19, 3, "C", "research2", "Research the adoption of solar power in Brazil: costs and regulation.",
             "**Costs:** the price of residential systems fell about 12% in a year; average payback of 4 to 6 years.\n**Regulation:** Law 14,300 keeps net metering, with a gradual charge for grid use (Fio B)." + _src("https://www.gov.br/aneel", "https://www.absolar.org.br/"),
             angles=["Costs of residential solar systems in Brazil", "Distributed generation regulation (Law 14,300)"]),
    Scenario(20, 3, "C", "simple", "Translate to Portuguese: 'tracing shows every call the agent makes'.",
             "O tracing mostra cada chamada do agente."),
    Scenario(21, 3, "C", "search", "And what is the LaLiga table now?",
             "1. Barcelona; 2. Real Madrid; 3. Atlético de Madrid; 4. Athletic Club; 5. Real Sociedad." + _src("https://www.laliga.com/clasificacion"),
             queries=["laliga standings today"], summary=True),
    # --- sessão 4 (web, config A, hoje)
    Scenario(22, 4, "A", "research1", "What are the best practices for evaluating agents (evals) in production?",
             "**Best practices**\n\n1. Start with a small set of real cases, with a verifiable expected result.\n2. Measure by step (right tool? right arguments?) and not only the final answer.\n"
             "3. Run evals on every prompt/model change and compare by version.\n4. Monitor cost, latency and error rate in production, sampling for human review." + _src("https://arxiv.org/abs/2307.03109", "https://github.com/openai/evals"),
             angles=["Practices for evaluating AI agents in production"]),
    Scenario(23, 4, "A", "multi", "Prepare a briefing on Black Friday in Brazil: trends and prices.",
             "## Briefing: Black Friday 2026\n\n- Online sales are projected to grow **8%**.\n- Electronics and appliances lead in volume; fashion grows in average ticket.\n"
             "- Watch the price history: real discounts are around 15 to 25%.\n\n**Recommendation:** compare prices 30 days before and use alerts." + _src("https://www.reuters.com/brasil/black-friday", "https://g1.globo.com/economia/black-friday"),
             queries=["black friday 2026 brazil sales projection", "black friday price history real discount", "black friday trends categories"], slow_scale=True),
    Scenario(24, 4, "A", "error_model", "Search the latest OpenAI report on agent usage.", "", queries=["openai report agent usage"], error="timeout"),
    Scenario(25, 4, "A", "simple", "Thanks, that's all.", "You're welcome! Just call if you need anything."),
]

# ordem de prioridade quando `--runs` < 25 (garante variedade: 2 configs/tipos já nos primeiros)
_RANK = [2, 4, 6, 10, 13, 14, 11, 18, 7, 19, 22, 17, 24, 5, 12, 16, 9, 1, 15, 23, 21, 3, 20, 8, 25]


def _error_for(kind: str) -> BaseException:
    if kind == "timeout":
        return APITimeoutError("Request timed out after 120s")
    if kind == "overloaded":
        return OverloadedError("Overloaded: the provider is overloaded, try again")
    return RateLimitError("429 Too Many Requests: tokens-per-minute rate limit exceeded")


def _script(s: Scenario) -> list:
    answer = AIMessage(s.answer)
    q = s.queries
    if s.kind == "simple":
        return [answer]
    if s.kind == "search":
        return [tool_round(*[search(x) for x in q]), answer]
    if s.kind == "multi":
        todos = [{"content": "Pesquisar fontes", "status": "in_progress"}, {"content": "Escrever a resposta", "status": "pending"}]
        return [tool_round(read_skill(), tool_call("write_todos", {"todos": todos})),
                tool_round(*[search(x) for x in q[:3]]), *([tool_round(search(q[3]))] if len(q) > 3 else []), answer]
    if s.kind == "research1":
        return [tool_round(tool_call("task", {"description": f"Pesquise: {s.angles[0]}", "subagent_type": "pesquisador"})), answer]
    if s.kind == "research2":
        return [tool_round(*[tool_call("task", {"description": f"Pesquise: {a}", "subagent_type": "pesquisador"}) for a in s.angles]), answer]
    if s.kind == "writer":
        return [tool_round(tool_call("task", {"description": f"Escreva: {s.angles[0]}", "subagent_type": "redator"})), answer]
    if s.kind == "error_model":
        return [tool_round(*[search(x) for x in q]), _error_for(s.error)]
    if s.kind == "error_tool":
        return [tool_round(*[search(x) for x in q]), answer]
    return [answer]   # cancel


# ----------------------------------------------------------------------------------------- reescrita de tempo
_ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?\+00:00$")


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat(timespec="milliseconds")


def _remap(obj: Any, old0: float, new0: float, scale: float, key: str | None = None) -> Any:
    """Move para `new0` e estica por `scale` todo horário (ISO, `ts`, `created_at` epoch) e toda duração (`*_s`)."""
    if isinstance(obj, dict):
        return {k: _remap(v, old0, new0, scale, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_remap(v, old0, new0, scale, key) for v in obj]
    if isinstance(obj, str) and _ISO.match(obj):
        return _iso(new0 + (datetime.fromisoformat(obj).timestamp() - old0) * scale)
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if key and key.endswith("_s"):
            return round(obj * scale, 4)
        if key in ("ts", "created_at") and obj > 1e9:
            return new0 + (obj - old0) * scale
    return obj


def _write(path: Path, doc: Any) -> int:
    data = json.dumps(doc, ensure_ascii=False, indent=2, default=str).encode("utf-8")
    path.write_bytes(data)
    return len(data)


def _rewrite_run(run_dir: Path, *, new_start: datetime, scale: float, session_id: str, turn: int) -> dict[str, Any]:
    docs = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in run_dir.glob("*.json")}
    old0 = datetime.fromisoformat(docs["run.json"]["started_at"]).timestamp()
    new0 = new_start.timestamp()
    docs = {name: _remap(doc, old0, new0, scale) for name, doc in docs.items()}
    run = docs["run.json"]
    run["session_id"], run["turn"] = session_id, turn
    if isinstance(run.get("index_entry"), dict):
        run["index_entry"]["session_id"], run["index_entry"]["turn"] = session_id, turn
    for call in (docs.get("llm_calls.json") or {}).get("calls", []):
        out, lat = (call.get("usage") or {}).get("output_tokens"), call.get("latency_s")
        call["tokens_per_second"] = round(out / lat, 3) if out and lat else None
    sizes = {name: _write(run_dir / name, doc) for name, doc in docs.items() if name != "run.json"}
    run["files"] = {**{name: {"bytes": n} for name, n in sizes.items()}, "run.json": {"bytes": None}}
    _write(run_dir / "run.json", run)
    return run


# -------------------------------------------------------------------------------------------------- geração
def _session_starts(now: datetime) -> dict[int, datetime]:
    base = lambda days, h, m: (now - timedelta(days=days)).replace(hour=h, minute=m, second=7, microsecond=0)  # noqa: E731
    return {1: base(9, 13, 12), 2: base(6, 9, 31), 3: base(3, 16, 5), 4: now - timedelta(minutes=104)}


def _clear(out: Path) -> None:
    for name in ("runs", "configs"):
        shutil.rmtree(out / name, ignore_errors=True)
    for name in ("index.json", "sessions.json", "NOTES.txt"):
        (out / name).unlink(missing_ok=True)


def generate(out: Path, *, runs: int = 25, seed: int = 7, running: bool = True, quiet: bool = True) -> dict[str, Any]:
    """Gera os dados em `out` (recria `runs/`, `configs/`, `index.json`, `sessions.json`). Devolve um resumo."""
    out = Path(out).resolve()
    if out == DEFAULT_DIR.resolve() or DEFAULT_DIR.resolve() in out.parents:
        raise SystemExit("refusing to write into the real local_database/tracing data")
    if out.exists() and any(out.iterdir()) and not ((out / "NOTES.txt").exists() or (out / "index.json").exists()):
        raise SystemExit(f"{out} is not empty and does not look like a tracing data folder")
    out.mkdir(parents=True, exist_ok=True)
    _clear(out)

    plan = sorted(sorted(PLAN, key=lambda s: _RANK.index(s.idx))[:max(1, min(runs, len(PLAN)))], key=lambda s: s.idx)
    rng = random.Random(seed)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    starts = _session_starts(now)

    # horários de início de cada run (espaçados dentro da sessão; a 1ª run de cada sessão no início dela)
    when: dict[int, datetime] = {}
    cursor: dict[int, datetime] = {}
    for s in plan:
        t = cursor.get(s.session, starts[s.session])
        if s.session in cursor:
            t = t + timedelta(minutes=rng.randint(2, 17), seconds=rng.randint(0, 59))
            if rng.random() < 0.12:
                t += timedelta(minutes=50)
        cursor[s.session] = when[s.idx] = t
    for sid, t in cursor.items():   # a última run da sessão 4 precisa terminar antes de "agora"
        if t > now - timedelta(minutes=6):
            shift = t - (now - timedelta(minutes=6))
            for s in plan:
                if s.session == sid:
                    when[s.idx] -= shift

    for key, v in VARIANTS.items():
        first = next((when[s.idx] for s in plan if s.config == key), None)
        v.first_used = first
    snapshots = {v.spec: _snapshot_for(v) for v in VARIANTS.values() if v.first_used is not None}

    state = {"session": ""}
    tracer = Tracer(TraceOptions(enabled=True, base_dir=out, summary_marker=SUMMARY_MARKER),
                    config_snapshot=lambda cfg: copy.deepcopy(snapshots[cfg.spec]), session_provider=lambda: state["session"])
    session_ids = {sid: t.astimezone().strftime("%Y%m%d-%H%M%S") for sid, t in starts.items()}
    channels = {sid: SideChannel(session_provider=lambda sid=sid: session_ids[sid]) for sid in starts}
    history: dict[int, list[dict]] = {sid: [] for sid in starts}
    records: list[dict[str, Any]] = []

    sink = io.StringIO()
    for s in plan:
        v = VARIANTS[s.config]
        state["session"] = session_ids[s.session]
        group = SeedTavilyFail if s.kind == "error_tool" else SeedTavily
        fake = v.model_cls(model_name=v.model_id, provider=v.provider, seed=seed * 1000 + s.idx, script=_script(s), slow=s.kind == "cancel")
        cfg = ModelConfig.from_spec(v.spec, temperature=v.temperature, thinking=v.thinking, max_tokens=v.max_tokens, timeout=120, max_retries=2)
        messages = list(history[s.session])
        if s.summary:   # contexto grande: o resumo de contexto dispara (limite baixo só nesta montagem)
            messages += [{"role": "user", "content": "Here is the technical report I mentioned before. " + "conversation context " * 220},
                         {"role": "assistant", "content": "I read the report. " + "ok, understood " * 160}]
        messages.append({"role": "user", "content": s.prompt})
        origin = "cli" if s.session in (1, 3) else "web"
        trigger = 200 if s.summary else SPEC.memory.trigger_tokens
        run_spec = replace(
            SPEC, dynamic_subagents=False,
            subagents=tuple(cls for name, cls in SEED_SUBAGENTS.items() if v.subagents[name]["enabled"]),
            memory=replace(SPEC.memory, database="fake_vectorial", trigger_tokens=trigger),
        )
        with contextlib.redirect_stdout(sink):
            builder = AgentBuilder(run_spec, cfg, memory=MemoryBuilder(run_spec.memory, Storage.open(StorageSettings(root=out)).database),
                                   # só o Tavily, que tem versão falsa: o seed roda offline (sem Pinecone)
                                   toolkit=ToolkitBuilder({"tavily": {"enabled": True, "tools": None}},
                                                          channel=channels[s.session], groups={"tavily": group}))
            builder.gateway = LLMGateway(cfg, model=fake, prices=v.prices or {})
            builder.prompts = VariantPrompts(v.extra_prompt, v.first_used)
            agent, gateway = builder.build()
            handle = AgentStreamer(agent, gateway, options=STREAMING, channel=channels[s.session], tracer=tracer, origin=origin).start(messages)
            n_delta = 0
            for ev in handle:
                if s.kind == "cancel" and ev.kind is EventKind.RESPONSE and ev.phase is Phase.DELTA:
                    n_delta += 1
                    if n_delta == 14:
                        handle.cancel()
            handle.join(30)
        if handle.result.answer and not handle.result.error and not handle.result.cancelled:
            history[s.session] += messages[len(history[s.session]):] + [{"role": "assistant", "content": handle.result.answer}]
        scale = 7.0 if s.kind == "cancel" else rng.uniform(240, 380) if s.slow_scale else rng.uniform(14, 44)
        records.append({"scn": s, "run_id": handle.run_id, "scale": scale})

    # reescrita de horários/durações e índices
    for rec in records:
        s = rec["scn"]
        turn = sum(1 for r in records if r["scn"].session == s.session and r["scn"].idx <= s.idx)
        run = _rewrite_run(out / "runs" / rec["run_id"], new_start=when[s.idx], scale=rec["scale"], session_id=session_ids[s.session], turn=turn)
        rec.update(status=run["status"], started_at=run["started_at"], duration_s=run["duration_s"], config_hash=run["config_hash"],
                   cost=(run.get("totals") or {}).get("cost_usd"))

    running_id = None
    if running:
        s = plan[-1]
        state["session"] = session_ids[4]
        v = VARIANTS["A"]
        cfg = ModelConfig.from_spec(v.spec, timeout=120, max_retries=2)
        running_id = "ffff" + hashlib.md5(str(seed).encode()).hexdigest()[:28]
        tracer.begin_run(running_id, messages=[{"role": "user", "content": "Build a long comparison of LLM providers and their prices."}],
                         origin="web", model_config=cfg, turn=len(history[4]) // 2 + 1)
        run_dir = out / "runs" / running_id
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        old0 = datetime.fromisoformat(run["started_at"]).timestamp()
        run = _remap(run, old0, (now - timedelta(seconds=40)).timestamp(), 1.0)
        run["session_id"] = run["index_entry"]["session_id"] = session_ids[4]
        _write(run_dir / "run.json", run)
        tracer._collectors.pop(running_id, None)   # nunca termina: fica como um processo que morreu no meio

    # índice e sessões refeitos a partir dos run.json (já com os horários novos)
    (out / "sessions.json").unlink(missing_ok=True)
    index = tracer.rebuild_index()
    for entry in index["runs"]:
        tracer.store.update_session(entry, _iso(now.timestamp()))
    for h, first in {r["config_hash"]: min(when[x["scn"].idx] for x in records if x["config_hash"] == r["config_hash"]) for r in records}.items():
        path = out / "configs" / f"{h}.json"
        if path.exists():
            os.utime(path, (first.timestamp(), first.timestamp()))

    summary = {"out": str(out), "n_runs": len(records) + (1 if running_id else 0), "running_run_id": running_id,
               "sessions": {str(k): session_ids[k] for k in sorted({r["scn"].session for r in records})},
               "configs": sorted({r["config_hash"] for r in records}), "records": records}
    _write_notes(out, summary)
    return summary


def _write_notes(out: Path, summary: dict[str, Any]) -> None:
    rows = []
    durs = [r["duration_s"] or 0 for r in summary["records"]]
    for r in sorted(summary["records"], key=lambda r: r["started_at"]):
        s: Scenario = r["scn"]
        cost = f"{r['cost']:.4f}" if r.get("cost") is not None else "-"
        rows.append(f"  {r['started_at'][:19]}  S{s.session} cfg {s.config}  {s.kind:<11} {r['status']:<9} {r['duration_s'] or 0:>6.1f}s  usd {cost:<7} {r['run_id']}  {s.prompt[:48]}")
    text = (
        "Dados SINTETICOS do tracing (gerados por src.frontend.tracing.dev_seed; nada a ver com os dados reais).\n"
        f"Pasta: {summary['out']}\n"
        f"Runs: {summary['n_runs']} (incluindo 1 'running' sem arquivos alem do run.json: {summary['running_run_id']})\n"
        f"Sessoes: {', '.join(summary['sessions'].values())}   (S1 e S3 = origem cli, S2 e S4 = web)\n"
        f"Configs (hashes): {', '.join(summary['configs'])}\n"
        "  A = openai:gpt-6.1-sol (sem preco: cost_usd nulo) | B = anthropic:claude-sonnet-5-5 (preco ficticio, thinking low, regra 04 removida)\n"
        "  C = google_genai:gemini-3-flash (preco ficticio, sem redator, limites 14/8, regra 03 alterada). Prompts de sistema diferentes (v1/v2/v3).\n"
        "Tipos de run: simple, search, multi (skill+todos+varias buscas), research1 (1 subagent pesquisador), research2 (2 em paralelo),\n"
        "  writer (subagent redator), error_model (RateLimitError/APITimeoutError), error_tool (busca estoura), cancel (cancelado),\n"
        "  summary (chamada de resumo de contexto: runs 11 e 21). Latencias de ~3 a ~170 s (alguns runs lentos).\n"
        "Uso: python -m src.frontend.tracing --data-dir <esta pasta>\n\n"
        "inicio (UTC)         sessao cfg tipo        status    duracao  custo   run_id                            prompt\n" + "\n".join(rows) + "\n"
    )
    (out / "NOTES.txt").write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m src.frontend.tracing.dev_seed", description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, required=True, help="pasta de saída (formato de data/tracing/)")
    ap.add_argument("--runs", type=int, default=25, help="number of runs (1 to 25; with fewer, picks the most varied ones)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-running", action="store_true", help="do not create the 'running' run")
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    summary = generate(args.out, runs=args.runs, seed=args.seed, running=not args.no_running)
    print(f"{summary['n_runs']} runs in {summary['out']} ({time.perf_counter() - t0:.0f}s); see NOTES.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
