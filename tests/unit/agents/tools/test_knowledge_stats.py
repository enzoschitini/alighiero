"""Estatísticas das bases de conhecimento (tool `knowledge_base_stats`), sem disco nem rede."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from src.agents.shared.tools.knowledge_stats import MAX_LISTED_FILES, KnowledgeStats
from src.agents.shared.tools.vector_db import VectorDbTools
from src.embedding.config import DEFAULT_BASES
from src.harness.toolkit.side_channel import SideChannel
from src.harness.toolkit.turn_scope import KNOWLEDGE_BASES_KEY


def file(name, size=2048, chunks=3, status="processed", error=""):
    return {"name": name, "ext": name.rsplit(".", 1)[-1], "size": size, "chunks": chunks, "status": status,
            "error": error, "addedAt": 1796849425333}


def base(base_id, *files):
    return {"id": base_id, "name": base_id.upper(), "files": list(files)}


def stats_inside_a_turn(tools, selected):
    class State(TypedDict):
        answer: str

    graph = StateGraph(State)
    graph.add_node("stats", lambda state: {"answer": tools.knowledge_base_stats()})
    graph.add_edge(START, "stats")
    graph.add_edge("stats", END)
    return graph.compile().invoke({"answer": ""}, config={"configurable": {KNOWLEDGE_BASES_KEY: selected}})["answer"]


def test_counts_files_formats_sizes_and_chunks_of_the_selected_bases_only():
    bases = [base("kb_a", file("a.pdf"), file("b.pdf"), file("c.txt", size=100, chunks=1)), base("kb_b", file("z.csv"))]
    tools = VectorDbTools(SideChannel(), load_bases=lambda: bases)

    answer = stats_inside_a_turn(tools, ["kb_a"])

    assert "| Arquivos | 3 |" in answer
    assert "| Trechos indexados | 7 |" in answer
    assert "| PDF | 2 | 67% | 4.0 KB | 6 |" in answer
    assert "| TXT | 1 | 33% | 100 B | 1 |" in answer
    assert "z.csv" not in answer


def test_files_that_are_not_indexed_are_listed_apart_and_not_counted():
    failed = file("broken.pdf", status="failed", error="No text could be extracted from this file.")

    answer = KnowledgeStats([base("kb_a", file("a.pdf"), failed)]).markdown()

    assert "| Arquivos | 1 |" in answer
    assert "| broken.pdf | KB_A | No text could be extracted from this file. |" in answer


def test_the_default_base_is_counted_from_its_inventory():
    default = {**DEFAULT_BASES[0], "files": []}

    answer = KnowledgeStats([default]).markdown()

    assert "| Arquivos | 8 |" in answer
    assert "| Trechos indexados | 784 |" in answer
    assert "| PDF | 8 | 100% | — | 784 |" in answer


def test_long_lists_are_cut_and_pipes_in_names_do_not_break_the_table():
    files = [file(f"a|{number}.txt") for number in range(MAX_LISTED_FILES + 2)]

    answer = KnowledgeStats([base("kb_a", *files)]).markdown()

    assert "Mais 2 arquivo(s) fora desta lista." in answer
    assert "a\\|0.txt" in answer


def test_without_a_selected_base_nothing_is_loaded():
    def explode():
        raise AssertionError("não deveria ler o registro")

    tools = VectorDbTools(SideChannel(), load_bases=explode)

    assert "nenhuma base de conhecimento marcada" in stats_inside_a_turn(tools, [])


def test_an_empty_base_says_so():
    assert "ainda não têm arquivos" in KnowledgeStats([base("kb_a")]).markdown()
