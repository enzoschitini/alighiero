Você faz uma pergunta a um modelo e a resposta vem limpa, específica e segura. Tem uma data, um nome, um percentual, talvez uma referência com volume e página. Só pelo texto, não há como saber quais partes são verdadeiras. A frase errada tem exatamente a mesma cara da certa.

Esse é o problema prático. Este artigo explica por que isso acontece, o que já custou a quem confiou, o que reduz a taxa de erro e como conferir uma resposta antes de agir com base nela.

## O que chamamos de "alucinação"

A definição da OpenAI é curta: alucinações são afirmações plausíveis, mas falsas, geradas por modelos de linguagem. Modelo de linguagem é o programa por trás de assistentes como ChatGPT, Claude ou Gemini, treinado para continuar textos.

Na prática, vale separar quatro falhas, porque cada uma se pega de um jeito:

- **Fato inventado.** Uma data, um número ou um título simplesmente errado.
- **Fonte inventada.** Um artigo, um processo ou uma citação que não existe.
- **Fonte real que não diz aquilo.** O link abre, mas o conteúdo não sustenta a afirmação. Pesquisadores de Stanford chamam isso de "misgrounded" (mal fundamentado).
- **Contradição com o seu próprio material.** Você colou um documento e o resumo diz algo que o documento não diz.

A terceira é a mais traiçoeira. Quem vê uma citação tende a parar de conferir, e uma citação real passa em uma olhada rápida.

## Por que os modelos fazem isso

Um artigo de 2025 de pesquisadores da OpenAI e da Georgia Tech, "Why Language Models Hallucinate", aponta duas causas que vale entender, porque mudam a forma de usar essas ferramentas.

### Alguns fatos não seguem padrão

Primeiro o modelo aprende prevendo a próxima palavra em uma quantidade enorme de texto. Ortografia e pontuação seguem padrões regulares, então ele acerta. O aniversário de alguém não segue padrão nenhum: ou você viu vezes suficientes, ou não.

Os autores dão uma regra aproximada para esse caso. Se 20% dos fatos sobre aniversários aparecem exatamente uma vez no texto de treinamento, é de esperar que um modelo base (antes de qualquer ajuste posterior) alucine em pelo menos 20% das perguntas sobre aniversários. A lição para quem usa: quanto mais obscuro e arbitrário o detalhe, menos você deve confiar.

O exemplo do próprio artigo é revelador. Perguntado sobre o aniversário de um dos autores, e instruído a responder só se soubesse, um modelo aberto muito usado deu três datas diferentes em três tentativas, todas erradas.

### Chutar foi recompensado

Depois dessa primeira etapa, os modelos são ajustados e então avaliados em benchmarks, testes padronizados usados para ranqueá-los. A maioria conta só os acertos. Com essa regra, um chute pode valer um ponto e "não sei" não vale nada, como em uma prova de múltipla escolha sem desconto por erro.

A OpenAI ilustrou isso em setembro de 2025 com números de um conjunto de perguntas factuais chamado SimpleQA:

| Métrica | gpt-5-thinking-mini | o4-mini |
| --- | --- | --- |
| Não respondeu | 52% | 1% |
| Respostas certas | 22% | 24% |
| Respostas erradas | 26% | 75% |

O modelo mais antigo ganha em acerto por dois pontos e erra quase três vezes mais. Um ranking que mostra só a taxa de acerto esconde isso.

O mesmo artigo rejeita a ideia de que alucinar é inevitável, porque um modelo pode se recusar a responder. Também diz que a taxa de acerto nunca chegará a 100%, já que algumas perguntas reais não têm como ser respondidas. O objetivo realista, portanto, é um modelo que avisa quando não sabe, e hoje não dá para contar que ele fará isso.

## O que já custou

### Petições judiciais

No caso *Mata v. Avianca*, um tribunal federal de Nova York puniu dois advogados e o escritório deles em junho de 2023. Eles haviam apresentado decisões judiciais inexistentes, com trechos e citações falsos, produzidos pelo ChatGPT, e continuaram a defendê-las depois que o tribunal questionou sua existência. A multa foi de US$ 5.000, além de cartas ao cliente e aos juízes falsamente apontados como autores.

