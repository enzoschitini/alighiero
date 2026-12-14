Dai lo stesso modello e lo stesso compito a due agenti. Uno lo porta a termine. L'altro legge sei volte lo stesso file, dimentica una regola che avevi dato all'inizio, lancia un comando che non ti aspettavi e poi annuncia che è andato tutto bene. Viene spontaneo dare la colpa al modello. Spesso la differenza sta nel codice che gli sta intorno.

Quel codice è l'**harness** dell'agente: il programma che manda testo al modello, esegue ciò che il modello chiede, decide che cosa vedrà dopo e quando il lavoro finisce. Un modello linguistico, da solo, produce soltanto un output. Ragiona in **token**, i piccoli frammenti di testo che legge e scrive, e tutto ciò che può considerare in una chiamata deve stare nella sua **finestra di contesto**. È l'harness a trasformarlo in qualcosa capace di agire.

Questo articolo smonta l'harness pezzo per pezzo, per aiutarti a costruirne uno, a sceglierne uno o a capire perché il tuo si comporta male.

## Il loop

Anthropic descrive gli agenti come, in genere, "just LLMs using tools based on environmental feedback in a loop": modelli che usano strumenti in un ciclo, guidati da ciò che l'ambiente restituisce. Un **tool** (strumento) è una funzione che descrivi al modello: un nome, una descrizione e uno schema degli argomenti. Il modello non la esegue mai. Emette una richiesta strutturata, il tuo codice (o il server del fornitore) esegue l'operazione e il risultato torna nella conversazione.

Nell'API di Claude il segnale è il campo `stop_reason`. Finché vale `tool_use`, esegui le chiamate, aggiungi i risultati e richiami il modello. La descrizione che OpenAI dà del loop di Codex ha la stessa forma: inferenza, poi una risposta finale oppure una chiamata a uno strumento il cui output viene aggiunto al prompt, e si ripete finché il modello smette di chiedere strumenti.

In pseudocodice semplificato:

```python
def run_agent(task, model, tools, policy, limits, trace):
    messages = [task]
    turns, cost = 0, 0.0

    while True:
        # il budget lo impone l'harness, non il modello
        if turns >= limits.max_turns or cost >= limits.max_cost_usd:
            return stopped("limit", messages)

        reply = model.call(build_context(messages), tools.schemas())
        turns += 1
        cost += reply.cost_usd
        trace.record("model", reply)
        messages.append(reply)

        if reply.stop_reason != "tool_use":
            return finish(reply, messages)  # non ogni altro motivo è un successo

        results = []
        for call in reply.tool_calls:
            if policy.decide(call) == "allow":  # può prima chiedere a una persona
                result = tools.execute(call, timeout=limits.tool_timeout)
            else:
                result = error(call, "Denied by policy")
            trace.record("tool", call, result)
            results.append(result)
        messages.append(results)
```

Ogni riga che non è `model.call` è una decisione presa da qualcuno. Il resto dell'articolo le passa in rassegna.

## Gli strumenti: che cosa il modello vede e tocca

L'insieme degli strumenti definisce che cosa l'agente può fare. Occupa anche contesto, perché ogni definizione è testo che il modello legge.

Criteri pratici, in gran parte ricavati dalle indicazioni di Anthropic su come scrivere strumenti:

- **Meno strumenti, più chiari.** Più strumenti non significano sempre risultati migliori. Evita di incapsulare ogni endpoint di un'API uno per uno; uno strumento può unire passaggi che di solito si concatenano. Se un ingegnere non sa dire quale di due strumenti usare, non aspettarti che lo sappia l'agente.
- **Output limitato.** Usa paginazione, filtri o troncamento con valori predefiniti sensati e, quando tronchi, spiega come ottenere il resto. Anthropic riferisce che Claude Code limita per impostazione predefinita le risposte degli strumenti a 25.000 token.
- **Errori su cui il modello possa agire.** "Invalid departure date: must be in the future" (data di partenza non valida, deve essere nel futuro) permette al modello di correggersi. Un codice opaco no. Il Model Context Protocol (MCP), uno standard aperto per collegare strumenti alle applicazioni di IA, dice che per questo i client dovrebbero passare al modello gli errori di esecuzione.

L'harness decide anche **come** girano le chiamate. La documentazione del Claude Agent SDK dice che gli strumenti di sola lettura possono girare in parallelo, quelli che modificano lo stato uno alla volta, e che gli strumenti personalizzati sono sequenziali a meno che tu non li marchi come di sola lettura.

