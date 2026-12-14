Esce un modello nuovo, un grafico lo mette in cima e qualcuno chiede se conviene passare a quello. Oppure parti da zero, con una dozzina di nomi, prezzi che differiscono anche di 80 volte e nessun modo evidente per capire quale differenza conterà per i tuoi utenti. Le classifiche pubbliche non rispondono. Rispondono, in buona parte, i tuoi requisiti e un piccolo insieme di test preparato da te.

Questo articolo propone un ordine di lavoro: scartare i modelli in base ai requisiti irrinunciabili, confrontare quelli rimasti per prezzo, latenza e lunghezza del contesto, trattare i benchmark come indizi e decidere con una valutazione costruita in casa. Una **valutazione**, o **eval**, è semplicemente un test ripetibile: degli input, una regola per giudicare gli output e un punteggio.

Nomi dei modelli, prezzi e condizioni riportati qui sotto sono stati letti sulle pagine dei fornitori il **14 dicembre 2026**. Cambiano in fretta: controlla i link prima di decidere.

## Parti da ciò che esclude un modello

Prima di confrontare la qualità, metti per iscritto le condizioni che il modello deve rispettare. Ognuna elimina candidati senza spendere nulla.

- **Dati**: questo testo può uscire dalla tua infrastruttura? Se sì, per quanto tempo può conservarlo il fornitore, e in quale regione?
- **Input**: solo testo, oppure immagini, audio, documenti molto lunghi?
- **Latenza**: c'è una persona che aspetta davanti allo schermo, o il lavoro gira di notte?
- **Funzionalità**: il tool calling (il modello chiede al tuo codice di eseguire una funzione), l'output strutturato, la lingua in cui scrivono i tuoi utenti.
- **Budget**: il massimo che puoi spendere per ogni compito portato a termine, non per token.

Poi definisci la qualità come qualcosa di misurabile. La guida di Anthropic sui criteri di successo chiede criteri specifici, misurabili, raggiungibili e pertinenti: "classifica correttamente il 95% delle richieste di rimborso, senza promettere rimborsi fuori dalle regole" funziona, "risponde bene" no.

## Prezzo: leggi tutto il conto

Le API si pagano a **token**, un frammento di testo in media più piccolo di una parola. I token di input (ciò che invii) e quelli di output (ciò che il modello scrive) hanno prezzi distinti, e l'output costa di solito diverse volte di più.

Prezzi di listino per milione di token in dollari, fascia standard, al 14 dicembre 2026:

| Modello | Input | Output |
| --- | --- | --- |
| Claude Fable 5.2 | 8,00 | 40,00 |
| Claude Opus 5.5 | 4,00 | 20,00 |
| Claude Sonnet 5.5 | 2,00 | 10,00 |
| Claude Haiku 5.5 (prompt fino a 100.000 token) | 0,10 | 0,50 |
| GPT-6.3 Astra | 8,00 | 40,00 |
| GPT-6.2 Sol | 2,00 | 10,00 |
| GPT-6.1 Terra | 1,00 | 5,00 |
| GPT-6 Luna | 0,10 | 0,50 |
| Gemini 4 Carbon | 4,00 | 20,00 |
| Gemini 4 Neon | 3,00 | 15,00 |
| Gemini 4 Hydrogen | 1,50 | 7,50 |
| Gemini 3.8 Flash (fino al 31 dicembre 2026) | 0,75 | 3,75 |

Il 1º gennaio 2027 Gemini 3.8 Flash raddoppia, a 1,50 e 7,50.

Trasforma la tabella in una cifra mensile per il tuo carico di lavoro. Ipotizza 100.000 richieste al mese, ciascuna con 3.000 token di input e 500 di output: 300 milioni di token di input e 50 milioni di output. Senza sconti si arriva a circa 55 dollari con Haiku 5.5 o GPT-6 Luna, 1.100 con Sonnet 5.5 o GPT-6.2 Sol e 4.400 con Fable 5.2 o GPT-6.3 Astra.

Quattro cose falsano questa stima:

1. **Il conteggio dei token cambia da un modello all'altro.** Anthropic spiega che Claude 4.7 e successivi producono circa il 30% di token in più rispetto ai Claude precedenti per lo stesso testo. Conta sui tuoi dati, usando il campo sull'utilizzo restituito dall'API.
2. **Il ragionamento si paga come output.** Molti modelli "pensano" prima di rispondere. Google specifica che il prezzo di output di Gemini comprende i token di ragionamento. Un modello prolisso ed economico può costare più, a compito, di uno asciutto e caro.
3. **Sconti.** Anthropic, OpenAI e Google offrono l'elaborazione in batch al 50% in meno per i lavori che possono aspettare. Il prompt caching, che riutilizza un prefisso ripetuto come un lungo system prompt, abbassa ancora il costo dell'input, con regole diverse da un fornitore all'altro.
4. **Sovrapprezzi.** Le fasce più veloci e l'elaborazione regionale costano di più: il Fast mode di OpenAI vale il doppio della tariffa standard, e la residenza dei dati aggiunge il 10% sui modelli recenti.

