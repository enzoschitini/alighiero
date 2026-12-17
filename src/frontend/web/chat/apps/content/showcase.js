import { el } from "../../js/ui/dom.js";
import { tr } from "../../js/core/i18n.js";
import { LANGUAGES, MODELS, PLATFORMS, STARTERS, TONES } from "./state.js";

/**
 * Vitrine do Content Studio na página da aplicação: `slides` (carrossel) e `sections` (blocos depois de "Details").
 * Tudo é desenhado em SVG com as cores do tema (claro/escuro).
 */

const SVG = "http://www.w3.org/2000/svg";
const W = 680;
const H = 360;

const s = (tag, attrs = {}, ...children) => {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
};
const t = (x, y, text, cls) => s("text", { x, y, class: cls }, text);
const canvas = (...children) => s("svg", { viewBox: `0 0 ${W} ${H}`, class: "kc-art", role: "img", "aria-hidden": "true" }, s("rect", { width: W, height: H, class: "kc-bg" }), ...children);
const card = (x, y, width, height, radius = 14, cls = "kc-card") => s("rect", { x, y, width, height, rx: radius, class: cls });
const lines = (x, y, widths, gap = 13) => widths.map((width, i) => s("rect", { x, y: y + i * gap, width, height: 6, rx: 3, class: "kc-line" }));
const dot = (cx, cy, color, r = 5) => s("circle", { cx, cy, r, fill: color });
const pill = (x, y, width, text, on = false) => s("g", {}, s("rect", { x, y, width, height: 22, rx: 11, class: on ? "kc-pill kc-pill-on" : "kc-pill" }), t(x + width / 2, y + 15, text, "kc-mid kc-s"));
const color = (id) => PLATFORMS.find((platform) => platform.id === id).color;

function flowArt() {
  const drafts = [["instagram", "Instagram", 28], ["linkedin", "LinkedIn", 138], ["x", tr("X thread"), 248]];
  return canvas(
    card(20, 20, 250, 320, 18),
    t(38, 50, tr("Your idea"), "kc-h"),
    ...lines(38, 66, [196, 210, 150], 14),
    t(38, 134, tr("Channels"), "kc-m"),
    pill(38, 142, 78, "Instagram", true), pill(122, 142, 76, "LinkedIn", true), pill(204, 142, 36, "X", true),
    pill(38, 170, 56, "Blog"), pill(100, 170, 56, tr("Email")), pill(162, 170, 78, "Reels"),
    t(38, 220, tr("Sources (optional)"), "kc-m"),
    card(38, 228, 214, 34, 10), s("rect", { x: 48, y: 239, width: 12, height: 12, rx: 3, class: "kc-check" }), t(68, 250, tr("Q3 report · 4 files"), "kc-s"),
    s("rect", { x: 38, y: 288, width: 214, height: 34, rx: 17, class: "kc-go" }), t(145, 310, tr("Write"), "kc-mid kc-white"),
    ...drafts.flatMap(([id, name, y]) => [
      s("path", { d: `M272 180 C300 180 300 ${y + 44} 320 ${y + 44}`, class: "kc-link", fill: "none" }),
      card(322, y, 338, 96, 14),
      dot(340, y + 18, color(id)), t(352, y + 22, name, "kc-h"),
      ...lines(340, y + 38, [290, 270, 180], 14),
    ]));
}

function sourcesArt() {
  return canvas(
    card(20, 20, 270, 320, 18),
    t(38, 50, tr("Knowledge"), "kc-h"),
    ...[tr("Brand guidelines"), tr("Q3 report"), tr("Customer interviews")].flatMap((name, i) => [
      card(38, 66 + i * 58, 234, 48, 12, i === 1 ? "kc-pick" : "kc-card"),
      s("rect", { x: 50, y: 84 + i * 58, width: 14, height: 14, rx: 4, class: i === 1 ? "kc-check kc-on" : "kc-check" }),
      t(74, 80 + i * 58, name, "kc-t"), t(74, 98 + i * 58, i === 2 ? tr("3 of 5 files ready") : tr("4 files ready"), "kc-m"),
    ]),
    t(38, 258, tr("Pasted text"), "kc-m"), card(38, 266, 234, 30, 10), ...lines(48, 277, [150], 10),
    t(38, 326, tr("Grounding: blend with the brief"), "kc-m"),
    card(310, 20, 350, 320, 18),
    dot(330, 46, color("linkedin")), t(342, 50, tr("LinkedIn post"), "kc-h"),
    ...lines(330, 70, [310, 290, 300, 180], 15),
    s("rect", { x: 330, y: 140, width: 310, height: 52, rx: 10, class: "kc-quote" }),
    t(342, 160, tr("From “Q3 report”: the numbers show steady"), "kc-s"), t(342, 176, tr("progress when the basics are done well."), "kc-s"),
    ...lines(330, 212, [250, 160], 15),
    s("rect", { x: 330, y: 262, width: 310, height: 58, rx: 10, class: "kc-card" }),
    t(344, 282, tr("Sources used ({count})", { count: 2 }), "kc-t"), t(344, 300, `${tr("Q3 report")} · ${tr("Brand guidelines")}`, "kc-m"), t(344, 314, tr("Excerpts are simulated in this preview"), "kc-m"));
}

