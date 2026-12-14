Sai um modelo novo, um gráfico o coloca no topo e alguém pergunta se vale a pena trocar. Ou você está começando do zero, com uma dúzia de nomes, preços que variam 80 vezes entre si e nenhuma forma óbvia de saber qual diferença vai importar para os seus usuários. Ranking público não responde isso. Quem responde, em boa parte, são os seus requisitos e um pequeno conjunto de testes feito por você.

Este artigo propõe uma ordem de trabalho: descartar modelos pelos requisitos obrigatórios, comparar os que sobram por preço, latência e tamanho de contexto, tratar benchmarks como pistas e decidir com uma avaliação sua. Uma **avaliação**, ou **eval**, é apenas um teste que dá para repetir: entradas, uma regra para julgar as saídas e uma nota.

Os nomes de modelos, preços e políticas abaixo foram lidos nas páginas dos próprios fornecedores em **14 de dezembro de 2026**. Eles mudam depressa, então confira os links antes de decidir.

## Comece pelo que elimina um modelo

Antes de comparar qualidade, escreva as condições que o modelo precisa cumprir. Cada uma elimina candidatos de graça.

- **Dados**: este texto pode sair da sua infraestrutura? Se pode, por quanto tempo o fornecedor pode guardá-lo, e em que região?
- **Entradas**: só texto, ou também imagens, áudio, documentos muito longos?
- **Latência**: há uma pessoa esperando na tela, ou o processo roda durante a noite?
- **Recursos**: tool calling (o modelo pede ao seu código que execute uma função), saída estruturada, o idioma em que seus usuários escrevem.
- **Orçamento**: o máximo que você pode gastar por tarefa concluída, não por token.

Depois, defina qualidade como algo que se possa medir. O guia da Anthropic sobre critérios de sucesso pede critérios específicos, mensuráveis, alcançáveis e relevantes: "classifica corretamente 95% dos pedidos de reembolso, sem prometer nenhum reembolso fora da política" funciona; "responde bem" não.

## Preço: leia a conta inteira

As APIs cobram por **token**, um pedaço de texto em média menor que uma palavra. Os tokens de entrada (o que você envia) e os de saída (o que o modelo escreve) têm preços diferentes, e a saída costuma ser várias vezes mais cara.

Preços de tabela por milhão de tokens em dólares, nível padrão, em 14 de dezembro de 2026:

| Modelo | Entrada | Saída |
| --- | --- | --- |
| Claude Fable 5.2 | 8,00 | 40,00 |
| Claude Opus 5.5 | 4,00 | 20,00 |
| Claude Sonnet 5.5 | 2,00 | 10,00 |
| Claude Haiku 5.5 (prompts de até 100.000 tokens) | 0,10 | 0,50 |
| GPT-6.3 Astra | 8,00 | 40,00 |
| GPT-6.2 Sol | 2,00 | 10,00 |
| GPT-6.1 Terra | 1,00 | 5,00 |
| GPT-6 Luna | 0,10 | 0,50 |
| Gemini 4 Carbon | 4,00 | 20,00 |
| Gemini 4 Neon | 3,00 | 15,00 |
| Gemini 4 Hydrogen | 1,50 | 7,50 |
| Gemini 3.8 Flash (até 31 de dezembro de 2026) | 0,75 | 3,75 |

O Gemini 3.8 Flash dobra para 1,50 e 7,50 em 1º de janeiro de 2027.

Transforme a tabela em um valor mensal para a sua carga de trabalho. Suponha 100.000 requisições por mês, cada uma com 3.000 tokens de entrada e 500 de saída: 300 milhões de tokens de entrada e 50 milhões de saída. Sem descontos, isso dá cerca de 55 dólares no Haiku 5.5 ou no GPT-6 Luna, 1.100 no Sonnet 5.5 ou no GPT-6.2 Sol e 4.400 no Fable 5.2 ou no GPT-6.3 Astra.

Quatro coisas distorcem essa estimativa:

1. **A contagem de tokens muda de um modelo para outro.** A Anthropic diz que o Claude 4.7 e os posteriores geram cerca de 30% mais tokens que os Claude anteriores para o mesmo texto. Conte nos seus próprios dados, pelo campo de uso que a API devolve.
2. **O raciocínio é cobrado como saída.** Muitos modelos "pensam" antes de responder. O Google informa que o preço de saída do Gemini inclui os tokens de raciocínio. Um modelo prolixo e barato pode custar mais por tarefa que um modelo conciso e caro.
3. **Descontos.** Anthropic, OpenAI e Google oferecem processamento em lote (batch) com 50% de desconto para trabalhos que podem esperar. O prompt caching, que reaproveita um prefixo repetido, como um system prompt longo, reduz ainda mais o custo de entrada, com regras que variam por fornecedor.
4. **Sobretaxas.** Níveis de serviço mais rápidos e processamento regional custam mais: o Fast mode da OpenAI sai pelo dobro do preço padrão, e a residência de dados acrescenta 10% nos modelos recentes.

O número a comparar é o **custo por tarefa bem-sucedida**: o gasto total, incluindo novas tentativas, dividido pelas tarefas que passaram.

## Latência: meça o que o usuário sente

Duas medidas importam mais. O **tempo até o primeiro token** (TTFT) é quanto demora para algo aparecer. O **tempo total** é quanto demora para a resposta ficar completa, e cresce com o tamanho da saída.

A Anthropic classifica o Haiku 5.5 como "o mais rápido", o Sonnet 5.5 como "rápido" e o Opus 5.5 e o Fable 5.2 como "moderados". São rótulos relativos, não milissegundos. Meça a partir da sua região, com os seus prompts, e olhe a cauda lenta além do meio: a mediana (p50) descreve uma requisição típica; o percentil 95 (p95), aquela que faz a pessoa desistir.

Antes de trocar de modelo, tente os ajustes mais baratos:

- **Use streaming**, para o texto aparecer enquanto é gerado.
- **Encurte** o prompt e peça respostas menores.
- **Reduza o nível de esforço (effort).** Muitos modelos atuais têm um parâmetro que troca profundidade de raciocínio por velocidade e custo. A Anthropic observa que ajustá-lo costuma render mais do que mudar de modelo.
- **Pague por um nível mais rápido** só onde segundos valem dinheiro. O Fast mode do Claude promete até 2,5 vezes mais velocidade de saída, apenas em alguns modelos.

## Tamanho de contexto: capacidade não é compreensão

A **janela de contexto** é a quantidade de texto que o modelo consegue considerar em uma requisição. Os modelos Claude atuais da tabela acima oferecem 1 milhão de tokens, com até 128.000 de saída. Os quatro modelos principais GPT-6 da OpenAI informam 1,05 milhão, e o Google descreve uma janela de 1 milhão no Gemini 4 Neon e no Hydrogen.

Janelas parecidas podem gerar contas diferentes. Claude Sonnet, Opus e Fable cobram o mesmo valor por token em toda a janela, enquanto o Haiku 5.5 passa a 0,50 e 2,50 acima de 100.000 tokens de prompt. No GPT-6.2 Sol, uma requisição com mais de 272.000 tokens de entrada paga o dobro na entrada e 1,5 vez na saída, na requisição inteira.

Uma janela grande quer dizer que a requisição será aceita, não que o modelo vai achar a única cláusula que importa na página 300. Se o seu uso depende de documentos longos, coloque documentos longos na eval, com a resposta posicionada no começo, no meio e no fim. Muitas vezes é mais barato e mais preciso recuperar só os trechos relevantes e enviar apenas eles.

## Privacidade: leia os termos do seu plano exato

"Não treinamos com os seus dados" e "não guardamos os seus dados" são promessas diferentes. Em 14 de dezembro de 2026:

- **API da OpenAI**: os dados não são usados para treinamento, a menos que você autorize. Os logs de monitoramento de abuso ficam guardados por até 30 dias por padrão, e alguns recursos armazenam dados até você apagar. A retenção zero de dados exige aprovação prévia.
- **API do Claude**: a central de privacidade da Anthropic diz que entradas e saídas são apagadas em até 30 dias, com exceções como recursos que armazenam arquivos, violações da política de uso e obrigações legais. A retenção zero é contratada com a equipe comercial. Os modelos Fable e Mythos exigem retenção de 30 dias, então o acordo antigo de retenção zero não os cobre, salvo autorização expressa da Anthropic.
- **API do Gemini**: no uso gratuito, o Google usa o seu conteúdo para melhorar os produtos, e revisores humanos podem lê-lo; os termos pedem que você não envie dados sensíveis. No uso pago isso não acontece, embora os prompts sejam registrados por um período limitado para detectar abusos. No Espaço Econômico Europeu, na Suíça e no Reino Unido, os termos de dados do plano pago valem também para a cota gratuita.

Se você compra o mesmo modelo por meio de um provedor de nuvem, podem valer os termos dele, e não os de quem criou o modelo.

## Pesos abertos ou hospedado

Um modelo **hospedado** é acessado pela API de alguém. Um modelo de **pesos abertos** (open-weight) é aquele cujos parâmetros treinados você pode baixar e executar por conta própria. Isso não significa que os dados de treinamento sejam públicos, e as licenças variam: leia a do modelo exato.

Alguns exemplos sob a licença permissiva Apache 2.0:

- **gpt-oss-120b e gpt-oss-20b** (OpenAI): segundo o model card, o maior cabe em uma única GPU de 80 GB e o menor roda com 16 GB de memória.
- **Gemma 4** (Google, abril de 2026): lançado em quatro tamanhos, do porte de celular até 31B, com janelas de contexto de 128K a 256K.
- **Qwen4-35B-A3B** (Alibaba, dezembro de 2026): 35B de parâmetros com 3B ativos por token, mais componentes auxiliares, e janela nativa de 1 milhão de tokens.

Escolha pesos abertos quando os dados precisam ficar nas suas máquinas, quando você precisa fazer fine-tuning ou congelar uma versão exata, ou quando o volume é alto e constante. Escolha o hospedado quando o volume é pequeno ou irregular, quando você quer os modelos mais fortes ou quando ninguém na equipe quer cuidar de GPUs.

Hospedar por conta própria não é de graça. Compare com honestidade:

```text
custo próprio por milhão de tokens =
    custo da máquina por hora / (tokens atendidos por hora / 1.000.000)
```

"Tokens atendidos por hora" quer dizer o seu tráfego real, não o pico da demonstração de um fornecedor. GPU parada continua custando. Some o tempo de quem faz a manutenção. E, se você usa um modelo aberto por meio de um provedor terceiro, seus dados vão para esse provedor: a vantagem de privacidade da hospedagem própria desaparece.

## Leia benchmarks como pistas

Um **benchmark** é uma eval pública usada para comparar modelos. Ele ajuda a montar a lista curta. Para a escolha final, é uma evidência fraca, por motivos documentados.

- **Contaminação.** Em fevereiro de 2026, a OpenAI parou de divulgar o SWE-bench Verified, um benchmark de programação muito usado: todos os modelos de ponta que ela testou tinham visto parte dos problemas ou das soluções no treinamento, e pelo menos 59,4% de uma amostra auditada tinha testes com defeito.
- **Tarefas quebradas.** Em julho de 2026, a OpenAI estimou que cerca de 30% do SWE-Bench Pro, o substituto que ela havia recomendado, também estava quebrado, e retirou a recomendação.
- **Ruído da configuração.** A Anthropic constatou que os recursos computacionais dados a um agente mudavam as notas no Terminal-Bench 2.0 em 6 pontos percentuais e recomendou ceticismo com vantagens menores que 3 pontos quando as configurações não são documentadas e equivalentes.
- **Manipulação do ranking.** "The Leaderboard Illusion" (2025) relatou que testes privados permitiam a alguns fornecedores escolher sua melhor variante para o Chatbot Arena, um ranking baseado em votos de usuários, incluindo 27 variantes privadas testadas pela Meta antes do Llama 4.

Então pergunte: a tarefa se parece com a minha? Quem executou, com quais configurações? A diferença é maior que o ruído? Existe alguma barra de erro?

