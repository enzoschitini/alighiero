/* Luz que segue o mouse, com pequenas faíscas cintilando em volta. Só com mouse de verdade
   e sem movimento reduzido. O desenho para quando o cursor sai da janela. */
(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!matchMedia("(hover: hover) and (pointer: fine)").matches) return;

  const TINT = "230,126,87"; // o laranja da logo
  const LEAF = "156,192,74"; // o verde dos louros, em parte das faíscas
  const RADIUS = 62, CELL = 9;
  const canvas = document.createElement("canvas");
  canvas.className = "glow-layer";
  canvas.setAttribute("aria-hidden", "true");
  document.body.appendChild(canvas);
  const g = canvas.getContext("2d");

  let width = 0, height = 0, frame = 0, last = 0;
  let tx = 0, ty = 0, x = 0, y = 0, vx = 0, vy = 0;
  let inside = false, fade = 0;

  function fit() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    width = document.documentElement.clientWidth;
    height = window.innerHeight;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  // número "aleatório" fixo por célula: cada faísca nasce sempre no mesmo lugar da grade
  const hash = (a, b) => {
    const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
    return s - Math.floor(s);
  };

  function radial(px, py, radius, stops) {
    const gradient = g.createRadialGradient(px, py, 0, px, py, radius);
    stops.forEach(([at, color]) => gradient.addColorStop(at, color));
    g.fillStyle = gradient;
    g.fillRect(px - radius, py - radius, radius * 2, radius * 2);
  }

  function draw(now) {
    frame = 0;
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    // mola: a luz chega com um leve atraso em vez de colar no cursor
    vx += (120 * (tx - x) - 19 * vx) * dt;
    vy += (120 * (ty - y) - 19 * vy) * dt;
    x += vx * dt;
    y += vy * dt;
    fade += ((inside ? 1 : 0) - fade) * Math.min(1, dt * 6);

    g.clearRect(0, 0, width, height);
    if (!inside && fade < 0.01) return;

    radial(x, y, 120, [[0, `rgba(${TINT},${0.32 * fade})`], [0.4, `rgba(${TINT},${0.13 * fade})`], [1, `rgba(${TINT},0)`]]);

    const t = now / 1000;
    const drift = t * 14; // as faíscas sobem devagar
    for (let i = Math.floor((x - RADIUS) / CELL); i <= (x + RADIUS) / CELL; i++) {
      for (let j = Math.floor((y - RADIUS + drift) / CELL); j <= (y + RADIUS + drift) / CELL; j++) {
        if (hash(i + 8.8, j + 8.8) < 0.92) continue;
        const px = (i + 0.2 + 0.6 * hash(i + 5.1, j + 5.1)) * CELL;
        const py = (j + 0.2 + 0.6 * hash(i + 2.3, j + 2.3)) * CELL - drift;
        const distance = Math.hypot(px - x, py - y);
        const twinkle = 0.5 + 0.5 * Math.sin(t * 5 + hash(i + 3.7, j + 3.7) * 6.283);
        const alpha = Math.min(1, Math.exp(-(distance * distance) / (RADIUS * RADIUS)) * twinkle * 1.3 * fade);
        if (alpha < 0.03) continue;
        const spark = hash(i + 6.4, j + 6.4) < 0.3 ? LEAF : TINT;
        radial(px, py, 1.8 + 1.8 * twinkle, [[0, `rgba(255,255,255,${alpha * 0.85})`], [0.35, `rgba(${spark},${alpha * 0.75})`], [1, `rgba(${spark},0)`]]);
      }
    }
    frame = requestAnimationFrame(draw);
  }

  function kick() {
    if (frame) return;
    last = performance.now();
    frame = requestAnimationFrame(draw);
  }

  const leave = () => { inside = false; };

  window.addEventListener("pointermove", (event) => {
    if (event.pointerType !== "mouse") return;
    tx = event.clientX;
    ty = event.clientY;
    if (!inside && fade < 0.01) { x = tx; y = ty; vx = vy = 0; }
    inside = true;
    kick();
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", leave);
  window.addEventListener("blur", leave);
  window.addEventListener("resize", fit);
  fit();
})();
