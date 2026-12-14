Você montou um agente, ele funciona, e aí chega a fatura. Uma pergunta de um usuário virou dez, vinte ou cinquenta chamadas ao modelo, e você não sabe dizer qual parte disso saiu cara. Este artigo mostra para onde vai o dinheiro, faz as contas de um exemplo com preços reais e lista o que dá para mudar, na ordem que costuma fazer sentido.

Todos os preços abaixo vêm das páginas oficiais da Anthropic, lidas em 14 de dezembro de 2026. Eles mudam com frequência, então trate-os como dados para refazer a conta, não como constantes.

## Pelo que você realmente paga

Um **token** é um pedaço de texto que o modelo processa, muitas vezes um fragmento de palavra. Os provedores cobram por milhão de tokens, com um preço para a **entrada** (tudo o que você envia) e outro, mais alto, para a **saída** (tudo o que o modelo escreve).

Um **agente** é um modelo que trabalha em ciclo: lê a conversa, pede para executar uma ferramenta (uma busca, a leitura de um arquivo, uma consulta ao banco), seu código a executa, o resultado entra na conversa e o modelo é chamado de novo. Isso se repete até a tarefa terminar.

A entrada é mais do que a pergunta do usuário. Em cada chamada ela inclui:

- o system prompt (suas instruções permanentes);
- as definições de todas as ferramentas: nomes, descrições e esquemas de parâmetros;
- todas as mensagens, pedidos e resultados de ferramentas anteriores.

As ferramentas também têm um custo fixo. A Anthropic acrescenta um system prompt que habilita o uso de ferramentas, de 286 tokens no Claude Sonnet 5.5, no Opus 5.5 e no Haiku 5.5, antes mesmo de contar as suas definições. Algumas ferramentas executadas no servidor têm ainda uma tarifa própria: a busca na web custa US$ 10 por 1.000 buscas, mais os tokens dos resultados.

A contagem de tokens depende também do modelo. Segundo a Anthropic, o Claude 4.7 e os posteriores usam um tokenizer que gera cerca de 30% mais tokens para o mesmo texto que os anteriores, embora o número exato varie com o conteúdo. Comparar o preço por token de duas gerações de modelos, portanto, não é comparar o preço por tarefa.

## Por que o ciclo multiplica o custo de entrada

O modelo não guarda memória entre chamadas. Seu código reenvia o histórico toda vez. Se cada passo acrescenta mais ou menos a mesma quantidade de texto, o prompt cresce passo a passo, e o total pago cresce aproximadamente com o quadrado do número de passos.

Considere um agente com estas premissas, que são ilustrativas e não medidas:

- 8.000 tokens no início (system prompt, ferramentas e tarefa);
- a cada passo, o modelo escreve 300 tokens e a ferramenta devolve 2.000;
- 10 chamadas ao modelo, a última escrevendo uma resposta de 1.000 tokens.

A primeira chamada envia 8.000 tokens. A segunda, 10.300. A décima, 28.700. Somadas, as dez chamadas enviam **183.500 tokens de entrada** e produzem 3.700 tokens de saída. O contexto final tem 28.700 tokens, mas você pagou para enviar mais de seis vezes isso.

Dobre o número de chamadas para 20 e a entrada vai a 597.000 tokens, 3,25 vezes mais.

Isso bate com o que os pesquisadores observam. Um estudo sobre agentes de programação (arXiv 2604.22750, versão de dezembro de 2026) concluiu que os tokens de entrada respondem pela maior parte do consumo, que na mesma tarefa a execução mais cara costuma usar o dobro de tokens da mais barata e que gastar mais tokens não garante mais acerto. A Anthropic relatou que, nos seus dados, agentes usavam tipicamente cerca de 4 vezes mais tokens que um chat, e sistemas multiagente (um modelo coordenando vários outros), cerca de 15 vezes mais.

## O exemplo com as contas

Preços do Claude Sonnet 5.5, por milhão de tokens, em 14 de dezembro de 2026:

| Item | Preço (US$) |
| --- | --- |
| Entrada | 2,00 |
| Escrita no cache, 5 minutos | 2,50 |
| Leitura do cache | 0,10 |
| Saída | 10,00 |

Sem nenhuma otimização:

