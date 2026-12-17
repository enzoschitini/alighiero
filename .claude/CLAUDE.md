# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Alighiero is a set of LLM agents built on LangChain Deep Agents (`deepagents`), with a terminal CLI, a web chat and a local tracing dashboard. Python >= 3.14, managed with `uv`. Run everything from the repository root.

## Commands

```bash
uv sync                                            # create .venv and install from uv.lock

uv run python -m pytest                            # all tests except `live` (offline, no API cost)
uv run python -m pytest tests/unit                 # one kind: unit, integration, architecture, smoke
uv run python -m pytest tests/integration/agents/test_agents.py -k laura   # one file, tests matching a name
uv run python -m pytest -m "not slow"              # skip the slowest tests
uv run python -m pytest -m live                    # real models, paid (keys in .env)

uv run alighiero [web tracing cli] [--agent NAME]       # launcher: menu (or names) to start several interfaces in one terminal
uv run python -m src.frontend.cli [--agent laura|laura-deep]
uv run python -m src.frontend.web.server [--port 8000]
uv run python -m src.frontend.tracing [--port 8100]     # --check validates the JS/CSS, --smoke tests the UI without a browser
uv run python -m src.frontend.events "question" [--level primary|secondary|debug]
uv run python -m src.applications.parser "text"
uv run python -m src.extract.runner                     # extract the sample files to Markdown
```

`testpaths` limits pytest to `tests/`. Tests are grouped by kind first (`unit/`, `integration/`, `architecture/`, `smoke/`, `live/`), then mirror `src/`; shared fakes live in `tests/support/`. Where to put a new test and the conventions are in `tests/README.md`, and every folder has its own README. `live` tests are skipped unless `-m` names `live` (`tests/conftest.py`).

The CLI, web chat, events, parser and `src/agents/laura_deep/eval/run.py` call paid APIs (`run.py --list` is free). Keys come from `.env` (template: `.env.example`). There is no linter, formatter or type checker configured for the project; `docs/python-standards/` is a standalone template with its own config, not this repo's rules.

Many modules state in their docstring how to test them ("Teste (sem custo)" / "Como testar"), often by running the file itself.

## Architecture

### Layers

`tests/architecture/test_layers.py` enforces the dependency direction inside `src/`:

```
storage, logging  <-  extract, vector_store  <-  embedding
storage, logging  <-  harness
harness, vector_store, embedding  <-  agents
harness  <-  applications
agents, applications (catalogs only)  <-  frontend
```

The exact table is `ALLOWED` in `test_layers.py`; `frontend` may also import `storage`, `logging`, `extract`, `vector_store` and `embedding`.

- `harness` must not name any specific agent, subagent or tool (the test greps for those names).
- `agents` and `applications` do not import each other.
- `frontend` reaches them only through `agents/catalog.py` and `applications/catalog.py`; `frontend/cli`, `web`, `tracing` and `events` do not import one another.

A new top-level package in `src/` fails the test until it is added to `LAYERS` and `ALLOWED`. `KNOWN_LOOSE_PACKAGES` and `KNOWN_VIOLATIONS` are empty: do not add to them to make a new import pass.

### How an agent is assembled

`AgentSpec` (`harness/spec.py`) is the whole definition of an agent: model (`"provider:model"`), prompts, tool groups, subagents, memory, limits and harness profile. Each folder in `agents/` exports `build_spec()` and is registered in `agents/catalog.py`. There are two: `laura` (default, quick answers) and `laura-deep` (research coordinator with its own researchers, in `agents/shared/research/`). Each has its own copy of `prompts/rules/*.md` (loaded in filename order) and `prompts/skills/*/SKILL.md`, so a shared prompt change usually has to be made in both.

`AgentRuntime` (`harness/runtime.py`) is what every interface starts. It holds what survives a model switch (memory, toolkit, tracer, attachments) and uses `AgentBuilder` (`harness/builder.py`) to call `create_deep_agent`. Without model credentials it still starts, with `agent=None` and a `startup_error`.

