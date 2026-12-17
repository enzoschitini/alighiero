"""Busca, leitura de arquivos e estatísticas das bases de conhecimento: as do usuário (namespace temporário) e as padrão
(namespace próprio).

Canal direto: arquivo, score e texto de cada trecho, para o modelo; ou o texto de um arquivo (`read_document`).
Canal lateral: kind="documents" com `{id, file_id, file_name, score}` de cada trecho.
O alcance vem do turno: só as bases marcadas no chat; sem marcação, não há conexão, embedding nem consulta.

Como testar, na raiz do repositório (sem custo, sem rede):
    uv run --with pytest python -m pytest tests/integration/tools/test_vector_db_tool.py
"""

import logging
import re
from collections.abc import Callable
from typing import Annotated

from pydantic import WithJsonSchema

from src.agents.shared.tools.knowledge_stats import KnowledgeStats
from src.embedding.config import CHUNK_OVERLAP, DEFAULT_BASES, NAMESPACE
from src.harness.toolkit.base import ToolGroup
from src.harness.toolkit.side_channel import SideChannel
from src.harness.toolkit.turn_scope import selected_knowledge_bases
from src.vector_store.pinecone.vector_store import VectorRecord, VectorStore

MIN_RESULTS = 3
MAX_RESULTS = 10
PAGE_CHUNKS = 6
FOCUS_CHUNKS = 5
MAX_SUGGESTED_FILES = 15
TopK = Annotated[int, WithJsonSchema({"type": "integer", "minimum": MIN_RESULTS, "maximum": MAX_RESULTS})]
NO_BASE_SELECTED = ("Busca não executada: nenhuma base de conhecimento marcada no chat. Diga ao usuário para marcar "
                    "uma ou mais bases no botão + e não responda como se tivesse consultado a base.")

logger = logging.getLogger(__name__)


def compact(text: str) -> str:
    """Tira o enchimento do texto de PDF (linhas só de traços, espaços no fim, linhas em branco seguidas)."""
    try:
        cleaned = re.sub(r"(?m)^[ \t]*[-_=]{5,}[ \t]*$\n?", "", str(text))
        cleaned = re.sub(r"(?m)[ \t]+$", "", cleaned)
        return re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    except Exception:
        logger.exception("failed to compact the passage")
        raise


def open_knowledge_store(namespace: str) -> VectorStore:
    """VectorStore de um namespace; o import é tardio para só conectar se a tool for usada."""
    try:
        from src.embedding.pipeline import open_pinecone_store

        return open_pinecone_store(namespace)
    except Exception:
        logger.warning("knowledge vector store unavailable", exc_info=logger.isEnabledFor(logging.DEBUG))
        raise


def load_knowledge_bases() -> list[dict]:
    """Bases registradas em `local_database/`, com os arquivos de cada uma; não conecta ao vector store."""
    try:
        from src.embedding.knowledge_base import KnowledgeBaseService
        from src.embedding.pipeline import EmbeddingPipeline
        from src.storage.factory import Storage, StorageSettings

        database = Storage.open(StorageSettings()).database
        return KnowledgeBaseService(database, EmbeddingPipeline(), DEFAULT_BASES).bases()
    except Exception:
        logger.warning("knowledge base registry unavailable", exc_info=logger.isEnabledFor(logging.DEBUG))
        raise


