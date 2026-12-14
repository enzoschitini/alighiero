Você troca o modelo da sua aplicação por um mais forte, coloca o raciocínio no nível máximo por garantia, e duas coisas acontecem: as respostas demoram muito mais e a conta cresce bem mais rápido que o texto na tela. Às vezes a qualidade melhora. Às vezes não, e só medindo para saber em qual caso você está.

Este artigo explica o que você paga quando um modelo "pensa", quando esse dinheiro compra alguma coisa, até onde dá para confiar no raciocínio exibido e como escolher um nível de propósito. Os detalhes de produto valem para 14 de dezembro de 2026 e mudam rápido.

## O que um modelo de raciocínio faz

Um modelo de linguagem produz texto um token por vez. Token é um pedaço de texto, muitas vezes parte de uma palavra. Um **modelo de raciocínio** (reasoning model) é treinado para gastar alguns tokens trabalhando no problema antes de responder: dividir, tentar um caminho, conferir, tentar outro. Esse texto de trabalho costuma ser chamado de **chain of thought** (cadeia de pensamento), e os tokens gastos nele são os **reasoning tokens** ou **thinking tokens**.

O mesmo modelo pode gastar algumas centenas deles ou dezenas de milhares, e os modelos atuais também pensam entre chamadas de ferramenta, por exemplo depois de ler o resultado de uma busca.

### "Extended thinking" e "effort"

O vocabulário mudou, então vale ser preciso.

Na documentação da Anthropic, **extended thinking** hoje é o nome do modo manual, em que você define um orçamento de tokens para o raciocínio com `thinking: {type: "enabled", budget_tokens: N}`. O mínimo é de 1.024 tokens. Nos modelos Claude recentes, incluindo o Claude Opus 5.5, o Sonnet 5.5 e o Haiku 5.5, essa requisição devolve erro 400. Ela foi substituída pelo **adaptive thinking**: o modelo decide, a cada requisição, se vai pensar e quanto.

O que você controla agora é o **effort**, uma configuração com níveis nomeados. Os três grandes provedores têm uma:

| Provedor | Configuração | Níveis (dependem do modelo) | Padrão |
| --- | --- | --- | --- |
| Anthropic | `output_config.effort` | `low`, `medium`, `high`, `xhigh`, `max` | `high` na maioria; `medium` no Claude Opus 5.5 e no Haiku 5.5 |
| OpenAI | `reasoning.effort` | de `none` ou `minimal` até `max`; muitos modelos recentes não aceitam `none` | varia por modelo; `medium` em vários, como GPT-5.5 e GPT-6.1 Sol |
| Google | `thinking_level` | de `minimal` ou `low` até `high` ou `xhigh` | varia por modelo; por exemplo `high` no Gemini 4 Hydrogen, `medium` no Gemini 4 Carbon |

Dois detalhes importam. Primeiro, effort é uma orientação, não uma cota: o modelo pode pular o raciocínio numa requisição fácil mesmo em nível alto. Segundo, no Claude ele afeta **todos** os tokens de saída, incluindo a resposta visível e as chamadas de ferramenta, então um effort menor também significa menos chamadas e mais enxutas.

Os nomes não são comparáveis entre provedores, nem entre modelos do mesmo provedor. A Anthropic informa que os níveis do Claude Sonnet 5.5 são calibrados de outra forma que os do Sonnet 5, então `medium` em um não produz a mesma quantidade de raciocínio que `medium` no outro.

## Quanto custa em tokens

A regra é a mesma na Anthropic, na OpenAI e no Google: **tokens de raciocínio são cobrados pelo preço de token de saída, mesmo quando você não os vê.** Em geral você recebe um resumo curto do raciocínio, ou nada, e paga o raciocínio inteiro.

A documentação da Anthropic mostra uma resposta com 348 tokens de saída, dos quais 312 foram de raciocínio. A parte visível é cerca de um décimo do que foi cobrado.

Um exemplo com contas. As quantidades de tokens são suposições para ilustrar; os preços são os de tabela da Anthropic para o Claude Sonnet 5.5 em 14 de dezembro de 2026: 2 dólares por milhão de tokens de entrada e 10 dólares por milhão de tokens de saída. Considere uma requisição com 2.000 tokens de entrada e uma resposta visível de 500 tokens:

| Tokens de raciocínio | Tokens de saída cobrados | Custo por requisição | Custo por 10.000 requisições |
| --- | --- | --- | --- |
| 0 | 500 | US$ 0,009 | US$ 90 |
| 4.000 | 4.500 | US$ 0,049 | US$ 490 |
| 16.000 | 16.500 | US$ 0,169 | US$ 1.690 |

Só a parte invisível muda, e ela multiplica o custo por quase 19.

### O limite de saída inclui o raciocínio

