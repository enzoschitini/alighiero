# unit/agents

**O que cobre:** as tools de `src/agents/shared/tools/`, chamadas diretamente, sem montar o agente.

| Arquivo | Cobre |
|---|---|
| `tools/test_tavily_tools.py` | `internet_search` e `read_page`: filtros enviados, datas, fontes publicadas no side channel, falhas devolvidas ao modelo. |
| `tools/test_knowledge_stats.py` | `knowledge_base_stats`: contagem de arquivos, formatos e chunks só das bases selecionadas. |

**Dublês:** cliente Tavily falso e inventário em memória. Sem disco e sem rede.

**O que NÃO cobre:** a tool dentro do agente (ver `integration/agents/`) e o vector store real (ver `integration/tools/`).

**Como rodar:** `uv run python -m pytest tests/unit/agents`

**Custo:** nenhum.
