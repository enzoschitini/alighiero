"""Serve o site (a página principal e o blog) em localhost.

Rodar: `uv run python -m src.frontend.website [--port 8080] [--no-browser]`.
Só serve o que o site usa (index.html, o blog, `src/frontend/website/`, o ícone e `image/`):
o resto da raiz do repositório (`.env`, código, dados) nunca é entregue.
Teste (sem custo): `uv run python -m pytest tests/integration/http/website/test_website_server.py`.
"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

# Caminhos (relativos à raiz) que o site pode pedir; as pastas valem com tudo o que há dentro.
PUBLIC = ("index.html", "src/frontend/website/", "src/frontend/web/chat/icon.svg", "src/frontend/web/chat/fonts/", "image/",
          "blog/index.json", "blog/posts/")   # o blog lê o índice e os artigos (não o build_index.py nem o resto de blog/)
PRIVATE = ("src/frontend/website/templates/",)   # modelos do build: não são parte do site


def is_public(url_path: str) -> bool:
    """Se o caminho da URL pode ser entregue."""
    path = unquote(urlsplit(url_path).path).lstrip("/") or "index.html"
    if ".." in path.split("/") or "\\" in path:
        return False
    if any(path.startswith(p) for p in PRIVATE):
        return False
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in PUBLIC)


class SiteHandler(SimpleHTTPRequestHandler):
    """Entrega só os arquivos públicos do site, sem listar pastas."""

    def do_GET(self) -> None:
        if not is_public(self.path):
            self.send_error(404, "not found")
            return
        super().do_GET()

    do_HEAD = do_GET

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-cache")   # o build muda os arquivos: sempre revalidar
        super().end_headers()

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write(f"[site] {self.address_string()} {format % args}\n")


def make_server(host: str, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), partial(SiteHandler, directory=str(_RAIZ)))
    server.allow_reuse_address = False   # no Windows, duas instâncias dividiriam a mesma porta
    return server


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m src.frontend.website", description="Serve the website on localhost.")
    ap.add_argument("--host", default="localhost", help="only localhost/127.0.0.1/::1 are accepted")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = ap.parse_args(argv)
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        ap.error("only localhost/127.0.0.1/::1 are accepted")

    server = make_server(args.host, args.port)
    url = f"http://{args.host}:{server.server_address[1]}/"
    print(f"Website at {url}   Ctrl+C to quit", flush=True)
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


# python -m src.frontend.website
if __name__ == "__main__":
    sys.exit(main())
