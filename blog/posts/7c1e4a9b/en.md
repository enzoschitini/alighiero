You built an assistant and it is useful until someone asks it about something it cannot reach: the ticket system, the database, the shared drive. So you write a function, describe it to the model and ship it. Then a second application needs the same access, then a third, and each one has its own copy of the glue code, its own credentials handling and its own bugs.

The Model Context Protocol (MCP) is an attempt to write that glue once. This article explains what it is, how the pieces fit, what changed in the current version of the specification, and when you are better off without it. Facts about versions and adoption are as of December 14, 2026.

## The problem MCP solves

A language model only produces output. To read your data or act on your systems, the application around it has to offer it **tools**: functions with a name, a description and a schema for their arguments. The model asks for a call, your code runs it and sends the result back. This is called **function calling** or tool use.

Function calling works well. What it does not give you is a shared way to package an integration. If you have four AI applications and six internal systems, building each pairing by hand means up to 24 integrations. With a common protocol, you write six servers and teach four applications the protocol once: ten pieces of work. Those numbers are only an illustration, but they are the argument [Anthropic made when it open-sourced MCP in November 2024](https://www.anthropic.com/news/model-context-protocol): every new data source required its own custom implementation.

So MCP is an open protocol between an AI application and a program that offers it data and actions. It borrows the idea from the Language Server Protocol, which let one language integration work across many code editors.

It helps to be clear about what MCP is not. It does not replace function calling: the model still picks tools the same way. It does not tell your application how to use the model or how to manage context. It standardizes discovery and execution on the other side of the tool call.

## Hosts, clients and servers

The [architecture](https://modelcontextprotocol.io/docs/learn/architecture) has three roles:

| Role | What it is | Example |
| --- | --- | --- |
| Host | The AI application the person uses, which coordinates everything | A code editor, a chat app, your own agent |
| Client | A component inside the host that talks to one server | One per connected server |
| Server | A program that provides data and actions | A file system server, an issue tracker server |

A host connected to three servers runs three clients. "Server" describes the role, not the location: it can be a process on your laptop or a service on the internet.

Messages use **JSON-RPC 2.0**, a small convention for calling a method by sending a JSON object with a method name, parameters and an ID.

The flow of a typical turn is:

1. The client asks the server what it offers, for example with `tools/list`.
2. The host hands those tool definitions to the model, together with the ones from other servers.
3. The model asks to call one.
4. The host routes the call to the right client, which sends `tools/call`.
5. The result goes back into the conversation.

Notice where the decisions live. The host chooses which servers to connect, which tools the model sees and whether a call needs your approval.

## Tools, resources and prompts

A server can offer [three kinds of things](https://modelcontextprotocol.io/specification/2026-07-28/server). The most useful difference between them is who decides when they are used.

| Primitive | Who is in control | What it is for | Example |
| --- | --- | --- | --- |
| Tools | The model | Actions and queries | Create an issue, run a search |
| Resources | The application | Data attached as context | A file, a database schema |
| Prompts | The user | Reusable templates invoked on purpose | A slash command, a menu option |

In practice, tools carry most of the weight, and support for the other two varies. The [MCP connector in the Claude API](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector), for instance, currently supports only tool calls. Before you design around resources or prompts, check that the hosts you care about use them.

Servers can also ask the user for something in the middle of an operation, such as a confirmation or a missing value. This is called **elicitation**, and again the client has to support it.

### A small server

With the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk) (version 2, Python 3.11 or later), a server with one tool and one resource looks like this:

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

Install with `uv add "mcp[cli]"` and try it in the MCP Inspector, a debugging tool, with `uv run mcp dev server.py`. You write no JSON Schema by hand: the type hints become the schema and the docstring becomes the description. That description is what the model reads to decide whether to call the tool, so write it for the model: say what the tool does, when to use it and what it returns.

## Transports

A **transport** is how the messages travel. The [specification defines two](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports):

- **stdio**: the client launches the server as a subprocess and they exchange one JSON message per line through standard input and output. Good for local tools: no network, no ports.
- **Streamable HTTP**: each message is an HTTP POST to a single endpoint, and the reply comes as a JSON object or as a stream of server-sent events. This is the one for remote servers shared by many people, usually protected with OAuth.

The older HTTP+SSE transport is deprecated, so do not start anything new with it. Custom transports are allowed.

## Where the specification stands

MCP versions are dates. The current one is [`2026-07-28`](https://blog.modelcontextprotocol.io/posts/2026-07-28/), and it is the kind of release that breaks things.

### The protocol became stateless

Earlier versions opened a session with a handshake (`initialize`) and, over HTTP, tracked it with an `Mcp-Session-Id` header. Both are gone. Now every request carries its protocol version and the client's capabilities in a `_meta` field, so any server instance behind an ordinary load balancer can answer it. An abridged tool call over HTTP looks like this:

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

The [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) lists consequences worth planning for:

- A server that needs memory between calls (a shopping cart, an open browser) has to return an explicit identifier, a **handle**, which the model passes back as an argument. Treat it as a name, not as proof of permission: check authorization on every call.
- A broken response stream loses the request in flight, and the client has to send it again as a new one. My advice: make tools that write or charge safe to repeat.
- List results now carry cache hints (`ttlMs` and `cacheScope`), and the `Mcp-Method` and `Mcp-Name` headers let gateways route and filter without reading the body.

If you maintain code written for an older version, read the backward compatibility notes before upgrading.

### What was deprecated and what moved out

Three features are deprecated: **Roots** (the client telling the server which folders it could use), **Sampling** (the server asking the client's model to generate text) and protocol **Logging**. They still work, with a deprecation window of at least twelve months, but new code should not use them.

Long-running work moved to an official extension called **Tasks**: the server returns a handle and the client checks back for the result. Extensions are optional and both sides must declare support. Others include MCP Apps (interactive interfaces inside the conversation) and authorization options for machines and enterprises. Support is not uniform across clients, so check the [support matrix](https://modelcontextprotocol.io/extensions/client-matrix).

### What comes next

The project now plans [two releases a year](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/), at the end of March and September, with the next one targeted for March 30, 2027. The [roadmap](https://modelcontextprotocol.io/development/roadmap) names server-initiated events, HTTP over stdio and identity for agents as priorities. It says these are intentions, not promises.

## Adoption

MCP is no longer a single-vendor experiment. In December 2025 Anthropic [donated it to the Agentic AI Foundation](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation), under the Linux Foundation, co-founded with Block and OpenAI. At that time it reported more than 10,000 active public servers and adoption by ChatGPT, Cursor, Gemini, Microsoft Copilot and Visual Studio Code, among others.

In September 2026 the [foundation reported](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise) monthly downloads of its top-tier SDKs approaching half a billion. The December figure was 97 million a month but counted only Python and TypeScript, so the two numbers are not directly comparable. Downloads are not users either, since automated builds inflate them.

The model providers connect to remote servers directly from their APIs. [OpenAI's Responses API](https://developers.openai.com/api/docs/guides/tools-connectors-mcp) has an `mcp` tool type that asks for your approval by default before data is shared with the server. Claude's API has the connector mentioned above, which needs a server reachable over public HTTP and cannot connect to a local stdio server.

## The costs people discover late

### Context

Every tool definition you expose takes up space in the model's context, and you pay for it in tokens. Anthropic's engineering team [wrote in November 2025](https://www.anthropic.com/engineering/code-execution-with-mcp) that most clients loaded all definitions upfront, and that with thousands of tools an agent can process hundreds of thousands of tokens before reading the request. In their example of having the agent write code that loads only what it needs, usage fell from 150,000 tokens to 2,000. That is one example, not a benchmark, and running model-written code requires a sandbox.

Simpler measures come first: connect fewer servers, allow only the tools you need, and use on-demand tool search if your host has it.

### Security

A server's tool descriptions go into the model's context. A malicious server can hide instructions there, an attack called **tool poisoning**. The [MCPTox benchmark](https://arxiv.org/abs/2508.14925) built 1,348 test cases on 45 real servers and ran them against 20 agent setups. The highest attack success rate was 72.8%, more capable models were often more vulnerable, and refusals were rare (under 3% even for the model that refused most). The models tested are older than today's, so read the numbers as proof that the risk is real, not as the current rate.

The protocol cannot enforce safety by itself. Before connecting a server:

- **Know who runs it.** A local server executes with the same privileges as your client. Read the exact startup command and sandbox it when you can.
- **Read the tool definitions**, not only the names. A server can change them later, so pin or review changes if your platform allows it.
- **Keep a person in the loop** for anything that writes, deletes, spends or sends. The specification recommends this.
- **Grant narrow permissions.** Do not start with a token that can do everything.
- **Treat tool results as untrusted data.** A web page or a ticket comment can carry instructions too.
- If you write a server, **do not pass the client's token through** to another API. The [security best practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices) call this an anti-pattern.

## When plain function calling is enough

Here is the same `add` capability as a plain tool for the [Claude API](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), with no protocol:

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
# Pass `tools` to the model; when it asks for "add", call add(**block.input).
```

No second process, no transport, no extra authentication, and a debugger can step straight through it.

| Situation | Better choice |
| --- | --- |
| One application, a handful of tools, one team | Function calling |
| The tools need your application's in-memory state | Function calling |
| Prototype to find out whether tools help at all | Function calling |
| The same integration used by several applications | MCP |
| You want users of hosts you do not control to use your product | MCP |
| Users of your application should plug in their own integrations | MCP |
| Another team owns the system and can publish a server for it | MCP |

Three common mistakes:

1. **Wrapping every internal function in a server** because it sounds like the modern way. You add a deployment and a failure point with no second consumer.
2. **Mirroring a whole REST API as tools.** The model gets dozens of near-identical options and you pay for all of them. Design tools around tasks, such as "find the customer's open orders".
3. **Assuming any MCP server works fully in any host.** Version, transport, primitives and extensions all have to match.

You do not have to choose forever. Keep the business logic in ordinary functions with clear types and descriptions. Offer them as direct tools today; when a second consumer appears, put a thin MCP server around the same functions.

## What to do next

If you use AI tools: connect one server you trust to something read-only, watch which calls it makes, and only then grant write access.

If you build: list who would consume your integration. If the answer is "only this application", use function calling and move on. If there are two or more consumers, or you cannot know them in advance, write an MCP server, target `2026-07-28`, start with a few read-only tools and test it in every host you promise to support.

## Sources

- [Specification 2026-07-28: Server features](https://modelcontextprotocol.io/specification/2026-07-28/server): tools, resources and prompts and who controls each.
- [Architecture overview](https://modelcontextprotocol.io/docs/learn/architecture): hosts, clients, servers, JSON-RPC, discovery and the tool call flow.
- [Specification 2026-07-28: Transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports): stdio, Streamable HTTP and custom transports.
- [Specification 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): state handles, human approval and security requirements.
- [Specification 2026-07-28: Key changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog): statelessness, deprecations, Tasks and cache fields.
- [The 2026-07-28 Specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/): release overview, headers, extensions and deprecation window.
- [A More Predictable Release Cycle for MCP](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/): the release calendar and the March 30, 2027 target.
- [MCP Roadmap](https://modelcontextprotocol.io/development/roadmap): priorities for the coming releases.
- [Extension Support Matrix](https://modelcontextprotocol.io/extensions/client-matrix): the official extensions and uneven client support.
- [Security Best Practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices): local server risks, token passthrough and scope minimization.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): the server example, installation and requirements.
- [Introducing the Model Context Protocol](https://www.anthropic.com/news/model-context-protocol): the launch date and the original problem.
- [Donating the Model Context Protocol](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation): governance and adoption figures from December 2025.
- [AAIF Launches MCPA Certification](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise): SDK download figures from September 2026.
- [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp): the context cost of tool definitions and the token example.
- [MCPTox: A Benchmark for Tool Poisoning Attack](https://arxiv.org/abs/2508.14925): tool poisoning test cases and success rates.
- [Claude API: Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview): how function calling works and the tool definition format.
- [Claude API: MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector): limits of the connector and changing tool lists.
- [OpenAI API: MCP servers](https://developers.openai.com/api/docs/guides/tools-connectors-mcp): the `mcp` tool type and default approvals.
