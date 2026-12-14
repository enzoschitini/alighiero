Il tuo assistente risponde a partire dai tuoi documenti, e alcune risposte sono sbagliate. La reazione tipica è riscrivere il prompt o passare a un modello più grande. A volte funziona. Spesso però il modello non ha mai ricevuto il passaggio che gli serviva, e nessun prompt può fargli leggere ciò che non c'è.

RAG (retrieval-augmented generation) significa cercare prima nei tuoi documenti e poi consegnare i passaggi trovati a un modello linguistico, che scrive la risposta basandosi su quelli. Sono quindi due sistemi in serie: un motore di ricerca e uno scrittore. Questo articolo spiega come capire quale dei due ha fallito e quali modifiche vale la pena provare, e in che ordine.

## Dove si rompe un sistema RAG

Una pipeline tipica ha questi passaggi:

1. **Estrarre** il testo dai file di origine (PDF, pagine web, fogli di calcolo).
2. **Fare il chunking**: tagliarlo in passaggi (chunk) abbastanza piccoli da cercare e da inviare al modello.
3. **Indicizzare** i chunk, di solito come embedding (liste di numeri che avvicinano tra loro testi di significato simile).
4. **Recuperare** i chunk che corrispondono meglio alla domanda.
5. **Generare** la risposta a partire da quelli.

Un resoconto di esperienza del 2024, di Barnett e colleghi, basato su tre casi di studio (ricerca, didattica e ambito biomedico), elenca sette punti in cui le cose vanno storte. Conviene tenerlo come checklist:

| Punto di fallimento | Che cosa succede | Dove guardare |
| --- | --- | --- |
| Contenuto mancante | I documenti non contengono la risposta e il sistema risponde comunque | Corpus, prompt |
| Documenti migliori mancati | La risposta è in un documento che non si è classificato abbastanza in alto | Recupero |
| Fuori dal contesto | Il documento è stato recuperato ma non è entrato nel prompt | Composizione del contesto |
| Non estratta | La risposta era nel contesto e il modello non è riuscito a tirarla fuori | Generazione, rumore nel contesto |
| Formato sbagliato | Il modello ha ignorato la richiesta di una tabella o di un elenco | Generazione |
| Specificità sbagliata | La risposta è troppo generica o troppo ristretta | Generazione, la domanda stessa |
| Incompleta | Una parte delle informazioni disponibili resta fuori | Generazione, impostazione della domanda |

Solo alcune righe sono problemi di ricerca. Gli autori concludono anche che un sistema RAG si può convalidare davvero solo durante l'esercizio, e che la sua robustezza si evolve nel tempo più di quanto venga progettata all'inizio. Mettilo in conto: farai il debug più di una volta.

## Misura il recupero separatamente dalla generazione

Se valuti solo la risposta finale, una ricerca scadente e uno scrittore scadente sembrano la stessa cosa. Valutali separatamente.

### Un piccolo insieme di test

Raccogli domande vere. Per ciascuna, annota le frasi esatte dei tuoi documenti che vi rispondono. Qualche decina di casi basta per cominciare a vedere degli schemi, anche se a quella dimensione le piccole differenze tra due configurazioni non sono affidabili. Aggiungi domande a cui i documenti non possono rispondere, per controllare che il sistema lo dica.

Segna le **citazioni**, non gli identificativi dei chunk. Quando cambi il chunking, gli identificativi cambiano e le tue annotazioni diventano inutili. Le citazioni restano valide.

La metrica principale del recupero è il **recall@k**: dei passaggi che andavano trovati, quale frazione compare tra i primi *k* risultati. Una versione minima:

```python
def recall_at_k(cases, search, k):
    """cases: [{"question": str, "quotes": [str, ...]}]
    search(question, k) restituisce il testo dei k chunk migliori."""
    scores = []
    for case in cases:
        chunks = search(case["question"], k)
        found = [q for q in case["quotes"] if any(q in c for c in chunks)]
        scores.append(len(found) / len(case["quotes"]))
    return sum(scores) / len(scores)
```

Qui una citazione spezzata in due dal confine di un chunk conta come mancata, che di solito è proprio ciò che vuoi sapere. Prima di confrontare, normalizza gli spazi bianchi da entrambe le parti.

Tieni d'occhio anche la **precisione**: quanta parte di ciò che hai recuperato era utile. Inviare più chunk alza il recall ma anche il rumore.

### Poi la risposta

