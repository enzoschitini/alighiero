import { tr } from "../../core/i18n.js";
import { logger } from "../../core/log.js";
import { group, row } from "../../ui/controls.js";
import { el } from "../../ui/dom.js";

const log = logger("settings-data");

/** Conversazioni salvate (esporta, elimina) e preferenze di questo browser. */
export class DataSection {
  constructor({ store, actions }) {
    Object.assign(this, { store, actions });
  }

  render(container) {
    try {
      this.total = el("span", { class: "set-value" });
      this.exportLink = el("a", { class: "btn", href: "/api/export", download: "alighiero-chat.json", text: tr("Export") });
      this.deleteButton = el("button", {
        type: "button", class: "btn btn-outline-danger", text: tr("Delete all"), onclick: () => this.actions.removeAll(),
      });
      container.append(
        group(tr("Conversations"),
          row(tr("Saved chats"), tr("In local_database/, shared with the CLI."), this.total),
          row(tr("Export chats"), tr("A JSON file with all conversations and messages."), this.exportLink),
          row(tr("Delete all chats"), tr("Including from the CLI. This can't be undone."), this.deleteButton)),
        group(tr("This browser"),
          row(tr("Reset preferences"), tr("Name, photo, instructions, appearance and language go back to their defaults. Your chats are kept."),
            el("button", { type: "button", class: "btn", text: tr("Reset"), onclick: () => this.actions.resetPreferences() }))));
      this.update(this.store.state, this.store.busy);
    } catch (error) {
      log.error("section not rendered", error);
    }
  }

  update(state, busy) {
    const total = state.sessions.length;
    this.total.textContent = String(total);
    this.exportLink.toggleAttribute("aria-disabled", !total);
    this.deleteButton.disabled = busy || !total;
  }
}
