import { cost, count, seconds, tokens } from "../../core/format.js";
import { plural, tr } from "../../core/i18n.js";
import { logger } from "../../core/log.js";
import { segmented } from "../../ui/controls.js";
import { el } from "../../ui/dom.js";
import { shortModel } from "../composer.js";
import { BarChart, periodLabel } from "./chart.js";

const log = logger("settings-usage");

const PERIODS = [["7d", tr("7 days")], ["30d", tr("30 days")], ["all", tr("All time")]];
const METRICS = {
  cost_usd: { name: tr("Cost"), format: cost },
  total_tokens: { name: tr("Tokens"), format: tokens },
  runs: { name: tr("Responses"), format: count },
};
const BUCKETS = {
  day: { name: tr("day"), heading: tr("Day") },
  week: { name: tr("week"), heading: tr("Week") },
  month: { name: tr("month"), heading: tr("Month") },
};

const counted = (value, one, many) => plural(value, one, many, { count: count(value) });

function table(headings, rows) {
  return el("div", { class: "set-table" }, el("table", {},
    el("thead", {}, el("tr", {}, ...headings.map((text) => el("th", { text, scope: "col" })))),
    el("tbody", {}, ...rows.map((cells) => el("tr", {}, ...cells.map((cell) => el("td", {}, cell)))))));
}

/** Riepilogo dell'uso. `load(periodo)` restituisce i dati; una risposta superata viene ignorata. */
export class UsageSection {
  constructor({ prefs, actions }) {
    this.prefs = prefs;
    this.load = actions.loadUsage;
    this.period = prefs.get("usagePeriod", "7d");
    this.metric = prefs.get("usageMetric", "cost_usd");
    this.request = 0;
    this.data = null;
  }

  render(container) {
    this.content = el("div", { class: "usage-content" });
    container.append(
      el("div", { class: "usage-filters" }, segmented(tr("Period"), PERIODS, this.period, (period) => {
        this.period = period;
        this.prefs.set("usagePeriod", period);
        this.refresh();
      })),
      this.content);
    this.refresh();
  }

  async refresh() {
    const current = ++this.request;
    this.content.setAttribute("aria-busy", "true");
    if (!this.content.childElementCount) this.message(tr("Calculating…"));
    try {
      const data = await this.load(this.period);
      if (current !== this.request) return;
      this.data = data;
      this.draw();
    } catch (error) {
      if (current !== this.request) return;
      log.error("summary not loaded", error);
      this.message(tr("Summary unavailable: {error}", { error: error.message }), () => this.refresh());
    }
    this.content.removeAttribute("aria-busy");
  }

  message(text, onRetry) {
    this.content.replaceChildren(el("div", { class: "usage-empty" }, el("p", { text }),
      onRetry && el("button", { type: "button", class: "btn", text: tr("Retry"), onclick: onRetry })));
  }

  draw() {
    try {
      const { totals, enabled } = this.data;
      const off = !enabled && el("p", { class: "set-note", text: tr("Tracking is off: new messages are not counted.") });
      if (!totals.runs) {
        this.message(tr("No usage recorded in this period."));
        if (off) this.content.prepend(off);
        return;
      }
      this.content.replaceChildren(...[off, this.tiles(), this.chartBlock(), this.models(), this.tools(), this.footnote()].filter(Boolean));
    } catch (error) {
      log.error("summary not rendered", error);
      this.message(tr("Can't show the summary."));
    }
  }

  tiles() {
    const { totals, origins } = this.data;
    const tile = (label, value, detail) => el("div", { class: "tile" },
      el("span", { class: "tile-label", text: label }), el("strong", { class: "tile-value", text: value }),
      el("span", { class: "tile-detail", text: detail }));
    const from = [origins.web && tr("{count} from the web", { count: count(origins.web) }),
      origins.cli && tr("{count} from the CLI", { count: count(origins.cli) })].filter(Boolean);
    if (totals.errors) from.push(counted(totals.errors, "{count} error", "{count} errors"));
    return el("div", { class: "tiles" },
      tile(tr("Estimated cost"), cost(totals.cost_usd), [
        counted(totals.sessions, "across {count} conversation", "across {count} conversations"),
        totals.unpriced_runs && counted(totals.unpriced_runs, "{count} response without a price", "{count} responses without a price"),
      ].filter(Boolean).join(" · ")),
      tile(tr("Tokens"), tokens(totals.total_tokens),
        tr("{input} input ({cache} from cache) · {output} output", {
          input: tokens(totals.input_tokens), cache: tokens(totals.cache_read_tokens), output: tokens(totals.output_tokens),
        })),
      tile(tr("Responses"), count(totals.runs), from.join(" · ")),
      tile(tr("Model calls"), count(totals.llm_calls),
        `${counted(totals.tool_calls, "{count} tool", "{count} tools")} · ${counted(totals.subagent_calls, "{count} subagent", "{count} subagents")}`));
  }

  chartBlock() {
    const { series, bucket } = this.data;
    const { name, format } = METRICS[this.metric];
    const title = tr("{metric} per {bucket}", { metric: name, bucket: BUCKETS[bucket].name });
    const chart = new BarChart({ series, bucket, metric: this.metric, format, title }).build();
    const data = el("details", { class: "usage-data" }, el("summary", { text: tr("Show table") }),
      table([BUCKETS[bucket].heading, tr("Cost"), tr("Tokens"), tr("Responses")],
        series.filter((point) => point.runs).reverse().map((point) => [
          periodLabel(point.date, bucket), cost(point.cost_usd), tokens(point.total_tokens), count(point.runs)])));
    return el("section", { class: "set-group" },
      el("div", { class: "usage-chart-head" }, el("h2", { text: title }),
        segmented(tr("Chart metric"), Object.entries(METRICS).map(([key, value]) => [key, value.name]), this.metric, (metric) => {
          this.metric = metric;
          this.prefs.set("usageMetric", metric);
          this.draw();
        })),
      chart, data);
  }

  models() {
    const rows = this.data.by_model;
    const most = Math.max(...rows.map((item) => item.total_tokens), 1);
    return el("section", { class: "set-group" }, el("h2", { text: tr("By model") }),
      table([tr("Model"), tr("Responses"), tr("Tokens"), tr("Cost")], rows.map((item) => {
        const meter = el("span", { class: "meter", "aria-hidden": "true" }, el("i"));
        meter.firstChild.style.width = `${(item.total_tokens / most) * 100}%`;
        return [el("div", { class: "model-cell" }, el("span", { text: shortModel(item.model), title: item.model }), meter),
          count(item.runs), tokens(item.total_tokens), cost(item.cost_usd)];
      })));
  }

  tools() {
    if (!this.data.by_tool.length) return null;
    return el("section", { class: "set-group" }, el("h2", { text: tr("Most used tools") }),
      table([tr("Tool"), tr("Calls"), tr("Errors"), tr("Avg. duration")], this.data.by_tool.map((tool) => [
        tool.name, count(tool.calls), count(tool.errors), seconds(tool.avg_s)])));
  }

  footnote() {
    return el("p", { class: "set-note", text: tr("Data from traces saved on this computer (web and CLI). Cost is an estimate in US dollars from the project price table.") });
  }
}
