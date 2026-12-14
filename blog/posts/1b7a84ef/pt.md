Seu assistente responde a partir dos seus próprios documentos, e algumas respostas saem erradas. A reação mais comum é reescrever o prompt ou trocar por um modelo maior. Às vezes resolve. Muitas vezes, porém, o modelo nunca recebeu o trecho de que precisava, e não há prompt que o faça ler o que não está lá.

RAG (retrieval-augmented generation) significa primeiro buscar nos seus documentos e depois entregar os trechos encontrados a um modelo de linguagem, que escreve a resposta com base neles. São, portanto, dois sistemas em série: um mecanismo de busca e um redator. Este artigo trata de descobrir qual dos dois falhou e quais mudanças vale tentar, e em que ordem.

## Onde um sistema de RAG quebra

Um pipeline típico tem estas etapas:

1. **Extrair** o texto dos arquivos de origem (PDFs, páginas web, planilhas).
2. **Fazer o chunking**: cortar o texto em trechos (chunks) pequenos o bastante para buscar e enviar ao modelo.
3. **Indexar** os chunks, em geral como embeddings (listas de números que aproximam textos de sentido parecido).
4. **Recuperar** os chunks que melhor combinam com a pergunta.
5. **Gerar** a resposta a partir deles.

Um relato de experiência de 2024, de Barnett e colegas, baseado em três estudos de caso (pesquisa, educação e área biomédica), lista sete pontos em que isso dá errado. Vale guardar como checklist:

| Ponto de falha | O que acontece | Onde olhar |
| --- | --- | --- |
| Conteúdo ausente | Os documentos não têm a resposta e o sistema responde mesmo assim | Corpus, prompt |
| Perdeu os documentos mais relevantes | A resposta está em um documento que não ficou bem posicionado | Recuperação |
| Fora do contexto | O documento foi recuperado, mas não entrou no prompt | Montagem do contexto |
| Não extraída | A resposta estava no contexto e o modelo não conseguiu tirá-la de lá | Geração, ruído no contexto |
| Formato errado | O modelo ignorou o pedido de uma tabela ou lista | Geração |
| Especificidade errada | A resposta é genérica demais ou restrita demais | Geração, a própria pergunta |
| Incompleta | Parte da informação disponível fica de fora | Geração, desenho da pergunta |

Só algumas linhas são problemas de busca. Os autores também concluem que um sistema de RAG só pode ser validado de verdade em operação, e que sua robustez evolui com o tempo mais do que nasce pronta no projeto. Conte com isso: você vai depurar o sistema mais de uma vez.

## Meça a recuperação separada da geração

Se você avalia só a resposta final, uma busca ruim e um redator ruim parecem a mesma coisa. Avalie os dois separadamente.

### Um pequeno conjunto de teste

Junte perguntas reais. Para cada uma, anote as frases exatas dos seus documentos que a respondem. Algumas dezenas de casos bastam para começar a ver padrões, embora diferenças pequenas entre duas configurações não sejam confiáveis nesse tamanho. Inclua perguntas que seus documentos não respondem, para conferir se o sistema admite isso.

Marque **citações**, não identificadores de chunk. Quando o chunking muda, os identificadores mudam e suas anotações perdem a utilidade. As citações sobrevivem.

A principal métrica de recuperação é o **recall@k**: dos trechos que deveriam ter sido encontrados, que fração aparece entre os *k* primeiros resultados. Uma versão mínima:

```python
def recall_at_k(cases, search, k):
    """cases: [{"question": str, "quotes": [str, ...]}]
    search(question, k) devolve o texto dos k melhores chunks."""
    scores = []
    for case in cases:
        chunks = search(case["question"], k)
        found = [q for q in case["quotes"] if any(q in c for c in chunks)]
        scores.append(len(found) / len(case["quotes"]))
    return sum(scores) / len(scores)
```

Aqui uma citação partida ao meio pela fronteira de um chunk conta como perdida, o que em geral é justamente o que você quer saber. Normalize os espaços em branco dos dois lados antes de comparar.

Acompanhe também a **precisão**: quanto do que foi recuperado era útil. Enviar mais chunks aumenta o recall e também o ruído.

### Depois, a resposta

