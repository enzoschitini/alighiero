import { el, icon } from "../js/ui/dom.js";
import { tr } from "./i18n.js";
import { categoryOf, formatDate, imageUrl } from "./store.js";

export const postHref = (item) => `#blog/${item.id}`;
export const categoryHref = (id) => `#blog/category/${id}`;

/** Imagem de capa sobre um fundo da cor da categoria (aparece se a imagem não carregar). */
export function cover(name, position, color, className = "") {
  const img = el("img", { src: imageUrl(name), alt: "", loading: "lazy", decoding: "async", draggable: "false" });
  img.style.objectPosition = position || "50% 50%";
  img.addEventListener("error", () => img.remove());
  const box = el("div", { class: `blog-cover ${className}`.trim() }, img);
  box.style.setProperty("--tint", color);
  return box;
}

export function dot(color) {
  const node = el("span", { class: "blog-dot", "aria-hidden": "true" });
  node.style.background = color;
  return node;
}

export function kicker(item) {
  const category = categoryOf(item.category);
  return el("div", { class: "blog-kicker" }, dot(category.color),
    el("span", { text: `${category.name} · ${item.minutes} ${tr("min read")}` }));
}

/** Cartão de um post. `large` ocupa metade da grade (capa grande); o padrão ocupa um terço. */
export function postCard(item, { large = false } = {}) {
  const category = categoryOf(item.category);
  return el("a", { class: large ? "blog-card blog-card-lg" : "blog-card", href: postHref(item) },
    cover(item.image, item.position, category.color),
    el("div", { class: "blog-card-body" },
      kicker(item),
      el("h3", { class: "blog-card-title", text: item.title }),
      el("p", { class: "blog-card-excerpt", text: item.excerpt }),
      el("div", { class: "blog-card-foot" },
        el("span", { text: formatDate(item.date) }),
        el("span", { class: "blog-card-more" }, tr("Read"), icon("arrow", "icon-sm")))));
}

export function emptyState(title, text) {
  return el("div", { class: "blog-empty" }, el("h3", { text: title }), el("p", { text }));
}
