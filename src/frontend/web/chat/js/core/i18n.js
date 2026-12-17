import PT from "../i18n/pt.js";
import IT from "../i18n/it.js";

/**
 * Idioma da interface. O texto em inglês do código é a chave; `js/i18n/<idioma>.js` traz a tradução.
 * Texto sem tradução fica em inglês. A escolha mora nas preferências (`deep-agents:language`) e vale
 * a partir do próximo carregamento da página: trocar de idioma recarrega, então nenhuma view precisa
 * se redesenhar sozinha. `tests/test_web_i18n.py` confere que toda chave usada tem tradução.
 */

export const LANGUAGES = [["en", "English"], ["pt", "Português"], ["it", "Italiano"]];
const LOCALES = { en: "en-US", pt: "pt-BR", it: "it-IT" };
const TEXTS = { pt: PT, it: IT };
const STORAGE_KEY = "deep-agents:language";

function saved() {
  try {
    const value = JSON.parse(globalThis.localStorage?.getItem(STORAGE_KEY) ?? "null");
    return value in LOCALES ? value : "en";
  } catch (error) {
    console.error("[deep-agents:i18n] language not readable", error);
    return "en";
  }
}

const current = saved();

export const language = () => current;
export const locale = () => LOCALES[current];

/** Traduz `text`; `{nome}` é trocado por `params.nome` depois da tradução. */
export function tr(text, params) {
  const translated = (current === "en" ? text : TEXTS[current][text]) ?? text;
  if (!params) return translated;
  return translated.replace(/\{(\w+)\}/g, (match, name) => (name in params ? String(params[name]) : match));
}

/**
 * Traduz um texto que veio do servidor (catálogos em inglês: aplicações, agentes, base padrão).
 * As chaves saem dos catálogos Python (`data_keys` em src/frontend/web/i18n.py), não do JS;
 * texto sem tradução, como o que o usuário escreveu, volta igual.
 */
export const trData = (text) => (typeof text === "string" && text ? tr(text) : text);

/** Escolhe entre singular e plural do inglês e traduz: `plural(n, "{count} file", "{count} files")`. */
export const plural = (count, one, many, params = {}) => tr(count === 1 ? one : many, { count, ...params });

const SKIP = "script,style,svg,code,pre,kbd";
const ATTRIBUTES = ["aria-label", "title", "placeholder", "alt"];

/** Traduz os textos fixos do `index.html` (nós de texto e atributos) uma vez, na abertura. */
export function translateDocument(root = document.body) {
  document.documentElement.lang = current === "pt" ? "pt-BR" : current;
  if (current === "en") return;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const match = node.nodeValue.match(/^(\s*)([\s\S]*?)(\s*)$/);
    if (!match[2] || node.parentElement.closest(SKIP)) continue;
    node.nodeValue = match[1] + tr(match[2].replace(/\s+/g, " ")) + match[3];
  }
  for (const name of ATTRIBUTES) {
    for (const node of root.querySelectorAll(`[${name}]`)) {
      const value = node.getAttribute(name);
      if (value) node.setAttribute(name, tr(value));
    }
  }
}
