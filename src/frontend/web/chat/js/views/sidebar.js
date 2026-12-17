import { tr } from "../core/i18n.js";
import { logger } from "../core/log.js";
import { sessionName } from "../core/store.js";
import { byId, el, icon, iconButton } from "../ui/dom.js";

const log = logger("sidebar");
const NARROW = "(max-width: 820px)";

export const folderNames = (sessions) => [...new Set(sessions.map((item) => item.folder).filter(Boolean))]
  .sort((a, b) => a.localeCompare(b));

export function sessionItems(session, { onStar, onRename, onDelete, folders, onMove, onNewFolder }) {
  const targets = () => [
    ...folders().filter((name) => name !== session.folder)
      .map((name) => ({ label: name, icon: "folder", onSelect: () => onMove([session.id], name) })),
    { label: tr("New folder…"), icon: "plus", onSelect: () => onNewFolder([session.id]) },
  ];
  return [
    { label: session.starred ? tr("Unpin") : tr("Pin"), icon: "pin", onSelect: () => onStar(session) },
    { label: tr("Rename"), icon: "pencil", onSelect: () => onRename(session) },
    { label: tr("Move to folder"), icon: "folder", submenu: targets },
    ...(session.folder ? [{ label: tr("Remove from folder"), icon: "x", onSelect: () => onMove([session.id], "") }] : []),
    { separator: true },
    { label: tr("Delete"), icon: "trash", danger: true, onSelect: () => onDelete(session) },
  ];
}

/** Barra laterale: conversazioni fissate e recenti, rail quando è chiusa, cassetto sugli schermi stretti. */
export class Sidebar {
  constructor({ menu, prefs, actions }) {
    Object.assign(this, { menu, prefs, actions });
    this.sessions = [];
    this.current = "";
    this.dragged = null;
    this.app = byId("app");
    this.history = byId("history");
    this.toggleButton = byId("toggleSide");
    this.narrow = window.matchMedia(NARROW);
    this.toggleButton.addEventListener("click", () => this.toggle());
    byId("openSide").addEventListener("click", () => this.app.classList.add("side-open"));
    byId("scrim").addEventListener("click", () => this.closeDrawer());
    byId("newChat").addEventListener("click", () => { this.closeDrawer(); actions.onNew(); });
    byId("searchBtn").addEventListener("click", () => { this.closeDrawer(); actions.onSearch(); });
    this.applicationsButton = byId("appsBtn");
    this.applicationsButton.addEventListener("click", () => { this.closeDrawer(); actions.onApplications(); });
    this.knowledgeButton = byId("knowledgeBtn");
    this.knowledgeButton.addEventListener("click", () => { this.closeDrawer(); actions.onKnowledge(); });
    this.soonButton = byId("soonBtn");
    this.soonButton.addEventListener("click", () => { this.closeDrawer(); actions.onSoon(); });
    this.blogButton = byId("blogBtn");
    this.blogButton.addEventListener("click", () => { this.closeDrawer(); actions.onBlog(); });
    this.history.addEventListener("scroll", () => menu.close(), { passive: true });
    this.narrow.addEventListener("change", () => this.closeDrawer());
    this.setCollapsed(prefs.get("sidebarClosed", false));
  }

  toggle() {
    if (this.narrow.matches) return this.app.classList.toggle("side-open");
    this.setCollapsed(!this.app.classList.contains("collapsed"));
  }

  setCollapsed(collapsed) {
    this.app.classList.toggle("collapsed", collapsed);
    this.prefs.set("sidebarClosed", collapsed);
    const label = collapsed ? tr("Show sidebar") : tr("Close sidebar");
    this.toggleButton.setAttribute("aria-label", label);
    this.toggleButton.title = `${label} (Ctrl+B)`;
  }

  setApplicationsActive(active) {
    if (active) this.applicationsButton.setAttribute("aria-current", "page");
    else this.applicationsButton.removeAttribute("aria-current");
  }

  setKnowledgeActive(active) {
    if (active) this.knowledgeButton.setAttribute("aria-current", "page");
    else this.knowledgeButton.removeAttribute("aria-current");
  }

  setSoonActive(active) {
    if (active) this.soonButton.setAttribute("aria-current", "page");
    else this.soonButton.removeAttribute("aria-current");
  }

  setBlogActive(active) {
    if (active) this.blogButton.setAttribute("aria-current", "page");
    else this.blogButton.removeAttribute("aria-current");
  }

  closeDrawer() {
    this.app.classList.remove("side-open");
  }

  render({ sessions, session: current }) {
    try {
      this.sessions = sessions;
      this.current = current;
      this.dragged = null;
      const starred = sessions.filter((item) => item.starred);
      const recent = sessions.filter((item) => !item.starred && !item.folder);
      const folders = folderNames(sessions);
      const nodes = [
        ...(starred.length ? [this.section(tr("Pinned"), starred.map((item) => this.row(item)))] : []),
        ...(folders.length ? [this.section(tr("Folders"), folders.map((name) => this.folder(name)), this.foldersToggle(folders))] : []),
        ...(recent.length || folders.length ? [this.recent(recent)] : []),
      ];
      this.history.replaceChildren(...(nodes.length ? nodes : [el("p", { class: "side-empty", text: tr("No conversations") })]));
    } catch (error) {
      log.error("list not rendered", error);
    }
  }

  section(title, nodes, action = null) {
    const heading = action
      ? el("div", { class: "side-heading-row" }, el("h2", { class: "side-heading", text: title }), action)
      : el("h2", { class: "side-heading", text: title });
    return el("div", { class: "side-section" }, heading, ...nodes);
  }

