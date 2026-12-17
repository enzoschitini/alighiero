import { el, icon } from "../../js/ui/dom.js";
import { logger } from "../../js/core/log.js";
import { plural, tr } from "../../js/core/i18n.js";
import { appIcon } from "../../js/views/app_icon.js";
import { compose } from "./compose.js";
import { Feed } from "./feed.js";
import { Panel } from "./panel.js";
import { countSources, pickSources } from "./sources.js";
import { phasesFor, simulateContent } from "./simulate.js";
import { DraftStore, PLATFORMS, SUGGESTIONS, TONES, estimate, money, platformById } from "./state.js";

const log = logger("content:workspace");
const SAVE_DELAY = 300;
const INPUT_MAX = 200;
const CONFIRM_MS = 3000;
const BRIEF_MAX = 1200;

const shorten = (text, max = 60) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);

/**
 * Tela do Content Studio: a ideia e os canais num compositor embaixo, os rascunhos por canal ao centro, o estilo e as fontes à direita.
 * Primeira versão simulada: os textos são escritos no navegador (`compose.js`) e nada vai para um modelo.
 */
export default class ContentWorkspace {
  constructor({ id = "content", name = "Content Studio", service, onBack, menuButton, notify }) {
    Object.assign(this, { id, name, service, onBack, menuButton, notify });
    this.draft = new DraftStore();
    this.running = false;
    this.abort = null;
    this.saveTimer = null;
    this.confirmTimer = null;
    this.flush = () => this.draft.save();
    window.addEventListener("pagehide", this.flush);
    this.build();
  }

