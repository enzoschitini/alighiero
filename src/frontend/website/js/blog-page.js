/* ───────── Blog: o mesmo código do app (BlogView); aqui só se ligam as rotas e os avisos ───────── */
function notice(text) {
  const toast = el("div", { className: "toast", role: "status", textContent: text });
  document.body.append(toast);
  setTimeout(() => toast.remove(), 2600);
}
const menu = {
  open(anchor, items) {
    const box = el("div", { className: "post-menu" }, ...items.filter((item) => !item.separator).map((item) =>
      el("button", { type: "button", textContent: item.label, onclick: () => { box.remove(); item.onSelect(); } })));
    anchor.parentElement.append(box);
    setTimeout(() => document.addEventListener("click", () => box.remove(), { once: true }));
  },
};
const blog = new (M["blog/view.js"].BlogView)({
  onNavigate: (route) => { location.hash = route ? `blog/${route}` : "blog"; },
  onMenu: () => {},
  onNotice: notice,
  confirm: async ({ title, text }) => window.confirm(`${title}\n\n${text}`),
  menu,
  loadImages: async () => Object.keys(COVERS),
});

/* Rotas: #blog, #blog/category/<id>, #blog/new, #blog/edit/<id> e #blog/<slug> (as mesmas do app). */
function route() {
  const match = location.hash.match(/^#blog(?:\/([\w\/-]+))?$/);
  blog.open(match?.[1] ?? "");
}
window.addEventListener("hashchange", route);

translatePage(() => {});
route();
