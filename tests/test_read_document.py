"""Tool `read_document` (grupo `vector_db`): vector store real, com índice e embeddings falsos. Offline."""
from typing import TypedDict

from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding
from langgraph.graph import END, START, StateGraph

from src.agents.shared.tools.vector_db import PAGE_CHUNKS, VectorDbTools, merge_chunks
from src.harness.toolkit.side_channel import SideChannel
from src.harness.toolkit.turn_scope import KNOWLEDGE_BASES_KEY
from src.vector_store.pinecone.test.fakes import FakeIndex
from src.vector_store.pinecone.vector_store import VectorStore

DEFAULT = ({"id": "kb_padrao", "namespace": "ns_padrao"},)


def store(namespace):
    return VectorStore(FakeIndex(), namespace, DeterministicFakeEmbedding(size=8), 8)


def setup(chunks: list[str]):
    own, default = store("knowledge_base_temp"), store("ns_padrao")
    own.write_document("kb_a.f1", [Document(page_content=text) for text in chunks],
                       {"knowledge_base_id": "kb_a", "file_id": "f1", "file_name": "contrato.pdf"})
    default.write_document("legado", [Document(page_content=f"catalogo trecho {i}") for i in range(3)],
                           {"file_id": "c1", "file_name": "Catalogo Ciclo 01.pdf"})
    bases = [{"id": "kb_padrao", "name": "Padrão", "files": [], "inventory": [{"name": "Catalogo Ciclo 01.pdf"}]},
             {"id": "kb_a", "name": "Minha", "files": [{"id": "f1", "name": "contrato.pdf", "status": "processed"},
                                                        {"id": "f2", "name": "rascunho.pdf", "status": "processing"}]}]
    namespaces = {"knowledge_base_temp": own, "ns_padrao": default}
    channel = SideChannel()
    tools = VectorDbTools(channel, open_store=namespaces.__getitem__, default_bases=DEFAULT, load_bases=lambda: bases)
    return tools, channel


def read(tools, bases=("kb_a", "kb_padrao"), **arguments):
    class State(TypedDict):
        answer: str

    graph = StateGraph(State)
    graph.add_node("read", lambda state: {"answer": tools.read_document(**arguments)})
    graph.add_edge(START, "read")
    graph.add_edge("read", END)
    return graph.compile().invoke({"answer": ""}, config={"configurable": {KNOWLEDGE_BASES_KEY: list(bases)}})["answer"]


def test_a_user_file_comes_whole_in_order_and_in_parts():
    chunks = [f"parte {i} " + "x" * 30 for i in range(PAGE_CHUNKS + 2)]
    tools, channel = setup(chunks)

    first = read(tools, file_name="CONTRATO.pdf")
    second = read(tools, file_name="contrato", page=2)

    assert first.startswith("Arquivo contrato.pdf, parte 1 de 2. Para continuar, leia a parte 2.")
    assert first.index("parte 0") < first.index("parte 5") and "parte 6" not in first
    assert "parte 6" in second and "parte 7" in second and "Para continuar" not in second
    published = channel.query(kind="documents")[0].payload[0]
    assert (published["file_name"], published["id"]) == ("contrato.pdf", "kb_a.f1")


def test_a_default_base_file_brings_the_passages_of_that_file_only():
    tools, _ = setup(["texto"])

    answer = read(tools, file_name="Catalogo Ciclo 01.pdf", focus="perfume")

    assert "não guarda a ordem do texto" in answer and "catalogo trecho" in answer


def test_unknown_or_unready_file_lists_the_available_ones():
    tools, _ = setup(["texto"])

    answer = read(tools, file_name="rascunho.pdf")

    assert answer.startswith("Arquivo não encontrado") and "contrato.pdf" in answer and "rascunho.pdf." in answer


def test_a_file_outside_the_selected_bases_is_not_read():
    tools, _ = setup(["texto"])

    assert read(tools, bases=("kb_padrao",), file_name="contrato.pdf").startswith("Arquivo não encontrado")


def test_without_a_selected_base_nothing_is_read():
    tools, _ = setup(["texto"])

    assert read(tools, bases=(), file_name="contrato.pdf").startswith("Busca não executada")


def test_merge_removes_the_overlap_between_chunks():
    first = "começo do texto " + "a" * 30 + " fim compartilhado entre os dois trechos"
    second = "fim compartilhado entre os dois trechos e a continuação"

    assert merge_chunks([first, second]).endswith("dois trechos e a continuação")
    assert merge_chunks([first, second]).count("fim compartilhado") == 1
    assert merge_chunks(["sem relação", "outro texto qualquer"]) == "sem relação\noutro texto qualquer"
