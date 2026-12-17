---
name: analyze
description: >-
  Etapa 2 do repo-health: transforma o snapshot medido em diagnóstico. Investiga no código os sinais novos e
  críticos, reescreve cada achado com causa, evidência e recomendação concretas, acrescenta achados de revisão
  que a medição não vê, e escreve o veredito e o resumo do que mudou, em findings.json. Use dentro do fluxo
  /repo-health, ou quando o usuário pedir para reanalisar uma execução já coletada.
---

# Analisar

O coletor diz **o quê**; você diz **por quê, quanto importa e o que fazer**. Ninguém lê um relatório de 50
achados genéricos: leem o veredito, os 3 a 6 primeiros achados e o que mudou. Gaste o esforço ali.

Entrada: `runs/<execução>/snapshot.json` e a saída de `health.py signals`. Saída: `runs/<execução>/findings.json`.

## 1. Situar

- `health.py signals`: todos os sinais, com status novo / persistente / aceito.
- `.claude/repo-health/history.json`: a execução anterior (commit, nota por dimensão, achados).
- O que mudou no código desde ela: `git log --oneline <commit anterior>..HEAD` e
  `git diff --stat <commit anterior>..HEAD`, mais `git status --short` para o que não foi commitado.
  Na primeira execução, olhe os últimos ~15 commits.

Esse diff é o seu melhor guia: regressões quase sempre estão nos arquivos que mudaram.

## 2. Investigar, por prioridade

1. **Sinais críticos e sinais novos de atenção.** Abra o local de cada um. Descubra a causa real (qual commit,
   qual mudança, qual decisão) e escreva uma recomendação que caberia num ticket: o arquivo, a mudança e como
   conferir que resolveu (o comando de teste).
2. **Sinais persistentes.** Já foram explicados antes; mantenha o texto padrão, a não ser que o contexto tenha
   mudado (o hotspot cresceu, a dívida aumentou).
3. **Grupos grandes** (complexidade, inglês na UI, docs desatualizados): não reescreva item por item. Veja se há
   um padrão (ex.: tudo vem de um módulo) e diga isso no resumo da dimensão.

Não reescreva sinais aceitos: estão na baseline por decisão do usuário.

## 3. Procurar o que a medição não vê

Leia o diff desde a execução anterior com olhos de revisor sênior. Bons achados de revisão:

- uma mudança que contorna uma regra do CLAUDE.md sem que um teste perceba (ex.: prompt mudado só num agente,
  texto visível fora de `tr()`, nova aplicação registrada em só dois dos três lugares);
- código novo sem teste num módulo que já é hotspot;
- tratamento de erro engolido, segredo em log, caminho de arquivo montado com entrada do usuário;
- duplicação nova entre camadas, ou um atalho que vai virar dívida.

Regras dos achados de revisão:

- **Evidência real**: `arquivo:linha` que existe e um trecho copiado do código. O `check` confere se o arquivo
  existe. Nunca invente uma linha.
- **Só o que você confirmou lendo.** Suspeita sem confirmação não é achado; ou confirme, ou deixe de fora.
- Poucos e bons: de 0 a 5 por execução. A revisão não mexe na nota, mas aparece no topo se for crítica.
- Severidade com o mesmo critério da medição (abaixo).

## 4. Severidade e esforço

- **critical**: quebrou uma regra ou um teste, ou expõe um risco agora. Corrigir antes do próximo release.
- **warning**: ainda não quebrou, mas tende a dar problema. Planejar.
- **improvement**: vale fazer na próxima vez que mexer na área.
- **Esforço**: S até 1 hora · M até 1 dia · L mais que isso.

A severidade dos sinais medidos é fixa (é ela que dá a nota). Se você discorda dela, diga no `detail` e na
entrega; não tente contornar.

## 5. Escrever o findings.json

O relatório tem três idiomas (inglês é o padrão; português e italiano no seletor). Todo texto que o leitor lê
vai como objeto `{"en": ..., "pt": ..., "it": ...}`, os três escritos por você, com o mesmo conteúdo:

```json
{
  "verdict": { "en": "Two sentences: ...", "pt": "Duas frases: o estado geral e a coisa mais importante a fazer agora.", "it": "Due frasi: ..." },
  "signals": {
    "<chave do sinal>": {
      "title": { "en": "...", "pt": "o problema em uma frase, específico", "it": "..." },
      "detail": { "en": "...", "pt": "o que está acontecendo, a causa e por que importa", "it": "..." },
      "evidence": "opcional: trecho de código ou saída que prova (string simples vale para os três)",
      "recommendation": { "en": "...", "pt": "o que fazer, onde, e como conferir", "it": "..." },
      "effort": "S"
    }
  },
  "review": [
    {
      "key": "review:nome-curto-estavel",
      "severity": "warning", "dimension": "architecture", "effort": "M",
      "title": { "en": "...", "pt": "...", "it": "..." }, "location": "src/caminho/arquivo.py:42",
      "detail": { "en": "...", "pt": "...", "it": "..." }, "evidence": "trecho real",
      "recommendation": { "en": "...", "pt": "...", "it": "..." }
    }
  ],
  "priorities": ["chave 1", "chave 2", "até 6 chaves, na ordem de ataque"],
  "dimension_summaries": { "tests": { "en": "...", "pt": "uma frase por dimensão, se tiver algo a dizer", "it": "..." } },
  "changes": {
    "regressions": [{ "title": { "en": "...", "pt": "...", "it": "..." }, "detail": { "en": "...", "pt": "...", "it": "..." }, "key": "chave do achado relacionado" }],
    "improvements": [{ "title": { "en": "...", "pt": "...", "it": "..." }, "detail": { "en": "...", "pt": "...", "it": "..." } }]
  }
}
```

- `verdict`, `title`, `detail`, `recommendation`, `dimension_summaries` e os textos de `changes` precisam dos três
  idiomas; o `check` recusa string simples ou idioma faltando. `evidence` e `location` podem ser string simples
  (código, caminho, saída de ferramenta); se a evidência tiver frase sua, use o objeto com os três.

- Em `signals`, só os campos `title`, `detail`, `evidence`, `recommendation`, `location` e `effort`, e só das
  chaves que existem no snapshot. Campo omitido fica com o texto padrão.
- `priorities` é a lista "O que resolver primeiro" da visão geral: as chaves (de sinais ou de revisão) na
  ordem em que você atacaria. É a decisão mais lida do relatório: pese risco real, esforço e o que destrava o
  resto, não só a severidade. Sem ela, o build usa críticos e novos pelo peso.
- `changes` é opcional. Sem ele, o build lista sozinho os achados novos, as quedas de dimensão e os resolvidos.
  Escreva-o quando puder contar melhor: ligar a regressão ao commit que a causou.
- A chave de um achado de revisão deve ser estável: se o mesmo problema aparecer na próxima execução, use a
  mesma chave, para ele contar como persistente e não como novo.

## Como escrever

Frases curtas, para o desenvolvedor que vai abrir o arquivo amanhã. Escreva primeiro em português do Brasil e
depois passe para inglês e italiano com o mesmo conteúdo, sem acrescentar nem cortar. Código, caminhos, comandos,
nomes de função e de pacote ficam iguais nos três. Termos de engenharia de uso comum (commit, baseline, hotspot,
check, lock) não se traduzem; em italiano "achado" é "rilevazione".

- Diga o fato, não a impressão: "chat_service.py cresceu 120 linhas e a função `stream` foi de complexidade 18
  para 27", não "o arquivo está ficando complexo".
- Nomes de arquivo, função e comando em forma de código, exatamente como no repositório.
- A recomendação começa por um verbo e termina com como conferir ("…e rodar `uv run python -m pytest tests/unit/frontend`").
- Sem adjetivos de urgência ("grave", "urgente"): a severidade já diz isso.

Quando terminar, siga para `skills/report/SKILL.md` (ele começa pelo `check` deste arquivo).
