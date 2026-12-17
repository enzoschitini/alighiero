# smoke/tracing

**O que cobre:** o front-end do dashboard de tracing (`src/frontend/tracing/src/`), executado no QuickJS com
um DOM falso.

Dois blocos em `test_tracing_app_smoke.py`:
- **o próprio harness do smoke**: DOM, eventos, timers virtuais, `fetch`, captura de erros e mapa de stacks;
- **o smoke de verdade** (`test_smoke_todas_as_rotas_passam`): gera dados sintéticos com o `dev_seed` e exige
  que todas as rotas abram sem erro.

**Requisito:** pacote `quickjs_rs` (sem ele, o arquivo é pulado).

**Lento (`slow`):** `test_smoke_todas_as_rotas_passam` (≈ 2 min). É o teste mais lento da suíte.

**Atalho fora do pytest:** `uv run python -m src.frontend.tracing --smoke`

**Como rodar:** `uv run python -m pytest tests/smoke/tracing` · sem o lento: `uv run python -m pytest tests/smoke/tracing -m "not slow"`

**Custo:** nenhum.