L'ordine pesa anche sui costi. Il **prompt caching** permette al fornitore di riutilizzare l'elaborazione di un prompt il cui inizio è identico a quello di uno precedente. OpenAI racconta un bug in cui Codex elencava gli strumenti MCP in ordine incoerente e causava cache miss. La specifica MCP attuale (datata 2026-07-28) chiede ai server di restituire gli strumenti in un ordine deterministico.

## La pianificazione

"Pianificazione" può indicare il modello che ragiona prima di agire, cosa che avviene dentro la chiamata. Può anche indicare un artefatto esplicito che l'harness gli mette a disposizione: uno strumento per la lista delle cose da fare, un file di piano, una modalità in cui può esplorare ma non modificare nulla.

Il secondo tipo è una scelta di progettazione, e le impostazioni predefinite variano. Codex include uno strumento `update_plan`. Deep Agents di LangChain ha uno strumento `write_todos` che dalla versione 0.7 va attivato esplicitamente; la documentazione lo suggerisce per compiti lunghi a più passi, per modelli meno capaci e per interfacce che mostrano l'avanzamento.

Per i lavori lunghi non basta una lista dentro la conversazione. In un post di ingegneria del novembre 2025, Anthropic descrive agenti che lavoravano su più finestre di contesto e fallivano in due modi: cercavano di costruire tutto in una volta, oppure guardavano un avanzamento parziale e dichiaravano il lavoro finito. La soluzione stava nell'harness e nei prompt: una prima sessione che scrive in JSON un elenco di funzionalità, tutte segnate come non superate; le sessioni successive ne scelgono una, la testano, fanno commit su git e aggiornano un file di avanzamento.

La lezione vale anche altrove: scrivi che cosa significa "finito" in forma verificabile, fuori dalla testa del modello.

## Il contesto: che cosa il modello legge a ogni chiamata

Un loop elementare rispedisce una cronologia che cresce: system prompt, definizioni degli strumenti, istruzioni di progetto, i tuoi messaggi, ogni chiamata e ogni risultato. Il post di Anthropic sul context engineering mette in guardia dal **context rot** (il degrado del contesto): all'aumentare dei token diminuisce la capacità del modello di recuperare le informazioni che contengono. Una finestra più grande non elimina la necessità di scegliere.

L'harness ha diverse leve:

| Tecnica | Che cosa fa l'harness | Rischio principale |
| --- | --- | --- |
| Rimozione dei vecchi risultati degli strumenti | Scarta gli output grezzi lontani nella cronologia | Il modello ne ha di nuovo bisogno |
| Compaction (compattazione) | Riassume la cronologia e riparte dal riassunto | Si perde un dettaglio sottile |
| Recupero just-in-time | Conserva percorsi, link o query e carica il contenuto quando serve | È più lento; l'agente può infilarsi in vicoli ciechi |
| Subagenti | Esegue un sottocompito in un contesto separato e tiene solo il resoconto | Il resoconto omette qualcosa |

Un **subagente** è un secondo agente avviato dal primo, con un contesto proprio. Anthropic osserva che può usare decine di migliaia di token e restituire un riassunto che spesso è di 1.000-2.000.

La compattazione merita attenzione. Il Claude Agent SDK compatta automaticamente in prossimità del limite, e la documentazione avverte che istruzioni specifiche date all'inizio della conversazione possono non sopravvivere. Le regole permanenti vanno nel file di istruzioni del progetto (`CLAUDE.md`), che viene reinserito in ogni richiesta. Anche Codex compatta automaticamente oltre una soglia di token.

## La memoria: che cosa sopravvive

Il contesto è ciò che il modello legge adesso. La **memoria** è ciò che resta dopo la fine della conversazione, o dopo una compattazione. Il modello non ricorda nulla tra una chiamata e l'altra; se qualcosa persiste, è l'harness che l'ha salvato e rimesso davanti al modello.

Le forme più comuni:

- **File di istruzioni** caricati all'avvio, come `AGENTS.md` o `CLAUDE.md`. Codex limita per impostazione predefinita a 32 KiB i documenti di progetto che raccoglie.
- **Appunti scritti dall'agente** e riletti più tardi, come un `NOTES.md` o un file di avanzamento.
- **Skill**: istruzioni impacchettate di cui all'inizio si carica solo una breve descrizione, mentre il testo completo si legge quando il compito lo richiede.
- **Sessioni salvate**, che si possono riprendere o biforcare.

Tre domande risolvono gran parte della progettazione della memoria: chi può scriverci, quando viene caricata e come si elimina un'informazione sbagliata? Un appunto che l'agente ha scritto in una giornata storta verrà letto come un fatto in una giornata buona.

## I permessi

È qui che la divisione tra modello e harness conta di più. La documentazione di Claude Code è esplicita: le regole di permesso le applica Claude Code, non il modello. Le istruzioni nel prompt orientano ciò che il modello prova a fare; non cambiano ciò che gli è consentito fare.

