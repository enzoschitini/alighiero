Your assistant answers from your own documents, and some of the answers are wrong. The usual reaction is to rewrite the prompt or switch to a bigger model. Sometimes that helps. Often the model never received the passage it needed, and no prompt can make it read what is not there.

RAG (retrieval-augmented generation) means searching your documents first and handing the passages found to a language model, which writes the answer from them. That makes it two systems in a row: a search engine and a writer. This article is about telling which of the two failed, and which changes are worth trying, in what order.

## Where a RAG system breaks

A typical pipeline has these steps:

1. **Extract** text from the source files (PDFs, web pages, spreadsheets).
2. **Chunk** it: cut it into passages small enough to search and to send to the model.
3. **Index** the chunks, usually as embeddings (lists of numbers that place texts with similar meaning close together).
4. **Retrieve** the chunks that best match the question.
5. **Generate** the answer from those chunks.

A 2024 experience report by Barnett and colleagues, based on three case studies (research, education and biomedical), lists seven places where this goes wrong. It is worth keeping as a checklist:

| Failure point | What happens | Where to look |
| --- | --- | --- |
| Missing content | The documents do not contain the answer, and the system answers anyway | Corpus, prompt |
| Missed top ranked documents | The answer is in a document that did not rank high enough | Retrieval |
| Not in context | The document was retrieved but did not make it into the prompt | Assembly of the context |
| Not extracted | The answer was in the context and the model failed to pull it out | Generation, noise in the context |
| Wrong format | The model ignored a requested table or list | Generation |
| Incorrect specificity | The answer is too general or too narrow | Generation, the question itself |
| Incomplete | Part of the available information is left out | Generation, question design |

Only some rows are search problems. The authors also conclude that a RAG system can only really be validated while it is in operation, and that its robustness evolves over time more than it is designed in at the start. Plan for that: you will be debugging this more than once.

## Measure retrieval apart from generation

If you score only the final answer, a bad search and a bad writer look the same. Score them separately.

### A small test set

Collect real questions. For each one, write down the exact sentences in your documents that answer it. A few dozen cases are enough to start seeing patterns, though small differences between two configurations will not be reliable at that size. Add questions your documents cannot answer, so you can check that the system says so.

Mark **quotes**, not chunk identifiers. When you change the chunking, identifiers change and your labels become useless. Quotes survive.

The main retrieval number is **recall@k**: of the passages that should have been found, what fraction appears in the top *k* results. A minimal version:

```python
def recall_at_k(cases, search, k):
    """cases: [{"question": str, "quotes": [str, ...]}]
    search(question, k) returns the text of the k best chunks."""
    scores = []
    for case in cases:
        chunks = search(case["question"], k)
        found = [q for q in case["quotes"] if any(q in c for c in chunks)]
        scores.append(len(found) / len(case["quotes"]))
    return sum(scores) / len(scores)
```

This counts a quote cut in two by a chunk boundary as missed, which is usually what you want to know. Normalise whitespace on both sides before comparing.

Also watch **precision**: how much of what you retrieved was useful. Sending more chunks raises recall and also raises the amount of noise.

### Then the answer

For generation, the key question is whether the answer is supported by what was retrieved. The Ragas library calls this **faithfulness**: it splits the answer into claims, checks each one against the retrieved context, and divides the supported claims by the total. Its **context recall** does something similar on the retrieval side: it splits a reference answer into claims and checks how many can be attributed to the retrieved text. Both rely on a model as judge, so spot-check the judgements by hand.

Faithfulness is not correctness. An answer can repeat an outdated document faithfully. Keep a correctness check against your reference answers too.

## Source cleaning and extraction

This is the step teams look at last, and it sets a ceiling on everything after it. If a table was flattened into a jumble of numbers, no search method will put it back together.

The OHRBench paper (accepted at ICCV 2025) measured this on PDFs: 8,561 document images from seven application domains, with 8,498 questions. It compared RAG built on OCR output (optical character recognition, software that turns page images into text) with RAG built on the correct structured data. Even the best OCR solutions tested trailed by at least 14%. The authors separate two kinds of damage: **semantic noise** (wrong characters and words), which consistently hurt, and **formatting noise** (different ways of representing the same elements), whose effect depended on the retriever and the model.

What to do before touching anything else:

