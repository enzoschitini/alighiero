Você quer que um modelo alcance algo seu: uma pasta de anotações, uma API interna, um banco de dados. Dá para escrever um código de integração para um assistente e escrever tudo de novo para o próximo. Ou dá para escrever um único servidor com o qual qualquer aplicação compatível sabe conversar. É para isso que existe o Model Context Protocol (MCP).

O primeiro servidor exige pouco código. O difícil está em outro lugar: o modelo escolhe a ferramenta errada, o host não mostra nada ou o exemplo que você copiou importa uma classe que não existe mais. Este artigo vai da pasta vazia até um servidor testado e trata desses problemas pelo caminho.

As versões mudam rápido nessa área, então vão as datas. O código abaixo foi executado em dezembro de 2026 com a versão 2.3.0 do `mcp`, o kit de desenvolvimento (SDK) oficial para Python, lançada em 2 de outubro de 2026, e com Python 3.12. Ele segue a revisão 2026-07-28 da especificação do MCP.

## O que você vai construir

Três palavras aparecem o tempo todo:

- **Host**: a aplicação com a qual o usuário conversa, como o Claude Desktop, o Claude Code ou um IDE.
- **Client**: a parte dentro do host que fala MCP.
- **Server**: o seu programa. Ele expõe coisas para os clients e nunca fala direto com o modelo.

Um servidor pode expor **tools** (ferramentas: funções que o modelo decide chamar), **resources** (dados que a aplicação carrega no contexto) e **prompts** (modelos de mensagem que o usuário escolhe). Comece pelas tools.

Nosso servidor dá a um modelo acesso de leitura a uma pasta de anotações de equipe em Markdown, por meio de duas ferramentas: `search_notes` para achar uma nota e `read_note` para abri-la. É pequeno, mas já levanta as perguntas de verdade: como descrever os argumentos, o que devolver e o que fazer quando algo falha.

## Partindo de uma pasta vazia