  build() {
    this.panel = new Panel({ draft: this.draft, onNotice: (text) => this.notify(text), onChange: () => this.changed() });
    this.feed = new Feed({
      draft: this.draft, onPick: (starter) => this.pickStarter(starter),
      actions: {
        changed: () => this.scheduleSave(),
        copy: (text) => this.copy(text),
        copyAll: (batch) => this.copy(this.markdownOf([batch])),
        repurpose: (batch, draft, platform) => this.repurpose(batch, draft, platform),
        removeDraft: (batch, draft) => this.removeDraft(batch, draft),
        removeBatch: (batch) => this.removeBatch(batch),
        regenerate: (batch) => this.regenerate(batch),
      },
    });

    this.input = el("textarea", { class: "cw-input", rows: 2, placeholder: tr("What is the idea? A launch, a tip, an event, a story…"), "aria-label": tr("Your idea"), maxlength: BRIEF_MAX });
    this.input.addEventListener("input", () => this.syncInput());
    this.input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        this.submit();
      } else if (event.key === "Escape" && this.running) this.stop();
    });
    this.channels = el("div", { class: "cw-channels", role: "group", "aria-label": tr("Channels") });
    this.sourcesBtn = el("button", { type: "button", class: "cw-chip cw-sources-chip", title: tr("Optional: ground the writing in your documents"), onclick: () => this.openSources() });
    this.tone = el("select", { class: "set-select cw-select", "aria-label": tr("Tone"), title: tr("Tone of voice") }, ...TONES.map((tone) => el("option", { value: tone.id, text: tone.name })));
    this.tone.addEventListener("change", () => { this.draft.config.tone = this.tone.value; this.panel.draw(); this.changed(); });
    this.send = el("button", { type: "button", class: "cw-send", "aria-label": tr("Write"), title: tr("Write (Enter)"), onclick: () => this.submit() },
      icon("sparkle", "cw-send-go"), icon("stop", "cw-send-stop"));
    this.surprise = el("button", { type: "button", class: "cw-ghost-btn", title: tr("Fill in a random idea"), onclick: () => this.surpriseMe() },
      icon("shuffle", "icon-sm"), el("span", { text: tr("Surprise me") }));
    this.estimate = el("span", { class: "cw-estimate" });
    this.clearBtn = el("button", { type: "button", class: "btn cw-ghost", title: tr("Remove every draft from this chat"), onclick: () => this.clearChat() }, el("span", { text: tr("Clear chat") }));
    this.exportBtn = el("button", { type: "button", class: "btn cw-ghost", title: tr("Download all drafts as a Markdown file"), onclick: () => this.exportAll() }, icon("download", "icon-sm"), el("span", { text: tr("Export") }));
    this.panelBtn = el("button", {
      type: "button", class: "icon-btn cw-panel-btn", title: tr("Settings"), "aria-label": tr("Settings"), onclick: () => this.node.classList.toggle("is-panel-open"),
    }, icon("sliders"));

    this.node = el("div", { class: "cw" },
      el("header", { class: "cw-top" },
        this.menuButton(),
        el("button", { type: "button", class: "cw-back", "aria-label": tr("Back to the application"), title: tr("Back to the application"), onclick: () => this.onBack() }, icon("chevron", "icon-sm cw-back-icon")),
        el("span", { class: "cw-badge" }, appIcon(this.id, this.name)),
        el("div", { class: "cw-title" },
          el("span", { class: "cw-name", text: this.name }),
          el("span", { class: "cw-sub", text: tr("Preview · drafts are simulated in your browser") })),
        el("span", { class: "cw-spacer" }),
        this.exportBtn, this.clearBtn, this.panelBtn),
      el("div", { class: "cw-main" },
        el("section", { class: "cw-chat", "aria-label": tr("Drafts") },
          this.feed.node,
          el("div", { class: "cw-dock" },
            el("div", { class: "cw-composer" }, this.channels, this.input,
              el("div", { class: "cw-composer-row" }, this.sourcesBtn, this.surprise, this.tone, el("span", { class: "cw-spacer" }), this.estimate, this.send)))),
        this.panel.node));
    this.refreshDock();
    this.syncInput();
  }

  mount(parent) {
    parent.replaceChildren(this.node);
    this.feed.render();
    if (this.draft.messages.length) this.feed.scrollToEnd(false);
    this.syncButtons();
    this.input.focus({ preventScroll: true });
  }

  destroy() {
    clearTimeout(this.saveTimer);
    clearTimeout(this.confirmTimer);
    this.abort?.abort();
    window.removeEventListener("pagehide", this.flush);
    this.draft.save();
  }

  /* ---------- compositor ---------- */

  syncInput() {
    this.input.style.height = "auto";
    this.input.style.height = `${Math.min(this.input.scrollHeight, INPUT_MAX)}px`;
    this.send.disabled = !this.running && !this.input.value.trim();
  }

  fill(text) {
    this.input.value = text;
    this.syncInput();
    this.input.focus();
  }

  surpriseMe() {
    const options = SUGGESTIONS.filter((text) => text !== this.input.value);
    this.fill(options[Math.floor(Math.random() * options.length)]);
  }

  /** Aplica um ponto de partida da tela vazia: ideia, canais e tom (e liga as fontes, se ele for sobre documentos). */
  pickStarter(starter) {
    const { config } = this.draft;
    config.platforms = [...starter.platforms];
    config.tone = starter.tone;
    if (starter.sources) config.useSources = true;
    this.panel.draw();
    this.changed();
    this.fill(starter.text);
    if (starter.sources) {
      this.notify(tr("Sources are on. Pick a knowledge base or paste a text in Sources, or write without them."));
      this.openSources();
    }
  }

  openSources() {
    const { config } = this.draft;
    if (!config.useSources) {
      config.useSources = true;
      this.changed();
    }
    this.panel.show("sources");
    this.node.classList.add("is-panel-open");
  }

  toggleChannel(id) {
    const { config } = this.draft;
    const has = config.platforms.includes(id);
    if (has && config.platforms.length === 1) return this.notify(tr("Keep at least one channel."));
    config.platforms = PLATFORMS.map((item) => item.id).filter((key) => (key === id ? !has : config.platforms.includes(key)));
    this.changed();
  }

  /** Redesenha a faixa de canais, o botão de fontes, o tom e a estimativa a partir da configuração. */
  refreshDock() {
    const { config } = this.draft;
    this.channels.replaceChildren(...PLATFORMS.map((platform) => {
      const dot = el("span", { class: "cf-dot" });
      dot.style.background = platform.color;
      return el("button", {
        type: "button", class: "cw-chip", "aria-pressed": String(config.platforms.includes(platform.id)), title: tr("{name}: {hint}", { name: platform.name, hint: platform.hint }),
        onclick: () => this.toggleChannel(platform.id),
      }, dot, el("span", { text: platform.short }));
    }));
    const sources = countSources(config);
    this.sourcesBtn.replaceChildren(icon("database", "icon-sm"), el("span", { text: !config.useSources ? tr("Sources: off") : sources ? tr("Sources: {count} picked", { count: sources }) : tr("Sources: none picked") }));
    this.sourcesBtn.setAttribute("aria-pressed", String(config.useSources));
    this.tone.value = config.tone;
    const plan = estimate(config, sources);
    this.estimate.textContent = `${plural(plan.drafts, "{count} draft", "{count} drafts")} · ~${Math.round(plan.seconds)} s · ~${money(plan.cost)}`;
  }

  changed() {
    this.refreshDock();
    this.scheduleSave();
  }

  scheduleSave() {
    clearTimeout(this.saveTimer);
    this.saveTimer = setTimeout(() => this.draft.save(), SAVE_DELAY);
  }

  setRunning(value) {
    this.running = value;
    this.send.classList.toggle("is-running", value);
    this.send.setAttribute("aria-label", value ? tr("Stop") : tr("Write"));
    this.send.title = value ? tr("Stop (Esc)") : tr("Write (Enter)");
    this.syncInput();
    this.syncButtons();
  }

  /** Limpar e exportar ficam bloqueados enquanto escreve, para não mexer na conversa no meio de um pedido. */
  syncButtons() {
    const empty = !this.draft.messages.length;
    this.clearBtn.disabled = this.running || empty;
    this.exportBtn.disabled = this.running || !this.draft.batches().length;
  }

  /* ---------- escrita ---------- */

  submit() {
    if (this.running) return this.stop();
    const brief = this.input.value.trim();
    if (!brief) return;
    this.input.value = "";
    this.syncInput();
    this.generate({ brief });
  }

  stop() {
    this.abort?.abort();
  }

  /** Pede os rascunhos: acrescenta o briefing, mostra o "escrevendo" e, ao terminar, o resultado com um cartão por canal. */
  async generate({ brief, display = brief, platforms = [...this.draft.config.platforms], config = { ...this.draft.config }, sources = null, version = null }) {
    if (this.running) {
      this.notify(tr("Wait for the current drafts, or stop them first."));
      return;
    }
    this.setRunning(true);
    this.abort = new AbortController();
    const found = sources ?? pickSources(brief, config);
    this.draft.add({ role: "user", text: display, platforms, sources: found.length });
    this.feed.render();
    const pending = this.feed.showPending({ platforms, phases: phasesFor(found.length > 0) });
    try {
      const result = await simulateContent({ brief, platforms, config, sources: found, version }, {
        signal: this.abort.signal, onPhase: pending.phase, onProgress: pending.progress,
      });
      pending.remove();
      this.draft.add({ role: "batch", fresh: true, ...result });
      this.feed.render();
    } catch (error) {
      pending.remove();
      if (error.name === "AbortError") this.draft.add({ role: "note", text: tr("Writing stopped.") });
      else {
        log.error("escrita falhou", error);
        this.draft.add({ role: "note", text: tr("Something went wrong while writing. Try again.") });
      }
      this.feed.render();
    } finally {
      this.abort = null;
      this.setRunning(false);
      this.draft.save();
      this.feed.scrollToEnd();
    }
  }

  /** Escreve tudo de novo com o mesmo briefing e as mesmas fontes, mas sementes novas. */
  regenerate(batch) {
    this.generate({
      brief: batch.brief, display: tr("Write again: “{brief}”", { brief: shorten(batch.brief) }), platforms: batch.drafts.map((draft) => draft.platform),
      config: { ...this.draft.config, ...batch.config }, sources: batch.sources,
    });
  }

  /** Transforma um rascunho em outro canal, mantendo o tom, o idioma e as fontes dele. */
  repurpose(batch, draft, platform) {
    const variant = draft.variants[draft.active];
    const { tone, language, length, emoji, cta } = variant.versions[variant.at];
    this.generate({
      brief: batch.brief, display: tr("Turn the {from} draft into {to}", { from: platformById(draft.platform).short, to: platformById(platform).name.toLowerCase() }),
      platforms: [platform], config: { ...this.draft.config, ...batch.config, variants: draft.variants.length },
      sources: batch.sources, version: { tone, language, length, emoji, cta },
    });
  }

  /* ---------- ações nos rascunhos ---------- */

  async copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      this.notify(tr("Copied."));
    } catch (error) {
      log.error("copy failed", error);
      this.notify(tr("Couldn't copy the text."));
    }
  }

  markdownOf(batches) {
    return batches.map((batch) => {
      const drafts = batch.drafts.map((draft) => {
        const variant = draft.variants[draft.active];
        const out = compose(batch, draft.platform, variant.versions[variant.at]);
        const name = platformById(draft.platform).name;
        const title = draft.variants.length > 1 ? tr("{name} (variation {letter})", { name, letter: String.fromCharCode(65 + draft.active) }) : name;
        return `## ${title}\n\n${out.text}`;
      });
      return `# ${batch.brief}\n\n${drafts.join("\n\n")}`;
    }).join("\n\n---\n\n");
  }

  exportAll() {
    if (this.running || !this.draft.batches().length) return;
    const blob = new Blob([`${this.markdownOf(this.draft.batches())}\n`], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const link = Object.assign(document.createElement("a"), { href: url, download: "content-studio-drafts.md" });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    this.notify(tr("Saved {file}.", { file: "content-studio-drafts.md" }));
  }

  removeDraft(batch, draft) {
    this.draft.removeDraft(batch.id, draft.id);
    this.feed.render();
    this.draft.save();
    this.syncButtons();
  }

  removeBatch(batch) {
    const index = this.draft.messages.indexOf(batch);
    if (this.draft.messages[index - 1]?.role === "user") this.draft.remove(this.draft.messages[index - 1].id);
    this.draft.remove(batch.id);
    this.feed.render();
    this.draft.save();
    this.syncButtons();
  }

  /** Limpar tudo pede um segundo clique (o botão avisa) para ninguém perder a conversa sem querer. */
  clearChat() {
    if (!this.draft.messages.length || this.running) return;
    const label = this.clearBtn.firstChild;
    if (this.clearBtn.dataset.confirm !== "1") {
      this.clearBtn.dataset.confirm = "1";
      label.textContent = tr("Click again to clear");
      this.confirmTimer = setTimeout(() => this.resetClear(), CONFIRM_MS);
      return;
    }
    this.resetClear();
    this.draft.clear();
    this.feed.render();
    this.draft.save();
    this.syncButtons();
    this.notify(tr("Chat cleared."));
  }

  resetClear() {
    clearTimeout(this.confirmTimer);
    delete this.clearBtn.dataset.confirm;
    this.clearBtn.firstChild.textContent = tr("Clear chat");
  }
}
