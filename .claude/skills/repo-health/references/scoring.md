# Como a nota é calculada

A nota existe para comparar execuções. Por isso ela é mecânica: vem só dos sinais medidos pelo coletor, com
custos e pesos fixos. A análise do Claude muda textos e acrescenta achados de revisão, nunca a nota.

## Dimensão

```
nota da dimensão = max(0, 100 − soma dos custos dos sinais em aberto da dimensão)
```

- **Custo de um sinal**: o `penalty` que o check definiu; sem ele, pela severidade: crítico 15, atenção 6,
  melhoria 2 (`PENALTY` em `scripts/common.py`).
- **Teto por grupo**: o grupo é o prefixo da chave antes do primeiro `:` (`complex:src/x.py` → `complex`). A soma
  dos custos de um grupo para no teto de `penalty_caps` do config. Assim, 28 arquivos com uma função complexa
  cada um não zeram a manutenibilidade sozinhos.
- **Não contam**: sinais aceitos na baseline e achados de revisão.

## Geral

```
nota geral = média das notas das dimensões, ponderada pelos pesos de config.json
```

O limite de atenção (`threshold`) só muda a cor e a frase; não entra na conta.

## Status de um achado

- **Aceito**: a chave está na baseline e, se a aceitação guardou um fingerprint, ele é igual ao atual.
- **Persistente**: a chave estava nos achados da execução anterior (`history.json`).
- **Novo**: nenhum dos dois. Na primeira execução, tudo é novo.

## Mudar pesos, custos ou tetos

Mudar qualquer um deles muda a nota de todas as execuções futuras, mas não das antigas no histórico: a linha do
tempo dá um salto que não é do código. Se precisar mudar, faça numa execução isolada e diga no veredito
("a partir desta execução, a cobertura pesa mais"). Nunca mude para melhorar uma nota.