Você precisa de Python 3.11 ou mais recente e do [uv](https://docs.astral.sh/uv/), um gerenciador de projetos Python. Dentro da pasta vazia:

```bash
uv init --bare --python 3.12
uv add "mcp[cli]"
uv add --dev pytest
mkdir notes
```

O extra `cli` instala o comando `mcp`. Coloque dois arquivos em `notes`: `deploy.md`, com uma linha como "Run the tests, tag the release, then deploy.", e `onboarding.md`, com qualquer outro conteúdo.

Se você estiver seguindo um tutorial antigo, atenção ao import. Na versão 2 do SDK, a classe `FastMCP` passou a se chamar `MCPServer`, e o módulo antigo `mcp.server.fastmcp` deixou de existir. Código escrito para a versão 1 falha logo na primeira linha.

## Escreva o servidor

Salve como `server.py`:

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

Você não escreveu JSON nem tratou nada do protocolo. O SDK tira o nome da ferramenta do nome da função, a descrição da docstring e o esquema de entrada das anotações de tipo. Um parâmetro com valor padrão, como `limit`, passa a ser opcional.

`mcp.run()` sem argumentos inicia um servidor **stdio**: o host executa o seu arquivo como processo filho e troca mensagens pela entrada e pela saída padrão. Deixe a chamada sob `if __name__ == "__main__":`, porque comandos como `mcp run` importam o arquivo em vez de executá-lo.

## Escreva descrições que o modelo consiga usar

Nome, descrição e esquema são tudo o que o modelo tem para decidir se chama a ferramenta e como. O guia da Anthropic sobre escrever ferramentas para agentes sugere descrever cada uma como você faria para alguém que acabou de entrar na equipe. Na prática, a descrição precisa responder a estas perguntas:

| Pergunta | Em `search_notes` |
|---|---|
| O que faz e o que devolve? | Devolve os nomes das notas encontradas |
| Como se comporta? | Busca por trecho de texto, não semântica |
| Como deve ser a entrada? | Uma palavra-chave, com exemplo |
| E se não achar nada? | Lista vazia |
| Qual é o próximo passo? | Passar um nome para `read_note` |

A frase sobre a busca não ser semântica é a mais importante. Sem ela, o modelo não tem por que imaginar que "como publicamos em produção?" não vai encontrar nada.

Outras regras que compensam:

- **Dê nomes sem ambiguidade aos parâmetros.** O mesmo guia prefere `user_id` a `user`.
- **Coloque as restrições no esquema, não só no texto.** `Field(ge=1, le=20)` vira `minimum` e `maximum`. Uma chamada com `limit=999` é recusada antes de a função rodar, e o modelo recebe o motivo. Para um conjunto fixo de valores, use `Literal["a", "b"]`.
- **Devolva só o que ajuda no próximo passo.** Numa busca, os nomes bastam. O texto inteiro de cada resultado encheria o contexto do modelo com coisas que ele não pediu.
- **Use `instructions` para explicar como as ferramentas se combinam**, não para repetir docstrings. O host pode ignorá-las, então uma regra obrigatória tem de estar no código.
- **Mantenha nomes simples e únicos.** A especificação recomenda de 1 a 128 caracteres entre letras ASCII, dígitos, `_`, `-` e `.`.

`ToolAnnotations` acrescenta dicas como "esta ferramenta só lê". O client pode usá-las para decidir se pede confirmação ao usuário. Elas não são um controle de segurança: segundo a especificação, os clients devem tratar essas anotações como não confiáveis, a menos que o servidor seja confiável.

### Faça erros que dê para corrigir

Veja o que `read_note` faz com um nome errado: lança `ToolError` com a lista de nomes válidos. A chamada volta marcada como falha (`is_error`), o modelo lê a mensagem e pode tentar de novo.

As duas alternativas são piores. Se você devolver o erro como texto com `return`, ele parece uma resposta bem-sucedida. Se deixar escapar uma exceção inesperada, o modelo recebe apenas `Error executing tool read_note`, e o traceback fica no log do servidor. Esse segundo comportamento protege os detalhes internos, mas não dá ao modelo nada para consertar.

## Chame o servidor a partir de um client

O SDK também traz um client. Salve como `client.py`:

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

Execute `uv run python client.py`. Além das linhas de log do servidor, você deve ver:

```text
search_notes - Search the team's Markdown notes and return the names of the notes that match.
read_note - Return the full Markdown text of one note. Call search_notes first if you don't know the name.
{'result': ['deploy']}
True Error executing tool read_note: No note named '../server'. Available notes: deploy, onboarding.
```

A última chamada tenta sair da pasta de notas. Ela falha porque `read_note` procura o nome entre os arquivos existentes, em vez de montar um caminho com o que receber.

Repare que uma ferramenta que falha não gera exceção do lado do client. Confira `is_error`; um `try/except` em volta de `call_tool` não vai capturar nada.

## Teste

### Testes automatizados

`Client` também aceita o próprio objeto do servidor e se conecta em memória, sem subprocesso e sem porta. Salve como `test_server.py`:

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

`uv run pytest` deve mostrar quatro testes passando. `raise_exceptions=True` exibe a mensagem real das falhas que acontecem fora das funções das ferramentas; uma ferramenta que falha continua devolvendo um resultado com `is_error`.

Esses testes provam que o servidor se comporta como foi escrito. Não provam que um modelo vai escolher a ferramenta certa. Para isso, faça algumas perguntas realistas num host de verdade e observe as chamadas.

### MCP Inspector

O Inspector é a ferramenta de referência para testar e depurar servidores MCP. Tem interface web, modo de linha de comando e interface de terminal. Precisa do Node.js; hoje a documentação pede 22.23.4+, 24.22.1+ ou 26.12.1+.

Para abrir a interface web:

```bash
uv run mcp dev server.py
```

Abra a URL exibida, veja suas ferramentas e leia as descrições como se nunca tivesse visto o código. Depois chame cada uma com entradas boas e ruins.

Para scripts e integração contínua, use o modo de linha de comando:

```bash
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/list
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/call --tool-name search_notes --tool-arg query=deploy
```

`tools/list` mostra exatamente o esquema que o client recebe, um bom lugar para flagrar uma descrição faltando. Quando a chamada de uma ferramenta devolve erro, o comando termina com código 5, e o pipeline pode parar ali.

## Conecte a um host de verdade

Para um servidor local, conectar é informar ao host um comando de inicialização, com **caminho absoluto**. No Claude Code:

```bash
claude mcp add notes -- uv run --with "mcp[cli]" mcp run /absolute/path/to/server.py
```

Depois digite `/mcp` numa sessão para conferir se o servidor está conectado. No Claude Desktop, o SDK escreve a configuração para você com `uv run mcp install server.py`; feche o aplicativo por completo e abra de novo. Outros hosts usam um arquivo JSON com o mesmo comando.

## Erros comuns

| Sintoma | Causa provável | Como resolver |
|---|---|---|
| `No module named 'mcp.server.fastmcp'` | Exemplo da versão 1 rodando na versão 2 | Use `MCPServer`, ou fixe `mcp<2` para código antigo |
| `TypeError` sobre o decorador `@tool` | `@mcp.tool` sem parênteses | Escreva `@mcp.tool()` |
| O comando "trava" sem mostrar nada | Servidor stdio esperando um client | É normal; teste com um client ou com o Inspector |
| Funciona no terminal, mas não no host | Caminho relativo, ou o host não encontra o `uv` | Use caminhos absolutos para os dois |
| As mudanças não aparecem | O host ainda está com o servidor ou a configuração antiga | Reinicie o host |
| A conexão cai | Algo escreveu na saída padrão | Use `logging`, nunca `print()` |
| Falta uma ferramenta | Duas com o mesmo nome; vale a primeira | Renomeie uma e procure `Tool already exists` no log |

O caso do `print()` merece uma explicação. Num servidor stdio, a saída padrão carrega o protocolo. O SDK desvia parte das escritas indevidas para a saída de erro enquanto atende, mas um texto impresso durante o import ou retido em buffer ainda pode corromper o fluxo. O módulo `logging` escreve na saída de erro por padrão.

## Antes de compartilhar

Este servidor é local e só lê. Tenha em mente o que muda quando o seu não for assim.

- A especificação exige que os servidores validem todas as entradas, implementem controle de acesso, limitem a taxa de chamadas e higienizem as saídas. As anotações de tipo cobrem só parte do primeiro item.
- Tudo o que uma ferramenta devolve vai para o modelo. Uma nota com instruções pode tentar desviá-lo (prompt injection), então pense em quem pode escrever nas fontes que você expõe.
- Uma ferramenta que apaga, envia ou paga pede mais cuidado. Anote-a com honestidade, confira permissões dentro da função e conte com que o host peça confirmação ao usuário. A especificação recomenda que uma pessoa sempre possa negar uma chamada.
- Para atender outras máquinas, o SDK oferece Streamable HTTP (`uv run mcp run server.py --transport streamable-http`). Isso traz autorização e implantação, que este artigo não cobre.

O exemplo também tem limites próprios: relê todos os arquivos a cada busca e segue o que você colocar em `notes`, inclusive links simbólicos. Serve para uma pasta pequena que você controla, não para uma grande ou compartilhada.

Um bom próximo passo é trocar as notas pelos seus dados, manter poucas ferramentas e repetir as mesmas verificações: leia o esquema no Inspector, escreva testes para as falhas e depois observe um modelo usando o servidor.

## Fontes

- [MCP Python SDK: First steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/): host, client, server e os três tipos de recurso exposto.
- [MCP Python SDK: What's new in v2](https://py.sdk.modelcontextprotocol.io/whats-new/): a mudança de nome de `FastMCP` para `MCPServer`.
- [MCP Python SDK: Tools](https://py.sdk.modelcontextprotocol.io/servers/tools/): esquemas a partir das anotações de tipo, `Field`, anotações de ferramenta e instruções.
- [MCP Python SDK: Handling errors](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/): `ToolError`, exceções inesperadas e `is_error`.
- [MCP Python SDK: Testing](https://py.sdk.modelcontextprotocol.io/get-started/testing/): o client em memória e `raise_exceptions`.
- [MCP Python SDK: Connect to a real host](https://py.sdk.modelcontextprotocol.io/get-started/real-host/): stdio, comandos de inicialização, Claude Desktop e caminhos absolutos.
- [MCP Python SDK: Logging](https://py.sdk.modelcontextprotocol.io/handlers/logging/): saída padrão, saída de erro e `print()`.
- [MCP Python SDK: Troubleshooting](https://py.sdk.modelcontextprotocol.io/troubleshooting/): nomes duplicados, o erro do decorador e ferramentas sumidas.
- [mcp no PyPI](https://pypi.org/project/mcp/): a versão atual e a data de lançamento.
- [Especificação MCP 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): nomes de ferramentas, tipos de erro e requisitos de segurança.
- [Documentação do MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector): as três interfaces e o requisito de Node.js.
- [MCP Inspector: CLI client](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/cli): métodos, argumentos e códigos de saída.
- [Documentação do Claude Code: MCP](https://code.claude.com/docs/en/mcp): `claude mcp add`, `/mcp` e o alerta sobre conteúdo não confiável.
- [Anthropic: Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): conselhos sobre descrições, nomes de parâmetros, respostas e erros.
