"""Raiz do repositório para os testes, independente da profundidade da pasta onde o teste está."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
