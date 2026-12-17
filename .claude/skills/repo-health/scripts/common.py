"""Peças comuns aos scripts do repo-health: caminhos, comandos externos, leitura de arquivos e o formato de um sinal.

Só biblioteca padrão. Nenhuma função aqui levanta exceção por causa de um comando externo: quem chama recebe o
código de saída e decide.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
ASSETS = PLUGIN_ROOT / "assets"
DATA_DIR_NAME = Path(".claude") / "repo-health"

# Quanto cada severidade custa na nota da dimensão, quando o sinal não define o próprio custo.
PENALTY = {"critical": 15.0, "warning": 6.0, "improvement": 2.0}
SEVERITIES = tuple(PENALTY)
EFFORTS = ("S", "M", "L")


class HealthError(Exception):
    """Erro que impede a etapa de continuar. Parâmetros: message."""


@dataclass
class Signal:
    """Um problema medido pelo coletor. Vira um achado no relatório.

    Parâmetros:
        key: identificador estável entre execuções (ex.: "layer:src.x importa src.y"). É por ele que se sabe se o
            achado é novo, persistente ou aceito na baseline.
        dimension: id da dimensão que ele afeta (config.json).
        severity: critical, warning ou improvement.
        title, location, detail, evidence, recommendation: texto padrão, em português. A análise pode reescrever.
        effort: S (até 1 hora), M (até 1 dia) ou L (mais).
        penalty: pontos que tira da dimensão; None usa PENALTY[severity].
        fingerprint: muda quando o conteúdo do problema muda; uma aceitação na baseline com outro fingerprint
            deixa de valer (ex.: a diferença entre dois prompts mudou).
        source: de onde veio (nome do check ou da ferramenta).
    """

    key: str
    dimension: str
    severity: str
    title: str
    location: str = ""
    detail: str = ""
    evidence: str = ""
    recommendation: str = ""
    effort: str = "S"
    penalty: float | None = None
    fingerprint: str = ""
    source: str = ""

    def cost(self) -> float:
        """Pontos que este sinal tira da dimensão."""
        return PENALTY[self.severity] if self.penalty is None else self.penalty

    def to_dict(self) -> dict:
        data = asdict(self)
        data["penalty"] = round(self.cost(), 2)
        return data


@dataclass
class Check:
    """Uma regra do repositório e o resultado dela.

    Parâmetros:
        id, name: identificador e nome legível.
        status: pass, warn, fail ou skip (não rodou; detail diz por quê).
        detail: uma frase com o resultado.
        source: arquivo ou ferramenta onde a regra mora.
        signals: os problemas que o check encontrou.
        facts: números e listas que a análise pode usar.
    """

    id: str
    name: str
    status: str = "pass"
    detail: str = ""
    source: str = ""
    signals: list[Signal] = field(default_factory=list)
    facts: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "status": self.status, "detail": self.detail, "source": self.source,
                "facts": self.facts, "signals": [s.key for s in self.signals]}


def run(cmd: list[str], cwd: Path, timeout: float = 120, env: dict | None = None) -> tuple[int, str, str, float]:
    """Roda um comando e devolve (código, stdout, stderr, segundos). 127 = não encontrado, 124 = tempo esgotado."""
    start = time.monotonic()
    full_env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})}
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout, env=full_env,
                              encoding="utf-8", errors="replace")
        return done.returncode, done.stdout, done.stderr, time.monotonic() - start
    except FileNotFoundError:
        return 127, "", f"comando não encontrado: {cmd[0]}", time.monotonic() - start
    except subprocess.TimeoutExpired:
        return 124, "", f"tempo esgotado ({timeout:.0f} s): {' '.join(cmd)}", time.monotonic() - start


def read_text(path: Path) -> str:
    """Conteúdo de um arquivo de texto; vazio se não der para ler."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def load_json(path: Path, default=None):
    """JSON de um arquivo, ou `default` se ele não existe."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise HealthError(f"{path} não é um JSON válido: {error}") from error


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_repo_root(start: Path) -> Path:
    """A raiz do repositório git que contém `start`."""
    code, out, _, _ = run(["git", "rev-parse", "--show-toplevel"], start, timeout=20)
    if code != 0:
        raise HealthError(f"{start} não está dentro de um repositório git")
    return Path(out.strip())


def rel(path: Path, root: Path) -> str:
    """Caminho relativo à raiz, sempre com barras normais."""
    return path.resolve().relative_to(root.resolve()).as_posix()
