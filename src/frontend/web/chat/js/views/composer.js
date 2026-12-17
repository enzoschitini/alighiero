import { plural, tr } from "../core/i18n.js";
import { isSendKey } from "../core/keys.js";
import { logger } from "../core/log.js";
import { modelName, providerName } from "../core/model_name.js";
import { byId, el } from "../ui/dom.js";
import { Dictation } from "./dictation.js";
import { DictationNotice } from "./dictation_notice.js";

const log = logger("composer");

export const shortModel = modelName;

/** Riquadro di scrittura con menu "+", selettore del modello e suggerimenti. Le azioni arrivano da fuori. */
export class Composer {
  constructor({ menu, prefs, knowledge, skills, modes, onSubmit, onStop, onModel, transcribe, onNotice }) {
    Object.assign(this, { menu, prefs, knowledge, skills, modes, onSubmit, onStop, onModel });
    this.form = byId("form");
    this.input = byId("input");
    this.sendButton = byId("send");
    this.plusButton = byId("plusBtn");
    this.modelButton = byId("modelBtn");
    this.modelName = byId("modelName");
    this.chips = byId("chips");
    this.picked = byId("pickedBases");
    this.dictation = new Dictation({
      button: byId("micBtn"), status: byId("micStatus"), input: this.input, transcribe, onNotice, onText: () => this.resize(),
      notice: new DictationNotice({ node: byId("dictationDialog") }),
    });
    this.busy = false;
    this.model = "";
    this.models = [];
    this.suggestions = [];
    this.bind();
    this.applyPreferences();
  }