Na geração, a pergunta central é se a resposta se apoia no que foi recuperado. A biblioteca Ragas chama isso de **faithfulness** (fidelidade): divide a resposta em afirmações, confere cada uma contra o contexto recuperado e divide as afirmações sustentadas pelo total. A métrica **context recall** faz algo parecido do lado da recuperação: divide uma resposta de referência em afirmações e verifica quantas podem ser atribuídas ao texto recuperado. As duas usam um modelo como juiz, então confira parte dos julgamentos à mão.

Fidelidade não é correção. Uma resposta pode repetir fielmente um documento desatualizado. Mantenha também uma checagem de acerto contra as respostas de referência.

## Limpeza e extração das fontes

É a etapa que as equipes olham por último, e ela impõe um teto a tudo que vem depois. Se uma tabela virou um amontoado de números, nenhum método de busca vai remontá-la.

O artigo do OHRBench (aceito na ICCV 2025) mediu isso em PDFs: 8.561 imagens de documentos de sete domínios de aplicação, com 8.498 perguntas. Ele comparou um RAG construído sobre a saída de OCR (reconhecimento óptico de caracteres, o software que transforma imagem de página em texto) com um RAG construído sobre os dados estruturados corretos. Mesmo as melhores soluções de OCR testadas ficaram pelo menos 14% atrás. Os autores separam dois tipos de dano: o **ruído semântico** (caracteres e palavras errados), que prejudicou de forma consistente, e o **ruído de formatação** (maneiras diferentes de representar os mesmos elementos), cujo efeito dependeu do retriever e do modelo.

O que fazer antes de mexer em qualquer outra coisa:

- Abra o texto extraído dos seus dez documentos mais importantes e leia ao lado do original. Olhe tabelas, páginas em duas colunas, gráficos, fórmulas e páginas escaneadas.
- Remova o que se repete em toda página: cabeçalhos, rodapés, menus de navegação, avisos de cookies.
- Apague ou marque as versões antigas. Dois trechos que se contradizem são receita para a falha "não extraída", que o relato acima associa a contexto ruidoso ou contraditório.
- Guarde metadados em cada chunk: nome do arquivo, título da seção, data. O mesmo relato observou que acrescentar o nome do arquivo e o número do chunk ao contexto ajudou o modelo a extrair a informação certa.

## Chunking

Um chunk grande demais mistura vários assuntos, e seu embedding não representa bem nenhum deles. Um chunk pequeno demais perde o contexto que lhe dá sentido.

A Chroma publicou em julho de 2024 um estudo que compara métodos de chunking olhando quais **tokens** (pedaços de palavra, a unidade que os modelos leem) foram recuperados, com 472 consultas sobre cinco coleções de texto. Com o modelo `text-embedding-3-large` da OpenAI e 5 chunks recuperados:

| Método | Tamanho / sobreposição do chunk (tokens) | Recall | IoU |
| --- | --- | --- | --- |
| Divisor por tokens | 800 / 400 | 87,9% | 1,4% |
| Divisor recursivo | 800 / 400 | 85,4% | 1,5% |
| Divisor recursivo | 400 / 0 | 89,5% | 3,6% |
| Divisor recursivo | 200 / 0 | 88,1% | 6,9% |
| Chunker baseado em LLM | cerca de 240 em média | 91,9% | 3,9% |

A IoU (intersection over union, interseção sobre união) penaliza a recuperação de tokens irrelevantes ou duplicados, ou seja, mede eficiência.

Como ler:

- Um **divisor recursivo** (corta primeiro nos parágrafos, depois nas linhas, frases e palavras) com cerca de 200 tokens e sem sobreposição foi consistentemente bom. Os autores precisaram acrescentar a pontuação de fim de frase aos separadores padrão do LangChain para obter resultados justos.
- O divisor por tokens com 800 tokens e sobreposição de 400 teve as piores notas de eficiência. O estudo observa que 800/400 era o padrão do file search da OpenAI na época.
- As diferenças de recall são de poucos pontos, com grande variação entre consultas. Com um modelo de embedding menor, a classificação mudou, e a sobreposição ajudou o recall.

Portanto, trate de 200 a 400 tokens, cortados conforme a estrutura do documento, como ponto de partida, e rode seu próprio teste de recall com duas ou três variantes.

## Busca híbrida

A busca por embeddings encontra textos de sentido parecido mesmo com palavras diferentes. Pode deixar escapar sequências exatas: um código de erro, um número de produto, um sobrenome. O **BM25**, a função clássica de ranqueamento por palavras-chave, é bom exatamente nisso. A **busca híbrida** roda as duas e junta as duas listas.

