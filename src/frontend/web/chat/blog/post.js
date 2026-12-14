import { el, icon } from "../js/ui/dom.js";
import { categoryHref, cover, dot, postCard, postHref } from "./cards.js";
import { tr } from "./i18n.js";
import { categoryOf, formatDate, neighbours, related } from "./store.js";

const AUTHOR = "Alighiero";

/** Página de leitura de um post: capa, título, texto em Markdown, autor, vizinhos e posts relacionados. */
export class PostPage {
  constructor({ markdown, onNotice }) {
    Object.assign(this, { markdown, onNotice });
  }

  /** Devolve a página e a função que desfaz o que ela ligou fora dela (o rolar da tela). */
  render(item, text, topbar, scroller) {
    const category = categoryOf(item.category);
    const bar = el("div", { class: "blog-progress-bar" });
    const body = el("div", { class: "answer blog-prose" });
    body.append(this.markdown.render(text));
    const { newer, older } = neighbours(item);
    const page = el("article", { class: "blog-page blog-post" },
      el("div", { class: "blog-progress", "aria-hidden": "true" }, bar),
      topbar,
      cover(item.image, item.position, category.color, "blog-post-cover"),
      el("header", { class: "blog-post-head" },
        el("a", { class: "blog-post-cat", href: categoryHref(category.id) }, dot(category.color), el("span", { text: category.name })),
        el("h1", { text: item.title }),
        el("p", { class: "blog-post-lead", text: item.excerpt }),
        this.byline(item)),
      body,
      el("footer", { class: "blog-post-foot" },
        el("div", { class: "blog-tags" }, ...item.tags.map((tag) => el("span", { class: "blog-tag", text: `#${tag}` }))),
        this.authorCard(),
        (newer || older) ? this.neighbourLinks(newer, older) : null,
        this.relatedPosts(item)));
    const update = () => {
      const room = scroller.scrollHeight - scroller.clientHeight;
      bar.style.transform = `scaleX(${room > 0 ? Math.min(1, scroller.scrollTop / room) : 0})`;
    };
    scroller.addEventListener("scroll", update, { passive: true });
    update();
    return { page, dispose: () => scroller.removeEventListener("scroll", update) };
  }

  byline(item) {
    return el("div", { class: "blog-byline" },
      el("span", { class: "mark blog-avatar", "aria-hidden": "true" }),
      el("div", { class: "blog-byline-text" },
        el("strong", { text: AUTHOR }),
        el("span", { text: `${formatDate(item.date)} · ${item.minutes} ${tr("min read")}` })),
      el("div", { class: "blog-byline-actions" },
        el("button", { type: "button", class: "btn blog-copy", onclick: () => this.copyLink(item) },
          icon("copy", "icon-sm"), el("span", { text: tr("Copy link") }))));
  }

  authorCard() {
    return el("aside", { class: "blog-author" },
      el("span", { class: "mark mark-lg", "aria-hidden": "true" }),
      el("div", {}, el("strong", { text: AUTHOR }), el("p", { text: tr("Notes on AI, agents and the machinery behind them") })));
  }

  neighbourLinks(newer, older) {
    const link = (item, label, side) => (item
      ? el("a", { class: `blog-next blog-next-${side}`, href: postHref(item) },
        el("span", { class: "blog-next-label", text: label }), el("span", { class: "blog-next-title", text: item.title }))
      : el("span"));
    return el("nav", { class: "blog-nav", "aria-label": tr("More posts") },
      link(newer, tr("Newer"), "left"), link(older, tr("Older"), "right"));
  }

  relatedPosts(item) {
    const list = related(item);
    if (!list.length) return null;
    return el("section", { class: "blog-block blog-related" },
      el("h2", { class: "blog-block-title", text: tr("Keep reading") }),
      el("div", { class: "blog-grid" }, ...list.map((other) => postCard(other))));
  }

  /** O link leva o id do post: abre o mesmo artigo no idioma de quem recebe. */
  async copyLink(item) {
    try {
      await navigator.clipboard.writeText(`${location.origin}${location.pathname}${postHref(item)}`);
      this.onNotice(tr("Link copied."));
    } catch {
      this.onNotice(tr("Could not copy the link."));
    }
  }
}