- entrada: 183.500 × US$ 2 / 1.000.000 = US$ 0,367;
- saída: 3.700 × US$ 10 / 1.000.000 = US$ 0,037;
- **total: US$ 0,404 por tarefa**.

Com 1.000 tarefas por dia, são US$ 404 por dia. A entrada é 91% da conta.

## Prompt caching

O **prompt caching** permite ao provedor reaproveitar o processamento do começo de um prompt que ele já viu. Você paga um pouco mais para guardar e muito menos para ler de volta.

Na API do Claude, uma escrita no cache de 5 minutos custa 1,25 vez o preço de entrada, e uma de 1 hora, 2 vezes. A leitura custa 0,1 vez na maioria dos modelos, mas 0,05 vez no Sonnet 5.5 e no Opus 5.5. A forma mais simples de ligar é um campo no topo da requisição:

```python
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    cache_control={"type": "ephemeral"},  # cache automático
    system=SYSTEM_PROMPT,
    tools=TOOLS,
    messages=messages,
)
```

No exemplo, a primeira chamada grava 8.000 tokens no cache. Cada uma das nove seguintes lê o que a anterior guardou e grava só os 2.300 tokens novos. No total: 28.700 tokens gravados e 154.800 lidos.

- escritas: 28.700 × US$ 2,50 / 1.000.000 = US$ 0,07175;
- leituras: 154.800 × US$ 0,10 / 1.000.000 = US$ 0,01548;
- saída: US$ 0,037;
- **total: US$ 0,124 por tarefa, 69% a menos**.

A saída passa a ser 30% da conta, contra 9% antes. No estudo citado, a saída era apenas 1% a 5% dos tokens, mas, no framework de agente OpenHands, 26% dos dólares, e as mesmas execuções do Sonnet 5 teriam custado 5,5 vezes mais sem os descontos de cache.

### Como quebrar o cache sem perceber

O cache compara um **prefixo** exato: a requisição desde o início, na ordem ferramentas, system prompt, mensagens. Mude algo no começo e tudo o que vem depois é recalculado.

Imagine que você coloque a hora atual no topo do system prompt. Cada chamada passa a gravar o prompt inteiro de novo e nunca o lê:

- 183.500 × US$ 2,50 / 1.000.000 + US$ 0,037 = **US$ 0,496 por tarefa**.

São 23% *a mais* do que não usar cache nenhum.

Confira estes pontos:

- **Deixe o conteúdo variável no fim.** Data e hora, nome do usuário e IDs de requisição vêm depois da parte estável.
- **Não altere ferramentas no meio da tarefa.** Mudar nomes, descrições ou parâmetros invalida o cache inteiro.
- **Mantenha a serialização estável.** Algumas linguagens reordenam chaves de JSON, o que muda o prefixo.
- **Fique de olho no relógio.** A validade padrão é de 5 minutos, contados do início da requisição que gravou ou leu a entrada. Cada uso a renova. Se uma ferramenta ou uma aprovação humana demora mais, avalie a opção de 1 hora.
- **Respeite o mínimo.** Prompts curtos não são guardados: o piso é de 512 tokens no Sonnet 5.5 e no Haiku 5.5, e de 4.096 no Haiku 4.5.
- **Chamadas em paralelo.** A entrada no cache só fica disponível depois que a primeira resposta começa. Envie uma requisição e só então dispare as outras.
- **Turnos muito longos.** A busca volta no máximo 20 blocos de conteúdo a partir de um breakpoint (o ponto marcado para cache). Se um turno acrescenta mais que isso, coloque um segundo breakpoint.

Outros provedores funcionam de outro jeito. A documentação da OpenAI, por exemplo, indica mínimo de 1.024 tokens, validade padrão de pelo menos 30 minutos e escrita a 1,25 vez o preço para o GPT-5.6 e posteriores, com entrada em cache com desconto de até 95% conforme o modelo. Leia a página do modelo que você usa.

## Envie menos

O cache barateia o texto repetido. Não enviar é ainda mais barato.

No exemplo, suponha que sua ferramenta devolva 500 tokens por passo em vez de 2.000, porque filtra linhas, devolve só o trecho relevante ou pagina os resultados. A entrada cai para 116.000 tokens. O custo vai de US$ 0,404 para US$ 0,269 sem cache, e de US$ 0,124 para US$ 0,085 com ele.

