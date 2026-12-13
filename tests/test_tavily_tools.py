"""Tools `internet_search` e `read_page` (grupo `tavily`) com um cliente falso. Offline e sem custo."""

from src.agents.shared.tools.tavily import MAX_PAGE_CHARS, TavilyTools
from src.harness.toolkit.side_channel import SideChannel


class Client:
    """Cliente falso: guarda os argumentos e devolve o que o teste pediu."""

    def __init__(self, search=None, extract=None, error=None):
        self.calls, self._search, self._extract, self._error = [], search, extract, error

    def search(self, query, **options):
        self.calls.append(("search", query, options))
        if self._error:
            raise self._error
        return self._search or {"results": []}

    def extract(self, **options):
        self.calls.append(("extract", options))
        if self._error:
            raise self._error
        return self._extract or {"results": [], "failed_results": []}


def tools(**client):
    channel = SideChannel()
    fake = Client(**client)
    return TavilyTools(channel, client=fake), fake, channel


def test_search_passes_only_the_filters_that_were_chosen():
    group, client, _ = tools(search={"results": []})

    group.internet_search("lei de dados", max_results=50, time_range="year", include_domains=["gov.br"])

    _, query, options = client.calls[0]
    assert query == "lei de dados"
    assert options == {"max_results": 10, "topic": "general", "search_depth": "basic", "time_range": "year",
                       "include_domains": ["gov.br"]}


def test_search_shows_the_date_when_the_source_has_one_and_publishes_the_sources():
    results = [{"title": "Notícia", "url": "https://a.com/n", "content": "trecho", "published_date": "2026-12-01"},
               {"title": "Sem data", "url": "https://b.com/x", "content": "outro"}]
    group, _, channel = tools(search={"results": results})

    answer = group.internet_search("x", topic="news")

    assert "Publicado em: 2026-12-01" in answer and answer.count("Publicado em") == 1
    assert [item["url"] for item in channel.query(kind="sources")[0].payload] == ["https://a.com/n", "https://b.com/x"]


def test_search_failure_goes_back_to_the_model():
    group, _, _ = tools(error=RuntimeError("caiu"))

    assert group.internet_search("x") == "Erro na busca: RuntimeError: caiu"


def test_read_page_asks_only_the_parts_related_to_the_question():
    group, client, channel = tools(extract={"results": [{"url": "https://a.com/p", "raw_content": "o valor é 10"}]})

    answer = group.read_page(["https://a.com/p", "ftp://x", "nada"], question="qual o valor?")

    assert client.calls[0][1] == {"urls": ["https://a.com/p"], "extract_depth": "basic", "format": "markdown",
                                  "query": "qual o valor?", "chunks_per_source": 5}
    assert answer.startswith("Texto extraído") and "o valor é 10" in answer
    assert channel.query(kind="sources", tool="read_page")[0].payload[0]["url"] == "https://a.com/p"


def test_read_page_cuts_long_pages_reports_failures_and_the_limit():
    urls = [f"https://a.com/{i}" for i in range(4)]
    extract = {"results": [{"url": urls[0], "raw_content": "x" * (MAX_PAGE_CHARS + 50)}],
               "failed_results": [{"url": urls[1], "error": "403"}]}
    group, client, _ = tools(extract=extract)

    answer = group.read_page(urls)

    assert len(client.calls[0][1]["urls"]) == 3 and "query" not in client.calls[0][1]
    assert "texto cortado" in answer and f"Não foi possível abrir {urls[1]}: 403" in answer
    assert f"Ignorada (limite de 3 por chamada): {urls[3]}" in answer


def test_read_page_without_a_valid_url_does_not_call_the_service():
    group, client, _ = tools()

    assert group.read_page("não é url").startswith("Nenhuma URL válida") and client.calls == []
