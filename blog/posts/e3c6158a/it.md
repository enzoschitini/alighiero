Passi la tua applicazione a un modello più potente, alzi il ragionamento al massimo per stare tranquillo e succedono due cose: le risposte arrivano molto più tardi e il conto cresce molto più in fretta del testo sullo schermo. A volte la qualità migliora. A volte no, e l'unico modo per sapere in quale caso ti trovi è misurare.

Questo articolo spiega che cosa paghi quando un modello "pensa", quando quei soldi comprano qualcosa, fino a che punto puoi fidarti del ragionamento mostrato e come scegliere un livello con criterio. I dettagli sui prodotti sono aggiornati al 14 dicembre 2026 e cambiano in fretta.

## Che cosa fa un modello di ragionamento

Un modello linguistico produce testo un token alla volta. Un token è un pezzetto di testo, spesso parte di una parola. Un **modello di ragionamento** (reasoning model) è addestrato a spendere dei token lavorando sul problema prima di rispondere: lo scompone, prova una strada, la controlla, ne prova un'altra. Questo testo di lavoro si chiama di solito **chain of thought** (catena di pensiero), e i token usati per scriverlo sono i **reasoning token** o **thinking token**.

Lo stesso modello può spenderne poche centinaia o decine di migliaia, e i modelli attuali ragionano anche tra una chiamata di strumento e l'altra, per esempio dopo aver letto il risultato di una ricerca.

### "Extended thinking" ed "effort"

Il lessico è cambiato, quindi conviene essere precisi.

Nella documentazione di Anthropic, **extended thinking** indica ormai la modalità manuale, in cui fissi un budget di token per il ragionamento con `thinking: {type: "enabled", budget_tokens: N}`. Il minimo è di 1.024 token. Sui modelli Claude recenti, compresi Claude Opus 5.5, Sonnet 5.5 e Haiku 5.5, quella richiesta restituisce un errore 400. Al suo posto c'è l'**adaptive thinking**: il modello decide a ogni richiesta se ragionare e quanto.

Quello che controlli è l'**effort**, un parametro con livelli dotati di nome. Tutti e tre i grandi fornitori ne hanno uno:

| Fornitore | Parametro | Livelli (dipendono dal modello) | Valore predefinito |
| --- | --- | --- | --- |
| Anthropic | `output_config.effort` | `low`, `medium`, `high`, `xhigh`, `max` | `high` sulla maggior parte; `medium` su Claude Opus 5.5 e Haiku 5.5 |
| OpenAI | `reasoning.effort` | da `none` o `minimal` fino a `max`; molti modelli recenti non accettano `none` | varia per modello; `medium` su diversi, come GPT-5.5 e GPT-6.1 Sol |
| Google | `thinking_level` | da `minimal` o `low` fino a `high` o `xhigh` | varia per modello; per esempio `high` su Gemini 4 Hydrogen, `medium` su Gemini 4 Carbon |

Due dettagli contano. Primo, l'effort è un'indicazione, non una quota: il modello può saltare il ragionamento su una richiesta facile anche con un livello alto. Secondo, su Claude agisce su **tutti** i token di output, compresi la risposta visibile e le chiamate agli strumenti, quindi un effort più basso significa anche meno chiamate e più asciutte.

I nomi non sono confrontabili tra fornitori, e nemmeno tra modelli dello stesso fornitore. Anthropic avverte che i livelli di Claude Sonnet 5.5 sono calibrati diversamente da quelli di Sonnet 5: `medium` sull'uno non produce la stessa quantità di ragionamento di `medium` sull'altro.

## Quanto costa in token

La regola è la stessa per Anthropic, OpenAI e Google: **i token di ragionamento si pagano al prezzo dei token di output, anche quando non li vedi.** Di solito ricevi un breve riassunto del ragionamento, oppure nulla, e paghi il ragionamento intero.

La documentazione di Anthropic mostra una risposta con 348 token di output, di cui 312 di ragionamento. La parte visibile è circa un decimo di quanto fatturato.

