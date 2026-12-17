# unit/harness

**O que cobre:** as peças do harness, que não dependem de nenhum agente específico.

| Pasta / arquivo | Cobre |
|---|---|
| `model/test_pricing.py` | Custo por chamada: preço por milhão, cache (leitura, escrita, TTL de 1 h), faixas de contexto longo, snapshots datados, modelo desconhecido. |
| `model/test_provider_rules.py` | Limite de saída (`max_tokens`) enviado a cada provedor. |
| `model/test_gateway_tracked_run.py` | `LLMGateway.tracked_run` / `run_agent` e o `MetricsCallbackHandler`. |
| `streaming/test_streaming_events.py` | `StreamEvent`: ida e volta em JSON, visibilidade, SSE. |
| `streaming/test_streaming_bus.py` | Barramento: `seq` único com emissões concorrentes, sink com defeito não derruba. |
| `streaming/test_streaming_response.py` | Parser da resposta: agrupamento por palavra ou token, raciocínio, blocos do Anthropic. |
| `streaming/test_streaming_actions.py` | `ActionTracker`: tools, subagentes, skills, chamadas ao modelo, payloads customizados. |
| `prompts/test_prompts.py` | Data de hoje no system prompt, em português, qualquer que seja o locale. |
| `memory/test_session_search.py` | Busca de conversas pelo nome e pelo texto das mensagens. |
| `subagents/test_limits.py` | Cortes de custo e tempo: rodada única, última chamada sem tools. |
| `test_paths.py` | Os caminhos do projeto saem de um só lugar e os dados ficam em `local_database/`. |

**Dublês:** poucos; a maioria monta os objetos à mão ou com `ScriptedChat`.

**Como rodar:** `uv run python -m pytest tests/unit/harness` · uma pasta: `uv run python -m pytest tests/unit/harness/streaming`

**Custo:** nenhum.
