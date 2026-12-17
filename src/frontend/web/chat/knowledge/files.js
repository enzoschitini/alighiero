import { locale, plural, tr } from "../js/core/i18n.js";
import { bytes } from "../js/core/format.js";
import { el, icon, iconButton } from "../js/ui/dom.js";
import { ACCEPT_ATTR, ACCEPTED, problemWith, toEntry } from "./store.js";

const PALETTE = ["#d97757", "#7c8f6a", "#6a9bcc", "#a3689b", "#c9a14a"];
const hashOf = (text) => [...text].reduce((sum, char) => (sum * 31 + char.charCodeAt(0)) % 997, 7);

export const dateOf = (time) => new Date(time).toLocaleDateString(locale(), { month: "short", day: "numeric", year: "numeric" });

export function filesLabel(count) {
  return plural(count, "{count} file", "{count} files");
}

/** Cor estável de uma base, escolhida pelo id. */
export const baseColor = (base) => PALETTE[hashOf(base.id) % PALETTE.length];

/** Ícone de uma base: quadrado colorido (cor estável pelo id) com o desenho de banco de dados. */
export function baseBadge(base, large = false) {
  const badge = el("span", { class: large ? "kb-badge kb-badge-lg" : "kb-badge" }, icon("database"));
  badge.style.setProperty("--kb-color", baseColor(base));
  return badge;
}

const STAGES = { uploading: tr("Uploading"), extracting: tr("Extracting"), chunking: tr("Chunking"), saving: tr("Saving") };
const PILLS = { draft: ["is-idle", tr("Ready")], queued: ["is-busy", tr("Queued")], processed: ["is-done", tr("Processed")], failed: ["is-failed", tr("Failed")] };

/** Estado de um arquivo: a etapa em curso (com anel girando) ou o resultado. */
export function statusPill(entry) {
  const [tone, text] = PILLS[entry.status] ?? ["is-busy", STAGES[entry.stage] ?? tr("Processing")];
  const mark = tone === "is-busy" ? el("span", { class: "kb-spinner", "aria-hidden": "true" })
    : tone === "is-done" ? icon("check", "icon-sm") : null;
  return el("span", { class: `kb-status ${tone}` }, mark, el("span", { text }));
}

const detailsOf = (entry) => (entry.chunks && entry.status === "processed"
  ? tr("{name} · file ID {id} · {chunks} chunks", { name: entry.name, id: entry.id, chunks: entry.chunks }) : entry.name);

/** Lista de arquivos de uma base (ou do rascunho). `onRemove(entry)` é chamado pelo botão de remover. */
export function fileList(entries, { onRemove }) {
  if (!entries.length) return el("p", { class: "kb-empty-files", text: tr("No files yet") });
  const rows = entries.map((entry) => el("div", { class: "kb-file", role: "row" },
    el("span", { class: "kb-file-icon" }, icon("file")),
    el("span", { class: "kb-file-name", title: detailsOf(entry), text: entry.name }),
    el("span", { class: "kb-file-type", text: ACCEPTED[entry.ext] ?? entry.ext.toUpperCase() }),
    el("span", { class: "kb-file-size", text: bytes(entry.size) }),
    statusPill(entry),
    iconButton("trash", tr("Remove {name}", { name: entry.name }), "icon-btn kb-file-remove", () => onRemove(entry)),
    entry.error && el("span", { class: "kb-file-error", text: entry.error })));
  return el("div", { class: "kb-file-list", role: "table", "aria-label": tr("Files") }, ...rows);
}

/** "Drag files here or browse", com "browse" como link: a frase inteira é uma chave e `{link}` marca onde fica o link. */
function dropTitle() {
  const [before, after = ""] = tr("Drag files here or {link}").split("{link}");
  return [before, el("span", { class: "kb-link", text: tr("browse") }), after].filter(Boolean);
}

/**
 * Área de envio: arrastar ou escolher. Valida tipo e tamanho; os aceitos viram entradas de rascunho
 * e chegam em `onAdd(entradas)`, os recusados aparecem sob a área. `existing()` devolve os arquivos já na base.
 */
export function uploader({ existing, onAdd }) {
  const errors = el("ul", { class: "kb-errors", hidden: true });
  const input = el("input", { type: "file", multiple: true, accept: ACCEPT_ATTR, hidden: true });
  const zone = el("div", { class: "kb-drop", role: "button", tabindex: "0", "aria-label": tr("Upload files: drag them here or click to browse") },
    el("span", { class: "kb-drop-badge" }, icon("download", "kb-drop-icon")),
    el("div", { class: "kb-drop-text" },
      el("span", { class: "kb-drop-title" }, ...dropTitle()),
      el("span", { class: "kb-drop-hint", text: tr("TXT, PDF, DOCX or CSV · each smaller than 50 MB") })));

  const take = (files) => {
    const accepted = [];
    const problems = [];
    for (const file of files) {
      const problem = problemWith(file, [...existing(), ...accepted]);
      if (problem) problems.push(problem);
      else accepted.push(toEntry(file));
    }
    errors.replaceChildren(...problems.map((text) => el("li", { text })));
    errors.hidden = !problems.length;
    if (accepted.length) onAdd(accepted);
  };

  input.addEventListener("change", () => {
    take([...input.files]);
    input.value = "";
  });
  zone.addEventListener("click", () => input.click());
  zone.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    input.click();
  });
  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("is-over");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("is-over"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("is-over");
    take([...event.dataTransfer.files]);
  });

  const node = el("div", { class: "kb-uploader" }, zone, errors, input);
  node.pick = () => input.click();
  return node;
}
