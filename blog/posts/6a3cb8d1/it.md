Nei primi dieci passi il tuo agente è andato bene. Al quarantesimo rilegge lo stesso file, dimentica un vincolo che avevi indicato all'inizio e risponde basandosi su un risultato di ricerca che avrebbe dovuto ignorare. La finestra di contesto non si è nemmeno riempita. Con una finestra più grande, con ogni probabilità, non sarebbe cambiato nulla.

La finestra di contesto è tutto ciò che il modello riceve quando produce una risposta: istruzioni, descrizioni degli strumenti, cronologia della conversazione, documenti e risultati degli strumenti. Si misura in token, cioè frammenti di testo, spesso più corti di una parola. Il context engineering è il lavoro di decidere, a ogni chiamata al modello, quali token meritano di starci. Il team di Applied AI di Anthropic descrive l'obiettivo così: trovare l'insieme più piccolo possibile di token ad alto segnale che renda più probabile il risultato desiderato.

## Perché più contesto può peggiorare le risposte

### La posizione può contare

Nel 2023 Nelson Liu e colleghi hanno pubblicato "Lost in the Middle". Hanno provato domande su più documenti e recupero di coppie chiave-valore, spostando l'informazione rilevante all'interno dell'input. Le prestazioni erano spesso migliori quando si trovava all'inizio o alla fine e calavano in modo significativo quando stava nel mezzo, anche con modelli pensati per contesti lunghi.

### La lunghezza conta di per sé

Nel luglio 2025 Chroma ha pubblicato "Context Rot", uno studio su 18 modelli di Anthropic, OpenAI, Google e Alibaba. Gli autori hanno tenuto fisso il compito e cambiato solo la lunghezza dell'input. I risultati principali:

- Le prestazioni sono peggiorate in modo costante al crescere dell'input, anche in compiti semplici.
- Meno la domanda somigliava alla frase che conteneva la risposta, più rapido era il calo.
- I distrattori (testo sullo stesso argomento che non risponde alla domanda) fanno danni. Ne bastava uno per abbassare i risultati, e l'effetto cresceva con la lunghezza.
- Stranamente, i modelli andavano meglio quando le frasi del testo di riempimento erano mescolate che quando seguivano un filo logico. Gli autori non spiegano il perché.
- In un benchmark sulla memoria delle conversazioni, tutti i modelli hanno fatto molto meglio con un prompt mirato, di circa 300 token con le sole parti rilevanti, che con la cronologia completa di circa 113.000 token.

Un dettaglio deve impedirti di trasformare tutto questo in una legge: nell'esperimento dell'ago nel pagliaio di Chroma (trovare una frase inserita in un testo lungo), la posizione della frase non ha prodotto differenze di rilievo su 11 posizioni. L'effetto della posizione dipende dal compito e dal modello.

### Cosa fare comunque con la posizione

La guida al prompting di Anthropic per Claude consiglia, per input da 20.000 token in su, di mettere i documenti lunghi vicino all'inizio e la domanda e le istruzioni dopo. Suggerisce anche di racchiudere ogni documento in tag che ne indichino la fonte e di chiedere al modello di citare i passaggi pertinenti prima di svolgere il compito. Consideralo un buon punto di partenza per quei modelli e verificalo sul tuo.

## Decidi cosa entra

Per ogni blocco di testo vale una domanda utile: cosa andrebbe storto se lo togliessi? Se non sai rispondere, toglilo e misura.

| Componente | Tieni | Lascia fuori |
| --- | --- | --- |
| System prompt | Obiettivo, vincoli, formato dell'output, euristiche per le decisioni di giudizio | Lunghe catene di se-allora, regole per casi che non hai mai osservato |
| Strumenti | Un insieme piccolo, in cui una persona sa quale usare | Strumenti sovrapposti, un wrapper per ogni endpoint dell'API |
| Esempi | Pochi, vari e rappresentativi | Un lungo elenco di casi limite |
| Documenti recuperati | I passaggi che servono al passo corrente | File interi "per sicurezza", quasi duplicati, versioni superate |
| Cronologia | Decisioni, problemi aperti, turni recenti | Risultati grezzi di vecchie chiamate già usati |

