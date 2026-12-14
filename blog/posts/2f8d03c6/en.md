You want a model to reach something of yours: a folder of notes, an internal API, a database. You can write glue code for one assistant and write it again for the next, or you can write one server that any compatible application knows how to talk to. That is what the Model Context Protocol (MCP) is for.

The first server is not much code. The hard parts are elsewhere: the model picks the wrong tool, the host shows nothing, or an example you copied imports a class that no longer exists. This article goes from an empty folder to a tested server and covers those parts on the way.

Versions move fast here, so here are the dates. The code below was run in December 2026 with version 2.3.0 of `mcp`, the official Python software development kit (SDK), released on October 2, 2026, and Python 3.12. It follows the 2026-07-28 revision of the MCP specification.

## What you are building

Three words come up all the time:

- **Host**: the application the user talks to, such as Claude Desktop, Claude Code or an IDE.
- **Client**: the part inside the host that speaks MCP.
- **Server**: your program. It exposes things to clients and never talks to the model directly.

A server can expose **tools** (functions the model decides to call), **resources** (data the application loads into context) and **prompts** (message templates the user picks). Start with tools.

Our server gives a model read access to a folder of team notes written in Markdown, through two tools: `search_notes` to find a note and `read_note` to open it. It is small, but it raises the real questions: how to describe arguments, what to return and what to do when something fails.

## From an empty folder

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/), a Python project manager. In the empty folder:

```bash
uv init --bare --python 3.12
uv add "mcp[cli]"
uv add --dev pytest
mkdir notes
```

The `cli` extra adds the `mcp` command. Add two files to `notes`: `deploy.md`, containing a line such as "Run the tests, tag the release, then deploy.", and `onboarding.md`, containing anything else.

If you follow an older tutorial, watch the import. In version 2 of the SDK, the `FastMCP` class was renamed to `MCPServer`, and the old `mcp.server.fastmcp` module is gone. Code written for version 1 fails on its first line.

## Write the server

Save this as `server.py`:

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

You wrote no JSON and no protocol handling. The SDK takes the tool name from the function name, the description from the docstring and the input schema from the type hints. A parameter with a default, like `limit`, becomes optional.

`mcp.run()` with no arguments starts a **stdio** server: the host launches your file as a child process and exchanges messages through its standard input and output. Keep the call under `if __name__ == "__main__":`, because tools such as `mcp run` import the file instead of executing it.

## Write descriptions a model can use

The name, the description and the schema are all the model has when deciding whether and how to call your tool. Anthropic's guide to writing tools for agents suggests describing a tool as you would to a new hire. In practice, a description should answer these questions:

| Question | In `search_notes` |
|---|---|
| What does it do and return? | Returns the names of matching notes |
| How does it behave? | Substring match, not semantic |
| How should the input look? | One keyword, with an example |
| What if nothing is found? | Empty list |
| What comes next? | Pass a name to `read_note` |

The "not semantic" sentence matters most. Without it, a model has no reason to suspect that "how do we ship to production?" will find nothing.

A few more rules that pay off:

- **Name parameters without ambiguity.** The same guide prefers `user_id` to `user`.
- **Put constraints in the schema, not only in prose.** `Field(ge=1, le=20)` becomes `minimum` and `maximum`. A call with `limit=999` is rejected before your function runs, and the model receives the reason. For a fixed set of values, use `Literal["a", "b"]`.
- **Return only what helps the next step.** Names are enough for a search. The full text of every match would fill the model's context with things it did not ask for.
- **Use `instructions` for how tools work together**, not to repeat docstrings. A host may leave them out, so a rule that must hold belongs in the code.
- **Keep names simple and unique.** The specification recommends 1 to 128 characters among ASCII letters, digits, `_`, `-` and `.`.

`ToolAnnotations` adds hints such as "this tool only reads". A client may use them to decide whether to ask the user for confirmation. They are not a security control: the specification says clients must treat annotations as untrusted unless the server is trusted.

### Make errors actionable

Look at what `read_note` does with a wrong name. It raises `ToolError` with the list of valid names. The call comes back marked as failed (`is_error`), the model reads the message and it can try again.

Two alternatives are worse. If you `return` the error as a string, it looks like a successful answer. If you let an unexpected exception escape, the model only gets `Error executing tool read_note`, while the traceback stays in your server log. That second behavior protects your internals, but it gives the model nothing to fix.

## Call it from a client

The SDK also includes a client. Save this as `client.py`:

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

Run `uv run python client.py`. Besides the server's log lines, you should see:

```text
search_notes - Search the team's Markdown notes and return the names of the notes that match.
read_note - Return the full Markdown text of one note. Call search_notes first if you don't know the name.
{'result': ['deploy']}
True Error executing tool read_note: No note named '../server'. Available notes: deploy, onboarding.
```

The last call tries to leave the notes folder. It fails because `read_note` looks the name up among the existing files instead of building a path from whatever it receives.

Note that a failing tool does not raise an exception on the client side. Check `is_error`; a `try/except` around `call_tool` will not catch it.

## Test it

### Automated tests

`Client` also accepts the server object itself and connects in memory, with no subprocess and no port. Save as `test_server.py`:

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

