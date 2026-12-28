/* Simulação das telas do app na abertura da página: cada aba é uma cena que se desenha e se
   encena sozinha. Nada aqui é clicável; os "cliques" são de um cursor falso.
   Classes com prefixo `x-`, para não casar com os seletores de reveal.js e de site.css. */
const Sim = (() => {
  const MARK = new URL("../../web/chat/icon.svg", document.currentScript.src).href;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const STOP = Symbol("stop");
  let screen, stage, run = 0, paused = false, visible = true;

  /* ───────── Peças ───────── */
  const ICONS = {
    plus: "M12 5v14M5 12h14",
    search: "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14M20 20l-4-4",
    apps: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    blog: "M5 4h14v16H5zM8 9h8M8 13h8M8 17h5",
    db: "M5 6c0-4 14-4 14 0s-14 4-14 0v12c0 4 14 4 14 0V6M5 12c0 4 14 4 14 0",
    bot: "M6 9h12v10H6zM12 9V5M9.500 13v2M14.500 13v2",
    globe: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M3 12h18M12 3c3.500 4 3.500 14 0 18c-3.500-4-3.500-14 0-18",
    bolt: "M13 3L5 14h6l-1 7 9-12h-6z",
    wrench: "M15 4a5 5 0 0 0-5 7l-6 6 3 3 6-6a5 5 0 0 0 7-5l-3 3-3-3 3-3z",
    grid: "M4 4h7v7H4zM13 4h7v4h-7zM13 11h7v9h-7zM4 14h7v6H4z",
    list: "M9 6h11M9 12h11M9 18h11M4 6h1M4 12h1M4 18h1",
    chat: "M4 5h16v11H10l-4 4v-4H4z",
    layers: "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5",
    up: "M12 19V5M6 11l6-6 6 6",
    file: "M7 3h7l4 4v14H7zM14 3v4h4",
    spark: "M11 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2z",
    down: "M12 4v11M7 11l5 5 5-5M5 20h14",
    trash: "M5 7h14M10 4h4M7 7l1 13h8l1-13",
    check: "M5 12l5 5 9-10",
    mic: "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6",
    chevron: "M7 10l5 5 5-5",
    info: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M12 11v6M12 7.500v.1",
    copy: "M9 9h11v11H9zM5 15H4V4h11v1",
    retry: "M20 11a8 8 0 1 0-2 6M20 5v6h-6",
    braces: "M9 4C6 4 7 9 5 12c2 3 1 8 4 8M15 4c3 0 2 5 4 8-2 3-1 8-4 8",
    image: "M4 5h16v14H4zM8 10h1M4 17l5-4 4 3 3-2 4 3",
  };
  const icon = (name) => `<svg class="x-i" viewBox="0 0 24 24"><path d="${ICONS[name]}"/></svg>`;

  const CHAT_NAV = [["plus", "New"], ["search", "Search"], ["apps", "Applications"], ["blog", "Blog"], ["db", "Knowledge"], ["spark", "Coming soon"]];
  const TRACE_NAV = [["grid", "Overview"], ["list", "Traces", 26], ["chat", "Sessions", 4], ["layers", "Prompts", 3], ["db", "Data"]];
  const side = (items, active, { badge = "", foot, recent = "" }) => `
    <div class="x-side">
      <div class="x-brand"><img src="${MARK}" alt="">Alighiero${badge && `<small>${badge}</small>`}</div>
      ${items.map(([glyph, label, count]) => `<div class="x-nav${label === active ? " x-on" : ""}${label === "New" ? " x-new" : ""}${label === "Coming soon" ? " x-soon" : ""}">${icon(glyph)}<span>${label}</span>${count ? `<small>${count}</small>` : ""}</div>`).join("")}
      ${recent}
      <div class="x-foot"><i>A</i><p>${foot}</p></div>
    </div>`;
  const chatSide = (active, recent) => side(CHAT_NAV, active, { recent, foot: "<b>Your profile</b>Only on this computer" });
  const traceSide = (active) => side(TRACE_NAV, active, { badge: "Tracing", foot: "<b>26 runs · 4 sessions</b>local_database\\tracing" });
  const shell = (aside, main) => `${aside}<div class="x-main">${main}</div><div class="x-cursor"><svg viewBox="0 0 24 24"><path d="M5 3l14 9-6.500 1.200L9 20z"/></svg></div>`;

  /* ───────── Motor: esperar, digitar, contar, mover o cursor ───────── */
  function wait(ms, mine) {
    return new Promise((resolve, reject) => {
      if (mine !== run) return reject(STOP);
      if (still.matches) return resolve();
      let left = ms;
      const tick = () => {
        if (mine !== run) return reject(STOP);
        if (!paused && visible && !document.hidden) left -= 40;
        if (left <= 0) return resolve();
        setTimeout(tick, 40);
      };
      setTimeout(tick, Math.min(ms, 40));
    });
  }

  function director(mine) {
    const one = (selector) => stage.querySelector(selector);
    const all = (selector) => [...stage.querySelectorAll(selector)];
    const pause = (ms) => wait(ms, mine);
    const d = {
      one, all, pause,
      show: (selector) => all(selector).forEach((node) => node.classList.remove("x-off", "x-gone")),
      hide: (selector) => all(selector).forEach((node) => node.classList.add("x-gone")),
      text: (selector, value) => { one(selector).textContent = value; },
      mark: (selector, name, on = true) => all(selector).forEach((node) => node.classList.toggle(name, on)),
      async reveal(selector, gap = 180) {
        for (const node of all(selector)) {
          node.classList.remove("x-off", "x-gone");
          await pause(gap);
        }
      },
      async type(selector, value, speed = 45) {
        const node = one(selector);
        node.classList.add("x-typing");
        for (let i = 1; i <= value.length; i += 1) {
          node.textContent = value.slice(0, i);
          if (!still.matches) await pause(speed);
        }
        node.classList.remove("x-typing");
      },
      /** Resposta aparecendo palavra por palavra, como no streaming do chat. */
      async stream(selector, speed = 55) {
        const node = one(selector);
        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
        const texts = [];
        while (walker.nextNode()) if (walker.currentNode.nodeValue.trim()) texts.push(walker.currentNode);
        const words = texts.flatMap((text) => {
          const spans = text.nodeValue.split(/(?<=\s)/).map((word) => el("span", { className: "x-unsaid", textContent: word }));
          text.replaceWith(...spans);
          return spans;
        });
        node.classList.remove("x-off", "x-gone");
        for (const word of words) {
          word.classList.remove("x-unsaid");
          if (!still.matches) await pause(speed);
        }
      },
      /** Sobe os números de todos os `[data-to]` dentro de `selector` ao mesmo tempo. */
      async count(selector, ms = 900) {
        const nodes = all(`${selector} [data-to]`);
        const steps = still.matches ? 1 : Math.round(ms / 40);
        for (let step = 1; step <= steps; step += 1) {
          const ease = 1 - (1 - step / steps) ** 3;
          for (const node of nodes) {
            const { to, digits = 0, pre = "", post = "" } = node.dataset;
            node.textContent = pre + (Number(to) * ease).toFixed(Number(digits)) + post;
          }
          await pause(40);
        }
      },
      async point(selector) {
        const target = one(selector);
        let x = Math.min(target.offsetWidth / 2, 90), y = target.offsetHeight / 2;
        for (let node = target; node && node !== stage; node = node.offsetParent) {
          x += node.offsetLeft;
          y += node.offsetTop;
        }
        const cursor = one(".x-cursor");
        cursor.style.translate = `${x}px ${y}px`;
        cursor.classList.add("x-there");
        await pause(750);
      },
      async click(selector) {
        await d.point(selector);
        const cursor = one(".x-cursor");
        cursor.classList.add("x-press");
        one(selector).classList.add("x-pressed");
        await pause(220);
        cursor.classList.remove("x-press");
        one(selector).classList.remove("x-pressed");
      },
    };
    return d;
  }

  /* ───────── Cena 1: chat ───────── */
  // [pesquisador, ângulo, busca, duração mostrada em segundos]
  const ANGLES = [
    ["LangGraph: control and reliability", "langgraph human in the loop checkpoints", 9.8],
    ["CrewAI: speed of building", "crewai crews flows production", 8.1],
    ["AutoGen: maintenance and roadmap", "autogen roadmap agent framework", 11.4],
  ];
  const QUESTION = "Compare LangGraph, CrewAI and AutoGen for our support bot. Which should we use?";
  const chat = {
    tab: "Web chat",
    text: "Each answer keeps its trail: which subagent ran, which tool it used, how long it took and the sources.",
    html: () => {
      const source = (domain) => `<span class="x-source x-off"><i>${domain[0].toUpperCase()}</i>${domain}</span>`;
      const act = (cls, glyphName, name, say) => `<div class="x-act x-gone ${cls}">${icon(glyphName)}<b>${name}</b><span>${say}</span><time></time><em></em></div>`;
      return shell(
        chatSide("", `<div class="x-recent x-gone"><small>Recent</small><p>Framework for the support bot</p></div>`),
        `<div class="x-top"><i class="x-avatar">L</i><b>Laura Quick</b>${icon("chevron")}${icon("info")}<b class="x-gone" id="x-title">Framework for the support bot ${icon("chevron")}</b></div>
         <div class="x-thread x-gone">
           <p class="x-said x-gone">${QUESTION}</p>
           <p class="x-summary x-gone">Working…</p>
           <div class="x-acts x-gone">
             ${ANGLES.map(([angle, query], i) => act(`x-agent x-a${i}`, "bot", "researcher", angle)
               + act(`x-sub x-t${i}`, "globe", "internet_search", `“${query}”`)).join("")}
           </div>
           <p class="x-reply x-gone" id="x-first"><b>Use LangGraph.</b> A support bot needs to pause for a human on refunds and resume where it stopped after a failure, and that is what its graph and checkpoints are built for.</p>
           <table class="x-table x-gone"><tr class="x-off"><th></th><th>LangGraph</th><th>CrewAI</th><th>AutoGen</th></tr>
             <tr class="x-off"><td>You control the flow with</td><td>an explicit graph</td><td>roles and crews, or Flows</td><td>agents in conversation</td></tr>
             <tr class="x-off"><td>Human approval</td><td>built-in interrupts</td><td>human input on tasks</td><td>a proxy agent</td></tr>
             <tr class="x-off"><td>After a failure</td><td>resumes from a checkpoint</td><td>persistence in Flows</td><td>save and load state</td></tr>
             <tr class="x-off"><td>Best for</td><td><b>production support</b></td><td>fast prototypes</td><td>existing projects</td></tr></table>
           <p class="x-reply x-gone" id="x-last">Watch out: AutoGen is in maintenance mode, and Microsoft points new projects to its Agent Framework. <b>Next step:</b> prototype the refund flow with one approval.</p>
           <div class="x-sources x-gone">${["docs.langchain.com", "docs.crewai.com", "github.com"].map(source).join("")}</div>
           <div class="x-after x-gone">${icon("copy")}${icon("retry")}<img src="${MARK}" alt=""></div>
         </div>
         <div class="x-greet"><img src="${MARK}" alt=""><b>Good morning</b></div>
         <div class="x-composer"><p id="x-input" data-hint="How can I help you today?"></p>${icon("plus")}<span class="x-mic">${icon("mic")}</span><span class="x-send x-idle">${icon("up")}</span></div>
         <p class="x-model">GPT 6.1 Sol ${icon("chevron")}</p>
         <p class="x-chips"><span>Latest news</span><span>Write a post</span><span>Explain</span><span>Compare</span></p>
         <p class="x-disclaimer x-gone">Alighiero can make mistakes. Check the sources.</p>`);
    },
    async play(d) {
      await d.pause(600);
      await d.point(".x-composer p");
      d.mark(".x-send", "x-idle", false);
      await d.type("#x-input", QUESTION, 28);
      await d.click(".x-send");
      d.text("#x-input", "");
      d.one("#x-input").dataset.hint = "Reply…";
      d.mark(".x-send", "x-idle");
      d.hide(".x-greet, .x-chips");
      d.show(".x-thread, .x-disclaimer, .x-said, #x-title, .x-recent, .x-summary");
      await d.pause(500);
      // os três pesquisadores saem juntos: é o que mostra o trabalho em paralelo
      d.show(".x-acts, .x-agent");
      d.text(".x-summary", "3 researchers working in parallel…");
      await d.pause(600);
      d.show(".x-sub");
      for (let tick = 1; tick <= 24; tick += 1) {
        ANGLES.forEach(([, , total], i) => {
          const now = Math.min(total, tick * 0.5);
          d.all(`.x-a${i} time, .x-t${i} time`).forEach((time) => { time.textContent = `${now.toFixed(1)} s`; });
          if (now === total) d.mark(`.x-a${i}, .x-t${i}`, "x-done");
        });
        await d.pause(110);
      }
      d.text(".x-summary", "3 subagents · 3 tools · 11.4 s");
      await d.pause(1100);
      d.hide(".x-acts");
      await d.stream("#x-first", 40);
      d.show(".x-table");
      await d.reveal(".x-table tr", 300);
      await d.stream("#x-last", 40);
      d.show(".x-sources");
      await d.reveal(".x-source", 180);
      d.show(".x-after");
      await d.pause(2500);
    },
  };

  /* ───────── Cena 2: trace de uma execução ───────── */
  // [tipo, nome, nível, início (s), duração (s)]
  const SPANS = [
    ["chain", "LangGraph", 0, 0, 16.9], ["llm", "claude-sonnet-5-5", 1, 0.1, 0.76], ["agent", "researcher", 1, 0.9, 8.84],
    ["llm", "claude-sonnet-5-5", 2, 1.0, 1.61], ["tool", "internet_search", 2, 2.7, 1.25], ["tool", "internet_search", 2, 2.7, 1.52],
    ["llm", "claude-sonnet-5-5", 2, 4.4, 5.13], ["agent", "researcher", 1, 1.0, 9.3], ["llm", "claude-sonnet-5-5", 2, 1.1, 0.85],
    ["tool", "internet_search", 2, 2.1, 1.8], ["tool", "internet_search", 2, 2.2, 3.12], ["llm", "claude-sonnet-5-5", 2, 5.6, 4.85],
    ["llm", "claude-sonnet-5-5", 1, 11.2, 5.61],
  ];
  const GLYPH = { chain: "layers", llm: "bolt", agent: "bot", tool: "wrench" };
  const metric = (label, data, extra = "") => `<div class="x-metric"><small>${label}</small><b ${data}>0</b>${extra && `<span>${extra}</span>`}</div>`;
  const trace = {
    tab: "Trace of a run",
    text: "Every model call and tool call on a timeline, with tokens and cost.",
    html: () => shell(traceSide("Traces"), `
      <div class="x-top"><span>Traces /</span><b>f3fbeeec</b></div>
      <div class="x-page">
        <p class="x-question"><em class="x-pill">● Completed</em>Compare the LangGraph and CrewAI frameworks on architecture and maturity.</p>
        <div class="x-metrics x-seven">
          ${metric("Latency", 'data-to="16.9" data-digits="1" data-post=" s"')}
          ${metric("TTFT", 'data-to="1.36" data-digits="2" data-post=" s"')}
          ${metric("Tokens", 'data-to="57.7" data-digits="1" data-post="K"')}
          ${metric("Cost", 'data-to="0.1826" data-digits="4" data-pre="$"')}
          ${metric("LLM calls", 'data-to="6"')}${metric("Tools", 'data-to="6"')}${metric("Subagents", 'data-to="2"')}
        </div>
        <div class="x-tabs"><b>Trace</b><span>Conversation</span><span>Events</span><span>Sources 20</span><span>Errors 0</span><span>JSON files</span></div>
        <div class="x-split">
          <div class="x-tree">${SPANS.map(([kind, name, depth, start, duration], i) => `
            <div class="x-span x-off x-${kind}" id="x-span-${i}" style="--depth:${depth};--start:${start / 16.9};--len:${duration / 16.9}">
              <span>${icon(GLYPH[kind])}${name}</span><time>${duration < 1 ? `${duration * 1000} ms` : `${duration} s`}</time><i><u></u></i>
            </div>`).join("")}
          </div>
          <div class="x-detail">
            <div id="x-d-chain">
              <p class="x-head">${icon("layers")}<b>LangGraph</b><em class="x-pill">● Completed</em></p>
              <dl><dt>Inner spans</dt><dd>44</dd><dt>LLM calls</dt><dd>6</dd><dt>Tokens (in → out)</dt><dd>57.7K → 626</dd><dt>Cost</dt><dd>$0.1826</dd><dt>Agent</dt><dd>main</dd></dl>
            </div>
            <div class="x-gone" id="x-d-tool">
              <p class="x-head">${icon("wrench")}<b>internet_search</b><em class="x-pill">● Completed</em></p>
              <small>Input</small><pre>{
  "query": "LangGraph architecture 2026",
  "max_results": 5
}</pre>
              <small>Output</small><pre>5 results
docs.langchain.com · LangGraph overview
github.com · langchain-ai/langgraph
docs.crewai.com · Concepts</pre>
            </div>
          </div>
        </div>
      </div>`),
    async play(d) {
      d.count(".x-metrics").catch(() => {});
      await d.pause(500);
      await d.reveal(".x-span", 260);
      await d.pause(900);
      await d.click("#x-span-4");
      d.mark("#x-span-4", "x-on");
      d.hide("#x-d-chain");
      d.show("#x-d-tool");
      await d.pause(1800);
      await d.click("#x-span-2");
    },
  };

  /* ───────── Cena 3: uso e custo ───────── */
  const BARS = [[7, 1, 0], [0, 0, 0], [4, 1, 1], [0, 0, 0], [7, 0, 0], [0, 0, 0], [3, 1, 1]];
  const curve = (points) => points.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join("");
  const TOKENS = curve([[0, 30], [60, 160], [120, 160], [180, 48], [240, 160], [300, 12], [360, 160], [420, 100]]);
  const usage = {
    tab: "Usage and cost",
    text: "Error rate, latency, tokens and spend across your runs.",
    html: () => shell(traceSide("Overview"), `
      <div class="x-top"><b>Overview</b></div>
      <div class="x-page">
        <div class="x-filters"><span class="x-filter" id="x-model">All models ▾</span><span class="x-filter">All origins ▾</span><span class="x-filter">All statuses ▾</span>
          <div class="x-menu x-gone"><p>All models</p><p id="x-pick">claude-sonnet-5-5</p><p>gpt-6.1-sol</p></div></div>
        <div class="x-metrics x-five">
          ${metric("Traces", 'data-to="26"', "23 error-free")}
          ${metric("Error rate", 'data-to="11.5" data-digits="1" data-post="%"', "3 runs")}
          ${metric("Total tokens", 'data-to="831.7" data-digits="1" data-post="K"', "input + output")}
          ${metric("Cost", 'data-to="1.06" data-digits="2" data-pre="$"', "all runs")}
          ${metric("P50 latency", 'data-to="5.92" data-digits="2" data-post=" s"', "P95 1 min 28 s")}
        </div>
        <div class="x-charts">
          <div class="x-chart"><b>Traces over time</b>
            <div class="x-bars">${BARS.map((bar) => `<div>${bar.map((value) => `<u style="--v:${value}"></u>`).join("")}</div>`).join("")}</div></div>
          <div class="x-chart"><b>Tokens</b>
            <svg class="x-plot" viewBox="0 0 420 170" preserveAspectRatio="none"><path class="x-area" d="${TOKENS}L420 170L0 170Z"/><path class="x-stroke" d="${TOKENS}"/></svg></div>
          <div class="x-chart"><b>Estimated cost</b>
            <svg class="x-plot x-money" viewBox="0 0 420 170" preserveAspectRatio="none"><path class="x-stroke" d="${curve([[0, 160], [60, 150], [120, 28], [180, 150], [240, 90], [300, 155], [360, 70], [420, 130]])}"/></svg></div>
          <div class="x-chart"><b>Latency per run</b>
            <svg class="x-plot x-money" viewBox="0 0 420 170" preserveAspectRatio="none"><path class="x-stroke" d="${curve([[0, 140], [60, 120], [120, 132], [180, 60], [240, 128], [300, 36], [360, 118], [420, 96]])}"/></svg></div>
        </div>
      </div>`),
    async play(d) {
      await d.pause(300);
      d.mark(".x-charts", "x-drawn");
      await d.count(".x-metrics", 1100);
      await d.pause(1600);
      await d.click("#x-model");
      d.show(".x-menu");
      await d.pause(400);
      await d.click("#x-pick");
      d.hide(".x-menu");
      d.text("#x-model", "claude-sonnet-5-5 ▾");
      d.mark(".x-charts", "x-filtered");
      const values = [["11", "8 error-free"], ["9.1", "1 run"], ["402.3", "input + output"], ["0.71", "all runs"], ["9.40", "P95 41 s"]];
      d.all(".x-metric").forEach((node, i) => {
        node.querySelector("b").dataset.to = values[i][0];
        node.querySelector("span").textContent = values[i][1];
      });
      await d.count(".x-metrics");
    },
  };

  /* ───────── Cena 4: aplicações (Parser), como em web/chat/apps ───────── */
  const app = (glyph, color, name, say, soon, id = "") => `
    <div class="x-app" style="--c:${color}"${id && ` id="${id}"`}>
      <div class="x-cover">${soon ? "<em>Coming soon</em>" : ""}<i>${icon(glyph)}</i></div>
      <b>${name}</b><p>${say}</p><div class="x-app-foot"><small>Application by Alighiero</small><span class="x-run">▶ Run</span></div></div>`;
  const TYPES = { "{ }": "#d97757", Aa: "#6a9bcc", "#": "#7c8f6a", "1.5": "#c9a14a", "✓": "#a3689b", "◉": "#c0705c", "[ ]": "#5a9e9e" };
  const glyph = (mark) => `<i class="x-glyph" style="--tone:${TYPES[mark]}">${mark}</i>`;
  const PALETTE_FIELDS = [["{ }", "Object"], ["Aa", "Text"], ["#", "Integer"], ["1.5", "Decimal"], ["✓", "Yes / No"], ["◉", "Choice"], ["[ ]", "List"]];
  const node = (cls, mark, name, meta) => `<div class="x-node ${cls}">${glyph(mark)}<p><b>${name}</b><small>${meta}</small></p></div>`;
  const SHOW = [["Aa", "vendor", "Text"], ["Aa", "due_date?", "Text"], ["◉", "status", "Choice"], ["1.5", "total", "Decimal"], ["[ ]", "items", "List"]];
  const SAMPLE = "Yesterday I spoke with Marco Rossi, who is 34 and lives in Turin. He left me his email: marco.rossi@example.com.";

  const applications = {
    tab: "Applications",
    text: "Focused tools for one job each. Parser works today; Image Studio and Content Studio are previews for now.",
    html: () => shell(chatSide("Applications"), `
      <div class="x-page x-catalog">
        <p class="x-h">Applications</p>
        <p class="x-lead">Focused tools for one job each. They run on this computer, with a single model call and no agent loop.</p>
        <div class="x-search"><span>${icon("search")}Search applications</span><span class="x-chip">${icon("apps")}3 apps</span></div>
        <p class="x-section">Your applications</p>
        <div class="x-grid">
          ${app("braces", "#d97757", "Parser", "Turns a text into JSON validated against a schema.", false, "x-open")}
          ${app("image", "#a3689b", "Image Studio", "Chat your way to images, with full control over size, style and model.", true)}
          ${app("chat", "#6a9bcc", "Content Studio", "Turns one idea into ready-to-post copy for every social channel.", true)}
        </div>
      </div>
      <div class="x-page x-about x-gone">
        <p class="x-back">‹ Applications</p>
        <div class="x-about-head"><i class="x-badge" style="--c:#d97757">${icon("braces")}</i>
          <div><p class="x-h">Parser</p><small>By Alighiero · Turns a text into JSON validated against a schema.</small></div><span class="x-button" id="x-start">Run</span></div>
        <div class="x-about-body">
          <div>
            <p>Turn messy text into data you can trust. Paste an email, an invoice, a batch of reviews or a transcript, describe the fields you want on a visual board, and get back clean JSON that follows your schema.</p>
            <p>Every result is checked before you see it. If the model gets a value wrong, it is shown the error and tries again.</p>
            <div class="x-art">
              <svg viewBox="0 0 640 310"><path d="M180 155C210 155 200 40 232 40M180 155C210 155 200 98 232 98M180 155H232M180 155C210 155 200 212 232 212M180 155C210 155 200 270 232 270M430 270H462"/></svg>
              ${node("x-art-root", "{ }", "invoice", "Object")}
              ${SHOW.map(([mark, name, type], i) => `<div class="x-node x-off x-art-field" style="top:${18 + i * 57}px">${glyph(mark)}<p><b>${name}</b><small>${type}</small></p></div>`).join("")}
              ${node("x-art-leaf x-off", "{ }", "line_item", "Object")}
            </div>
          </div>
          <dl><dt>Developer</dt><dd>Alighiero</dd><dt>Execution</dt><dd>Local, on this computer</dd><dt>Categories</dt><dd><em>Application</em> <em>Model</em></dd></dl>
        </div>
      </div>
      <div class="x-work x-gone">
        <div class="x-work-top"><span>‹</span><i class="x-badge x-small" style="--c:#d97757">${icon("braces")}</i>
          <p><b>Parser</b><small>Uses the selected model · calls have a cost</small></p>
          <span>Reset</span><span>Templates ⌄</span><span>{ } Schema</span><span class="x-button" id="x-exec">▶ Run</span></div>
        <div class="x-work-main">
          <div class="x-board">
            <div class="x-palette"><small>Fields</small>${PALETTE_FIELDS.map(([mark, name]) => `<p>${glyph(mark)}${name}</p>`).join("")}</div>
            <svg class="x-edges" viewBox="0 0 652 744"><path d="M356 342C372 342 368 299 384 299M356 342C372 342 368 385 384 385"/></svg>
            ${node("x-root", "{ }", "person", "Object · 2 fields")}
            ${node("x-child x-one", "Aa", "name", "Text · required")}
            ${node("x-child x-two", "#", "age", "Integer · required")}
            <div class="x-zoom"><span>−</span><span>100%</span><span>+</span></div>
            <div class="x-dock x-gone">
              <p class="x-dock-head"><b>Result</b><span>JSON Schema</span></p>
              <p class="x-busy"><img src="${MARK}" alt="">Analyzing the text…</p>
              <div class="x-result x-gone">
                <p><em class="x-pill">Valid against the schema</em><small>214 tokens in · 19 out · 1.4 s · GPT 6.1 Sol</small></p>
                <pre>{
  <b>"name"</b>: <span>"Marco Rossi"</span>,
  <b>"age"</b>: <u>34</u>
}</pre>
              </div>
            </div>
          </div>
          <div class="x-panel">
            <p class="x-panel-tabs"><b>Text</b><span>Model</span><span>Field</span></p>
            <b>Input text</b>
            <p class="x-input x-area-input" id="x-paste" data-hint="Paste the text to analyze here…"></p>
            <small>Paste it here or load it from a document.</small>
            <small id="x-chars">0 characters · ~0 tokens</small>
            <p class="x-panel-actions"><span>Upload document</span><span id="x-example">Example</span><span>Clear</span></p>
          </div>
        </div>
      </div>`),
    async play(d) {
      await d.pause(1100);
      await d.click("#x-open");
      d.hide(".x-catalog");
      d.show(".x-about");
      await d.pause(300);
      await d.reveal(".x-art .x-off", 130);
      await d.pause(1500);
      await d.click("#x-start");
      d.hide(".x-about");
      d.show(".x-work");
      await d.pause(900);
      await d.click("#x-example");
      d.text("#x-paste", SAMPLE);
      d.text("#x-chars", `${SAMPLE.length} characters · ~28 tokens`);
      await d.pause(900);
      await d.click("#x-exec");
      d.show(".x-dock");
      await d.pause(1400);
      d.hide(".x-busy");
      d.show(".x-result");
    },
  };

  /* ───────── Cena 5: bases de conhecimento, como em web/chat/knowledge ───────── */
  const FILES = [["product-guide.pdf", "PDF", "412 KB"], ["faq.docx", "DOCX", "86 KB"], ["prices.csv", "CSV", "24 KB"]];
  const card = (color, name, say, state, stats, id = "") => `
    <div class="x-base"${id && ` id="${id}"`} style="--c:${color}">
      <p class="x-card-top"><i class="x-badge">${icon("db")}</i><em class="x-state">● ${state}</em></p>
      <b>${name}</b><p>${say}</p><p class="x-stats">${stats}</p></div>`;
  const stats = (files, size, date) => `<span>${icon("file")}${files}</span><span>${icon("db")}${size}</span><span>${date}</span>`;
  const drop = `<div class="x-drop"><i>${icon("down")}</i><p><b>Drag files here or <u>browse</u></b><small>TXT, PDF, DOCX or CSV · each smaller than 50 MB</small></p></div>`;
  const rows = (prefix, status, hidden = "") => FILES.map(([name, type, size], i) => `
    <div class="x-file ${hidden}" id="${prefix}${i}">${icon("file")}<span>${name}</span><em>${type}</em><small>${size}</small><strong>${status}</strong>${icon("trash")}</div>`).join("");
  const fact = (glyphName, label, value, id = "") => `<div class="x-fact">${icon(glyphName)}<p><small>${label}</small><span${id && ` id="${id}"`}>${value}</span></p></div>`;

  const knowledge = {
    tab: "Knowledge",
    text: "Group documents into bases and tick the ones an agent may search.",
    html: () => shell(chatSide("Knowledge"), `
      <div class="x-page x-list">
        <p class="x-h">Knowledge</p>
        <p class="x-lead">Collections of documents, extracted, chunked and saved to the temporary vector store.</p>
        <div class="x-search"><span>${icon("search")}Search knowledge bases</span><span class="x-button" id="x-create">+ Create base</span></div>
        <p class="x-section">Default knowledge bases</p>
        <div class="x-grid">${card("#a3689b", "O Boticário", "Product catalogs with perfumes, makeup, skin, hair and body care, gift kits and more.", "Default", `<span>${icon("db")}Read-only</span>`)}</div>
        <p class="x-section">Your knowledge bases</p>
        <div class="x-empty">
          <i class="x-badge">${icon("db")}</i><b>No bases of your own yet</b>
          <p>Create a base, give it a name and upload the documents it should know about.</p>
          <span class="x-button">+ Create your first base</span>
        </div>
        <div class="x-grid x-mine x-gone">
          ${card("#d97757", "Product manuals", "Manuals, FAQ and price list of our products.", "Ready", stats("3 files", "522 KB", "Dec 28, 2026"), "x-new")}
          <div class="x-base x-new-base"><i>+</i><b>New knowledge base</b><p>Upload documents and give them a name</p></div>
        </div>
      </div>
      <div class="x-page x-form x-gone">
        <p class="x-back">‹ Knowledge</p>
        <p class="x-h">Create knowledge base</p>
        <p class="x-lead x-rule">Name it, describe it and upload the files it should learn from.</p>
        <b>Name</b><p class="x-input" id="x-name" data-hint="e.g. Product documentation"></p>
        <b>Description</b><p class="x-input x-desc" id="x-desc" data-hint="What is this base for? (optional)"></p>
        <p class="x-files-head"><b>Files</b><small class="x-off" id="x-count">3 files</small></p>
        ${drop}
        <div class="x-files">${rows("x-draft-", "Ready", "x-gone")}</div>
        <p class="x-actions"><span>Cancel</span><span class="x-button x-disabled" id="x-save">Create base</span></p>
      </div>
      <div class="x-page x-manage x-gone">
        <p class="x-back" id="x-return">‹ Knowledge</p>
        <div class="x-hero"><i class="x-badge">${icon("db")}</i>
          <div><p class="x-h">Product manuals</p><p><em class="x-state x-busy-state" id="x-state">3 processing</em>3 files, 522 KB</p></div>
          <span class="x-button">+ Add files</span><span class="x-more">···</span></div>
        <div class="x-manage-body">
          <div>
            <p class="x-description">Manuals, FAQ and price list of our products.</p>
            <p class="x-files-head"><b>Files</b><small>3 files</small></p>
            ${drop}
            <div class="x-files">${rows("x-file-", "Queued")}</div>
          </div>
          <div class="x-facts">
            <div class="x-progress"><p><small>Processed</small><b id="x-done">0 of 3</b></p><i><u></u></i></div>
            ${fact("check", "Status", "3 of 3 processing", "x-status")}
            ${fact("db", "Base ID", "kb_7c41e0b2a9f3")}
            ${fact("file", "Files", "3")}
            ${fact("db", "Total size", "522 KB")}
            ${fact("plus", "Created", "Dec 28, 2026")}
          </div>
        </div>
      </div>`),
    async play(d) {
      await d.pause(1100);
      await d.click("#x-create");
      d.hide(".x-list");
      d.show(".x-form");
      await d.point("#x-name");
      await d.type("#x-name", "Product manuals", 60);
      d.mark("#x-save", "x-disabled", false);
      await d.point("#x-desc");
      await d.type("#x-desc", "Manuals, FAQ and price list of our products.", 30);
      await d.point(".x-form .x-drop");
      d.mark(".x-form .x-drop", "x-over");
      await d.pause(400);
      d.show(".x-form .x-file, #x-count");
      d.mark(".x-form .x-drop", "x-over", false);
      await d.pause(800);
      await d.click("#x-save");
      d.hide(".x-form");
      d.show(".x-manage");
      const mark = (i, label, done) => {
        const cell = d.one(`#x-file-${i} strong`);
        cell.textContent = label;
        cell.className = done ? "x-ok" : "x-spin";
      };
      for (let i = 0; i < FILES.length; i += 1) mark(i, "Queued");
      await d.pause(600);
      for (let i = 0; i < FILES.length; i += 1) {
        for (const label of ["Uploading", "Extracting", "Chunking", "Saving"]) {
          mark(i, label);
          await d.pause(260);
        }
        mark(i, "✓ Processed", true);
        d.text("#x-done", `${i + 1} of 3`);
        d.one(".x-progress u").style.width = `${((i + 1) / 3) * 100}%`;
        d.text("#x-status", i < 2 ? `${2 - i} of 3 processing` : "All files processed");
        d.text("#x-state", i < 2 ? `${2 - i} processing` : "● Ready");
      }
      d.mark("#x-state", "x-busy-state", false);
      await d.pause(1500);
      await d.click("#x-return");
      d.hide(".x-manage, .x-empty");
      d.show(".x-list, .x-mine");
      await d.point("#x-new");
    },
  };

  const SCENES = [chat, trace, usage, applications, knowledge];

  /* ───────── Palco ───────── */
  /* A tela é desenhada num tamanho fixo e reduzida para caber; no celular, sem a barra lateral. */
  function fit() {
    const width = screen.clientWidth;
    const compact = width < 560;
    const [w, h] = compact ? [920, 720] : [1280, 800];
    screen.style.aspectRatio = `${w} / ${h}`;
    stage.classList.toggle("x-compact", compact);
    Object.assign(stage.style, { width: `${w}px`, height: `${h}px`, scale: String(width / w) });
  }

  function mount(node) {
    screen = node;
    stage = el("div", { className: "x-stage" });
    stage.setAttribute("aria-hidden", "true");
    screen.replaceChildren(stage);
    new ResizeObserver(fit).observe(screen);
    new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(screen);
    fit();
  }

  /** Encena a cena `index` do começo; chama `done` ao terminar. Uma nova chamada cancela a anterior. */
  async function play(index, done) {
    const mine = (run += 1);
    stage.innerHTML = SCENES[index].html();
    try {
      await SCENES[index].play(director(mine));
      await wait(3000, mine);
      if (!still.matches) done();
    } catch (error) {
      if (error !== STOP) throw error;
    }
  }

  function setPaused(value) {
    paused = value;
    stage.classList.toggle("x-paused", value);
  }

  return { scenes: SCENES, mount, play, setPaused };
})();
