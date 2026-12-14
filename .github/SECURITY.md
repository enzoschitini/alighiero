# Security Policy

## Reporting a vulnerability

Please report it privately: open the repository's **Security** tab and choose **Report a vulnerability** (GitHub private vulnerability reporting).

**Do not open a public issue, pull request or discussion** about a vulnerability.

Include what you can:

- the commit you tested, your operating system and the interface involved (CLI, web chat, tracing dashboard, parser);
- the steps to reproduce it and what an attacker would gain;
- logs or traces, if useful.

**Never include real API keys or other people's data.** Replace them with placeholders, and check traces and logs before attaching them. If a key of yours was exposed, revoke it with its provider.

## What is in scope

Vulnerabilities in the code of this repository, for example:

- the agent reading or writing files outside what it is allowed to access;
- another website or machine reaching the local web servers or their data;
- web pages, documents or attachments that make the agent or the web interface do something unsafe (including prompt injection with a concrete effect);
- secrets ending up in traces, logs or responses.

Flaws in third-party services or libraries should be reported to their maintainers, unless the problem is in how Alighiero uses them.

## Using Alighiero safely

- The web chat and the tracing dashboard are meant for local use. They listen on `localhost` by default and have no login. Do not expose them to a network, for example with the web chat's `--host` option or through a proxy or tunnel.
- Keep API keys in `.env`, which git ignores. Do not commit it.
- Conversations, attachments and traces are stored on your machine under `local_database/`. Traces include full prompts and replies, so treat that folder as sensitive.
- What you send to an agent goes to the external services it uses, such as the model provider, web search and the vector database.
