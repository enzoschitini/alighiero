/* ───────── Rolagem: cada peça monta conforme a posição na tela e desmonta ao voltar ─────────
   --p vai de 0 (fora) a 1 (montada) e --d diz o lado: 1 pela base da tela, -1 pelo topo.
   Não há disparo único: o valor é sempre calculado a partir da rolagem atual. */
const PIECES = [
  // seletor, efeito, atraso entre irmãos (px de rolagem), atraso inicial
  [".hero .badge, .hero h1, .hero .sub, .hero .actions", "up"],
  [".node:first-child", "left"], [".node:last-child", "right", 0, 60], [".bubble", "pop", 0, 140],
  [".dots", "line", 0, 90], [".statement", "up"],

  [".trasumanar .center > *", "up", 50], [".dante", "up"],
  [".c-team, .c-switch", "left"], [".c-models, .c-local, .c-knowledge", "right"], [".c-flow, .c-term", "up"],
  [".c-team .msg, .c-team .event", "left", 55, 60], [".c-local li", "up", 35, 40], [".flow > *", "pop", 40],
  [".files span", "pop", 60], [".said", "right", 0, 60], [".answer", "left", 0, 130], [".c-term pre", "up", 0, 60],

  [".price > p", "up"], [".chrome", "zoom"], [".price li", "up", 60], [".price .actions", "up"],
    [".eco-side h2, .eco-side > p", "left", 50], [".slab", "flip"],
  [".run .center > *", "up", 50],
  [".demo-grid > div:first-child > *", "left", 50], [".demo-notes > div", "right", 60],
  [".faq-grid > div:first-child > *", "left", 50], [".faq details", "right", 30],
  [".notes-head", "up"], [".post-card", "up", 70],
  [".maker-photo", "pop"], [".maker-card > div > *", "right", 40],
  [".cta h2", "zoom"], [".cta .btn", "pop", 0, 80],
  [".foot-grid > div", "up", 50], [".foot-bottom", "up"],
];

const still = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (value) => Math.min(1, Math.max(0, value));
let pieces = [], frame = 0;

/* Posição no documento pelo layout: ignora o próprio deslocamento da animação. */
function pageTop(node) {
  let top = 0;
  for (; node; node = node.offsetParent) top += node.offsetTop;
  return top;
}

function measure() {
  const vh = window.innerHeight;
  const y = window.scrollY;
  const max = document.documentElement.scrollHeight - vh;
  const range = Math.min(280, vh * 0.32);
  return pieces.map((piece) => {
    if (!piece.node.offsetParent) return null;
    const top = pageTop(piece.node);
    // o fim da página limita o ponto de chegada, senão o rodapé nunca terminaria de montar
    const end = Math.min(top - vh + range + piece.delay, max);
    const enter = clamp((y - end + range) / range);
    const leave = clamp((top + piece.node.offsetHeight - y - 64) / Math.min(190, piece.node.offsetHeight + 40));
    const value = Math.min(enter, leave);
    return { p: value * value * (3 - 2 * value), d: leave < enter ? -1 : 1 };
  });
}

function paint(smooth) {
  frame = 0;
  const hero = clamp(window.scrollY / (window.innerHeight * 0.5));
  document.documentElement.style.setProperty("--w", hero.toFixed(3));
  let moving = false;
  measure().forEach((target, index) => {
    if (!target) return;
    const piece = pieces[index];
    const gap = target.p - piece.p;
    piece.p = smooth && Math.abs(gap) > 0.004 ? piece.p + gap * 0.22 : target.p;
    moving ||= piece.p !== target.p;
    piece.node.style.setProperty("--p", piece.p.toFixed(3));
    piece.node.style.setProperty("--d", target.d);
  });
  if (moving) kick();
}
function kick() {
  frame ||= requestAnimationFrame(() => paint(true));
}

/* Recolhe as peças; chamado de novo quando a página recria um trecho (troca de idioma). */
function scanPieces() {
  if (still.matches) return;
  pieces = PIECES.flatMap(([selector, effect, step = 0, delay = 0]) => {
    const seen = new Map();
    return [...document.querySelectorAll(selector)].map((node) => {
      const order = seen.get(node.parentElement) ?? 0;
      seen.set(node.parentElement, order + 1);
      node.dataset.fx = effect;
      return { node, delay: delay + order * step, p: 0 };
    });
  });
  document.documentElement.classList.add("fx");
  paint(false);
}

window.addEventListener("scroll", kick, { passive: true });
window.addEventListener("resize", kick);
new ResizeObserver(kick).observe(document.body);
still.addEventListener("change", () => {
  if (!still.matches) return scanPieces();
  document.documentElement.classList.remove("fx");
  pieces = [];
});
