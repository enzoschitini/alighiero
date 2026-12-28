/* Página inicial: mosaico, telas simuladas, comandos, ecossistema e a faixa do blog. */
const BLOG_PAGE = new URL("../blog.html", document.currentScript.src).href;

/* ───────── Ampliação (mosaico) ───────── */
const zoom = $("#zoom");
const zoomImg = $("img", zoom);
let list = [], at = 0;
function show(index) {
  at = (index + list.length) % list.length;
  zoomImg.src = list[at].src;
  zoomImg.alt = list[at].alt;
  // as ilustrações são pequenas: amplia até 1,8x
  zoomImg.style.width = `min(100%, ${Math.round(list[at].w * 1.8)}px)`;
}
function enlarge(items, index) {
  list = items;
  show(index);
  zoom.showModal();
}
$(".zoom-close").onclick = () => zoom.close();
$(".zoom-prev").onclick = () => show(at - 1);
$(".zoom-next").onclick = () => show(at + 1);
zoom.addEventListener("click", (event) => { if (event.target === zoom) zoom.close(); });
zoom.addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") show(at - 1);
  if (event.key === "ArrowRight") show(at + 1);
});

/* ───────── Mosaico: colunas que deslizam; cada coluna é duplicada para o laço não ter emenda ───────── */
const wall = $("#wall");
let columns = 0;
function buildWall() {
  const width = window.innerWidth <= 760 ? 130 : 196;
  const count = Math.ceil(wall.clientWidth / (width + 8)) + 1;
  if (count === columns) return;
  columns = count;
  const perColumn = Math.max(6, Math.floor(MOSAIC.length / count));
  wall.replaceChildren(...Array.from({ length: count }, (_, column) => {
    const picks = Array.from({ length: perColumn }, (_, row) => (column * perColumn + row) % MOSAIC.length);
    const half = (copy) => el("div", { className: "col-half" }, ...picks.map((index) => {
      const tile = el("button", { type: "button", className: "tile", tabIndex: copy ? -1 : 0, onclick: () => enlarge(MOSAIC, index) },
        el("img", { src: MOSAIC[index].src, alt: MOSAIC[index].alt, width: MOSAIC[index].w, height: MOSAIC[index].h }));
      if (copy) tile.setAttribute("aria-hidden", "true");
      return tile;
    }));
    const node = el("div", { className: "col" }, half(false), half(true));
    node.style.setProperty("--t", `${perColumn * 13 + (column % 3) * 17}s`);
    return node;
  }));
}
buildWall();
window.addEventListener("resize", buildWall);
$("#wall-toggle").onclick = (event) => {
  const paused = wall.classList.toggle("paused");
  event.target.setAttribute("aria-pressed", String(paused));
  event.target.textContent = t(paused ? "Play animations" : "Pause animations");
  Sim.setPaused(paused);
};

/* ───────── Telas simuladas: passam sozinhas até alguém escolher uma aba, que então fica em laço ───────── */
const tabs = $("#tabs");
const screen = $("#screen");
let current = 0, touring = true;
Sim.mount(screen);
function selectScreen(index) {
  current = index;
  const item = Sim.scenes[index];
  screen.setAttribute("aria-label", `${t("Simulation")}: ${t(item.tab)}`);
  $("#screen-text").textContent = t(item.text);
  $("#screen-name").textContent = t(item.tab);
  [...tabs.children].forEach((tab, i) => {
    tab.textContent = t(Sim.scenes[i].tab);
    tab.setAttribute("aria-selected", String(i === index));
    tab.tabIndex = i === index ? 0 : -1;
  });
  // no celular as abas rolam de lado: mantém a escolhida à vista sem mexer na rolagem da página
  const chosen = tabs.children[index];
  tabs.scrollLeft = chosen.offsetLeft - (tabs.clientWidth - chosen.offsetWidth) / 2;
  Sim.play(index, () => selectScreen(touring ? (index + 1) % Sim.scenes.length : index));
}
function choose(index) {
  touring = false;
  selectScreen(index);
}
Sim.scenes.forEach((item, index) => tabs.append(el("button", { type: "button", role: "tab", textContent: item.tab, onclick: () => choose(index) })));
tabs.addEventListener("keydown", (event) => {
  const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  if (!step) return;
  choose((current + step + Sim.scenes.length) % Sim.scenes.length);
  tabs.children[current].focus();
});
selectScreen(0);

/* ───────── Copiar comandos ───────── */
document.querySelectorAll(".cmd button").forEach((button) => {
  button.onclick = async () => {
    const code = $("code", button.parentElement);
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = t("Copied");
    } catch {
      getSelection().selectAllChildren(code);
      button.textContent = t("Selected");
    }
    setTimeout(() => { button.textContent = t("Copy"); }, 1600);
  };
});

/* ───────── Ecossistema: a lista à esquerda acompanha o cartão empilhado ───────── */
const slabs = [...document.querySelectorAll(".slab")];
const ecoItems = slabs.map((slab, index) => {
  slab.style.setProperty("--i", index);
  const button = el("button", { type: "button", className: slab.classList[1] },
    el("small", { textContent: `0${index + 1}` }), slab.dataset.name);
  button.onclick = () => {
    // cartões sticky não têm posição própria para rolar: usa o fluxo do contêiner
    const stack = slab.parentElement;
    const before = slabs.slice(0, index).reduce((sum, item) => sum + item.offsetHeight + parseFloat(getComputedStyle(stack).rowGap), 0);
    window.scrollTo({ top: stack.getBoundingClientRect().top + window.scrollY + before - 96 - index * 14 });
  };
  $("#eco-list").append(el("li", {}, button));
  return button;
});
function markSlab() {
  const limit = window.innerHeight * 0.55;
  const active = slabs.reduce((last, slab, index) => (slab.getBoundingClientRect().top < limit ? index : last), 0);
  ecoItems.forEach((item, index) => item.setAttribute("aria-current", String(index === active)));
}
window.addEventListener("scroll", markSlab, { passive: true });
markSlab();


/* ───────── Faixa "From the blog" da página ───────── */
const blogStore = M["blog/store.js"];
const { setLanguage } = M["blog/i18n.js"];
function drawLatest() {
  setLanguage(lang);
  $("#latest").replaceChildren(...blogStore.posts().slice(0, 4).map((post) => el("a", { className: "post-card", href: `${BLOG_PAGE}#blog/${post.id}` },
    el("img", { src: COVERS[post.image], alt: "", loading: "lazy" }),
    el("span", { className: "meta", textContent: `${blogStore.categoryOf(post.category).name}, ${blogStore.formatDate(post.date)}, ${post.minutes} ${t("min read")}` }),
    el("h3", { textContent: post.title }))));
}
blogStore.loadBlog().then(drawLatest).catch(() => { $(".notes").hidden = true; });

/* ───────── Idioma ───────── */
translatePage(() => {
  selectScreen(current);
  $("#wall-toggle").textContent = t(wall.classList.contains("paused") ? "Play animations" : "Pause animations");
  document.querySelectorAll(".cmd button").forEach((button) => { button.textContent = t("Copy"); });
  drawLatest();
  scanPieces();
});
scanPieces();
