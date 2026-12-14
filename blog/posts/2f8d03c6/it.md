Vuoi che un modello arrivi a qualcosa di tuo: una cartella di appunti, un'API interna, un database. Puoi scrivere il codice di collegamento per un assistente e poi riscriverlo per il successivo. Oppure puoi scrivere un solo server con cui ogni applicazione compatibile sa dialogare. A questo serve il Model Context Protocol (MCP).

Per il primo server basta poco codice. Le difficoltà sono altrove: il modello sceglie il tool sbagliato, l'host non mostra niente, oppure l'esempio che hai copiato importa una classe che non esiste più. Questo articolo parte da una cartella vuota, arriva a un server collaudato e affronta quei problemi lungo la strada.

In questo campo le versioni cambiano in fretta, quindi ecco le date. Il codice qui sotto è stato eseguito a dicembre 2026 con la versione 2.3.0 di `mcp`, il kit di sviluppo (SDK) ufficiale per Python, pubblicata il 2 ottobre 2026, e con Python 3.12. Segue la revisione 2026-07-28 della specifica MCP.

## Che cosa costruirai

Tre parole tornano di continuo:

- **Host**: l'applicazione con cui parla l'utente, come Claude Desktop, Claude Code o un IDE.
- **Client**: la parte dentro l'host che parla MCP.
- **Server**: il tuo programma. Espone cose ai client e non parla mai direttamente con il modello.

Un server può esporre **tool** (funzioni che il modello decide di chiamare), **resource** (dati che l'applicazione carica nel contesto) e **prompt** (modelli di messaggio scelti dall'utente). Comincia dai tool.

Il nostro server dà a un modello accesso in lettura a una cartella di appunti di gruppo in Markdown, con due tool: `search_notes` per trovare un appunto e `read_note` per aprirlo. È piccolo, ma pone già le domande vere: come descrivere gli argomenti, che cosa restituire e che cosa fare quando qualcosa va storto.

## Da una cartella vuota

