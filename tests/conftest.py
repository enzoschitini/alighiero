"""Configuração comum a todos os testes.

Testes marcados `live` chamam APIs pagas. Eles são pulados, a não ser que a expressão `-m` cite `live`
(`-m live`, `-m "live and not slow"`...). Pular aqui, e não com `-m "not live"` no `addopts`, garante que
outro `-m` na linha de comando (ex.: `-m "not slow"`) não ligue os testes pagos sem querer.
"""

from __future__ import annotations

import pytest

from tests.support.paths import REPO_ROOT


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if "live" in (config.option.markexpr or ""):
        return
    skip = pytest.mark.skip(reason="calls a paid API; run with -m live")
    for item in items:
        if item.get_closest_marker("live"):
            item.add_marker(skip)


@pytest.fixture(scope="session")
def repo_root():
    """Raiz do repositório, para testes que leem arquivos do projeto."""
    return REPO_ROOT