  /** Botão do cabeçalho "Folders": fecha todas as pastas e, depois, volta a abri-las. */
  foldersToggle(folders) {
    const allClosed = folders.every((name) => this.closedFolders().includes(name));
    const label = allClosed ? tr("Expand all folders") : tr("Collapse all folders");
    return iconButton(allClosed ? "expand-all" : "collapse-all", label, "icon-btn side-heading-action", () => {
      this.prefs.set("closedFolders", allClosed ? [] : [...folders]);
      this.render({ sessions: this.sessions, session: this.current });
    });
  }

  /** La sezione delle chat sciolte accetta il rilascio di una chat che sta in una cartella. */
  recent(sessions) {
    const rows = sessions.map((item) => this.row(item));
    const node = this.section(tr("Recent"), rows.length ? rows : [el("p", { class: "side-empty", text: tr("Drag a chat here to take it out of its folder") })]);
    this.dropTarget(node, (source) => Boolean(source.folder), (source) => this.actions.onMove([source.id], ""));
    return node;
  }

  folder(name) {
    const sessions = this.sessions.filter((item) => item.folder === name);
    const open = !this.closedFolders().includes(name);
    const head = el("button", {
      type: "button", class: "chat-link folder-link", title: name, "aria-expanded": String(open),
      onclick: () => this.setFolderOpen(name, !open),
    }, icon("chevron", "icon-sm folder-chevron"), icon("folder", "icon-sm"), el("span", { class: "folder-name", text: name }));
    const row = el("div", { class: "chat-row" }, head);
    this.attachMenu(row, name, () => this.folderItems(name, sessions));
    const node = el("div", { class: "folder" }, row,
      open && el("div", { class: "folder-chats" }, ...sessions.map((item) => this.row(item))));
    this.dropTarget(node, (source) => source.folder !== name, (source) => this.actions.onMove([source.id], name));
    return node;
  }

  folderItems(name, sessions) {
    const ids = sessions.map((item) => item.id);
    return [
      { label: tr("Rename folder"), icon: "pencil", onSelect: () => this.actions.onRenameFolder(name, ids) },
      { label: tr("Ungroup chats"), icon: "x", onSelect: () => this.actions.onMove(ids, "") },
    ];
  }

  closedFolders() {
    return this.prefs.get("closedFolders", []);
  }

  setFolderOpen(name, open) {
    const others = this.closedFolders().filter((item) => item !== name);
    this.prefs.set("closedFolders", open ? others : [...others, name]);
    this.render({ sessions: this.sessions, session: this.current });
  }

  openFolder(name) {
    if (this.closedFolders().includes(name)) this.setFolderOpen(name, true);
  }

  row(session) {
    const name = sessionName(session);
    const current = session.id === this.current;
    const row = el("div", { class: current ? "chat-row current" : "chat-row", draggable: session.example ? undefined : "true" });
    const link = el("button", {
      type: "button", class: "chat-link", text: name, title: name,
      "aria-current": current ? "page" : undefined,
      onclick: () => { this.closeDrawer(); this.actions.onSelect(session.id); },
    });
    row.append(link);
    if (session.example) return row;   // conversa de exemplo: só leitura, sem menu nem arrastar
    this.attachMenu(row, name, () => sessionItems(session, this.actions));
    this.dragSource(row, session);
    // Su una chat in cartella il rilascio sale alla cartella; su una chat sciolta ne crea una nuova.
    if (!session.folder) {
      this.dropTarget(row, (source) => source.id !== session.id,
        (source) => this.actions.onNewFolder([session.id, source.id]));
    }
    return row;
  }

  attachMenu(row, name, items) {
    const open = (anchor) => {
      row.classList.add("menu-open");
      this.menu.open(anchor, items(), { onClose: () => row.classList.remove("menu-open") });
    };
    const more = iconButton("dots", tr("More options for {name}", { name }), "icon-btn chat-more", () => open(more));
    more.setAttribute("aria-haspopup", "menu");
    row.addEventListener("contextmenu", (event) => {
      event.preventDefault();
      this.menu.close();
      open({ x: event.clientX, y: event.clientY });
    });
    row.append(more);
  }

  dragSource(row, session) {
    row.addEventListener("dragstart", (event) => {
      this.menu.close();
      this.dragged = session;
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", sessionName(session));
      row.classList.add("dragging");
    });
    row.addEventListener("dragend", () => {
      this.dragged = null;
      row.classList.remove("dragging");
      for (const node of this.history.querySelectorAll(".drop")) node.classList.remove("drop");
    });
  }

  /** Il bersaglio più interno che accetta la chat trascinata si prende il rilascio. */
  dropTarget(node, accepts, onDrop) {
    const takes = () => Boolean(this.dragged) && accepts(this.dragged);
    node.addEventListener("dragover", (event) => {
      if (!takes()) return;
      event.preventDefault();
      event.stopPropagation();
      for (const other of this.history.querySelectorAll(".drop")) if (other !== node) other.classList.remove("drop");
      node.classList.add("drop");
    });
    node.addEventListener("dragleave", (event) => {
      if (!node.contains(event.relatedTarget)) node.classList.remove("drop");
    });
    node.addEventListener("drop", (event) => {
      if (!takes()) return;
      event.preventDefault();
      event.stopPropagation();
      node.classList.remove("drop");
      onDrop(this.dragged);
    });
  }
}
