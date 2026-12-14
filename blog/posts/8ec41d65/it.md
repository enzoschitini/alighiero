Fai una domanda a un modello e la risposta arriva pulita, precisa e sicura. C'è una data, un nome, una percentuale, magari un riferimento con volume e pagina. Dal testo soltanto non puoi capire quali parti siano vere. La frase sbagliata ha esattamente l'aspetto di quella giusta.

Il problema pratico è questo. L'articolo spiega perché succede, quanto è già costato a chi si è fidato, che cosa abbassa il tasso di errore e come controllare una risposta prima di usarla.

## Che cosa intendiamo per "allucinazione"

La definizione di OpenAI è breve: le allucinazioni sono affermazioni plausibili ma false generate dai modelli linguistici. Un modello linguistico è il programma che sta dietro assistenti come ChatGPT, Claude o Gemini, addestrato a continuare un testo.

In pratica conviene distinguere quattro guasti, perché ognuno si scopre in modo diverso:

- **Un fatto inventato.** Una data, una cifra o un titolo semplicemente sbagliati.
- **Una fonte inventata.** Un articolo, una sentenza o una citazione che non esistono.
- **Una fonte vera che non dice quella cosa.** Il link si apre, ma il contenuto non sostiene l'affermazione. I ricercatori di Stanford la chiamano "misgrounded" (mal fondata).
- **Una contraddizione con il tuo stesso materiale.** Hai incollato un documento e il riassunto dice qualcosa che nel documento non c'è.

La terza è la più insidiosa. Chi vede una citazione tende a smettere di controllare, e una citazione vera supera un'occhiata veloce.

## Perché i modelli lo fanno

Un articolo del 2025 di ricercatori di OpenAI e Georgia Tech, "Why Language Models Hallucinate", indica due cause che vale la pena capire, perché cambiano il modo di usare questi strumenti.

### Certi fatti non seguono uno schema

All'inizio il modello impara prevedendo la parola successiva su una quantità enorme di testo. Ortografia e punteggiatura seguono schemi regolari, quindi le azzecca. La data di nascita di una persona non segue nessuno schema: o l'hai vista abbastanza volte, o no.

Gli autori danno una regola approssimativa per questo caso. Se il 20% delle date di nascita compare esattamente una volta nel testo di addestramento, è da aspettarsi che un modello di base (prima di ogni messa a punto successiva) allucini in almeno il 20% delle domande sulle date di nascita. Per chi usa il modello la lezione è: più un dettaglio è oscuro e arbitrario, meno va creduto.

L'esempio dell'articolo è eloquente. Interrogato sul compleanno di uno degli autori, con l'istruzione di rispondere solo se lo sapeva, un modello aperto molto usato ha dato tre date diverse in tre tentativi, tutte sbagliate.

### Tirare a indovinare è stato premiato

Dopo questa prima fase i modelli vengono messi a punto e poi valutati sui benchmark, test standard usati per fare classifiche. La maggior parte conta solo le risposte esatte. Con questa regola un tentativo a caso può valere un punto e "non lo so" non vale niente, come in un quiz a scelta multipla senza penalità.

OpenAI lo ha mostrato nel settembre 2025 con i dati di una raccolta di domande fattuali chiamata SimpleQA:

| Metrica | gpt-5-thinking-mini | o4-mini |
| --- | --- | --- |
| Non ha risposto | 52% | 1% |
| Risposte esatte | 22% | 24% |
| Risposte sbagliate | 26% | 75% |

Il modello più vecchio vince sull'esattezza di due punti e sbaglia quasi tre volte di più. Una classifica che mostra solo le risposte esatte lo nasconde.

Lo stesso articolo respinge l'idea che le allucinazioni siano inevitabili, perché un modello può astenersi. Dice anche che l'esattezza non arriverà mai al 100%, dato che ad alcune domande reali non si può rispondere. L'obiettivo realistico è quindi un modello che dica quando non sa, e oggi non puoi contare sul fatto che lo faccia.

## Quanto è costato

### Atti giudiziari

Nel caso *Mata v. Avianca*, un tribunale federale di New York ha sanzionato due avvocati e il loro studio nel giugno 2023. Avevano depositato sentenze inesistenti, con brani e riferimenti falsi prodotti da ChatGPT, e avevano continuato a sostenerle dopo che il tribunale ne aveva messo in dubbio l'esistenza. La sanzione è stata di 5.000 dollari, più lettere al cliente e ai giudici falsamente indicati come autori.

