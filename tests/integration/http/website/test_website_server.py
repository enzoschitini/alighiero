"""O servidor do site só entrega o que o site usa (teste sem custo, sem rede externa)."""

import threading
import urllib.error
import urllib.request

import pytest

from src.frontend.website.__main__ import is_public, make_server


@pytest.mark.parametrize("path", ["/", "/index.html", "/src/frontend/website/blog.html", "/src/frontend/web/chat/fonts/inter-latin.woff2", "/src/frontend/website/css/site.css?v=1", "/image/la_morte_di_socrate.jpeg", "/blog/index.json", "/blog/posts/1b7a84ef/en.md"])
def test_site_files_are_public(path):
    assert is_public(path)


@pytest.mark.parametrize("path", ["/.env", "/pyproject.toml", "/src/harness/paths.py", "/src/frontend/website/templates/index.html", "/src/frontend/website/../../../.env", "/local_database/x.json", "/blog/build_index.py", "/blog/posts/../build_index.py"])
def test_everything_else_is_refused(path):
    assert not is_public(path)


def test_server_answers_the_home_and_refuses_the_env():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        assert b"Alighiero" in urllib.request.urlopen(f"{base}/").read()
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(f"{base}/.env")
        assert err.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
