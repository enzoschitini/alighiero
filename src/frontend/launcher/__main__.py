"""Launcher: mostra o que dá para iniciar (web, tracing, website, CLI) e sobe o que for marcado, no mesmo terminal.

Rodar: `uv run alighiero` (menu) ou `uv run alighiero web tracing` (direto, sem menu); `--agent laura-deep`
vale para a web e a CLI. Também `uv run python -m src.frontend.launcher` ou o botão Play.
Teste (sem custo): `uv run alighiero --list` e `uv run python -m pytest tests/unit/frontend/launcher/test_launcher.py`.
"""

import sys
from pathlib import Path

# Permite rodar direto (botão Play / `python arquivo.py`): coloca a raiz do repo no sys.path.
_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

import argparse  # noqa: E402

from rich.console import Console  # noqa: E402

from src.frontend.launcher.menu import choose  # noqa: E402
from src.frontend.launcher.processes import Launcher  # noqa: E402
from src.frontend.launcher.targets import TARGETS, resolve  # noqa: E402
from src.harness.paths import LOCAL_DATABASE_DIR, REPO_ROOT  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """Escolhe os alvos (argumentos ou menu) e os roda até Ctrl+C ou o fim da CLI."""
    parser = argparse.ArgumentParser(prog="alighiero", description="Start the web chat, tracing, website and/or CLI from a single command.")
    parser.add_argument("targets", nargs="*", metavar="NAME", help=f"what to start, skipping the menu: {', '.join(t.key for t in TARGETS)}")
    parser.add_argument("--agent", help="agent for the web chat and CLI (default: each interface's own)")
    parser.add_argument("--list", action="store_true", help="list what can be started and exit")
    args = parser.parse_args(argv)
    console = Console()

    if args.list:
        for t in TARGETS:
            console.print(f"[bold]{t.key:<8}[/] {t.label} [dim]· {t.detail}[/]")
        return 0
    if args.targets:
        try:
            chosen = resolve(args.targets)
        except ValueError as e:
            parser.error(str(e))
    elif not sys.stdin.isatty():
        parser.error("not an interactive terminal: pass the names (e.g. alighiero web tracing)")
    else:
        chosen = choose(list(TARGETS), args.agent)
        if not chosen:
            return 0

    launcher = Launcher(chosen, agent=args.agent, cwd=REPO_ROOT, log_dir=LOCAL_DATABASE_DIR / "launcher", console=console)
    return launcher.run()


# python -m src.frontend.launcher  ·  uv run alighiero
if __name__ == "__main__":
    sys.exit(main())
