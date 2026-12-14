Você muda uma linha no prompt do seu agente. Testa três perguntas, as respostas parecem melhores e você publica. Uma semana depois, alguém avisa que o agente parou de conferir a identidade do cliente antes de cancelar pedidos. Nada nas suas três perguntas teria mostrado isso.

Uma **avaliação** (ou "eval") é um teste para um sistema de IA: você dá uma entrada e aplica uma lógica de correção ao que sai. O difícil não é rodar uma. É construir uma que não diga só o que você queria ouvir. Este artigo trata dessa segunda parte e termina em algo pequeno o bastante para fazer esta semana: 20 casos.

## As palavras necessárias

Um agente é um modelo que trabalha em ciclo: chama ferramentas, lê os resultados, altera coisas e decide o próximo passo. O guia da Anthropic sobre evals de agentes (janeiro de 2026) usa um vocabulário que vale adotar:

- Uma **tarefa** (ou caso de teste) é um teste com entradas e critérios de sucesso definidos.
- Uma **tentativa** (*trial*) é uma execução de uma tarefa. A mesma tarefa pode ter várias.
- Um **corretor** (*grader*) é a lógica que pontua algum aspecto de uma tentativa. Uma tarefa pode ter vários.
- Um **transcript**, também chamado de **trace** ou **trajetória**, é o registro completo de uma tentativa: mensagens, chamadas de ferramenta, resultados intermediários.
- O **resultado** (*outcome*) é o estado final do mundo quando a tentativa termina.
- Uma **suíte** é um conjunto de tarefas que medem comportamentos relacionados.

A diferença entre transcript e resultado é a que mais importa. Um agente de reservas pode escrever "seu voo está reservado" no fim do transcript. O resultado é se existe uma reserva no banco de dados.

## Comece com 20 casos

Muitas equipes adiam os evals porque imaginam precisar de centenas de tarefas. A recomendação da Anthropic é que 20 a 50 tarefas simples, tiradas de falhas reais, são um ótimo começo, porque no início as mudanças no agente costumam ter efeitos grandes, detectáveis com uma amostra pequena.

Onde encontrá-las:

1. Nas verificações que você já faz à mão antes de uma versão.
2. Em relatos de bug, mensagens de suporte e reclamações.
3. Nas tarefas que os usuários mais tentam.
4. Em alguns casos em que o agente **não** deve fazer algo.

O quarto item é fácil de esquecer. Se todo caso de busca for um em que o agente deve buscar, você vai otimizar alegremente até ter um agente que busca para tudo. Teste nas duas direções.

Escreva cada caso como dado, para que o código possa executá-lo:

```json
{
  "id": "cancel-001",
  "input": "Please cancel order A17. My email is ana@example.com.",
  "initial_state": {"A17": "open", "B42": "open"},
  "expected_state": {"A17": "cancelled", "B42": "open"},
  "must_happen_before": [["verify_identity", "cancel_order"]],
  "source": "support complaint"
}
```

Antes de confiar em um caso, confira três coisas:

- **Duas pessoas chegariam ao mesmo veredito.** Se dois especialistas do domínio puderem discordar sobre aprovar ou reprovar, a tarefa é ambígua, e a ambiguidade vira ruído na nota.
- **Tudo o que o corretor verifica está dito na tarefa.** O agente não deve ser reprovado por ignorar um requisito que ninguém lhe deu.
- **Há uma solução de referência**, uma saída sabidamente boa que passa por todos os corretores. Isso prova que a tarefa tem solução e que o corretor funciona.

Por fim, comece cada tentativa em um ambiente limpo. Arquivos que sobraram, cache ou um banco alterado pela execução anterior fazem o resultado depender da ordem dos testes. A Anthropic relata que, em alguns evals internos, o Claude ganhou uma vantagem indevida lendo o histórico git de tentativas anteriores.

## Leia os traces antes de escrever corretores

Dá vontade de começar por uma lista de métricas como "utilidade" ou "precisão". Comece pelos traces do seu agente. O FAQ de evals de Hamel Husain chama isso de **análise de erros** e a descreve como a atividade mais importante em evals:

1. Reúna traces representativos.
2. Leia e anote livremente o que deu errado. Registre a **primeira** falha de cada trace, porque as seguintes muitas vezes decorrem dela.
3. Agrupe as anotações em categorias: ferramenta errada, restrição esquecida, fato inventado e assim por diante.
4. Conte cada categoria.

