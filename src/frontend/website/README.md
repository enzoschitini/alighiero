# Site do Alighiero

Publicado pelo GitHub Pages a partir da raiz do repositório: https://enzoschitini.github.io/alighiero/

| O que | Onde |
| --- | --- |
| Página principal | `index.html` na raiz (gerada) |
| Página do blog | `blog.html` nesta pasta (gerada) |
| Moldes das páginas | `templates/` (cabeçalho, rodapé e ícones em `templates/partials/`) |
| Estilos e scripts | `css/` e `js/` |
| Imagens | `assets/img/` |
| Artigos do blog (en, pt, it) | pasta `blog/` na raiz, a mesma que a plataforma lê (ver `blog/README.md`) |

## Montar

```bash
uv run python src/frontend/website/build.py
```

- O texto das páginas se edita em `templates/`, nunca no HTML gerado. Depois, rode o comando acima.
- `css/` e `js/` (fora de `generated/`) são editados direto, sem montar de novo. A exceção é `css/blog-reset.css`, que entra no `generated/app.css`.
- `generated/` é uma cópia do blog do chat (`src/frontend/web/chat/`). Mudou o código do blog lá, rode o comando. Artigo novo não precisa: as páginas buscam `blog/` ao abrir.
- Para ver o site localmente, sirva a raiz do repo (`python -m http.server`): aberto como arquivo, o navegador não deixa buscar os artigos.
- As telas da abertura são simuladas em `js/sim.js` e `css/sim.css` (uma cena por aba, sem interação). Mudou a interface do app, ajuste a cena.
- Tradução (italiano e português): cada texto em inglês novo precisa de uma entrada em `js/i18n.js`.

## Página nova (por exemplo, de uma aplicação)

1. Crie o molde em `templates/`, partindo de `blog.html`.
2. Registre em `PAGES`, no `build.py`, o molde e o destino (por exemplo `WEB / "apps" / "parser.html"`).
3. Coloque o link no cabeçalho ou no rodapé e monte.

Os caminhos precisam ser sempre relativos (`{{root}}`, `{{web}}`, `{{home}}`, `{{blog}}` nos moldes), porque o site fica em `/alighiero/`, não na raiz do domínio. O GitHub Pages diferencia maiúsculas de minúsculas nos nomes de arquivo.

O arquivo `.nojekyll`, na raiz do repositório, precisa continuar lá.
