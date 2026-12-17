"""Monta o relatório: junta snapshot (coletor), análise (Claude), baseline e histórico; calcula a nota; valida o
contrato; escreve data.json e index.html.

A nota vem só das medições (os sinais do snapshot), para execuções diferentes serem comparáveis. A análise
reescreve textos e acrescenta achados de revisão, que aparecem no relatório mas não mudam a nota.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import re
from collections import defaultdict
from pathlib import Path

from common import ASSETS, EFFORTS, LANGS, PENALTY, SEVERITIES, HealthError, L, is_blank, ljoin, lmap, plural, run, tr

REPORT_SCHEMA = "1.0"
SEV_ORDER = {s: i for i, s in enumerate(SEVERITIES)}
STATUS_ORDER = {"new": 0, "persisting": 1, "accepted": 2}
TEXT_FIELDS = ("title", "detail", "evidence", "recommendation", "location")


def cap_group(key: str) -> str:
    """O grupo de teto de um sinal: o prefixo da chave antes do primeiro ':'."""
    return key.split(":", 1)[0]


class ReportBuilder:
    """Constrói os dados do relatório.

    Parâmetros:
        root: raiz do repositório.
        config: config.json.
        snapshot: snapshot.json da execução.
        analysis: findings.json escrito pela análise, ou None.
        baseline: baseline.json ({"accepted": {key: {...}}}).
        history: history.json ({"runs": [...]}).
        run_id: nome da pasta da execução.
    """

    def __init__(self, root: Path, config: dict, snapshot: dict, analysis: dict | None, baseline: dict, history: dict, run_id: str):
        self.root = root
        self.config = config
        self.snapshot = snapshot
        self.analysis = analysis or {}
        self.accepted = baseline.get("accepted", {})
        self.history = history.get("runs", [])
        self.run_id = run_id
        self.dims = {d["id"]: d for d in config["dimensions"]}
        self.previous = next((h for h in reversed(self.history) if h.get("run_id") != run_id), None)
        self.unmeasured = set(snapshot["meta"].get("unmeasured", []))
        self.warnings: list[str] = []

    # ---------------------------------------------------------------- achados

    def is_accepted(self, key: str, fingerprint: str) -> bool:
        entry = self.accepted.get(key)
        if entry is None:
            return False
        if entry.get("fingerprint") and fingerprint and entry["fingerprint"] != fingerprint:
            self.warnings.append(f"aceitação de {key} vencida: o conteúdo mudou desde que foi aceito")
            return False
        return True

    def status(self, key: str, fingerprint: str = "") -> str:
        if self.is_accepted(key, fingerprint):
            return "accepted"
        if self.previous is not None and key in self.previous.get("findings", {}):
            return "persisting"
        return "new"

    def findings(self) -> list[dict]:
        overrides = self.analysis.get("signals", {})
        items = []
        for signal in self.snapshot.get("signals", []):
            item = {**signal, "origin": "medição"}
            for field, value in (overrides.get(signal["key"]) or {}).items():
                if field in (*TEXT_FIELDS, "effort") and value:
                    item[field] = value
            item["status"] = self.status(signal["key"], signal.get("fingerprint", ""))
            items.append(item)
        known = {i["key"] for i in items}
        # Medida que não rodou: os achados dela vêm da execução anterior, com o mesmo custo, para a nota não
        # subir só porque nada foi conferido.
        for key, old in ((self.previous or {}).get("findings") or {}).items():
            if key in known or cap_group(key) not in self.unmeasured or old.get("origin", "medição") != "medição" \
                    or old.get("dimension") not in self.dims:
                continue
            known.add(key)
            day, commit = self.previous["date"][:10], self.previous["commit"]
            items.append({
                "key": key, "dimension": old["dimension"], "severity": old["severity"], "title": old["title"],
                "location": old.get("location", ""), "effort": old.get("effort", "S"),
                "detail": L(f"Not measured in this run. The finding comes from the {day} run ({commit}) and keeps counting "
                            "until a full collection checks it again.",
                            f"Não medido nesta execução. O achado vem da execução de {day} ({commit}) e continua contando "
                            "até uma coleta completa conferir de novo.",
                            f"Non misurato in questa esecuzione. La rilevazione viene dall'esecuzione del {day} ({commit}) e continua "
                            "a contare finché una raccolta completa non la ricontrolla."),
                "evidence": L("carried over from history.json", "herdado de history.json", "ereditato da history.json"),
                "recommendation": L("Run the full collection (without --quick or --offline).", "Rodar a coleta completa (sem --quick nem --offline).",
                                    "Eseguire la raccolta completa (senza --quick né --offline)."),
                "penalty": old.get("penalty", PENALTY[old["severity"]]), "fingerprint": "", "origin": "medição",
                "source": "execução anterior", "status": "accepted" if self.is_accepted(key, "") else "persisting"})
        for review in self.analysis.get("review", []):
            key = review.get("key") or "review:" + re.sub(r"\W+", "-", tr(review.get("title", ""))).strip("-").lower()[:60]
            if key in known:
                self.warnings.append(f"achado de revisão repete a chave {key}; ignorado")
                continue
            known.add(key)
            items.append({**review, "key": key, "penalty": 0.0, "origin": "revisão", "source": "revisão do Claude",
                          "fingerprint": review.get("fingerprint", ""), "status": self.status(key, review.get("fingerprint", ""))})
        # dentro da mesma severidade e status, o que pesa mais vem antes; revisão pesa como o padrão da severidade
        weight = lambda f: f["penalty"] if f["origin"] == "medição" else PENALTY.get(f["severity"], 0)
        items.sort(key=lambda f: (SEV_ORDER.get(f["severity"], 9), STATUS_ORDER[f["status"]], -weight(f), f["dimension"], f["key"]))
        for number, item in enumerate(items, 1):
            item["id"] = f"F-{number:03d}"
            item.setdefault("effort", "S")
            for field in TEXT_FIELDS:
                item.setdefault(field, "")
        return items

    # ---------------------------------------------------------------- nota

    def scores(self, findings: list[dict]) -> tuple[dict[str, int], dict[str, list[tuple[str, float]]]]:
        """Nota de cada dimensão (100 menos os custos dos sinais em aberto, com teto por grupo) e o detalhe dos custos."""
        caps = self.config.get("penalty_caps", {})
        costs: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        for f in findings:
            if f["status"] == "accepted" or f["origin"] != "medição":
                continue
            costs[f["dimension"]][cap_group(f["key"])] += f["penalty"]
        scores, detail = {}, {}
        for dim in self.dims:
            groups = {g: min(v, caps.get(g, v)) for g, v in costs[dim].items()}
            scores[dim] = max(0, round(100 - sum(groups.values())))
            detail[dim] = sorted(groups.items(), key=lambda x: -x[1])
        return scores, detail

    def overall(self, scores: dict[str, int]) -> int:
        weight = sum(d["weight"] for d in self.dims.values())
        return round(sum(scores[k] * d["weight"] for k, d in self.dims.items()) / weight)

    # ---------------------------------------------------------------- mudanças

    def changes(self, findings: list[dict], scores: dict[str, int]) -> dict:
        by_key = {f["key"]: f for f in findings}
        previous_findings = (self.previous or {}).get("findings", {})
        # o que não foi medido nesta execução não pode contar como resolvido
        resolved = [(k, v) for k, v in previous_findings.items() if k not in by_key and cap_group(k) not in self.unmeasured
                    and not k.startswith("review:")]
        if self.previous is None:
            return {"resolved_count": 0, "regressions": [], "improvements": [], "first_run": True}

        regressions, improvements = [], []
        for f in findings:
            if f["status"] == "new" and f["severity"] in ("critical", "warning"):
                regressions.append({"title": f["title"], "detail": f["detail"], "finding": f["id"], "key": f["key"]})
        prev_dims = self.previous.get("dimensions", {})
        for dim, score in scores.items():
            before = prev_dims.get(dim)
            if before is None:
                continue
            item = {"title": lmap(lambda n: f"{n} {score - before:+d}", self.dims[dim]["name"]),
                    "detail": L(f"From {before} to {score}.", f"De {before} para {score}.", f"Da {before} a {score}."), "finding": None}
            if score <= before - 3:
                regressions.append(item)
            elif score >= before + 3:
                improvements.append(item)
        if resolved:
            titles = [v.get("title", k) for k, v in resolved]
            n = len(resolved)
            improvements.insert(0, {"title": plural(n, ("{n} finding resolved", "{n} findings resolved"), ("{n} achado resolvido", "{n} achados resolvidos"),
                                                    ("{n} rilevazione risolta", "{n} rilevazioni risolte")),
                                    "detail": ljoin("", [ljoin("; ", titles[:5]), "…" if len(titles) > 5 else ""]), "finding": None})
        tests, prev_tests = self.snapshot.get("tests") or {}, self.previous.get("tests") or {}
        if tests.get("ran") and prev_tests:
            before_n = prev_tests.get("passed", 0) + prev_tests.get("failed", 0)
            now_n = tests["passed"] + tests["failed"]
            if now_n > before_n:
                grown = now_n - before_n
                improvements.append({"title": plural(grown, ("{n} new test", "{n} new tests"), ("{n} teste novo", "{n} testes novos"),
                                                     ("{n} nuovo test", "{n} nuovi test")),
                                     "detail": L(f"The suite went from {before_n} to {now_n} tests.", f"A suíte foi de {before_n} para {now_n} testes.",
                                                 f"La suite è passata da {before_n} a {now_n} test."), "finding": None})

        notes = self.analysis.get("changes") or {}
        ids = {f["key"]: f["id"] for f in findings}
        for side, target in (("regressions", regressions), ("improvements", improvements)):
            if notes.get(side):
                target[:] = [{"title": n["title"], "detail": n.get("detail", ""), "finding": ids.get(n.get("key"))} for n in notes[side]]
        return {"resolved_count": len(resolved), "regressions": regressions, "improvements": improvements, "first_run": False}

    # ---------------------------------------------------------------- textos padrão

    def dimension_summary(self, dim: str, findings: list[dict], detail) -> dict:
        text = (self.analysis.get("dimension_summaries") or {}).get(dim)
        if text:
            return text
        own = [f for f in findings if f["dimension"] == dim]
        open_ = [f for f in own if f["status"] != "accepted"]
        if not own:
            return L("No findings in this dimension.", "Nenhum achado nesta dimensão.", "Nessuna rilevazione in questa dimensione.")
        crit = sum(f["severity"] == "critical" for f in open_)
        warn = sum(f["severity"] == "warning" for f in open_)
        parts = [ljoin("", [plural(len(open_), ("{n} open finding", "{n} open findings"), ("{n} achado em aberto", "{n} achados em aberto"),
                                   ("{n} rilevazione aperta", "{n} rilevazioni aperte")),
                            L(f" ({crit} critical, {warn} warning)", f" ({crit} crítico{'s' if crit != 1 else ''}, {warn} de atenção)",
                              f" ({crit} critic{'he' if crit != 1 else 'a'}, {warn} di attenzione)") if crit or warn else ""])]
        accepted = len(own) - len(open_)
        if accepted:
            parts.append(plural(accepted, ("{n} accepted in the baseline", "{n} accepted in the baseline"),
                                ("{n} aceito na baseline", "{n} aceitos na baseline"), ("{n} accettata nella baseline", "{n} accettate nella baseline")))
        if detail[dim]:
            group, cost = detail[dim][0]
            parts.append(L(f"heaviest: {group} (−{cost:g})", f"o que mais pesa: {group} (−{cost:g})", f"pesa di più: {group} (−{cost:g})"))
        return ljoin("", [ljoin("; ", parts), "."])

    def verdict(self, overall: int, previous: int | None, findings: list[dict]) -> dict:
        if self.analysis.get("verdict"):
            return self.analysis["verdict"]
        threshold = self.config["threshold"]
        crit = [f for f in findings if f["severity"] == "critical" and f["status"] != "accepted"]
        above = overall >= threshold
        trend = None if previous is None else ("down" if overall < previous else "up" if overall > previous else "flat")
        words = {"down": ("falling", "em queda", "in calo"), "up": ("rising", "em alta", "in crescita"), "flat": ("steady", "estável", "stabile")}
        t = words.get(trend, ("", "", ""))
        text = L(f"Score {overall}, {'above' if above else 'below'} the {threshold} threshold{', ' + t[0] if trend else ''}.",
                 f"Score {overall}, {'acima' if above else 'abaixo'} do limite de {threshold}{', ' + t[1] if trend else ''}.",
                 f"Score {overall}, {'sopra' if above else 'sotto'} la soglia di {threshold}{', ' + t[2] if trend else ''}.")
        if crit:
            n = len(crit)
            head = plural(n, (" {n} open critical finding: ", " {n} open critical findings: "),
                          (" {n} achado crítico em aberto: ", " {n} achados críticos em aberto: "),
                          (" {n} rilevazione critica aperta: ", " {n} rilevazioni critiche aperte: "))
            text = ljoin("", [text, head, ljoin("; ", [f["title"] for f in crit[:2]]), "…" if n > 2 else "."])
        return text

    # ---------------------------------------------------------------- montagem

    def priorities(self, findings: list[dict]) -> list[str]:
        """Ids de "O que resolver primeiro": a ordem da análise, se houver; senão críticos e novos, pelo peso."""
        ids = {f["key"]: f["id"] for f in findings if f["status"] != "accepted"}
        chosen = [ids[k] for k in self.analysis.get("priorities", []) if k in ids]
        if chosen:
            return chosen[:6]
        return [f["id"] for f in findings if f["status"] != "accepted" and (f["severity"] == "critical" or f["status"] == "new")][:6]

    def build(self) -> dict:
        snap, meta = self.snapshot, self.snapshot["meta"]
        findings = self.findings()
        scores, detail = self.scores(findings)
        overall = self.overall(scores)
        prev = self.previous
        prev_dims = (prev or {}).get("dimensions", {})
        tests = snap.get("tests") or {"ran": False}
        accepted_files = {k.split(":", 1)[1] for k in self.accepted if k.startswith("tests-failing:")}

        previous_meta = None
        if prev:
            between = ""
            if prev.get("commit_full") and meta.get("commit_full"):
                code, out, _, _ = run(["git", "rev-list", "--count", f"{prev['commit_full']}..{meta['commit_full']}"], self.root, 30)
                between = int(out.strip()) if code == 0 and out.strip().isdigit() else None
            previous_meta = {"commit": prev["commit"], "generated_at": prev["date"], "commits_between": between}

        tools = list(meta.get("tools", []))
        if self.analysis:
            tools.append({"name": L("Claude's analysis", "análise do Claude", "analisi di Claude"), "version": ""})

        data = {
            "schema_version": REPORT_SCHEMA,
            "simulated": False,
            "meta": {**{k: meta[k] for k in ("repo", "branch", "commit", "commit_subject", "generated_at", "dirty_files")},
                     "duration_s": meta.get("duration_s", 0), "previous": previous_meta, "tools": tools, "run_id": self.run_id,
                     "analysis": bool(self.analysis), "unmeasured": snap["meta"].get("unmeasured_names", [])},
            "score": {"overall": overall, "previous": (prev or {}).get("score"), "threshold": self.config["threshold"],
                      "verdict": self.verdict(overall, (prev or {}).get("score"), findings)},
            "dimensions": [{"id": k, "name": d["name"], "weight": d["weight"], "score": scores[k],
                            "previous": prev_dims.get(k), "summary": self.dimension_summary(k, findings, detail),
                            "costs": [{"group": g, "points": round(c, 1)} for g, c in detail[k]]}
                           for k, d in self.dims.items()],
            "history": [{"date": h["date"], "commit": h["commit"], "score": h["score"]} for h in self.history if h.get("run_id") != self.run_id]
                       + [{"date": meta["generated_at"], "commit": meta["commit"], "score": overall}],
            "changes": self.changes(findings, scores),
            "tests": {
                "ran": tests.get("ran", False),
                "passed": tests.get("passed", 0), "failed": tests.get("failed", 0) + tests.get("errors", 0),
                "skipped": tests.get("skipped", 0), "duration_s": tests.get("duration_s", 0),
                "previous": (prev or {}).get("tests"),
                "failing": [{"name": f["name"], "reason": f["reason"], "known": f["file"] in accepted_files} for f in tests.get("failing", [])],
                "slowest": tests.get("slowest", []), "coverage": tests.get("coverage"),
            },
            "architecture": snap.get("architecture") or {"layers": [], "outside": [], "rule_source": ""},
            "size": [{"module": s["module"], "py": s["py"], "js": s["js"]} for s in (snap.get("size") or [])],
            "hotspots": [{k: f[k] for k in ("file", "churn", "complexity", "loc")} for f in (snap.get("hotspots") or {}).get("files", [])],
            "hotspot_zone": (snap.get("hotspots") or {}).get("zone", self.config["hotspots"]["zone"]),
            "hotspot_days": (snap.get("hotspots") or {}).get("days", self.config["hotspots"]["days"]),
            "dependencies": [{**{k: r[k] for k in ("name", "current", "latest", "kind", "advisory", "note")}, "vendored": r.get("vendored", False)}
                             for r in (snap.get("dependencies") or {}).get("rows", [])],
            "checks": [{k: c[k] for k in ("id", "name", "status", "detail", "source")} for c in snap.get("checks", [])],
            "findings": [{k: f.get(k) for k in ("id", "key", "severity", "dimension", "status", "effort", "title", "location",
                                                 "detail", "evidence", "recommendation", "origin", "penalty")} for f in findings],
            "priorities": self.priorities(findings),
            "method": {"penalties": PENALTY, "caps": self.config.get("penalty_caps", {}),
                       "coverage_target": self.config["tests"].get("coverage_target"),
                       "accepted": len([f for f in findings if f["status"] == "accepted"])},
        }
        validate_report(data, self.config)
        return data

    @property
    def partial(self) -> bool:
        """A execução deixou de medir alguma coisa (modo rápido, offline, check que não rodou)."""
        return bool(self.unmeasured)

    def history_entry(self, data: dict) -> dict:
        tests = data["tests"]
        return {
            "run_id": self.run_id, "date": data["meta"]["generated_at"], "commit": data["meta"]["commit"],
            "commit_full": self.snapshot["meta"].get("commit_full", ""), "score": data["score"]["overall"],
            "dimensions": {d["id"]: d["score"] for d in data["dimensions"]},
            "tests": {k: tests[k] for k in ("passed", "failed", "skipped", "duration_s")} if tests["ran"] else (self.previous or {}).get("tests"),
            "findings": {f["key"]: {k: f[k] for k in ("title", "severity", "dimension", "penalty", "location", "effort", "origin")}
                         for f in data["findings"]},
        }


# ---------------------------------------------------------------- validação

def validate_report(data: dict, config: dict) -> None:
    """Confere o contrato que o template espera. Levanta HealthError com a lista de problemas."""
    problems = []
    dims = {d["id"] for d in config["dimensions"]}
    for key in ("meta", "score", "dimensions", "history", "changes", "tests", "architecture", "size", "hotspots",
                "hotspot_zone", "dependencies", "checks", "findings", "method"):
        if key not in data:
            problems.append(f"falta a chave {key}")
    for f in data.get("findings", []):
        where = f.get("id") or f.get("key")
        if f.get("severity") not in SEVERITIES:
            problems.append(f"{where}: severidade inválida {f.get('severity')!r}")
        if f.get("dimension") not in dims:
            problems.append(f"{where}: dimensão desconhecida {f.get('dimension')!r}")
        if f.get("effort") not in EFFORTS:
            problems.append(f"{where}: esforço inválido {f.get('effort')!r}")
        for field in ("title", "recommendation"):
            if is_blank(f.get(field)):
                problems.append(f"{where}: {field} vazio")
    for c in data.get("checks", []):
        if c["status"] not in ("pass", "warn", "fail", "skip"):
            problems.append(f"check {c['id']}: status inválido {c['status']!r}")
    if not data.get("history"):
        problems.append("histórico vazio")
    if problems:
        raise HealthError("o relatório não segue o contrato:\n  " + "\n  ".join(problems))


def check_analysis(analysis: dict, snapshot: dict, config: dict, root: Path) -> tuple[list[str], list[str]]:
    """Erros e avisos do findings.json escrito pela análise, antes de montar o relatório."""
    errors, warnings = [], []
    keys = {s["key"] for s in snapshot.get("signals", [])}
    dims = {d["id"] for d in config["dimensions"]}
    allowed = {"verdict", "signals", "review", "changes", "dimension_summaries", "priorities"}
    for extra in set(analysis) - allowed:
        errors.append(f"chave desconhecida no topo: {extra} (use {', '.join(sorted(allowed))})")
    if is_blank(analysis.get("verdict")):
        warnings.append("sem verdict: o relatório usa uma frase automática")
    _check_languages(analysis, errors)
    for key, override in (analysis.get("signals") or {}).items():
        if key not in keys:
            errors.append(f"signals.{key}: não existe no snapshot (as chaves vêm de snapshot.json → signals[].key)")
        for field in override:
            if field not in (*TEXT_FIELDS, "effort"):
                errors.append(f"signals.{key}.{field}: campo que não pode ser mudado (só {', '.join(TEXT_FIELDS)}, effort)")
        if override.get("effort") and override["effort"] not in EFFORTS:
            errors.append(f"signals.{key}.effort: use S, M ou L")
    missing = keys - set(analysis.get("signals") or {})
    if missing:
        warnings.append(f"{len(missing)} sinais sem texto revisado (ficam com o texto padrão): " + ", ".join(sorted(missing)[:8]) + ("…" if len(missing) > 8 else ""))
    for n, review in enumerate(analysis.get("review") or []):
        where = f"review[{n}] {tr(review.get('title', ''), 'pt')[:40]!r}"
        for field in ("severity", "dimension", "title", "location", "detail", "evidence", "recommendation"):
            if is_blank(review.get(field)):
                errors.append(f"{where}: falta {field}")
        if review.get("severity") and review["severity"] not in SEVERITIES:
            errors.append(f"{where}: severidade {review['severity']!r} (use {', '.join(SEVERITIES)})")
        if review.get("dimension") and review["dimension"] not in dims:
            errors.append(f"{where}: dimensão {review['dimension']!r} (use {', '.join(sorted(dims))})")
        if review.get("effort") and review["effort"] not in EFFORTS:
            errors.append(f"{where}: esforço {review['effort']!r} (use S, M ou L)")
        location = (review.get("location") or "").split(" · ")[0]
        file = re.split(r":\d", location)[0].strip()
        if file and not (root / file).exists():
            errors.append(f"{where}: o local {file} não existe no repositório")
    review_keys = {r.get("key") for r in analysis.get("review") or []}
    for key in analysis.get("priorities") or []:
        if key not in keys and key not in review_keys:
            errors.append(f"priorities: chave {key} não existe nos sinais nem na revisão")
    if len(analysis.get("priorities") or []) > 6:
        warnings.append("priorities: só os 6 primeiros aparecem na visão geral")
    for side in ("regressions", "improvements"):
        for item in (analysis.get("changes") or {}).get(side, []):
            if item.get("key") and item["key"] not in keys and item["key"] not in {r.get("key") for r in analysis.get("review") or []}:
                errors.append(f"changes.{side}: chave {item['key']} não existe")
    return errors, warnings


# Campos de texto que a análise escreve nos três idiomas ({"en", "pt", "it"}). evidence e location podem ser string
# simples quando são só código, caminho ou saída de ferramenta.
LOCALIZED_FIELDS = ("title", "detail", "recommendation")


def _check_languages(analysis: dict, errors: list[str]) -> None:
    """Todo texto da análise que o leitor lê precisa vir em en, pt e it."""
    def need(value, where):
        if value is None or value == "":
            return
        if not isinstance(value, dict):
            errors.append(f"{where}: escreva nos três idiomas, {{\"en\": ..., \"pt\": ..., \"it\": ...}}")
            return
        missing = [lang for lang in LANGS if not (value.get(lang) or "").strip()]
        if missing:
            errors.append(f"{where}: falta o texto em {', '.join(missing)}")

    def maybe(value, where):  # evidence: string simples vale para os três; texto localizado precisa dos três
        if isinstance(value, dict):
            need(value, where)

    need(analysis.get("verdict"), "verdict")
    for dim, text in (analysis.get("dimension_summaries") or {}).items():
        need(text, f"dimension_summaries.{dim}")
    for key, override in (analysis.get("signals") or {}).items():
        for field in LOCALIZED_FIELDS:
            need(override.get(field), f"signals.{key}.{field}")
        maybe(override.get("evidence"), f"signals.{key}.evidence")
    for n, review in enumerate(analysis.get("review") or []):
        for field in LOCALIZED_FIELDS:
            need(review.get(field), f"review[{n}].{field}")
        maybe(review.get("evidence"), f"review[{n}].evidence")
    for side in ("regressions", "improvements"):
        for n, item in enumerate((analysis.get("changes") or {}).get(side, [])):
            need(item.get("title"), f"changes.{side}[{n}].title")
            need(item.get("detail"), f"changes.{side}[{n}].detail")


# ---------------------------------------------------------------- HTML

def render_html(data: dict, root: Path, config: dict) -> str:
    """O template com os dados e a fonte embutidos: um arquivo só, que abre em qualquer lugar."""
    template = (ASSETS / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    pattern = re.compile(r'(<script id="report-data" type="application/json">)(.*?)(</script>)', re.S)
    if not pattern.search(template):
        raise HealthError("o template não tem o bloco <script id=\"report-data\">")
    html = pattern.sub(lambda m: m.group(1) + "\n" + payload + "\n" + m.group(3), template, count=1)
    font = root / config.get("project", {}).get("font", "")
    if font.is_file():
        uri = "data:font/woff2;base64," + base64.b64encode(font.read_bytes()).decode("ascii")
        html = html.replace("url(__FONT__)", f"url({uri})")
    else:
        html = html.replace('src: url(__FONT__) format("woff2");', "src: local(\"Inter\");")
    title = f"Repository health · {data['meta']['repo']} · {data['meta']['commit']}"
    return re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1)


def now_iso() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()