Un dettaglio merita attenzione. Quando l'avvocato ha chiesto a ChatGPT se una delle sentenze fosse vera, la risposta è stata che il caso "does indeed exist" (esiste davvero) e che si trovava nelle consuete banche dati giuridiche. Chiedere al modello di confermare se stesso non è una verifica.

Il tribunale ha anche scritto che non c'è nulla di per sé scorretto nel farsi aiutare da uno strumento di IA affidabile. La colpa è stata non controllare.

Non è stato un caso isolato. Una banca dati pubblica curata dal ricercatore Damien Charlotin, che segue le decisioni giudiziarie riguardanti materiale allucinato dall'IA, elencava 2.420 casi alla consultazione del 14 dicembre 2026.

### Il chatbot di un'azienda

Nel novembre 2022 Jake Moffatt ha chiesto a un chatbot sul sito di Air Canada informazioni sulle tariffe per lutto. Il chatbot gli ha detto che poteva chiedere lo sconto dopo il viaggio. La pagina con le regole della compagnia diceva il contrario. Nel febbraio 2024 il Civil Resolution Tribunal della Columbia Britannica ha ritenuto la compagnia responsabile di aver fornito per negligenza un'informazione ingannevole e le ha ordinato di pagare 812,02 dollari canadesi, interessi e spese compresi.

Air Canada aveva sostenuto di non rispondere di ciò che diceva il chatbot. Il tribunale ha replicato che il chatbot faceva parte del sito e che il cliente non è tenuto a verificare una parte del sito contro un'altra. La decisione non precisa quale tecnologia usasse il chatbot, quindi non va letta come una pronuncia sui modelli linguistici in particolare. Va letta così: quello che la tua interfaccia dice al cliente, l'hai detto tu.

### Un rapporto per il governo

Nel 2025 Deloitte ha consegnato al Department of Employment and Workplace Relations australiano una revisione del valore di circa 440.000 dollari australiani. Dopo la pubblicazione sono emersi errori, tra cui riferimenti a studi che non esistono e un brano inventato di una sentenza. Una versione rivista ha dichiarato che per una parte del lavoro era stata usata una catena di strumenti di IA generativa basata su Azure OpenAI GPT-4o, e Deloitte ha restituito oltre 97.000 dollari australiani.

Per essere precisi: Deloitte non ha dichiarato che gli errori fossero dovuti all'IA, e il dipartimento ha detto che le raccomandazioni non sono cambiate. La lezione vale comunque. Riferimenti che nessuno aveva aperto sono arrivati a un committente pubblico.

### Risposte sulle notizie

Nell'ottobre 2025 l'Unione europea di radiodiffusione (EBU) e la BBC hanno pubblicato uno studio in cui giornalisti di 22 organizzazioni di servizio pubblico hanno valutato più di 3.000 risposte di ChatGPT, Copilot, Gemini e Perplexity, in 14 lingue. Il 45% aveva almeno un problema significativo, il 31% gravi problemi di attribuzione delle fonti e un quinto gravi errori di accuratezza, comprese informazioni inventate o superate. Le cifre descrivono i prodotti provati allora, su domande di attualità.

## Che cosa riduce gli errori, e che cosa resta

### Dare documenti al modello

RAG (retrieval-augmented generation) significa che il sistema prima cerca in una raccolta di documenti e poi chiede al modello di rispondere in base a ciò che ha trovato. Aiuta. Non risolve.

Un gruppo di Stanford ha provato strumenti commerciali di ricerca giuridica costruiti in questo modo, in uno studio pubblicato sul *Journal of Empirical Legal Studies* (accettato nel marzo 2025):

| Sistema | Risposte allucinate | Risposte incomplete |
| --- | --- | --- |
| Lexis+ AI | 17% | 18% |
| Westlaw AI-Assisted Research | 33% | 25% |
| Ask Practical Law AI | 17% | 63% |
| GPT-4 (senza banca dati giuridica) | 43% | 8% |

Gli strumenti specializzati sono andati meglio del chatbot generico e hanno comunque allucinato dal 17% al 33% delle volte, nonostante la pubblicità dei fornitori sull'eliminazione del problema. Guarda anche la seconda colonna: uno strumento può sembrare più sicuro perché risponde di meno. Questi numeri riguardano le versioni provate, non i prodotti di oggi.

### Cambiare la richiesta

La documentazione di Anthropic per Claude consiglia tecniche che non costano nulla:

- Dare al modello il permesso esplicito di dire che non sa.
- Con documenti lunghi, far estrarre prima brani parola per parola e rispondere solo da quelli.
- Chiedere un brano di sostegno per ogni affermazione e il ritiro di quelle che non ne hanno.
- Eseguire più volte lo stesso prompt e confrontare; le divergenze sono un campanello d'allarme.

