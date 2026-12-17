"""Artigos do blog: completos nos três idiomas e com o índice em dia."""

import sys
from pathlib import Path

from tests.support.paths import REPO_ROOT

ROOT = REPO_ROOT
sys.path.insert(0, str(ROOT / "blog"))

import build_index  # noqa: E402


def test_posts_are_complete():
    assert build_index.build()["posts"]


def test_index_is_up_to_date():
    saved = (ROOT / "blog" / "index.json").read_text(encoding="utf-8")
    assert saved == build_index.render(build_index.build()), "rode `uv run python blog/build_index.py`"


def test_platform_serves_articles_without_hiding_the_blog_code():
    """Os artigos saem em `/content/`; `/blog/` continua sendo o código da tela."""
    from src.frontend.web.server.app import BLOG_DIR, FRONTEND_DIR, Handler

    handler = Handler.__new__(Handler)
    handler.directory = str(FRONTEND_DIR)
    assert Path(handler.translate_path("/content/index.json")) == BLOG_DIR / "index.json"
    assert Path(handler.translate_path("/blog/view.js")) == FRONTEND_DIR / "blog" / "view.js"
    assert Path(handler.translate_path("/content/build_index.py")).name == "__not_found__"
    assert Path(handler.translate_path("/content/../.env")).name == "__not_found__"
