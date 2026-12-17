# integration/tools

**O que cobre:** as tools ligadas ao vector store real, com índice e embeddings falsos, e o caminho dos
documentos consultados até a página.

| Arquivo | Cobre |
|---|---|
| `test_vector_db_tool.py` | `similarity_search`: escolha de `k`, bases selecionadas no turno, falhas de busca e de conexão. |
| `test_read_document.py` | `read_document`: arquivo inteiro ou em partes, bases selecionadas, remoção da sobreposição entre chunks. |
| `test_document_sources.py` | Arquivos consultados: ranking por score, coleta por turno e persistência com a resposta. |

**O que NÃO cobre:** o Pinecone de verdade (nenhum teste conecta a ele).

**Como rodar:** `uv run python -m pytest tests/integration/tools`

**Custo:** nenhum.