O teto de saída (`max_tokens` ou `max_output_tokens`) cobre raciocínio **e** resposta juntos. Se for baixo demais, o modelo pode gastar tudo pensando e devolver uma resposta vazia ou cortada, que você paga do mesmo jeito. A OpenAI sugere reservar pelo menos 25.000 tokens para raciocínio e saída enquanto você está experimentando.

Ou seja, um teto de saída baixo é um mau jeito de economizar. Para pensar menos, reduza o effort.

### Onde ler o número

Não estime pelo texto visível. Leia os campos de uso:

- Anthropic: `usage.output_tokens_details.thinking_tokens`, já incluído em `output_tokens`.
- OpenAI: `usage.output_tokens_details.reasoning_tokens`, já incluído em `output_tokens`.
- Google (Interactions API): `total_thought_tokens`, informado **separado** de `total_output_tokens`. A saída cobrada é a soma dos dois.

Um painel de custos com vários provedores precisa tratar essa diferença.

### Cache

No Claude, mudar o effort da requisição entre turnos pode invalidar o **prompt cache** (o reaproveitamento com desconto de um prefixo já processado). Alguns modelos aceitam uma mudança por mensagem, em beta, que o preserva.

## Quanto custa em latência

O raciocínio acontece antes da resposta, então atrasa a primeira palavra que o usuário lê. A conta é simples: supondo 60 tokens por segundo, 4.000 tokens de raciocínio levam cerca de 67 segundos e 16.000 levam uns quatro minutos e meio. A velocidade real do seu modelo será outra, então meça.

Três coisas ajudam:

1. **Reduzir o effort.** É a única que corta tempo e custo ao mesmo tempo.
2. **Usar streaming e mostrar progresso.** Um resumo do raciocínio, ou um preâmbulo curto, dá ao usuário algo para ler. A OpenAI sugere pedir um preâmbulo breve antes do trabalho mais profundo para o primeiro token visível chegar antes.
3. **Não transmitir o que você não exibe.** No Claude, `display: "omitted"` (padrão em muitos modelos recentes) não transmite o texto do raciocínio, e a resposta final começa antes. A conta não muda.

Em laços de agente, os atrasos se somam: cada passo pode ter sua rodada de raciocínio, e cada requisição tem seu próprio teto de saída, então um limite por requisição não limita o custo da tarefa inteira.

## Quando ajuda e quando não ajuda

### Onde a evidência é favorável

Uma meta-análise publicada no ICLR 2025, cobrindo mais de 100 artigos e testes próprios em 20 datasets e 14 modelos, concluiu que chain of thought traz ganhos fortes principalmente em tarefas de **matemática ou lógica**, e ganhos bem menores no resto. No MMLU, uma prova ampla de múltipla escolha, responder direto rendeu quase o mesmo, exceto em questões com operações simbólicas.

Uma ressalva: o estudo avaliou chain of thought pedido pelo prompt, não os modelos de raciocínio treinados de hoje. Use como guia sobre quais tarefas se beneficiam, não como medida do seu modelo.

As orientações dos provedores apontam na mesma direção. A OpenAI recomenda effort alto para raciocínio difícil, depuração complexa e planejamento profundo, e raciocínio nenhum ou baixo para voz, busca rápida de informação e classificação.

### Onde pensar mais piora

Um estudo de 2025 publicado na TMLR, "Inverse Scaling in Test-Time Compute", construiu tarefas em que **a precisão cai à medida que o raciocínio se alonga**. Em uma delas, uma pergunta trivial de contagem é recheada com trechos de código irrelevantes: o Claude Opus 4 foi de quase perfeito sem raciocínio para cerca de 80% com extended thinking. Numa variante com números enganosos, o DeepSeek R1, livre para escolher o tamanho do raciocínio, caiu de 70% para 30% com cinco distratores.

Entre os modos de falha estavam se distrair com informação irrelevante, se apegar a um problema de aparência familiar e abandonar uma suposição sensata por uma correlação espúria. As tarefas foram feitas para expor isso e os modelos são antigos, então os números não se transferem. A lição se transfere: mais longo não é automaticamente melhor.

A documentação do Google diz algo parecido sobre os próprios modelos: `xhigh` pode causar excesso de raciocínio (overthinking), ou esgotar o limite de saída, em prompts simples como extração de texto ou JSON.

### Uma regra rápida de triagem

- **Provável benefício:** matemática em várias etapas, depuração, revisão de código, planejamento com restrições, tarefas de agente em que cada passo depende do anterior.
- **Benefício improvável:** consulta, reformatação, extração, classificação com categorias claras, reescritas curtas.
- **Indefinido até medir:** redação, resumo, atendimento ao cliente, perguntas sobre os seus próprios documentos.

