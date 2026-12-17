import { bytes } from "../js/core/format.js";
import { plural, tr } from "../js/core/i18n.js";
import { logger } from "../js/core/log.js";
import { byId, el, icon, iconButton } from "../js/ui/dom.js";
import { defaultBasePage } from "./default_base.js";
import { baseBadge, baseColor, dateOf, fileList, filesLabel, uploader } from "./files.js";
import { ACCEPTED, summary } from "./store.js";

const log = logger("knowledge");

const TITLE = tr("Knowledge");
const NEW = "new";
const NAME_MAX = 80;
const DESCRIPTION_MAX = 300;

/**
 * Página do Knowledge: lista de bases, criação e gestão de uma base. Os dados vêm do `KnowledgeStore`, que fala com o
 * servidor e acompanha a indexação dos arquivos. `onOpen(id)` muda o endereço: quem faz isso é o App.
 */
export class KnowledgeView {
  constructor({ onOpen, onAsk, onMenu, onNotice, confirm, menu, store }) {
    Object.assign(this, { onOpen, onAsk, onMenu, onNotice, confirm, menu, store });
    this.main = byId("main");
    this.node = byId("knowledge");
    this.current = null;
    this.draft = null;
    this.editing = false;
    this.refresh = null;
    this.store.subscribe(() => this.refresh?.());
  }

  get isOpen() {
    return this.current !== null;
  }

  open(id = "") {
    if (this.current === NEW && id !== NEW) this.draft = null;
    if (this.current !== id) this.editing = false;
    this.current = id;
    this.main.dataset.panel = "knowledge";
    this.node.hidden = false;
    this.draw();
    this.node.scrollTop = 0;
    this.load();
  }

  async load() {
    try {
      const first = !this.store.loaded;
      await this.store.refresh();
      if (this.isOpen && this.current !== NEW && !this.editing && (first || !this.refresh)) this.draw();
    } catch (error) {
      log.error("knowledge bases not loaded", error);
      this.onNotice(tr("Could not load the knowledge bases: {error}", { error: error.message }));
    }
  }

  close() {
    if (!this.isOpen) return;
    if (this.current === NEW) this.draft = null;
    this.current = null;
    this.editing = false;
    this.refresh = null;
    if (this.main.dataset.panel === "knowledge") delete this.main.dataset.panel;
    this.node.hidden = true;
    this.node.replaceChildren();
  }

  draw() {
    try {
      this.refresh = null;
      const base = this.store.get(this.current);
      let page;
      if (!this.current) page = this.list();
      else if (this.current === NEW) page = this.create();
      else if (base) page = base.readonly ? this.readonlyDetail(base) : this.detail(base);
      else if (!this.store.loaded) page = this.notice(tr("Loading"), tr("Reading the knowledge bases…"));
      else page = this.notice(tr("Knowledge base not found"), tr("This knowledge base does not exist or was deleted."));
      this.node.replaceChildren(el("div", { class: "kb-page" }, page));
    } catch (error) {
      log.error("knowledge page not rendered", this.current, error);
    }
  }

  menuButton() {
    return el("button", {
      type: "button", class: "icon-btn only-narrow", "aria-label": tr("Show sidebar"), title: tr("Show sidebar"),
      onclick: () => this.onMenu(),
    }, icon("panel"));
  }

  backLink() {
    return el("button", { type: "button", class: "kb-back", onclick: () => this.onOpen("") },
      icon("chevron", "icon-sm kb-back-icon"), el("span", { text: TITLE }));
  }

  notice(title, text) {
    return el("div", {},
      el("header", { class: "kb-header" }, this.menuButton(), this.backLink()),
      el("div", { class: "kb-notice" },
        el("span", { class: "kb-notice-icon" }, icon("info")),
        el("h2", { text: title }), el("p", { text })));
  }

  /* ───────────── Lista ───────────── */