Anthropic mette in guardia da due errori opposti nei system prompt: da un lato una logica rigida e fragile scritta a mano, dall'altro indicazioni vaghe che presuppongono un contesto condiviso. Minimo non vuol dire breve. Il modello ha bisogno di informazioni sufficienti per comportarsi come ti aspetti. Parti asciutto e aggiungi istruzioni per gli errori che vedi davvero.

## Anche le definizioni degli strumenti sono contesto

Ogni strumento collegato costa token prima ancora del primo messaggio dell'utente. In un articolo del novembre 2025, Anthropic ha descritto una configurazione con cinque server MCP (il Model Context Protocol è uno standard per collegare strumenti ai modelli): 58 strumenti occupavano circa 55.000 token. L'azienda dice di aver visto le definizioni arrivare a 134.000 token prima dell'ottimizzazione.

Una soluzione è caricare gli strumenti su richiesta. Nell'esempio di Anthropic, uno strumento che cerca nel catalogo degli strumenti ha ridotto il contesto consumato prima di iniziare a lavorare da circa 77.000 a circa 8.700 token. Il prezzo è un passo di ricerca in più.

Qui c'è una tensione. Il team dell'agente Manus sconsiglia di aggiungere o togliere strumenti a metà di un compito: le definizioni stanno vicino all'inizio del prompt, quindi modificarle invalida la cache (il riuso, da parte del provider, di un inizio di prompt già elaborato), e i turni precedenti possono citare strumenti che non esistono più. Anthropic afferma che la sua ricerca di strumenti conserva la cache perché gli strumenti differiti non fanno parte del prompt iniziale. Se realizzi un caricamento dinamico tuo, controlla in quale dei due casi ti trovi.

## Riduci l'output degli strumenti

In un agente i risultati degli strumenti si accumulano in fretta, e una chiamata distratta può riversare nella finestra un intero log o un'intera tabella. La guida di Anthropic sulla scrittura degli strumenti suggerisce:

- Paginazione, selezione di intervalli, filtri e troncamento, con valori predefiniti sensati. Claude Code limita per impostazione predefinita le risposte degli strumenti a 25.000 token.
- Uno strumento di ricerca al posto di uno che elenca tutto: `search_logs`, che restituisce le righe trovate con un po' di contorno, invece di `read_logs`.
- Nomi leggibili al posto di identificativi oscuri, scartando i campi tecnici che il modello non userà.
- Un'opzione `response_format` con modalità concisa e dettagliata. Nel loro esempio con Slack, la risposta dettagliata occupava 206 token e quella concisa 72.
- Un messaggio di troncamento o di errore che dica cosa fare dopo, per esempio usare un filtro o un intervallo più piccolo.

Ecco un piccolo wrapper che applica l'idea a qualsiasi strumento. Salva su disco l'output completo e ne passa al modello un'anteprima. Presuppone che l'agente abbia anche uno strumento per cercare nei file o leggerne una parte.

```python
import hashlib
from pathlib import Path

MAX_CHARS = 8_000  # valore provvisorio: regolalo con una tua valutazione
SPILL_DIR = Path("tool_outputs")


def fit_for_context(tool_name: str, output: str) -> str:
    """Restituisce invariati gli output piccoli; salva quelli grandi e ne dà un'anteprima."""
    if len(output) <= MAX_CHARS:
        return output
    SPILL_DIR.mkdir(exist_ok=True)
    digest = hashlib.sha256(output.encode("utf-8")).hexdigest()[:12]
    path = SPILL_DIR / f"{tool_name}-{digest}.txt"
    path.write_text(output, encoding="utf-8")
    half = MAX_CHARS // 2
    omitted = len(output) - 2 * half
    return (
        f"{output[:half]}\n\n"
        f"[{omitted} characters omitted. Full output saved to {path}. "
        "Search it or read a line range instead of loading it all.]\n\n"
        f"{output[-half:]}"
    )
```