Il numero da confrontare è il **costo per compito riuscito**: la spesa totale, tentativi ripetuti compresi, divisa per i compiti superati.

## Latenza: misura ciò che l'utente percepisce

Contano soprattutto due misure. Il **tempo al primo token** (TTFT) è l'attesa prima che compaia qualcosa. Il **tempo totale** è l'attesa per la risposta completa, e cresce con la lunghezza dell'output.

Anthropic definisce Haiku 5.5 "il più veloce", Sonnet 5.5 "veloce", Opus 5.5 e Fable 5.2 "moderati". Sono etichette relative, non millisecondi. Misura dalla tua regione, con i tuoi prompt, e guarda la coda lenta oltre al centro: la mediana (p50) descrive una richiesta tipica, il 95º percentile (p95) quella che fa rinunciare le persone.

Prima di cambiare modello, prova le leve meno costose:

- **Usa lo streaming**, così il testo appare mentre viene generato.
- **Accorcia** il prompt e chiedi risposte più brevi.
- **Abbassa il livello di effort.** Molti modelli attuali hanno un parametro che scambia profondità di ragionamento con velocità e costo. Anthropic osserva che regolarlo rende spesso più che cambiare modello.
- **Paga una fascia più veloce** solo dove i secondi valgono denaro. Il Fast mode di Claude promette fino a 2,5 volte la velocità di output, solo su alcuni modelli.

## Lunghezza del contesto: capienza non è comprensione

La **finestra di contesto** è la quantità di testo che il modello può considerare in una richiesta. I modelli Claude attuali della tabella qui sopra offrono 1 milione di token, con un massimo di 128.000 in output. I quattro modelli principali GPT-6 di OpenAI dichiarano 1,05 milioni, e Google indica una finestra di 1 milione per Gemini 4 Neon e Hydrogen.

Finestre simili possono produrre conti diversi. Claude Sonnet, Opus e Fable applicano la stessa tariffa per token su tutta la finestra, mentre Haiku 5.5 passa a 0,50 e 2,50 oltre i 100.000 token di prompt. Con GPT-6.2 Sol, una richiesta con più di 272.000 token di input paga il doppio sull'input e 1,5 volte sull'output, per l'intera richiesta.

Una finestra ampia dice che la richiesta verrà accettata, non che il modello troverà l'unica clausola che conta a pagina 300. Se il tuo caso dipende da documenti lunghi, metti documenti lunghi nell'eval, con la risposta collocata all'inizio, a metà e alla fine. Spesso è più economico e più preciso recuperare solo i passaggi pertinenti e inviare quelli.

## Privacy: leggi le condizioni del tuo piano preciso

"Non addestriamo sui tuoi dati" e "non conserviamo i tuoi dati" sono promesse diverse. Al 14 dicembre 2026:

- **API di OpenAI**: i dati non vengono usati per l'addestramento, a meno che tu non dia il consenso. I log per il monitoraggio degli abusi sono conservati per impostazione predefinita fino a 30 giorni, e alcune funzioni memorizzano dati finché non li cancelli. La zero data retention richiede un'approvazione preventiva.
- **API di Claude**: il centro privacy di Anthropic indica che input e output vengono cancellati entro 30 giorni, con eccezioni come le funzioni che archiviano file, le violazioni delle regole d'uso e gli obblighi di legge. La zero data retention si concorda con l'ufficio commerciale. I modelli Fable e Mythos richiedono la conservazione per 30 giorni, quindi il vecchio accordo di zero retention non li copre, salvo autorizzazione espressa di Anthropic.
- **API di Gemini**: nell'uso gratuito Google usa i tuoi contenuti per migliorare i prodotti, e revisori umani possono leggerli; le condizioni chiedono di non inviare dati sensibili. Nell'uso a pagamento ciò non avviene, anche se i prompt vengono registrati per un periodo limitato per individuare abusi. Nello Spazio economico europeo, in Svizzera e nel Regno Unito le condizioni sui dati del piano a pagamento valgono anche per la quota gratuita.

Se compri lo stesso modello tramite un fornitore cloud, possono valere le sue condizioni al posto di quelle di chi ha creato il modello.

## Pesi aperti o modello ospitato

Un modello **ospitato** si usa attraverso l'API di qualcun altro. Un modello **a pesi aperti** (open-weight) è uno di cui puoi scaricare i parametri addestrati ed eseguirli da te. Questo non implica che i dati di addestramento siano pubblici, e le licenze variano: leggi quella del modello specifico.

