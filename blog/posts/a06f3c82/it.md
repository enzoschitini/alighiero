Cambi una riga nel prompt del tuo agente. Provi tre domande, le risposte sembrano migliori e rilasci. Una settimana dopo qualcuno ti segnala che l'agente ha smesso di controllare l'identità del cliente prima di annullare gli ordini. Con quelle tre domande non avresti potuto accorgertene.

Una **valutazione** (o "eval") è un test per un sistema di IA: gli dai un input e applichi una logica di correzione a ciò che esce. La parte difficile non è eseguirla. È costruirne una che non ti dica quello che speravi di sentire. Questo articolo parla di questo, e arriva a qualcosa di abbastanza piccolo da fare in settimana: 20 casi.

## Le parole che servono

Un agente è un modello che lavora in ciclo: chiama strumenti, legge i risultati, modifica cose e decide il passo successivo. La guida di Anthropic sugli eval per agenti (gennaio 2026) usa un vocabolario che conviene adottare:

- Un **task** (o caso di test) è un singolo test con input e criteri di successo definiti.
- Un **trial** è un tentativo su un task. Lo stesso task può averne molti.
- Un **grader** è la logica che assegna un punteggio a un aspetto di un trial. Un task può averne diversi.
- Il **transcript**, detto anche **trace** o **traiettoria**, è la registrazione completa di un trial: messaggi, chiamate agli strumenti, risultati intermedi.
- L'**esito** (*outcome*) è lo stato finale del mondo quando il trial termina.
- Una **suite** è un insieme di task che misurano comportamenti affini.

La distinzione tra transcript ed esito è la più importante. Un agente per le prenotazioni può scrivere "il suo volo è prenotato" alla fine del transcript. L'esito è se nel database esiste una prenotazione.

## Parti da 20 casi

Molti team rimandano gli eval perché immaginano di aver bisogno di centinaia di task. Il consiglio di Anthropic è che da 20 a 50 task semplici, presi da errori reali, sono un ottimo inizio, perché nelle prime fasi le modifiche a un agente hanno di solito effetti grandi, visibili anche con un campione ridotto.

Dove trovarli:

1. Nei controlli che già fai a mano prima di un rilascio.
2. In segnalazioni di bug, messaggi all'assistenza e reclami.
3. Nei task che gli utenti provano più spesso.
4. In alcuni casi in cui l'agente **non** deve fare una certa cosa.

Il quarto punto si dimentica facilmente. Se ogni caso sulla ricerca è uno in cui l'agente deve cercare, ottimizzerai felicemente fino a ottenere un agente che cerca per qualsiasi cosa. Metti alla prova entrambe le direzioni.

Scrivi ogni caso come dato, così il codice può eseguirlo:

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

Prima di fidarti di un caso, controlla tre cose:

- **Due persone darebbero lo stesso verdetto.** Se due esperti del settore possono non essere d'accordo su promosso o bocciato, il task è ambiguo, e l'ambiguità diventa rumore nel punteggio.
- **Tutto ciò che il grader controlla è scritto nel task.** L'agente non deve essere bocciato per aver ignorato un requisito che nessuno gli ha dato.
- **Esiste una soluzione di riferimento**, un output sicuramente corretto che supera tutti i grader. Dimostra che il task è risolvibile e che il grader funziona.

Infine, fai partire ogni trial da un ambiente pulito. File rimasti, dati in cache o un database modificato dall'esecuzione precedente fanno dipendere il risultato dall'ordine dei test. Anthropic racconta che in alcuni eval interni Claude ha ottenuto un vantaggio indebito leggendo la cronologia git dei trial precedenti.

## Leggi le trace prima di scrivere i grader

Viene voglia di partire da un elenco di metriche come "utilità" o "accuratezza". Parti invece dalle trace del tuo agente. La FAQ sugli eval di Hamel Husain la chiama **analisi degli errori** e la descrive come l'attività più importante in assoluto:

1. Raccogli trace rappresentative.
2. Leggile e annota liberamente ciò che è andato storto. Segna il **primo** errore di ogni trace, perché quelli successivi spesso ne derivano.
3. Raggruppa le note in categorie: strumento sbagliato, vincolo dimenticato, fatto inventato e così via.
4. Conta ogni categoria.

