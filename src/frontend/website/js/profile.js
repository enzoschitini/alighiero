/* popup do perfil: abre pela foto do cabeçalho; fecha no X, fora do cartão ou com Esc */
(() => {
  const box = document.getElementById("profile");
  const open = document.getElementById("profile-open");
  if (!box || !open) return;
  const show = (on) => {
    box.hidden = !on;
    document.body.style.overflow = on ? "hidden" : "";
    (on ? document.getElementById("profile-close") : open).focus();
  };
  open.addEventListener("click", () => show(true));
  document.getElementById("profile-close").addEventListener("click", () => show(false));
  box.addEventListener("click", (e) => { if (e.target === box) show(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !box.hidden) show(false); });
})();
