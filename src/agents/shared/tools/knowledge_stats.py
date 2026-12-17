"""Estatísticas das bases de conhecimento em tabelas Markdown, calculadas do registro (sem busca e sem custo).

Como testar, na raiz do repositório (sem custo, sem rede):
    uv run --with pytest python -m pytest tests/unit/agents/tools/test_knowledge_stats.py
"""

import logging
from datetime import datetime
from typing import Any

MAX_LISTED_FILES = 30
UNKNOWN = "—"

logger = logging.getLogger(__name__)


class KnowledgeStats:
    """Monta o relatório das bases.

    Parâmetros:
        bases: bases como o `KnowledgeBaseService.bases()` devolve; a base padrão traz os arquivos em `inventory`.
    """

    def __init__(self, bases: list[dict[str, Any]]) -> None:
        """Separa os arquivos que a busca alcança dos que ficaram de fora."""
        try:
            self._bases = bases
            self._files: list[dict[str, Any]] = []
            self._left_out: list[dict[str, Any]] = []
            for base in bases:
                for file in (*base.get("files", []), *base.get("inventory", [])):
                    row = {**file, "base": base["name"]}
                    ready = file.get("status", "processed") == "processed"
                    (self._files if ready else self._left_out).append(row)
        except Exception:
            logger.exception("failed to read the knowledge bases")
            raise

    def markdown(self) -> str:
        """Totais, tabela por base, por formato e a lista de arquivos."""
        try:
            if not self._files:
                return "\n\n".join(["As bases marcadas ainda não têm arquivos indexados.", *self._left_out_section()])
            return "\n\n".join([self._totals(), self._by_base(), self._by_format(), self._file_list(),
                                *self._left_out_section()])
        except Exception:
            logger.exception("failed to build the knowledge base statistics")
            raise

    def _totals(self) -> str:
        """Uma linha por número geral."""
        try:
            return self._table("Visão geral", ("Indicador", "Total"), [
                ("Bases", len(self._bases)),
                ("Arquivos", len(self._files)),
                ("Formatos", len({file["ext"] for file in self._files})),
                ("Tamanho", self._size(self._files)),
                ("Trechos indexados", sum(file.get("chunks", 0) for file in self._files)),
            ])
        except Exception:
            logger.exception("failed to build the totals")
            raise

    def _by_base(self) -> str:
        """Arquivos, tamanho e trechos de cada base."""
        try:
            rows = []
            for base in self._bases:
                files = [file for file in self._files if file["base"] == base["name"]]
                rows.append((base["name"], len(files), self._size(files), sum(f.get("chunks", 0) for f in files)))
            return self._table("Por base", ("Base", "Arquivos", "Tamanho", "Trechos"), rows)
        except Exception:
            logger.exception("failed to build the table by base")
            raise

    def _by_format(self) -> str:
        """Arquivos por formato, do mais comum ao menos comum."""
        try:
            groups: dict[str, list[dict[str, Any]]] = {}
            for file in self._files:
                groups.setdefault(file["ext"], []).append(file)
            rows = [(ext.upper(), len(files), f"{len(files) / len(self._files):.0%}", self._size(files),
                     sum(f.get("chunks", 0) for f in files))
                    for ext, files in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))]
            return self._table("Por formato", ("Formato", "Arquivos", "%", "Tamanho", "Trechos"), rows)
        except Exception:
            logger.exception("failed to build the table by format")
            raise

    def _file_list(self) -> str:
        """Os arquivos, até `MAX_LISTED_FILES`."""
        try:
            rows = [(file["name"], file["base"], file["ext"].upper(), self._size([file]), file.get("chunks", 0),
                     self._date(file.get("addedAt"))) for file in self._files[:MAX_LISTED_FILES]]
            table = self._table("Arquivos", ("Arquivo", "Base", "Formato", "Tamanho", "Trechos", "Enviado em"), rows)
            hidden = len(self._files) - len(rows)
            return f"{table}\n\nMais {hidden} arquivo(s) fora desta lista." if hidden else table
        except Exception:
            logger.exception("failed to build the file list")
            raise

    def _left_out_section(self) -> list[str]:
        """Arquivos que a busca não alcança; vazio quando não há."""
        try:
            if not self._left_out:
                return []
            rows = [(file["name"], file["base"], file.get("error") or "em processamento") for file in self._left_out]
            return [self._table("Fora da busca (não indexados)", ("Arquivo", "Base", "Motivo"), rows)]
        except Exception:
            logger.exception("failed to build the list of files left out")
            raise

    @staticmethod
    def _table(title: str, header: tuple[str, ...], rows: list[tuple]) -> str:
        """Tabela Markdown com título; a barra vertical das células é escapada."""
        try:
            lines = [header, ("---",) * len(header), *rows]
            body = "\n".join("| " + " | ".join(str(cell).replace("|", "\\|") for cell in line) + " |"
                             for line in lines)
            return f"### {title}\n\n{body}"
        except Exception:
            logger.exception("failed to format the table %r", title)
            raise

    @staticmethod
    def _size(files: list[dict[str, Any]]) -> str:
        """Soma legível dos tamanhos; desconhecida se algum arquivo não o tiver."""
        try:
            if not files or any(file.get("size") is None for file in files):
                return UNKNOWN
            value = float(sum(file["size"] for file in files))
            for unit in ("B", "KB", "MB"):
                if value < 1024:
                    return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
                value /= 1024
            return f"{value:.1f} GB"
        except Exception:
            logger.exception("failed to add up the file sizes")
            raise

    @staticmethod
    def _date(milliseconds: int | None) -> str:
        """Data dd/mm/aaaa; desconhecida sem carimbo."""
        try:
            return datetime.fromtimestamp(milliseconds / 1000).strftime("%d/%m/%Y") if milliseconds else UNKNOWN
        except Exception:
            logger.exception("failed to format the date")
            raise