I conteggi dicono quali grader vale la pena costruire. Husain suggerisce un bacino di lavoro di circa 100 trace diverse, con almeno le prime 30 annotate da te prima che un LLM proponga qualcosa, perché le sue ipotesi non guidino il tuo giudizio. Se non hai ancora utenti, i 20 casi e le loro trace sono il punto di partenza.

## Il grader giusto per ogni controllo

I tipi di grader sono tre, e alla maggior parte degli agenti serve una combinazione.

| Grader | Adatto a | Debole su |
|---|---|---|
| Codice | Stato esatto, chiamate agli strumenti richieste o vietate, formato, limiti di turni o token | Varianti valide che non avevi previsto, questioni di giudizio |
| Modello (LLM come giudice) | Tono, completezza, affermazioni sostenute dalle fonti | Varia tra un'esecuzione e l'altra, costa di più, va calibrato |
| Umano | Casi ambigui, definire cosa è "buono", controllare il giudice | Lento, costoso, non scala |

Una regola di buon senso: il codice dove il codice può decidere, un modello dove non può, e le persone per tenere onesto il modello.

Ecco un grader in codice per il caso dell'annullamento. Riceve lo stato prima e dopo il trial e l'elenco delle chiamate agli strumenti:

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

Restituisce tre booleani separati, non un voto unico e mescolato. Quando un trial fallisce, vedi quale promessa è stata infranta. Il promosso/bocciato costringe anche a decidere: in una scala da 1 a 5, il confine tra 3 e 4 si sposta da un valutatore all'altro. Se vuoi un punteggio parziale, conta controlli binari separati.

### Grader basati su modello: controlla il controllore

Un grader basato su modello è un altro sistema con un LLM, quindi ha bisogno di un proprio test. Lo studio più noto sull'idea (Zheng e colleghi, 2023) ha rilevato che GPT-4 concordava con le preferenze umane in oltre l'80% dei casi, più o meno quanto gli umani concordavano tra loro. Lo stesso articolo ha misurato distorsioni serie:

- **Distorsione di posizione.** Scambiando l'ordine di due risposte, GPT-4 ha mantenuto il verdetto solo nel 65% dei casi con il prompt di default.
- **Distorsione di verbosità.** Quando una risposta veniva gonfiata con ripetizioni, senza informazioni nuove, il giudice ci cascava nell'8,7% dei casi con GPT-4 e nel 91,3% con GPT-3.5 e Claude-v1.

Sono modelli vecchi e quei numeri non vanno trasferiti a quelli attuali. La lezione sì: un giudice ha le sue abitudini, e le scopri solo mettendolo alla prova.

Per calibrarne uno:

1. Dagli una domanda ristretta, con risposta promosso o bocciato, un giudice per ogni tipo di errore.
2. Dagli una via d'uscita, per esempio "Unknown", quando nella trace manca l'informazione.
3. Etichetta esempi a mano. Husain ne consiglia da 100 a 200 per ogni modalità di errore.
4. Dividili: una parte per scrivere il prompt, una per affinarlo e un **test set** che tocchi solo alla fine.
5. Riporta due numeri separati: la quota di errori veri che il giudice intercetta (tasso di veri positivi) e la quota di output buoni che lascia passare (tasso di veri negativi).

Perché due numeri? Se 90 output su 100 vanno bene, un giudice che approva tutto è d'accordo con te nel 90% dei casi e non intercetta nulla.

Con soli 20 casi non si calibra un giudice come si deve. Comincia con grader in codice e con la tua lettura, e aggiungi un giudice quando un errore continua a ripresentarsi e il codice non riesce a rilevarlo.

### Grader umani

Per un team piccolo, Husain suggerisce un solo esperto del settore come voce finale su cosa è accettabile. Con più annotatori, falli prima etichettare gli stessi esempi in modo indipendente e misura quanto concordano prima di discuterne.

## Esito o traiettoria?

Va valutato dove l'agente è arrivato o come ci è arrivato?

Anthropic sconsiglia di pretendere una sequenza esatta di chiamate: gli agenti trovano regolarmente strade valide che chi ha scritto il test non aveva immaginato, e i test diventano fragili. Il consiglio è che spesso conviene valutare ciò che l'agente ha prodotto più che il percorso seguito. L'azienda riporta anche un caso in cui Claude Opus 4.5 è risultato "bocciato" in un task di prenotazione aerea perché aveva trovato nella policy una scappatoia che in realtà serviva meglio l'utente.

