import { tr } from "../js/core/i18n.js";
import { byId, el, icon } from "../js/ui/dom.js";
import { HEADLINE, RELEASES } from "./data.js";
import { previewScene } from "./preview.js";

const RATE = 0.8;   // quanto da linha a faísca anda por segundo, no máximo

/**
 * Tela "Coming soon": prévia do que vem nas próximas versões. Só leitura, sem servidor.
 * A rolagem puxa uma faísca pela linha do tempo e cada novidade acende quando ela chega (nos dois sentidos).
 */
export class SoonView {
  constructor({ onMenu }) {
    this.onMenu = onMenu;
    this.main = byId("main");
    this.node = byId("soon");
    this.opened = false;
    this.stop = null;
  }

  get isOpen() {
    return this.opened;
  }

  open() {
    if (this.opened) return;
    this.opened = true;
    this.main.dataset.panel = "soon";
    this.node.hidden = false;
    this.node.scrollTop = 0;
    this.node.replaceChildren(this.page());
    this.stop = this.follow();
  }

  close() {
    if (!this.opened) return;
    this.opened = false;
    this.stop?.();
    this.stop = null;
    if (this.main.dataset.panel === "soon") delete this.main.dataset.panel;
    this.node.hidden = true;
    this.node.replaceChildren();
  }

  page() {
    const menu = el("button", {
      type: "button", class: "icon-btn only-narrow", "aria-label": tr("Show sidebar"), title: tr("Show sidebar"),
      onclick: () => this.onMenu(),
    }, icon("panel"));
    const hero = el("header", { class: "soon-hero" },
      el("p", { class: "soon-eyebrow" }, icon("sparkles", "icon-sm"), el("span", { text: HEADLINE.eyebrow })),
      el("h1", { text: HEADLINE.title }),
      el("p", { class: "soon-lead", text: HEADLINE.text }));
    const line = el("span", { class: "soon-line", "aria-hidden": "true" },
      el("span", { class: "soon-fill" }), el("span", { class: "soon-spark" }));
    const list = el("ol", { class: "soon-list" }, ...RELEASES.map((item, index) => this.release(item, index)));
    this.timeline = el("div", { class: "soon-timeline live" }, line, list);
    return el("div", { class: "soon-page" }, menu, hero, this.timeline,
      el("p", { class: "soon-foot", text: tr("Plans are a preview and may change before release.") }));
  }

  release(item, index) {
    const node = el("span", { class: "soon-node", "aria-hidden": "true" }, icon(item.icon));
    const card = el("article", { class: "soon-card" },
      el("div", { class: "soon-card-text" },
        el("p", { class: "soon-meta" },
          el("span", { class: "soon-when", text: item.when }), el("span", { class: "soon-status", text: item.status })),
        el("h2", { text: item.title }),
        el("p", { class: "soon-desc", text: item.text }),
        el("ul", {}, ...item.points.map((point) => el("li", { text: point })))),
      previewScene(item.preview));
    const row = el("li", { class: "soon-item", "data-tone": item.tone }, node,
      el("span", { class: "soon-num", "aria-hidden": "true", text: String(index + 1).padStart(2, "0") }), card);
    return row;
  }

  /** Liga a rolagem à faísca; devolve a função que desliga tudo. */
  follow() {
    const box = this.timeline;
    const steps = [...box.querySelectorAll(".soon-item")];
    const nodes = [...box.querySelectorAll(".soon-node")];
    const still = matchMedia("(prefers-reduced-motion: reduce)");
    let at = 0, frame = 0, last = 0, alive = true;

    const centre = (item) => {
      const rect = item.getBoundingClientRect();
      return rect.top + rect.height / 2;
    };
    const target = () => {
      const view = this.node.getBoundingClientRect();
      const first = centre(nodes[0]);
      const length = centre(nodes[nodes.length - 1]) - first;
      box.style.setProperty("--len", `${length}px`);
      return length > 0 ? (view.top + view.height * 0.5 - first) / length : 1;
    };
    const paint = () => {
      box.style.setProperty("--t", at.toFixed(4));
      box.classList.toggle("running", at > 0.005 && at < 0.995);
      steps.forEach((step, i) => step.classList.toggle("on", at > 0.01 && at >= i / (steps.length - 1) - 0.005));
    };
    const tick = (now) => {
      frame = 0;
      if (!alive) return;
      const goal = still.matches ? 1 : Math.min(1, Math.max(0, target()));
      const move = RATE * Math.min(0.05, (now - last) / 1000);
      last = now;
      const gap = goal - at;
      if (Math.abs(gap) > 0.001) box.classList.toggle("back", gap < 0);
      at = still.matches || Math.abs(gap) <= move ? goal : at + Math.sign(gap) * move;
      paint();
      if (at !== goal) frame = requestAnimationFrame(tick);
    };
    const kick = () => {
      if (frame || !alive) return;
      last = performance.now();
      frame = requestAnimationFrame(tick);
    };

    this.node.addEventListener("scroll", kick, { passive: true });
    window.addEventListener("resize", kick);
    kick();
    return () => {
      alive = false;
      cancelAnimationFrame(frame);
      this.node.removeEventListener("scroll", kick);
      window.removeEventListener("resize", kick);
    };
  }
}
