"""Confere os artigos do blog e monta o `index.json`, que o site e a plataforma leem.

Rodar da raiz do repo: `uv run python blog/build_index.py`. Só biblioteca padrão.
"""

import json
import re
import sys
from pathlib import Path

BLOG = Path(__file__).resolve().parent
IMAGES = BLOG.parent / "image"
LANGUAGES = ("en", "pt", "it")
SHARED = ("id", "category", "image", "position", "date", "order", "featured", "tags")
ID = re.compile(r"^[0-9a-f]{8}$")
WORDS_PER_MINUTE = 200


def load_post(folder: Path, categories: set[str]) -> dict:
    """Lê um artigo e devolve a entrada dele no índice. Levanta ValueError com o que está errado."""
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    missing = [key for key in (*SHARED, *LANGUAGES) if key not in meta]
    if missing:
        raise ValueError(f"faltam campos: {', '.join(missing)}")
    if meta["id"] != folder.name or not ID.match(folder.name):
        raise ValueError("o id deve ter 8 hexadecimais e ser igual ao nome da pasta")
    if meta["category"] not in categories:
        raise ValueError(f"categoria desconhecida: {meta['category']}")
    if not (IMAGES / meta["image"]).is_file():
        raise ValueError(f"imagem inexistente: {meta['image']}")
    entry = {key: meta[key] for key in SHARED}
    for language in LANGUAGES:
        title, excerpt = (str(meta[language].get(key, "")).strip() for key in ("title", "excerpt"))
        body = (folder / f"{language}.md").read_text(encoding="utf-8").strip()
        if not (title and excerpt and body):
            raise ValueError(f"{language}: título, resumo ou texto vazio")
        if body.startswith("# "):
            raise ValueError(f"{language}.md não leva título `#`")
        entry[language] = {"title": title, "excerpt": excerpt, "minutes": max(1, round(len(body.split()) / WORDS_PER_MINUTE))}
    return entry


def build() -> dict:
    """O conteúdo do índice: categorias e artigos, do mais novo ao mais antigo."""
    categories = json.loads((BLOG / "categories.json").read_text(encoding="utf-8"))
    ids = {category["id"] for category in categories}
    posts, problems = [], []
    for folder in sorted(path for path in (BLOG / "posts").iterdir() if path.is_dir()):
        try:
            posts.append(load_post(folder, ids))
        except (OSError, ValueError, AttributeError) as error:
            problems.append(f"{folder.name}: {error}")
    if problems:
        raise ValueError("\n".join(problems))
    posts.sort(key=lambda post: post["order"])
    posts.sort(key=lambda post: post["date"], reverse=True)
    return {"categories": categories, "posts": posts}


def render(index: dict) -> str:
    return json.dumps(index, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    try:
        index = build()
    except (OSError, ValueError) as error:
        sys.exit(f"Blog index not built:\n{error}")
    (BLOG / "index.json").write_text(render(index), encoding="utf-8", newline="\n")
    print(f"blog/index.json: {len(index['posts'])} posts")


if __name__ == "__main__":
    main()