function refineArt() {
  return canvas(
    card(80, 20, 520, 320, 18),
    dot(104, 48, color("instagram")), t(118, 52, tr("Instagram caption"), "kc-h"),
    s("rect", { x: 380, y: 36, width: 78, height: 24, rx: 9, class: "kc-seg" }),
    s("rect", { x: 384, y: 39, width: 22, height: 18, rx: 6, class: "kc-seg-on" }), t(395, 52, "A", "kc-mid kc-s"), t(421, 52, "B", "kc-mid kc-m"), t(447, 52, "C", "kc-mid kc-m"),
    t(480, 52, "‹ v3/3 ›", "kc-m"), t(560, 52, "412 / 2200", "kc-m"),
    s("rect", { x: 100, y: 72, width: 480, height: 128, rx: 12, class: "kc-quote" }),
    t(116, 96, tr("Stop scrolling. Our new coffee subscription changes the game. 🔥"), "kc-s"),
    ...lines(116, 112, [420, 380, 400], 16),
    t(116, 176, "#coffee #subscription #gamechanger", "kc-tag"),
    ...[tr("Shorter"), tr("Longer"), tr("Friendlier"), tr("No emoji"), tr("Add CTA"), tr("New take")].map((label, i) => pill(100 + [0, 66, 128, 208, 288, 360][i], 214, [60, 56, 74, 72, 64, 70][i], label, i === 3)),
    s("rect", { x: 100, y: 254, width: 330, height: 32, rx: 16, class: "kc-ask" }), t(116, 274, tr("Ask for a change: “shorter, no emoji”…"), "kc-m"),
    t(100, 316, `v1 ${tr("First draft")}  →  v2 ${tr("Shorter")}  →  v3 ${tr("No emoji")}`, "kc-m"),
    pill(500, 292, 80, "→ Reels"));
}

function voiceArt() {
  const sliders = [[tr("Creativity"), 0.6], [tr("Variations"), 0.66]];
  return canvas(
    card(20, 20, 300, 320, 18),
    t(38, 50, tr("Tone"), "kc-h"),
    ...TONES.slice(0, 6).flatMap((tone, i) => {
      const x = 38 + (i % 2) * 132;
      const y = 62 + Math.floor(i / 2) * 46;
      return [card(x, y, 124, 38, 10, i === 3 ? "kc-pick" : "kc-card"), t(x + 10, y + 16, tone.name, "kc-t"), t(x + 10, y + 30, tone.hint, "kc-m")];
    }),
    t(38, 224, tr("Language"), "kc-h"),
    ...LANGUAGES.map(([, name], i) => pill(38 + i * 92, 234, 84, name, i === 1)),
    t(38, 292, tr("Length"), "kc-h"),
    ...[tr("Short"), tr("Medium"), tr("Long")].map((label, i) => pill(38 + i * 92, 302, 84, label, i === 1)),
    card(340, 20, 320, 320, 18),
    ...sliders.flatMap(([label, value], i) => {
      const y = 56 + i * 56;
      return [t(360, y, label, "kc-t"), s("rect", { x: 360, y: y + 14, width: 280, height: 4, rx: 2, class: "kc-track" }), s("rect", { x: 360, y: y + 14, width: 280 * value, height: 4, rx: 2, class: "kc-fill" }), s("circle", { cx: 360 + 280 * value, cy: y + 16, r: 7, class: "kc-knob" })];
    }),
    ...MODELS.map((model, i) => [card(360, 178 + i * 52, 280, 44, 12, i === 0 ? "kc-pick" : "kc-card"), t(374, 196 + i * 52, model.name, "kc-t"), t(374, 212 + i * 52, model.hint.split(".")[0], "kc-m")]).flat(),
    t(360, 166, tr("Model"), "kc-h"));
}

