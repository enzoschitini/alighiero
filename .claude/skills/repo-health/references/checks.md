# Checks e medidas

Medidas genéricas ficam em `scripts/collect.py`. Regras deste repositório ficam em `scripts/checks.py`, com
caminhos lidos do bloco `project` de `.claude/repo-health/config.json`. A lista `checks` do config diz quais rodam.

## Medidas (collect.py)

| id | Dimensão | O que mede |
|---|---|---|
| tests | tests | Suíte do config com JUnit e cobertura. Um sinal por arquivo com testes falhando; cobertura abaixo de `coverage_target`. |
| complexity | maintain | Complexidade ciclomática por função (AST). Hotspot = commits nos últimos `days` dias ≥ zona e complexidade ≥ zona; funções acima do limite; arquivos acima de `file_lines_limit`. |
| deps | deps | Dependências diretas do pyproject com versão nova (`uv pip list --outdated`); arquivos vendorizados listados para conferência manual. |
| audit | security | `uvx pip-audit` nas versões travadas do `uv.lock` (sem dev). Um sinal por pacote com alertas. |
| secrets | security | Arquivos versionados com formato de credencial (mascarado no relatório) e `.env` versionado. |
| todo | maintain | Marcadores TODO/FIXME/XXX/HACK, a partir de 10. |

## Checks do projeto (checks.py)

| id | Dimensão | Regra (de onde vem) |
|---|---|---|
| layers | architecture | Imports proibidos entre camadas. Usa as funções e as listas `KNOWN_*` de `tests/architecture/test_layers.py`, para não divergir do teste. Novo = crítico; dívida conhecida = um sinal agregado. |
| harness-names | architecture | O harness não cita agente nem ferramenta (`AGENT_WORDS` do mesmo teste). |
| loose-packages | architecture | Pacotes em `src/` fora das camadas além dos conhecidos. |
| app-registry | architecture | Aplicação em `applications/catalog.py`, `RUNNERS` e `registry.js` (ou prévia em `PREVIEWS`). |
| entry-points | docs | Arquivo com bloco `__main__` que importa `src` sem `sys.path.insert` antes. |
| prompt-parity | docs | Prompts diferentes entre os pares de `prompt_pairs`. Fingerprint = conteúdo dos dois lados: aceitar uma diferença de propósito vale até ela mudar. |
| pricing | docs | Modelos de `AVAILABLE_MODELS` e strings `"provider:modelo"` do código sem preço em `DEFAULT_PRICES`. |
| english-ui | docs | Heurística: print, log, erro e help do argparse com texto em português. |
| stale-docs | docs | READMEs e `src/CLAUDE.md` citando módulos ou caminhos que não existem. |
| i18n | frontend | `python -m src.frontend.web.i18n --missing <lang>` para cada idioma. |
| csp | frontend | Script, handler, `eval` ou `javascript:` inline no chat (CSP `script-src 'self'`). |
| no-cdn | frontend | Script, estilo ou fonte carregados de fora nas pastas de frontend. |
| tracing-check | frontend | `python -m src.frontend.tracing --check`. |
| lock | deps | `uv lock --check`. |

## Criar um check

1. Em `checks.py`, um método `check_<id com _>(self) -> Check`. Leia caminhos de `self.project`, nunca fixos.
2. Para cada problema, um `Signal` com:
   - `key` estável entre execuções (sem número de linha, que muda a cada edição);
   - `dimension` de `config.json`, `severity`, e título, detalhe e recomendação nos três idiomas com
     `L(en, pt, it)` (e `plural` para singular/plural); evidência que é só código fica string simples;
   - `penalty` quando o custo padrão da severidade não serve; `fingerprint` quando aceitar o problema deve deixar
     de valer se o conteúdo mudar.
3. Defina `status` (pass, warn, fail, skip) e `detail` em uma frase, também com `L(...)`; o `name` do Check idem. Um check que não consegue rodar devolve
   `skip` com o motivo; nunca `pass`.
4. Acrescente o id na lista `checks` do config e, se o grupo puder ter muitos sinais, um teto em `penalty_caps`.
5. Rode `health.py collect --quick` e confira a linha do check e os sinais com `health.py signals`.