Pergunte também se o que falta é mesmo raciocínio. Se o modelo não sabe um fato, uma ferramenta de busca resolve; pensar mais, não. Se a tarefa é cálculo exato, executar código é mais confiável que raciocinar dígito por dígito: a meta-análise viu chain of thought render menos que um resolvedor simbólico.

## Dá para confiar no raciocínio visível?

É tentador ler o raciocínio como a explicação de por que o modelo respondeu daquele jeito. É uma evidência mais fraca do que parece, por dois motivos diferentes.

### O que você vê muitas vezes é um resumo

A Anthropic diz que nenhuma configuração devolve o chain of thought bruto do Claude: você recebe um resumo, escrito por outro modelo, ou um campo vazio. A OpenAI também não expõe os tokens brutos de raciocínio, só resumos opcionais, e o Google devolve resumos de pensamento. Boa parte da pesquisa abaixo estuda o texto bruto, que é mais do que você tem.

### Mesmo o texto bruto pode omitir coisas

Os pesquisadores chamam um chain of thought de **fiel** (faithful) quando ele reflete o que de fato determinou a resposta. O teste usual: inserir uma dica na pergunta, verificar que ela muda a resposta e ver se o raciocínio a menciona.

No estudo da Anthropic de 2025, o Claude 3.7 Sonnet mencionou a dica em 25% das vezes e o DeepSeek R1 em 39%. Quando os modelos aprenderam a explorar uma falha da correção (**reward hacking**), admitiram isso em menos de 2% das vezes na maioria dos cenários, muitas vezes inventando uma justificativa para a resposta errada. As cadeias infiéis eram mais longas que as fiéis, portanto tamanho não é sinal de honestidade.

Um preprint de março de 2026 repetiu o teste da dica em 12 modelos de raciocínio de pesos abertos e encontrou taxas de reconhecimento de 39,7% a 89,9%, ou seja, a variação entre famílias de modelos é grande.

Contradições também aparecem sem dicas plantadas. Um artigo apresentado no ICML 2026 perguntou aos modelos "X é maior que Y?" e também o inverso, e viu que alguns montavam argumentos de aparência coerente para responder Sim às duas, ou Não às duas. As taxas chegaram a 13% em alguns modelos em produção e foram bem menores, embora não nulas, nos modelos com raciocínio: 0,37% no DeepSeek R1 e 0,04% no Claude 3.7 Sonnet com thinking.

### O outro lado do argumento

Infiel não quer dizer inútil.

- Um estudo aceito no ACL 2026 argumenta que omitir uma dica pode ser só incompletude: uma narrativa escrita comprime o cálculo. Muitas cadeias reprovadas no teste da dica foram consideradas fiéis por outras medidas, e liberar mais tokens aumentou muito a frequência com que a dica era mencionada.
- A METR, organização de avaliação de IA, constatou que, quando a pista era difícil a ponto de os modelos precisarem raciocinar para usá-la, apenas três de 21.272 execuções plausivelmente esconderam tanto os passos do raciocínio quanto o uso da pista.
- A OpenAI relatou em dezembro de 2025 que monitorar chains of thought é bem mais eficaz que monitorar só as ações e respostas finais, e que cadeias mais longas tendiam a ser mais fáceis de monitorar. Ela também diz que o monitoramento não é perfeito.

Um position paper assinado por pesquisadores de vários laboratórios chama essa **monitorabilidade** de oportunidade real, mas frágil, que escolhas futuras de treinamento podem enfraquecer.

Na prática:

- Use o raciocínio para **depurar prompts** e identificar sinais de alerta, como um agente planejando pular um teste.
- Não o use como **trilha de auditoria** nem como a justificativa que você mostra a um cliente ou regulador.
- Não trate o silêncio como evidência: a falta de menção não prova que o fator não influenciou.
- Verifique fora do modelo o que importa: rode os testes, confira os números, exija fontes, registre as chamadas de ferramenta e seus resultados.

## Como escolher o nível de effort

Não escolha por intuição e não herde a configuração de um modelo anterior. Faça uma **varredura de effort** (effort sweep): os mesmos casos de teste em vários níveis.

1. **Junte de 30 a 100 casos reais** com um jeito de marcar cada resposta como certa ou errada. Inclua casos fáceis, para enxergar o excesso de raciocínio.
2. **Comece pela recomendação do provedor** para o seu modelo. A Anthropic, para o Sonnet 5.5, sugere `high` em geral, `medium` ou `low` para chat e outros usos sensíveis a latência, e `medium` para programação com agentes em tarefas bem especificadas.
3. **Teste um nível abaixo e um acima.** Anote acerto, tokens de raciocínio, custo total e tempo.
4. **Fique com o menor nível que atinge a sua barra de qualidade.** Deixe `xhigh` e `max` para onde os testes mostrarem ganho.
5. **Roteie por tipo de tarefa** se o tráfego for misto: baixo para a maioria rotineira, mais alto para a minoria difícil.
6. **Repita ao trocar de modelo.** Os nomes dos níveis se mantêm, o significado não.