export const slides = [
  { title: tr("One idea, every channel"), art: flowArt,
    text: tr("Write the idea once, tick the channels and get a draft for each: an Instagram caption, a LinkedIn post, an X thread, a Reels script, a blog intro, a newsletter or ad copy, each in the shape the channel expects.") },
  { title: tr("Ground it in your own documents"), art: sourcesArt,
    text: tr("Optional, and one click away: pick a knowledge base, paste a text or add a link. The writer draws its facts from them, shows the excerpts it used and can end the post with a “Source:” line.") },
  { title: tr("Refine without starting over"), art: refineArt,
    text: tr("Every channel comes with variations (A, B, C). Shorten, lengthen, change the voice, switch language, or just ask for a change in your own words. Each tweak becomes a new version you can step back to.") },
  { title: tr("Set the voice once"), art: voiceArt,
    text: tr("Tone, language, length, audience, emoji, hashtags and the closing call to action live in a side panel, next to the model, the creativity and the words you never want to see.") },
];

const STEPS = [
  [tr("Write the idea"), tr("A launch, a tip, an event, a story. A sentence is enough, or pick a starting point.")],
  [tr("Pick the channels"), tr("Choose one or many. Each gets its own format, length and hashtags.")],
  [tr("Add sources (optional)"), tr("Attach a knowledge base, a pasted text or a link so the writing stays grounded.")],
  [tr("Refine and take it"), tr("Switch variations, tweak with a click or a sentence, copy a draft or export them all.")],
];

const CONTROLS = [
  [tr("Channels"), tr("{count} formats, from a 280-character post to a newsletter.", { count: PLATFORMS.length })],
  [tr("Tone"), `${TONES.map((tone) => tone.name).join(", ")}.`],
  [tr("Language"), tr("{languages}, and a one-click translation on every draft.", { languages: LANGUAGES.map(([, name]) => name).join(", ") })],
  [tr("Length and audience"), tr("How many supporting points to write, and who they are aimed at.")],
  [tr("Emoji, hashtags and CTA"), tr("Switch each on or off, and write your own call to action.")],
  [tr("Sources"), tr("Knowledge bases, pasted text and links, blended with the brief or followed closely.")],
  [tr("Model and creativity"), tr("{models}: speed, cost and how bold the openings are.", { models: MODELS.map((model) => model.name).join(", ") })],
  [tr("Words to avoid"), tr("Lines that use them are left out of the draft.")],
];

const USES = [
  [tr("Launches and announcements"), tr("The same news, adapted for each channel in one go.")],
  [tr("Content from documents"), tr("Turn a report or a transcript into a week of posts.")],
  [tr("Campaigns"), tr("Email, social and ad copy that sound like one voice.")],
  [tr("Repurposing"), tr("Take a draft that worked and turn it into another channel.")],
];

const FACTS = [
  [tr("Preview"), tr("This first version is a simulation: the drafts are written in your browser from templates. No model is called and nothing costs money; times and costs are estimates. {count} starting points are included to try it out.", { count: STARTERS.length })],
  [tr("Sources in the preview"), tr("Knowledge bases are matched by file name and the excerpts are simulated: your files are never read. Pasted text is the exception, its sentences are used for real.")],
  [tr("Same seed, same draft"), tr("A draft is rebuilt from its seed and settings, so every version you step back to is exactly what you saw.")],
  [tr("Some settings are saved only"), tr("The model, the brand voice and the system prompt are kept for the real writer. In the preview they affect the estimate, not the words.")],
  [tr("Your chat"), tr("The conversation and the settings are saved in this browser, so you can pick up where you left off.")],
  [tr("Shortcuts"), tr("Enter writes, Shift+Enter adds a line, Esc stops, and Enter in a draft’s “Ask for a change” box applies it.")],
];

const grid = (className, items) => el("div", { class: className }, ...items);

export const sections = [
  { title: tr("How it works"), build: () => el("ol", { class: "kc-steps" }, ...STEPS.map(([title, text], index) => el("li", { class: "kc-step" },
    el("span", { class: "kc-step-num", text: String(index + 1) }),
    el("span", {}, el("strong", { text: title }), el("span", { text }))))) },
  { title: tr("Everything you can control"), build: () => grid("kc-controls", CONTROLS.map(([title, text]) => el("div", { class: "kc-control" },
    el("strong", { text: title }), el("span", { text })))) },
  { title: tr("Where it fits"), build: () => grid("kc-uses", USES.map(([title, text]) => el("div", { class: "kc-use" },
    el("strong", { text: title }), el("span", { text })))) },
  { title: tr("Good to know"), build: () => el("dl", { class: "app-card-box" }, ...FACTS.map(([label, text]) =>
    el("div", { class: "app-fact" }, el("dt", { text: label }), el("dd", { text })))) },
];
