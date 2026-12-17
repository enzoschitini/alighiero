"""A regra de dependência entre as camadas: cada uma só importa o que `ALLOWED` lista, e `frontend` só vê os catálogos."""
import ast
import re

from tests.support.paths import REPO_ROOT

PACKAGE = REPO_ROOT / "src"
LAYERS = ("storage", "logging", "extract", "vector_store", "embedding", "harness", "agents", "applications", "frontend")
# O que cada camada pode importar além de si mesma (`frontend` tem regras próprias, em `forbidden`).
ALLOWED = {
    "storage": (),
    "logging": (),
    "extract": ("storage", "logging"),
    "vector_store": ("storage", "logging"),
    "embedding": ("storage", "logging", "extract", "vector_store"),
    "harness": ("storage", "logging"),
    "agents": ("storage", "logging", "harness", "vector_store", "embedding"),
    "applications": ("storage", "logging", "harness"),
}
AGENT_WORDS = ("Laura", "pesquisador", "redator", "internet_search", "similarity_search")

# Dívida conhecida, listada item a item. O teste falha se aparecer algo novo (a dívida cresceu) e também se um
# item sumir (a dívida diminuiu: tire-o daqui). Sem número de linha, para a lista não quebrar a cada edição.
KNOWN_LOOSE_PACKAGES: frozenset[str] = frozenset()
KNOWN_VIOLATIONS: frozenset[str] = frozenset()


def imported_names(source: str, module: str) -> list[tuple[int, str]]:
    """(linha, nome completo) de tudo o que `source`, o módulo `module`, importa."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parent = module.split(".")[:-node.level]
                base = ".".join([*parent, base] if base else parent)
            found += [(node.lineno, f"{base}.{alias.name}") for alias in node.names]
    return found


def forbidden(module: str, name: str) -> bool:
    """O módulo `module` (ex.: src.harness.spec) pode importar `name`?"""
    parts = name.split(".")
    if parts[0] != "src" or len(parts) < 2:
        return False
    own, target = module.split(".")[1], parts[1]
    if target not in LAYERS:
        return True
    if own != "frontend":
        return target != own and target not in ALLOWED[own]
    if target in ("agents", "applications"):
        return parts[:3] != ["src", target, "catalog"]
    return target == "frontend" and parts[2:3] != module.split(".")[2:3]


def violations(source: str, module: str) -> list[str]:
    return [f"{module}:{line} importa {name}" for line, name in imported_names(source, module) if forbidden(module, name)]


def sources(layer: str):
    for path in sorted((PACKAGE / layer).rglob("*.py")):
        module = ".".join(path.relative_to(PACKAGE.parent).with_suffix("").parts)
        yield path, module, path.read_text(encoding="utf-8")


def test_the_check_catches_each_kind_of_violation():
    cases = [
        ("src.harness.x", "from src.agents.catalog import load_agent"),
        ("src.harness.x", "from src import frontend"),
        ("src.agents.x", "def f():\n    import src.frontend.cli"),
        ("src.frontend.cli.x", "from src.agents.laura import texts"),
        ("src.frontend.web.x", "from src.frontend.cli.renderer import format_metrics"),
        ("src.harness.x", "from src.bootstrap import MODEL"),
        ("src.applications.x", "from src.agents.laura import texts"),
        ("src.agents.x", "from src.applications.parser import parser"),
        ("src.frontend.web.x", "from src.applications.parser import parser"),
        ("src.storage.x", "from src.harness.paths import REPO_ROOT"),
        ("src.vector_store.x", "from src.embedding.config import NAMESPACE"),
        ("src.harness.x", "from src.embedding.pipeline import EmbeddingPipeline"),
        ("src.frontend.web.x", "from src.applications.base import ApplicationError"),
    ]
    for module, source in cases:
        assert violations(source, module), f"{module} deveria ser barrado: {source}"


def test_the_check_accepts_the_allowed_directions():
    cases = [
        ("src.agents.x", "from src.harness.spec import AgentSpec"),
        ("src.frontend.cli.x", "from src.agents.catalog import load_agent"),
        ("src.frontend.cli.x", "from src.frontend.cli.theme import MUTED"),
        ("src.harness.x", "import json"),
        ("src.applications.parser.x", "from src.harness.model.llm_gateway import LLMGateway"),
        ("src.frontend.web.x", "from src.applications.catalog import APPLICATIONS"),
        ("src.harness.x", "from src.storage.factory import Storage"),
        ("src.frontend.web.x", "from src.storage.base import StorageError"),
        ("src.agents.x", "from src.embedding.pipeline import EmbeddingPipeline"),
        ("src.embedding.x", "from src.vector_store.pinecone.vector_store import VectorStore"),
        ("src.frontend.web.x", "from src.embedding.errors import EmbeddingError"),
    ]
    for module, source in cases:
        assert not violations(source, module), f"{module} deveria poder: {source}"


def test_no_layer_imports_what_it_may_not():
    found = [item for layer in LAYERS for _, module, source in sources(layer) for item in violations(source, module)]
    without_line = {item: re.sub(r":\d+ importa ", " importa ", item) for item in found}

    assert [item for item, key in without_line.items() if key not in KNOWN_VIOLATIONS] == [], "novas importações proibidas"
    assert sorted(KNOWN_VIOLATIONS - set(without_line.values())) == [], "resolvidas: tire-as de KNOWN_VIOLATIONS"


def test_the_harness_knows_nothing_about_a_particular_agent():
    found = [f"{path.relative_to(PACKAGE)}:{number} cita {word}"
             for path, _, source in sources("harness")
             for number, line in enumerate(source.splitlines(), 1)
             for word in AGENT_WORDS if word in line]

    assert found == []


def test_only_the_layers_hold_code_in_the_package():
    loose = {p.relative_to(PACKAGE).parts[0] for p in PACKAGE.rglob("*.py")
             if p.relative_to(PACKAGE).parts[0] not in (*LAYERS, "docs", "data")}

    assert sorted(loose - KNOWN_LOOSE_PACKAGES) == [], "código novo fora das camadas"
    assert sorted(KNOWN_LOOSE_PACKAGES - loose) == [], "pacote já levado para uma camada: tire-o de KNOWN_LOOSE_PACKAGES"