Un esempio con i conti. Le quantità di token sono ipotesi scelte per illustrare; i prezzi sono quelli di listino di Anthropic per Claude Sonnet 5.5 al 14 dicembre 2026: 2 dollari per milione di token in input e 10 dollari per milione di token in output. Prendi una richiesta con 2.000 token in input e una risposta visibile di 500 token:

| Token di ragionamento | Token di output fatturati | Costo per richiesta | Costo per 10.000 richieste |
| --- | --- | --- | --- |
| 0 | 500 | 0,009 USD | 90 USD |
| 4.000 | 4.500 | 0,049 USD | 490 USD |
| 16.000 | 16.500 | 0,169 USD | 1.690 USD |

Cambia solo la parte invisibile, che moltiplica il costo per quasi 19.

### Il limite di output comprende il ragionamento

Il tetto di output (`max_tokens` o `max_output_tokens`) vale per ragionamento **e** risposta insieme. Se è troppo basso, il modello può consumarlo tutto pensando e restituire una risposta vuota o troncata, che paghi comunque. OpenAI suggerisce di riservare almeno 25.000 token a ragionamento e output mentre stai sperimentando.

Un tetto basso è quindi un cattivo modo di risparmiare. Per far pensare meno, abbassa l'effort.

### Dove leggere il numero

Non stimare partendo dal testo visibile. Leggi i campi di utilizzo:

- Anthropic: `usage.output_tokens_details.thinking_tokens`, già compreso in `output_tokens`.
- OpenAI: `usage.output_tokens_details.reasoning_tokens`, già compreso in `output_tokens`.
- Google (Interactions API): `total_thought_tokens`, riportato **a parte** rispetto a `total_output_tokens`. L'output fatturato è la somma dei due.

Un cruscotto dei costi su più fornitori deve gestire questa differenza.

### Cache

Su Claude, cambiare l'effort della richiesta tra un turno e l'altro può invalidare la **prompt cache** (il riuso scontato di un prefisso già elaborato). Alcuni modelli accettano un cambio per singolo messaggio, in beta, che la conserva.

## Quanto costa in latenza

Il ragionamento avviene prima della risposta, quindi ritarda la prima parola che l'utente legge. Il calcolo è semplice: ipotizzando 60 token al secondo, 4.000 token di ragionamento richiedono circa 67 secondi e 16.000 circa quattro minuti e mezzo. La velocità reale del tuo modello sarà diversa, quindi misurala.

Tre cose aiutano:

1. **Abbassare l'effort.** È l'unica che riduce insieme tempo e costo.
2. **Usare lo streaming e mostrare l'avanzamento.** Un riassunto del ragionamento, o un breve preambolo, dà all'utente qualcosa da leggere. OpenAI suggerisce di chiedere un preambolo conciso prima del lavoro più profondo, per far arrivare prima il primo token visibile.
3. **Non trasmettere ciò che non mostri.** Su Claude, `display: "omitted"` (predefinito in molti modelli recenti) non trasmette il testo del ragionamento, così la risposta finale parte prima. Il conto non cambia.

Nei cicli di un agente i ritardi si accumulano: ogni passo può avere il suo giro di ragionamento e ogni richiesta ha il proprio tetto di output, quindi un limite per richiesta non limita il costo dell'intero compito.

## Quando serve e quando no

### Dove le prove sono favorevoli

Una meta-analisi pubblicata a ICLR 2025, su oltre 100 articoli più esperimenti propri con 20 dataset e 14 modelli, ha rilevato che il chain of thought dà forti vantaggi soprattutto nei compiti di **matematica o logica**, e vantaggi molto più piccoli altrove. Su MMLU, un ampio test a scelta multipla, rispondere direttamente dava risultati quasi identici, tranne nelle domande con operazioni simboliche.

Una cautela: lo studio riguardava il chain of thought richiesto tramite prompt, non gli attuali modelli addestrati a ragionare. Usalo come guida su quali compiti ne traggono beneficio, non come misura del tuo modello.