Ti servono Python 3.11 o successivo e [uv](https://docs.astral.sh/uv/), un gestore di progetti Python. Dentro la cartella vuota:

```bash
uv init --bare --python 3.12
uv add "mcp[cli]"
uv add --dev pytest
mkdir notes
```

L'extra `cli` aggiunge il comando `mcp`. Metti due file in `notes`: `deploy.md`, con una riga come "Run the tests, tag the release, then deploy.", e `onboarding.md`, con un contenuto qualsiasi.

Se segui un tutorial vecchio, occhio all'import. Nella versione 2 dell'SDK la classe `FastMCP` è diventata `MCPServer` e il vecchio modulo `mcp.server.fastmcp` non c'è più. Il codice scritto per la versione 1 si ferma alla prima riga.

## Scrivi il server

Salva questo file come `server.py`:

```python
import logging
from pathlib import Path
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

NOTES_DIR = Path(__file__).parent / "notes"

logger = logging.getLogger(__name__)

mcp = MCPServer(
    "Team notes",
    instructions="Use search_notes to find a note, then read_note to get its full text.",
)

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


@mcp.tool(annotations=READ_ONLY)
def search_notes(
    query: Annotated[str, Field(min_length=2, description="A word or phrase to look for, e.g. 'deploy'.")],
    limit: Annotated[int, Field(ge=1, le=20, description="Maximum number of notes to return.")] = 5,
) -> list[str]:
    """Search the team's Markdown notes and return the names of the notes that match.

    Matching is a case-insensitive substring search, not a semantic one: try one
    keyword rather than a full question. Returns an empty list when nothing matches.
    Pass a returned name to read_note to get the text.
    """
    logger.info("Searching notes for %r", query)
    needle = query.lower()
    matches = [
        path.stem
        for path in sorted(NOTES_DIR.glob("*.md"))
        if needle in path.read_text(encoding="utf-8").lower()
    ]
    return matches[:limit]


@mcp.tool(annotations=READ_ONLY)
def read_note(
    name: Annotated[str, Field(description="A note name returned by search_notes, without '.md'.")],
) -> str:
    """Return the full Markdown text of one note. Call search_notes first if you don't know the name."""
    available = {path.stem: path for path in NOTES_DIR.glob("*.md")}
    if name not in available:
        raise ToolError(
            f"No note named {name!r}. Available notes: {', '.join(sorted(available)) or 'none'}."
        )
    return available[name].read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
```

Non hai scritto né JSON né gestione del protocollo. L'SDK ricava il nome del tool dal nome della funzione, la descrizione dalla docstring e lo schema di input dalle annotazioni di tipo. Un parametro con un valore predefinito, come `limit`, diventa facoltativo.

`mcp.run()` senza argomenti avvia un server **stdio**: l'host lancia il tuo file come processo figlio e scambia messaggi attraverso lo standard input e lo standard output. Lascia la chiamata sotto `if __name__ == "__main__":`, perché comandi come `mcp run` importano il file invece di eseguirlo.

## Scrivi descrizioni che il modello sappia usare

Nome, descrizione e schema sono tutto ciò che il modello ha per decidere se e come chiamare il tool. La guida di Anthropic sulla scrittura di tool per agenti suggerisce di descriverli come faresti con un nuovo collega. In pratica, una descrizione deve rispondere a queste domande:

| Domanda | In `search_notes` |
|---|---|
| Che cosa fa e che cosa restituisce? | Restituisce i nomi degli appunti trovati |
| Come si comporta? | Cerca una sottostringa, non è una ricerca semantica |
| Com'è fatto l'input? | Una parola chiave, con un esempio |
| E se non trova niente? | Lista vuota |
| Qual è il passo successivo? | Passare un nome a `read_note` |

La frase sulla ricerca non semantica è la più importante. Senza, il modello non ha motivo di sospettare che "come si va in produzione?" non troverà nulla.

Altre regole che ripagano:

- **Dai ai parametri nomi non ambigui.** La stessa guida preferisce `user_id` a `user`.
- **Metti i vincoli nello schema, non solo nel testo.** `Field(ge=1, le=20)` diventa `minimum` e `maximum`. Una chiamata con `limit=999` viene respinta prima che la funzione parta, e il modello riceve il motivo. Per un insieme fisso di valori usa `Literal["a", "b"]`.
- **Restituisci solo ciò che serve al passo successivo.** A una ricerca bastano i nomi. Il testo intero di ogni risultato riempirebbe il contesto del modello di cose che non ha chiesto.
- **Usa `instructions` per spiegare come i tool lavorano insieme**, non per ripetere le docstring. L'host può ignorarle, quindi una regola inderogabile va messa nel codice.
- **Tieni i nomi semplici e unici.** La specifica raccomanda da 1 a 128 caratteri tra lettere ASCII, cifre, `_`, `-` e `.`.

`ToolAnnotations` aggiunge indicazioni come "questo tool legge soltanto". Un client può usarle per decidere se chiedere conferma all'utente. Non sono un controllo di sicurezza: secondo la specifica, i client devono considerarle non affidabili, a meno che il server sia fidato.

### Errori su cui si possa agire

Guarda che cosa fa `read_note` con un nome sbagliato: solleva `ToolError` con l'elenco dei nomi validi. La chiamata torna segnata come fallita (`is_error`), il modello legge il messaggio e può riprovare.

Le due alternative sono peggiori. Se restituisci l'errore come stringa con `return`, sembra una risposta riuscita. Se lasci sfuggire un'eccezione imprevista, il modello riceve solo `Error executing tool read_note`, mentre il traceback resta nel log del server. Questo secondo comportamento protegge i dettagli interni, ma al modello non dà niente da correggere.

## Chiamalo da un client

L'SDK include anche un client. Salva questo file come `client.py`:

```python
import sys

import anyio

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable, args=["server.py"])


async def main() -> None:
    async with Client(SERVER) as client:
        tools = await client.list_tools()
        for tool in tools.tools:
            print(tool.name, "-", tool.description.splitlines()[0])

        found = await client.call_tool("search_notes", {"query": "deploy"})
        print(found.structured_content)

        missing = await client.call_tool("read_note", {"name": "../server"})
        print(missing.is_error, missing.content[0].text)


if __name__ == "__main__":
    anyio.run(main)
```

Esegui `uv run python client.py`. Oltre alle righe di log del server dovresti vedere:

```text
search_notes - Search the team's Markdown notes and return the names of the notes that match.
read_note - Return the full Markdown text of one note. Call search_notes first if you don't know the name.
{'result': ['deploy']}
True Error executing tool read_note: No note named '../server'. Available notes: deploy, onboarding.
```

L'ultima chiamata prova a uscire dalla cartella degli appunti. Fallisce perché `read_note` cerca il nome tra i file esistenti, invece di costruire un percorso con quello che riceve.

Nota che un tool fallito non solleva eccezioni dal lato del client. Controlla `is_error`: un `try/except` intorno a `call_tool` non intercetta nulla.

## Collaudalo

### Test automatici

`Client` accetta anche l'oggetto server e si collega in memoria, senza sottoprocesso e senza porta. Salva questo file come `test_server.py`:

```python
import pytest

from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_search_finds_a_note(client: Client):
    result = await client.call_tool("search_notes", {"query": "DEPLOY"})
    assert result.structured_content == {"result": ["deploy"]}


@pytest.mark.anyio
async def test_unknown_note_is_a_tool_error(client: Client):
    result = await client.call_tool("read_note", {"name": "../server"})
    assert result.is_error
    assert "Available notes: deploy, onboarding" in result.content[0].text


@pytest.mark.anyio
async def test_limit_is_enforced_by_the_schema(client: Client):
    result = await client.call_tool("search_notes", {"query": "deploy", "limit": 999})
    assert result.is_error


@pytest.mark.anyio
async def test_every_tool_has_a_description(client: Client):
    tools = (await client.list_tools()).tools
    assert {t.name for t in tools} == {"search_notes", "read_note"}
    assert all(t.description for t in tools)
```

`uv run pytest` dovrebbe riportare quattro test superati. `raise_exceptions=True` mostra il messaggio vero dei guasti che avvengono fuori dalle funzioni dei tool; un tool che fallisce restituisce comunque un risultato con `is_error`.

Questi test dimostrano che il server fa quello che hai scritto. Non dimostrano che un modello sceglierà il tool giusto. Per quello, poni a un host vero qualche domanda realistica e guarda quali chiamate fa.

### MCP Inspector

L'Inspector è lo strumento di riferimento per provare e correggere i server MCP. Ha un'interfaccia web, una modalità a riga di comando e un'interfaccia per il terminale. Richiede Node.js; oggi la documentazione chiede 22.23.4+, 24.22.1+ o 26.12.1+.

Per aprire l'interfaccia web:

```bash
uv run mcp dev server.py
```

Apri l'URL che compare, guarda i tuoi tool e leggi le descrizioni come se non avessi mai visto il codice. Poi chiamali con input corretti e sbagliati.

Per script e integrazione continua usa la riga di comando:

```bash
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/list
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/call --tool-name search_notes --tool-arg query=deploy
```

`tools/list` mostra esattamente lo schema che riceve un client, un buon punto per scovare una descrizione mancante. Quando la chiamata a un tool restituisce un errore, il comando termina con codice 5, così la pipeline può fermarsi lì.

## Collegalo a un host vero

Per un server locale, collegarlo significa dare all'host un comando di avvio, con un **percorso assoluto**. In Claude Code:

```bash
claude mcp add notes -- uv run --with "mcp[cli]" mcp run /absolute/path/to/server.py
```

Poi scrivi `/mcp` in una sessione per controllare che il server sia collegato. Per Claude Desktop, l'SDK può scrivere la configurazione al posto tuo con `uv run mcp install server.py`; chiudi del tutto l'applicazione e riaprila. Gli altri host usano un file JSON con lo stesso comando.

## Errori comuni

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| `No module named 'mcp.server.fastmcp'` | Un esempio per la versione 1 eseguito sulla 2 | Usa `MCPServer`, o fissa `mcp<2` per il codice vecchio |
| `TypeError` sul decoratore `@tool` | `@mcp.tool` senza parentesi | Scrivi `@mcp.tool()` |
| Il comando "si blocca" senza output | Un server stdio in attesa di un client | È normale; provalo con un client o con l'Inspector |
| Funziona nel terminale ma non nell'host | Percorso relativo, o l'host non trova `uv` | Usa percorsi assoluti per entrambi |
| Le modifiche non si vedono | L'host ha ancora il server o la configurazione di prima | Riavvia l'host |
| La connessione cade | Qualcosa ha scritto sullo standard output | Usa `logging`, mai `print()` |
| Manca un tool | Due tool con lo stesso nome: vince il primo | Rinominane uno e cerca `Tool already exists` nel log |

Il caso di `print()` merita due parole. In un server stdio lo standard output trasporta il protocollo. L'SDK devia sullo standard error una parte delle scritture indesiderate mentre è in servizio, ma un testo stampato in fase di import o rimasto nel buffer può ancora rovinare il flusso. Il modulo `logging` scrive sullo standard error per impostazione predefinita.

## Prima di condividerlo

Questo server è locale e legge soltanto. Tieni presente che cosa cambia quando il tuo non lo è.

- La specifica impone ai server di validare tutti gli input, applicare controlli di accesso, limitare la frequenza delle chiamate e ripulire gli output. Le annotazioni di tipo coprono solo una parte del primo punto.
- Tutto ciò che un tool restituisce arriva al modello. Un appunto che contiene istruzioni può provare a dirottarlo (prompt injection): pensa a chi può scrivere nelle fonti che esponi.
- Un tool che cancella, invia o paga richiede più attenzione. Annotalo con onestà, controlla i permessi dentro la funzione e conta sul fatto che l'host chieda conferma all'utente. La specifica raccomanda che una persona possa sempre rifiutare una chiamata.
- Per servire altre macchine, l'SDK supporta Streamable HTTP (`uv run mcp run server.py --transport streamable-http`). Questo porta con sé autorizzazione e messa in produzione, che qui non trattiamo.

Anche l'esempio ha i suoi limiti: rilegge tutti i file a ogni ricerca e segue ciò che metti in `notes`, collegamenti simbolici compresi. Va bene per una cartella piccola che controlli tu, non per una grande o condivisa.

Un buon passo successivo è sostituire gli appunti con i tuoi dati, tenere pochi tool e ripetere le stesse verifiche: leggi lo schema nell'Inspector, scrivi test per i casi di errore, poi guarda un modello usare il server.

## Fonti

- [MCP Python SDK: First steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/): host, client, server e le tre cose che un server espone.
- [MCP Python SDK: What's new in v2](https://py.sdk.modelcontextprotocol.io/whats-new/): il cambio di nome da `FastMCP` a `MCPServer`.
- [MCP Python SDK: Tools](https://py.sdk.modelcontextprotocol.io/servers/tools/): schemi dalle annotazioni di tipo, `Field`, annotazioni dei tool e istruzioni.
- [MCP Python SDK: Handling errors](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/): `ToolError`, eccezioni impreviste e `is_error`.
- [MCP Python SDK: Testing](https://py.sdk.modelcontextprotocol.io/get-started/testing/): il client in memoria e `raise_exceptions`.
- [MCP Python SDK: Connect to a real host](https://py.sdk.modelcontextprotocol.io/get-started/real-host/): stdio, comandi di avvio, Claude Desktop e percorsi assoluti.
- [MCP Python SDK: Logging](https://py.sdk.modelcontextprotocol.io/handlers/logging/): standard output, standard error e `print()`.
- [MCP Python SDK: Troubleshooting](https://py.sdk.modelcontextprotocol.io/troubleshooting/): nomi duplicati, l'errore del decoratore e i tool mancanti.
- [mcp su PyPI](https://pypi.org/project/mcp/): la versione attuale e la data di pubblicazione.
- [Specifica MCP 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): nomi dei tool, tipi di errore e requisiti di sicurezza.
- [Documentazione di MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector): le tre interfacce e la versione di Node.js richiesta.
- [MCP Inspector: CLI client](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/cli): metodi, argomenti e codici di uscita.
- [Documentazione di Claude Code: MCP](https://code.claude.com/docs/en/mcp): `claude mcp add`, `/mcp` e l'avviso sui contenuti non fidati.
- [Anthropic: Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): consigli su descrizioni, nomi dei parametri, risposte ed errori.
