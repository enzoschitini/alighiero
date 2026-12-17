# live: testes com o modelo de verdade

**Atenção: estes testes custam dinheiro.** Eles chamam as APIs configuradas no `.env` (OpenAI, Anthropic,
Tavily...).

**O que cobre:** o que só o mundo real mostra: chave inválida ou expirada, modelo renomeado pelo provedor,
parâmetro que o provedor passou a recusar.

**Quando rodar:** antes de uma entrega, depois de trocar modelo ou provedor, ou quando algo funciona nos testes
offline e falha no uso real. Não a cada alteração.

| Arquivo | Cobre |
|---|---|
| `test_agents_answer.py` | Cada agente do catálogo responde a uma pergunta curta sem erro. |

**Como funciona:**
- todo teste daqui declara `pytestmark = pytest.mark.live`;
- o `tests/conftest.py` **pula** os testes `live`, a não ser que a expressão `-m` cite `live`;
- a fixture `live_streamer` (em `conftest.py` desta pasta) sobe o agente e **pula** o teste se ele não
  subir (falta de chave).

**Como rodar:**
```bash
uv run python -m pytest -m live                 # todos os live
uv run python -m pytest -m live -k laura-deep   # só um agente
```

**Para escrever um teste novo aqui:** mantenha a pergunta curta e peça uma resposta curta. Teste o contrato
("respondeu sem erro", "citou uma fonte"), não o texto exato, que muda a cada execução.
