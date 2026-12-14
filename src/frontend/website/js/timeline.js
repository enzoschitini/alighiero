/* Linha do tempo do "Run": a rolagem puxa uma faísca pela linha e cada passo acende quando ela chega.
   Vale nos dois sentidos. Sem JS ou com movimento reduzido, tudo já aparece aceso. */
(() => {
  const box = document.querySelector(".timeline");
  if (!box) return;
  const steps = [...box.querySelectorAll("li")];
  const nodes = [...box.querySelectorAll(".tl-node")];
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const vertical = matchMedia("(max-width:920px)");
  const RATE = 0.75; // quanto da linha a faísca anda por segundo, no máximo
  let at = 0, frame = 0, last = 0;

  const centre = (node) => {
    const rect = node.getBoundingClientRect();
    return rect.top + rect.height / 2;
  };

  function target() {
    const vh = window.innerHeight;
    const first = centre(nodes[0]);
    if (!vertical.matches) return (vh * 0.9 - first) / (vh * 0.42);
    const length = centre(nodes[nodes.length - 1]) - first;
    box.style.setProperty("--len", `${length}px`);
    return (vh * 0.72 - first) / length;
  }

  function paint() {
    box.style.setProperty("--t", at.toFixed(4));
    box.classList.toggle("running", at > 0.005 && at < 0.995);
    steps.forEach((step, i) => step.classList.toggle("on", at > 0.01 && at >= i / (steps.length - 1) - 0.005));
  }

  function tick(now) {
    frame = 0;
    if (!box.offsetParent) return; // o blog está aberto
    const goal = still.matches ? 1 : Math.min(1, Math.max(0, target()));
    const move = RATE * Math.min(0.05, (now - last) / 1000);
    last = now;
    const gap = goal - at;
    if (Math.abs(gap) > 0.001) box.classList.toggle("back", gap < 0);
    at = still.matches || Math.abs(gap) <= move ? goal : at + Math.sign(gap) * move;
    paint();
    if (at !== goal) frame = requestAnimationFrame(tick);
  }

  function kick() {
    if (frame) return;
    last = performance.now();
    frame = requestAnimationFrame(tick);
  }

  box.classList.add("live");
  window.addEventListener("scroll", kick, { passive: true });
  window.addEventListener("resize", kick);
  still.addEventListener("change", kick);
  new ResizeObserver(kick).observe(document.body);
  kick();
})();
