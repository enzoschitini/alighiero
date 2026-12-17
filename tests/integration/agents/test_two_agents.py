"""Os dois agentes do catálogo: a Laura Quick (busca direta) e a Laura Deep (pesquisa em equipe). Offline."""
from src.agents.catalog import AGENTS, DEFAULT_AGENT, load_agent
from src.harness.toolkit.build_toolkit import ToolkitBuilder
from tests.support.fakes import deep_spec, laura_spec

WEB_AND_BASE = ("tavily", "vector_db")


def tools_of(spec) -> set[str]:
    config = {name: {"enabled": True, "tools": None} for name in WEB_AND_BASE}
    return ToolkitBuilder(config, groups=spec.group_factories()).tool_names()


def test_the_catalog_offers_both_agents_and_starts_with_the_quick_one():
    assert list(AGENTS) == ["laura", "laura-deep"] and DEFAULT_AGENT == "laura"
    assert [load_agent(agent_id).name for agent_id in AGENTS] == ["Laura Quick", "Laura Deep"]


def test_the_quick_agent_only_searches():
    spec = laura_spec()
    assert tools_of(spec) == {"internet_search", "similarity_search", "knowledge_base_stats"}
    assert [s.name for s in spec.subagents] == ["researcher", "redator"]
    assert spec.modes == () and not any(s.relay for s in spec.subagents)


def test_the_deep_agent_also_opens_pages_and_documents():
    spec = deep_spec()
    assert tools_of(spec) == {"internet_search", "read_page", "similarity_search", "read_document",
                              "knowledge_base_stats"}
    assert [s.name for s in spec.subagents] == ["deep-research", "redator"]
    assert [mode.id for mode in spec.modes] == ["deep-research"]


def test_each_agent_reads_its_own_prompts():
    quick, deep = laura_spec(), deep_spec()
    assert quick.prompts.root != deep.prompts.root
    assert "read_page" not in quick.prompts.system_prompt and "read_page" in deep.prompts.system_prompt
