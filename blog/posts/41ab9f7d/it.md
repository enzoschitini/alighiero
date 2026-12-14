Hai costruito un agente, funziona, e poi arriva la fattura. Una sola domanda di un utente è diventata dieci, venti o cinquanta chiamate al modello, e non sai dire quale parte sia costata tanto. Questo articolo mostra dove finiscono i soldi, svolge i conti di un esempio con prezzi reali ed elenca che cosa puoi cambiare, nell'ordine che di solito ha senso.

Tutti i prezzi qui sotto vengono dalle pagine ufficiali di Anthropic, lette il 14 dicembre 2026. Cambiano spesso, quindi considerali dati con cui rifare i conti, non costanti.

## Che cosa paghi davvero

Un **token** è un pezzo di testo che il modello elabora, spesso un frammento di parola. I fornitori fanno pagare per milione di token, con un prezzo per l'**input** (tutto ciò che invii) e uno più alto per l'**output** (tutto ciò che il modello scrive).

Un **agente** è un modello che lavora in ciclo: legge la conversazione, chiede di eseguire uno strumento (una ricerca, la lettura di un file, una query al database), il tuo codice lo esegue, il risultato viene aggiunto alla conversazione e il modello viene richiamato. Si ripete finché il compito non è concluso.

L'input è molto più della domanda dell'utente. A ogni chiamata comprende:

- il system prompt (le tue istruzioni permanenti);
- le definizioni di tutti gli strumenti: nomi, descrizioni e schemi dei parametri;
- tutti i messaggi precedenti, le richieste agli strumenti e i loro risultati.

Gli strumenti hanno anche un costo fisso. Anthropic aggiunge un system prompt che abilita l'uso degli strumenti, pari a 286 token su Claude Sonnet 5.5, Opus 5.5 e Haiku 5.5, ancora prima di contare le tue definizioni. Alcuni strumenti eseguiti sul server hanno inoltre una tariffa propria: la ricerca web costa 10 dollari ogni 1.000 ricerche, più i token dei risultati.

Il conteggio dei token dipende anche dal modello. Secondo Anthropic, Claude 4.7 e i successivi usano un tokenizer che produce circa il 30% di token in più per lo stesso testo rispetto ai precedenti, anche se la cifra esatta varia con il contenuto. Confrontare il prezzo per token di due generazioni di modelli non significa quindi confrontare il prezzo per compito.

## Perché il ciclo moltiplica il costo dell'input

Il modello non conserva memoria tra una chiamata e l'altra. Il tuo codice rimanda ogni volta la cronologia. Se ogni passo aggiunge più o meno la stessa quantità di testo, il prompt cresce passo dopo passo, e il totale pagato cresce all'incirca con il quadrato del numero di passi.

Prendiamo un agente con queste ipotesi, illustrative e non misurate:

- 8.000 token in partenza (system prompt, strumenti e compito);
- a ogni passo il modello scrive 300 token e lo strumento ne restituisce 2.000;
- 10 chiamate al modello, l'ultima con una risposta di 1.000 token.

La prima chiamata invia 8.000 token. La seconda 10.300. La decima 28.700. In totale le dieci chiamate inviano **183.500 token di input** e producono 3.700 token di output. Il contesto finale è di 28.700 token, ma hai pagato per inviarne oltre sei volte tanti.

Porta le chiamate a 20 e l'input sale a 597.000 token, 3,25 volte di più.

È in linea con quanto osservano i ricercatori. Uno studio sugli agenti di programmazione (arXiv 2604.22750, versione di dicembre 2026) ha rilevato che i token di input rappresentano la maggior parte del consumo, che sullo stesso compito l'esecuzione più costosa usa tipicamente il doppio dei token della più economica e che spendere più token non garantisce maggiore accuratezza. Anthropic ha riferito che, nei suoi dati, gli agenti usavano in genere circa 4 volte i token di una chat, e i sistemi multi-agente (un modello che ne coordina altri) circa 15 volte.

## L'esempio con i conti

Prezzi di Claude Sonnet 5.5, per milione di token, al 14 dicembre 2026:

| Voce | Prezzo (USD) |
| --- | --- |
| Input | 2,00 |
| Scrittura in cache, 5 minuti | 2,50 |
| Lettura dalla cache | 0,10 |
| Output | 10,00 |

Senza alcuna ottimizzazione:

- input: 183.500 × 2 $ / 1.000.000 = 0,367 $;
- output: 3.700 × 10 $ / 1.000.000 = 0,037 $;
- **totale: 0,404 $ per compito**.

Con 1.000 compiti al giorno sono 404 $ al giorno. L'input è il 91% del conto.

## Il prompt caching

Il **prompt caching** permette al fornitore di riutilizzare l'elaborazione della parte iniziale di un prompt che ha già visto. Paghi un po' di più per memorizzarla e molto meno per rileggerla.

Nell'API di Claude, una scrittura in cache di 5 minuti costa 1,25 volte il prezzo dell'input e una di 1 ora 2 volte. La lettura costa 0,1 volte sulla maggior parte dei modelli, ma 0,05 volte su Sonnet 5.5 e Opus 5.5. Il modo più semplice per attivarlo è un campo in cima alla richiesta:

```python
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    cache_control={"type": "ephemeral"},  # cache automatica
    system=SYSTEM_PROMPT,
    tools=TOOLS,
    messages=messages,
)
```

Nell'esempio, la prima chiamata scrive 8.000 token in cache. Ciascuna delle nove successive legge ciò che la precedente ha memorizzato e scrive solo i 2.300 token nuovi. In tutto: 28.700 token scritti e 154.800 letti.

- scritture: 28.700 × 2,50 $ / 1.000.000 = 0,07175 $;
- letture: 154.800 × 0,10 $ / 1.000.000 = 0,01548 $;
- output: 0,037 $;
- **totale: 0,124 $ per compito, il 69% in meno**.

Ora l'output è il 30% del conto, contro il 9% di prima. Nello studio citato, l'output era solo dall'1% al 5% dei token ma, con il framework per agenti OpenHands, il 26% dei dollari, e le stesse esecuzioni di Sonnet 5 sarebbero costate 5,5 volte tanto senza gli sconti della cache.

### Come rompere la cache senza accorgersene

La cache confronta un **prefisso** esatto: la richiesta dall'inizio, nell'ordine strumenti, system prompt, messaggi. Cambia qualcosa all'inizio e tutto ciò che segue viene ricalcolato.

Immagina di mettere l'ora corrente in cima al system prompt. Ogni chiamata riscrive l'intero prompt e non lo legge mai:

- 183.500 × 2,50 $ / 1.000.000 + 0,037 $ = **0,496 $ per compito**.

È il 23% *in più* rispetto a non usare affatto la cache.

Controlla questi punti:

- **Metti in fondo il contenuto variabile.** Orari, nomi utente e ID delle richieste vanno dopo la parte stabile.
- **Non modificare gli strumenti a metà compito.** Cambiare nomi, descrizioni o parametri invalida tutta la cache.
- **Mantieni stabile la serializzazione.** Alcuni linguaggi riordinano le chiavi JSON, e il prefisso cambia.
- **Tieni d'occhio l'orologio.** La durata predefinita è di 5 minuti, contati dall'inizio della richiesta che ha scritto o letto la voce. Ogni uso la rinnova. Se uno strumento o un'approvazione umana richiedono di più, valuta l'opzione da 1 ora.
- **Rispetta il minimo.** I prompt brevi non vengono memorizzati: la soglia è di 512 token su Sonnet 5.5 e Haiku 5.5, e di 4.096 su Haiku 4.5.
- **Chiamate in parallelo.** La voce è disponibile solo dopo l'inizio della prima risposta. Invia una richiesta e solo dopo lancia le altre.
- **Turni molto lunghi.** La ricerca risale al massimo di 20 blocchi di contenuto da un breakpoint (il punto segnato per la cache). Se un turno ne aggiunge di più, imposta un secondo breakpoint.

Altri fornitori funzionano diversamente. La documentazione di OpenAI, per esempio, indica un minimo di 1.024 token, una durata predefinita di almeno 30 minuti e una scrittura a 1,25 volte il prezzo per GPT-5.6 e successivi, con l'input in cache scontato fino al 95% a seconda del modello. Leggi la pagina del modello che usi.

## Invia meno

La cache rende economico il testo ripetuto. Non inviarlo costa ancora meno.

Nell'esempio, supponi che il tuo strumento restituisca 500 token a passo invece di 2.000, perché filtra le righe, restituisce solo la sezione pertinente o pagina i risultati. L'input scende a 116.000 token. Il costo passa da 0,404 $ a 0,269 $ senza cache, e da 0,124 $ a 0,085 $ con la cache.