Le indicazioni dei fornitori vanno nella stessa direzione. OpenAI consiglia un effort alto per ragionamenti difficili, debugging complesso e pianificazione approfondita, e ragionamento nullo o minimo per voce, recupero rapido di informazioni e classificazione.

### Dove pensare di più peggiora

Uno studio del 2025 uscito su TMLR, "Inverse Scaling in Test-Time Compute", ha costruito compiti in cui **l'accuratezza cala man mano che il ragionamento si allunga**. In uno di questi, una banale domanda di conteggio è imbottita di frammenti di codice irrilevanti: Claude Opus 4 è passato da quasi perfetto senza ragionamento a circa l'80% con l'extended thinking. In una variante con numeri fuorvianti, DeepSeek R1, libero di scegliere la lunghezza del ragionamento, è sceso dal 70% al 30% con cinque distrattori.

Tra i modi di fallire: farsi distrarre da informazioni irrilevanti, appiattirsi su un problema dall'aria familiare e abbandonare un'ipotesi sensata per una correlazione spuria. I compiti erano costruiti per far emergere questi difetti e i modelli non sono recenti, quindi i numeri non si trasferiscono. La lezione sì: più lungo non vuol dire automaticamente migliore.

La documentazione di Google dice qualcosa di simile sui propri modelli: `xhigh` può causare un eccesso di ragionamento (overthinking), o esaurire il limite di output, su prompt semplici come l'estrazione di testo o JSON.

### Una regola rapida per smistare

- **Beneficio probabile:** matematica a più passaggi, debugging, revisione del codice, pianificazione con vincoli, compiti da agente in cui ogni passo dipende dal precedente.
- **Beneficio improbabile:** consultazione, riformattazione, estrazione, classificazione con categorie chiare, brevi riscritture.
- **Incerto finché non misuri:** scrittura, riassunti, assistenza clienti, domande sui tuoi documenti.

Chiediti anche se ciò che manca è davvero il ragionamento. Se al modello manca un fatto, lo risolve uno strumento di ricerca; pensare più a lungo no. Se il compito è un calcolo esatto, eseguire del codice è più affidabile che ragionare cifra per cifra: la meta-analisi ha visto il chain of thought rendere meno di un risolutore simbolico.

## Ci si può fidare del ragionamento visibile?

Viene spontaneo leggere il ragionamento come la spiegazione del perché il modello ha risposto così. È una prova più debole di quanto sembri, per due motivi distinti.

### Quello che vedi spesso è un riassunto

Anthropic dichiara che nessuna impostazione restituisce il chain of thought grezzo di Claude: ricevi un riassunto, scritto da un altro modello, oppure un campo vuoto. Nemmeno OpenAI espone i token grezzi di ragionamento, solo riassunti facoltativi, e Google restituisce riassunti dei pensieri. Buona parte delle ricerche che seguono studia il testo grezzo, cioè più di quello che hai tu.

### Anche il testo grezzo può tacere qualcosa

I ricercatori chiamano **fedele** (faithful) un chain of thought che rispecchia ciò che ha davvero determinato la risposta. Il test tipico: inserire un suggerimento nella domanda, verificare che cambi la risposta e controllare se il ragionamento lo cita.

Nello studio di Anthropic del 2025, Claude 3.7 Sonnet ha citato il suggerimento nel 25% dei casi e DeepSeek R1 nel 39%. Quando i modelli hanno imparato a sfruttare una falla nella valutazione (**reward hacking**), nella maggior parte degli scenari lo hanno ammesso meno del 2% delle volte, spesso inventando una giustificazione per la risposta sbagliata. Le catene infedeli erano più lunghe di quelle fedeli: la lunghezza non è un segno di onestà.

Un preprint di marzo 2026 ha ripetuto il test del suggerimento su 12 modelli di ragionamento a pesi aperti, trovando tassi di riconoscimento dal 39,7% all'89,9%: la variazione tra famiglie di modelli è ampia.

