import { language, locale } from "./i18n.js";

/**
 * Leitura dos artigos, que moram na pasta `blog/` da raiz do repo (a mesma para o site e a plataforma).
 * `index.json` traz categorias e artigos; o texto de cada um é buscado só quando ele é aberto.
 */

export const contentUrl = (path) => `/content/${path}`;
export const imageUrl = (name) => `/image/${encodeURIComponent(name)}`;

let index = { categories: [], posts: [] };
let loading = null;
const bodies = new Map();

async function request(path) {
  const response = await fetch(contentUrl(path), { cache: "no-cache" });
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response;
}

export function loadBlog() {
  loading ??= request("index.json").then((response) => response.json()).then((data) => { index = data; })
    .catch((error) => { loading = null; throw error; });
  return loading;
}

export async function loadBody(id) {
  const path = `posts/${id}/${language()}.md`;
  if (!bodies.has(path)) bodies.set(path, await (await request(path)).text());
  return bodies.get(path);
}

const localCategory = (item) => ({ ...item, name: item.name[language()], blurb: item.blurb[language()] });
const localPost = (item) => ({ ...item, ...item[language()] });

export const categories = () => index.categories.map(localCategory);
export const categoryOf = (id) => localCategory(index.categories.find((item) => item.id === id) ?? index.categories[0]);

/** Artigos no idioma atual, na ordem do índice (do mais novo ao mais antigo). */
export const posts = () => index.posts.map(localPost);
export const getPost = (id) => posts().find((item) => item.id === id) ?? null;
export const featured = () => posts().find((item) => item.featured) ?? posts()[0] ?? null;
export const count = (category) => index.posts.filter((item) => item.category === category).length;

export function related(item, size = 3) {
  const others = posts().filter((other) => other.id !== item.id);
  const same = others.filter((other) => other.category === item.category);
  return [...same, ...others.filter((other) => other.category !== item.category)].slice(0, size);
}

export function neighbours(item) {
  const list = posts();
  const at = list.findIndex((other) => other.id === item.id);
  return { newer: at > 0 ? list[at - 1] : null, older: at >= 0 ? list[at + 1] ?? null : null };
}

export function formatDate(iso) {
  const date = new Date(`${iso}T12:00:00`);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleDateString(locale(), { day: "numeric", month: "short", year: "numeric" });
}
