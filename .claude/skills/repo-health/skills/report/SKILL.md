---
name: report
description: >-
  Etapa 3 do repo-health: confere a análise, calcula a nota, gera o relatório HTML de uma execução (um arquivo só,
  em páginas, com fonte embutida), tira fotos de cada página para conferir o visual e entrega ao usuário. Use dentro
  do fluxo /repo-health, ou quando o usuário pedir para refazer o HTML de uma execução ("regera o relatório").
---

# Montar, conferir e entregar

O relatório é gerado, nunca editado à mão: os dados vêm do snapshot e da análise, o visual vem de
`assets/template.html`. O formato dos dados que o template lê está em `references/contract.md`.

## 1. Conferir a análise

```bash
python .claude/skills/repo-health/scripts/health.py check
```

Corrija todos os `ERRO` no `findings.json` e rode de novo. Os `aviso` não bloqueiam, mas leia: "sinais sem
texto revisado" é esperado para os persistentes; se aparecer um crítico ou novo nessa lista, volte e escreva.

## 2. Montar

```bash
python .claude/skills/repo-health/scripts/health.py build
```

O build calcula a nota (regras em `references/scoring.md`), grava `data.json` e `index.html` na pasta da execução
e acrescenta a execução em `history.json`. Rodar de novo na mesma execução substitui a entrada, não duplica.
Use `--no-record` para um teste que não deve entrar na linha do tempo.

Leia os `aviso` do build: "aceitação vencida" quer dizer que um achado aceito mudou de conteúdo e voltou a contar.
Cite na entrega.

## 3. Olhar

```bash
python .claude/skills/repo-health/scripts/health.py shots
```

Gera um PNG por página em `runs/<execução>/shots/` (Edge ou Chrome headless), em inglês, o idioma padrão. Para
os outros idiomas: `shots --lang pt` e `shots --lang it` (arquivos `<página>.pt.png`, `<página>.it.png`; dá para
limitar com `--pages overview findings`). **Abra e olhe cada um.** O build confere o formato dos dados, não o que
aparece na tela. Procure:

- texto em inglês na tela em português ou italiano (falta a linha no `I18N` do template, ou a análise escreveu
  string simples onde devia ter os três idiomas);

- texto cortado ou sobreposto (títulos longos de achados, nomes de arquivo no gráfico de hotspots);
- gráfico vazio ou achatado (um valor fora da escala espreme os outros);
- página vazia sem a mensagem de vazio;
- números que não batem com a saída do collect (testes, cobertura, contagem de checks).

Se o defeito vem dos dados (um título enorme), corrija o `findings.json` e refaça o build. Se vem do template,
avise o usuário em vez de remendar o HTML gerado.

## 4. Antes de entregar

1. **Confira os 3 primeiros achados de "O que resolver primeiro"** abrindo o local de cada um: a evidência está
   lá? a recomendação faz sentido para quem vai corrigir?
2. **Confira o veredito contra os números**: se ele diz "em queda", a nota caiu mesmo?
3. **Diga o que não foi medido**: checks em `skip`, suíte que não rodou, consultas de rede que falharam.

## 5. Entregar

Em poucas linhas, em português:

- onde está o relatório (o caminho do `index.html`; abre direto no navegador);
- a nota, a variação desde a execução anterior e a dimensão que mais pesou;
- as 2 a 4 coisas mais importantes a fazer, com o id do achado;
- o que piorou desde a última execução, se houver;
- o que não foi medido, e achados que você sugere aceitar na baseline (o usuário decide; ver
  `skills/baseline/SKILL.md`).

Não cole o relatório no chat, não corrija nada e não commite.