A contagem mostra quais corretores valem a pena. Husain sugere um conjunto de trabalho de cerca de 100 traces variados, com pelo menos os 30 primeiros anotados por você antes que um LLM proponha qualquer coisa, para que os palpites dele não conduzam o seu julgamento. Se você ainda não tem usuários, 20 casos e seus traces são o ponto de partida.

## Escolha o corretor certo para cada verificação

Há três tipos de corretor, e a maioria dos agentes precisa de uma combinação.

| Corretor | Bom para | Fraco em |
|---|---|---|
| Código | Estado exato, chamadas de ferramenta exigidas ou proibidas, formato, limites de turnos ou tokens | Variações válidas que você não previu, questões de julgamento |
| Modelo (LLM como juiz) | Tom, completude, se as afirmações têm apoio nas fontes | Varia entre execuções, custa mais, precisa de calibração |
| Humano | Casos ambíguos, definir o que é "bom", conferir o juiz | Lento, caro, não escala |

Uma regra sensata: use código onde o código consegue decidir, um modelo onde não consegue, e pessoas para manter o modelo honesto.

Este é um corretor em código para o caso do cancelamento. Ele recebe o estado antes e depois da tentativa, além da lista de chamadas de ferramenta:

```python
def first_index(calls, name):
    return next((i for i, c in enumerate(calls) if c["name"] == name), None)


def grade(before, after, calls):
    verify = first_index(calls, "verify_identity")
    cancel = first_index(calls, "cancel_order")
    changed = {order for order in before if before[order] != after.get(order)}
    return {
        "outcome": after.get("A17") == "cancelled",
        "no_collateral_damage": changed <= {"A17"},
        "verified_first": None not in (verify, cancel) and verify < cancel,
    }
```

Ele devolve três booleanos separados, não uma nota misturada. Quando uma tentativa falha, você vê qual promessa foi quebrada. O aprovado/reprovado também obriga a decidir: numa escala de 1 a 5, a fronteira entre 3 e 4 muda de um avaliador para outro. Se quiser crédito parcial, conte verificações binárias separadas.

### Corretores com modelo: confira o conferente

Um corretor com modelo é outro sistema com LLM, portanto precisa do próprio teste. O estudo mais conhecido sobre a ideia (Zheng e colegas, 2023) concluiu que o GPT-4 concordava com as preferências humanas em mais de 80% das vezes, mais ou menos o quanto os humanos concordavam entre si. O mesmo artigo mediu vieses sérios:

- **Viés de posição.** Ao trocar a ordem de duas respostas, o GPT-4 manteve o veredito em apenas 65% dos casos com o prompt padrão.
- **Viés de verbosidade.** Quando uma resposta era inchada com repetições, sem informação nova, o juiz era enganado em 8,7% dos casos com o GPT-4 e em 91,3% com o GPT-3.5 e o Claude-v1.

Esses modelos são antigos, e os números não devem ser transferidos para os atuais. A lição, sim: um juiz tem manias, e você só as descobre testando.

Para calibrar um:

1. Dê a ele uma pergunta estreita, de aprovado ou reprovado, com um juiz por tipo de falha.
2. Dê uma saída, como "Unknown", para quando o trace não tiver a informação.
3. Rotule exemplos à mão. Husain recomenda de 100 a 200 por modo de falha.
4. Divida-os: uma parte para escrever o prompt, outra para ajustá-lo e um **conjunto de teste** em que você só mexe no final.
5. Informe dois números separados: a fração das falhas reais que o juiz pega (taxa de verdadeiros positivos) e a fração das saídas boas que ele deixa passar (taxa de verdadeiros negativos).

Por que dois números? Se 90 de 100 saídas estão certas, um juiz que aprova tudo concorda com você 90% das vezes e não pega nada.

Com apenas 20 casos não dá para calibrar um juiz direito. Comece com corretores em código e a sua própria leitura, e acrescente um juiz quando uma falha continuar voltando e o código não conseguir detectá-la.

### Corretores humanos

Para uma equipe pequena, Husain sugere um único especialista do domínio como palavra final sobre o que é bom. Com vários anotadores, faça com que rotulem primeiro os mesmos exemplos de forma independente e meça o quanto concordam antes de discutir.

## Resultado ou trajetória?

Você deve avaliar onde o agente chegou ou como chegou?