L'articolo di OpenAI ne aggiunge un'altra: dichiarare quanto il modello debba essere sicuro. Per esempio, dire che una risposta sbagliata viene penalizzata e "non lo so" no. La proposta riguarda le valutazioni; come abitudine nei tuoi prompt è ragionevole, ma non dare per scontato che il modello la rispetti fedelmente.

Un punto di partenza:

```text
Rispondi usando soltanto il documento qui sotto.
Per ogni affermazione, riporta parola per parola la frase che la sostiene.
Se il documento non contiene la risposta, scrivi "non è nel documento".
Una risposta sbagliata è peggio di nessuna risposta.
```

Il modello può anche citare male. Il brano è utile perché puoi cercarlo nel documento e vedere in pochi secondi se c'è.

### Chiedere più di una volta

Un articolo del 2024 su *Nature* ha misurato questa idea con cura. Gli autori generano più risposte alla stessa domanda, raggruppano quelle che hanno lo stesso significato e calcolano quanto i significati sono dispersi (la chiamano entropia semantica). Risposte disperse fanno pensare che il modello stia inventando. Nelle prove il metodo ha distinto le risposte sbagliate da quelle giuste nettamente meglio delle alternative più semplici messe a confronto: 0,790 contro 0,691 di una versione ingenua, su una scala in cui 0,5 è testa o croce e 1 è la perfezione.

Gli autori dichiarano il limite senza giri di parole: il metodo non garantisce la veridicità, perché non aiuta quando il modello sbaglia in modo costante, per esempio dopo aver imparato un luogo comune errato. La divergenza è indizio di un problema. La concordanza non è indizio di verità.

## Una routine di verifica

Non si può controllare tutto, quindi parti dalla posta in gioco. Chiediti: se è sbagliato, che cosa succede, e si può rimediare? Un brainstorming non richiede controlli. Un dosaggio, una clausola contrattuale, una cifra in una relazione o un comando che cancella file sì.

Per ciò che conta, fai così:

1. **Scomponi la risposta in affermazioni.** Segna ogni nome, numero, data, citazione, riferimento e "gli studi dimostrano". Si controllano quelli, non le frasi scorrevoli che li circondano.
2. **Apri ogni fonte.** Non il titolo, non l'anteprima. Se non si apre o non si trova, considera l'affermazione senza sostegno.
3. **Cerca l'affermazione al suo interno.** La fonte dice proprio quello, per quel periodo, quel luogo e quel gruppo? È il passaggio che scopre la citazione mal fondata.
4. **Esci dalla pagina e guarda altrove.** Il metodo SIFT di Mike Caulfield, esperto di alfabetizzazione digitale, lo riassume: fermati, indaga sulla fonte, trova una copertura migliore e risali da affermazioni e citazioni al contesto originale. Due pagine che copiano lo stesso testo valgono una.
5. **Vai all'originale.** La sentenza, la documentazione ufficiale, l'articolo scientifico, l'istituto di statistica. Il riassunto di un riassunto perde le condizioni.
6. **Rifai ciò che si può rifare.** Ricalcola la percentuale. Esegui il codice. Prova il comando su una copia.
7. **Annota ciò che non sei riuscito a confermare.** Toglilo, oppure segnalalo come non verificato a chi leggerà dopo.

| Tipo di affermazione | Come controllarla | Segnale d'allarme |
| --- | --- | --- |
| Citazione o riferimento | Trovala in una biblioteca o banca dati ufficiale | Sembra perfetta, ma la ricerca non trova nulla |
| Frase tra virgolette | Cerca le parole esatte nell'originale | Compare solo nella risposta del modello |
| Numero | Risali a chi l'ha misurato, e quando | Niente data, campione o metodo |
| Legge, prezzo, versione | Pagina ufficiale, con la data di oggi | "Attualmente" senza data |
| Riassunto di un tuo file | Cerca ogni punto nel file | Un dettaglio che non ricordi di aver letto |
| Codice o chiamata API | Documentazione ufficiale, poi esecuzione | Una funzione fin troppo comoda |

Un'abitudine fa risparmiare tempo: controlla per prima l'affermazione da cui dipende la tua decisione. Se cade quella, il resto forse non conta più.

## Se costruisci software con un modello

La routine qui sopra è manuale. In un prodotto, portane il più possibile dentro il sistema:

- Mostra le fonti accanto alla risposta e fa' che si aprano sul passaggio pertinente.
- Controlla in automatico che ogni brano citato esista nel documento recuperato e che ogni link risponda. Sono verifiche di testo e di rete che non richiedono un modello.
- Considera "non ho questa informazione" un esito corretto e non penalizzarlo nei test.
- Misura separatamente risposte sbagliate e astensioni, come nella tabella di SimpleQA. Un unico numero di esattezza nasconde lo scambio.
- Metti una persona prima di ogni passo costoso o impossibile da annullare.

## Errori comuni

- **Chiedere "sei sicuro?".** Ottieni un'altra risposta generata, come nel caso *Avianca*.
- **Fidarsi di una citazione perché esiste.** Esistere e sostenere sono due controlli diversi.
- **Verificare con un secondo chatbot e fermarsi lì.** Può offrire piste, ma l'accordo tra modelli non è una fonte primaria.
- **Rilassarsi perché le ultime dieci risposte erano giuste.** Fatti comuni e fatti oscuri non hanno le stesse probabilità.
- **Scambiare il tono sicuro per certezza.** Una risposta sbagliata può essere formulata con la stessa fermezza di una giusta.

## Che cosa ancora non sappiamo

I numeri di questo articolo vengono da modelli, prodotti e date precisi, e i fornitori riferiscono che i modelli più recenti allucinano meno. Nessuna di queste cifre ti dice il tasso di errore dello strumento che usi oggi, sulle tue domande. Per saperlo, prendi venti o trenta domande del tuo lavoro di cui conosci già la risposta, aggiungine alcune che risposta non hanno e conta che cosa ti torna indietro.

Quello che non cambia è la divisione dei compiti. Un modello può abbozzare, cercare, confrontare e suggerire dove guardare. Dire che una cosa è vera, mettendoci il nome, resta compito tuo.

## Fonti

- [Why Language Models Hallucinate (arXiv 2509.04664)](https://arxiv.org/html/2509.04664v1): cause statistiche, la regola del 20% sulle date di nascita, l'esempio dei compleanni inventati, inevitabilità e soglie di sicurezza richieste.
- [Why language models hallucinate (OpenAI)](https://openai.com/index/why-language-models-hallucinate/): definizione, incentivi del punteggio e la tabella di SimpleQA.
- [Mata v. Avianca, decisione sulle sanzioni (CourtListener)](https://www.courtlistener.com/docket/63107798/54/mata-v-avianca-inc/): le sentenze false, la rassicurazione di ChatGPT, la sanzione di 5.000 dollari.
- [AI Hallucination Cases Database (Damien Charlotin)](https://www.damiencharlotin.com/hallucinations/): numero di decisioni giudiziarie registrate al 14 dicembre 2026.
- [Moffatt v. Air Canada, 2024 BCCRT 149 (Civil Resolution Tribunal)](https://decisions.civilresolutionbc.ca/crt/crtd/en/item/525448/index.do): il consiglio del chatbot, la responsabilità e gli importi.
- [Deloitte to pay money back to Albanese government (The Guardian)](https://www.theguardian.com/australia-news/2025/oct/06/deloitte-to-pay-money-back-to-albanese-government-after-using-ai-in-440000-report): gli errori, la dichiarazione sull'uso dell'IA e le posizioni di Deloitte e del dipartimento.
- [Deloitte refunds over $60K for report with AI errors (CFO Dive)](https://www.cfodive.com/news/deloitte-refunds-60k-report-ai-errors-australian-government-accounting/803321/): valore del contratto e somma restituita.
- [News Integrity in AI Assistants (EBU)](https://www.ebu.ch/research/open/report/news-integrity-in-ai-assistants): ambito e risultati dello studio sulle notizie.
- [Global study on news integrity in AI assistants (NPR)](https://www.npr.org/sections/npr-extra/2025/10/21/g-s1-94424/global-study-on-news-integrity-in-ai-assistants-shows-need-for-safeguards-and-improved-accuracy): le percentuali del 45% e del 31%.
- [Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools](https://dho.stanford.edu/wp-content/uploads/Legal_RAG_Hallucinations.pdf): risultati con RAG e definizione di "misgrounded".
- [Reduce hallucinations (Claude Platform Docs)](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations): tecniche di prompt.
- [Detecting hallucinations in large language models using semantic entropy (Nature)](https://www.nature.com/articles/s41586-024-07421-0): il metodo di coerenza, i risultati e i limiti.
- [The SIFT Method (Biblioteca dell'Università di Chicago)](https://guides.lib.uchicago.edu/c.php?g=1241077&p=9082322): le quattro mosse per controllare una fonte.
