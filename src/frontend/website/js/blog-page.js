/* ───────── Blog: o mesmo código do app (BlogView); aqui só se ligam as rotas e os avisos ───────── */
function notice(text) {
  const toast = el("div", { className: "toast", role: "status", textContent: text });
  document.body.append(toast);
  setTimeout(() => toast.remove(), 2600);
}
const blog = new (M["blog/view.js"].BlogView)({ onMenu: () => {}, onNotice: notice });

/* Rotas: #blog, #blog/category/<id> e #blog/<id do post> (as mesmas do app). */
function route() {
  const match = location.hash.match(/^#blog(?:\/([\w\/-]+))?$/);
  blog.open(match?.[1] ?? "");
}
window.addEventListener("hashchange", route);

// o seletor de idioma troca a página e os artigos
translatePage(() => blog.setLanguage(lang));
route();