Não subestime a metade das palavras-chave. O benchmark BEIR (18 conjuntos de dados, 10 sistemas de recuperação, 2021) apontou o BM25 como uma linha de base robusta, e mostrou que modelos densos (de embeddings) muitas vezes ficavam atrás de outras abordagens em dados diferentes dos usados no treino. Os modelos de embedding evoluíram desde 2021, então verifique isso no seu corpus em vez de presumir.

A forma comum de juntar é a **Reciprocal Rank Fusion** (RRF). Ela ignora as pontuações brutas, que vivem em escalas diferentes, e usa só as posições: cada lista dá a um documento `1 / (k + posição)`, e as somas são ordenadas.

```python
def rrf(rankings, k=60):
    """rankings: listas de ids de documentos, do melhor para o pior."""
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)
```

Com `k = 60`, um documento em terceiro nas duas listas (0,0317) vence um que é primeiro em uma e décimo na outra (0,0307). Concordância conta.

Talvez você nem precise escrever isso: o Azure AI Search usa RRF em consultas híbridas, e o Elasticsearch tem um retriever RRF cujo `rank_constant` é 60 por padrão. No Elasticsearch, confira também o `rank_window_size`, o número de resultados com que cada busca contribui: o padrão é a quantidade de resultados que você pede, e a documentação diz que um valor maior melhora a relevância ao custo de desempenho.

## Reranking

A primeira busca precisa ser rápida sobre uma coleção grande, por isso compara a pergunta com vetores calculados de antemão. Um **reranker**, muitas vezes um **cross-encoder**, lê a pergunta e um candidato juntos e pontua a relevância daquele par. É mais preciso e lento demais para rodar sobre tudo. Daí as duas etapas: recuperar muitos candidatos de forma barata e depois reordená-los, ficando com os melhores. A documentação do Sentence Transformers ilustra isso com cerca de 100 candidatos.

Dois limites importam:

- O reranker só reordena o que recebe. Se o trecho certo não está entre os candidatos, reordenar não ajuda. Verifique o recall no tamanho da lista de candidatos (por exemplo, recall@100) antes de culpar ou de comprar um reranker.
- Os serviços têm seus próprios tetos. O semantic ranker da Microsoft, por exemplo, reordena apenas os 50 primeiros resultados da busca inicial (documentação consultada em dezembro de 2026).

Ele acrescenta latência e custo a cada consulta, então meça o ganho no seu conjunto de teste.

## Contextual retrieval

Um chunk que diz "a receita da empresa cresceu 3% em relação ao trimestre anterior" não informa qual empresa nem qual trimestre. Uma busca por essa empresa terá dificuldade de achá-lo.

Em setembro de 2024, a Anthropic descreveu o **contextual retrieval**: antes de indexar, um modelo lê o documento inteiro e escreve uma nota curta, em geral de 50 a 100 tokens, que situa cada chunk. A nota é colocada antes do chunk tanto no índice de embeddings quanto no índice BM25. Os resultados, medidos como a parcela de documentos relevantes que ficaram fora dos 20 primeiros (1 menos o recall@20), na média de vários domínios e com a melhor configuração de embeddings:

| Configuração | Taxa de falha na recuperação |
| --- | --- |
| Só embeddings | 5,7% |
| Contextual embeddings | 3,7% |
| Contextual embeddings + contextual BM25 | 2,9% |
| O anterior + reranking (150 candidatos, ficam 20) | 1,9% |

Os números de destaque (35%, 49% e 67% menos falhas) são relativos. Em termos absolutos, o conjunto completo recuperou 3,8 pontos de 5,7. É muito se as suas falhas são desse tipo, e nada se o problema é uma tabela quebrada ou um documento que não existe.

O custo é pago na indexação. A Anthropic estimou US$ 1,02 por milhão de tokens de documento usando o Claude 3 Haiku com prompt caching, dentro das premissas que declara; é um preço de 2024 para um modelo antigo, então refaça a conta com os atuais. O mesmo texto relata que acrescentar resumos genéricos do documento aos chunks trouxe ganhos muito limitados. E aconselha: se a base de conhecimento tem menos de 200.000 tokens (cerca de 500 páginas), dá para colocar tudo no prompt e dispensar o RAG.

## Quantos chunks enviar

Mais chunks aumentam a chance de a resposta estar ali e também a distração. Nos testes da Anthropic, 20 se saiu melhor que 5 ou 10. O relato de Barnett também viu respostas melhores com um contexto maior (8K contra 4K).

