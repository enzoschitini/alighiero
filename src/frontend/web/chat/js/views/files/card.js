import { bytes } from "../../core/format.js";
import { tr } from "../../core/i18n.js";
import { el, icon } from "../../ui/dom.js";

export const extension = (file) => String(file.name || "").split(".").pop().toUpperCase();

// `file.url`: anexo estático, sem servidor (a conversa de exemplo).
export const downloadUrl = (file) => file.url ?? `/api/files/${encodeURIComponent(file.id)}?download=1`;

export function fileCard(file, onOpen) {
  const open = el("button", {
    type: "button", class: "file-open", "aria-label": tr("Open {name}", { name: file.name }), onclick: () => onOpen?.(file),
  },
  el("span", { class: "file-badge" }, icon("file")),
  el("span", { class: "file-info" },
    el("span", { class: "file-name", text: file.name }),
    el("span", { class: "file-meta", text: `${extension(file)} · ${bytes(file.size)}` })));
  const download = el("a", {
    class: "icon-btn file-download", href: downloadUrl(file), download: file.name,
    "aria-label": tr("Download {name}", { name: file.name }), title: tr("Download"),
  }, icon("download"));
  return el("div", { class: "file-card", "data-id": file.id }, open, download);
}