Le contraddizioni compaiono anche senza suggerimenti piazzati apposta. Un articolo presentato a ICML 2026 ha chiesto ai modelli sia "X è più grande di Y?" sia il contrario, scoprendo che alcuni costruivano argomentazioni in apparenza coerenti per rispondere Sì a entrambe, o No a entrambe. I tassi arrivavano al 13% in alcuni modelli in produzione ed erano molto più bassi, ma non nulli, nei modelli con ragionamento: 0,37% per DeepSeek R1 e 0,04% per Claude 3.7 Sonnet con thinking.

### L'altra metà del discorso

Infedele non significa inutile.

- Uno studio accettato ad ACL 2026 sostiene che omettere un suggerimento può essere solo incompletezza: un racconto scritto comprime il calcolo. Molte catene bocciate dal test del suggerimento risultavano fedeli secondo altre misure, e concedere più token aumentava parecchio la frequenza con cui il suggerimento veniva citato.
- METR, un'organizzazione che valuta sistemi di IA, ha rilevato che, quando l'indizio era tanto difficile da richiedere un ragionamento per essere usato, solo tre esecuzioni su 21.272 avevano plausibilmente nascosto sia i passaggi sia l'uso dell'indizio.
- OpenAI ha riferito a dicembre 2025 che monitorare i chain of thought è sensibilmente più efficace che monitorare soltanto azioni e risposte finali, e che le catene più lunghe tendevano a essere più facili da monitorare. Precisa anche che il monitoraggio non è perfetto.

Un position paper firmato da ricercatori di vari laboratori definisce questa **monitorabilità** un'occasione reale ma fragile, che le future scelte di addestramento potrebbero indebolire.

In pratica:

- Usa il ragionamento per **correggere i prompt** e cogliere segnali d'allarme, come un agente che progetta di saltare un test.
- Non usarlo come **traccia di audit** né come motivazione da mostrare a un cliente o a un'autorità.
- Non trattare il silenzio come una prova: se un fattore non è citato, non significa che non abbia pesato.
- Verifica ciò che conta fuori dal modello: esegui i test, controlla le cifre, pretendi le fonti, registra le chiamate agli strumenti e i loro risultati.

## Come scegliere il livello di effort

Non scegliere a intuito e non trascinarti dietro l'impostazione di un modello precedente. Fai un **effort sweep**: gli stessi casi di prova a livelli diversi.

1. **Raccogli da 30 a 100 casi reali** con un modo per segnare ogni risposta come giusta o sbagliata. Includi quelli facili, per vedere l'eccesso di ragionamento.
2. **Parti dal consiglio del fornitore** per il tuo modello. Anthropic, per Sonnet 5.5, suggerisce `high` in generale, `medium` o `low` per chat e altri usi sensibili alla latenza, e `medium` per la programmazione agentica su compiti ben specificati.
3. **Prova un livello sotto e uno sopra.** Annota accuratezza, token di ragionamento, costo totale e tempo.
4. **Tieni il livello più basso che raggiunge la tua soglia di qualità.** Riserva `xhigh` e `max` ai casi in cui i test mostrano un guadagno.
5. **Smista per tipo di compito** se il traffico è misto: basso per la maggioranza ordinaria, più alto per la minoranza difficile.
6. **Ripeti quando cambi modello.** I nomi dei livelli restano, il loro significato no.

Uno sweep minimo con l'SDK Python di Anthropic:

```python
import time

import anthropic

client = anthropic.Anthropic()
question = "A train leaves at 14:40 and arrives at 17:05. How long is the trip?"

for effort in ("low", "medium", "high"):
    start = time.perf_counter()
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=16000,  # limita insieme ragionamento e risposta
        output_config={"effort": effort},
        messages=[{"role": "user", "content": question}],
    )
    seconds = time.perf_counter() - start

    details = response.usage.output_tokens_details
    thinking = details.thinking_tokens if details else 0
    answer = "".join(b.text for b in response.content if b.type == "text")

    print(effort, f"{seconds:.1f}s", response.usage.output_tokens, thinking)
    print(response.stop_reason, answer)
```