Um detalhe merece atenção. Quando o advogado perguntou ao ChatGPT se um dos casos era real, ele respondeu que o caso "does indeed exist" (de fato existe) e podia ser encontrado nas bases jurídicas usuais. Pedir ao modelo que confirme a si mesmo não é verificação.

O tribunal também escreveu que não há nada de impróprio, em si, em usar uma ferramenta de IA confiável como apoio. A falha foi não conferir.

Não foi um episódio isolado. Uma base pública mantida pelo pesquisador Damien Charlotin, que acompanha decisões judiciais envolvendo material alucinado por IA, listava 2.420 casos quando consultada em 14 de dezembro de 2026.

### O chatbot de uma empresa

Em novembro de 2022, Jake Moffatt perguntou a um chatbot no site da Air Canada sobre tarifas de luto. O chatbot disse que ele podia pedir o desconto depois de viajar. A página de política da própria companhia dizia o contrário. Em fevereiro de 2024, o Civil Resolution Tribunal da Colúmbia Britânica considerou a companhia responsável por informação enganosa prestada com negligência e mandou pagar C$ 812,02, com juros e custas.

A Air Canada havia alegado que não respondia pelo que o chatbot dizia. O tribunal respondeu que o chatbot fazia parte do site e que o cliente não precisa conferir uma parte do site contra outra. A decisão não informa que tecnologia o chatbot usava, então não a leia como um julgamento sobre modelos de linguagem em particular. Leia assim: o que a sua interface diz ao cliente, foi você que disse.

### Um relatório para o governo

Em 2025, a Deloitte entregou ao Department of Employment and Workplace Relations da Austrália uma revisão de cerca de A$ 440.000. Depois da publicação apareceram erros, entre eles referências a estudos que não existem e um trecho inventado de uma decisão judicial. Uma versão revisada informou que uma cadeia de ferramentas de IA generativa baseada no Azure OpenAI GPT-4o tinha sido usada em parte do trabalho, e a Deloitte devolveu mais de A$ 97.000.

Para ser preciso: a Deloitte não declarou que a IA causou os erros, e o departamento disse que as recomendações não mudaram. A lição vale de qualquer forma. Referências que ninguém abriu chegaram a um cliente do governo.

### Respostas sobre notícias

Em outubro de 2025, a União Europeia de Radiodifusão (EBU) e a BBC publicaram um estudo em que jornalistas de 22 organizações de mídia pública avaliaram mais de 3.000 respostas do ChatGPT, do Copilot, do Gemini e do Perplexity, em 14 idiomas. 45% tinham pelo menos um problema significativo, 31% tinham problemas sérios de fontes e um quinto tinha erros graves de exatidão, incluindo informação inventada ou desatualizada. Os números descrevem os produtos testados naquele momento, em perguntas sobre notícias.

## O que reduz os erros, e o que sobra

### Dar documentos ao modelo

RAG (retrieval-augmented generation) significa que o sistema primeiro busca em um conjunto de documentos e depois pede ao modelo que responda com base no que encontrou. Ajuda. Não resolve.

Uma equipe de Stanford testou ferramentas comerciais de pesquisa jurídica construídas assim, em um estudo publicado no *Journal of Empirical Legal Studies* (aceito em março de 2025):

| Sistema | Respostas alucinadas | Respostas incompletas |
| --- | --- | --- |
| Lexis+ AI | 17% | 18% |
| Westlaw AI-Assisted Research | 33% | 25% |
| Ask Practical Law AI | 17% | 63% |
| GPT-4 (sem base jurídica) | 43% | 8% |

As ferramentas especializadas foram melhor que o chatbot genérico e ainda assim alucinaram em 17% a 33% dos casos, apesar da propaganda dos fornecedores sobre eliminar o problema. Repare também na segunda coluna: uma ferramenta pode parecer mais segura porque responde menos. Esses números são das versões testadas, não dos produtos de hoje.

### Mudar o pedido

A documentação da Anthropic para o Claude recomenda técnicas que não custam nada:

- Dar ao modelo permissão explícita para dizer que não sabe.
- Em documentos longos, pedir primeiro a extração de trechos literais e responder só a partir deles.
- Pedir um trecho de apoio para cada afirmação e a retirada das afirmações sem apoio.
- Rodar o mesmo prompt várias vezes e comparar; divergência é sinal de alerta.