  bind() {
    this.form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (this.busy) this.onStop();
      else this.submit();
    });
    this.input.addEventListener("input", () => this.resize());
    this.input.addEventListener("keydown", (event) => {
      if (!isSendKey(event, this.prefs.get("enterSends", true))) return;
      event.preventDefault();
      if (!this.busy) this.submit();
    });
    this.plusButton.addEventListener("click", () => this.openPlus());
    this.modelButton.addEventListener("click", () => this.openModels());
  }

  /** Suggerimenti dell'agente in uso: coppie [etichetta, testo]. */
  setSuggestions(suggestions) {
    const next = suggestions || [];
    if (JSON.stringify(next) === JSON.stringify(this.suggestions)) return;
    this.suggestions = next;
    this.chips.replaceChildren(...next.map(([label, text]) =>
      el("button", { type: "button", class: "chip", text: label, title: text, onclick: () => this.fill(text) })));
  }

  submit() {
    const text = this.input.value.trim();
    if (!text) return;
    this.dictation.cancel();
    this.onSubmit(text);
  }

  /** Relê bases, skills e modos antes de abrir, para o menu mostrar os que existem agora. */
  async openPlus() {
    if (!this.menu.node.hidden && this.menu.anchor === this.plusButton) return this.menu.close();
    const results = await Promise.allSettled([this.knowledge.load(), this.skills.load(), this.modes.load()]);
    for (const { status, reason } of results) if (status === "rejected") log.error("menu incomplete", reason);
    this.showPlus();
  }

  showPlus() {
    const modes = this.modes.list().map((mode) => ({
      label: mode.label, hint: mode.hint, switched: this.modes.isOn(mode.id), onSelect: () => this.toggleMode(mode.id),
    }));
    this.menu.open(this.plusButton, [
      ...modes,
      ...(modes.length ? [{ separator: true }] : []),
      { label: tr("Knowledge bases"), hint: () => this.knowledgeSummary(), submenu: () => this.knowledgeItems() },
      { label: tr("Skills"), hint: () => this.skillSummary(), submenu: () => this.skillItems() },
      { separator: true },
      {
        label: tr("Show details"), hint: tr("Files, model calls and reasoning"),
        checked: this.prefs.get("details", false), onSelect: () => this.setDetails(!this.prefs.get("details", false)),
      },
    ]);
  }

  knowledgeSummary() {
    const total = this.knowledge.list().length;
    if (!total) return tr("None yet");
    const on = this.knowledge.selected().length;
    return on ? tr("{on} of {total} on", { on, total }) : tr("None on · nothing is searched");
  }

  /** Painel ao lado do "+": um toggle por base; ligar e desligar mantém tudo aberto. */
  knowledgeItems() {
    const bases = this.knowledge.list();
    if (!bases.length) return [{ label: tr("Create a knowledge base"), icon: "plus", onSelect: () => this.knowledge.manage() }];
    const selected = this.knowledge.selected();
    return bases.map((base) => {
      const ready = base.files.filter((file) => file.status === "processed").length;
      return {
        label: base.name,
        hint: base.readonly ? tr("Default") : ready ? plural(ready, "{count} file", "{count} files") : tr("No processed files yet"),
        switched: selected.includes(base.id),
        onSelect: () => this.toggleBase(base.id),
      };
    });
  }

  skillSummary() {
    const list = this.skills.list();
    if (!list.length) return tr("None for this agent");
    const on = list.filter((skill) => this.skills.isOn(skill.name)).length;
    return on ? tr("{on} of {total} on", { on, total: list.length }) : tr("All off");
  }

  /** Painel ao lado do "+": um toggle por skill do agente. */
  skillItems() {
    const list = this.skills.list();
    if (!list.length) return [{ title: tr("No skills for this agent") }];
    return list.map((skill) => ({
      label: skill.title, hint: skill.summary,
      switched: this.skills.isOn(skill.name), onSelect: () => this.skills.toggle(skill.name),
    }));
  }

  /** Liga ou desliga um modo para a próxima mensagem. */
  toggleMode(id) {
    this.modes.toggle(id);
    this.renderPicked();
  }

  toggleBase(id) {
    this.knowledge.toggle(id);
    this.renderPicked();
  }

  /** Etiquetas dos modos ligados e das bases marcadas, ao lado do "+"; clicar tira o modo ou a base. */
  renderPicked() {
    const modes = this.modes.chosen().map((mode) => el("button", {
      type: "button", class: "picked-base picked-mode", title: tr("Turn off “{name}”", { name: mode.label }),
      "aria-label": tr("Turn off {name}", { name: mode.label }), onclick: () => this.toggleMode(mode.id),
    }, el("span", { text: mode.label }), el("span", { class: "picked-x", "aria-hidden": "true", text: "×" })));
    this.picked.replaceChildren(...modes, ...this.knowledge.chosen().map((base) => el("button", {
      type: "button", class: "picked-base", title: tr("Remove “{name}” from the chat", { name: base.name }),
      "aria-label": tr("Remove knowledge base {name}", { name: base.name }), onclick: () => this.toggleBase(base.id),
    }, el("span", { text: base.name }), el("span", { class: "picked-x", "aria-hidden": "true", text: "×" }))));
  }

  openModels() {
    const specs = this.models;
    this.menu.open(this.modelButton, [
      { title: tr("Model") },
      ...(specs.length ? [] : [{ title: tr("No models available. Add an API key to the .env file.") }]),
      ...specs.map((spec) => ({
        label: shortModel(spec), hint: spec.includes(":") ? providerName(spec.split(":")[0]) : "",
        checked: spec === this.model, onSelect: () => this.onModel(spec),
      })),
    ]);
  }

  setDetails(on) {
    this.prefs.set("details", on);
    this.applyPreferences();
  }

  applyPreferences() {
    document.body.classList.toggle("show-details", this.prefs.get("details", false));
    document.body.classList.toggle("hide-suggestions", !this.prefs.get("suggestions", true));
  }

  setModels(model, models) {
    this.model = model;
    this.models = models || [];
    const noKeys = !this.models.length;
    this.modelName.textContent = noKeys ? tr("No API key") : shortModel(model);
    this.modelButton.title = noKeys ? tr("No models available. Add an API key to the .env file.") : model ? tr("Change model ({model})", { model: modelName(model) }) : tr("Change model");
  }

  setModelPending(pending) {
    this.modelButton.setAttribute("aria-busy", String(pending));
  }

  setView(view) {
    this.input.placeholder = view === "home" ? tr("How can I help you today?") : tr("Reply…");
  }

  setBusy(busy) {
    this.busy = busy;
    this.sendButton.classList.toggle("busy", busy);
    this.sendButton.setAttribute("aria-label", busy ? tr("Stop the response") : tr("Send message"));
    this.updateSend();
  }

  setDisabled(disabled) {
    try {
      this.input.disabled = disabled;
      this.dictation.setDisabled(disabled);
      this.plusButton.disabled = this.modelButton.disabled = disabled;
      this.updateSend();
    } catch (error) {
      log.error("composer not updated", error);
    }
  }

  updateSend() {
    this.sendButton.disabled = !this.busy && (this.input.disabled || !this.input.value.trim());
  }

  resize() {
    this.input.style.height = "auto";
    this.input.style.height = `${this.input.scrollHeight}px`;
    this.updateSend();
  }

  fill(text) {
    this.input.value = text;
    this.resize();
    this.focus();
  }

  restore(text) {
    if (!this.input.value.trim()) this.fill(text);
  }

  clear() {
    this.dictation.cancel();
    this.input.value = "";
    this.resize();
  }

  focus() {
    this.input.focus({ preventScroll: true });
  }
}
