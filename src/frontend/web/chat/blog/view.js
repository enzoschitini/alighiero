import { logger } from "../js/core/log.js";
import { byId, el, icon } from "../js/ui/dom.js";
import { Markdown } from "../js/ui/markdown.js";
import { categoryHref, cover, dot, emptyState, postCard, postHref } from "./cards.js";
import { countLabel, setLanguage, tr } from "./i18n.js";
import { PostPage } from "./post.js";
import { categories, categoryOf, count, featured, formatDate, getPost, loadBlog, loadBody, posts } from "./store.js";

const log = logger("blog");

/**
 * Página do Blog: vitrine (destaque, últimos, tópicos), categoria e post. Só leitura: os artigos vêm de `blog/`.
 * Rotas (`route` = o que vem depois de `#blog/`): "", "category/<id>", "<id do post>".
 */
export class BlogView {
  constructor({ onMenu, onNotice }) {
    this.onMenu = onMenu;
    this.main = byId("main");
    this.node = byId("blog");
    this.route = null;
    this.query = "";
    this.turn = 0;
    this.cleanup = null;
    this.page = new PostPage({ markdown: new Markdown(), onNotice });
  }

  get isOpen() {
    return this.route !== null;
  }

  open(route = "") {
    const changed = this.route !== route;
    this.route = route;
    this.main.dataset.panel = "blog";
    this.node.hidden = false;
    if (changed) {
      this.node.replaceChildren(el("div", { class: "blog-page" }, emptyState(tr("Loading…"), "")));
      this.node.scrollTop = 0;
    }
    this.draw();
  }

  close() {
    if (!this.isOpen) return;
    this.turn += 1;
    this.dispose();
    this.route = null;
    this.query = "";
    if (this.main.dataset.panel === "blog") delete this.main.dataset.panel;
    this.node.hidden = true;
    this.node.replaceChildren();
  }

  /** Troca o idioma e redesenha o que estiver aberto (o mesmo post, pelo id). */
  setLanguage(code) {
    setLanguage(code);
    if (this.isOpen) this.draw();
  }

  dispose() {
    this.cleanup?.();
    this.cleanup = null;
  }

  async draw() {
    const turn = ++this.turn;
    const [head, rest] = this.route.split("/");
    try {
      await loadBlog();
      const item = head && head !== "category" ? getPost(head) : null;
      const text = item ? await loadBody(item.id) : "";
      if (turn !== this.turn) return;   // outra rota ou idioma já pediu o desenho
      this.dispose();
      let page;
      if (head === "") page = this.home();
      else if (head === "category") page = this.category(rest);
      else if (item) page = this.post(getPost(head), text);
      else page = this.missing(tr("Post not found"), tr("This post does not exist."));
      this.node.replaceChildren(page);
    } catch (error) {
      log.error("página do blog não desenhada", this.route, error);
      if (turn !== this.turn) return;
      this.dispose();
      this.node.replaceChildren(el("div", { class: "blog-page" },
        emptyState(tr("Could not load the blog"), tr("Check your connection and reload the page."))));
    }
  }

  menuButton() {
    return el("button", {
      type: "button", class: "icon-btn only-narrow", "aria-label": "Show sidebar", title: "Show sidebar",
      onclick: () => this.onMenu(),
    }, icon("panel"));
  }

  topbar(trail) {
    return el("header", { class: "blog-top" }, this.menuButton(), trail);
  }

  /* ───────────── Vitrine ───────────── */

  home() {
    const results = el("div", { class: "blog-results" });
    const search = el("input", {
      type: "search", class: "blog-search-input", placeholder: tr("Search posts"), "aria-label": tr("Search posts"), value: this.query,
      oninput: (event) => { this.query = event.target.value; fill(); },
    });
    const fill = () => {
      const needle = this.query.trim().toLowerCase();
      results.replaceChildren(...(needle ? this.found(needle) : this.sections()));
    };
    fill();
    return el("div", { class: "blog-page" },
      this.topbar(el("div", { class: "blog-title" },
        el("p", { class: "blog-eyebrow", text: "Alighiero · Blog" }),
        el("h1", { text: tr("Notes on AI, agents and the machinery behind them") }))),
      el("div", { class: "blog-toolbar" },
        el("label", { class: "blog-search" }, icon("search", "icon-sm"), search),
        this.topics(null)),
      results);
  }