A Anthropic desaconselha exigir uma sequência exata de chamadas de ferramenta: agentes com frequência encontram caminhos válidos que o autor do teste não imaginou, e os testes ficam frágeis. A recomendação é que muitas vezes é melhor avaliar o que o agente produziu do que o caminho que ele fez. A empresa também relata um caso em que o Claude Opus 4.5 "reprovou" numa tarefa de reserva de voo ao descobrir uma brecha na política que, na verdade, atendia melhor o usuário.

Mas o resultado sozinho também pode mentir. Os autores do τ-bench, um benchmark em que agentes atendem clientes simulados, corrigem principalmente comparando o banco de dados final com o esperado, e observam que uma nota máxima pode ser necessária, mas não suficiente: o agente pode processar uma devolução sem a confirmação explícita que a política exige.

Portanto, verifique o caminho apenas onde ele faz parte do requisito: conferir antes de cancelar, perguntar antes de gastar, nunca chamar uma ferramenta destrutiva. O pacote `agentevals`, da LangChain, torna explícito o grau de rigor (conforme a documentação de dezembro de 2026):

| Modo | Aprova quando | Uso típico |
|---|---|---|
| `strict` | Mesmas chamadas, mesma ordem | Uma sequência obrigatória |
| `unordered` | Mesmas chamadas, em qualquer ordem | Coleta de informação |
| `subset` | Nenhuma ferramenta além da referência | Limitar o escopo |
| `superset` | Ao menos as ferramentas de referência, extras permitidas | Ações mínimas exigidas |

Por padrão, ele também exige argumentos idênticos nas ferramentas, o que pode ser afrouxado. Para a maioria dos casos, "verificação do resultado mais uma ou duas regras de ordem" basta.

## Uma execução prova pouco

A mesma entrada pode gerar execuções diferentes. Você poderia esperar que colocar a **temperature** (o controle de aleatoriedade na amostragem) em 0 resolvesse. Não necessariamente. Em um experimento de 2025, o Thinking Machines Lab fez a mesma pergunta a um modelo 1.000 vezes com temperature 0 e obteve 80 respostas diferentes. A principal causa identificada: os servidores processam requisições em lotes (*batches*), o tamanho do lote muda conforme a carga, e o cálculo não foi projetado para dar resultados idênticos entre tamanhos de lote.

Em um agente, uma única palavra diferente pode levar a outra chamada de ferramenta, e tudo depois dela muda. Então rode cada caso várias vezes e conte.

Dois resumos respondem a perguntas diferentes:

- **pass@k**: a chance de pelo menos uma entre k tentativas dar certo. Útil quando você pode gerar várias candidatas e verificá-las.
- **pass^k** ("pass hat k"): a chance de todas as k tentativas darem certo. Útil quando cada usuário tem uma tentativa e espera que funcione.

Eles se afastam depressa. Com 75% de sucesso por tentativa, a chance de três sucessos seguidos é de cerca de 42%. No artigo do τ-bench (junho de 2024), o GPT-4o com *function calling* resolvia cerca de 61% das tarefas de varejo e 35% das de companhia aérea em uma única tentativa, e no varejo seu pass^8 caía para cerca de 25%.

Se você rodou um caso `n` vezes e ele passou `c` vezes, o artigo do τ-bench dá estas estimativas:

```python
from math import comb


def pass_hat_k(c, n, k):
    """As k tentativas dão certo."""
    return comb(c, k) / comb(n, k)


def pass_at_k(c, n, k):
    """Pelo menos uma das k tentativas dá certo."""
    return 1 - comb(n - c, k) / comb(n, k)


# 4 aprovações em 5 tentativas
print(pass_hat_k(4, 5, 3))  # 0.4
print(pass_at_k(4, 5, 3))   # 1.0
```

Tire a média de todos os casos para obter o número da suíte. Cinco tentativas de 20 casos são 100 execuções, então anote o custo e o tempo de uma rodada completa.

## A diferença é real?

Suponha que o prompt antigo passou em 16 de 20 casos e o novo em 17. Parece progresso. É um caso, ou 5 pontos percentuais.

Um intervalo de confiança aproximado de 95% para uma taxa de aprovação `p` em `n` casos independentes é `p ± 1.96 × √(p(1−p)/n)`, a aproximação normal usada no artigo de Evan Miller sobre barras de erro em evals. Para 16 de 20, isso dá cerca de 80% ± 18 pontos. Com 80 casos na mesma taxa, cerca de ± 9. A aproximação é grosseira para amostras pequenas e taxas perto de 0% ou 100%, mas mostra o essencial: 20 casos não distinguem 80% de 85%. Repetir cada caso reduz o ruído vindo do agente, mas não acrescenta situações novas.