In Claude Code le regole si controllano nell'ordine deny (nega), poi ask (chiedi), poi allow (consenti), e vince la prima che corrisponde. Deep Agents usa un'altra convenzione per le regole sul filesystem: sono valutate nell'ordine di dichiarazione, vince la prima che corrisponde e, **se nessuna corrisponde, l'operazione è consentita**. Per confinare lì un agente in una cartella serve un deny finale. La stessa documentazione dice che queste regole non si applicano ai backend sandbox in grado di eseguire comandi arbitrari. Leggi i valori predefiniti di ciò che usi.

Una **sandbox** è un vincolo imposto dal sistema operativo o da un ambiente isolato, che limita ciò che un comando può raggiungere anche se ha superato le regole. Controlla anche quanto copre: il post di OpenAI afferma che la sandbox di Codex lì descritta vale per il suo strumento shell, e che gli strumenti MCP devono applicare protezioni proprie.

C'è poi la **prompt injection**: testo di una pagina web, di un'email o di un documento che porta con sé istruzioni che il modello può finire per seguire. Simon Willison chiama "lethal trifecta" (il tris letale) la combinazione pericolosa: accesso a dati privati, esposizione a contenuti non fidati e capacità di comunicare con l'esterno. Il suo punto è che un agente con tutte e tre può essere indotto con l'inganno a spedire fuori i tuoi dati, e che un avvertimento nel prompt non è una difesa affidabile. Togliere una delle tre è una cosa che l'harness può fare.

MCP aggiunge due regole affini: le annotazioni di uno strumento (per esempio la dichiarazione che è di sola lettura) vanno considerate non fidate, a meno che il server sia fidato, e dovrebbe esserci una persona in grado di negare le chiamate.

## Limiti e arresto

Il modello può smettere di chiedere strumenti. Può anche andare avanti senza fine. Anthropic raccomanda condizioni di arresto, come un numero massimo di iterazioni.

Non dare per scontato che siano attive. Nel Claude Agent SDK, `max_turns` e `max_budget_usd` per impostazione predefinita **non hanno limite**. Il budget viene controllato dopo l'arrivo di una risposta, quindi la spesa può superare il tetto del costo di quella risposta, più quanto spendono i subagenti in esecuzione prima di fermarsi. Lascia margine. LangGraph, il runtime su cui poggia Deep Agents, ha un `recursion_limit` e solleva `GRAPH_RECURSION_LIMIT` quando viene raggiunto.

"Il loop è terminato" non equivale a "il compito è riuscito". L'API di Claude può fermarsi per motivi che un harness deve trattare in modo diverso:

| `stop_reason` | Che cosa dovrebbe fare l'harness |
| --- | --- |
| `end_turn` | Usare la risposta e, se il compito lo consente, verificarla |
| `tool_use` | Eseguire gli strumenti e continuare |
| `max_tokens` | Considerarla troncata; una chiamata a metà richiede un nuovo tentativo con un limite più alto |
| `pause_turn` | Rimandare la risposta per continuare (il loop degli strumenti lato server si è messo in pausa, per impostazione predefinita dopo 10 iterazioni) |
| `refusal` | Mostrare il rifiuto o seguire un fallback definito |
| `model_context_window_exceeded` | Considerarla troncata e ridurre il contesto |

L'Agent SDK fa lo stesso a un livello più alto: il messaggio finale dice `success`, `error_max_turns`, `error_max_budget_usd` o un altro errore, e il testo del risultato esiste solo in caso di successo. Il tuo codice dovrebbe controllarlo prima di presentare qualcosa come concluso.

## Il tracing

Una **trace** è la registrazione di un'esecuzione: ogni chiamata al modello, ogni chiamata agli strumenti, argomenti, risultati, token, tempi e motivo dell'arresto. Senza, il debug di un agente è un tirare a indovinare.

OpenTelemetry, lo standard aperto più diffuso per la telemetria delle applicazioni, ha convenzioni per l'IA generativa con operazioni come `invoke_agent`, `plan` ed `execute_tool`, e attributi per i token in ingresso, in uscita e in cache. Al 14 dicembre 2026 erano ancora contrassegnate come **Development** (in sviluppo), quindi aspettati cambi di nome. Lì la cattura di prompt, argomenti e risultati degli strumenti va attivata esplicitamente, e a ragione: sono contenuti che possono essere voluminosi e sensibili.

Come minimo, registra ciò che ti serve per rispondere: che cosa ha visto il modello, che cosa ha chiesto, che cosa è stato consentito, che cosa è tornato, quanto è costato, perché è finito?

