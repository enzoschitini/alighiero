"""Chaves de tradução do web chat: o que o código pede com `tr()`/`plural()` e o que os dicionários têm.

O texto em inglês é a chave; `chat/js/i18n/<idioma>.js` é um objeto JSON (`export default {...};`) de
inglês para o idioma. Os textos fixos do `index.html` também são chaves (a página os traduz na abertura),
e também os textos que o servidor manda em inglês (`data_keys`: catálogos de aplicações e agentes, base
padrão), que o navegador traduz com `trData` ao recebê-los (`chat/js/core/server_texts.js`).

Uso (sem custo):
    uv run python -m src.frontend.web.i18n                  # resumo: chaves, faltando e sobrando por idioma
    uv run python -m src.frontend.web.i18n --missing pt     # JSON com as chaves sem tradução em português
    uv run python -m src.frontend.web.i18n --merge pt arquivo.json   # junta traduções e regrava o dicionário

`tests/test_web_i18n.py` usa as mesmas funções para garantir que nada fica sem tradução.
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

CHAT = Path(__file__).resolve().parent / "chat"
DICTIONARIES = CHAT / "js" / "i18n"
LANGUAGES = ("pt", "it")
# blog/ tem o próprio dicionário (também é usado pelo site público); vendor/ é de terceiros
SKIP_DIRS = {"vendor", "blog", "i18n"}

_STRING = r'"((?:[^"\\]|\\.)*)"'
TR_CALL = re.compile(r"\btr\(\s*" + _STRING)
PLURAL_CALL = re.compile(r"\bplural\((?:[^\"()]|\([^()]*\))*?" + _STRING + r"\s*,\s*" + _STRING)
PLACEHOLDER = re.compile(r"\{(\w+)\}")
_HEADER = "export default "


def _decode(literal: str) -> str:
    return json.loads(f'"{literal}"')


def js_files() -> list[Path]:
    return sorted(path for path in CHAT.rglob("*.js") if not SKIP_DIRS & set(path.relative_to(CHAT).parts[:-1]))


class _StaticText(HTMLParser):
    """Mesma regra de `translateDocument` (js/core/i18n.js): textos do body e alguns atributos."""

    SKIP = {"script", "style", "svg", "code", "pre", "kbd"}
    VOID = {"meta", "link", "img", "input", "br", "hr", "use", "path", "rect", "circle", "ellipse", "source"}
    ATTRIBUTES = ("aria-label", "title", "placeholder", "alt")

    def __init__(self):
        super().__init__()
        self.keys: set[str] = set()
        self.stack: list[str] = []
        self.in_body = False

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.in_body = True
        if self.in_body:
            for name, value in attrs:
                if name in self.ATTRIBUTES and value and value.strip():
                    self.keys.add(value)
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        text = " ".join(data.split())
        if self.in_body and text and not self.SKIP & set(self.stack):
            self.keys.add(text)


def html_keys() -> set[str]:
    parser = _StaticText()
    parser.feed((CHAT / "index.html").read_text(encoding="utf-8"))
    return parser.keys


def code_keys() -> dict[str, list[str]]:
    """Chave -> arquivos onde aparece."""
    found: dict[str, list[str]] = {}

    def add(key: str, where: str) -> None:
        found.setdefault(key, [])
        if where not in found[key]:
            found[key].append(where)

    for path in js_files():
        source = path.read_text(encoding="utf-8")
        where = path.relative_to(CHAT).as_posix()
        for match in TR_CALL.finditer(source):
            add(_decode(match.group(1)), where)
        for match in PLURAL_CALL.finditer(source):
            add(_decode(match.group(1)), where)
            add(_decode(match.group(2)), where)
    for key in html_keys():
        add(key, "index.html")
    return found


def data_keys() -> dict[str, list[str]]:
    """Textos dos catálogos que a API manda em inglês e `chat/js/core/server_texts.js` traduz. Chave -> origem."""
    from src.agents.catalog import AGENTS, load_agent
    from src.applications.catalog import APPLICATIONS
    from src.embedding.config import DEFAULT_BASES
    from src.frontend.web.server.agents import agent_detail

    found: dict[str, list[str]] = {}

    def add(where: str, *texts: str) -> None:
        for text in texts:
            if text and text.strip() and where not in found.setdefault(text, []):
                found[text].append(where)

    for app_id, app in APPLICATIONS.items():
        add(f"applications:{app_id}", app.summary, app.description)
    for agent_id in AGENTS:
        spec = load_agent(agent_id)
        detail = agent_detail(spec)
        where = f"agents:{agent_id}"
        add(where, spec.description, *(text for pair in spec.suggestions for text in pair))
        add(where, *(text for skill in detail["skills"] for text in (skill["title"], skill["summary"])))
        add(where, *(text for mode in detail["modes"] for text in (mode["label"], mode["hint"])))
    for base in DEFAULT_BASES:
        where = f"knowledge:{base['id']}"
        add(where, base["description"], base["coverage"], *base["about"], *base["tips"], *base["documents"])
        add(where, *(text for topic in base["topics"] for text in (topic["title"], topic["text"])))
        add(where, *(group["title"] for group in base["questions"]))
    return found


def all_keys() -> dict[str, list[str]]:
    """Tudo o que precisa de tradução: o código (`code_keys`) e os textos do servidor (`data_keys`)."""
    found = code_keys()
    for key, where in data_keys().items():
        found.setdefault(key, []).extend(item for item in where if item not in found[key])
    return found


def load(language: str) -> dict[str, str]:
    text = (DICTIONARIES / f"{language}.js").read_text(encoding="utf-8").strip()
    start = text.find(_HEADER)
    if start < 0 or not text.endswith(";"):
        raise ValueError(f"{language}.js must be `{_HEADER}{{...}};`")
    return json.loads(text[start + len(_HEADER):-1])


def save(language: str, texts: dict[str, str]) -> None:
    """Regrava o dicionário em ordem alfabética, uma chave por linha (diff legível)."""
    lines = [f"  {json.dumps(key, ensure_ascii=False)}: {json.dumps(value, ensure_ascii=False)}," for key, value in sorted(texts.items())]
    body = "\n".join(lines).rstrip(",")
    content = f"// Gerado/validado por src/frontend/web/i18n.py: JSON puro, chave = texto em inglês do código.\n{_HEADER}{{\n{body}\n}};\n"
    (DICTIONARIES / f"{language}.js").write_text(content, encoding="utf-8")


def placeholders(text: str) -> set[str]:
    return set(PLACEHOLDER.findall(text))


def main() -> int:
    parser = argparse.ArgumentParser(description="Translation keys of the web chat.")
    parser.add_argument("--missing", metavar="LANG", choices=LANGUAGES, help="print the keys without translation as JSON")
    parser.add_argument("--merge", nargs=2, metavar=("LANG", "FILE"), help="merge a JSON file of translations into LANG")
    args = parser.parse_args()
    keys = all_keys()
    if args.missing:
        current = load(args.missing)
        print(json.dumps({key: keys[key] for key in sorted(keys) if key not in current}, ensure_ascii=False, indent=2))
        return 0
    if args.merge:
        language, file = args.merge
        if language not in LANGUAGES:
            parser.error(f"unknown language: {language}")
        incoming = json.loads(Path(file).read_text(encoding="utf-8"))
        merged = {key: value for key, value in {**load(language), **incoming}.items() if key in keys}
        save(language, merged)
        print(f"{language}: {len(merged)} keys saved ({len(keys) - len(merged)} still missing)")
        return 0
    print(f"{len(keys)} keys in the code")
    for language in LANGUAGES:
        current = load(language)
        print(f"{language}: {sum(key not in current for key in keys)} missing, {sum(key not in keys for key in current)} unused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
