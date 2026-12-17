---
name: repo-health
description: >-
  Mede a saúde do repositório e entrega um relatório HTML em páginas: nota geral e por dimensão (testes,
  arquitetura, segurança, manutenibilidade, dependências, frontend, docs e convenções), achados com evidência e
  recomendação, o que piorou e o que melhorou desde a última execução, checks do projeto, camadas, hotspots,
  cobertura e dependências. Use quando o usuário pedir "roda o repo-health", "como está a saúde do repositório",
  "relatório de saúde", "health check do repo", "o que piorou desde a última vez", "checklist do repositório",
  "alguma coisa quebrou com essas mudanças?", ou quiser revisar o repositório depois de várias atualizações,
  mesmo sem dizer "relatório". Não é para corrigir os problemas encontrados: só medir, explicar e priorizar.
argument-hint: "[rapido] [offline]"
---

# repo-health

Você mede, explica e prioriza; não corrige. O produto é um relatório HTML (`index.html`, um arquivo só, em
páginas, em inglês, português e italiano, com o inglês como padrão) que mostra se o repositório está saudável e **o que mudou desde a última execução**. Ele existe para ser
rodado de tempos em tempos e pegar regressões cedo, então duas coisas importam mais que tudo:

- **Comparabilidade.** A nota vem só das medições do coletor, com pesos e custos fixos em
  `.claude/repo-health/config.json`. Você não muda a nota; você explica.
- **Confiança.** Todo achado tem local, evidência real e uma recomendação que alguém consegue seguir. Um achado
  sem evidência é pior que nenhum.

## Onde fica cada coisa

```
.claude/skills/repo-health/        o plugin (código, template, skills)
├── scripts/health.py               CLI: collect, signals, check, build, shots, accept, status
├── assets/template.html            o visual do relatório (não editar por execução)
└── references/                     contrato dos dados, pontuação, checks
.claude/repo-health/               os dados deste repositório
├── config.json                     pesos, limites, comandos, caminhos dos checks
├── baseline.json                   achados aceitos (versionado)
├── history.json                    uma linha por execução (versionado; é a linha do tempo)
└── runs/<data>-<commit>/           uma pasta por execução (fora do git)
    ├── snapshot.json               o que o coletor mediu
    ├── findings.json               a sua análise
    ├── data.json · index.html      o relatório
    └── shots/                      PNGs para conferir
```

Todos os comandos rodam **da raiz do repositório**: `python .claude/skills/repo-health/scripts/health.py <comando>`.
Só biblioteca padrão; os testes rodam com o comando do config.

## Processo

Crie um todo por etapa. Leia a skill de cada etapa quando chegar nela.

1. **Coletar** — `skills/collect/SKILL.md`. Roda a suíte, a cobertura, os checks do projeto e as consultas de
   dependências (≈ 5 min). Argumentos: `rapido` → `--quick` (sem testes), `offline` → `--offline`.
2. **Analisar** — `skills/analyze/SKILL.md`. A parte que só você faz: investigar no código os sinais novos e
   críticos, reescrever cada achado para quem vai corrigir, acrescentar o que a medição não vê, escrever o
   veredito. Saída: `findings.json`.
3. **Montar e conferir** — `skills/report/SKILL.md`. `check`, `build`, `shots`, olhar cada página.
4. **Entregar** — no fim de `skills/report/SKILL.md`.

Se o usuário só quer a baseline (aceitar ou reabrir achados): `skills/baseline/SKILL.md`.

## Limites

- **Escreva só em `.claude/repo-health/`** (e na pasta temporária). Não corrija código, testes, docs nem
  dependências, mesmo que a correção seja óbvia: ponha no achado. Se o usuário pedir para corrigir no mesmo
  pedido, entregue o relatório primeiro e pergunte por onde começar.
- **Nunca aceite um achado na baseline por conta própria.** Aceitar é decisão do usuário; sugira no relatório.
- **Não mude `config.json`** (pesos, tetos, limites) para melhorar a nota. Mudar pesos quebra a comparação com o
  histórico; se achar que um peso está errado, diga na entrega.
- **Nada que custe dinheiro.** A suíte padrão é offline; nunca rode `-m live`.
- **Não commite.** `history.json` e `baseline.json` mudam a cada execução; o usuário decide quando versionar.