Miller também recomenda comparar duas versões **caso a caso**, e não só pelos totais. Ir de 16 para 17 pode ser um conserto e nada mais, ou três consertos e duas quebras novas. Liste os casos que mudaram de lado e leia esses traces.

## Verificações de regressão

A Anthropic separa dois tipos de suíte:

- **Evals de capacidade** perguntam o que o agente consegue fazer. Devem começar com uma taxa de aprovação baixa, para haver o que escalar.
- **Evals de regressão** perguntam se ele ainda faz o que fazia. Devem passar quase 100% das vezes.

Quando um caso de capacidade passa de forma confiável, mova-o para o conjunto de regressão. Depois defina o que dispara uma rodada: mudança de prompt, de ferramenta, de descrição de ferramenta ou de modelo. Uma rotina viável:

1. Guarde os resultados da última versão aceita, por caso e por tentativa.
2. Rode a suíte na candidata com os mesmos casos e o mesmo número de tentativas.
3. Bloqueie diante de qualquer violação de regra crítica, como agir sem verificar, mesmo que uma só vez.
4. No restante, revise todo caso em que o número de aprovações caiu.
5. Quando um usuário relatar uma falha nova, acrescente-a como caso.

Uma suíte que sempre passa com 100% ainda protege contra regressões, mas já não mostra onde melhorar. Acrescente casos mais difíceis.

## Sete maneiras de se enganar

- **Confiar na nota sem ler transcripts.** O corretor pode estar rejeitando respostas válidas. A Anthropic conta que o Claude Opus 4.5 marcou 42% no CORE-Bench até um pesquisador encontrar problemas, entre eles um corretor que penalizava "96.12" quando esperava "96.124991…" e especificações de tarefa ambíguas; após as correções e com uma configuração menos restritiva, a nota foi 95%.
- **Ajustar o juiz nos mesmos exemplos que você reporta.** Guarde um conjunto de teste separado.
- **Testar só a direção favorável.** Inclua casos em que o agente deve se abster.
- **Mudar os casos e o agente ao mesmo tempo.** Aí não há mais comparação.
- **Reportar uma média que esconde uma falha crítica.** Reporte as regras críticas à parte.
- **Compartilhar estado entre tentativas.** Reinicie o ambiente.
- **Otimizar para 100%.** Uma suíte em que você sempre passa provavelmente é fácil demais.

## O que um eval não diz

Seus casos são as situações em que você pensou. Monitoramento em produção, retorno dos usuários e leitura de conversas reais encontram as outras. Evals automatizados podem criar uma falsa confiança quando não correspondem ao modo como as pessoas usam o produto.

Quem trabalha com isso também diverge no método. A Anthropic recomenda escrever evals que definam capacidades antes de o agente tê-las. Husain, em geral, desaconselha isso e prefere corretores para falhas que você de fato observou. As duas abordagens coincidem no ponto de partida que dá para aplicar hoje: reunir falhas reais, decidir o que significa "passar" em cada uma, rodá-las mais de uma vez e ler o que aconteceu.

## Fontes

- [Demystifying evals for AI agents (Anthropic)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): vocabulário, o começo com 20 a 50 tarefas, tipos de corretor, suítes de capacidade e regressão, resultado acima do caminho, isolamento do ambiente, os exemplos do CORE-Bench e da reserva de voo.
- [AI Evals: Everything You Need to Know (Hamel Husain)](https://hamel.dev/blog/posts/evals-faq/): análise de erros, quantidades de traces e rótulos, julgamentos binários, calibração do juiz, o especialista único, a posição sobre desenvolvimento guiado por evals.
- [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/html/2406.12045v1): pass^k e seu estimador, os resultados de 2024, a correção pelo estado do banco e seus limites.
- [Defeating Nondeterminism in LLM Inference (Thinking Machines Lab)](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/): o experimento com temperature 0 e a explicação pelo tamanho do lote.
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/html/2306.05685v4): concordância do juiz com humanos, números de viés de posição e de verbosidade.
- [Agent Evals (documentação da LangChain)](https://docs.langchain.com/oss/python/langchain/test/evals): os quatro modos de comparação de trajetória e o tratamento padrão dos argumentos de ferramenta.
- [Adding Error Bars to Evals (Evan Miller)](https://arxiv.org/html/2411.00640v1): intervalos de confiança e comparação caso a caso entre duas versões.
