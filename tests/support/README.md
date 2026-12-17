# support: dublês e utilitários dos testes

**Não são testes.** O pytest não coleta nada daqui (nenhum arquivo começa com `test_`).

| Arquivo | O que oferece |
|---|---|
| `fakes.py` | `ScriptedChat` (modelo de chat que segue um roteiro de respostas e registra cada chamada), `FakeTavily`, `FakeVectorDb`, `PlainResearcher`, specs prontas (`laura_spec()`, `deep_spec()`, `laura_prompts()`) e atalhos para montar rodadas (`tool_call`, `tool_round`, `search`, `read_skill`). |
| `fakes_stream.py` | `StreamingScriptedChat`: o mesmo roteiro, mas emitindo a resposta token a token, para testar o streaming. |
| `storage_worker.py` | Função executada num **processo filho** pelo teste de concorrência do storage. Fica num módulo próprio porque o `multiprocessing` precisa importá-la pelo nome. |
| `paths.py` | `REPO_ROOT`, a raiz do repositório. |

## Regras

- Um dublê usado por mais de um arquivo de teste mora aqui.
- `src/frontend/tracing/dev_seed.py` importa `fakes.py` e `fakes_stream.py` para gerar dados sintéticos.
  Ao mudar esses dois arquivos, rode também `uv run python -m pytest tests/integration/http/tracing tests/smoke`.