`uv run pytest` should report four passing tests. `raise_exceptions=True` shows the real message of failures that happen outside your tool functions; a failing tool still returns a result with `is_error`.

These tests prove that the server behaves as written. They do not prove that a model will choose the right tool. For that, give a real host a few realistic questions and watch which calls it makes.

### MCP Inspector

The Inspector is the reference tool for testing and debugging MCP servers. It has a web interface, a command line mode and a terminal interface. It needs Node.js; the documentation currently asks for 22.23.4+, 24.22.1+ or 26.12.1+.

To open the web interface:

```bash
uv run mcp dev server.py
```

Open the printed URL, look at your tools and read their descriptions as if you had never seen the code. Then call them with good and bad input.

For scripts and continuous integration, use the command line mode:

```bash
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/list
npx -y @modelcontextprotocol/inspector --cli uv run server.py --method tools/call --tool-name search_notes --tool-arg query=deploy
```

`tools/list` shows exactly the schema a client receives, which is a good place to catch a missing description. When a tool call returns an error, the command exits with code 5, so a pipeline can stop there.

## Connect it to a real host

For a local server, connecting means giving the host one launch command, with an **absolute path**. In Claude Code:

```bash
claude mcp add notes -- uv run --with "mcp[cli]" mcp run /absolute/path/to/server.py
```

Then type `/mcp` in a session to check that the server is connected. For Claude Desktop, the SDK can write the configuration for you with `uv run mcp install server.py`; quit the application completely and reopen it. Other hosts use a JSON file containing the same command.

## Common mistakes

| Symptom | Likely cause | Fix |
|---|---|---|
| `No module named 'mcp.server.fastmcp'` | A version 1 example running on version 2 | Use `MCPServer`, or pin `mcp<2` for old code |
| `TypeError` about the `@tool` decorator | `@mcp.tool` without parentheses | Write `@mcp.tool()` |
| The command "hangs" with no output | A stdio server waiting for a client | That is normal; test with a client or the Inspector |
| Works in the terminal, not in the host | Relative path, or the host cannot find `uv` | Use absolute paths for both |
| Changes do not show up | The host still has the old server or config | Restart the host |
| The connection drops | Something wrote to standard output | Use `logging`, never `print()` |
| A tool is missing | Two tools with the same name; the first one wins | Rename one and check the log for `Tool already exists` |

The `print()` case deserves a word. In a stdio server, standard output carries the protocol. The SDK redirects some stray output to standard error while serving, but text printed at import time or left in a buffer can still corrupt the stream. The `logging` module writes to standard error by default.

## Before you share it

This server is read-only and local. Keep in mind what changes when yours is not.

- The specification requires servers to validate all inputs, implement access controls, rate limit tool calls and sanitize outputs. The type hints cover only part of the first item.
- Whatever a tool returns goes to the model. A note containing instructions can try to steer it (prompt injection), so think about who can write to the sources you expose.
- A tool that deletes, sends or pays needs more care. Mark it honestly, check permissions inside the function and expect the host to ask the user. The specification recommends that a person can always deny a call.
- To serve other machines, the SDK supports Streamable HTTP (`uv run mcp run server.py --transport streamable-http`). That brings authorization and deployment, which this article does not cover.

The example also has limits of its own: it rereads every file on each search, and it follows whatever you put in `notes`, symbolic links included. That is fine for a small folder you control, not for a large or shared one.

A good next step is to replace the notes with your own data, keep the number of tools small and run the same checks: read the schema in the Inspector, write tests for the failures, then watch a model use it.

## Sources

- [MCP Python SDK: First steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/): host, client, server and the three primitives.
- [MCP Python SDK: What's new in v2](https://py.sdk.modelcontextprotocol.io/whats-new/): the rename from `FastMCP` to `MCPServer`.
- [MCP Python SDK: Tools](https://py.sdk.modelcontextprotocol.io/servers/tools/): schemas from type hints, `Field`, annotations and instructions.
- [MCP Python SDK: Handling errors](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/): `ToolError`, unexpected exceptions and `is_error`.
- [MCP Python SDK: Testing](https://py.sdk.modelcontextprotocol.io/get-started/testing/): the in-memory client and `raise_exceptions`.
- [MCP Python SDK: Connect to a real host](https://py.sdk.modelcontextprotocol.io/get-started/real-host/): stdio, launch commands, Claude Desktop and absolute paths.
- [MCP Python SDK: Logging](https://py.sdk.modelcontextprotocol.io/handlers/logging/): standard output, standard error and `print()`.
- [MCP Python SDK: Troubleshooting](https://py.sdk.modelcontextprotocol.io/troubleshooting/): duplicate names, the decorator error and missing tools.
- [mcp on PyPI](https://pypi.org/project/mcp/): the current version and its release date.
- [MCP specification 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): tool names, error types and security requirements.
- [MCP Inspector documentation](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector): the three interfaces and the Node.js requirement.
- [MCP Inspector: CLI client](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/cli): methods, arguments and exit codes.
- [Claude Code documentation: MCP](https://code.claude.com/docs/en/mcp): `claude mcp add`, `/mcp` and the warning about untrusted content.
- [Anthropic: Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): advice on descriptions, parameter names, responses and errors.
