"""Busca semântica e estatísticas das bases de conhecimento: as do usuário (namespace temporário) e as padrão (namespace próprio).

Canal direto: arquivo, score e texto de cada trecho, para o modelo.
Canal lateral: kind="documents" com `{id, file_id, file_name, score}` de cada trecho.
O alcance vem do turno: só as bases marcadas no chat; sem marcação, não há conexão, embedding nem consulta.

Como testar, na raiz do repositório (sem custo, sem rede):
    uv run --with pytest python -m pytest tests/test_vector_db_tool.py
"""

import logging
from collections.abc import Callable
from typing import Annotated

from pydantic import WithJsonSchema

from src.agents.shared.tools.knowledge_stats import KnowledgeStats
from src.embedding.config import DEFAULT_BASES, NAMESPACE
from src.harness.toolkit.base import ToolGroup
from src.harness.toolkit.side_channel import SideChannel
from src.harness.toolkit.turn_scope import selected_knowledge_bases
from src.vector_store.pinecone.vector_store import VectorRecord, VectorStore

MIN_RESULTS = 3
MAX_RESULTS = 10
TopK = Annotated[int, WithJsonSchema({"type": "integer", "minimum": MIN_RESULTS, "maximum": MAX_RESULTS})]
NO_BASE_SELECTED = ("Busca não executada: nenhuma base de conhecimento marcada no chat. Diga ao usuário para marcar "
                    "uma ou mais bases no botão + e não responda como se tivesse consultado a base.")

logger = logging.getLogger(__name__)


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
    """Grupo com as tools `similarity_search` e `knowledge_base_stats`.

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
        return {"similarity_search": self.similarity_search, "knowledge_base_stats": self.knowledge_base_stats}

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
                f"{record.text.strip()}"
                for position, record in enumerate(records, 1)
            )
        except Exception as error:
            logger.warning("similarity search failed: %s", type(error).__name__,
                           exc_info=logger.isEnabledFor(logging.DEBUG))
            return f"Erro na busca: {type(error).__name__}: {error}"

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
