"""Busca de conversas pelo nome e pelas mensagens."""

from src.harness.memory.session_search import SessionSearch
from src.harness.memory.storage.storage_memory import MemoryRecord, SessionInfo


def _session(session_id: str, preview: str, title: str = "") -> SessionInfo:
    return SessionInfo(id=session_id, count=2, updated_at="2026-12-12", preview=preview, title=title)


def _message(session_id: str, content: str) -> MemoryRecord:
    return MemoryRecord(id="m", session_id=session_id, role="ai", content=content, created_at="2026-12-12")


def test_finds_a_word_that_is_only_in_the_messages():
    sessions = [_session("a", "olá"), _session("b", "bom dia")]
    messages = [_message("a", "Criei o **Relatório** de vendas."), _message("b", "Tudo bem?")]
    hits = SessionSearch().find("relatorio", sessions, messages)
    assert [(hit.session_id, hit.snippet) for hit in hits] == [("a", "Criei o Relatório de vendas.")]


def test_match_in_the_name_has_no_snippet():
    hits = SessionSearch().find("OLA", [_session("a", "x", title="Olá mundo")], [])
    assert [(hit.session_id, hit.snippet) for hit in hits] == [("a", "")]


def test_long_message_is_cut_around_the_term():
    messages = [_message("a", "é " * 100 + "relatório" + " fim" * 100)]
    snippet = SessionSearch().find("relatório", [_session("a", "olá")], messages)[0].snippet
    assert "relatório" in snippet
    assert snippet.startswith("…") and snippet.endswith("…") and len(snippet) < 120


def test_empty_query_finds_nothing():
    assert SessionSearch().find("   ", [_session("a", "olá")], []) == []
