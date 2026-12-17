# unit: testes unitários

**O que cobre:** uma peça de cada vez (função, classe, parser, regra de preço), isolada do resto.

**Regra da pasta:** nada de agente real (`create_deep_agent`), rede ou servidor. Disco só em `tmp_path`.
Se o teste precisar montar o agente ou subir um servidor, ele pertence a `integration/`.

**Como rodar:** `uv run python -m pytest tests/unit` (≈ 20 s). É a suíte para rodar a cada alteração.

| Pasta | Espelha |
|---|---|
| [harness/](harness/) | `src/harness/` |
| [agents/](agents/) | `src/agents/` |
| [frontend/](frontend/) | `src/frontend/` |
| [extract/](extract/) | `src/extract/` |

**Custo:** nenhum.
