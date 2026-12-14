"""Chat no terminal.

Rodar (as perguntas chamam o modelo, com custo): `uv run python -m src.frontend.cli [--agent laura]`
ou o botão Play. Teste sem custo: acrescentar `--help`.
"""

import sys
from pathlib import Path

# Permite rodar direto (botão Play / `python arquivo.py`): coloca a raiz do repo no sys.path.
_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

import argparse  # noqa: E402

from rich.console import Console  # noqa: E402

from src.agents.catalog import DEFAULT_AGENT, load_agent  # noqa: E402
from src.frontend.cli import ChatCLI  # noqa: E402
from src.frontend.cli.renderer import Renderer  # noqa: E402
from src.harness.runtime import AgentRuntime  # noqa: E402
from src.logging import LogManager  # noqa: E402


def chat_loop(agent_id: str) -> None:
    """Sobe o agente `agent_id` e abre o chat; em erro mostra a causa e sai com código 1."""
    LogManager().setup()
    view = Renderer(Console(), "startup")
    try:
        spec = load_agent(agent_id)
    except Exception as e:
        view.error(e, f"startup: agent definition {agent_id}")
        sys.exit(1)
    try:
        runtime = AgentRuntime.start(spec)
    except Exception as e:
        view.error(e, f"startup: creating the agent with {spec.model.spec}")
        sys.exit(1)
    ChatCLI(
        runtime.agent, runtime.gateway, agent_factory=runtime.create_agent, memory=runtime.memory,
        toolkit=runtime.toolkit, stream_options=runtime.stream_options, tracer=runtime.tracer,
    ).run()


def main(argv: list[str] | None = None) -> None:
    """Lê `--agent` e abre o chat."""
    parser = argparse.ArgumentParser(prog="python -m src.frontend.cli", description="Chat with an agent in the terminal.")
    parser.add_argument("--agent", default=DEFAULT_AGENT, help=f"agent to use (default: {DEFAULT_AGENT})")
    chat_loop(parser.parse_args(argv).agent)


# python -m src.frontend.cli
if __name__ == "__main__":
    main()
