# integration/http

**O que cobre:** os servidores HTTP do projeto (stdlib, só localhost) respondendo a requisições reais, numa
porta livre escolhida pelo sistema.

| Pasta / arquivo | Cobre |
|---|---|
| `web/test_agents_api.py` | Catálogo de agentes na API do chat e troca de agente. |
| `web/test_applications_api.py` | Lista e execução de aplicações, erros com status e mensagem, mesma origem. |
| `web/test_web_logging.py` | Logs da interface web: auditoria das ações do agente e das requisições. |
| `tracing/test_tracing_app_api.py` | API do dashboard de tracing: filtros, paginação, estatísticas, configs e diff, segurança (path traversal, 500 sem traceback). Dados gerados pelo `dev_seed`. |
| `website/test_website_server.py` | O servidor do site só entrega os arquivos do site (nunca o `.env`). |

**O que NÃO cobre:** o JavaScript das páginas (ver `smoke/` e `unit/frontend/web/`).

**Como rodar:** `uv run python -m pytest tests/integration/http` · só o chat: `uv run python -m pytest tests/integration/http/web`

**Custo:** nenhum. Sem rede externa.