  /** Faixa de categorias; `current` é o id da categoria aberta (null = Tudo). */
  topics(current) {
    const link = (href, label, total, color, active) => el("a", {
      class: active ? "blog-topic active" : "blog-topic", href, "aria-current": active ? "page" : undefined,
    }, color ? dot(color) : null, el("span", { text: label }), el("span", { class: "blog-topic-count", text: String(total) }));
    return el("nav", { class: "blog-topics", "aria-label": tr("Categories") },
      link("#blog", tr("All"), posts().length, null, current === null),
      ...categories().map((item) => link(categoryHref(item.id), item.name, count(item.id), item.color, current === item.id)));
  }

  found(needle) {
    const hits = posts().filter((item) =>
      `${item.title} ${item.excerpt} ${item.tags.join(" ")} ${categoryOf(item.category).name}`.toLowerCase().includes(needle));
    if (!hits.length) return [emptyState(tr("No posts found"), tr("Try another word, or pick a category."))];
    return [el("div", { class: "blog-grid" }, ...hits.map((item) => postCard(item)))];
  }

  sections() {
    const top = featured();
    const rest = posts().filter((item) => item.id !== top?.id);
    return [
      top ? this.hero(top) : null,
      this.block(tr("Latest"), this.grid(rest.slice(0, 8))),
      this.block(tr("Browse by topic"), el("div", { class: "blog-tiles" }, ...categories().map((item) => this.tile(item)))),
    ].filter(Boolean);
  }

  block(title, content) {
    return el("section", { class: "blog-block" }, el("h2", { class: "blog-block-title", text: title }), content);
  }

  /** Destaque: capa larga com degradê e o texto por cima, como na janela de boas-vindas. */
  hero(item) {
    const category = categoryOf(item.category);
    return el("a", { class: "blog-hero", href: postHref(item) },
      cover(item.image, item.position, category.color, "blog-hero-cover"),
      el("div", { class: "blog-hero-body" },
        el("p", { class: "blog-hero-tag" }, dot(category.color), el("span", { text: `${tr("Featured")} · ${category.name}` })),
        el("h2", { class: "blog-hero-title", text: item.title }),
        el("p", { class: "blog-hero-excerpt", text: item.excerpt }),
        el("p", { class: "blog-hero-meta" }, el("span", { text: `${formatDate(item.date)} · ${item.minutes} ${tr("min read")}` }),
          el("span", { class: "blog-hero-cta" }, tr("Read the post"), icon("arrow", "icon-sm")))));
  }

  /** Grade de 6 colunas: os dois primeiros ocupam metade, os demais um terço. */
  grid(list) {
    return el("div", { class: "blog-grid blog-grid-latest" },
      ...list.map((item, index) => postCard(item, { large: index < 2 })));
  }

  tile(category) {
    const node = el("a", { class: "blog-tile", href: categoryHref(category.id) },
      cover(category.image, category.position, category.color, "blog-tile-cover"),
      el("div", { class: "blog-tile-body" },
        el("h3", { text: category.name }),
        el("p", { text: category.blurb }),
        el("span", { class: "blog-tile-count", text: countLabel(count(category.id)) })));
    node.style.setProperty("--tint", category.color);
    return node;
  }

  /* ───────────── Categoria ───────────── */

  category(id) {
    const category = categories().find((item) => item.id === id);
    if (!category) return this.missing(tr("Category not found"), tr("This category does not exist."));
    const list = posts().filter((item) => item.category === id);
    const banner = el("header", { class: "blog-banner" },
      cover(category.image, category.position, category.color, "blog-banner-cover"),
      el("div", { class: "blog-banner-body" },
        el("p", { class: "blog-eyebrow", text: tr("Topic") }),
        el("h1", { text: category.name }),
        el("p", { class: "blog-banner-blurb", text: category.blurb }),
        el("p", { class: "blog-banner-count", text: countLabel(list.length) })));
    return el("div", { class: "blog-page" },
      this.topbar(this.back()),
      banner,
      el("div", { class: "blog-toolbar" }, this.topics(id)),
      list.length ? this.grid(list) : emptyState(tr("No posts in this topic yet"), tr("New ones show up here.")));
  }

  back() {
    return el("a", { class: "blog-back", href: "#blog" }, icon("chevron", "icon-sm blog-back-icon"), el("span", { text: "Blog" }));
  }

  missing(title, text) {
    return el("div", { class: "blog-page" }, this.topbar(this.back()), emptyState(title, text));
  }

  /* ───────────── Post ───────────── */

  post(item, text) {
    const { page, dispose } = this.page.render(item, text, this.topbar(this.back()), this.node);
    this.cleanup = dispose;
    return page;
  }
}