A posição também pode pesar. O estudo "Lost in the Middle" (2023) constatou que os modelos muitas vezes iam melhor quando a informação relevante estava no começo ou no fim de uma entrada longa, e bem pior quando estava no meio. Ele testou modelos que hoje são antigos, e os autores da Chroma argumentam que a posição importa pouco em contextos de tamanho razoável. Testar é barato: mude o seu melhor chunk de lugar e compare.

## Uma ordem de depuração

Pegue uma resposta errada e percorra esta lista. Pare na primeira verificação que falhar.

1. **A resposta está nos documentos de origem?** Se não, corrija o corpus e faça o sistema dizer que não sabe.
2. **Ela está intacta no texto extraído?** Se não, corrija a extração e a limpeza.
3. **Ela está inteira em pelo menos um chunk, com contexto suficiente para ser entendida?** Se não, mude o chunking, acrescente títulos ou tente contextual retrieval.
4. **Esse chunk está entre os candidatos (os 50 a 150 primeiros)?** Se não, trabalhe na recuperação: busca híbrida, formulação da consulta, contextual retrieval, outro modelo de embedding.
5. **Está entre os primeiros resultados finais?** Se não, acrescente ou troque o reranker, ou mantenha mais chunks.
6. **Chegou ao prompt?** Confira truncamento, limite de tokens e remoção de duplicados.
7. **Estava no prompt e a resposta continua errada.** Agora sim, trabalhe na geração: menos ruído, instruções mais claras, o formato pedido, outro modelo.

Quando você souber qual verificação falha com mais frequência no seu conjunto de teste, saberá o que construir em seguida. Mude uma coisa de cada vez e rode o conjunto inteiro de novo, porque a correção de uma pergunta pode quebrar outras.

## Erros comuns

- Ajustar o prompt quando o trecho nunca foi recuperado.
- Mudar tamanho de chunk, modelo de embedding e reranker de uma vez e depois não saber qual fez diferença.
- Testar só com perguntas escritas olhando para um chunk. Elas reaproveitam as palavras dele e fazem a busca parecer melhor do que é.
- Comparar notas de dois conjuntos de teste diferentes.
- Nunca testar perguntas sem resposta.

## O que esses números não dizem

Os valores acima vêm de corpora, modelos e anos específicos. A própria Chroma chama seu conjunto de relativamente pequeno e pouco diverso. As médias da Anthropic incluem domínios que podem não se parecer em nada com o seu. Nenhum deles cobre o seu idioma, os seus escaneamentos ou o jeito de perguntar dos seus usuários. Use os resultados publicados para escolher o que tentar primeiro e o seu conjunto de teste para decidir o que fica.

## Fontes

- [Introducing Contextual Retrieval (Anthropic)](https://www.anthropic.com/engineering/contextual-retrieval): o método, as taxas de falha, a estimativa de custo, a configuração do reranking, o número de chunks e o conselho dos 200.000 tokens.
- [Evaluating Chunking Strategies for Retrieval (Chroma)](https://www.trychroma.com/research/evaluating-chunking): métricas por token, a tabela de resultados de chunking e as limitações.
- [OCR Hinders RAG (arXiv)](https://arxiv.org/html/2412.02592v4): o conjunto OHRBench, a diferença de 14% e os dois tipos de ruído de OCR.
- [Seven Failure Points When Engineering a RAG System (arXiv)](https://arxiv.org/html/2401.05856v1): os sete pontos de falha e as lições de três estudos de caso.
- [BEIR: a benchmark for zero-shot retrieval (arXiv)](https://arxiv.org/abs/2104.08663): o BM25 como linha de base robusta e o comportamento dos modelos densos e de reranking.
- [Hybrid search scoring with RRF (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking): como a Reciprocal Rank Fusion funciona em consultas híbridas.
- [Reciprocal rank fusion (referência do Elasticsearch)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion): a fórmula, o `rank_constant` e o `rank_window_size`.
- [Retrieve and Re-Rank (Sentence Transformers)](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html): o pipeline em duas etapas e os cross-encoders.
- [Semantic ranking overview (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview): o limite de 50 resultados do reranker.
- [Context Recall (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/): a definição de context recall.
- [Faithfulness (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/): a definição de faithfulness.
- [Lost in the Middle (arXiv)](https://arxiv.org/abs/2307.03172): o efeito da posição em contextos longos.
