/* menu do celular: fecha ao escolher um link, ao tocar fora ou com Esc */
(() => {
  const menu = document.getElementById("menu");
  if (!menu) return;
  const close = () => { menu.open = false; };
  menu.addEventListener("click", (e) => { if (e.target.closest("nav a")) close(); });
  document.addEventListener("click", (e) => { if (menu.open && !menu.contains(e.target)) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  matchMedia("(min-width:921px)").addEventListener("change", close);
})();
