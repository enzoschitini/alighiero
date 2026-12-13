"""Os cortes de custo e tempo: entrega direta, rodada única e resposta forçada na última chamada. Offline."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.agents.shared.tools.vector_db import compact
from src.harness.subagents.limits import FinalAnswerMiddleware, RelayReportMiddleware, SingleRoundMiddleware


class Request(SimpleNamespace):
    def override(self, **changes):
        return Request(**{**vars(self), **changes})


def call(name="task", **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": "c1"}])


def result(text="relatório", **extra):
    return ToolMessage(text, tool_call_id="c1", name="task", **extra)


def relay(messages):
    return RelayReportMiddleware(("deep-research",)).before_model({"messages": messages}, None)


def test_the_report_is_the_answer():
    update = relay([call(subagent_type="deep-research", description="briefing"), result()])
    assert update["jump_to"] == "end" and update["messages"][0].content == "relatório"


@pytest.mark.parametrize("messages", [
    [HumanMessage("oi")],
    [call(subagent_type="redator", description="post"), result()],
    [call(subagent_type="deep-research", description="[revisar] salvar em arquivo"), result()],
    [call(subagent_type="deep-research", description="b"), result("Model call limits exceeded: run limit")],
    [call(subagent_type="deep-research", description="b"), result(status="error")],
])
def test_the_main_model_still_answers(messages):
    assert relay(messages) is None


def test_the_last_call_has_no_tools():
    request = Request(messages=[HumanMessage("x"), call(), result()], tools=["search"])
    assert FinalAnswerMiddleware(3).wrap_model_call(request, lambda r: r).tools == ["search"]
    request = request.override(messages=[*request.messages, call(), result()])
    last = FinalAnswerMiddleware(3).wrap_model_call(request, lambda r: r)
    assert last.tools == [] and isinstance(last.messages[-1], HumanMessage)


def test_there_is_no_second_round():
    tools = [SimpleNamespace(name="task"), SimpleNamespace(name="knowledge_base_stats")]
    request = Request(messages=[HumanMessage("x")], tools=tools)
    assert len(SingleRoundMiddleware().wrap_model_call(request, lambda r: r).tools) == 2
    request = request.override(messages=[HumanMessage("x"), call(), result()])
    assert [t.name for t in SingleRoundMiddleware().wrap_model_call(request, lambda r: r).tools] == ["knowledge_base_stats"]


def test_compact_removes_only_the_padding_of_pdf_text():
    assert compact("A  \n\n\n\n----------\n| B |\n|---|\n") == "A\n\n| B |\n|---|"
