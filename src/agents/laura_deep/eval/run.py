"""Roda as perguntas de teste da Laura e mede o nível escolhido, o custo e o tempo de cada uma.

Cada pergunta é um pedido novo (sem conversa anterior), com as bases e os modos que ela declara. O nível é lido do
que o agente fez: nenhuma tool = conversa; só busca = pontual; abriu página ou arquivo = verificada; chamou a
`deep-research` = profunda. As respostas ficam no JSONL para conferir o acerto à mão, e cada run fica também no
rastreamento (`python -m src.frontend.tracing`).

Uso, na raiz do repositório:
    uv run python -m src.agents.laura_deep.eval.run --list                  # mostra as perguntas; sem custo
    uv run python -m src.agents.laura_deep.eval.run --only web-p1,kb-v1     # COM CUSTO: chama o modelo, Tavily e Pinecone
    uv run python -m src.agents.laura_deep.eval.run --level pontual --out local/eval/pontual.jsonl
Custo: uma pergunta comum fica perto de US$ 0,03; uma profunda, de US$ 0,20 a 0,35 (estimativa). Todas: ~US$ 2,50.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from src.agents.catalog import load_agent  # noqa: E402
from src.harness.prompts.user_instructions import CONTEXT_KEY, MODES_KEY  # noqa: E402
from src.harness.runtime import AgentRuntime  # noqa: E402
from src.harness.streaming import AgentStreamer, EventKind, Phase  # noqa: E402
from src.harness.toolkit.turn_scope import KNOWLEDGE_BASES_KEY  # noqa: E402

QUESTIONS = Path(__file__).resolve().parent / "questions.json"
DEEP = "deep-research"
OPENING_TOOLS = {"read_page", "read_document"}
SEARCH_TOOLS = {"internet_search", "similarity_search", "knowledge_base_stats"}

logger = logging.getLogger(__name__)


class EvalRunner:
    """Roda as perguntas e devolve uma linha de medida por pergunta. Parâmetro: `runtime`, a Laura já montada."""

    def __init__(self, runtime: AgentRuntime, bases: dict[str, str]) -> None:
        self.runtime = runtime
        self.bases = bases

    def run(self, question: dict[str, Any]) -> dict[str, Any]:
        """Roda uma pergunta e mede o que aconteceu."""
        try:
            started = time.perf_counter()
            streamer = AgentStreamer(self.runtime.agent, self.runtime.gateway, options=self.runtime.stream_options,
                                     channel=self.runtime.toolkit.channel, tracer=self.runtime.tracer, origin="eval")
            handle = streamer.start([{"role": "user", "content": question["text"]}],
                                    config={"configurable": self.scope(question)})
            delegated = [event.name for event in handle
                         if event.kind is EventKind.SUBAGENT and event.phase is Phase.START]
            result = handle.result
            tools = set((result.stats.tools if result.stats else {}) or {})
            chosen = self.level(tools, delegated)
            return {
                "id": question["id"], "expected": question["level"], "chosen": chosen,
                "ok": chosen == question["level"], "cost_usd": result.report.cost_usd if result.report else None,
                "seconds": round(time.perf_counter() - started, 1), "tools": sorted(tools), "subagents": delegated,
                "error": f"{type(result.error).__name__}: {result.error}" if result.error else None,
                "question": question["text"], "answer": result.answer,
            }
        except Exception:
            logger.exception("failed to run question %s", question.get("id"))
            raise

    def scope(self, question: dict[str, Any]) -> dict[str, Any]:
        """`configurable` do pedido: bases marcadas (com o mesmo aviso que a interface manda) e modos ligados."""
        try:
            scope: dict[str, Any] = {}
            bases = question.get("bases") or []
            if bases:
                lines = "\n".join(f"- {self.bases.get(base, base)}" for base in bases)
                scope[KNOWLEDGE_BASES_KEY] = bases
                scope[CONTEXT_KEY] = ("## Bases de conhecimento marcadas pelo usuário\nPara este pedido, consulte-as "
                                      "com a busca na base de conhecimento (ela já está restrita a elas).\n" + lines)
            if question.get("modes"):
                scope[MODES_KEY] = question["modes"]
            return scope
        except Exception:
            logger.exception("failed to build the scope of %s", question.get("id"))
            raise

    @staticmethod
    def level(tools: set[str], delegated: list[str]) -> str:
        """O nível pelo que o agente fez."""
        if DEEP in delegated:
            return "profunda"
        if tools & OPENING_TOOLS:
            return "verificada"
        if tools & SEARCH_TOOLS:
            return "pontual"
        return "conversa"


def select(questions: list[dict], only: str | None, level: str | None) -> list[dict]:
    """As perguntas pedidas por id ou por nível; sem filtro, todas."""
    wanted = {item.strip() for item in only.split(",")} if only else None
    return [q for q in questions if (wanted is None or q["id"] in wanted) and (level is None or q["level"] == level)]


def summary(rows: list[dict]) -> str:
    """Tabela curta no terminal: uma linha por pergunta e o total."""
    lines = [f"{'id':8} {'esperado':11} {'escolhido':11} {'custo':>8} {'tempo':>7}"]
    for row in rows:
        cost = f"{row['cost_usd']:.3f}" if row["cost_usd"] is not None else "—"
        mark = "" if row["ok"] else "  ✗"
        lines.append(f"{row['id']:8} {row['expected']:11} {row['chosen']:11} {cost:>8} {row['seconds']:>6}s{mark}"
                     + (f"  erro: {row['error']}" if row["error"] else ""))
    costs = [row["cost_usd"] for row in rows if row["cost_usd"] is not None]
    hits = sum(row["ok"] for row in rows)
    lines.append(f"\nNível certo: {hits}/{len(rows)}. Custo total: US$ {sum(costs):.3f}. "
                 f"Tempo total: {sum(row['seconds'] for row in rows):.0f}s.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Lê as opções, roda as perguntas e grava o JSONL."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="store_true", help="só lista as perguntas (sem custo)")
    parser.add_argument("--only", help="ids separados por vírgula")
    parser.add_argument("--level", choices=["conversa", "pontual", "verificada", "profunda"])
    parser.add_argument("--out", help="arquivo JSONL (padrão: local/eval/<data-hora>.jsonl)")
    args = parser.parse_args(argv)
    data = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    chosen = select(data["questions"], args.only, args.level)
    if args.list:
        for q in chosen:
            print(f"{q['id']:8} {q['level']:11} {q['text']}")
        return 0
    runtime = AgentRuntime.start(load_agent("laura-deep"))
    if runtime.agent is None:
        print(f"Agente indisponível: {runtime.startup_error}")
        return 1
    out = Path(args.out or Path("local/eval") / f"{datetime.now():%Y%m%d-%H%M%S}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    runner, rows = EvalRunner(runtime, data.get("bases", {})), []
    with out.open("w", encoding="utf-8") as file:
        for question in chosen:
            print(f"… {question['id']}: {question['text']}", flush=True)
            row = runner.run(question)
            rows.append(row)
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            file.flush()
    print(summary(rows))
    print(f"Respostas em {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
