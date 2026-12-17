# smoke: liga e não explode

**O que cobre:** a interface inteira abrindo sem erro, sem verificar cada detalhe. Pega o tipo de defeito que
derruba uma tela inteira: erro de JavaScript, rota quebrada, view que some.

| Pasta | Cobre |
|---|---|
| [tracing/](tracing/) | O front do dashboard de tracing, rodado no QuickJS com um DOM falso (sem navegador). |

**Como rodar:** `uv run python -m pytest tests/smoke` (≈ 2 min)

**Custo:** nenhum.
