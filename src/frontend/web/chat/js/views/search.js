import { locale, tr } from "../core/i18n.js";
import { logger } from "../core/log.js";
import { sessionName } from "../core/store.js";
import { byId, el } from "../ui/dom.js";

const log = logger("search");

const fold = (text) => String(text).normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

function shortDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleDateString(locale(), { day: "numeric", month: "short" });
}

const DELAY_MS = 200;

/** Ricerca per titolo e messaggi. `find` chiede al server; `open` riceve le conversazioni; `onSelect` l'id scelto. */
export class SearchDialog {
  constructor({ find, onSelect }) {
    this.find = find;
    this.onSelect = onSelect;
    this.snippets = new Map();
    this.timer = 0;
    this.ticket = 0;
    this.node = byId("searchDialog");
    this.input = byId("searchInput");
    this.results = byId("searchResults");
    this.sessions = [];
    this.matches = [];
    this.index = 0;
    this.input.addEventListener("input", () => this.filter());
    this.input.addEventListener("keydown", (event) => this.onKey(event));
    this.node.addEventListener("click", (event) => { if (event.target === this.node) this.close(); });
  }

  get isOpen() {
    return this.node.open;
  }

  open(sessions) {
    try {
      this.sessions = sessions;
      this.input.value = "";
      this.filter();
      this.node.showModal();
      this.input.focus();
    } catch (error) {
      log.error("search not opened", error);
    }
  }

  close() {
    if (this.node.open) this.node.close();
  }

  filter() {
    try {
      const query = this.input.value.trim();
      const ticket = ++this.ticket;
      clearTimeout(this.timer);
      this.snippets = new Map();
      this.show(this.sessions.filter((session) => !query || fold(sessionName(session)).includes(fold(query))));
      if (query) this.timer = setTimeout(() => this.searchMessages(query, ticket), DELAY_MS);
    } catch (error) {
      log.error("filter failed", error);
    }
  }

  async searchMessages(query, ticket) {
    try {
      const results = await this.find(query);
      if (ticket !== this.ticket) return;
      this.snippets = new Map(results.map((result) => [result.id, result.snippet]));
      this.show(this.sessions.filter((session) => this.snippets.has(session.id)));
    } catch (error) {
      log.error("message search failed", error);
    }
  }

  show(matches) {
    const selected = this.matches[this.index]?.id;
    this.matches = matches;
    this.index = Math.max(matches.findIndex((session) => session.id === selected), 0);
    this.render();
  }

  render() {
    if (!this.matches.length) {
      this.results.replaceChildren(el("p", { class: "search-empty", text: tr("No conversations match your search.") }));
      return;
    }
    this.results.replaceChildren(...this.matches.map((session, position) => el("button", {
      type: "button", class: "search-result", role: "option", "aria-selected": String(position === this.index),
      onclick: () => this.choose(position), onpointermove: () => this.highlight(position),
    },
    el("span", { class: "search-result-text" },
      el("span", { class: "search-result-title", text: sessionName(session) }),
      this.snippets.get(session.id) ? el("span", { class: "search-result-snippet", text: this.snippets.get(session.id) }) : ""),
    el("span", { class: "search-result-date", text: shortDate(session.updated_at) }))));
  }

  highlight(position) {
    this.index = position;
    [...this.results.children].forEach((node, i) => node.setAttribute("aria-selected", String(i === position)));
    this.results.children[position]?.scrollIntoView({ block: "nearest" });
  }

  choose(position) {
    const session = this.matches[position];
    if (!session) return;
    this.close();
    this.onSelect(session.id);
  }

  onKey(event) {
    if (event.key === "Enter") {
      event.preventDefault();
      this.choose(this.index);
    } else if ((event.key === "ArrowDown" || event.key === "ArrowUp") && this.matches.length) {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      this.highlight((this.index + step + this.matches.length) % this.matches.length);
    }
  }
}