- Open the extracted text of your ten most important documents and read it next to the original. Look at tables, two-column pages, charts, formulas and scanned pages.
- Remove what repeats on every page: headers, footers, navigation menus, cookie banners.
- Delete or mark old versions. Two contradicting passages are a recipe for the "not extracted" failure, which the report above links to noisy or contradictory context.
- Keep metadata with each chunk: file name, section title, date. The same report found that adding file name and chunk number to the context helped the model extract the right information.

## Chunking

A chunk that is too large mixes several topics, so its embedding represents none of them well. A chunk that is too small loses the context that gives it meaning.

Chroma published a study in July 2024 that compares chunking methods by looking at which **tokens** (word pieces, the unit models read) were retrieved, over 472 queries on five text collections. With OpenAI's `text-embedding-3-large` model and 5 chunks retrieved:

| Method | Chunk size / overlap (tokens) | Recall | IoU |
| --- | --- | --- | --- |
| Token splitter | 800 / 400 | 87.9% | 1.4% |
| Recursive splitter | 800 / 400 | 85.4% | 1.5% |
| Recursive splitter | 400 / 0 | 89.5% | 3.6% |
| Recursive splitter | 200 / 0 | 88.1% | 6.9% |
| LLM-based chunker | about 240 on average | 91.9% | 3.9% |

IoU (intersection over union) penalises retrieving irrelevant or duplicated tokens, so it measures efficiency.

How to read it:

- A **recursive splitter** (cuts at paragraphs first, then lines, sentences and words) at about 200 tokens with no overlap was consistently good. The authors had to add sentence punctuation to LangChain's default separators to get fair results.
- The token splitter at 800 tokens with 400 overlap had the lowest efficiency scores. The study notes that 800/400 was the default of OpenAI's file search at the time.
- The recall gaps are a few points, with large variation between queries. With a smaller embedding model the ranking changed, and overlap helped recall.

So treat 200 to 400 tokens, split on the document's structure, as a starting point, and run your own recall test on two or three variants.

## Hybrid search

Embedding search finds text with similar meaning even when the words differ. It can miss exact strings: an error code, a product number, a surname. **BM25**, the classic keyword ranking function, is good at exactly that. **Hybrid search** runs both and merges the two lists.

Do not underrate the keyword half. The BEIR benchmark (18 datasets, 10 retrieval systems, 2021) found BM25 to be a robust baseline, and that dense (embedding) models often underperformed other approaches on data unlike their training data. Embedding models have moved on since 2021, so check this on your corpus rather than assuming it.

The common way to merge is **Reciprocal Rank Fusion** (RRF). It ignores the raw scores, which live on different scales, and uses only positions: each list gives a document `1 / (k + rank)`, and the sums are sorted.

```python
def rrf(rankings, k=60):
    """rankings: lists of document ids, best first."""
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)
```

With `k = 60`, a document ranked third in both lists (0.0317) beats one ranked first in one list and tenth in the other (0.0307). Agreement counts.

You may not need to write it: Azure AI Search uses RRF for hybrid queries, and Elasticsearch has an RRF retriever whose `rank_constant` defaults to 60. In Elasticsearch, also check `rank_window_size`, the number of results each search contributes: it defaults to the number of results you ask for, and the documentation says a higher value improves relevance at a cost in performance.

## Reranking

The first search has to be fast over a large collection, so it compares the question with vectors computed in advance. A **reranker**, often a **cross-encoder**, reads the question and one candidate together and scores how relevant that pair is. It is more accurate and too slow to run over everything. So you use two stages: retrieve many candidates cheaply, then rerank them and keep the best. The Sentence Transformers documentation illustrates this with about 100 candidates.

Two limits matter:

- A reranker only reorders what it receives. If the right passage is not among the candidates, reranking cannot help. Check recall at the candidate size (say recall@100) before blaming or buying a reranker.
- Services have their own caps. Microsoft's semantic ranker, for example, reranks only the top 50 results of the initial search (documentation as of December 2026).

It adds latency and cost on every query, so measure what it gains on your test set.

## Contextual retrieval

A chunk that says "the company's revenue grew by 3% over the previous quarter" does not say which company or which quarter. A search for that company will struggle to find it.

In September 2024 Anthropic described **contextual retrieval**: before indexing, a model reads the whole document and writes a short note, usually 50 to 100 tokens, that situates each chunk. The note is prepended to the chunk for both the embedding index and the BM25 index. Their results, measured as the share of relevant documents missing from the top 20 (1 minus recall@20), averaged across several domains with their best embedding setup:

| Configuration | Retrieval failure rate |
| --- | --- |
| Embeddings only | 5.7% |
| Contextual embeddings | 3.7% |
| Contextual embeddings + contextual BM25 | 2.9% |
| The above + reranking (150 candidates, keep 20) | 1.9% |

The headline figures (35%, 49%, 67% fewer failures) are relative. In absolute terms the full stack recovered 3.8 points out of 5.7. That is a lot if your failures are of this kind, and nothing if your problem is a broken table or a missing document.

The cost is paid at indexing time. Anthropic estimated $1.02 per million document tokens using Claude 3 Haiku with prompt caching, under its stated assumptions; that is a 2024 price for an old model, so redo the sum with current ones. The same post reports that adding generic document summaries to chunks brought very limited gains. It also advises that for a knowledge base under 200,000 tokens (about 500 pages) you can put everything in the prompt and skip RAG.

## How many chunks to send

More chunks raise the chance that the answer is there, and add distraction. In Anthropic's tests, 20 did better than 5 or 10. The Barnett report also saw better answers with a larger context (8K against 4K).

Position can matter too. The "Lost in the Middle" study (2023) found that models often did best when the relevant information was at the start or end of a long input, and significantly worse when it was in the middle. It tested models that are now old, and Chroma's authors argue position matters little at reasonable context lengths. It is cheap to test: move your best chunk around and compare.

## A debugging order

Take one wrong answer and walk down this list. Stop at the first failing check.

1. **Is the answer in the source documents?** If not, fix the corpus, and make the system say it does not know.
2. **Is it intact in the extracted text?** If not, fix extraction and cleaning.
3. **Is it whole inside at least one chunk, with enough context to be understood?** If not, change the chunking, add titles, or try contextual retrieval.
4. **Is that chunk among the candidates (top 50 to 150)?** If not, work on retrieval: hybrid search, query wording, contextual retrieval, another embedding model.
5. **Is it in the final top results?** If not, add or change the reranker, or keep more chunks.
6. **Did it reach the prompt?** Check truncation, token budgets and deduplication.
7. **It was in the prompt and the answer is still wrong.** Now work on generation: less noise, clearer instructions, the required format, a different model.

Once you know which check fails most often across your test set, you know what to build next. Change one thing at a time and rerun the whole set, since a fix for one question can break others.

## Common mistakes

- Tuning the prompt when the passage was never retrieved.
- Changing chunk size, embedding model and reranker at once, then not knowing which one mattered.
- Testing only with questions written by looking at a chunk. They reuse its words and make search look better than it is.
- Comparing scores from two different test sets.
- Never testing unanswerable questions.

## What these numbers do not tell you

The figures above come from specific corpora, models and years. Chroma calls its own dataset relatively small and limited in diversity. Anthropic's averages include domains that may look nothing like yours. None of them covers your language, your scans or your users' phrasing. Use published results to choose what to try first, and your own test set to decide what to keep.

## Sources

- [Introducing Contextual Retrieval (Anthropic)](https://www.anthropic.com/engineering/contextual-retrieval): the method, failure rates, cost estimate, reranking setup, number of chunks and the 200,000-token advice.
- [Evaluating Chunking Strategies for Retrieval (Chroma)](https://www.trychroma.com/research/evaluating-chunking): token-level metrics, chunking results table and limitations.
- [OCR Hinders RAG (arXiv)](https://arxiv.org/html/2412.02592v4): the OHRBench dataset, the 14% gap and the two kinds of OCR noise.
- [Seven Failure Points When Engineering a RAG System (arXiv)](https://arxiv.org/html/2401.05856v1): the seven failure points and lessons from three case studies.
- [BEIR: a benchmark for zero-shot retrieval (arXiv)](https://arxiv.org/abs/2104.08663): BM25 as a robust baseline and the behaviour of dense and reranking models.
- [Hybrid search scoring with RRF (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking): how Reciprocal Rank Fusion works in hybrid queries.
- [Reciprocal rank fusion (Elasticsearch reference)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion): the formula, `rank_constant` and `rank_window_size`.
- [Retrieve and Re-Rank (Sentence Transformers)](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html): the two-stage pipeline and cross-encoders.
- [Semantic ranking overview (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview): the top 50 limit of the reranker.
- [Context Recall (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/): definition of context recall.
- [Faithfulness (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/): definition of faithfulness.
- [Lost in the Middle (arXiv)](https://arxiv.org/abs/2307.03172): the effect of position in long contexts.