  list() {
    const results = el("div", { class: "kb-results" });
    const fill = (query) => {
      const needle = query.trim().toLowerCase();
      const shown = this.store.list().filter((base) => `${base.name} ${base.description}`.toLowerCase().includes(needle));
      results.replaceChildren(...this.sections(shown, needle));
    };
    const search = el("input", {
      type: "search", class: "kb-search-input", placeholder: tr("Search knowledge bases"), "aria-label": tr("Search knowledge bases"),
      oninput: (event) => fill(event.target.value),
    });
    this.refresh = () => fill(search.value);
    fill("");
    return el("div", {},
      el("header", { class: "kb-header" }, this.menuButton(), el("h1", { text: TITLE })),
      el("p", { class: "kb-lede", text: tr("Collections of documents, extracted, chunked and saved to the temporary vector store.") }),
      el("div", { class: "kb-toolbar" },
        el("label", { class: "kb-search" }, icon("search", "icon-sm"), search),
        this.createButton()),
      results);
  }

  createButton() {
    return el("button", { type: "button", class: "btn btn-primary kb-create", onclick: () => this.onOpen(NEW) },
      icon("plus", "icon-sm"), el("span", { text: tr("Create base") }));
  }

  sections(bases, needle) {
    const fixed = bases.filter((base) => base.readonly);
    const own = bases.filter((base) => !base.readonly);
    const defaults = fixed.length ? [this.section(tr("Default knowledge bases"), fixed.map((base) => this.row(base)))] : [];
    if (!own.length && !needle) return [...defaults, this.emptyState(defaults.length > 0)];
    if (!bases.length) {
      return [el("div", { class: "kb-notice" },
        el("span", { class: "kb-notice-icon" }, icon("search")),
        el("h2", { text: tr("Nothing matches your search") }),
        el("p", { text: tr("Try another word, or clear the search to see every base.") }))];
    }
    if (needle) return [this.section(tr("Results"), bases.map((base) => this.row(base)))];
    return [...defaults, this.section(tr("Your knowledge bases"), [...own.map((base) => this.row(base)), this.newTile()])];
  }

  section(title, tiles) {
    return el("section", { class: "kb-section" },
      el("h2", { class: "kb-section-title", text: title }),
      el("div", { class: "kb-grid" }, ...tiles));
  }

  newTile() {
    return el("button", { type: "button", class: "kb-card kb-card-new", onclick: () => this.onOpen(NEW) },
      el("span", { class: "kb-card-new-icon" }, icon("plus")),
      el("span", { class: "kb-card-new-title", text: tr("New knowledge base") }),
      el("span", { class: "kb-card-new-hint", text: tr("Upload documents and give them a name") }));
  }

  emptyState(hasDefaults = false) {
    return el("div", { class: "kb-empty-state" },
      el("div", { class: "kb-stack", "aria-hidden": "true" },
        el("span", { class: "kb-stack-sheet" }), el("span", { class: "kb-stack-sheet" }),
        el("span", { class: "kb-stack-sheet" }, icon("database"))),
      el("h2", { text: hasDefaults ? tr("No bases of your own yet") : tr("No knowledge bases yet") }),
      el("p", { text: tr("Create a base, give it a name and upload the documents it should know about.") }),
      el("button", { type: "button", class: "btn btn-primary kb-create", onclick: () => this.onOpen(NEW) },
        icon("plus", "icon-sm"), el("span", { text: tr("Create your first base") })),
      el("p", { class: "kb-empty-formats", text: tr("Accepts {formats} up to 50 MB each", { formats: Object.values(ACCEPTED).join(", ") }) }));
  }

  stateOf({ count, pending, failed }) {
    if (pending) return { tone: "busy", text: tr("{count} processing", { count: pending }) };
    if (failed) return { tone: "err", text: tr("{count} failed", { count: failed }) };
    return count ? { tone: "ok", text: tr("Ready") } : { tone: "idle", text: tr("Empty") };
  }