## Monte uma pequena eval sua

Você precisa de menos do que imagina. Para agentes, a Anthropic diz que 20 a 50 tarefas tiradas de falhas reais já são um ótimo começo.

1. **Junte casos reais**: chamados de suporte, relatos de bugs, as verificações que você já faz à mão. Remova dados pessoais desnecessários.
2. **Inclua os negativos.** Casos em que o modelo deve recusar, dizer que não sabe ou não chamar uma ferramenta.
3. **Defina aprovado ou reprovado** de modo que duas pessoas entendidas concordem.
4. **Corrija com código** sempre que possível: correspondência exata, um campo obrigatório, um teste que roda. Use um modelo como juiz só para o que o código não verifica, com uma rubrica clara, e antes compare as notas dele com as suas.
5. **Guarde uma resposta de referência** que passe, para provar que a tarefa e o corretor funcionam.
6. **Rode cada caso várias vezes**, porque as respostas variam entre execuções.
7. **Leia as falhas.** Algumas serão culpa do corretor.

Este script cuida da contabilidade. Conecte o cliente da sua API em `call`:

```python
import json
import math
import statistics
import time

# USD por milhão de tokens (entrada, saída), lidos em 14 de dezembro de 2026.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # prompts de até 100.000 tokens
    "claude-sonnet-5-5": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.2-sol": (2.00, 10.00),
}


def call(model: str, prompt: str) -> tuple[str, int, int]:
    """Return (text, input_tokens, output_tokens). Use your own client here."""
    raise NotImplementedError


def passed(case: dict, text: str) -> bool:
    text = text.lower()
    required = all(s.lower() in text for s in case.get("must_include", []))
    forbidden = any(s.lower() in text for s in case.get("must_not_include", []))
    return required and not forbidden


def run(model: str, cases: list[dict], trials: int = 3) -> None:
    price_in, price_out = PRICES[model]
    times, cost, wins, stable = [], 0.0, 0, 0
    for case in cases:
        results = []
        for _ in range(trials):
            start = time.perf_counter()
            text, tokens_in, tokens_out = call(model, case["prompt"])
            times.append(time.perf_counter() - start)
            cost += (tokens_in * price_in + tokens_out * price_out) / 1_000_000
            results.append(passed(case, text))
        wins += sum(results)
        stable += all(results)

    rate = wins / (len(cases) * trials)
    # Margem calculada pelo número de casos: repetições não são casos novos.
    margin = 1.96 * math.sqrt(rate * (1 - rate) / len(cases))
    p95 = statistics.quantiles(times, n=20, method="inclusive")[-1]
    per_success = cost / wins if wins else float("inf")
    print(f"{model}: pass {rate:.0%} (+/- {margin:.0%}), "
          f"all trials passed {stable}/{len(cases)}, "
          f"p50 {statistics.median(times):.1f}s, p95 {p95:.1f}s, "
          f"${per_success:.5f} per success")


if __name__ == "__main__":
    with open("cases.jsonl", encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    for name in PRICES:
        run(name, cases)
```

Cada linha de `cases.jsonl` é um caso:

```json
{"prompt": "Can I return an opened item after 40 days?", "must_include": ["30 days"], "must_not_include": ["refund approved"]}
```

A comparação de strings é propositalmente rudimentar. Troque `passed` pelo que de fato julga a sua tarefa.

### Não tire conclusões demais de uma amostra pequena

A margem do script é a aproximação usual para uma proporção. Com 80% de aprovação, ela fica em cerca de 11 pontos com 50 casos, 5,5 com 200 e 2,5 com 1.000. É grosseira para amostras pequenas ou taxas perto de 0% ou 100%, onde pode até mostrar zero.

Ou seja, 50 casos separam um modelo que passa em 60% de outro que passa em 90%, mas não 82% de 85%. Quando dois modelos rodam os mesmos casos, olhe aqueles em que eles discordam e leia-os. O artigo "Adding Error Bars to Evals", de Evan Miller, trata a estatística como se deve.

