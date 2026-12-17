# repo-health

Plugin do Claude Code que mede a saúde do repositório e gera um relatório HTML em páginas: nota geral e por
dimensão, achados com evidência e recomendação, o que mudou desde a última execução, checks do projeto, camadas,
hotspots, cobertura e dependências.

## Como usar

No Claude Code, na raiz do repositório:

```
/repo-health              fluxo completo: coleta (≈ 5 min), análise, relatório
/repo-health rapido       sem rodar a suíte de testes
/repo-health:baseline     aceitar ou reabrir achados
```

O relatório fica em `.claude/repo-health/runs/<data>-<commit>/index.html`, um arquivo só, que abre direto no
navegador. Rode depois de cada leva de mudanças: a página "O que mudou" compara com a execução anterior.

Sem o Claude, só a parte mecânica (nota e textos padrão, sem a análise):

```bash
python .claude/skills/repo-health/scripts/health.py collect
python .claude/skills/repo-health/scripts/health.py build
```

## Como funciona

1. **Coleta** (`scripts/collect.py`, `scripts/checks.py`): determinística. Roda a suíte com cobertura, mede
   complexidade e frequência de mudança, consulta dependências e alertas, e aplica as regras do CLAUDE.md. Cada
   problema vira um sinal com chave estável e custo em pontos.
2. **Análise** (Claude, `skills/analyze`): investiga no código os sinais novos e críticos, reescreve os achados
   para quem vai corrigir, acrescenta o que a medição não vê e escreve o veredito.
3. **Relatório** (`scripts/report.py`): a nota vem só da medição (`references/scoring.md`), para execuções
   diferentes serem comparáveis. `assets/template.html` recebe os dados e vira o `index.html`.

## Arquivos

| Onde | O quê | Git |
|---|---|---|
| `.claude/skills/repo-health/` | o plugin | sim |
| `.claude/repo-health/config.json` | pesos, limites, caminhos dos checks deste repositório | sim |
| `.claude/repo-health/baseline.json` | achados aceitos, com motivo | sim |
| `.claude/repo-health/history.json` | uma linha por execução: a linha do tempo da nota | sim |
| `.claude/repo-health/runs/` | snapshot, análise e relatório de cada execução | não |

O relatório abre em inglês; o seletor no menu troca para português ou italiano (a escolha fica salva no
navegador, e `?lang=pt` ou `?lang=it` na URL abre direto no idioma). Os textos dos achados vêm da coleta e da
análise já nos três idiomas (`references/contract.md`).

Para levar o plugin para outro repositório: copie a pasta do plugin, copie `assets/config.example.json` para
`.claude/repo-health/config.json` e ajuste o bloco `project` e a lista `checks` (ver `references/checks.md`).

Requisitos: Python 3.11+, git, `uv` (testes, dependências, `pip-audit` via `uvx`), Edge ou Chrome só para
`health.py shots`.
