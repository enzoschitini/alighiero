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
    const toc = this.contents(body, scroller);
    const page = el("article", { class: "blog-page blog-post" },
      el("div", { class: "blog-progress", "aria-hidden": "true" }, bar),
      topbar,
      cover(item.image, item.position, category.color, "blog-post-cover"),
      el("div", { class: toc ? "blog-read has-toc" : "blog-read" },
        el("div", { class: "blog-read-main" },
          el("header", { class: "blog-post-head" },
            el("a", { class: "blog-post-cat", href: categoryHref(category.id) }, dot(category.color), el("span", { text: category.name })),
            el("h1", { text: item.title }),
            el("p", { class: "blog-post-lead", text: item.excerpt }),
            this.byline(item)),
          body,
          el("footer", { class: "blog-post-foot" },
            el("div", { class: "blog-tags" }, ...item.tags.map((tag) => el("span", { class: "blog-tag", text: `#${tag}` }))),
            this.authorCard(),
            (newer || older) ? this.neighbourLinks(newer, older) : null)),
        toc?.node),
      this.relatedPosts(item));
    const update = () => {
      const room = scroller.scrollHeight - scroller.clientHeight;
      bar.style.transform = `scaleX(${room > 0 ? Math.min(1, scroller.scrollTop / room) : 0})`;
      toc?.mark();
    };
    scroller.addEventListener("scroll", update, { passive: true });
    requestAnimationFrame(update);   // só depois de a página entrar no documento há posições para medir
    return { page, dispose: () => scroller.removeEventListener("scroll", update) };
  }

  /**
   * Índice lateral com os títulos do texto. `mark` destaca o trecho que está sendo lido.
   * São botões, e não links com âncora, porque o `#` da URL é a rota do blog.
   */
  contents(body, scroller) {
    const headings = [...body.querySelectorAll("h2, h3")];
    if (headings.length < 2) return null;
    const offset = (heading) => heading.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
    const go = (heading) => {
      const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
      scroller.scrollTo({ top: scroller.scrollTop + offset(heading) - 24, behavior: still ? "auto" : "smooth" });
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    };
    const links = headings.map((heading) => el("button", {
      type: "button", class: `blog-toc-link blog-toc-${heading.tagName.toLowerCase()}`, text: heading.textContent,
      onclick: () => go(heading),
    }));
    const node = el("nav", { class: "blog-toc", "aria-label": tr("On this page") },
      el("p", { class: "blog-toc-title", text: tr("On this page") }), ...links);
    const mark = () => {
      const current = headings.findLastIndex((heading) => offset(heading) <= 120);
      links.forEach((link, index) => {
        if (index === current) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    };
    return { node, mark };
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