  row(base) {
    const { count, total, pending, failed } = summary(base);
    const state = base.readonly ? { tone: "ok", text: tr("Default") } : this.stateOf({ count, pending, failed });
    const card = el("button", { type: "button", class: "kb-card", onclick: () => this.onOpen(base.id) },
      el("span", { class: "kb-card-top" },
        baseBadge(base),
        el("span", { class: `kb-state is-${state.tone}` },
          state.tone === "busy" ? el("span", { class: "kb-spinner", "aria-hidden": "true" }) : el("span", { class: "kb-state-dot", "aria-hidden": "true" }),
          el("span", { text: state.text }))),
      el("span", { class: "kb-card-name", text: base.name }),
      el("span", { class: "kb-card-summary", text: base.description || tr("No description") }),
      el("span", { class: "kb-card-stats" }, ...(base.readonly ? [
        el("span", { class: "kb-card-stat" }, icon("database", "icon-sm"), el("span", { text: tr("Read-only") })),
      ] : [
        el("span", { class: "kb-card-stat" }, icon("file", "icon-sm"), el("span", { text: filesLabel(count) })),
        el("span", { class: "kb-card-stat" }, icon("database", "icon-sm"), el("span", { text: bytes(total) })),
        el("span", { class: "kb-card-stat kb-card-date" }, icon("clock", "icon-sm"), el("span", { text: dateOf(base.updatedAt) })),
      ])));
    card.style.setProperty("--kb-color", baseColor(base));
    return card;
  }

  /* ───────────── Criar ───────────── */

  create() {
    const draft = this.draft ??= { name: "", description: "", files: [] };
    const error = el("p", { class: "kb-field-error", hidden: true });
    const name = el("input", {
      id: "kbName", type: "text", class: "set-input kb-input", maxlength: NAME_MAX, autocomplete: "off",
      placeholder: tr("e.g. Product documentation"),
    });
    const description = el("textarea", {
      id: "kbDescription", class: "set-textarea kb-textarea", maxlength: DESCRIPTION_MAX, rows: 3,
      placeholder: tr("What is this base for? (optional)"),
    });
    name.value = draft.name;
    description.value = draft.description;
    const submit = el("button", { type: "submit", class: "btn btn-primary", text: tr("Create base") });
    const count = el("span", { class: "kb-count" });
    const listBox = el("div", { class: "kb-files-list" });
    const sync = () => {
      count.textContent = draft.files.length ? filesLabel(draft.files.length) : "";
      listBox.replaceChildren(...(draft.files.length ? [fileList(draft.files, { onRemove: (entry) => this.removeDraftFile(entry, sync) })] : []));
    };
    const files = el("div", { class: "kb-files" },
      el("div", { class: "kb-files-head" }, el("h2", { class: "kb-block-title", text: tr("Files") }), count),
      uploader({
        existing: () => draft.files,
        onAdd: (entries) => {
          draft.files.push(...entries);
          sync();
        },
      }),
      listBox);
    this.refresh = sync;
    name.addEventListener("input", () => { draft.name = name.value; submit.disabled = !name.value.trim(); error.hidden = true; });
    description.addEventListener("input", () => { draft.description = description.value; });
    submit.disabled = !name.value.trim();
    sync();

    const form = el("form", { class: "kb-form", novalidate: true, onsubmit: (event) => {
      event.preventDefault();
      this.submitDraft(draft, error, name);
    } },
    this.field(tr("Name"), "kbName", name, error),
    this.field(tr("Description"), "kbDescription", description),
    files,
    el("div", { class: "kb-actions" },
      el("button", { type: "button", class: "btn", text: tr("Cancel"), onclick: () => this.onOpen("") }), submit));

    return el("div", {},
      el("header", { class: "kb-header" }, this.menuButton(), this.backLink()),
      el("div", { class: "kb-hero kb-hero-plain" }, el("div", { class: "kb-hero-text" },
        el("h1", { text: tr("Create knowledge base") }),
        el("p", { class: "kb-summary", text: tr("Name it, describe it and upload the files it should learn from.") }))),
      form);
  }