Alcuni esempi con la licenza permissiva Apache 2.0:

- **gpt-oss-120b e gpt-oss-20b** (OpenAI): secondo la model card, il più grande sta su una sola GPU da 80 GB e il più piccolo gira con 16 GB di memoria.
- **Gemma 4** (Google, aprile 2026): presentato in quattro taglie, da quella per smartphone fino a 31B, con finestre di contesto da 128K a 256K.
- **Qwen4-35B-A3B** (Alibaba, dicembre 2026): 35B di parametri con 3B attivi per token, più componenti ausiliari, e una finestra nativa di 1 milione di token.

Scegli i pesi aperti quando i dati devono restare sulle tue macchine, quando ti serve fare fine-tuning o congelare una versione precisa, o quando il volume è alto e costante. Scegli il modello ospitato quando il volume è piccolo o irregolare, quando vuoi i modelli più forti o quando nel gruppo nessuno vuole occuparsi di GPU.

Ospitare in proprio non è gratis. Confronta onestamente:

```text
costo in proprio per milione di token =
    costo orario della macchina / (token serviti all'ora / 1.000.000)
```

"Token serviti all'ora" significa il tuo traffico reale, non il picco della demo di un fornitore. Una GPU ferma costa comunque. Aggiungi il tempo di chi la gestisce. E se usi un modello aperto tramite un host terzo, i tuoi dati vanno a quell'host: il vantaggio di privacy dell'hosting in proprio sparisce.

## Leggi i benchmark come indizi

Un **benchmark** è un'eval pubblica usata per confrontare i modelli. Aiuta a fare una rosa di candidati. Per la scelta finale è una prova debole, per ragioni documentate.

- **Contaminazione.** A febbraio 2026 OpenAI ha smesso di pubblicare i risultati su SWE-bench Verified, un benchmark di programmazione molto diffuso: tutti i modelli di frontiera testati avevano visto in addestramento parte dei problemi o delle soluzioni, e almeno il 59,4% di un campione esaminato aveva test difettosi.
- **Compiti rotti.** A luglio 2026 OpenAI ha stimato che era rotto anche circa il 30% di SWE-Bench Pro, il sostituto che aveva consigliato, e ha ritirato il consiglio.
- **Rumore di configurazione.** Anthropic ha rilevato che le risorse di calcolo concesse a un agente spostavano i punteggi su Terminal-Bench 2.0 di 6 punti percentuali, e ha invitato a diffidare dei vantaggi inferiori a 3 punti quando le configurazioni non sono documentate e allineate.
- **Classifiche pilotate.** "The Leaderboard Illusion" (2025) ha segnalato che i test privati permettevano ad alcuni fornitori di scegliere la variante migliore per Chatbot Arena, una classifica basata sui voti degli utenti, comprese 27 varianti private testate da Meta prima di Llama 4.

Chiediti quindi: il compito somiglia al mio? Chi l'ha eseguito, con quali impostazioni? Il distacco è più grande del rumore? C'è almeno una barra d'errore?

## Costruisci una piccola eval tua

Serve meno di quanto pensi. Per gli agenti, secondo Anthropic, 20-50 compiti presi da errori reali sono un ottimo inizio.

1. **Raccogli casi veri**: ticket di assistenza, segnalazioni di bug, i controlli che già fai a mano. Togli i dati personali che non servono.
2. **Includi i casi negativi.** Quelli in cui il modello deve rifiutare, dire che non sa o non chiamare uno strumento.
3. **Definisci superato o fallito** in modo che due persone competenti siano d'accordo.
4. **Correggi con il codice** ogni volta che puoi: corrispondenza esatta, un campo obbligatorio, un test che gira. Usa un modello come giudice solo per ciò che il codice non può controllare, con una griglia chiara, e prima confronta i suoi voti con i tuoi.
5. **Conserva una risposta di riferimento** che superi la prova, per dimostrare che compito e correttore funzionano.
6. **Esegui ogni caso più volte**, perché le risposte cambiano da un'esecuzione all'altra.
7. **Leggi i fallimenti.** Alcuni saranno colpa del correttore.

Questo script tiene la contabilità. Collega il client della tua API in `call`:

```python
import json
import math
import statistics
import time

# USD per milione di token (input, output), letti il 14 dicembre 2026.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # prompt fino a 100.000 token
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
    # Margine calcolato sul numero di casi: le ripetizioni non sono casi nuovi.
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

Ogni riga di `cases.jsonl` è un caso:

```json
{"prompt": "Can I return an opened item after 40 days?", "must_include": ["30 days"], "must_not_include": ["refund approved"]}
```

Il confronto tra stringhe è volutamente rozzo. Sostituisci `passed` con ciò che giudica davvero il tuo compito.

### Non leggere troppo in un campione piccolo

Il margine nello script è l'approssimazione consueta per una proporzione. Con l'80% di successi vale circa 11 punti con 50 casi, 5,5 con 200 e 2,5 con 1.000. È grossolana con campioni piccoli o percentuali vicine a 0% o 100%, dove può perfino dare zero.

Insomma, 50 casi distinguono un modello che supera il 60% da uno che supera il 90%, non l'82% dall'85%. Quando due modelli affrontano gli stessi casi, guarda quelli su cui divergono e leggili. "Adding Error Bars to Evals" di Evan Miller tratta la statistica a dovere.

Conta anche la quota di casi superati in tutti i tentativi. Un assistente che ha ragione il 75% delle volte supera tre tentativi di fila solo nel 42% circa dei casi, se i tentativi sono indipendenti.

## Decidi, e continua a decidere

1. Filtra in base ai requisiti irrinunciabili.
2. Scegli tre candidati: uno piccolo, uno medio e uno grande. Aggiungi un modello a pesi aperti, se per te è praticabile.
3. Esegui l'eval con i tuoi prompt veri, adattando ciascuno in modo equo: un prompt cucito sul modello A penalizza il modello B.
4. Prendi il **modello più economico che supera la tua soglia** di qualità e latenza.
5. Se falliscono solo i casi difficili, valuta il routing: un modello piccolo gestisce la maggior parte delle richieste e passa oltre le altre. Metti alla prova anche il router.

Poi preparati ai cambiamenti. Fissa gli ID esatti dei modelli, tieni l'eval nel repository e rieseguila a ogni modifica. La pagina dei prezzi di Google mostra perché: Gemini 4 Argon è deprecato, e dal 15 dicembre 2026 le richieste a quel modello vengono instradate su Gemini 4 Carbon.

Errori comuni da evitare: scegliere in base alla posizione in classifica, confrontare il prezzo per token invece che per successo, provare solo input facili, fidarsi di un LLM giudice che nessuno ha controllato e non leggere mai gli output.

Un limite di questo articolo: ho confrontato informazioni pubblicate, non i modelli. Quale sia il migliore per il tuo compito possono mostrarlo soltanto i tuoi casi.

## Fonti

- [Claude Platform Docs: Pricing](https://platform.claude.com/docs/en/about-claude/pricing): prezzi di Claude, sconto batch, regole sul contesto lungo, nota sul tokenizer, Fast mode.
- [Claude Platform Docs: Models overview](https://platform.claude.com/docs/en/models/overview): finestre di contesto, limiti di output, etichette di latenza.
- [Claude Platform Docs: Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model): l'effort come leva, prove con i propri prompt.
- [Claude Platform Docs: Reducing latency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency): tempo al primo token, streaming, lunghezza del prompt.
- [Claude Platform Docs: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): criteri misurabili e metodi di correzione.
- [OpenAI API: Pricing](https://developers.openai.com/api/docs/pricing): prezzi dei GPT, batch, Fast mode, sovrapprezzo regionale.
- [OpenAI API: Models](https://developers.openai.com/api/docs/models): finestre di contesto dei modelli principali.
- [OpenAI API: GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol): sovrapprezzo oltre i 272.000 token di input.
- [OpenAI API: Data controls](https://developers.openai.com/api/docs/guides/your-data): addestramento, conservazione, zero data retention.
- [Gemini API: Pricing](https://ai.google.dev/gemini-api/docs/pricing): prezzi di Gemini, token di ragionamento, batch, deprecazione di Argon.
- [Gemini API: Additional Terms of Service](https://ai.google.dev/gemini-api/terms): uso dei dati nei servizi gratuiti e a pagamento.
- [Claude API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention): zero data retention e obbligo di 30 giorni per alcuni modelli.
- [Anthropic Privacy Center: retention for organizations](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data): tempi standard di cancellazione nell'API ed eccezioni.
- [Model card di gpt-oss-120b](https://huggingface.co/openai/gpt-oss-120b): licenza, taglie e memoria.
- [Google: Gemma 4](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/): taglie, contesto, licenza.
- [Model card di Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B): parametri, contesto, licenza.
- [OpenAI: Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/): contaminazione e test difettosi.
- [OpenAI: Separating signal from noise in coding evaluations](https://openai.com/index/separating-signal-from-noise-coding-evaluations/): l'analisi di SWE-Bench Pro.
- [Anthropic: Infrastructure noise in agentic coding evals](https://www.anthropic.com/engineering/infrastructure-noise): effetto delle risorse sui punteggi.
- [The Leaderboard Illusion](https://arxiv.org/abs/2504.20879): distorsioni in Chatbot Arena.
- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): numero di compiti, correttori, tentativi, lettura delle trascrizioni.
- [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640): trattamento statistico dei risultati delle eval (abstract).
