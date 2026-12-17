# integration: testes de integração

**O que cobre:** peças reais funcionando juntas. O agente é montado de verdade (`create_deep_agent` com os
middlewares), o storage escreve em disco (temporário) e os servidores sobem em localhost. Só o que é caro ou
externo é falso: o modelo (`ScriptedChat`), a busca (`FakeTavily`) e os embeddings.

**Por que existe:** os unitários garantem as peças; estes garantem o encaixe. Por exemplo, uma tool que
funciona sozinha mas não chega ao prompt do agente.

**Como rodar:** `uv run python -m pytest tests/integration` (≈ 1 min) · sem os lentos: `uv run python -m pytest tests/integration -m "not slow"`

| Pasta | Cobre |
|---|---|
| [agents/](agents/) | Montagem dos agentes, prompts, skills, permissões, time de pesquisa |
| [tools/](tools/) | Tools que usam o vector store real (com embeddings falsos) |
| [streaming/](streaming/) | `AgentStreamer` e `ChatService` com o agente real |
| [tracing/](tracing/) | `Tracer` gravando os JSONs e o backfill de custos |
| [storage/](storage/) | Armazenamento local em disco e quem o usa |
| [http/](http/) | Servidores (web chat, tracing, site) respondendo a requisições |

**Custo:** nenhum.