## Recupera le informazioni quando servono

Lo schema tradizionale della RAG (retrieval-augmented generation) è cercare prima che il modello giri e incollare nel prompt i frammenti migliori. L'alternativa è il recupero al bisogno (just-in-time): l'agente conserva riferimenti leggeri, come percorsi di file, query salvate e link, e carica i contenuti tramite strumenti quando un passo lo richiede.

Anthropic descrive Claude Code che lavora così nell'analisi dei dati: scrive query mirate e usa comandi come `head` e `tail` senza mai caricare i dati per intero. Anche nomi e cartelle dicono all'agente a cosa serve un file.

Ha i suoi costi. Esplorare durante l'esecuzione è più lento che usare risultati precalcolati, e un agente senza buoni strumenti e indicazioni può sprecare contesto inseguendo vicoli ciechi. Spesso funziona una via di mezzo: metti subito le poche cose che servono a ogni compito (convenzioni del progetto, obiettivo dell'utente) e lascia che l'agente trovi il resto.

## Gestisci le esecuzioni lunghe

Quando un compito supera quello che una finestra regge comodamente, aiutano tre tecniche: rimuovere o riassumere il contenuto vecchio, prendere appunti fuori dalla finestra e dividere il lavoro.

### Prima di tutto, svuota i vecchi risultati

Una volta usato il risultato di venti passi fa, all'agente raramente serve di nuovo il testo grezzo. Anthropic definisce questa pulizia una delle forme di compattazione più sicure e leggere.

L'API di Claude la offre come context editing, in beta al momento in cui scriviamo (dicembre 2026). Di default parte quando l'input supera i 100.000 token, conserva le 3 coppie più recenti di chiamata e risultato e sostituisce i risultati più vecchi con un segnaposto, lasciando visibili le chiamate. La pulizia invalida il prefisso in cache, perciò l'opzione `clear_at_least` permette di pretendere che vengano rimossi abbastanza token da valerne la pena.

Puoi fare la stessa cosa nel tuo loop. Questa versione presuppone che ogni risultato sia un messaggio con ruolo `tool`; adattala al formato del tuo provider.

```python
def mask_old_tool_results(messages: list[dict], keep_last: int = 10) -> list[dict]:
    tool_positions = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = set(tool_positions[:-keep_last] if keep_last else tool_positions)
    return [
        {**m, "content": "[old tool result removed; call the tool again if needed]"}
        if i in old else m
        for i, m in enumerate(messages)
    ]
```

### Riassumi con cautela

La compattazione in senso stretto consiste nel sostituire i turni più vecchi con un riassunto scritto da un modello e ripartire da lì. Secondo Anthropic, Claude Code conserva le decisioni architetturali, i bug irrisolti e i dettagli di implementazione, scartando gli output ridondanti. Il loro consiglio per scrivere il prompt di riassunto: prima assicurati che catturi tutto ciò che conta nelle tracce reali dell'agente, poi elimina il superfluo. Un dettaglio che oggi sembra marginale può risultare decisivo più avanti.

I riassunti non sono automaticamente migliori della semplice rimozione. Uno studio del 2025 di ricercatori di JetBrains e coautori, "The Complexity Trap", ha confrontato le due strade su SWE-bench Verified, un benchmark di compiti di ingegneria del software, con cinque configurazioni di modelli:

- Mascherare le vecchie osservazioni (output degli strumenti, contenuto dei file) ha circa dimezzato il costo rispetto a lasciar crescere il contesto, eguagliando o superando di poco il tasso di risoluzione dei riassunti fatti da un LLM.
- Con Qwen3-Coder 480B il tasso di risoluzione è stato del 53,4% senza alcuna gestione, del 54,8% con il mascheramento e del 53,8% con i riassunti. Il costo per compito è stato di 1,29, 0,61 e 0,64 dollari.
- I riassunti a volte allungavano il lavoro dell'agente. Con Gemini 2.5 Flash la media è stata di 52 turni, contro 44 con il mascheramento.
- Non è stato sempre gratis. Con Gemini 2.5 Flash in modalità di ragionamento (thinking), il tasso di risoluzione è sceso dal 40,4% con il contesto completo al 36,4% con il mascheramento e al 31,4% con i riassunti.
- Il numero di osservazioni recenti da conservare andava regolato per ogni framework di agenti.

I risultati riguardano agenti di programmazione, in cui l'output degli strumenti domina la finestra. Una lunga conversazione con una persona è un caso diverso.

Anthropic pubblica numeri propri sulla pulizia: in una valutazione interna di ricerca agentica, il context editing ha migliorato le prestazioni del 29%, e del 39% se abbinato a uno strumento di memoria. In una valutazione di ricerca web su 100 turni ha ridotto il consumo di token dell'84%. Sono test del fornitore che non puoi riprodurre: leggili come un motivo per provare, non come una previsione.

### Prendi appunti fuori dalla finestra

Prendere appunti significa che l'agente scrive in un file lo stato importante e lo rilegge più tardi. Un modello semplice:

```markdown
# Task notes
## Goal and hard constraints
## Decisions made (and why)
## Done
## Next step
## Open problems
## Useful references (paths, URLs, queries)
```

Alcuni schemi emersi dalla pratica:

- Per lavori distribuiti su molte sessioni, Anthropic ha fatto tenere agli agenti un file di avanzamento e fare commit su git, e ha tracciato le funzionalità in un file JSON, che il modello sovrascriveva per errore meno facilmente di un Markdown.
- Manus riscrive un file di cose da fare mentre lavora. Oltre a conservare lo stato, così ripete gli obiettivi in fondo al contesto, dove è meno probabile che vadano persi.
- Fai in modo che la rimozione sia reversibile. Manus elimina il contenuto di una pagina web solo se resta l'URL, e quello di un documento solo se resta il percorso.

Anche negli appunti qualcosa può andare storto. Se implementi uno strumento di memoria, la documentazione di Anthropic chiede di bloccare i percorsi che escono dalla cartella della memoria e suggerisce di filtrare i dati sensibili, limitare le dimensioni dei file e far scadere le voci vecchie.

### Dividi il lavoro

Un subagente è una seconda catena di chiamate al modello, con una finestra pulita tutta sua. Legge decine di pagine o di file e restituisce solo un risultato condensato, spesso tra 1.000 e 2.000 token nella descrizione di Anthropic. L'agente principale non vede mai il rumore.

Il costo è concreto: nei dati di Anthropic gli agenti usavano circa 4 volte i token di una chat, e i sistemi multi-agente circa 15 volte. Conviene per compiti divisibili in parti indipendenti, come una ricerca ad ampio raggio. Si adatta male quando tutte le parti richiedono lo stesso contesto o dipendono molto l'una dall'altra, cosa che secondo l'azienda vale per buona parte del lavoro di programmazione.

## Non ripulire troppo

Due abitudini possono ritorcersi contro di te.

**Riscrivere l'inizio del prompt.** Manus riporta un rapporto medio tra token di input e di output di circa 100 a 1 e cita (luglio 2025) i prezzi di Claude Sonnet: 0,30 dollari per milione di token di input in cache contro 3 dollari senza cache. Un timestamp con i secondi in cima al system prompt basta a vanificare il riuso. Tieni stabile il prefisso e aggiungi in coda. La pulizia del contenuto vecchio rompe questa regola di proposito, quindi falla a blocchi abbastanza grandi da convenire.

**Cancellare gli errori.** Manus lascia nel contesto le azioni fallite e i messaggi di errore, perché il modello li usa per non ripetere lo sbaglio. Comprimi un errore se è enorme, ma non fingere che non sia successo.

