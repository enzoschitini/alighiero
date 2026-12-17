---
name: baseline
description: >-
  Gerencia a baseline do repo-health: aceitar um achado conhecido (dívida assumida, diferença de propósito) para
  ele parar de contar na nota, ou reabrir um aceito. Use quando o usuário disser "aceita esse achado", "isso é de
  propósito", "tira da nota", "reabre o F-012", "o que está na baseline?".
argument-hint: "[aceitar|reabrir|listar] [chave ou F-id]"
---

# Baseline

A baseline (`.claude/repo-health/baseline.json`, versionada) lista os achados que o time decidiu aceitar. Um
achado aceito continua no relatório, com o status "Aceito", mas não tira pontos e não aparece em "O que resolver
primeiro". Aceitar é decisão do usuário; você só executa e registra o motivo.

```bash
python .claude/skills/repo-health/scripts/health.py status                          # execuções e baseline
python .claude/skills/repo-health/scripts/health.py accept <chave> --reason "..."   # aceitar
python .claude/skills/repo-health/scripts/health.py unaccept <chave>                # reabrir
```

## Aceitar

1. **Ache a chave.** O usuário costuma citar o id (`F-012`), que muda entre execuções. Leia a chave em
   `runs/<última>/data.json` (`findings[].key`) ou na busca da página de achados.
2. **Peça o motivo** se ele não disse. O motivo é o que alguém lê daqui a seis meses: "fluxo do laura-deep é
   diferente de propósito", não "ok".
3. Rode o `accept`. Se o sinal tem fingerprint, a aceitação vale **enquanto o conteúdo não mudar**: se a
   diferença entre os prompts mudar, ou outro teste do mesmo arquivo falhar, o achado volta a contar. Diga isso
   ao usuário.
4. Refaça o build da última execução para a nota refletir:
   `python .claude/skills/repo-health/scripts/health.py build`.

Não aceite para "limpar" o relatório. Se o usuário pedir para aceitar algo crítico (teste falhando, alerta de
segurança, segredo), confirme uma vez dizendo o que ele está aceitando.

## Reabrir e revisar

`unaccept` tira o achado da baseline; ele volta a contar no próximo build. De tempos em tempos, vale listar a
baseline com `status` e perguntar se os motivos ainda valem: dívida aceita há meses costuma ter sido esquecida.
