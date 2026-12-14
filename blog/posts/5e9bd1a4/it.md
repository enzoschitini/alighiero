Il tuo agente ha letto quaranta file, lanciato i test due volte e si è riempito la cronologia con tre log lunghissimi. Le risposte cominciano a peggiorare. La soluzione che viene in mente è affidare pezzi del lavoro a degli aiutanti. A volte funziona benissimo. Altre volte paghi diverse volte tanto per un risultato in cui i pezzi non combaciano.

Prima, qualche termine. Un **agente** è un modello linguistico che usa strumenti in ciclo finché non ha finito un compito. La **finestra di contesto** è tutto ciò che vede in un dato momento: istruzioni, conversazione, risultati degli strumenti. Il **token** è l'unità con cui il testo si misura e si paga. Un **subagent** è un secondo agente che il primo (spesso chiamato **orchestratore**) avvia per una parte del lavoro, con una finestra di contesto tutta sua, e che di solito restituisce solo un rapporto finale. Un **sistema multi-agente** è qualsiasi architettura composta da più agenti di questo tipo.

## Il disaccordo, e a che punto è

Nel giugno 2025 sono usciti, a un giorno di distanza, due articoli tecnici con consigli in apparenza opposti.

Anthropic ha descritto il [sistema multi-agente alla base della funzione Research](https://www.anthropic.com/research/multi-agent-research-system): un agente capofila pianifica e poi avvia diversi subagent che cercano in parallelo. Nella valutazione interna di ricerca di Anthropic, Claude Opus 4 alla guida di subagent Claude Sonnet 4 ha superato del 90,2% un singolo agente Opus 4.

Cognition, l'azienda dell'agente di programmazione Devin, ha pubblicato [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents) (non costruite sistemi multi-agente). La tesi poggia su due principi: condividere il contesto, comprese le tracce complete di ciò che è stato fatto, e ricordare che le azioni portano con sé decisioni implicite, quindi due agenti che agiscono separatamente ne prenderanno di incompatibili. L'esempio: chiedi a due subagent un clone di Flappy Bird, a uno lo sfondo e all'altro l'uccellino, e puoi ritrovarti con due stili grafici che non stanno insieme.

Le due posizioni sono più vicine di quanto dicano i titoli. Harrison Chase di LangChain [ha fatto notare](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems) che la ricerca è soprattutto lettura, che programmare comporta molta scrittura, e che la lettura si parallelizza molto meglio della scrittura. Lo stesso articolo di Anthropic diceva che i domini in cui tutti gli agenti hanno bisogno dello stesso contesto, o con molte dipendenze tra loro, non erano adatti, e citava come esempio la maggior parte dei compiti di programmazione.

Nell'aprile 2026 Cognition [è tornata sull'argomento](https://cognition.com/blog/multi-agents-working). Continua a considerare una cattiva scommessa gli sciami di agenti che scrivono in parallelo, ma racconta di schemi che funzionano in produzione, tutti con la stessa forma: più agenti contribuiscono con la propria intelligenza, mentre **la scrittura resta su un unico filo**. In altre parole, è un solo agente a modificare le cose.

Poi, nell'ottobre 2026, Anthropic ha pubblicato un articolo su come [riportare i subagent nel loop principale](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop). In diverse installazioni aziendali, si legge, un singolo agente con skill (istruzioni caricate solo quando servono) ha spesso battuto le architetture a subagent sulla qualità, in molti casi con costi e latenza inferiori. È il resoconto di un fornitore sul lavoro con i propri clienti, senza i dati sottostanti, ma la direzione è chiara: nessuno di credibile dice "dividi sempre". La domanda è quale divisione, per quale compito.

## Quando dividere aiuta

### Tenere il rumore fuori dal contesto principale

È il motivo più solido. Eseguire una suite di test, frugare in un codice o leggere documentazione produce un sacco di testo che non guarderai mai più. Il subagent legge tutto e restituisce un paragrafo.

La [documentazione di Claude Code](https://code.claude.com/docs/en/sub-agents) lo riassume in una regola pratica: usa un subagent quando un compito collaterale inonderebbe la conversazione principale di materiale che non riprenderai più. La [guida di Anthropic ai sistemi multi-agente](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them) aggiunge che l'isolamento rende di più quando il sottocompito produce molto contenuto in gran parte irrilevante (indica più di 1.000 token) e si può dire con chiarezza che cosa va estratto.

### Coprire insieme direzioni indipendenti

Se una domanda si scompone in parti che non dipendono l'una dall'altra, dei subagent in parallelo possono affrontarle contemporaneamente, ciascuno con una finestra intera. L'esempio di Anthropic era trovare tutti i membri dei consigli di amministrazione delle aziende Information Technology dell'S&P 500: il sistema multi-agente si è diviso la lista e ha trovato le risposte, mentre l'agente singolo ha fallito tra ricerche lente e in sequenza.

Attenzione, però, a che cosa ti aspetti di guadagnare. Lo stesso team riferisce che eseguire subagent e strumenti in parallelo, invece che uno dopo l'altro, ha ridotto i tempi di ricerca fino al 90% nelle richieste complesse. La guida successiva di Anthropic avverte però che, rispetto a un agente singolo, i sistemi multi-agente impiegano spesso più tempo in totale, perché fanno molto più lavoro. Il vantaggio principale, secondo la guida, è la completezza, non la velocità.

### Un secondo paio di occhi con il contesto pulito

Un revisore che non ha scritto il codice non si porta dietro le supposizioni dell'autore né ore di cronologia accumulata. Cognition dice che il suo agente di revisione trova in media due bug per pull request, circa il 58% dei quali gravi, nel codice scritto da Devin, e che funziona meglio quando i due agenti non condividono contesto in anticipo. L'autore deve comunque filtrare le segnalazioni in base a ciò che sa delle istruzioni dell'utente, altrimenti i due rischiano di girare in tondo o di uscire dal perimetro. Sono numeri dell'azienda sul proprio prodotto.

La verifica ha un punto debole noto: il verificatore lancia un test o due, li vede passare e dichiara vittoria. Anthropic lo chiama il problema della vittoria anticipata e raccomanda criteri concreti, per esempio eseguire l'intera suite, e prove con input che dovrebbero fallire.

### Separare strumenti e istruzioni

Un subagent può avere meno strumenti, permessi ristretti, un altro modello o un system prompt che entrerebbe in conflitto con quello principale. Un ricercatore in sola lettura, che non può modificare file, è una garanzia di sicurezza concreta. Prima di dividere solo perché gli strumenti sono tanti, però, controlla se non basta caricarne le definizioni su richiesta.

## Quando fa danni

### Decisioni prese in stanze separate

Di norma un subagent parte sapendo pochissimo. In Claude Code un subagent nuovo non vede la cronologia della conversazione né i file che l'agente principale ha già letto. In [Deep Agents](https://docs.langchain.com/oss/python/deepagents/subagents) di LangChain, un subagent isolato vede soltanto la descrizione del compito. Ogni scelta che non è finita in quella descrizione verrà rifatta, magari in modo diverso.

Dividere per ruolo peggiora le cose: un agente pianifica, un altro implementa, un terzo testa. A ogni passaggio si perde informazione. Anthropic lo paragona al gioco del telefono senza fili e racconta un esperimento con questo tipo di divisione in cui i subagent hanno speso più token a coordinarsi che a lavorare. Il consiglio è dividere per **contesto**, non per tipo di lavoro: l'agente che scrive una funzionalità deve scriverne anche i test.

### Errori che nascono dall'architettura

Lo studio [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) ha analizzato oltre 1.600 tracce di esecuzione di sette framework open source e ha definito 14 modalità di errore in tre gruppi: progettazione del sistema, disallineamento tra agenti e verifica del compito. I tassi di fallimento di quei sistemi andavano dal 41% all'86,7%.

Alcune delle modalità più frequenti sono piuttosto banali:

| Modalità di errore | Quota degli errori osservati |
|---|---|
| Ripetere passi già fatti | 15,7% |
| Il ragionamento dice una cosa, l'azione ne fa un'altra | 13,2% |
| Non accorgersi che il compito è finito | 12,4% |
| Ignorare le specifiche del compito | 11,8% |
| Verifica sbagliata | 9,1% |
| Verifica assente o incompleta | 8,2% |
| Non chiedere chiarimenti | 6,8% |

I sistemi studiati giravano soprattutto su modelli della classe GPT-4 e Claude 3, quindi non leggere quei tassi come una previsione per il tuo caso. L'elenco resta un'ottima checklist di revisione. Una progettazione migliore ha aiutato senza risolvere tutto: in uno dei casi studiati, specificare meglio i ruoli ha aumentato il successo del 9,4%, e gli autori dicono che dopo le correzioni i tassi di completamento sono rimasti bassi.

### Confronti controllati

[Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3), di ricercatori di Google e del MIT, ha confrontato un agente singolo con quattro architetture multi-agente in 260 configurazioni, a parità di prompt e strumenti. L'esito dipendeva fortemente dal compito:

- In un compito di analisi finanziaria scomponibile, la migliore architettura coordinata ha migliorato le prestazioni dell'80,8% rispetto all'agente singolo.
- Nella pianificazione sequenziale tutte le varianti multi-agente sono andate peggio, dal 39% al 70%.
- Aggiungere agenti tendeva a non rendere più quando l'agente singolo superava già il 45% circa.
- Con agenti indipendenti e nessuno a controllare, gli errori si amplificavano di 17,2 volte; con un orchestratore centrale che rivedeva i risultati, di 4,4 volte.

Il 45% viene dai loro benchmark e dal loro modello di regressione, che spiega solo una parte della variabilità. Prendilo come un invito a misurare prima l'agente singolo, non come una costante.

Un secondo studio, [di Dat Tran e Douwe Kiela](https://arxiv.org/html/2604.02460v2), si chiede che cosa succede quando le due architetture hanno lo stesso budget di ragionamento. Su domande fattuali a più passaggi, l'agente singolo ha eguagliato o battuto cinque architetture multi-agente. La pipeline multi-agente è passata in testa quando il contesto fornito al modello era pesantemente corrotto. Secondo gli autori, molti dei vantaggi attribuiti ai sistemi multi-agente derivano da calcolo in più. I loro compiti non prevedevano strumenti né sessioni lunghe, quindi la questione resta aperta per gli agenti di ricerca o di programmazione.

L'obiezione va letta accanto all'analisi della stessa Anthropic: nel benchmark di navigazione BrowseComp, il solo consumo di token spiegava l'80% della varianza nelle prestazioni. Parte di ciò che i subagent comprano è semplicemente la licenza di spendere di più.

## Quanto costa

Le cifre seguenti hanno termini di paragone diversi: non vanno sommate né confrontate direttamente.

| Fonte | Risultato | Rispetto a |
|---|---|---|
| Anthropic, giugno 2025 | Gli agenti usano circa 4× i token | Un'interazione in chat |
| Anthropic, giugno 2025 | I sistemi multi-agente ne usano circa 15× | Un'interazione in chat |
| Guida multi-agente di Anthropic | Da 3× a 10× token in più | Un agente singolo su compiti equivalenti |
| Studio sullo scaling | Dal 58% al 515% di sovraccarico di coordinamento, secondo l'architettura | Un agente singolo |

Il sovraccarico viene dal contesto ripetuto per ogni agente, dai messaggi tra agenti e dalla sintesi dei risultati. Ci sono poi costi che nessuna tabella mostra: più prompt da mantenere, più punti in cui qualcosa si rompe, debugging più difficile. E i rapporti dei subagent non sono gratis per l'agente principale: tanti rapporti dettagliati possono riempire proprio il contesto che volevi proteggere.

Misura quindi **token e secondi per compito riuscito**, non per chiamata. Un'architettura che costa cinque volte tanto va bene se il compito lo merita e un agente singolo non ce la fa; negli altri casi è uno spreco.

## Come si scrive una delega

Spesso la delega è tutto ciò che il subagent sa. I primi prototipi di ricerca di Anthropic usavano istruzioni brevi come "fai una ricerca sulla carenza di semiconduttori". Un subagent è andato a studiare la crisi dei chip per auto del 2021, mentre altri due si sovrapponevano sulle catene di fornitura del 2025.

Una buona delega risponde a queste domande:

1. **Obiettivo e scopo.** Che cosa va trovato o fatto, e a che cosa servirà la risposta?
2. **Che cosa si sa già.** Fatti accertati, decisioni prese, strade già tentate a vuoto.
3. **Confini.** Che cosa è fuori perimetro, che cosa stanno coprendo altri, che cosa non va toccato.
4. **Strumenti e fonti.** Dove cercare e di che cosa fidarsi.
5. **Impegno.** Un budget indicativo e una condizione di arresto. I prompt di ricerca di Anthropic suggeriscono, per esempio, un agente con 3-10 chiamate a strumenti per trovare un fatto semplice e 2-4 subagent con 10-15 chiamate ciascuno per i confronti diretti.
6. **Output.** Formato e lunghezza. Gli esempi di Deep Agents chiedono sintesi sotto le 300 o le 500 parole, senza dati grezzi.
7. **Incertezza.** Che cosa fare quando qualcosa manca o è ambiguo.

Un esempio illustrativo:

```text
Obiettivo: capire perché l'esportazione va in timeout sugli account grandi.
Userò la risposta per decidere se cambiare la query o aggiungere la paginazione.

Già noto:
- Il timeout si verifica solo sopra le 10.000 righe circa.
- Rete e timeout del client sono già stati esclusi. Non ricontrollarli.

Perimetro: leggi il modulo di esportazione e le query che chiama. Non modificare alcun file.
Un altro agente sta rivedendo il frontend; ignoralo.

Fermati quando puoi indicare una causa con delle prove, o dopo 15 chiamate agli strumenti.

Riferisci, in meno di 300 parole:
- la causa più probabile, con file e riga
- che cosa hai verificato e che cosa hai solo dedotto
- tutto ciò che contraddice i fatti qui sopra
Se non trovi la causa, dillo. Non tirare a indovinare.
```

Due dettagli contano. Chiedere di distinguere il verificato dal dedotto dà all'orchestratore qualcosa che può controllare. E chiedere le contraddizioni offre al subagent un modo per dirti che la tua delega è sbagliata.

Non cadere però nell'eccesso opposto, il copione dettagliato. Cognition racconta che gli agenti manager tendevano a essere troppo prescrittivi, il che si ritorce contro quando il manager non conosce bene il codice, e che davano per scontato che gli agenti figli condividessero il loro stato. Sii netto su obiettivo e vincoli; prescrivi i passi solo dove li hai verificati.

Quando il contesto di partenza è troppo ampio per riassumerlo, alcuni strumenti offrono il **fork**: un subagent che eredita l'intera conversazione. Lo prevedono sia Claude Code sia Deep Agents (in beta a dicembre 2026). Rinunci al contesto pulito, ma non perdi più informazioni nel passaggio di consegne. Proprio per questo un fork è un pessimo revisore indipendente.

## Come decidere

Scorri l'elenco in ordine:

1. **Hai provato un agente singolo con un buon prompt e buoni strumenti?** Se no, parti da lì e annota tasso di successo, costo e latenza.
2. **C'è un problema preciso, che hai osservato?** Contesto che si riempie di output inutile, parti indipendenti eseguibili in parallelo, istruzioni in conflitto o bisogno di una revisione indipendente. Se non sai dargli un nome, resta con un agente solo.
3. **Quella parte si può fare senza il resto della conversazione?** Se richiede un continuo avanti e indietro, o se pianificazione, implementazione e test si basano sulle stesse conoscenze, tienila unita.
4. **Si limita a leggere?** È una buona candidata. Se più agenti scriverebbero sulla stessa cosa, riprogetta in modo che scriva uno solo.
5. **Il risultato si può controllare?** Un file e una riga, un test che passa, il link a una fonte. Un rapporto che nessuno può verificare sposta l'errore al livello superiore.
6. **Il compito vale i token in più?**

Errori tipici: dare un subagent a ogni team o argomento, così l'architettura ricalca l'organigramma; delegare una ricerca da un solo passaggio; avviare molti agenti per una domanda semplice; e girare all'utente le affermazioni di un subagent senza controllarle.

Poi metti alla prova la modifica. Anthropic ha visto che all'inizio bastavano circa 20 richieste rappresentative dell'uso reale per cogliere gli effetti più grandi, e l'articolo successivo suggerisce che anche 10 buoni esempi sono un punto di partenza. Esegui ogni compito più di una volta: in una prova descritta lì, la fusione di due agenti ha rotto un processo in una sola esecuzione su due. Guarda quali compiti hanno cambiato esito, non solo la media.

## Quello che ancora non si sa

Le prove invecchiano in fretta. I modelli degli studi sugli errori più datati sono ormai superati, e sia Anthropic sia Cognition dicono che il confine si sposta man mano che i modelli migliorano. Gli studi controllati coprono un insieme limitato di benchmark; i resoconti dei fornitori si basano sui loro prodotti e dati. Nessuna regola pubblicata ti dirà qual è il numero giusto di agenti per il tuo compito.

Ciò su cui puoi contare è più circoscritto e più utile. Dividi per tenere fuori il rumore, per coprire fronti davvero indipendenti o per avere uno sguardo fresco. Tieni decisioni e scrittura in un unico posto. Scrivi la delega come se chi la legge non avesse visto nulla, perché di norma è così. E tieni il subagent solo se la tua valutazione dice che si ripaga.

## Fonti

- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system): l'architettura con orchestratore, il risultato del 90,2%, i moltiplicatori di token, gli errori di delega, le regole sull'impegno e la valutazione su piccoli campioni.
- [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents): i due principi sul contesto e l'esempio di Flappy Bird.
- [Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working): la scrittura su un unico filo, le cifre sul ciclo di revisione e i problemi degli agenti manager.
- [How and when to build multi-agent systems](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems): il confronto tra compiti di lettura e di scrittura.
- [Building multi-agent systems: When and how to use them](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them): le tre situazioni in cui dividere, il consumo da 3 a 10 volte superiore, la scomposizione per contesto e le insidie del verificatore.
- [Building agents: When to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop): agente singolo con skill contro subagent e come provare una fusione.
- [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657): la tassonomia degli errori, le frequenze, i tassi di fallimento e gli interventi.
- [Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3): il confronto controllato, i risultati per tipo di compito, l'amplificazione degli errori e il sovraccarico.
- [Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets](https://arxiv.org/html/2604.02460v2): il confronto a parità di budget e i suoi limiti.
- [Create custom subagents, Claude Code Docs](https://code.claude.com/docs/en/sub-agents): che cosa riceve un subagent, quando usarlo e i fork.
- [Subagents, documentazione di Deep Agents](https://docs.langchain.com/oss/python/deepagents/subagents): isolamento del contesto, modalità fork e formati di risposta concisi.
