import { language } from "../core/i18n.js";
import { logger } from "../core/log.js";
import { byId, el } from "../ui/dom.js";

const log = logger("example-chat");
const FOLDER = "examples/boticario-christmas/";
const LANGUAGES = new Set(["en", "pt", "it"]);

export const EXAMPLE_ID = "example:boticario-christmas";

/** Conversa de exemplo da sidebar: dado mockado em `examples/` (um JSON por idioma), só para leitura.
 *  Não passa pelo servidor: não é uma sessão salva, não aceita mensagens e não tem menu. Os anexos são lidos
 *  da mesma pasta (`file.url`). O mesmo JSON serve à landing page. */
export class ExampleChat {
  constructor({ conversation }) {
    this.conversation = conversation;
    this.data = null;
    this.isOpen = false;
    this.notice = el("p", { class: "example-notice", role: "note", hidden: true });
    byId("form").before(this.notice);
  }

  async load() {
    try {
      const folder = new URL(`${FOLDER}${LANGUAGES.has(language()) ? language() : "en"}/`, location.href);
      const response = await fetch(new URL("conversation.json", folder));
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      for (const message of data.messages) {
        for (const file of message.attachments ?? []) file.url = new URL(file.file, folder).pathname;
      }
      this.data = data;
      this.notice.textContent = data.notice;
    } catch (error) {
      log.error("example conversation not loaded", error);
    }
  }

  /** A linha da sidebar, no formato das sessões do servidor. */
  session() {
    if (!this.data) return null;
    return { id: EXAMPLE_ID, title: this.data.title, preview: "", count: this.data.messages.length, updated_at: "",
      starred: true, folder: "", example: true };
  }

  open() {
    if (!this.data) return;
    this.isOpen = true;
    byId("main").dataset.example = "";
    this.notice.hidden = false;
    this.conversation.showMessages(this.data.messages);
    this.conversation.clearTurnActions();   // sem "editar" e "refazer": a conversa não continua
  }

  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    delete byId("main").dataset.example;
    this.notice.hidden = true;
  }
}