  field(label, id, control, extra = null) {
    return el("div", { class: "kb-field" }, el("label", { class: "kb-label", for: id, text: label }), control, extra);
  }

  removeDraftFile(entry, sync) {
    this.draft.files = this.draft.files.filter((item) => item !== entry);
    sync();
  }

  async submitDraft(draft, error, nameInput) {
    if (draft.sending) return;
    try {
      draft.sending = true;
      const base = await this.store.create({ name: draft.name, description: draft.description, files: draft.files });
      this.draft = null;
      this.onNotice(tr("Knowledge base “{name}” created.", { name: base.name }));
      this.onOpen(base.id);
    } catch (failure) {
      log.error("base not created", failure);
      draft.sending = false;
      error.textContent = failure.message;
      error.hidden = false;
      nameInput.focus();
    }
  }

  /* ───────────── Gerenciar ───────────── */

  readonlyDetail(base) {
    return el("div", {},
      el("header", { class: "kb-header" }, this.menuButton(), this.backLink()),
      ...defaultBasePage(base, (question) => this.onAsk(base.id, question)));
  }

  detail(base) {
    const uploadBox = uploader({
      existing: () => this.store.get(base.id)?.files ?? [],
      onAdd: (entries) => {
        this.store.addFiles(base.id, entries);
        this.onNotice(plural(entries.length, "File added.", "{count} files added."));
        this.draw();
      },
    });
    const listBox = el("div", { class: "kb-files-list" });
    const side = el("aside", { class: "kb-side" });
    const hero = el("div", { class: "kb-hero" });
    hero.style.setProperty("--kb-color", baseColor(base));
    const filesCount = el("span", { class: "kb-count" });
    const fill = () => {
      const current = this.store.get(base.id) ?? base;
      const facts = summary(current);
      filesCount.textContent = filesLabel(facts.count);
      listBox.replaceChildren(fileList(current.files, { onRemove: (entry) => this.removeFile(current, entry) }));
      side.replaceChildren(...this.sideFacts(current, facts));
      if (!this.editing) hero.replaceChildren(...this.hero(current, uploadBox, facts));
    };
    this.refresh = fill;
    hero.classList.toggle("is-editing", this.editing);
    this.editing && hero.replaceChildren(...this.editForm(base));
    fill();
    return el("div", {},
      el("header", { class: "kb-header" }, this.menuButton(), this.backLink()),
      hero,
      el("div", { class: "kb-body" },
        el("div", { class: "kb-main" },
          base.description && el("p", { class: "kb-description", text: base.description }),
          el("div", { class: "kb-files-head" },
            el("h2", { class: "kb-block-title", text: tr("Files") }),
            filesCount),
          uploadBox, listBox),
        side));
  }

  hero(base, uploadBox, { count, total, pending, failed }) {
    if (this.editing) return this.editForm(base);
    const more = iconButton("dots", tr("More options"), "icon-btn kb-more", () => this.menu.open(more, [
      { label: tr("Edit details"), icon: "pencil", onSelect: () => { this.editing = true; this.draw(); } },
      { separator: true },
      { label: tr("Delete base"), icon: "trash", danger: true, onSelect: () => this.removeBase(base) },
    ]));
    more.setAttribute("aria-haspopup", "menu");
    const state = this.stateOf({ count, pending, failed });
    return [
      baseBadge(base, true),
      el("div", { class: "kb-hero-text" },
        el("h1", { text: base.name }),
        el("p", { class: "kb-summary" },
          el("span", { class: `kb-state is-${state.tone}` },
            state.tone === "busy" ? el("span", { class: "kb-spinner", "aria-hidden": "true" }) : el("span", { class: "kb-state-dot", "aria-hidden": "true" }),
            el("span", { text: state.text })),
          el("span", { text: plural(count, "{count} file, {size}", "{count} files, {size}", { size: bytes(total) }) }))),
      el("button", { type: "button", class: "btn btn-primary kb-add", onclick: () => uploadBox.pick() }, icon("plus", "icon-sm"), el("span", { text: tr("Add files") })),
      more,
    ];
  }