Vale la pena controllare perché i risultati degli strumenti possono essere voluminosi. La pagina dei prezzi di Anthropic stima circa 2.500 token per una pagina web media da 10 kB e 25.000 per una pagina di documentazione da 100 kB. Una di queste, scaricata presto, viaggia in tutte le chiamate successive.

Passi pratici:

- dai a ogni strumento un limite di dimensione del risultato e un modo per chiederne ancora;
- togli gli strumenti che l'agente non usa;
- chiedi risposte brevi quando basta una risposta breve, perché l'output è il token più caro;
- nelle ricerche con molti documenti intermedi, valuta un subagente che li legga e restituisca solo un riassunto. Misura, perché anche i subagenti consumano token.

## Manda le richieste facili a un modello piccolo

Il **routing** consiste nel classificare la richiesta e poi inviarla al modello adatto. La guida di Anthropic sugli agenti cita proprio questo caso: domande facili e frequenti a un modello più piccolo, quelle difficili o insolite a uno più capace.

Claude Haiku 5.5 costa 0,10 $ per milione di token di input e 0,50 $ per milione di output per prompt fino a 100.000 token. Oltre questa soglia l'intera richiesta è fatturata a 0,50 $ e 2,50 $. Lo stesso compito in 10 passi su Haiku 5.5, con cache, costa **0,0070 $**, contro 0,124 $ su Sonnet 5.5.

Supponi ora, sempre a titolo illustrativo, 1.000 compiti al giorno, il 70% inviato a Haiku e il 30% a Sonnet:

| Scenario | Costo al giorno (USD) |
| --- | --- |
| Tutto su Sonnet 5.5, con cache | 124,23 |
| Con routing e una piccola chiamata di classificazione | 42,22 |
| Con routing, e il 10% dei compiti di Haiku rifatto su Sonnet | 50,91 |

Si presume che il classificatore legga 500 token e ne scriva 20 su Haiku, per circa 0,06 $ ogni 1.000 compiti. La terza riga conta: un modello economico che fallisce e va rifatto si paga due volte. Qui il routing fa ancora risparmiare il 59%, ma dipende interamente dal tuo tasso di fallimento, che solo i tuoi test possono dirti.

La ricerca sul tema è incoraggiante ma più ristretta del tuo caso. L'articolo RouteLLM riporta riduzioni di costo di oltre 2 volte in alcuni casi senza perdita di qualità, su benchmark standard, non su cicli con strumenti. Non dare per scontato lo stesso numero per un ciclo con strumenti.

Prima di attivare il routing, prepara un piccolo insieme di compiti reali con un criterio chiaro di successo o fallimento, eseguilo su entrambi i modelli e confronta il **costo per compito completato**, non per chiamata. Evita anche di cambiare modello a metà compito senza misurare, perché potresti perdere la cache costruita.

## Metti in batch ciò che può aspettare

La **Batch API** elabora le richieste in modo asincrono con uno sconto del 50% su input e output. Anthropic dice che la maggior parte dei batch termina in meno di un'ora, ma un batch può richiedere fino a 24 ore, e le richieste non elaborate entro quel termine scadono.

È adatta al lavoro che nessuno sta aspettando: classificazioni notturne, riassunti in massa, esecuzioni di valutazione. Per esempio, 10.000 documenti da 3.000 token di input e 300 di output ciascuno, su Haiku 5.5, costano 4,50 $ normalmente e 2,25 $ in batch. Su Sonnet 5.5, 90 $ e 45 $.

Si adatta male al ciclo di un agente, perché ogni passo ha bisogno del risultato precedente. Lo sconto si somma a quello della cache, ma nei batch i cache hit non sono garantiti: Anthropic riferisce che gli utenti ottengono tipicamente tra il 30% e il 98%.

## Fissa dei limiti

Un ciclo può sfuggire di mano: uno strumento che continua a fallire, un modello che continua a cercare. Metti limiti a più livelli.

1. **Per risposta:** `max_tokens` limita l'output di una chiamata.
2. **Per compito:** limita le chiamate al modello e agli strumenti. Anthropic osserva che è comune includere condizioni di arresto, come un numero massimo di iterazioni. LangChain, per esempio, offre un middleware apposito:

```python
from langchain.agents.middleware import ModelCallLimitMiddleware

ModelCallLimitMiddleware(run_limit=15, exit_behavior="end")
```

3. **Per organizzazione o workspace:** imposta un tetto di spesa mensile nella console. Quando il tuo limite è raggiunto, l'API di Claude rifiuta le richieste, quindi prevedi un avviso prima di quel punto.

Scegli il limite dei passi in base ai dati. Un tetto troppo stretto interrompe esecuzioni che sarebbero riuscite, e le hai già pagate. Guarda prima quante chiamate usano i compiti andati a buon fine, poi fissa il tetto con un certo margine.

## Misura prima e dopo

Ogni risposta dell'API di Claude contiene un blocco `usage`. Con la cache, `input_tokens` conta solo ciò che non è stato né letto dalla cache né scritto in cache, quindi l'input totale è la somma di tre campi.

```python
# USD per milione di token, Claude Sonnet 5.5, 14 dicembre 2026
PRICE = {"input": 2.00, "write": 2.50, "read": 0.10, "output": 10.00}


def call_cost(usage):
    return (
        usage.input_tokens * PRICE["input"]
        + (usage.cache_creation_input_tokens or 0) * PRICE["write"]
        + (usage.cache_read_input_tokens or 0) * PRICE["read"]
        + usage.output_tokens * PRICE["output"]
    ) / 1_000_000
```

La funzione copre solo le scritture da 5 minuti, senza batch, regione o tariffe degli strumenti server. Registra il valore a ogni chiamata con l'ID del compito, il modello, il numero del passo e l'esito. Poi guarda:

- costo per compito completato, mediana e coda costosa;
- chiamate al modello per compito;
- quota di input letta dalla cache (vicina a zero significa che qualcosa la rompe);
- quale strumento restituisce più token.

Per stimare prima di inviare, l'endpoint di conteggio dei token è gratuito, con limiti di richiesta propri. Restituisce una stima e non applica la logica della cache.

## Da dove cominciare

1. Registra il costo per compito.
2. Attiva la cache e verifica che compaiano letture.
3. Riduci i risultati più grandi degli strumenti.
4. Aggiungi limiti di passi e di spesa.
5. Prova un modello più piccolo sui tuoi compiti, poi attiva il routing.
6. Sposta in batch il lavoro offline.

I limiti di questi consigli sono chiari. L'esempio presume passi regolari, cache calda e nessun nuovo tentativo, mentre le esecuzioni reali sono irregolari: lo stesso compito può costare il doppio al secondo giro. Usa i conti per capire quale leva conta, e i tuoi log per sapere quanto fa risparmiare.

## Fonti

- [Pricing, Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): prezzi di modelli, cache, batch e ricerca web, costo degli strumenti, nota sul tokenizer, prezzi dei prompt lunghi, stime della dimensione delle pagine.
- [Prompt caching, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching): cache automatica, durata, lunghezze minime, invalidazione, finestra di ricerca, campi di utilizzo.
- [Batch processing, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing): sconto, tempi, scadenza e cache hit nei batch.
- [Token counting, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/token-counting): endpoint gratuito, stime, nessuna logica di cache.
- [Rate limits, Claude Platform Docs](https://platform.claude.com/docs/en/api/rate-limits): tetti di spesa per organizzazioni e workspace.
- [Building effective agents, Anthropic](https://www.anthropic.com/research/building-effective-agents): routing e condizioni di arresto.
- [How we built our multi-agent research system, Anthropic](https://www.anthropic.com/research/multi-agent-research-system): consumo di token di agenti e sistemi multi-agente rispetto alla chat.
- [How Do AI Agents Spend Your Money?, arXiv 2604.22750](https://arxiv.org/html/2604.22750v4): peso dell'input, variabilità tra esecuzioni, quota dell'output ed effetto della cache.
- [RouteLLM: Learning to Route LLMs with Preference Data, arXiv 2406.18665](https://arxiv.org/abs/2406.18665): risparmio ottenuto instradando tra due modelli.
- [Prompt caching, OpenAI API](https://developers.openai.com/api/docs/guides/prompt-caching): come un altro fornitore fa pagare e conserva i prompt in cache.
- [Prebuilt middleware, LangChain docs](https://docs.langchain.com/oss/python/langchain/middleware/built-in): limiti alle chiamate di modelli e strumenti.