Per la generazione la domanda chiave è se la risposta sia sostenuta da ciò che è stato recuperato. La libreria Ragas la chiama **faithfulness** (fedeltà): divide la risposta in affermazioni, verifica ciascuna contro il contesto recuperato e divide le affermazioni sostenute per il totale. La metrica **context recall** fa qualcosa di simile sul versante del recupero: divide una risposta di riferimento in affermazioni e controlla quante si possono attribuire al testo recuperato. Entrambe usano un modello come giudice, quindi ricontrolla a mano un campione dei giudizi.

Fedeltà non significa correttezza. Una risposta può ripetere fedelmente un documento superato. Mantieni anche un controllo di correttezza rispetto alle risposte di riferimento.

## Pulizia ed estrazione delle fonti

È il passaggio che i team guardano per ultimo, e mette un tetto a tutto quello che viene dopo. Se una tabella è diventata un ammasso di numeri, nessun metodo di ricerca la ricomporrà.

L'articolo di OHRBench (accettato a ICCV 2025) lo ha misurato su PDF: 8.561 immagini di documenti da sette ambiti applicativi, con 8.498 domande. Ha confrontato un RAG costruito sull'output dell'OCR (riconoscimento ottico dei caratteri, il software che trasforma l'immagine di una pagina in testo) con un RAG costruito sui dati strutturati corretti. Anche le migliori soluzioni OCR provate restavano indietro di almeno il 14%. Gli autori distinguono due tipi di danno: il **rumore semantico** (caratteri e parole errati), che ha nuociuto in modo costante, e il **rumore di formattazione** (modi diversi di rappresentare gli stessi elementi), il cui effetto dipendeva dal retriever e dal modello.

Che cosa fare prima di toccare qualsiasi altra cosa:

- Apri il testo estratto dai tuoi dieci documenti più importanti e leggilo accanto all'originale. Guarda tabelle, pagine a due colonne, grafici, formule e pagine scansionate.
- Togli ciò che si ripete su ogni pagina: intestazioni, piè di pagina, menu di navigazione, avvisi sui cookie.
- Elimina o segnala le versioni vecchie. Due passaggi che si contraddicono sono la ricetta per il fallimento "non estratta", che il resoconto citato collega a un contesto rumoroso o contraddittorio.
- Conserva i metadati insieme a ogni chunk: nome del file, titolo della sezione, data. Lo stesso resoconto ha rilevato che aggiungere al contesto il nome del file e il numero del chunk ha aiutato il modello a estrarre l'informazione giusta.

## Chunking

Un chunk troppo grande mescola più argomenti, e il suo embedding non ne rappresenta bene nessuno. Un chunk troppo piccolo perde il contesto che gli dà significato.