Ma anche l'esito da solo può mentire. Gli autori di τ-bench, un benchmark in cui gli agenti assistono clienti simulati, correggono soprattutto confrontando il database finale con quello atteso, e fanno notare che il punteggio pieno può essere necessario ma non sufficiente: l'agente potrebbe registrare un reso senza la conferma esplicita richiesta dalla policy.

Controlla dunque il percorso solo dove fa parte del requisito: verificare prima di annullare, chiedere prima di spendere, non chiamare mai uno strumento distruttivo. Il pacchetto `agentevals` di LangChain rende esplicito il grado di severità (secondo la documentazione di dicembre 2026):

| Modalità | Passa quando | Uso tipico |
|---|---|---|
| `strict` | Stesse chiamate, stesso ordine | Una sequenza obbligatoria |
| `unordered` | Stesse chiamate, in qualsiasi ordine | Raccolta di informazioni |
| `subset` | Nessuno strumento oltre il riferimento | Limitare l'ambito |
| `superset` | Almeno gli strumenti di riferimento, extra ammessi | Azioni minime richieste |

Per default richiede anche argomenti identici nelle chiamate, vincolo che si può allentare. Nella maggior parte dei casi bastano "controllo dell'esito più una o due regole sull'ordine".

## Una sola esecuzione prova poco

Lo stesso input può produrre esecuzioni diverse. Ci si potrebbe aspettare che impostare la **temperature** (la manopola della casualità nel campionamento) a 0 risolva. Non è detto. In un esperimento del 2025, Thinking Machines Lab ha posto a un modello la stessa domanda 1.000 volte a temperature 0 e ha ottenuto 80 risposte diverse. La causa principale individuata: i server elaborano le richieste a lotti (*batch*), la dimensione del lotto cambia con il carico, e i calcoli non erano progettati per dare risultati identici al variare del lotto.

In un agente basta una parola diversa per portare a un'altra chiamata a uno strumento, e tutto ciò che segue cambia. Quindi esegui ogni caso più volte e conta.

Due indicatori rispondono a domande diverse:

- **pass@k**: la probabilità che almeno uno di k tentativi riesca. Utile quando puoi generare più candidati e verificarli.
- **pass^k** ("pass hat k"): la probabilità che tutti i k tentativi riescano. Utile quando ogni utente ha un solo tentativo e si aspetta che funzioni.

Divergono in fretta. Con il 75% di successo per trial, la probabilità di tre successi di fila è circa il 42%. Nell'articolo di τ-bench (giugno 2024), GPT-4o con *function calling* risolveva circa il 61% dei task retail e il 35% di quelli sulle compagnie aeree con un solo tentativo, e nel retail il suo pass^8 scendeva a circa il 25%.

Se hai eseguito un caso `n` volte ed è passato `c` volte, l'articolo di τ-bench fornisce queste stime:

```python
from math import comb


def pass_hat_k(c, n, k):
    """Riescono tutti i k tentativi."""
    return comb(c, k) / comb(n, k)


def pass_at_k(c, n, k):
    """Riesce almeno uno dei k tentativi."""
    return 1 - comb(n - c, k) / comb(n, k)


# 4 successi su 5 trial
print(pass_hat_k(4, 5, 3))  # 0.4
print(pass_at_k(4, 5, 3))   # 1.0
```

La media su tutti i casi è il numero della suite. Cinque trial per 20 casi fanno 100 esecuzioni: annota costo e durata di un giro completo.

## La differenza è reale?

Supponiamo che il vecchio prompt superi 16 casi su 20 e il nuovo 17. Sembra un progresso. È un caso, cioè 5 punti percentuali.

Un intervallo di confidenza approssimato al 95% per un tasso di successo `p` su `n` casi indipendenti è `p ± 1.96 × √(p(1−p)/n)`, l'approssimazione normale usata nell'articolo di Evan Miller sulle barre d'errore negli eval. Per 16 su 20 viene circa 80% ± 18 punti. Con 80 casi allo stesso tasso, circa ± 9. L'approssimazione è grezza con campioni piccoli e tassi vicini a 0% o 100%, ma il punto resta: 20 casi non distinguono l'80% dall'85%. Ripetere ogni caso riduce il rumore dovuto all'agente, ma non aggiunge situazioni nuove.

Miller raccomanda anche di confrontare due versioni **caso per caso**, non solo sui totali. Passare da 16 a 17 può voler dire una correzione e nient'altro, oppure tre correzioni e due nuove rotture. Stampa l'elenco dei casi che hanno cambiato esito e leggi quelle trace.

