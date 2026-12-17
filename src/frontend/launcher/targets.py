"""O que o launcher sabe iniciar. Item novo: acrescentar um `Target` em `TARGETS`.

Teste (sem custo): `uv run python -m pytest tests/unit/frontend/launcher/test_launcher.py`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    """Uma interface que roda no seu próprio processo (`python -m module`)."""

    key: str                  # nome curto, também aceito na linha de comando
    label: str
    module: str
    detail: str               # o que aparece ao lado do nome no menu
    interactive: bool = False # usa o terminal (teclado): roda em primeiro plano, no máximo um
    takes_agent: bool = False # aceita `--agent`

    def command(self, python: str, agent: str | None = None) -> list[str]:
        """Linha de comando do processo; `agent` só vale para quem aceita `--agent`."""
        args = [python, "-m", self.module]
        if agent and self.takes_agent:
            args += ["--agent", agent]
        return args


TARGETS: tuple[Target, ...] = (
    Target("web", "Web chat", "src.frontend.web.server", "http://localhost:8000", takes_agent=True),
    Target("tracing", "Tracing", "src.frontend.tracing", "http://localhost:8100"),
    Target("website", "Website", "src.frontend.website", "http://localhost:8080"),
    Target("cli", "CLI", "src.frontend.cli", "chat in the terminal", interactive=True, takes_agent=True),
)


def resolve(keys: list[str]) -> list[Target]:
    """Os alvos de `keys`, na ordem de `TARGETS` e sem repetir. `ValueError` para um nome desconhecido."""
    known = {t.key: t for t in TARGETS}
    unknown = [k for k in keys if k not in known]
    if unknown:
        raise ValueError(f"unknown: {', '.join(unknown)} (available: {', '.join(known)})")
    return [t for t in TARGETS if t.key in keys]