## Una checklist pratica

1. Registra ciò che il modello riceve davvero a ogni chiamata, con il conteggio dei token per componente.
2. Prima di cambiare qualcosa, prepara un piccolo insieme di compiti reali con risultati verificabili.
3. Rileggi il system prompt e cancella ciò che nessun errore osservato giustifica.
4. Conta i token occupati dalle definizioni degli strumenti. Unisci quelli sovrapposti o caricali su richiesta.
5. Dai a ogni strumento un limite predefinito, dei filtri e un messaggio di troncamento utile.
6. Conserva riferimenti (percorsi, ID, URL) invece dei contenuti completi quando l'agente può ricaricarli.
7. Svuota i vecchi risultati degli strumenti prima di ricorrere ai riassunti.
8. Se riassumi, controlla su tracce reali che vincoli, decisioni e problemi aperti sopravvivano.
9. Per i compiti lunghi, richiedi un file di appunti che permetta a un agente nuovo di continuare.
10. Mantieni stabile il prefisso del prompt e tieni d'occhio il tasso di cache hit.
11. Dopo ogni modifica, riesegui i compiti e confronta tasso di successo, costo e numero di turni.

## Cosa non sappiamo

Gli studi citati hanno provato modelli specifici su compiti specifici, e diversi di quei modelli hanno ormai successori più recenti. La direzione (il testo irrilevante non è gratis) è ben sostenuta; il punto in cui il tuo modello comincia a peggiorare può dirtelo solo una tua valutazione. Non esiste una lunghezza sicura, una soglia di compattazione o un numero di turni da conservare validi per tutti. Anche la causa del degrado resta aperta: Chroma dichiara che il suo rapporto non spiega il meccanismo.

## Fonti

- [Effective context engineering for AI agents (Anthropic)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): definizione e principio guida, system prompt, strumenti, recupero al bisogno, compattazione, appunti e subagenti.
- [Context Rot: How Increasing Input Tokens Impacts LLM Performance (Chroma)](https://www.trychroma.com/research/context-rot): gli esperimenti su 18 modelli riguardo a lunghezza, somiglianza, distrattori, posizione e memoria delle conversazioni, con i loro limiti.
- [Lost in the Middle: How Language Models Use Long Contexts (Liu et al.)](https://arxiv.org/abs/2307.03172): l'effetto della posizione dell'informazione rilevante.
- [Prompting best practices (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices): posizione dei documenti, tag e citazione dei passaggi.
- [Writing effective tools for agents (Anthropic)](https://www.anthropic.com/engineering/writing-tools-for-agents): limiti delle risposte, strumenti di ricerca, formati conciso e dettagliato, messaggi di troncamento.
- [Introducing advanced tool use (Anthropic)](https://www.anthropic.com/engineering/advanced-tool-use): costo in token delle definizioni degli strumenti e caricamento su richiesta.
- [Context editing (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/context-editing): pulizia dei risultati degli strumenti, valori predefiniti ed effetti sulla cache.
- [Managing context on the Claude Developer Platform](https://claude.com/blog/context-management): dati delle valutazioni interne su context editing e memoria.
- [The Complexity Trap (Lindenbauer et al.)](https://arxiv.org/html/2508.21433v3): mascheramento delle osservazioni a confronto con i riassunti fatti da un LLM.
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus): stabilità della cache, file come contesto, riscrittura della lista di cose da fare, errori da conservare.
- [Effective harnesses for long-running agents (Anthropic)](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): file di avanzamento ed elenchi di funzionalità tra una sessione e l'altra.
- [Memory tool (Claude Platform Docs)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool): protezione dei percorsi, dati sensibili, dimensioni e scadenza dei file.
- [How we built our multi-agent research system (Anthropic)](https://www.anthropic.com/engineering/multi-agent-research-system): costo in token di agenti e sistemi multi-agente e casi in cui sono adatti.