## Controlli di regressione

Anthropic distingue due tipi di suite:

- Gli **eval di capacità** chiedono cosa sa fare l'agente. Devono partire da un tasso di successo basso, così c'è qualcosa da scalare.
- Gli **eval di regressione** chiedono se sa ancora fare ciò che faceva. Devono passare quasi al 100%.

Quando un caso di capacità passa in modo affidabile, spostalo nell'insieme di regressione. Poi stabilisci cosa fa partire un giro: un cambio di prompt, di strumento, di descrizione di uno strumento o di modello. Una routine praticabile:

1. Conserva i risultati dell'ultima versione accettata, per caso e per trial.
2. Esegui la suite sulla candidata con gli stessi casi e lo stesso numero di trial.
3. Blocca il rilascio a qualsiasi violazione di una regola critica, come agire senza verifica, anche una sola volta.
4. Per il resto, riesamina ogni caso in cui i successi sono calati.
5. Quando un utente segnala un errore nuovo, aggiungilo come caso.

Una suite sempre al 100% protegge ancora dalle regressioni, ma non dice più dove migliorare. Aggiungi casi più difficili.

## Sette modi di ingannarsi

- **Fidarsi del punteggio senza leggere i transcript.** Il grader potrebbe scartare risposte valide. Anthropic racconta che Claude Opus 4.5 aveva ottenuto il 42% su CORE-Bench finché un ricercatore non ha trovato vari problemi, tra cui un grader che penalizzava "96.12" quando si aspettava "96.124991…" e specifiche ambigue dei task; dopo le correzioni e con una configurazione meno vincolata, il punteggio è stato del 95%.
- **Mettere a punto il giudice sugli stessi esempi che riporti.** Tieni da parte un test set.
- **Provare solo la direzione favorevole.** Includi casi in cui l'agente deve astenersi.
- **Cambiare insieme casi e agente.** Il confronto non è più possibile.
- **Riportare una media che nasconde un errore critico.** Le regole critiche vanno riportate a parte.
- **Condividere stato tra i trial.** Ripristina l'ambiente.
- **Ottimizzare per il 100%.** Una suite che superi sempre è probabilmente troppo facile.

## Cosa un eval non ti dice

I tuoi casi sono le situazioni a cui hai pensato. Il monitoraggio in produzione, i riscontri degli utenti e la lettura delle conversazioni vere trovano le altre. Gli eval automatici possono dare una falsa sicurezza quando non corrispondono all'uso reale del prodotto.

Anche tra chi ci lavora il metodo è discusso. Anthropic consiglia di scrivere eval che definiscano le capacità prima che l'agente le abbia. Husain in genere lo sconsiglia e preferisce grader per errori che hai effettivamente osservato. I due approcci coincidono sul punto di partenza che puoi applicare oggi: raccogliere errori reali, decidere cosa significa "superato" per ciascuno, eseguirli più di una volta e leggere cosa è successo.

## Fonti

- [Demystifying evals for AI agents (Anthropic)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): vocabolario, l'inizio con 20-50 task, tipi di grader, suite di capacità e di regressione, esito più che percorso, isolamento dell'ambiente, gli esempi di CORE-Bench e della prenotazione aerea.
- [AI Evals: Everything You Need to Know (Hamel Husain)](https://hamel.dev/blog/posts/evals-faq/): analisi degli errori, numero di trace ed etichette, giudizi binari, calibrazione del giudice, l'esperto unico, la posizione sullo sviluppo guidato dagli eval.
- [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/html/2406.12045v1): pass^k e il suo stimatore, i risultati del 2024, la correzione sullo stato del database e i suoi limiti.
- [Defeating Nondeterminism in LLM Inference (Thinking Machines Lab)](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/): l'esperimento a temperature 0 e la spiegazione legata alla dimensione del lotto.
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/html/2306.05685v4): accordo del giudice con gli umani, dati sulle distorsioni di posizione e di verbosità.
- [Agent Evals (documentazione LangChain)](https://docs.langchain.com/oss/python/langchain/test/evals): le quattro modalità di confronto delle traiettorie e il trattamento di default degli argomenti.
- [Adding Error Bars to Evals (Evan Miller)](https://arxiv.org/html/2411.00640v1): intervalli di confidenza e confronto caso per caso tra due versioni.
