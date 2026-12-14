Seu agente leu quarenta arquivos, rodou os testes duas vezes e colou três logs enormes no próprio histórico. As respostas começam a piorar. A saída óbvia é passar partes do trabalho para ajudantes. Às vezes funciona muito bem. Outras vezes você paga várias vezes mais por um resultado em que as peças não se encaixam.

Antes, alguns termos. Um **agente** é um modelo de linguagem que usa ferramentas em ciclo até concluir uma tarefa. A **janela de contexto** é tudo o que ele enxerga de uma vez: instruções, conversa, resultados de ferramentas. **Token** é a unidade em que o texto é medido e cobrado. Um **subagent** é um segundo agente que o primeiro (muitas vezes chamado de **orquestrador**) inicia para uma parte do trabalho, com janela de contexto própria, e que normalmente devolve só um relatório final. Um **sistema multiagente** é qualquer desenho feito com vários deles.

## A discordância e em que pé ela está

Em junho de 2025, dois textos de engenharia saíram com um dia de diferença e conselhos aparentemente opostos.

A Anthropic descreveu o [sistema multiagente por trás da função Research](https://www.anthropic.com/research/multi-agent-research-system): um agente líder planeja e depois inicia vários subagents que pesquisam em paralelo. Na avaliação interna de pesquisa da Anthropic, o Claude Opus 4 coordenando subagents Claude Sonnet 4 superou um Opus 4 sozinho em 90,2%.

A Cognition, empresa do agente de programação Devin, publicou [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents) (não construa sistemas multiagente). O argumento se apoia em dois princípios: compartilhe o contexto, incluindo o rastro completo do que foi feito, e lembre que ações carregam decisões implícitas, de modo que dois agentes agindo separados vão tomar decisões conflitantes. O exemplo: peça a dois subagents um clone de Flappy Bird, um fazendo o cenário e o outro o pássaro, e você pode receber dois estilos visuais que não combinam.

As duas posições são mais próximas do que os títulos sugerem. Harrison Chase, da LangChain, [observou](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems) que pesquisa é sobretudo leitura, que programar envolve muita escrita, e que leitura se paraleliza muito melhor do que escrita. O próprio texto da Anthropic dizia que domínios em que todos os agentes precisam do mesmo contexto, ou com muitas dependências entre eles, não eram um bom caso, e citava a maior parte das tarefas de código como exemplo.

Em abril de 2026, a Cognition [voltou ao assunto](https://cognition.com/blog/multi-agents-working). Continua considerando uma má aposta os enxames de agentes escrevendo em paralelo, mas relata padrões que funcionam em produção, todos com o mesmo formato: vários agentes contribuem com inteligência, enquanto **a escrita continua em uma única linha**. Ou seja, só um agente altera as coisas.

Depois, em outubro de 2026, a Anthropic publicou um texto sobre [trazer subagents de volta para o loop principal](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop). Em várias implantações corporativas, segundo o relato, um único agente com skills (instruções carregadas só quando necessárias) muitas vezes superou desenhos com subagents em qualidade, com frequência com menor custo e latência. É o relato de um fornecedor sobre o trabalho com seus clientes, sem os dados por trás, mas a direção é clara: ninguém sério está dizendo "divida sempre". A pergunta é qual divisão, para qual tarefa.

## Quando dividir ajuda

### Manter o ruído fora do contexto principal

É o motivo mais confiável. Rodar uma suíte de testes, vasculhar um código ou ler documentação gera muito texto que você nunca mais vai olhar. O subagent lê tudo e devolve um parágrafo.

A [documentação do Claude Code](https://code.claude.com/docs/en/sub-agents) resume em uma regra prática: use um subagent quando uma tarefa lateral for inundar a conversa principal com material que você não vai consultar de novo. O [guia da Anthropic sobre sistemas multiagente](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them) acrescenta que o isolamento compensa mais quando a subtarefa produz um volume grande de conteúdo quase todo irrelevante (ele sugere mais de 1.000 tokens) e você consegue dizer com clareza o que deve ser extraído.

### Cobrir direções independentes ao mesmo tempo

Se uma pergunta se divide em partes que não dependem umas das outras, subagents em paralelo podem atacá-las simultaneamente, cada um com uma janela inteira. O exemplo da Anthropic foi encontrar todos os membros dos conselhos das empresas de Tecnologia da Informação do S&P 500: o sistema multiagente dividiu a lista e achou as respostas, enquanto o agente único falhou com buscas lentas em sequência.

Cuidado com o ganho que você espera. A mesma equipe relata que rodar subagents e ferramentas em paralelo, em vez de um depois do outro, reduziu o tempo de pesquisa em até 90% em consultas complexas. Mas o guia posterior da Anthropic avisa que, em comparação com um agente único, sistemas multiagente muitas vezes demoram mais no total, porque fazem muito mais trabalho. Ele descreve o principal benefício como abrangência, não velocidade.

### Um segundo par de olhos com o contexto limpo

Um revisor que não escreveu o código não carrega as suposições do autor nem horas de histórico acumulado. A Cognition diz que seu agente de revisão encontra em média dois bugs por pull request, cerca de 58% deles graves, em código escrito pelo Devin, e que funciona melhor quando os dois agentes não compartilham contexto antes. O autor ainda precisa filtrar os achados com o que sabe sobre as instruções do usuário, senão os dois podem entrar em loop ou sair do escopo. São números da própria empresa sobre o próprio produto.

A verificação tem uma fraqueza conhecida: o verificador roda um ou dois testes, vê passar e declara sucesso. A Anthropic chama isso de problema da vitória antecipada e recomenda critérios concretos, como rodar a suíte completa, além de testes com entradas que deveriam falhar.

### Separar ferramentas e instruções

Um subagent pode ter menos ferramentas, permissões restritas, outro modelo ou um system prompt que entraria em conflito com o principal. Um pesquisador somente leitura, que não consegue editar arquivos, é uma garantia de segurança de verdade. Mas, antes de dividir só porque há ferramentas demais, veja se carregar as definições de ferramentas sob demanda resolve o problema.

## Quando atrapalha

### Decisões tomadas em salas separadas

Um subagent começa, por padrão, sabendo muito pouco. No Claude Code, um subagent novo não vê o histórico da conversa nem os arquivos que o agente principal já leu. No [Deep Agents](https://docs.langchain.com/oss/python/deepagents/subagents), da LangChain, um subagent isolado vê apenas a descrição da tarefa. Toda escolha que não foi escrita nessa descrição será feita de novo, talvez de outro jeito.

Dividir por cargo piora a situação: um agente planeja, outro implementa, um terceiro testa. Cada passagem perde informação. A Anthropic compara com a brincadeira do telefone sem fio e relata um experimento com esse tipo de divisão por papéis em que os subagents gastaram mais tokens coordenando do que trabalhando. O conselho é dividir por **contexto**, não por tipo de trabalho: o agente que escreve uma funcionalidade também deve escrever os testes dela.

### Falhas que vêm do próprio desenho

O artigo [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) analisou mais de 1.600 rastros de execução de sete frameworks open source e definiu 14 modos de falha em três grupos: desenho do sistema, desalinhamento entre agentes e verificação da tarefa. As taxas de falha nesses sistemas foram de 41% a 86,7%.

Alguns dos modos mais frequentes são bem prosaicos:

| Modo de falha | Parcela das falhas observadas |
|---|---|
| Repetir passos já feitos | 15,7% |
| O raciocínio diz uma coisa, a ação faz outra | 13,2% |
| Não perceber que a tarefa acabou | 12,4% |
| Ignorar a especificação da tarefa | 11,8% |
| Verificação incorreta | 9,1% |
| Verificação ausente ou incompleta | 8,2% |
| Não pedir esclarecimento | 6,8% |

Os sistemas estudados rodavam principalmente em modelos da classe GPT-4 e Claude 3, então não leia as taxas como previsão para o seu caso. A lista continua sendo um bom checklist de revisão. Um desenho melhor ajudou, mas não resolveu tudo: em um dos estudos de caso, especificar melhor os papéis aumentou o sucesso em 9,4%, e os autores dizem que as taxas de conclusão continuaram baixas depois das correções.

### Comparações controladas

[Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3), de pesquisadores do Google e do MIT, comparou um agente único com quatro arranjos multiagente em 260 configurações, com os mesmos prompts e ferramentas. O resultado dependeu muito da tarefa:

- Em uma tarefa de análise financeira que podia ser decomposta, o melhor desenho coordenado melhorou o desempenho em 80,8% em relação ao agente único.
- Em planejamento sequencial, todas as variantes multiagente foram piores, entre 39% e 70%.
- Acrescentar agentes tendeu a deixar de compensar quando o agente único já passava de cerca de 45% de acerto.
- Com agentes trabalhando de forma independente, sem ninguém conferir, os erros foram amplificados 17,2 vezes; com um orquestrador central revisando os resultados, 4,4 vezes.

O número de 45% vem dos benchmarks e do modelo de regressão deles, que explica só parte da variação. Encare como um aviso para medir primeiro o seu agente único, não como uma constante.

Um segundo estudo, [de Dat Tran e Douwe Kiela](https://arxiv.org/html/2604.02460v2), pergunta o que acontece quando os dois desenhos recebem o mesmo orçamento de raciocínio. Em perguntas factuais de várias etapas, um agente único empatou ou superou cinco desenhos multiagente. O pipeline multiagente passou à frente quando o contexto dado ao modelo estava muito corrompido. Os autores sugerem que boa parte dos ganhos multiagente relatados vem de computação extra. As tarefas deles não envolviam ferramentas nem sessões longas, portanto isso não encerra a questão para agentes de pesquisa ou de código.

Essa objeção merece ser lida ao lado da análise da própria Anthropic: no benchmark de navegação BrowseComp, o consumo de tokens sozinho explicou 80% da variação de desempenho. Parte do que os subagents compram é simplesmente a licença para gastar mais.

## Quanto custa

Os números abaixo usam bases de comparação diferentes, então não some nem compare diretamente.

| Fonte | Achado | Comparado com |
|---|---|---|
| Anthropic, junho de 2025 | Agentes usam cerca de 4× os tokens | Uma interação de chat |
| Anthropic, junho de 2025 | Sistemas multiagente usam cerca de 15× | Uma interação de chat |
| Guia multiagente da Anthropic | De 3× a 10× mais tokens | Um agente único em tarefas equivalentes |
| Estudo de escala | De 58% a 515% de sobrecarga de coordenação, conforme o arranjo | Um agente único |

A sobrecarga vem de repetir contexto para cada agente, das mensagens entre eles e do resumo dos resultados. Há também custos que nenhuma tabela mostra: mais prompts para manter, mais pontos de falha e depuração mais difícil. E os relatórios dos subagents não saem de graça para o agente principal: muitos relatórios detalhados podem encher justamente o contexto que você queria proteger.

Por isso, meça **tokens e segundos por tarefa concluída com sucesso**, não por chamada. Um desenho que custa cinco vezes mais é aceitável se a tarefa vale isso e um agente único não dá conta, e é desperdício no resto dos casos.

## Como escrever o pedido de delegação

Muitas vezes o pedido é a única coisa que o subagent sabe. Os primeiros protótipos de pesquisa da Anthropic usavam instruções curtas como "pesquise a escassez de semicondutores". Um subagent foi estudar a crise de chips automotivos de 2021, enquanto outros dois repetiam o trabalho um do outro sobre as cadeias de suprimento de 2025.

Um bom pedido responde a estas perguntas:

1. **Objetivo e propósito.** O que deve ser encontrado ou feito, e para que a resposta vai servir?
2. **O que já se sabe.** Fatos estabelecidos, decisões tomadas, caminhos já tentados sem sucesso.
3. **Limites.** O que está fora do escopo, o que outros estão cobrindo, o que não pode ser modificado.
4. **Ferramentas e fontes.** Onde procurar e em que confiar.
5. **Esforço.** Um orçamento aproximado e uma condição de parada. Os prompts de pesquisa da Anthropic sugerem, por exemplo, um agente com 3 a 10 chamadas de ferramenta para buscar um fato simples e 2 a 4 subagents com 10 a 15 chamadas cada para comparações diretas.
6. **Saída.** Formato e tamanho. Os exemplos do Deep Agents pedem resumos com menos de 300 ou 500 palavras, sem dados brutos.
7. **Incerteza.** O que fazer quando algo falta ou está ambíguo.

Um exemplo ilustrativo:

```text
Objetivo: descobrir por que a exportação estoura o tempo limite em contas grandes.
Vou usar sua resposta para decidir entre mudar a consulta e adicionar paginação.

Já se sabe:
- O timeout só acontece acima de umas 10.000 linhas.
- A rede e o timeout do cliente já foram descartados. Não verifique de novo.

Escopo: leia o módulo de exportação e as consultas que ele chama. Não edite nenhum arquivo.
Outro agente está revisando o frontend; ignore essa parte.

Pare quando puder apontar uma causa com evidência, ou depois de 15 chamadas de ferramenta.

Relate, em menos de 300 palavras:
- a causa mais provável, com arquivo e linha
- o que você verificou e o que apenas deduziu
- qualquer coisa que contradiga os fatos acima
Se não encontrar a causa, diga isso. Não chute.
```

Dois detalhes importam. Pedir que se separe o verificado do deduzido dá ao orquestrador algo que ele pode conferir. E pedir as contradições dá ao subagent um jeito de avisar que o seu pedido está errado.

Não exagere na direção oposta e escreva um roteiro. A Cognition relata que agentes gerentes tendiam a ser prescritivos demais, o que sai pela culatra quando o gerente não conhece bem o código, e que eles presumiam que os agentes filhos compartilhavam seu estado. Seja firme no objetivo e nas restrições; prescreva passos só onde você já os verificou.

Quando o contexto de fundo é grande demais para resumir, algumas ferramentas oferecem o **fork**: um subagent que herda a conversa inteira. O Claude Code e o Deep Agents (em beta em dezembro de 2026) têm isso. Você abre mão do contexto limpo, mas para de perder informação na passagem. Por isso mesmo, um fork é um péssimo revisor independente.

## Como decidir

Siga a lista na ordem:

1. **Você já tentou um agente único com um bom prompt e boas ferramentas?** Se não, comece por aí e registre taxa de sucesso, custo e latência.
2. **Existe um problema específico e observado?** Contexto enchendo de saída irrelevante, partes independentes que poderiam rodar em paralelo, instruções conflitantes ou necessidade de revisão independente. Se você não consegue nomear, fique com um só.
3. **A parte pode ser feita sem o resto da conversa?** Se ela exige idas e vindas constantes, ou se planejar, implementar e testar dependem do mesmo conhecimento, mantenha junto.
4. **Ela só lê?** Boa candidata. Se vários agentes escreveriam na mesma coisa, redesenhe para que um só escreva.
5. **Dá para conferir o resultado?** Um arquivo e uma linha, um teste que passa, um link para a fonte. Um relatório que ninguém consegue verificar só empurra o erro um nível acima.
6. **A tarefa vale os tokens a mais?**

Erros comuns: dar um subagent para cada equipe ou assunto, de modo que a arquitetura copia o organograma; delegar uma consulta de um passo; abrir muitos agentes para uma pergunta simples; e repassar ao usuário as afirmações de um subagent sem conferir.

Depois, teste a mudança. A Anthropic viu que cerca de 20 consultas representativas do uso real bastavam para enxergar efeitos grandes no começo, e o texto posterior sugere que até 10 bons exemplos já servem de partida. Rode cada tarefa mais de uma vez: em um teste descrito ali, fundir dois agentes quebrou um processo em apenas uma de duas execuções. Compare quais tarefas mudaram de resultado, não só a média.

## O que ainda ninguém sabe

As evidências envelhecem rápido. Os modelos dos estudos de falha mais antigos já ficaram para trás, e tanto a Anthropic quanto a Cognition dizem que a fronteira se move conforme os modelos melhoram. Os estudos controlados cobrem um conjunto limitado de benchmarks; os relatos de fornecedores se baseiam nos próprios produtos e dados. Nenhuma regra publicada vai dizer qual é o número certo de agentes para a sua tarefa.

O que dá para levar é mais modesto e mais prático. Divida para manter o ruído fora, para cobrir frentes de fato independentes ou para ter um olhar novo. Mantenha decisões e escrita em um só lugar. Escreva o pedido como se o leitor não tivesse visto nada, porque por padrão ele não viu. E só mantenha o subagent se a sua própria avaliação mostrar que ele se paga.

## Fontes

- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system): o desenho com orquestrador, o resultado de 90,2%, os multiplicadores de tokens, as falhas de delegação, as regras de esforço e a avaliação com amostras pequenas.
- [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents): os dois princípios de contexto e o exemplo do Flappy Bird.
- [Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working): a escrita em uma única linha, os números do ciclo de revisão e os problemas com agentes gerentes.
- [How and when to build multi-agent systems](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems): a comparação entre tarefas de leitura e de escrita.
- [Building multi-agent systems: When and how to use them](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them): as três situações que justificam dividir, o consumo de 3 a 10 vezes mais tokens, a divisão por contexto e as armadilhas do verificador.
- [Building agents: When to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop): agente único com skills contra subagents e como testar uma fusão.
- [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657): a taxonomia de falhas, frequências, taxas de falha e intervenções.
- [Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3): a comparação controlada, os resultados por tarefa, a amplificação de erros e a sobrecarga.
- [Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets](https://arxiv.org/html/2604.02460v2): a comparação com orçamento igual e seus limites.
- [Create custom subagents, Claude Code Docs](https://code.claude.com/docs/en/sub-agents): o que um subagent recebe, quando usar um e os forks.
- [Subagents, documentação do Deep Agents](https://docs.langchain.com/oss/python/deepagents/subagents): isolamento de contexto, modo fork e formatos de retorno concisos.
