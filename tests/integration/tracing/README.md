# integration/tracing

**O que cobre:** o `Tracer` gravando os JSONs de um run real (agente real, modelo falso) e o preenchimento
de custos em runs antigos.

| Arquivo | Cobre |
|---|---|
| `test_tracing.py` | Arquivos de cada run, atribuição a subagentes, runs com erro ou cancelados, segredos escondidos, reconstrução do índice. |
| `test_backfill_costs.py` | `backfill_costs`: o resultado é igual ao de um run gravado já com preço, faz backup, é idempotente, `--dry-run`. |

**Disco:** tudo em `tmp_path`; nunca toca `local_database/tracing/`.

**Lento (`slow`):** `test_cancelled_run_is_recorded` (≈ 7 s).

**Como rodar:** `uv run python -m pytest tests/integration/tracing`

**Custo:** nenhum.
