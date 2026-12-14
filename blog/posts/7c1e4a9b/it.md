Hai costruito un assistente ed è utile finché qualcuno non gli chiede qualcosa che non può raggiungere: il sistema dei ticket, il database, il drive condiviso. Così scrivi una funzione, la descrivi al modello e la metti in produzione. Poi una seconda applicazione ha bisogno dello stesso accesso, poi una terza, e ognuna ha la sua copia del codice di collegamento, la sua gestione delle credenziali e i suoi bug.

Il Model Context Protocol (MCP) prova a far scrivere quel collegamento una volta sola. Questo articolo spiega che cos'è, come si incastrano i pezzi, che cosa è cambiato nella versione attuale della specifica e quando conviene farne a meno. I dati su versioni e adozione sono aggiornati al 14 dicembre 2026.

## Il problema che MCP risolve

Un modello linguistico produce soltanto output. Per leggere i tuoi dati o agire sui tuoi sistemi, l'applicazione che lo circonda deve offrirgli degli **strumenti** (tool): funzioni con un nome, una descrizione e uno schema degli argomenti. Il modello chiede una chiamata, il tuo codice la esegue e restituisce il risultato. Si chiama **function calling**, o tool use.

Il function calling funziona bene. Quello che non offre è un modo comune di impacchettare un'integrazione. Con quattro applicazioni di IA e sei sistemi interni, costruire a mano ogni coppia significa fino a 24 integrazioni. Con un protocollo comune scrivi sei server e insegni il protocollo una volta a ciascuna delle quattro applicazioni: dieci lavori. I numeri sono solo un esempio, ma è l'argomento che [Anthropic ha usato quando ha reso open source MCP nel novembre 2024](https://www.anthropic.com/news/model-context-protocol): ogni nuova fonte di dati richiedeva un'implementazione su misura.

MCP è quindi un protocollo aperto tra un'applicazione di IA e un programma che le offre dati e azioni. L'idea viene dal Language Server Protocol, grazie al quale un'integrazione per un linguaggio di programmazione funziona in molti editor di codice.

Conviene chiarire che cosa MCP non è. Non sostituisce il function calling: il modello sceglie gli strumenti nello stesso modo di prima. Non dice alla tua applicazione come usare il modello né come gestire il contesto. Standardizza la scoperta e l'esecuzione dall'altro lato della chiamata.

## Host, client e server

L'[architettura](https://modelcontextprotocol.io/docs/learn/architecture) prevede tre ruoli:

| Ruolo | Che cos'è | Esempio |
| --- | --- | --- |
| Host | L'applicazione di IA che la persona usa e che coordina tutto | Un editor di codice, un'app di chat, il tuo agente |
| Client | Un componente dentro l'host che parla con un server | Uno per ogni server collegato |
| Server | Un programma che fornisce dati e azioni | Un server per il file system, uno per le issue |

Un host collegato a tre server fa girare tre client. "Server" indica il ruolo, non il luogo: può essere un processo sul tuo portatile o un servizio su internet.

I messaggi usano **JSON-RPC 2.0**, una semplice convenzione per chiamare un metodo inviando un oggetto JSON con il nome del metodo, i parametri e un ID.

Un turno tipico va così:

1. Il client chiede al server che cosa offre, per esempio con `tools/list`.
2. L'host passa quelle definizioni al modello, insieme a quelle degli altri server.
3. Il modello chiede di chiamare uno strumento.
4. L'host inoltra la chiamata al client giusto, che invia `tools/call`.
5. Il risultato rientra nella conversazione.

Nota dove stanno le decisioni. È l'host a scegliere quali server collegare, quali strumenti vede il modello e se una chiamata richiede la tua approvazione.

## Tools, resources e prompts

Un server può offrire [tre tipi di cose](https://modelcontextprotocol.io/specification/2026-07-28/server). La differenza più utile tra loro è chi decide quando usarle.

| Primitiva | Chi la controlla | A che cosa serve | Esempio |
| --- | --- | --- | --- |
| Tools | Il modello | Azioni e interrogazioni | Aprire una issue, fare una ricerca |
| Resources | L'applicazione | Dati allegati come contesto | Un file, lo schema di un database |
| Prompts | L'utente | Modelli di testo riutilizzabili, richiamati di proposito | Un comando con la barra, una voce di menu |

In pratica sono i tool a fare quasi tutto il lavoro, e il supporto per gli altri due varia. Il [connettore MCP dell'API di Claude](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector), per esempio, oggi supporta solo le chiamate a strumenti. Prima di progettare qualcosa intorno a resources o prompts, verifica che gli host che ti interessano li usino.

Un server può anche chiedere qualcosa all'utente a metà di un'operazione, come una conferma o un valore mancante. Si chiama **elicitation**, e anche qui il client deve supportarla.

### Un piccolo server

Con l'[SDK ufficiale per Python](https://github.com/modelcontextprotocol/python-sdk) (versione 2, Python 3.11 o successivo), un server con uno strumento e una risorsa è fatto così:

```python
from mcp.server import MCPServer

mcp = MCPServer("Demo")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """Greet someone by name."""
    return f"Hello, {name}!"
```

Installa con `uv add "mcp[cli]"` e provalo nell'MCP Inspector, uno strumento di debug, con `uv run mcp dev server.py`. Non scrivi JSON Schema a mano: i type hint diventano lo schema e la docstring diventa la descrizione. È quella descrizione che il modello legge per decidere se chiamare lo strumento, quindi scrivila per il modello: che cosa fa, quando usarlo e che cosa restituisce.

## I trasporti

Il **trasporto** è il modo in cui viaggiano i messaggi. La [specifica ne definisce due](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports):

- **stdio**: il client avvia il server come sottoprocesso e i due si scambiano un messaggio JSON per riga attraverso standard input e output. Adatto agli strumenti locali: niente rete, niente porte.
- **Streamable HTTP**: ogni messaggio è una POST HTTP verso un unico endpoint, e la risposta arriva come oggetto JSON o come flusso di server-sent events. È il trasporto per i server remoti usati da molte persone, di solito protetti con OAuth.

Il vecchio trasporto HTTP+SSE è deprecato, quindi non iniziare niente di nuovo con quello. Sono ammessi trasporti personalizzati.

## A che punto è la specifica

Le versioni di MCP sono date. Quella attuale è la [`2026-07-28`](https://blog.modelcontextprotocol.io/posts/2026-07-28/), ed è il genere di versione che rompe le cose.

### Il protocollo è diventato stateless

Le versioni precedenti aprivano una sessione con un handshake (`initialize`) e, su HTTP, la seguivano con l'header `Mcp-Session-Id`. Sono spariti entrambi. Ora ogni richiesta porta in un campo `_meta` la versione del protocollo e le capacità del client, così qualsiasi istanza del server dietro un normale load balancer può rispondere. Una chiamata a uno strumento via HTTP, abbreviata, è questa:

```http
POST /mcp HTTP/1.1
MCP-Protocol-Version: 2026-07-28
Mcp-Method: tools/call
Mcp-Name: add

{"jsonrpc":"2.0","id":1,"method":"tools/call",
 "params":{"name":"add","arguments":{"a":1,"b":2},
  "_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28",
           "io.modelcontextprotocol/clientCapabilities":{}}}}
```

Il [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) elenca conseguenze da mettere in conto:

- Un server che deve ricordare qualcosa tra una chiamata e l'altra (un carrello, un browser aperto) deve restituire un identificatore esplicito, un **handle**, che il modello ripassa come argomento. Trattalo come un nome, non come prova di un permesso: controlla l'autorizzazione a ogni chiamata.
- Se il flusso di risposta si interrompe, la richiesta in corso va persa e il client deve inviarne una nuova. Il mio consiglio: rendi sicuri da ripetere gli strumenti che scrivono o addebitano.
- I risultati degli elenchi ora portano indicazioni per la cache (`ttlMs` e `cacheScope`), e gli header `Mcp-Method` e `Mcp-Name` permettono ai gateway di instradare e filtrare senza leggere il corpo.

Se mantieni codice scritto per una versione precedente, leggi le note sulla compatibilità prima di aggiornare.

### Che cosa è deprecato e che cosa è uscito dal nucleo

Tre funzionalità sono deprecate: **Roots** (il client indicava al server quali cartelle poteva usare), **Sampling** (il server chiedeva al modello del client di generare testo) e il **Logging** via protocollo. Funzionano ancora, con almeno dodici mesi prima di un'eventuale rimozione, ma il codice nuovo non dovrebbe usarle.

I lavori di lunga durata sono passati a un'estensione ufficiale chiamata **Tasks**: il server restituisce un handle e il client torna più tardi a prendere il risultato. Le estensioni sono facoltative ed entrambe le parti devono dichiarare di supportarle. Ce ne sono altre, come MCP Apps (interfacce interattive dentro la conversazione) e opzioni di autorizzazione per macchine e aziende. Il supporto non è uniforme tra i client, quindi controlla la [matrice di supporto](https://modelcontextprotocol.io/extensions/client-matrix).

### Che cosa arriva

Il progetto ora prevede [due versioni all'anno](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/), a fine marzo e a fine settembre, e la prossima è fissata come obiettivo al 30 marzo 2027. La [roadmap](https://modelcontextprotocol.io/development/roadmap) indica come priorità gli eventi avviati dal server, HTTP su stdio e l'identità degli agenti. Avverte che sono intenzioni, non promesse.

## L'adozione

MCP non è più l'esperimento di un solo fornitore. Nel dicembre 2025 Anthropic l'ha [donato alla Agentic AI Foundation](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation), sotto la Linux Foundation, fondata insieme a Block e OpenAI. All'epoca dichiarava oltre 10.000 server pubblici attivi e l'adozione da parte di ChatGPT, Cursor, Gemini, Microsoft Copilot e Visual Studio Code, tra gli altri.

Nel settembre 2026 la [fondazione ha comunicato](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise) che i download mensili degli SDK di primo livello (Tier 1) si avvicinavano a mezzo miliardo. Il dato di dicembre era di 97 milioni al mese, ma contava solo Python e TypeScript, quindi i due numeri non sono direttamente confrontabili. E un download non è un utente, perché le build automatiche gonfiano il conteggio.

I fornitori di modelli si collegano ai server remoti direttamente dalle loro API. La [Responses API di OpenAI](https://developers.openai.com/api/docs/guides/tools-connectors-mcp) ha un tipo di strumento `mcp` che, per impostazione predefinita, chiede la tua approvazione prima di condividere dati con il server. L'API di Claude ha il connettore citato sopra, che richiede un server raggiungibile via HTTP pubblico e non si collega a un server locale via stdio.

## I costi che si scoprono tardi

### Il contesto

Ogni definizione di strumento che esponi occupa spazio nel contesto del modello, e la paghi in token. Il team di ingegneria di Anthropic [scriveva nel novembre 2025](https://www.anthropic.com/engineering/code-execution-with-mcp) che la maggior parte dei client caricava tutte le definizioni subito, e che con migliaia di strumenti un agente può elaborare centinaia di migliaia di token prima di leggere la richiesta. Nel loro esempio, in cui l'agente scrive codice che carica solo il necessario, il consumo scende da 150.000 token a 2.000. È un esempio, non un benchmark, ed eseguire codice scritto dal modello richiede una sandbox.

Prima vengono le misure più semplici: collega meno server, abilita solo gli strumenti che servono e usa la ricerca degli strumenti su richiesta, se il tuo host ce l'ha.

### La sicurezza

Le descrizioni degli strumenti di un server entrano nel contesto del modello. Un server malevolo può nasconderci delle istruzioni, un attacco chiamato **tool poisoning**. Il [benchmark MCPTox](https://arxiv.org/abs/2508.14925) ha costruito 1.348 casi di prova su 45 server reali e li ha eseguiti contro 20 configurazioni di agenti. Il tasso di successo più alto è stato del 72,8%, i modelli più capaci erano spesso più vulnerabili e i rifiuti erano rari (meno del 3% anche per il modello che rifiutava di più). I modelli testati sono più vecchi di quelli di oggi: leggi i numeri come la prova che il rischio è reale, non come il tasso attuale.

Il protocollo da solo non può imporre la sicurezza. Prima di collegare un server:

- **Sappi chi lo gestisce.** Un server locale gira con gli stessi privilegi del tuo client. Leggi il comando di avvio esatto e mettilo in sandbox quando puoi.
- **Leggi le definizioni degli strumenti**, non solo i nomi. Il server può cambiarle in seguito, quindi blocca l'elenco o controlla le modifiche, se la piattaforma lo consente.
- **Tieni una persona nel ciclo** per tutto ciò che scrive, cancella, spende o invia. La specifica lo raccomanda.
- **Concedi permessi ristretti.** Non partire con un token che può fare tutto.
- **Tratta i risultati degli strumenti come dati non affidabili.** Anche una pagina web o il commento a un ticket possono contenere istruzioni.
- Se scrivi un server, **non inoltrare il token del client** a un'altra API. Le [best practice di sicurezza](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices) lo definiscono un antipattern.

## Quando basta il function calling

Ecco la stessa funzionalità `add` come semplice strumento per l'[API di Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), senza alcun protocollo:

```python
def add(a: int, b: int) -> int:
    return a + b


tools = [
    {
        "name": "add",
        "description": "Add two numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "b": {"type": "integer"},
            },
            "required": ["a", "b"],
        },
    }
]
# Passa `tools` al modello; quando chiede "add", chiama add(**block.input).
```

Nessun secondo processo, nessun trasporto, nessuna autenticazione in più, e il debugger attraversa tutto senza ostacoli.

| Situazione | Scelta migliore |
| --- | --- |
| Un'applicazione, pochi strumenti, un solo team | Function calling |
| Gli strumenti hanno bisogno dello stato in memoria dell'applicazione | Function calling |
| Prototipo per capire se gli strumenti servono davvero | Function calling |
| La stessa integrazione usata da più applicazioni | MCP |
| Vuoi che chi usa host che non controlli possa usare il tuo prodotto | MCP |
| Gli utenti della tua applicazione devono collegare le proprie integrazioni | MCP |
| Il sistema è di un altro team, che può pubblicarne il server | MCP |

Tre errori frequenti:

1. **Avvolgere ogni funzione interna in un server** perché sembra il modo moderno. Aggiungi un deployment e un punto di guasto senza avere un secondo utilizzatore.
2. **Replicare un'intera API REST come strumenti.** Il modello si trova davanti decine di opzioni quasi identiche e tu le paghi tutte. Progetta gli strumenti intorno ai compiti, come "trova gli ordini aperti del cliente".
3. **Dare per scontato che qualsiasi server MCP funzioni per intero in qualsiasi host.** Versione, trasporto, primitive ed estensioni devono coincidere.

Non devi scegliere per sempre. Tieni la logica di business in funzioni normali, con tipi e descrizioni chiari. Oggi offrile come strumenti diretti; quando compare un secondo utilizzatore, metti un server MCP sottile intorno alle stesse funzioni.

## Che cosa fare adesso

Se usi strumenti di IA: collega un server di cui ti fidi a qualcosa in sola lettura, osserva quali chiamate fa e solo dopo concedi la scrittura.

Se sviluppi: fai l'elenco di chi userebbe la tua integrazione. Se la risposta è "solo questa applicazione", usa il function calling e vai avanti. Se gli utilizzatori sono due o più, o non puoi sapere in anticipo quali saranno, scrivi un server MCP, punta alla `2026-07-28`, parti con pochi strumenti di lettura e provalo in tutti gli host che prometti di supportare.

## Fonti

- [Specification 2026-07-28: Server features](https://modelcontextprotocol.io/specification/2026-07-28/server): tools, resources e prompts e chi controlla ciascuno.
- [Architecture overview](https://modelcontextprotocol.io/docs/learn/architecture): host, client, server, JSON-RPC, scoperta e flusso di una chiamata.
- [Specification 2026-07-28: Transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports): stdio, Streamable HTTP e trasporti personalizzati.
- [Specification 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): handle di stato, approvazione umana e requisiti di sicurezza.
- [Specification 2026-07-28: Key changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog): protocollo stateless, deprecazioni, Tasks e campi per la cache.
- [The 2026-07-28 Specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/): panoramica della versione, header, estensioni e periodo di deprecazione.
- [A More Predictable Release Cycle for MCP](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/): il calendario delle versioni e l'obiettivo del 30 marzo 2027.
- [MCP Roadmap](https://modelcontextprotocol.io/development/roadmap): le priorità delle prossime versioni.
- [Extension Support Matrix](https://modelcontextprotocol.io/extensions/client-matrix): le estensioni ufficiali e il supporto disomogeneo tra i client.
- [Security Best Practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices): rischi dei server locali, inoltro dei token e permessi minimi.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): l'esempio di server, l'installazione e i requisiti.
- [Introducing the Model Context Protocol](https://www.anthropic.com/news/model-context-protocol): la data di lancio e il problema originale.
- [Donating the Model Context Protocol](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation): governance e dati di adozione di dicembre 2025.
- [AAIF Launches MCPA Certification](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise): dati sui download degli SDK a settembre 2026.
- [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp): il costo in contesto delle definizioni e l'esempio sui token.
- [MCPTox: A Benchmark for Tool Poisoning Attack](https://arxiv.org/abs/2508.14925): casi di prova sul tool poisoning e tassi di successo.
- [Claude API: Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview): come funziona il function calling e il formato delle definizioni.
- [Claude API: MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector): limiti del connettore ed elenchi di strumenti che cambiano.
- [OpenAI API: MCP servers](https://developers.openai.com/api/docs/guides/tools-connectors-mcp): il tipo di strumento `mcp` e l'approvazione predefinita.