A fração de casos que passam em todas as tentativas também importa. Um assistente que acerta 75% das vezes passa em três tentativas seguidas só cerca de 42% das vezes, se as tentativas forem independentes.

## Decida, e continue decidindo

1. Filtre pelos requisitos obrigatórios.
2. Escolha três candidatos: um pequeno, um médio e um grande. Acrescente um modelo de pesos abertos, se for viável para você.
3. Rode a eval com os seus prompts reais, ajustando cada um de forma justa: um prompt afinado para o modelo A prejudica o modelo B.
4. Fique com o **modelo mais barato que atinge o seu limite mínimo** de qualidade e latência.
5. Se só os casos difíceis falham, considere roteamento: um modelo pequeno atende a maioria das requisições e passa o resto adiante. Teste o roteador também.

Depois, prepare-se para mudanças. Fixe os IDs exatos dos modelos, guarde a eval no repositório e rode-a a cada alteração. A página de preços do Google mostra por quê: o Gemini 4 Argon está descontinuado, e a partir de 15 de dezembro de 2026 as requisições para ele são encaminhadas ao Gemini 4 Carbon.

Erros comuns a evitar: escolher pela posição no ranking, comparar preço por token em vez de por acerto, testar só entradas fáceis, confiar em um LLM juiz que ninguém conferiu e nunca ler as saídas.

Um limite deste artigo: comparei informações publicadas, não os modelos em si. Qual é o melhor para a sua tarefa é algo que só os seus casos podem mostrar.

## Fontes

- [Claude Platform Docs: Pricing](https://platform.claude.com/docs/en/about-claude/pricing): preços do Claude, desconto em lote, regras de contexto longo, nota sobre o tokenizador, Fast mode.
- [Claude Platform Docs: Models overview](https://platform.claude.com/docs/en/models/overview): janelas de contexto, limites de saída, rótulos de latência.
- [Claude Platform Docs: Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model): o esforço como ajuste, teste com os próprios prompts.
- [Claude Platform Docs: Reducing latency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency): tempo até o primeiro token, streaming, tamanho do prompt.
- [Claude Platform Docs: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): critérios mensuráveis e métodos de correção.
- [OpenAI API: Pricing](https://developers.openai.com/api/docs/pricing): preços dos GPT, batch, Fast mode, sobretaxa regional.
- [OpenAI API: Models](https://developers.openai.com/api/docs/models): janelas de contexto dos modelos principais.
- [OpenAI API: GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol): sobretaxa acima de 272.000 tokens de entrada.
- [OpenAI API: Data controls](https://developers.openai.com/api/docs/guides/your-data): treinamento, retenção, retenção zero de dados.
- [Gemini API: Pricing](https://ai.google.dev/gemini-api/docs/pricing): preços do Gemini, tokens de raciocínio, batch, descontinuação do Argon.
- [Gemini API: Additional Terms of Service](https://ai.google.dev/gemini-api/terms): uso de dados nos serviços gratuitos e pagos.
- [Claude API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention): retenção zero e a exigência de 30 dias para alguns modelos.
- [Anthropic Privacy Center: retention for organizations](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data): prazo padrão de exclusão na API e exceções.
- [Model card do gpt-oss-120b](https://huggingface.co/openai/gpt-oss-120b): licença, tamanhos e memória.
- [Google: Gemma 4](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/): tamanhos, contexto, licença.
- [Model card do Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B): parâmetros, contexto, licença.
- [OpenAI: Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/): contaminação e testes com defeito.
- [OpenAI: Separating signal from noise in coding evaluations](https://openai.com/index/separating-signal-from-noise-coding-evaluations/): a auditoria do SWE-Bench Pro.
- [Anthropic: Infrastructure noise in agentic coding evals](https://www.anthropic.com/engineering/infrastructure-noise): efeito dos recursos sobre as notas.
- [The Leaderboard Illusion](https://arxiv.org/abs/2504.20879): distorções no Chatbot Arena.
- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): número de tarefas, corretores, tentativas, leitura de transcrições.
- [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640): tratamento estatístico de resultados de evals (resumo).