  editForm(base) {
    const name = el("input", { id: "kbEditName", type: "text", class: "set-input kb-input", maxlength: NAME_MAX, autocomplete: "off" });
    const description = el("textarea", { id: "kbEditDescription", class: "set-textarea kb-textarea", maxlength: DESCRIPTION_MAX, rows: 3 });
    name.value = base.name;
    description.value = base.description;
    const error = el("p", { class: "kb-field-error", hidden: true });
    const save = async (event) => {
      event.preventDefault();
      try {
        await this.store.update(base.id, { name: name.value, description: description.value });
        this.editing = false;
        this.onNotice(tr("Details saved."));
        this.draw();
      } catch (failure) {
        log.error("base not saved", failure);
        error.textContent = failure.message;
        error.hidden = false;
      }
    };
    queueMicrotask(() => name.focus());
    return [el("form", { class: "kb-form kb-edit", onsubmit: save },
      this.field(tr("Name"), "kbEditName", name, error),
      this.field(tr("Description"), "kbEditDescription", description),
      el("div", { class: "kb-actions" },
        el("button", { type: "button", class: "btn", text: tr("Cancel"), onclick: () => { this.editing = false; this.draw(); } }),
        el("button", { type: "submit", class: "btn btn-primary", text: tr("Save") })))];
  }

  sideFacts(base, { count, total, pending, failed }) {
    const meta = (name, label, value) => el("div", { class: "kb-meta" },
      el("span", { class: "kb-meta-icon" }, icon(name, "icon-sm")),
      el("span", { class: "kb-meta-text" }, el("span", { class: "kb-meta-label", text: label }), el("span", { text: value })));
    const done = count - pending - failed;
    const fillBar = el("span");
    fillBar.style.width = `${count ? (done / count) * 100 : 0}%`;
    return [
      el("div", { class: "kb-progress" },
        el("div", { class: "kb-progress-head" },
          el("span", { class: "kb-meta-label", text: tr("Processed") }),
          el("span", { class: "kb-progress-value", text: count ? tr("{done} of {count}", { done, count }) : tr("No files") })),
        el("div", { class: "kb-progress-bar", role: "progressbar", "aria-label": tr("Files processed"), "aria-valuemin": "0", "aria-valuemax": String(count), "aria-valuenow": String(done) },
          fillBar)),
      meta("check", tr("Status"), pending ? tr("{pending} of {count} processing", { pending, count }) : failed ? tr("{failed} of {count} failed", { failed, count }) : count ? tr("All files processed") : tr("No files")),
      meta("database", tr("Base ID"), base.id),
      meta("file", tr("Files"), String(count)),
      meta("database", tr("Total size"), bytes(total)),
      meta("plus", tr("Created"), dateOf(base.createdAt)),
      meta("clock", tr("Last updated"), dateOf(base.updatedAt)),
    ];
  }

  async removeFile(base, entry) {
    try {
      await this.store.removeFile(base.id, entry);
      this.onNotice(tr("“{name}” removed.", { name: entry.name }));
      this.draw();
    } catch (error) {
      log.error("file not removed", error);
      this.onNotice(error.message);
    }
  }

  async removeBase(base) {
    const sure = await this.confirm({
      title: tr("Delete this knowledge base?"),
      text: plural(base.files.length, "“{name}” and its {count} file will be deleted. This can't be undone.", "“{name}” and its {count} files will be deleted. This can't be undone.", { name: base.name }),
      okLabel: tr("Delete"), danger: true,
    });
    if (!sure) return;
    try {
      await this.store.remove(base.id);
      this.onNotice(tr("“{name}” deleted.", { name: base.name }));
      this.onOpen("");
    } catch (error) {
      log.error("base not deleted", error);
      this.onNotice(error.message);
    }
  }
}