Vale conferir porque resultados de ferramentas podem ser grandes. A página de preços da Anthropic estima cerca de 2.500 tokens para uma página web média de 10 kB e 25.000 para uma página de documentação de 100 kB. Uma dessas, buscada cedo, viaja em todas as chamadas seguintes.

Passos práticos:

- dê a cada ferramenta um limite de tamanho e um jeito de pedir mais;
- remova ferramentas que o agente não usa;
- peça respostas curtas quando uma resposta curta basta, já que a saída é o token mais caro;
- em pesquisas com muitos documentos intermediários, considere um subagente que os leia e devolva só um resumo. Meça, porque subagentes também consomem tokens.

## Mande o que é fácil para um modelo pequeno

**Roteamento** é classificar o pedido primeiro e enviá-lo ao modelo adequado. O guia da Anthropic sobre agentes traz exatamente este caso: perguntas fáceis e comuns para um modelo menor, difíceis ou incomuns para um mais capaz.

O Claude Haiku 5.5 custa US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão de saída em prompts de até 100.000 tokens. Acima disso, a requisição inteira é cobrada a US$ 0,50 e US$ 2,50. A mesma tarefa de 10 passos no Haiku 5.5, com cache, custa **US$ 0,0070**, contra US$ 0,124 no Sonnet 5.5.

Agora suponha, de novo apenas como ilustração, 1.000 tarefas por dia, 70% enviadas ao Haiku e 30% ao Sonnet:

| Cenário | Custo por dia (US$) |
| --- | --- |
| Tudo no Sonnet 5.5, com cache | 124,23 |
| Roteado, com uma pequena chamada classificadora | 42,22 |
| Roteado, e 10% das tarefas do Haiku refeitas no Sonnet | 50,91 |

Supõe-se que o classificador leia 500 tokens e escreva 20 no Haiku, o que custa cerca de US$ 0,06 para 1.000 tarefas. A terceira linha importa: um modelo barato que falha e precisa ser refeito é pago duas vezes. Aqui o roteamento ainda economiza 59%, mas isso depende inteiramente da sua taxa de falha, que só os seus próprios testes revelam.

A pesquisa sobre o assunto é animadora, mas mais estreita que o seu caso. O artigo RouteLLM relata reduções de custo de mais de 2 vezes em certos casos sem perda de qualidade, em benchmarks padrão, não em ciclos com ferramentas. Não presuma o mesmo número para um ciclo com ferramentas.

Antes de rotear, monte um pequeno conjunto de tarefas reais com critério claro de acerto ou erro, rode nos dois modelos e compare o **custo por tarefa concluída**, não o custo por chamada. Evite também trocar de modelo no meio de uma tarefa sem medir, porque você pode perder o cache que construiu.

## Use batch para o que pode esperar

A **Batch API** processa requisições de forma assíncrona com 50% de desconto na entrada e na saída. A Anthropic diz que a maioria dos lotes termina em menos de uma hora, mas um lote pode levar até 24 horas, e as requisições não processadas até lá expiram.

Serve para trabalho que ninguém está esperando: classificação noturna, resumos em massa, rodadas de avaliação. Por exemplo, 10.000 documentos com 3.000 tokens de entrada e 300 de saída cada, no Haiku 5.5, custam US$ 4,50 normalmente e US$ 2,25 em lote. No Sonnet 5.5, US$ 90 e US$ 45.

Serve mal para o ciclo de um agente, porque cada passo precisa do resultado anterior. O desconto se acumula com o do cache, mas os acertos de cache em lotes não são garantidos: a Anthropic informa que os usuários costumam ver entre 30% e 98%.

## Coloque limites

Um ciclo pode disparar: uma ferramenta que falha sem parar, um modelo que não para de buscar. Ponha limites em vários níveis.

1. **Por resposta:** `max_tokens` limita a saída de uma chamada.
2. **Por tarefa:** limite as chamadas ao modelo e às ferramentas. A Anthropic observa que é comum incluir condições de parada, como um número máximo de iterações. O LangChain, por exemplo, traz um middleware para isso:

```python
from langchain.agents.middleware import ModelCallLimitMiddleware

ModelCallLimitMiddleware(run_limit=15, exit_behavior="end")
```

3. **Por organização ou workspace:** defina um limite mensal de gasto no console. Quando o seu limite é atingido, a API do Claude recusa as requisições, então crie um alerta antes desse ponto.

Escolha o limite de passos com base em dados. Um teto apertado demais interrompe execuções que dariam certo, e você já pagou por elas. Veja primeiro quantas chamadas usam as tarefas bem-sucedidas e defina o teto com alguma folga.

## Meça antes e depois

Toda resposta da API do Claude traz um bloco `usage`. Com cache, `input_tokens` conta só o que não foi lido do cache nem gravado nele, então a entrada total é a soma de três campos.

```python
# US$ por milhão de tokens, Claude Sonnet 5.5, 14 de dezembro de 2026
PRICE = {"input": 2.00, "write": 2.50, "read": 0.10, "output": 10.00}


def call_cost(usage):
    return (
        usage.input_tokens * PRICE["input"]
        + (usage.cache_creation_input_tokens or 0) * PRICE["write"]
        + (usage.cache_read_input_tokens or 0) * PRICE["read"]
        + usage.output_tokens * PRICE["output"]
    ) / 1_000_000
```

A função cobre apenas escritas de 5 minutos, sem lote, região ou tarifas de ferramentas do servidor. Registre o valor a cada chamada com o ID da tarefa, o modelo, o número do passo e se a tarefa deu certo. Depois observe:

- custo por tarefa concluída, a mediana e a cauda cara;
- chamadas ao modelo por tarefa;
- parcela da entrada lida do cache (perto de zero significa que algo o está quebrando);
- qual ferramenta devolve mais tokens.

Para estimar antes de enviar, o endpoint de contagem de tokens é gratuito, com limites de requisição próprios. Ele devolve uma estimativa e não aplica a lógica de cache.

## Por onde começar

1. Registre o custo por tarefa.
2. Ligue o cache e confirme que aparecem leituras.
3. Encolha os maiores resultados de ferramentas.
4. Acrescente limites de passos e de gasto.
5. Teste um modelo menor nas suas tarefas e só então roteie.
6. Leve o trabalho offline para o batch.

Os limites deste conselho são claros. O exemplo supõe passos regulares, cache aquecido e nenhuma repetição, e execuções reais são irregulares: a mesma tarefa pode custar o dobro numa segunda tentativa. Use as contas para saber qual alavanca importa, e os seus registros para saber quanto ela economiza.

## Fontes

- [Pricing, Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): preços de modelos, cache, batch e busca na web, custo das ferramentas, nota sobre o tokenizer, preço de prompts longos, estimativas de tamanho de página.
- [Prompt caching, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching): cache automático, validade, tamanhos mínimos, invalidação, janela de busca, campos de uso.
- [Batch processing, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing): desconto, prazos, expiração e acertos de cache em lotes.
- [Token counting, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/token-counting): endpoint gratuito, estimativas, sem lógica de cache.
- [Rate limits, Claude Platform Docs](https://platform.claude.com/docs/en/api/rate-limits): limites de gasto de organizações e workspaces.
- [Building effective agents, Anthropic](https://www.anthropic.com/research/building-effective-agents): roteamento e condições de parada.
- [How we built our multi-agent research system, Anthropic](https://www.anthropic.com/research/multi-agent-research-system): consumo de tokens de agentes e sistemas multiagente em comparação com chat.
- [How Do AI Agents Spend Your Money?, arXiv 2604.22750](https://arxiv.org/html/2604.22750v4): peso da entrada, variação entre execuções, parcela da saída e efeito do cache.
- [RouteLLM: Learning to Route LLMs with Preference Data, arXiv 2406.18665](https://arxiv.org/abs/2406.18665): economia ao rotear entre dois modelos.
- [Prompt caching, OpenAI API](https://developers.openai.com/api/docs/guides/prompt-caching): como outro provedor cobra e mantém prompts em cache.
- [Prebuilt middleware, LangChain docs](https://docs.langchain.com/oss/python/langchain/middleware/built-in): limites de chamadas a modelos e ferramentas.