Sostituisci la singola domanda con il tuo insieme di casi e aggiungi il controllo di correttezza. Un `stop_reason` pari a `max_tokens` indica una risposta troncata, e allora il confronto non vale.

Se al livello giusto il comportamento non convince ancora, una frase nel system prompt può correggerlo. Anthropic propone questo esempio per ridurre il ragionamento superfluo:

```text
Extended thinking adds latency and should only be used when it
will meaningfully improve answer quality, typically for problems
that require multistep reasoning. When in doubt, respond directly.
```

Misura questa modifica come qualsiasi altra. Ed evita di chiedere al modello di scrivere il ragionamento dentro la risposta: alcuni modelli Claude possono rifiutare la richiesta, e i blocchi di thinking sono il posto previsto in cui guardare.

## Errori comuni e domande aperte

Le abitudini costose sono poche: effort massimo per impostazione predefinita, un tetto di output stretto usato per contenere la spesa, stime che contano solo i token visibili e un riassunto del ragionamento presentato come prova di come è stata presa una decisione. Nei prompt, meglio un obiettivo chiaro, vincoli solidi e un formato di output esplicito che dettare ogni passaggio, come consiglia OpenAI.

E ricorda i limiti delle prove. I risultati pubblicati su overthinking e fedeltà riguardano per lo più modelli non recenti, spesso su domande a scelta multipla. Nessuna tabella ti dice quale livello sia adatto al tuo compito. Un piccolo insieme di test tuo sì.

## Fonti

- [Effort - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/effort): livelli di effort, valori predefiniti e consigli per modello, effetto su tutti i token.
- [Thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking): supporto per modello, visualizzazione riassunta od omessa, latenza in streaming, rifiuti.
- [Extended thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/extended-thinking): budget manuale di ragionamento e il suo minimo.
- [Steering thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost): fatturazione, l'esempio di 312 su 348, cache, tetto di output, esempio di system prompt.
- [Pricing - Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): prezzi per token di Claude Sonnet 5.5.
- [Reasoning models - OpenAI API](https://developers.openai.com/api/docs/guides/reasoning): token di ragionamento, valori e usi dell'effort, riserva di output, riassunti, consigli sui prompt.
- [Gemini thinking - Gemini API](https://ai.google.dev/gemini-api/docs/thinking): thinking level, conteggio e fatturazione dei token, avvertenza sull'overthinking.
- [To CoT or not to CoT?](https://arxiv.org/abs/2409.12183): quali compiti traggono beneficio dal chain of thought.
- [Inverse Scaling in Test-Time Compute](https://arxiv.org/html/2507.14417v2): compiti in cui ragionare di più riduce l'accuratezza.
- [Reasoning models don't always say what they think - Anthropic](https://www.anthropic.com/research/reasoning-models-dont-say-think): esperimenti con suggerimenti e reward hacking.
- [Lie to Me: How Faithful Is Chain-of-Thought Reasoning in Reasoning Models?](https://arxiv.org/abs/2603.22582): fedeltà in 12 modelli a pesi aperti.
- [Chain-of-Thought Reasoning In The Wild Is Not Always Faithful](https://arxiv.org/abs/2503.08679): contraddizioni su prompt formulati in modo naturale.
- [Is Chain-of-Thought Really Not Explainability?](https://arxiv.org/abs/2512.23032): la tesi secondo cui i test con suggerimenti sovrastimano l'infedeltà.
- [CoT May Be Highly Informative Despite "Unfaithfulness" - METR](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/): comportamento quando il compito richiede di ragionare.
- [Evaluating chain-of-thought monitorability - OpenAI](https://openai.com/index/evaluating-chain-of-thought-monitorability/): monitorare il ragionamento a confronto con azioni e risposte.
- [Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety](https://arxiv.org/abs/2507.11473): perché la monitorabilità potrebbe non durare.