Nel luglio 2024 Chroma ha pubblicato uno studio che confronta i metodi di chunking guardando quali **token** (pezzi di parola, l'unità che i modelli leggono) venivano recuperati, con 472 query su cinque raccolte di testi. Con il modello `text-embedding-3-large` di OpenAI e 5 chunk recuperati:

| Metodo | Dimensione / sovrapposizione del chunk (token) | Recall | IoU |
| --- | --- | --- | --- |
| Splitter a token | 800 / 400 | 87,9% | 1,4% |
| Splitter ricorsivo | 800 / 400 | 85,4% | 1,5% |
| Splitter ricorsivo | 400 / 0 | 89,5% | 3,6% |
| Splitter ricorsivo | 200 / 0 | 88,1% | 6,9% |
| Chunker basato su LLM | circa 240 in media | 91,9% | 3,9% |

L'IoU (intersection over union, intersezione su unione) penalizza il recupero di token irrilevanti o duplicati, quindi misura l'efficienza.

Come leggerla:

- Uno **splitter ricorsivo** (taglia prima sui paragrafi, poi su righe, frasi e parole) a circa 200 token senza sovrapposizione è risultato costantemente buono. Gli autori hanno dovuto aggiungere la punteggiatura di fine frase ai separatori predefiniti di LangChain per ottenere risultati equi.
- Lo splitter a token con 800 token e 400 di sovrapposizione ha avuto i punteggi di efficienza più bassi. Lo studio nota che 800/400 era allora il valore predefinito del file search di OpenAI.
- Le differenze di recall sono di pochi punti, con grande variabilità tra le query. Con un modello di embedding più piccolo la classifica è cambiata, e la sovrapposizione ha aiutato il recall.

Considera quindi 200-400 token, tagliati seguendo la struttura del documento, un punto di partenza, ed esegui il tuo test di recall su due o tre varianti.

## Ricerca ibrida

La ricerca per embedding trova testi di significato simile anche quando le parole sono diverse. Può lasciarsi sfuggire le stringhe esatte: un codice di errore, un codice prodotto, un cognome. **BM25**, la classica funzione di ranking per parole chiave, è brava proprio in questo. La **ricerca ibrida** le esegue entrambe e fonde le due liste.

Non sottovalutare la metà basata sulle parole chiave. Il benchmark BEIR (18 dataset, 10 sistemi di recupero, 2021) ha trovato che BM25 è una baseline robusta, e che i modelli densi (a embedding) spesso rendevano meno di altri approcci su dati diversi da quelli di addestramento. I modelli di embedding sono progrediti dal 2021, quindi verificalo sul tuo corpus invece di darlo per scontato.

Il modo più comune di fondere le liste è la **Reciprocal Rank Fusion** (RRF). Ignora i punteggi grezzi, che vivono su scale diverse, e usa solo le posizioni: ogni lista assegna a un documento `1 / (k + posizione)`, e le somme vengono ordinate.

```python
def rrf(rankings, k=60):
    """rankings: liste di id di documenti, dal migliore."""
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)
```

Con `k = 60`, un documento terzo in entrambe le liste (0,0317) batte uno che è primo in una e decimo nell'altra (0,0307). La concordanza conta.

Forse non ti serve nemmeno scriverlo: Azure AI Search usa RRF per le query ibride, ed Elasticsearch ha un retriever RRF il cui `rank_constant` vale 60 per impostazione predefinita. In Elasticsearch controlla anche `rank_window_size`, il numero di risultati con cui contribuisce ogni ricerca: per default coincide con il numero di risultati richiesti, e la documentazione dice che un valore più alto migliora la pertinenza al costo delle prestazioni.

## Reranking

La prima ricerca deve essere veloce su una raccolta grande, perciò confronta la domanda con vettori calcolati in anticipo. Un **reranker**, spesso un **cross-encoder**, legge insieme la domanda e un candidato e assegna un punteggio di pertinenza a quella coppia. È più accurato e troppo lento per girare su tutto. Si lavora quindi in due fasi: recuperare molti candidati a basso costo, poi riordinarli e tenere i migliori. La documentazione di Sentence Transformers lo illustra con circa 100 candidati.

Due limiti contano:

- Un reranker riordina solo ciò che riceve. Se il passaggio giusto non è tra i candidati, il reranking non può aiutare. Controlla il recall alla dimensione della lista dei candidati (per esempio recall@100) prima di dare la colpa a un reranker o di comprarne uno.
- I servizi hanno i loro tetti. Il semantic ranker di Microsoft, per esempio, riordina solo i primi 50 risultati della ricerca iniziale (documentazione consultata a dicembre 2026).

Aggiunge latenza e costo a ogni query, quindi misura che cosa guadagni sul tuo insieme di test.

## Contextual retrieval

Un chunk che dice "i ricavi dell'azienda sono cresciuti del 3% rispetto al trimestre precedente" non dice quale azienda né quale trimestre. Una ricerca su quell'azienda faticherà a trovarlo.

Nel settembre 2024 Anthropic ha descritto il **contextual retrieval**: prima dell'indicizzazione, un modello legge l'intero documento e scrive una breve nota, di solito da 50 a 100 token, che colloca ogni chunk. La nota viene anteposta al chunk sia nell'indice degli embedding sia nell'indice BM25. I risultati, misurati come quota di documenti rilevanti assenti dai primi 20 (1 meno il recall@20), in media su diversi ambiti e con la migliore configurazione di embedding:

| Configurazione | Tasso di fallimento del recupero |
| --- | --- |
| Solo embedding | 5,7% |
| Contextual embeddings | 3,7% |
| Contextual embeddings + contextual BM25 | 2,9% |
| Il precedente + reranking (150 candidati, se ne tengono 20) | 1,9% |

I numeri in evidenza (35%, 49%, 67% di fallimenti in meno) sono relativi. In termini assoluti l'insieme completo ha recuperato 3,8 punti su 5,7. È molto se i tuoi errori sono di questo tipo, e niente se il problema è una tabella rotta o un documento che manca.

Il costo si paga in fase di indicizzazione. Anthropic ha stimato 1,02 dollari per milione di token di documento usando Claude 3 Haiku con prompt caching, secondo le ipotesi che dichiara; è un prezzo del 2024 per un modello vecchio, quindi rifai i conti con quelli attuali. Lo stesso articolo riferisce che aggiungere ai chunk riassunti generici del documento ha dato guadagni molto limitati. Consiglia inoltre che per una base di conoscenza sotto i 200.000 token (circa 500 pagine) si può mettere tutto nel prompt e fare a meno del RAG.

## Quanti chunk inviare

Più chunk aumentano la probabilità che la risposta ci sia, e aggiungono distrazione. Nei test di Anthropic, 20 è andato meglio di 5 o 10. Anche il resoconto di Barnett ha visto risposte migliori con un contesto più ampio (8K contro 4K).

Anche la posizione può contare. Lo studio "Lost in the Middle" (2023) ha rilevato che i modelli spesso rendevano al meglio quando l'informazione rilevante era all'inizio o alla fine di un input lungo, e nettamente peggio quando era nel mezzo. Ha provato modelli ormai vecchi, e gli autori di Chroma sostengono che a lunghezze di contesto ragionevoli la posizione conta poco. Verificarlo costa poco: sposta il tuo chunk migliore e confronta.

## Un ordine di debug

Prendi una risposta sbagliata e scorri questa lista. Fermati al primo controllo che fallisce.

1. **La risposta è nei documenti di origine?** Se no, sistema il corpus e fai in modo che il sistema dica di non saperlo.
2. **È intatta nel testo estratto?** Se no, correggi estrazione e pulizia.
3. **Sta per intero in almeno un chunk, con abbastanza contesto da essere capita?** Se no, cambia il chunking, aggiungi i titoli o prova il contextual retrieval.
4. **Quel chunk è tra i candidati (i primi 50-150)?** Se no, lavora sul recupero: ricerca ibrida, formulazione della query, contextual retrieval, un altro modello di embedding.
5. **È tra i primi risultati finali?** Se no, aggiungi o cambia il reranker, oppure tieni più chunk.
6. **È arrivato nel prompt?** Controlla troncamenti, limiti di token e deduplicazione.
7. **Era nel prompt e la risposta è ancora sbagliata.** Ora lavora sulla generazione: meno rumore, istruzioni più chiare, il formato richiesto, un altro modello.

Quando sai quale controllo fallisce più spesso nel tuo insieme di test, sai che cosa costruire dopo. Cambia una cosa alla volta e riesegui l'intero insieme, perché la correzione per una domanda può romperne altre.

## Errori comuni

- Ritoccare il prompt quando il passaggio non è mai stato recuperato.
- Cambiare insieme dimensione dei chunk, modello di embedding e reranker, per poi non sapere quale ha fatto la differenza.
- Testare solo con domande scritte guardando un chunk. Ne riusano le parole e fanno sembrare la ricerca migliore di quanto sia.
- Confrontare punteggi ottenuti su due insiemi di test diversi.
- Non provare mai domande senza risposta.

## Che cosa questi numeri non dicono

Le cifre qui sopra vengono da corpus, modelli e anni precisi. Chroma stessa definisce il proprio dataset relativamente piccolo e poco vario. Le medie di Anthropic includono ambiti che potrebbero non somigliare affatto al tuo. Nessuno di questi copre la tua lingua, le tue scansioni o il modo in cui i tuoi utenti formulano le domande. Usa i risultati pubblicati per scegliere che cosa provare per primo, e il tuo insieme di test per decidere che cosa tenere.

## Fonti

- [Introducing Contextual Retrieval (Anthropic)](https://www.anthropic.com/engineering/contextual-retrieval): il metodo, i tassi di fallimento, la stima dei costi, la configurazione del reranking, il numero di chunk e il consiglio sui 200.000 token.
- [Evaluating Chunking Strategies for Retrieval (Chroma)](https://www.trychroma.com/research/evaluating-chunking): le metriche a livello di token, la tabella dei risultati sul chunking e i limiti dello studio.
- [OCR Hinders RAG (arXiv)](https://arxiv.org/html/2412.02592v4): il dataset OHRBench, il divario del 14% e i due tipi di rumore dell'OCR.
- [Seven Failure Points When Engineering a RAG System (arXiv)](https://arxiv.org/html/2401.05856v1): i sette punti di fallimento e le lezioni di tre casi di studio.
- [BEIR: a benchmark for zero-shot retrieval (arXiv)](https://arxiv.org/abs/2104.08663): BM25 come baseline robusta e il comportamento dei modelli densi e di reranking.
- [Hybrid search scoring with RRF (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking): come funziona la Reciprocal Rank Fusion nelle query ibride.
- [Reciprocal rank fusion (riferimento di Elasticsearch)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion): la formula, `rank_constant` e `rank_window_size`.
- [Retrieve and Re-Rank (Sentence Transformers)](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html): la pipeline in due fasi e i cross-encoder.
- [Semantic ranking overview (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview): il limite dei 50 risultati del reranker.
- [Context Recall (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/): la definizione di context recall.
- [Faithfulness (Ragas)](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/): la definizione di faithfulness.
- [Lost in the Middle (arXiv)](https://arxiv.org/abs/2307.03172): l'effetto della posizione nei contesti lunghi.