## Che cosa decide l'harness e non il modello

| Domanda | Modello | Harness |
| --- | --- | --- |
| Quale strumento chiedere, con quali argomenti | Propone | Offre il menu, convalida |
| Se la chiamata viene eseguita | No | Permessi, hook, sandbox, approvazione |
| Che aspetto ha il risultato | No | Formatta, tronca, segnala gli errori |
| Che cosa c'è nel prompt successivo | No | Cronologia, compattazione, memoria |
| Che cosa persiste | Può chiedere di scrivere | Salva, carica, fa scadere |
| Quanti turni e quanti soldi | No | Limiti |
| Quale modello e quanto ragionamento | No | Configurazione |
| Se l'esecuzione è riuscita | Lo dichiara | Controlla il motivo di arresto e la verifica |
| Che cosa potrai esaminare dopo | No | Tracing |

## Come esaminare un harness

Prima di affidare lavoro vero a un agente, rispondi a queste domande. Se non ci riesci, leggi la documentazione o il codice.

1. Elenca gli strumenti che ha. Può allo stesso tempo leggere dati privati, leggere contenuti non fidati e inviare dati all'esterno?
2. Prova un'azione che non dovrebbe poter compiere. È bloccata dal codice o solo sconsigliata dal prompt?
3. Che cosa succede quando nessuna regola di permesso corrisponde?
4. Quali sono i massimi di turni, costo e tempo per strumento? Sono impostati o soltanto disponibili?
5. Forza un compito lungo. Dopo la compattazione rispetta ancora i vincoli iniziali?
6. Che cosa succede quando uno strumento fallisce, va in timeout o restituisce 100.000 righe?
7. Come si verifica il successo: un test, un controllo, una persona?
8. Apri la trace di un'esecuzione fallita. Sai dire perché è fallita?

Poi confronta le modifiche sullo stesso insieme di compiti. Un cambiamento nell'harness può alterare i risultati, proprio come un cambio di modello, e lo saprai solo misurando.

## Errori comuni

- Scrivere una regola di sicurezza nel system prompt e chiamarla permesso.
- Aggiungere strumenti a ogni fallimento, finché il modello non sa più quale scegliere.
- Considerare un successo qualsiasi testo finale.
- Cambiare strumenti o modello a metà conversazione senza mettere in conto la cache persa.
- Aggiungere subagenti e strati di pianificazione prima di aver dimostrato che un loop semplice non basta. Il consiglio di Anthropic è di aggiungere complessità solo quando migliora i risultati in modo dimostrabile.

## Che cosa resta aperto

Non esiste un harness migliore in assoluto. Anthropic dichiara che non è ancora chiaro se, nei lavori di programmazione lunghi, faccia meglio un agente generalista o più agenti specializzati. Parte dell'impalcatura che aiuta un modello più debole può essere superflua per uno più forte. I valori predefiniti e i dettagli di versione citati sono quelli che la documentazione riportava il 14 dicembre 2026, e cambiano in fretta. A durare sono le domande: che cosa può vedere, che cosa può fare, chi dice di no, quando si ferma e come faresti a saperlo.

## Fonti

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents): definizione di agente, condizioni di arresto, semplicità, consiglio su quando aggiungere complessità.
- [How tool use works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works): il contratto degli strumenti e il loop lato client.
- [Stop reasons and fallback](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons): valori di stop reason, chiamate troncate, il limite predefinito di 10 iterazioni per gli strumenti lato server.
- [How the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop): esecuzione parallela, limiti di turni e budget, compattazione, sottotipi di risultato.
- [Configure permissions](https://code.claude.com/docs/en/permissions): ordine delle regole e applicazione al di fuori del modello.
- [Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/): il loop di Codex, lo strumento di piano, la portata della sandbox, il limite di 32 KiB, il bug di cache, la compattazione.
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents): context rot, compattazione, recupero just-in-time, appunti, subagenti.
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents): i fallimenti tra una sessione e l'altra e l'approccio con l'elenco di funzionalità.
- [Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): scelta degli strumenti, limiti delle risposte, messaggi di errore.
- [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview): pianificazione opzionale, skill, semantica dei permessi sul filesystem.
- [GRAPH_RECURSION_LIMIT](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT): il limite di passi di LangGraph.
- [MCP specification: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): ordine deterministico, errori di esecuzione, annotazioni non fidate, persona nel processo.
- [The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/): prompt injection e la combinazione pericolosa di capacità.
- [Semantic conventions for GenAI agent spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md): span di agente e di pianificazione, stato Development.
- [Semantic conventions for GenAI client spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md): esecuzione degli strumenti, attributi dei token, cattura opzionale dei contenuti.
