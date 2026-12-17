# integration/agents

**O que cobre:** os agentes do catálogo montados de verdade, com o modelo trocado por `ScriptedChat`.

| Arquivo | Cobre |
|---|---|
| `test_agents.py` | Contrato do `AgentSpec`, isolamento entre agentes, permissões de arquivo (inclusive aliases do Windows), runtime sem credenciais, catálogo. |
| `test_two_agents.py` | Laura Quick (busca direta) e Laura Deep (pesquisa em equipe): o que cada uma oferece. |
| `test_research.py` | Time de pesquisa profunda: delegação em dois níveis, modelo próprio do subagente com fallback, citações. |
| `test_post_skill.py` | Skill de posts: chega ao agente, é legível e o resto do prompt não a contradiz. |
| `test_skill_selection.py` | Skills desligadas no chat saem do prompt e não podem ser lidas. |
| `test_turn_modes.py` | Modos do turno (ex.: pesquisa profunda): declarados pelo agente, ligados pela interface. |
| `test_vector_db_agent.py` | O agente enxerga a base vetorial e sabe quando usá-la. |

**Dublês:** `ScriptedChat`, `FakeTavily`, `FakeVectorDb`, `laura_spec()`, `deep_spec()` (em `support/fakes.py`).

**O que NÃO cobre:** se o modelo real segue as instruções (ver `live/`).

**Como rodar:** `uv run python -m pytest tests/integration/agents` · só a Laura: `uv run python -m pytest tests/integration/agents -k laura`

**Custo:** nenhum.
