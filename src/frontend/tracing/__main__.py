"""python -m src.frontend.tracing [--port 8100] [--data-dir PASTA] [--no-browser] | --build saida.html | --check | --smoke [--route R ...]"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from src.harness.tracing.options import DEFAULT_DIR  # noqa: E402
from src.frontend.tracing.build import build_html, check_syntax  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m src.frontend.tracing", description="Tracing dashboard (single HTML page + local API).")
    ap.add_argument("--host", default="localhost", help="only localhost/127.0.0.1/::1 are accepted (local data)")
    ap.add_argument("--port", type=int, default=8100)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DIR, help=f"folder with the tracing JSONs (default: {DEFAULT_DIR})")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    ap.add_argument("--build", type=Path, metavar="OUT.html", help="only write the single HTML page and exit")
    ap.add_argument("--check", action="store_true", help="check the JS/CSS syntax and exit")
    ap.add_argument("--smoke", action="store_true", help="run the front end without a browser (QuickJS + fake DOM) on every route and exit (1 if anything fails)")
    ap.add_argument("--route", action="append", metavar="ROUTE", help="with --smoke: only this route (repeatable), e.g. '#/runs/{run}?tab=events' ({run} {session} {config} become real ids)")
    ap.add_argument("--smoke-verbose", action="store_true", help="with --smoke: show every warning and the full stacks")
    args = ap.parse_args(argv)

    if args.check:
        errors = check_syntax()
        for e in errors:
            print("ERROR", e)
        print("ok: JS/CSS have no syntax errors" if not errors else f"{len(errors)} error(s)")
        return 1 if errors else 0
    if args.smoke:
        from src.frontend.tracing.smoke.runner import run as smoke_run   # import tardio: só --smoke precisa do QuickJS/shim
        report = smoke_run(args.data_dir, routes=args.route, verbose=args.smoke_verbose)
        return 0 if report.ok else 1
    if args.build:
        args.build.write_text(build_html(), encoding="utf-8")
        print(f"HTML written to {args.build} ({args.build.stat().st_size / 1024:.0f} KB)")
        return 0

    from src.frontend.tracing.server import make_server   # import tardio: --check/--build não precisam do servidor
    server = make_server(args.data_dir, args.host, args.port)
    url = f"http://{args.host}:{server.server_address[1]}/"
    print(f"Tracing at {url}   (data: {args.data_dir})   Ctrl+C to quit")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
