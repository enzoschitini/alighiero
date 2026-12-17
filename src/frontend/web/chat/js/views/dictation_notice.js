import { tr } from "../core/i18n.js";
import { logger } from "../core/log.js";
import { el } from "../ui/dom.js";

const log = logger("dictation-notice");
const SEEN_KEY = "deep-agents:dictation-beta-seen";

/**
 * Aviso de que o ditado está em beta, antes do primeiro uso. Recebe o `<dialog>` (`node`).
 * `accept()` devolve se o ditado pode começar; como a janela de boas-vindas, aparece uma vez por aba.
 */
export class DictationNotice {
  constructor({ node }) {
    this.node = node;
  }

  accept() {
    if (this.seen()) return Promise.resolve(true);
    return new Promise((resolve) => {
      try {
        this.node.replaceChildren(this.render());
        this.node.returnValue = "";
        this.node.onclose = () => {
          this.markSeen();
          resolve(this.node.returnValue === "start");
        };
        this.node.onclick = (event) => { if (event.target === this.node) this.node.close(); };
        this.node.showModal();
        this.node.querySelector(".welcome")?.focus();  // como nas boas-vindas: sem anel ao abrir
      } catch (error) {
        log.error("dictation notice not opened", error);
        resolve(true);
      }
    });
  }

  seen() {
    try {
      return sessionStorage.getItem(SEEN_KEY) !== null;
    } catch (error) {
      log.error("sessionStorage unavailable", error);
      return false;
    }
  }

  markSeen() {
    try {
      sessionStorage.setItem(SEEN_KEY, "1");
    } catch (error) {
      log.error("notice not recorded", error);
    }
  }

  /** Mesmo molde da janela de boas-vindas (`styles/welcome.css`): imagem, texto e duas ações. */
  render() {
    return el("div", { class: "welcome", tabindex: "-1" },
      el("div", { class: "welcome-hero" },
        el("img", { src: "assets/dictation.jpg", alt: tr("An eye looking out between embroidered flowers"), width: "1120", height: "466" }),
      ),
      el("div", { class: "welcome-body" },
        el("p", {}, el("span", { class: "beta-tag", text: tr("Beta") })),
        el("h2", { id: "dictationDialogTitle", text: tr("Speak, and we write it down") }),
        el("p", {
          class: "welcome-lead",
          text: tr("Voice dictation already works, and we are still improving it. Your words appear each time you pause, so give them a quick read before sending."),
        }),
        el("p", { class: "beta-privacy", text: tr("Your audio is sent to an external service (Groq or OpenAI) to be turned into text.") }),
      ),
      el("div", { class: "welcome-actions" },
        el("button", { type: "button", class: "welcome-btn", text: tr("Not now"), onclick: () => this.node.close() }),
        el("button", { type: "button", class: "welcome-btn welcome-start", text: tr("Start dictating"), onclick: () => this.node.close("start") }),
      ),
    );
  }
}
