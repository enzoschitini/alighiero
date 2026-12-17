# Contributing to Alighiero

Please read the [Code of Conduct](CODE_OF_CONDUCT.md). To report a vulnerability, follow the [Security Policy](SECURITY.md).

[CLAUDE.md](../.claude/CLAUDE.md) describes the commands and the architecture in more detail. `src/CLAUDE.md` and parts of the READMEs predate the current layout: when they disagree with the code, trust the code.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 or higher. Run every command from the repository root.

```bash
uv sync                  # creates .venv and installs what uv.lock lists
cp .env.example .env     # CMD: copy .env.example .env
```

Fill in `.env`, which git ignores. The default agent needs only `OPENAI_API_KEY`; the [README](../README.md#3-set-up-environment-variables) lists the other variables. You don't need any key to run the tests.

## Tests

```bash
uv run python -m pytest                                    # all tests except live
uv run python -m pytest tests/unit                         # only unit tests (fast)
uv run python -m pytest tests/integration/agents/test_agents.py -k laura   # one file, tests matching a name
uv run python -m pytest -m live                            # real models: costs money
```

The tests run offline and cost nothing, except `tests/live/`, which runs only with `-m live`. They are grouped by kind (`unit`, `integration`, `architecture`, `smoke`, `live`); [tests/README.md](../tests/README.md) explains where a new test goes.

Every test should pass. `src/embedding`, `src/extract`, `src/logging` and `src/vector_store` still sit outside the layers: `tests/architecture/test_layers.py` lists those known imports and passes with them, and fails if your change adds a new one.

No linter, formatter or type checker is configured, and the repository has no CI workflows, so run the tests yourself. `docs/python-standards/` is a standalone template with its own configuration, not the rules of this repository.

## Commands that call paid APIs

These use the keys in your `.env` and are billed by the provider:

| Command | What it runs |
| --- | --- |
| `uv run python -m src.frontend.cli` | Terminal chat |
| `uv run python -m src.frontend.web.server` | Web chat |
| `uv run python -m src.frontend.events "question"` | Streaming events |
| `uv run python -m src.applications.parser "text"` | Parser application |
| `uv run python src/agents/laura_deep/eval/run.py` | Agent evaluation (`--list` is free) |

The tracing dashboard (`uv run python -m src.frontend.tracing`) only reads local data. Its `--check` option validates the JS/CSS and `--smoke` tests the UI without a browser.

## Layer rules

`tests/architecture/test_layers.py` enforces the direction of dependencies inside `src/`:

```
storage  <-  harness  <-  agents, applications  <-  frontend
```

An arrow points from the importing layer to the one it may depend on.

- `harness` must not name a specific agent, subagent or tool.
- `agents` and `applications` don't import each other.
- `frontend` reaches them only through `agents/catalog.py` and `applications/catalog.py`.
- The frontends (`cli`, `web`, `tracing`, `events`) don't import one another.

Don't add imports that widen the list of existing violations.

Things that are easy to miss:

- `laura` and `laura-deep` each have their own `prompts/rules/` and `prompts/skills/`. A shared prompt change usually has to be made in both.
- A new model needs a price in `src/harness/model/pricing.py`, or its cost is recorded as null.
- An application is registered in `src/applications/catalog.py`, in `RUNNERS` in `src/frontend/web/server/applications.py` and in `src/frontend/web/chat/apps/registry.js`.
- The web UIs are plain JavaScript: no build step, framework or CDN.

## Language conventions

| What | Language |
| --- | --- |
| Comments and docstrings | Portuguese |
| Identifiers | English |
| User-facing texts: CLI, web chat, launcher, errors, logs | English |
| Agent prompts (`prompts/**/*.md`) | Portuguese |

Entry points insert the repository root into `sys.path` before importing; keep that.

## Pull requests

The default branch on GitHub is `production`.

1. Create your branch from an up-to-date `production`:
   ```bash
   git checkout production
   git pull
   git checkout -b your-branch-name
   ```
2. Make your change and add or update tests.
3. Run `uv run python -m pytest`.
4. Push your branch and open a pull request against `production`.

What the history shows, as habits rather than enforced rules:

- **Branches:** the merged pull requests in the history come from `release/langchain-deep-agents`.
- **Merging:** pull requests are merged with a merge commit.
- **Commit messages:** most use a `type: description` prefix, usually `feat:`, and less often `fix:`, `refactor:`, `docs:` or `chore:`. Descriptions are written in Italian or English.

## License

The project is under the [Apache License 2.0](../LICENSE). Section 5 says that a contribution you intentionally submit for inclusion is under the terms of that license, unless you explicitly state otherwise or have a separate agreement with the licensor.