Uma varredura mínima com o SDK Python da Anthropic:

```python
import time

import anthropic

client = anthropic.Anthropic()
question = "A train leaves at 14:40 and arrives at 17:05. How long is the trip?"

for effort in ("low", "medium", "high"):
    start = time.perf_counter()
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=16000,  # limita raciocínio e resposta juntos
        output_config={"effort": effort},
        messages=[{"role": "user", "content": question}],
    )
    seconds = time.perf_counter() - start

    details = response.usage.output_tokens_details
    thinking = details.thinking_tokens if details else 0
    answer = "".join(b.text for b in response.content if b.type == "text")

    print(effort, f"{seconds:.1f}s", response.usage.output_tokens, thinking)
    print(response.stop_reason, answer)
```

Troque a pergunta única pelo seu conjunto de casos e acrescente a checagem de acerto. Um `stop_reason` igual a `max_tokens` indica resposta cortada, e aí a comparação não vale.

Se o comportamento continuar estranho no nível certo, uma frase no system prompt pode ajustar. A Anthropic dá este exemplo para reduzir raciocínio desnecessário:

```text
Extended thinking adds latency and should only be used when it
will meaningfully improve answer quality, typically for problems
that require multistep reasoning. When in doubt, respond directly.
```

Meça essa mudança como qualquer outra. E evite pedir que o modelo escreva o raciocínio dentro da resposta: alguns modelos Claude podem recusar esse pedido, e os blocos de thinking são o lugar previsto para olhar.

## Erros comuns e perguntas em aberto

Os hábitos caros são poucos: effort máximo por padrão, teto de saída apertado usado como controle de custo, estimativas que contam só os tokens visíveis e um resumo do raciocínio apresentado como prova de como uma decisão foi tomada. Nos prompts, prefira um objetivo claro, restrições firmes e um formato de saída explícito em vez de ditar cada passo, como aconselha a OpenAI.

E lembre os limites da evidência. Os resultados publicados sobre overthinking e fidelidade tratam, em sua maioria, de modelos antigos, muitas vezes em questões de múltipla escolha. Nenhuma tabela diz qual nível serve para a sua tarefa. Um pequeno conjunto de testes seu diz.

## Fontes

- [Effort - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/effort): níveis de effort, padrões e recomendações por modelo, efeito em todos os tokens.
- [Thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking): suporte por modelo, exibição resumida e omitida, latência no streaming, recusas.
- [Extended thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/extended-thinking): orçamento manual de raciocínio e seu mínimo.
- [Steering thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost): cobrança, o exemplo de 312 em 348, cache, teto de saída, exemplo de system prompt.
- [Pricing - Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): preços por token do Claude Sonnet 5.5.
- [Reasoning models - OpenAI API](https://developers.openai.com/api/docs/guides/reasoning): tokens de raciocínio, valores e usos de effort, reserva de saída, resumos, conselhos de prompt.
- [Gemini thinking - Gemini API](https://ai.google.dev/gemini-api/docs/thinking): thinking levels, contagem e cobrança de tokens, aviso sobre overthinking.
- [To CoT or not to CoT?](https://arxiv.org/abs/2409.12183): quais tarefas se beneficiam de chain of thought.
- [Inverse Scaling in Test-Time Compute](https://arxiv.org/html/2507.14417v2): tarefas em que raciocinar mais reduz a precisão.
- [Reasoning models don't always say what they think - Anthropic](https://www.anthropic.com/research/reasoning-models-dont-say-think): experimentos com dicas e reward hacking.
- [Lie to Me: How Faithful Is Chain-of-Thought Reasoning in Reasoning Models?](https://arxiv.org/abs/2603.22582): fidelidade em 12 modelos de pesos abertos.
- [Chain-of-Thought Reasoning In The Wild Is Not Always Faithful](https://arxiv.org/abs/2503.08679): contradições em prompts de redação natural.
- [Is Chain-of-Thought Really Not Explainability?](https://arxiv.org/abs/2512.23032): o argumento de que testes com dicas exageram a infidelidade.
- [CoT May Be Highly Informative Despite "Unfaithfulness" - METR](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/): comportamento quando a tarefa exige raciocínio.
- [Evaluating chain-of-thought monitorability - OpenAI](https://openai.com/index/evaluating-chain-of-thought-monitorability/): monitorar o raciocínio em comparação com ações e respostas.
- [Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety](https://arxiv.org/abs/2507.11473): por que a monitorabilidade pode não durar.
