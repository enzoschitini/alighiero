# Contrato dos dados

Três arquivos por execução, em `.claude/repo-health/runs/<data>-<commit>/`:

| Arquivo | Quem escreve | Formato |
|---|---|---|
| `snapshot.json` | `health.py collect` | medidas brutas, checks e sinais (abaixo) |
| `findings.json` | a análise (Claude) | ver `skills/analyze/SKILL.md` |
| `data.json` | `health.py build` | o que o template lê (abaixo) |

`index.html` é `assets/template.html` com `data.json` dentro de `<script id="report-data" type="application/json">`
e a fonte Inter embutida. O template tem dados de exemplo nesse bloco, para ser aberto sozinho como prévia.

## snapshot.json → signals[]

```
key, dimension, severity, title, location, detail, evidence, recommendation, effort, penalty, fingerprint, source
```

## data.json

```
schema_version, simulated (false), meta{repo, branch, commit, commit_subject, generated_at, dirty_files, duration_s,
  previous{commit, generated_at, commits_between} | null, tools[{name, version}], run_id, analysis}
score{overall, previous | null, threshold, verdict}
dimensions[{id, name, weight, score, previous | null, summary, costs[{group, points}]}]
history[{date, commit, score}]                     a última é a execução atual
changes{resolved_count, first_run, regressions[{title, detail, finding | null}], improvements[...]}
tests{ran, passed, failed, skipped, duration_s, previous | null, failing[{name, reason, known}],
  slowest[{file, s}], coverage{total, packages[{package, covered, statements, percent}]} | null}
architecture{layers[{id, name, modules, loc, violations, debt}], outside[{name, loc, known}], known_debt, rule_source}
size[{module, py, js}]
hotspots[{file, churn, complexity, loc}], hotspot_zone{churn, complexity}, hotspot_days
dependencies[{name, current, latest, kind: major|minor|patch|unknown, advisory | null, note}]
checks[{id, name, status: pass|warn|fail|skip, detail, source}]
findings[{id, key, severity, dimension, status: new|persisting|accepted, effort, title, location, detail, evidence,
  recommendation, origin: medição|revisão, penalty}]
priorities[id]                                    "O que resolver primeiro", até 6
method{penalties, caps, coverage_target, accepted}
```

`validate_report` em `scripts/report.py` confere as chaves e os valores fixos antes de escrever o HTML.

## Mudar o visual

O template é um arquivo só: CSS (tokens copiados do dashboard de tracing e da landing page), as 10 páginas em
`<section class="page">` e o renderizador no fim. Ao mudar:

- um campo novo nos dados entra primeiro em `report.py` (`build`) e neste arquivo, depois no renderizador;
- o renderizador deve tolerar o campo ausente (`|| []`, `?? "—"`), porque o histórico tem execuções antigas e o
  bloco de exemplo do template não é regerado;
- confira com `node --check` no JavaScript extraído e com `health.py shots` numa execução real.
