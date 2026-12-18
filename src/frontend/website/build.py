"""Monta as páginas do site (GitHub Pages) a partir dos moldes em `templates/`.

Rodar da raiz do repo: `uv run python src/frontend/website/build.py`. Só biblioteca padrão.

Gera: `index.html` (raiz do repo), `blog.html`, `js/generated/blog.js` e `css/generated/app.css`.
Os dois últimos copiam o blog do chat (`src/frontend/web/chat/`), para ser igual ao do app.
"""

import hashlib
import json
import os
import posixpath
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent
ROOT = WEB.parents[2]
CHAT = ROOT / "src" / "frontend" / "web" / "chat"
REPO = "https://github.com/enzoschitini/alighiero"
DEMO = "https://alighiero.onrender.com"

# molde -> página gerada. Uma página nova (por exemplo, a de uma aplicação) entra aqui.
PAGES = {
    "index.html": ROOT / "index.html",
    "blog.html": WEB / "blog.html",
}

# Trechos do app que dependem do servidor dele, trocados pelo equivalente num site estático.
BLOG_PATCHES = {
    "blog/store.js": [
        ('export const imageUrl = (name) => `/image/${encodeURIComponent(name)}`;',
         'export const imageUrl = (name) => COVERS[name] ?? "";'),
        ('export const contentUrl = (path) => `/content/${path}`;',
         'export const contentUrl = (path) => new URL(path, BLOG_BASE).href;'),
    ],
}
IMPORT = re.compile(r'^import\s+(\{[^}]*\}|\w+)\s+from\s+"([^"]+)";[ \t]*$', re.M)
EXPORT_LIST = re.compile(r"export\s*\{([^}]*)\};?")
EXPORT_NAME = re.compile(r"^export\s+(?:async\s+)?(?:function|class|const|let)\s+([\w$]+)", re.M)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{path.relative_to(ROOT).as_posix()} ({path.stat().st_size / 1024:.0f} KB)")


def relative(target: Path, page: Path) -> str:
    """Caminho de `page` até `target`. Sempre relativo: o site mora em /alighiero/, não na raiz."""
    return Path(os.path.relpath(target, page.parent)).as_posix()


def render(template: str, page: Path) -> str:
    """Inclui os pedaços `{{> nome}}` e troca os marcadores `{{chave}}`."""
    text = re.sub(r"\{\{> (\w+)\}\}", lambda m: read(WEB / "templates" / "partials" / f"{m[1]}.html").rstrip(),
                  read(WEB / "templates" / template))
    icons = re.findall(r'<symbol id="i-(?:search|pencil|arrow|chevron|copy|check|x|dots|trash|panel)".*?</symbol>',
                       read(CHAT / "index.html"))
    text = text.replace("<!--@@icons@@-->", "\n  ".join(icons))
    home = ROOT / "index.html"
    values = {
        "repo": REPO,
        "demo": DEMO,
        "root": "" if page.parent == ROOT else relative(ROOT, page) + "/",
        "web": "" if page.parent == WEB else relative(WEB, page) + "/",
        "home": "" if page == home else relative(home, page),
        "blog": relative(PAGES["blog.html"], page),
    }
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], text)
    return re.sub(r"(generated/(?:blog\.js|app\.css))(?=\")", lambda m: f"{m[1]}?v={version(m[1])}", text)


def version(asset: str) -> str:
    """Muda quando o arquivo gerado muda: sem isso o navegador segue usando a cópia antiga do cache."""
    folder = "js" if asset.endswith(".js") else "css"
    return hashlib.sha256((WEB / folder / asset).read_bytes()).hexdigest()[:8]


def bundle(entry: str) -> str:
    """Junta um módulo ES do chat e tudo o que ele importa num objeto `M`, cada módulo no seu escopo."""
    done: dict[str, str] = {}

    def add(name: str) -> None:
        if name in done:
            return
        code = read(CHAT / name)
        for old, new in BLOG_PATCHES.get(name, []):
            assert old in code, f"o trecho trocado mudou em {name}"
            code = code.replace(old, new)

        def imported(match: re.Match) -> str:
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), match.group(2)))
            add(path)
            what = match.group(1)
            if what.startswith("{"):
                return f'const {what.replace(" as ", ": ")} = M["{path}"];'
            return f'const {what} = M["{path}"].default;'

        code = IMPORT.sub(imported, code)
        exports = {item: item for item in EXPORT_NAME.findall(code)}
        for group in EXPORT_LIST.findall(code):
            for item in filter(None, (part.strip() for part in group.split(","))):
                local, _, public = item.partition(" as ")
                exports[public or local] = local
        code = EXPORT_LIST.sub("", code)
        code = re.sub(r"^export\s+", "", code, flags=re.M)
        code = re.sub(r"//# sourceMappingURL=.*", "", code)
        returned = ", ".join(f'"{public}": {local}' for public, local in exports.items())
        done[name] = f'M["{name}"] = (() => {{\n{code}\nreturn {{{returned}}};\n}})();'

    add(entry)
    return "const M = {};\n" + "\n".join(done.values())


def blog_script() -> str:
    """O blog do app num script comum, lendo os artigos de `blog/` e com as capas apontando para os arquivos do site."""
    names = sorted(path.name for path in (ROOT / "image").iterdir()
                   if path.suffix in (".png", ".jpg", ".jpeg") and not path.stem.startswith("profile"))
    covers = {}
    for name in names:
        light = WEB / "assets" / "img" / "covers" / f"{Path(name).stem}.webp"
        # sem a versão leve em assets/, usa a original de image/
        covers[name] = f"../../assets/img/covers/{light.name}" if light.exists() else f"../../../../../image/{name}"
    return "\n".join([
        "/* Gerado por build.py a partir de src/frontend/web/chat/blog/. Não editar. */",
        "const BLOG_BASE = new URL(\"../../../../../blog/\", document.currentScript.src);",
        "const COVERS = (() => {",
        "  const here = document.currentScript.src;",
        f"  return Object.fromEntries(Object.entries({json.dumps(covers)}).map(([name, path]) => [name, new URL(path, here).href]));",
        "})();",
        bundle("blog/view.js"),
    ]) + "\n"


def app_css() -> str:
    """O CSS do blog do app, preso a `#blog`, com as variáveis e as regras comuns que ele usa."""
    def lines(name: str, *starts: str) -> str:
        return "\n".join(line for line in read(CHAT / "styles" / name).splitlines() if line.startswith(starts))

    root = re.search(r"^:root \{(.*?)^\}", read(CHAT / "styles" / "tokens.css"), re.S | re.M).group(1)
    buttons = "\n".join(f":where(#blog) {line}" for line in lines("overlays.css", ".btn").splitlines())
    base = lines("base.css", ".icon", ".mark", "@keyframes").replace("../mark.svg", "../../../web/chat/mark.svg")
    return "\n".join([
        "/* Gerado por build.py a partir de src/frontend/web/chat/styles/. Não editar. */",
        f"#blog,.developer{{{root}}}", base, read(CHAT / "styles" / "developer.css"),
        lines("conversation.css", ".answer", ".code-", ".table-wrap"),
        read(WEB / "css" / "blog-reset.css"), buttons, read(CHAT / "blog" / "blog.css"),
    ]) + "\n"


def main() -> None:
    write(WEB / "js" / "generated" / "blog.js", blog_script())
    write(WEB / "css" / "generated" / "app.css", app_css())
    for template, page in PAGES.items():
        write(page, render(template, page))


if __name__ == "__main__":
    main()
