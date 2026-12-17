# integration/streaming

**O que cobre:** o streaming de ponta a ponta com o agente real e um modelo falso que emite tokens.

| Arquivo | Cobre |
|---|---|
| `test_streaming_e2e.py` | `AgentStreamer`: eventos de tools, skills, arquivos e subagentes; tokens de resumo não vazam; erro nunca explode no iterador; cancelamento. |
| `test_chat_service_stream.py` | `ChatService` com um streamer de mentira: repasse dos eventos, erro vira evento, um turno por vez. |

**Dublês:** `StreamingScriptedChat` (`support/fakes_stream.py`).

**Atenção:** `integration/tracing/` importa ajudantes (`build`, `run`, `DelegatingStream`...) de
`test_streaming_e2e.py`. Ao mudá-los, rode também `uv run python -m pytest tests/integration/tracing`.

**Lento (`slow`):** `test_cancel_emits_cancelled_and_closes` (≈ 6 s).

**Como rodar:** `uv run python -m pytest tests/integration/streaming`

**Custo:** nenhum.
