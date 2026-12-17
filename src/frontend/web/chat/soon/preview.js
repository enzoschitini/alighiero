import { el } from "../js/ui/dom.js";

/** Cenas pequenas e animadas (só CSS) que fazem o papel do "trailer" de cada novidade. */
const bars = (count) => Array.from({ length: count }, (_, index) => {
  const bar = el("i", { class: "soon-bar" });
  bar.style.setProperty("--i", String(index));
  return bar;
});

const SCENES = {
  voice: () => el("div", { class: "soon-scene soon-voice" }, ...bars(15)),
  images: () => el("div", { class: "soon-scene soon-images" },
    ...[0, 1, 2, 3].map((index) => {
      const tile = el("span", { class: "soon-tile" });
      tile.style.setProperty("--i", String(index));
      return tile;
    })),
  content: () => el("div", { class: "soon-scene soon-content" },
    el("div", { class: "soon-chips" }, ...["IG", "in", "X"].map((label) => el("span", { class: "soon-chip", text: label }))),
    ...[88, 100, 64].map((width, index) => {
      const line = el("i", { class: "soon-text" });
      line.style.setProperty("--w", `${width}%`);
      line.style.setProperty("--i", String(index));
      return line;
    })),
};

export function previewScene(kind) {
  return (SCENES[kind] ?? SCENES.voice)();
}