class VectorDbTools(ToolGroup):
    """Grupo com as tools `similarity_search`, `read_document` e `knowledge_base_stats`.

    Parâmetros:
        channel: canal lateral.
        open_store: devolve o VectorStore de um namespace; chamado na primeira busca nele.
        default_bases: bases padrão, cada uma com `id` e `namespace`.
        load_bases: devolve as bases registradas, com os arquivos.
    """

    name = "vector_db"

    def __init__(self, channel: SideChannel, open_store: Callable[[str], VectorStore] | None = None,
                 default_bases: tuple[dict[str, str], ...] = DEFAULT_BASES,
                 load_bases: Callable[[], list[dict]] | None = None) -> None:
        """Guarda as dependências. Sem rede."""
        super().__init__(channel)
        self._open_store = open_store
        self._load_bases = load_bases
        self._stores: dict[str, VectorStore] = {}
        self._default_namespaces = {base["id"]: base["namespace"] for base in default_bases}

    def tools(self) -> dict[str, Callable]:
        """As tools oferecidas ao agente."""
        return {"similarity_search": self.similarity_search, "read_document": self.read_document,
                "knowledge_base_stats": self.knowledge_base_stats}

    def knowledge_base_stats(self) -> str:
        """Estatísticas das bases de conhecimento marcadas no chat, já em tabelas Markdown.

        Use quando o pedido for sobre a base em si: quantos arquivos, quais formatos, tamanho, quais documentos ela
        tem, ou uma visão geral dela. Os números cobrem a base inteira (não são amostra). Não lê o conteúdo dos
        arquivos: para isso use `similarity_search`.
        """
        try:
            selected = selected_knowledge_bases()
            if not selected:
                logger.info("knowledge base statistics skipped: no knowledge base selected")
                return NO_BASE_SELECTED
            bases = (self._load_bases or load_knowledge_bases)()
            chosen = [base for base in bases if base["id"] in selected]
            if not chosen:
                return "As bases marcadas não existem mais."
            return KnowledgeStats(chosen).markdown()
        except Exception as error:
            logger.warning("knowledge base statistics failed: %s", type(error).__name__,
                           exc_info=logger.isEnabledFor(logging.DEBUG))
            return f"Erro nas estatísticas: {type(error).__name__}: {error}"

    def similarity_search(self, query: str, k: TopK) -> str:
        """Busca por significado nas bases de conhecimento: os arquivos da tela Knowledge.

        Use para perguntas sobre o conteúdo desses arquivos. Só funciona quando o usuário marcou bases no chat, e a
        busca fica restrita a elas. A interface já mostra ao usuário os arquivos consultados: não os liste na resposta,
        a menos que ele peça.

        Args:
            query: o que procurar, em linguagem natural.
            k: top K, a quantidade de trechos a trazer, de 3 a 10. Decida a cada busca conforme o pedido:
                3 ou 4 para algo pontual (um produto, um preço); 5 ou 6 para uma pergunta comum; 7 a 10 para
                comparar, listar vários itens ou ter um panorama.
        """
        k = max(MIN_RESULTS, min(k, MAX_RESULTS))
        try:
            bases = selected_knowledge_bases()
            if not bases:
                logger.info("similarity search skipped: no knowledge base selected")
                return NO_BASE_SELECTED
            records = self._search(query, k, bases)
            self.publish("similarity_search", "documents", [
                {
                    "id": record.id,
                    "file_id": record.metadata.get("file_id", ""),
                    "file_name": record.metadata.get("file_name", ""),
                    "score": record.score,
                }
                for record in records
            ])
            if not records:
                return "Nenhum documento encontrado."
            return "\n\n".join(
                f"[{position}] {record.metadata.get('file_name', 'sem nome')} (score {record.score:.3f})\n"
                f"{compact(record.text)}"
                for position, record in enumerate(records, 1)
            )
        except Exception as error:
            logger.warning("similarity search failed: %s", type(error).__name__,
                           exc_info=logger.isEnabledFor(logging.DEBUG))
            return f"Erro na busca: {type(error).__name__}: {error}"

    def read_document(self, file_name: str, page: int = 1, focus: str = "") -> str:
        """Lê um arquivo das bases marcadas além dos trechos que a busca devolve.

        Use quando a resposta depende do documento e não só do trecho mais parecido: uma cláusula, as condições,
        uma tabela inteira, tudo o que um arquivo diz sobre um assunto. Passe o nome do arquivo como aparece na
        busca ou em `knowledge_base_stats`. Arquivos enviados pelo usuário vêm inteiros, em partes (`page` 1, 2...);
        a resposta diz quantas partes há. Nas bases padrão, que não guardam a ordem do texto, vêm os trechos do
        arquivo mais ligados a `focus`.

        Args:
            file_name: nome do arquivo, como aparece na busca.
            page: parte a ler, começando em 1 (só para arquivos lidos inteiros).
            focus: o que você procura no arquivo, em poucas palavras; necessário nas bases padrão.
        """
        try:
            selected = selected_knowledge_bases()
            if not selected:
                logger.info("document reading skipped: no knowledge base selected")
                return NO_BASE_SELECTED
            bases = [base for base in (self._load_bases or load_knowledge_bases)() if base["id"] in selected]
            found = self._find_file(file_name, bases)
            if found is None:
                names = [file["name"] for base in bases for file in self._files_of(base)]
                listed = ", ".join(names[:MAX_SUGGESTED_FILES]) or "nenhum"
                return f"Arquivo não encontrado nas bases marcadas: {file_name}. Arquivos disponíveis: {listed}."
            base, file = found
            if base["id"] in self._default_namespaces:
                if page > 1:
                    return (f"Arquivo {file['name']}: esta base não tem partes; a leitura com `focus` já trouxe os "
                            "trechos. Use outro `focus` se procura outro assunto.")
                return self._read_focused(base, file, focus)
            return self._read_whole(base, file, page)
        except Exception as error:
            logger.warning("document reading failed: %s", type(error).__name__, exc_info=logger.isEnabledFor(logging.DEBUG))
            return f"Erro na leitura: {type(error).__name__}: {error}"

    def _read_whole(self, base: dict, file: dict, page: int) -> str:
        """Uma parte do arquivo do usuário, com os trechos em ordem e a sobreposição entre eles removida."""
        try:
            document_id = f"{base['id']}.{file['id']}"
            records = self._get_store(NAMESPACE).get_document(document_id)
            if not records:
                return f"O arquivo {file['name']} ainda não tem texto indexado."
            pages = max(1, -(-len(records) // PAGE_CHUNKS))
            page = max(1, min(int(page), pages))
            chunk = records[(page - 1) * PAGE_CHUNKS: page * PAGE_CHUNKS]
            self._publish_document(document_id, file)
            more = f" Para continuar, leia a parte {page + 1}." if page < pages else ""
            return (f"Arquivo {file['name']}, parte {page} de {pages}.{more}\n\n"
                    + compact(merge_chunks([record.text for record in chunk])))
        except Exception:
            logger.debug("failed to read the whole document", exc_info=True)
            raise

    def _read_focused(self, base: dict, file: dict, focus: str) -> str:
        """Os trechos de um arquivo da base padrão mais ligados a `focus`."""
        try:
            query = focus.strip() or file["name"]
            records = self._get_store(self._default_namespaces[base["id"]]).search(
                query, k=FOCUS_CHUNKS, filter={"file_name": {"$eq": file["name"]}})
            if not records:
                return f"Nada encontrado no arquivo {file['name']} sobre: {query}."
            self._publish_document(records[0].id, {"id": records[0].metadata.get("file_id", ""), "name": file["name"]},
                                   records[0].score)
            note = "" if focus.strip() else " Passe `focus` para trazer as partes certas."
            header = (f"Arquivo {file['name']}: os {len(records)} trechos mais ligados a \"{query}\" (esta base não "
                      f"guarda a ordem do texto, então o arquivo não vem inteiro).{note}")
            return "\n\n".join([header, *(f"[{position}] {compact(record.text)}"
                                           for position, record in enumerate(records, 1))])
        except Exception:
            logger.debug("failed to read the focused passages", exc_info=True)
            raise

    def _publish_document(self, document_id: str, file: dict, score: float | None = None) -> None:
        """Registra o arquivo lido entre os arquivos consultados do turno."""
        try:
            self.publish("read_document", "documents", [
                {"id": document_id, "file_id": file.get("id", ""), "file_name": file["name"], "score": score}])
        except Exception:
            logger.exception("failed to publish the document read")
            raise

    @classmethod
    def _find_file(cls, file_name: str, bases: list[dict]) -> tuple[dict, dict] | None:
        """(base, arquivo) pelo nome exato, sem diferenciar maiúsculas; senão o único que contém o nome."""
        try:
            wanted = str(file_name or "").strip().casefold()
            if not wanted:
                return None
            pairs = [(base, file) for base in bases for file in cls._files_of(base)]
            exact = [pair for pair in pairs if pair[1]["name"].casefold() == wanted]
            partial = [pair for pair in pairs if wanted in pair[1]["name"].casefold()]
            return (exact or partial)[0] if exact or len(partial) == 1 else None
        except Exception:
            logger.exception("failed to find the file %r", file_name)
            raise

    @staticmethod
    def _files_of(base: dict) -> list[dict]:
        """Arquivos prontos para leitura: os do usuário já processados e o inventário das bases padrão."""
        try:
            files = [file for file in base.get("files", []) if file.get("status", "processed") == "processed"]
            return [*files, *base.get("inventory", [])]
        except Exception:
            logger.exception("failed to list the files of the base")
            raise

    def _search(self, query: str, k: int, bases: list[str]) -> list[VectorRecord]:
        """Os k melhores trechos entre o namespace do usuário (filtrado pelas bases) e o de cada base padrão."""
        try:
            records: list[VectorRecord] = []
            own = [base for base in bases if base not in self._default_namespaces]
            if own:
                records += self._get_store(NAMESPACE).search(query, k=k, filter={"knowledge_base_id": {"$in": own}})
            for base in bases:
                if base in self._default_namespaces:
                    records += self._get_store(self._default_namespaces[base]).search(query, k=k)
            return sorted(records, key=lambda record: record.score, reverse=True)[:k]
        except Exception:
            logger.debug("failed to search the knowledge bases", exc_info=True)
            raise

    def _get_store(self, namespace: str) -> VectorStore:
        """VectorStore aberto na primeira busca; se falhar, a próxima tenta de novo."""
        try:
            if namespace not in self._stores:
                self._stores[namespace] = (self._open_store or open_knowledge_store)(namespace)
            return self._stores[namespace]
        except Exception:
            logger.debug("failed to open the vector store", exc_info=True)
            raise


def merge_chunks(texts: list[str], max_overlap: int = CHUNK_OVERLAP + 50, min_overlap: int = 20) -> str:
    """Junta trechos consecutivos tirando o texto repetido entre o fim de um e o começo do outro."""
    try:
        merged = ""
        for text in texts:
            text = text.strip()
            overlap = next((size for size in range(min(max_overlap, len(merged), len(text)), min_overlap - 1, -1)
                            if merged.endswith(text[:size])), 0)
            merged = text if not merged else merged + (text[overlap:] if overlap else f"\n{text}")
        return merged
    except Exception:
        logger.exception("failed to merge the document chunks")
        raise
