# unit/frontend

**O que cobre:** a lógica das interfaces que pode ser testada sem subir servidor nem agente.

| Arquivo | Cobre |
|---|---|
| `cli/test_cli_live.py` | `LiveTurn`: como a CLI desenha um turno a partir de uma sequência fabricada de `StreamEvent`s. |
| `launcher/test_launcher.py` | `uv run alighiero`: escolha dos alvos, menu, processos e logs (com processos de mentira). |
| `web/test_web_i18n.py` | Traduções do web chat: toda chave tem tradução, sem sobras e com os mesmos marcadores. |

**O que NÃO cobre:** as rotas HTTP (ver `integration/http/`) e o front do tracing (ver `smoke/tracing/`).

**Como rodar:** `uv run python -m pytest tests/unit/frontend`

**Custo:** nenhum.