- **Tools**: one `ToolGroup` subclass per theme. A tool's return value goes to the model; `publish()` sends data such as sources to a `SideChannel` that the interfaces read. The harness adds the `files` group itself.
- **Subagents**: `SubagentDef` (light) or `DeepSubagentDef` (with its own team). They are compiled rather than passed to deepagents as dicts, because the model's `HarnessProfile` would otherwise replace their system prompts.
- **Provider differences** (parameter names, thinking/reasoning) belong in `harness/model/provider_rules.py`. A new model also needs a price in `harness/model/pricing.py`, or its cost is recorded as null.
- **Filesystem**: the agent sees only `/workspace/` (`local_database/workspace/`) and `/prompts/` (read-only). Rules are in `harness/prompts/workspace.py`; the first match wins and no match means allowed, hence the final deny.
- **History**: the agent runs without a checkpointer. Each turn resends the conversation as text only, without earlier tool calls and results.

### Streaming, tracing, storage

`AgentStreamer` (`harness/streaming/`) runs a turn in a thread and emits JSON-serializable `StreamEvent`s with a `visibility` level. The CLI renders them, the web server forwards them as SSE, and the `Tracer` (`harness/tracing/`, format documented in its README) records them. The final answer is the one in `run/end`; deltas are provisional.

Persistence goes through the ports in `storage/base.py`, chosen by `storage/factory.py` (only `local`, under `local_database/`, ignored by git). The tracing dashboard only reads `local_database/tracing/`.

### Web frontend

Both UIs are plain JavaScript with no build step, no framework and no CDN, served by stdlib HTTP servers bound to localhost.

- Chat (`frontend/web/chat/`): ES modules; CSP is `script-src 'self'`, so no inline scripts. The route list is in the docstring of `frontend/web/server/app.py`.
- Tracing (`frontend/tracing/src/`): files concatenated in alphabetical order into one HTML page, under the global `TA` namespace (conventions in `frontend/tracing/README.md`).

An application is registered in `APPLICATIONS` and, if it runs, `load_runners()` (both in `applications/catalog.py`), plus `frontend/web/chat/apps/registry.js`. `images` and `content` are front-end previews with no runner.

## Conventions

- Comments and docstrings are in Portuguese; identifiers are in English. Every user-facing text (CLI, web chat, launcher, errors, logs, argparse help) is written in English. The agents' prompts (`prompts/**/*.md`) are in Portuguese.
- The web chat is translated into Portuguese and Italian (language picker in Settings > Appearance; changing it reloads the page). Wrap every new visible string in `tr("English text")` or `plural(n, "{count} x", "{count} xs")` from `js/core/i18n.js`, with a literal first argument and whole sentences with `{placeholders}`, and add the translations to `js/i18n/pt.js` and `it.js`. `uv run python -m src.frontend.web.i18n --missing pt` lists what is missing; `tests/unit/frontend/web/test_web_i18n.py` fails on missing or unused keys. Static `index.html` texts are translated on load. Fixed texts the server sends in English (application catalog, agent descriptions, suggestions, skills and modes, the default knowledge base) are translated as they arrive by `js/core/server_texts.js`; their keys come from the Python catalogs (`data_keys` in `src/frontend/web/i18n.py`), so changing one of those texts also needs new translations. `blog/`, `js/ui/dom.js`, `clipboard.js`, `markdown.js` and `js/core/log.js` are also bundled into the public website and must not import `i18n.js` (the blog has its own `blog/i18n.js`).
- Entry points insert the repo root into `sys.path` before importing (hence `# noqa: E402`), so they also run with the editor's Play button. Keep it.

## Outdated documentation

`src/CLAUDE.md` and parts of the READMEs predate the move into layers (`src.cli`, `src.server`, `src.tracing_app`, `bootstrap.py`, `src/data/`). Trust the code and the commands above.

`src/docs/`, `study/` and the `docs/` folders inside modules are study material and design reports, not runtime code.
