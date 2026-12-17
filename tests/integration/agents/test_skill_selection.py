"""Skills desligadas no chat: saem do prompt, a leitura é recusada e o resto do turno continua igual."""

from __future__ import annotations

from langchain_core.messages import AIMessage

from src.frontend.web.server.agents import skill_scope
from src.harness.builder import AgentBuilder
from src.harness.model.llm_gateway import LLMGateway
from src.harness.model.model_config import ModelConfig
from src.harness.prompts.skill_selection import DISABLED_SKILLS_KEY
from src.harness.toolkit.build_toolkit import ToolkitBuilder
from tests.support.fakes import FAKE_GROUPS, FakeTavily, ScriptedChat, laura_spec, tool_call, tool_round

POST_SKILL = "/prompts/skills/post-redes-sociais/SKILL.md"


def run(disabled: list[str]) -> tuple[list[str], str]:
    """Roda um turno em que o modelo tenta ler a skill de posts; devolve os system prompts e o que a tool respondeu."""
    config = ModelConfig.from_spec("openai:gpt-6.1-sol")
    model = ScriptedChat(script=[tool_round(tool_call("read_file", {"file_path": POST_SKILL})), AIMessage(content="ok")])
    builder = AgentBuilder(laura_spec(), config)
    builder.gateway = LLMGateway(config, model=model)
    builder.toolkit = ToolkitBuilder({"tavily": {"enabled": True, "tools": None}}, groups=FAKE_GROUPS)
    agent, _ = builder.build()
    result = agent.invoke({"messages": [("user", "oi")]}, config={"configurable": skill_scope(disabled)})
    systems = [call[3] for call in model.calls("main")]
    return systems, str([m for m in result["messages"] if m.type == "tool"][-1].content)


def test_enabled_skills_are_listed_and_readable():
    systems, read = run([])
    assert "**post-redes-sociais**" in systems[0] and "**simple-research**" in systems[0]
    assert "Post para redes sociais" in read


def test_a_disabled_skill_leaves_the_prompt_and_cannot_be_read():
    systems, read = run(["post-redes-sociais"])
    assert "**post-redes-sociais**" not in systems[0] and "**simple-research**" in systems[0]
    assert "Skills desligadas pelo usuário" in systems[0]
    assert "desligada pelo usuário" in read and "Post para redes sociais" not in read


def test_scope_ignores_anything_that_is_not_a_list():
    assert skill_scope(None) == {} and skill_scope("x") == {} and skill_scope(["a"]) == {DISABLED_SKILLS_KEY: ["a"]}
