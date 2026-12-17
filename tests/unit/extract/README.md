# unit/extract

**O que cobre:** `FileContentExtractor` (arquivo → Markdown) e o `runner`, com bytes montados em memória.

| Arquivo | Cobre |
|---|---|
| `test_extract.py` | Contrato do Markdown, extensões, CSV em tabela, formato não suportado, JSON inválido, runner por pasta e por arquivo. |

**Como rodar:** `uv run python -m pytest tests/unit/extract`

**Custo:** nenhum.
