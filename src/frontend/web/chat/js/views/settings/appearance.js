import { LANGUAGES, language, tr } from "../../core/i18n.js";
import { logger } from "../../core/log.js";
import { FONTS, SIZES, THEMES } from "../../core/theme.js";
import { choices, group, row, segmented } from "../../ui/controls.js";
import { el } from "../../ui/dom.js";

const log = logger("settings-appearance");

const themePreview = (mode) => el("span", { class: `theme-preview ${mode}`, "aria-hidden": "true" },
  el("i"), el("i"), el("i"));
const fontPreview = (font) => el("span", { class: `font-preview ${font}`, "aria-hidden": "true", text: "Aa" });

/** Lingua, tema, carattere e dimensione del testo, con un esempio che cambia subito. Cambiare lingua ricarica la pagina. */
export class AppearanceSection {
  constructor({ appearance, prefs }) {
    this.appearance = appearance;
    this.prefs = prefs;
  }

  changeLanguage(code) {
    if (code === language()) return;
    this.prefs.set("language", code);
    location.reload();
  }

  render(container) {
    try {
      const pick = (name) => (value) => this.appearance.set(name, value);
      container.append(
        group(tr("Language"),
          row(tr("Interface language"), tr("Menus, buttons and messages. The page reloads to apply it."),
            segmented(tr("Interface language"), LANGUAGES, language(), (code) => this.changeLanguage(code)))),
        group(tr("Theme"), choices(tr("Theme"), THEMES, this.appearance.get("theme"), themePreview, pick("theme"))),
        group(tr("Response font"), choices(tr("Response font"), FONTS, this.appearance.get("font"), fontPreview, pick("font"))),
        group(tr("Reading"),
          row(tr("Text size"), tr("Applies to messages and responses."),
            segmented(tr("Text size"), SIZES, this.appearance.get("size"), pick("size"))),
          el("div", { class: "set-sample" },
            el("div", { class: "bubble", text: tr("What are subagents?") }),
            el("div", { class: "answer" }, el("p", { text: tr("They are agents the main agent hands a specific task to, each with its own tools.") })))));
    } catch (error) {
      log.error("section not rendered", error);
    }
  }
}