O artigo da OpenAI acrescenta outra: declarar quanta certeza o modelo precisa ter. Por exemplo, dizer que resposta errada é penalizada e "não sei" não é. A proposta é para avaliações; como hábito nos seus prompts é razoável, mas não presuma que o modelo vai cumpri-la à risca.

Um ponto de partida:

```text
Responda usando apenas o documento abaixo.
Para cada afirmação, cite palavra por palavra a frase que a sustenta.
Se o documento não tiver a resposta, escreva "não está no documento".
Uma resposta errada é pior do que nenhuma resposta.
```

O modelo também pode citar errado. O trecho é útil porque você pode procurá-lo no documento e ver em segundos se está lá.

### Perguntar mais de uma vez

Um artigo de 2024 na *Nature* mediu essa ideia com cuidado. Os autores geram várias respostas para a mesma pergunta, agrupam as que significam a mesma coisa e calculam o quanto os significados se espalham (chamam isso de entropia semântica). Respostas espalhadas sugerem que o modelo está inventando. Nos testes, o método separou respostas erradas das certas bem melhor do que as alternativas mais simples comparadas: 0,790 contra 0,691 de uma versão ingênua, em uma escala em que 0,5 é cara ou coroa e 1 é perfeito.

Os autores declaram o limite sem rodeios: isso não garante veracidade, porque não ajuda quando o modelo erra de forma consistente, por exemplo depois de aprender um equívoco comum. Divergência é indício de problema. Concordância não é indício de verdade.

## Uma rotina de verificação

Não dá para conferir tudo, então comece pelo que está em jogo. Pergunte: se isto estiver errado, o que acontece, e dá para desfazer? Um brainstorming não precisa de checagem. Uma dosagem, uma cláusula de contrato, um número de um relatório ou um comando que apaga arquivos precisam.

Para o que importa, faça assim:

1. **Separe a resposta em afirmações.** Marque todo nome, número, data, citação, referência e "estudos mostram". É isso que você confere, não as frases fluentes em volta.
2. **Abra cada fonte.** Não o título, não a prévia. Se não abre ou não se encontra, trate a afirmação como sem apoio.
3. **Procure a afirmação dentro dela.** A fonte diz isso, sobre esse período, esse lugar e esse grupo? É este passo que pega a citação mal fundamentada.
4. **Saia da página e olhe em outro lugar.** O método SIFT, de Mike Caulfield, especialista em letramento digital, resume bem: pare, investigue a fonte, encontre uma cobertura melhor e rastreie afirmações e citações até o contexto original. Duas páginas que copiam o mesmo texto valem por uma.
5. **Vá ao original.** A decisão do tribunal, a documentação oficial, o artigo científico, o instituto de estatística. O resumo de um resumo perde as condições.
6. **Refaça o que dá para refazer.** Recalcule o percentual. Rode o código. Teste o comando em uma cópia.
7. **Anote o que não conseguiu confirmar.** Corte, ou marque como não verificado para quem for ler depois.

| Tipo de afirmação | Como conferir | Sinal de alerta |
| --- | --- | --- |
| Citação ou referência | Localize em uma biblioteca ou base oficial | Parece perfeita, mas a busca não acha nada |
| Frase entre aspas | Busque as palavras exatas no original | Só aparece na resposta do modelo |
| Número | Rastreie até quem mediu, e quando | Sem data, sem amostra, sem método |
| Lei, preço, versão | Página oficial, com a data de hoje | "Atualmente" sem data |
| Resumo do seu arquivo | Procure cada ponto no arquivo | Detalhe que você não lembra de ter lido |
| Código ou chamada de API | Documentação oficial, depois execução | Uma função que seria conveniente demais |

Um hábito economiza tempo: confira primeiro a afirmação da qual a sua decisão depende. Se ela cair, o resto talvez nem importe.

## Se você constrói software com um modelo

A rotina acima é manual. Em um produto, leve o máximo dela para dentro do sistema:

- Mostre as fontes ao lado da resposta e faça com que abram no trecho relevante.
- Confira automaticamente se cada trecho citado existe no documento recuperado e se cada link responde. São verificações de texto e de rede que dispensam modelo.
- Trate "não tenho essa informação" como um resultado correto e não o penalize nos seus testes.
- Meça respostas erradas e recusas separadamente, como na tabela do SimpleQA. Um único número de acerto esconde a troca.
- Coloque uma pessoa antes de qualquer passo caro ou impossível de reverter.

## Erros comuns

- **Perguntar "tem certeza?".** Você recebe outra resposta gerada, como no caso *Avianca*.
- **Confiar na citação porque ela existe.** Existir e sustentar são verificações diferentes.
- **Conferir com um segundo chatbot e parar aí.** Ele pode dar pistas, mas concordância entre modelos não é fonte primária.
- **Relaxar porque as últimas dez respostas estavam certas.** Fatos comuns e fatos obscuros têm chances diferentes.
- **Ler tom seguro como certeza.** Uma resposta errada pode vir com a mesma firmeza de uma certa.

## O que ainda não sabemos

Os números deste artigo vêm de modelos, produtos e datas específicos, e os fornecedores informam que os modelos mais novos alucinam menos. Nenhum desses dados diz qual é a taxa de erro da ferramenta que você usa hoje, nas suas perguntas. Para saber, pegue vinte ou trinta perguntas do seu trabalho cujas respostas você já conhece, inclua algumas sem resposta e conte o que volta.

O que não muda é a divisão do trabalho. Um modelo pode rascunhar, buscar, comparar e sugerir onde olhar. Afirmar que algo é verdade, com o seu nome embaixo, continua sendo tarefa sua.

## Fontes

- [Why Language Models Hallucinate (arXiv 2509.04664)](https://arxiv.org/html/2509.04664v1): causas estatísticas, a regra dos 20% nos aniversários, o exemplo das datas inventadas, inevitabilidade e nível de confiança exigido.
- [Why language models hallucinate (OpenAI)](https://openai.com/index/why-language-models-hallucinate/): definição, incentivos da pontuação e a tabela do SimpleQA.
- [Mata v. Avianca, decisão sobre as sanções (CourtListener)](https://www.courtlistener.com/docket/63107798/54/mata-v-avianca-inc/): decisões falsas, a confirmação dada pelo ChatGPT, a multa de US$ 5.000.
- [AI Hallucination Cases Database (Damien Charlotin)](https://www.damiencharlotin.com/hallucinations/): número de decisões judiciais registradas em 14 de dezembro de 2026.
- [Moffatt v. Air Canada, 2024 BCCRT 149 (Civil Resolution Tribunal)](https://decisions.civilresolutionbc.ca/crt/crtd/en/item/525448/index.do): a orientação do chatbot, a responsabilidade e os valores.
- [Deloitte to pay money back to Albanese government (The Guardian)](https://www.theguardian.com/australia-news/2025/oct/06/deloitte-to-pay-money-back-to-albanese-government-after-using-ai-in-440000-report): os erros, a informação sobre o uso de IA e o que disseram a Deloitte e o departamento.
- [Deloitte refunds over $60K for report with AI errors (CFO Dive)](https://www.cfodive.com/news/deloitte-refunds-60k-report-ai-errors-australian-government-accounting/803321/): valor do contrato e quantia devolvida.
- [News Integrity in AI Assistants (EBU)](https://www.ebu.ch/research/open/report/news-integrity-in-ai-assistants): escopo e resultados do estudo sobre notícias.
- [Global study on news integrity in AI assistants (NPR)](https://www.npr.org/sections/npr-extra/2025/10/21/g-s1-94424/global-study-on-news-integrity-in-ai-assistants-shows-need-for-safeguards-and-improved-accuracy): os índices de 45% e 31%.
- [Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools](https://dho.stanford.edu/wp-content/uploads/Legal_RAG_Hallucinations.pdf): resultados com RAG e a definição de "misgrounded".
- [Reduce hallucinations (Claude Platform Docs)](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations): técnicas de prompt.
- [Detecting hallucinations in large language models using semantic entropy (Nature)](https://www.nature.com/articles/s41586-024-07421-0): o método de consistência, seus resultados e limites.
- [The SIFT Method (Biblioteca da Universidade de Chicago)](https://guides.lib.uchicago.edu/c.php?g=1241077&p=9082322): os quatro movimentos para conferir uma fonte.
