---
name: collect
description: >-
  Etapa 1 do repo-health: mede o repositório (suíte de testes com cobertura, checks do projeto, camadas,
  complexidade, frequência de mudança, dependências desatualizadas, alertas de segurança, segredos) e grava o
  snapshot de uma execução nova. Use dentro do fluxo /repo-health ou quando o usuário pedir só a coleta
  ("mede o repo", "roda os checks do repo-health").
argument-hint: "[--quick] [--offline]"
---

# Coletar

O coletor é determinístico: mede e grava; não interpreta. Rode da raiz do repositório:

```bash
python .claude/skills/repo-health/scripts/health.py collect            # completo (≈ 5 min)
python .claude/skills/repo-health/scripts/health.py collect --quick    # sem a suíte de testes (≈ 1 min)
python .claude/skills/repo-health/scripts/health.py collect --offline  # sem rede: sem versões novas nem alertas
```

A execução completa passa de 2 minutos: rode em segundo plano e espere a notificação, em vez de esperar com
`sleep`. Use `--quick` só quando o usuário pedir algo rápido ou já rodou a suíte agora; diga no relatório
que os testes não rodaram. Use `--offline` quando não houver rede.

## O que sai

A saída lista cada check com status e uma frase, e termina com a pasta da execução
(`.claude/repo-health/runs/<data>-<commit>/snapshot.json`). Confira:

- **`skip`** quer dizer que a medida não rodou, não que passou. Leia o motivo. Se for ambiente (sem `uv`,
  sem rede, venv quebrado), diga na entrega o que ficou sem medir. Se for um check quebrado
  (`o check quebrou: ...`), é defeito do plugin: avise o usuário com a mensagem.
- **`tests: a suíte não chegou a rodar`** vira um achado crítico. Rode o comando do config à mão para ver o
  erro antes de analisar: a causa vai no achado.
- **Arquivos não commitados** entram na medição (o coletor lê a árvore de trabalho). O relatório mostra quantos.

Depois, liste os sinais para a análise:

```bash
python .claude/skills/repo-health/scripts/health.py signals
```

Cada linha traz severidade, dimensão, custo, status (novo / persistente / aceito) e a chave. É a lista de
trabalho da etapa 2 (`skills/analyze/SKILL.md`).

## O que é medido

O catálogo de checks, o que cada um procura e como criar um novo está em
`.claude/skills/repo-health/references/checks.md`. Os caminhos e comandos vêm do bloco `project` de
`.claude/repo-health/config.json`.
