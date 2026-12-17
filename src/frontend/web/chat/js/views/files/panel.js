import { parseCsv } from "../../core/csv.js";
import { tr } from "../../core/i18n.js";
import { logger } from "../../core/log.js";
import { copyButton } from "../../ui/clipboard.js";
import { segmented } from "../../ui/controls.js";
import { byId, el, icon, iconButton } from "../../ui/dom.js";
import { downloadUrl, extension } from "./card.js";

const log = logger("file-panel");
const MAX_ROWS = 500;
const TEXTUAL = new Set(["html", "text", "csv"]);
const WITH_SOURCE = new Set(["html", "csv"]);
const VIEWS = [["preview", tr("Preview")], ["source", tr("Code")]];

/** O texto de um anexo estático (servido junto com a página, fora de `/api/files/`). */
async function staticText(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.text();
}

/** Pannello laterale che mostra un allegato. `api` legge il contenuto; `sanitize` ripulisce l'HTML del Word. */
export class FilePanel {
  constructor({ api, sanitize }) {
    this.api = api;
    this.sanitize = sanitize;
    this.node = byId("filePanel");
    this.app = byId("app");
    this.file = null;
    this.view = "preview";
    this.request = 0;
    this.text = null;
  }

  get isOpen() {
    return this.file !== null;
  }

  open(file) {
    try {
      this.file = file;
      this.view = "preview";
      this.text = null;
      this.body = el("div", { class: "file-body" });
      this.node.replaceChildren(this.header(file), this.body);
      this.node.hidden = false;
      this.app.classList.add("file-open-panel");
      this.draw();
    } catch (error) {
      log.error("attachment not opened", file, error);
    }
  }

  close() {
    if (!this.isOpen) return;
    this.file = this.text = null;
    this.request += 1;
    this.node.hidden = true;
    this.node.replaceChildren();
    this.app.classList.remove("file-open-panel");
  }

  header(file) {
    const tools = el("div", { class: "file-tools" });
    if (WITH_SOURCE.has(file.kind)) {
      tools.append(segmented(tr("File view"), VIEWS, this.view, (view) => {
        this.view = view;
        this.draw();
      }));
    }
    if (TEXTUAL.has(file.kind)) tools.append(copyButton(tr("Copy contents"), () => this.text ?? "", "icon-btn"));
    tools.append(
      el("a", { class: "icon-btn", href: downloadUrl(file), download: file.name, "aria-label": tr("Download"), title: tr("Download") }, icon("download")),
      iconButton("x", tr("Close file"), "icon-btn file-close", () => this.close()));
    return el("header", { class: "file-header" },
      el("div", { class: "file-title" },
        el("h2", { text: file.name, title: file.path || file.name }), el("span", { text: extension(file) })),
      tools);
  }

  async draw() {
    const current = ++this.request;
    const file = this.file;
    this.message(tr("Loading…"));
    try {
      const content = await this.content(file);
      if (current !== this.request) return;
      this.body.replaceChildren(...content);
    } catch (error) {
      if (current !== this.request) return;
      log.error("content unavailable", file, error);
      this.message(tr("Can't show the file: {error}", { error: error.message }), file);
    }
  }

  message(text, file) {
    this.body.replaceChildren(el("div", { class: "file-message" }, el("p", { text }),
      file && el("a", { class: "btn", href: downloadUrl(file), download: file.name, text: tr("Download file") })));
  }

  async content(file) {
    if (TEXTUAL.has(file.kind)) this.text = this.text ?? await (file.url ? staticText(file.url) : this.api.fileText(file.id));
    if (this.view === "source") return [this.source()];
    if (file.kind === "html") return [this.frame(file, "allow-scripts")];
    if (file.kind === "text") return [this.source()];
    if (file.kind === "csv") return this.table();
    if (file.kind === "pdf") return this.pdf(file);
    return this.word(file);
  }

  source() {
    return el("pre", { class: "file-source", text: this.text });
  }

  frame(file, sandbox) {
    // Um anexo estático (`file.url`) entra por `srcdoc`: a página do chat não pode ser posta num iframe por URL.
    return el("iframe", {
      class: `file-frame ${file.kind}`, title: file.name,
      src: file.url ? undefined : `/api/files/${encodeURIComponent(file.id)}`, srcdoc: file.url ? this.text : undefined,
      sandbox, referrerpolicy: "no-referrer",
    });
  }

  table() {
    const { rows, truncated } = parseCsv(this.text, MAX_ROWS + 1);
    if (!rows.length) return [el("div", { class: "file-message" }, el("p", { text: tr("The file is empty.") }))];
    const [head, ...body] = rows;
    const table = el("div", { class: "file-table" }, el("table", {},
      el("thead", {}, el("tr", {}, ...head.map((text) => el("th", { text, scope: "col" })))),
      el("tbody", {}, ...body.map((cells) => el("tr", {}, ...cells.map((text) => el("td", { text })))))));
    return truncated ? [table, el("p", { class: "file-note", text: tr("Showing the first {count} rows. Download the file to see them all.", { count: MAX_ROWS }) })] : [table];
  }

  async pdf(file) {
    await this.api.fileExists(file.id);
    return [
      this.frame(file),
      el("p", { class: "file-note" }, el("a", {
        href: `/api/files/${encodeURIComponent(file.id)}`, target: "_blank", rel: "noopener", text: tr("Open the PDF in a new tab"),
      })),
    ];
  }

  async word(file) {
    if (!/\.docx$/i.test(file.name)) throw new Error(tr("preview only works with .docx files"));
    const { html } = await this.api.filePreview(file.id);
    return [el("div", { class: "file-document answer" }, this.sanitize(html))];
  }
}
