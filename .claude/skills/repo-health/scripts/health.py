"""repo-health: mede a saúde do repositório e gera o relatório HTML.

Uso (da raiz do repositório; <plugin> é a pasta do plugin):
    python <plugin>/scripts/health.py collect [--quick] [--offline]   mede e cria uma execução em .claude/repo-health/runs/
    python <plugin>/scripts/health.py signals [RUN]                    lista os sinais medidos (entrada da análise)
    python <plugin>/scripts/health.py check [RUN]                      confere o findings.json da análise
    python <plugin>/scripts/health.py build [RUN] [--no-record]        nota + data.json + index.html (+ histórico)
    python <plugin>/scripts/health.py shots [RUN]                      PNG de cada página, para olhar
    python <plugin>/scripts/health.py accept KEY --reason "..."        aceita um achado na baseline
    python <plugin>/scripts/health.py unaccept KEY                     tira da baseline
    python <plugin>/scripts/health.py status                           execuções e baseline

RUN é o nome da pasta em runs/ (padrão: a mais recente). Só biblioteca padrão; os testes rodam com o comando do
config.json. Saída esperada do build: "relatório: <caminho>/index.html".
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import DATA_DIR_NAME, LANGS, HealthError, find_repo_root, load_json, save_json, tr  # noqa: E402

PAGES = ("overview", "changes", "dimensions", "findings", "checks", "architecture", "hotspots", "tests", "deps", "method")
BROWSERS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
)


class Workspace:
    """Os arquivos do repo-health dentro do repositório (.claude/repo-health/)."""

    def __init__(self, root: Path):
        self.root = root
        self.dir = root / DATA_DIR_NAME
        self.runs = self.dir / "runs"
        config = load_json(self.dir / "config.json")
        if config is None:
            raise HealthError(f"falta {self.dir / 'config.json'}: copie o modelo de <plugin>/assets/config.example.json")
        self.config = config

    @property
    def baseline_path(self) -> Path:
        return self.dir / "baseline.json"

    @property
    def history_path(self) -> Path:
        return self.dir / "history.json"

    def baseline(self) -> dict:
        return load_json(self.baseline_path, {"accepted": {}})

    def history(self) -> dict:
        return load_json(self.history_path, {"runs": []})

    def run_dir(self, name: str | None) -> Path:
        if name:
            path = self.runs / name
            if not path.is_dir():
                raise HealthError(f"execução {name} não existe em {self.runs}")
            return path
        runs = sorted(p for p in self.runs.glob("*") if (p / "snapshot.json").exists()) if self.runs.exists() else []
        if not runs:
            raise HealthError("nenhuma execução ainda: rode o collect primeiro")
        return runs[-1]


# ---------------------------------------------------------------- comandos

def cmd_collect(ws: Workspace, args) -> int:
    from collect import Collector

    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    with tempfile.TemporaryDirectory(prefix="repo-health-") as work:
        snapshot = Collector(ws.root, ws.config, quick=args.quick, offline=args.offline, work=Path(work)).collect()
    run = ws.runs / f"{stamp}-{snapshot['meta']['commit'] or 'sem-commit'}"
    save_json(run / "snapshot.json", snapshot)
    tests = snapshot.get("tests") or {}
    print(f"execução: {run.relative_to(ws.root).as_posix()}")
    if tests.get("ran"):
        print(f"testes: {tests['passed']} aprovados, {tests['failed']} falharam, {tests['errors']} erros, {tests['skipped']} pulados "
              f"em {tests['duration_s']} s; cobertura {(tests.get('coverage') or {}).get('total', '?')}%")
    for check in snapshot["checks"]:
        print(f"  {check['status']:<5} {check['id']:<16} {tr(check['detail'], 'pt')[:110]}")
    print(f"{len(snapshot['signals'])} sinais em {snapshot['meta']['duration_s']} s")
    return 0


def cmd_signals(ws: Workspace, args) -> int:
    run = ws.run_dir(args.run)
    snapshot = load_json(run / "snapshot.json")
    baseline = ws.baseline().get("accepted", {})
    previous = next((h for h in reversed(ws.history().get("runs", [])) if h.get("run_id") != run.name), None)
    for s in sorted(snapshot["signals"], key=lambda s: (s["dimension"], s["severity"], s["key"])):
        mark = "aceito" if s["key"] in baseline else ("persistente" if previous and s["key"] in previous.get("findings", {}) else "novo")
        print(f"{s['severity']:<11} {s['dimension']:<12} -{s['penalty']:<4} {mark:<11} {s['key']}")
        print(f"{'':>12}{tr(s['title'], 'pt')}  [{s['location']}]")
    print(f"\n{len(snapshot['signals'])} sinais · snapshot: {(run / 'snapshot.json').relative_to(ws.root).as_posix()}")
    return 0


def cmd_check(ws: Workspace, args) -> int:
    from report import check_analysis

    run = ws.run_dir(args.run)
    analysis = load_json(run / "findings.json")
    if analysis is None:
        print(f"sem análise ainda: {run.relative_to(ws.root).as_posix()}/findings.json não existe (o build usa os textos padrão)")
        return 0
    errors, warnings = check_analysis(analysis, load_json(run / "snapshot.json"), ws.config, ws.root)
    for item in errors:
        print("ERRO   " + item)
    for item in warnings:
        print("aviso  " + item)
    print("análise ok" if not errors else f"{len(errors)} erros")
    return 1 if errors else 0


def cmd_build(ws: Workspace, args) -> int:
    from report import ReportBuilder, check_analysis, render_html

    run = ws.run_dir(args.run)
    snapshot = load_json(run / "snapshot.json")
    analysis = load_json(run / "findings.json")
    if analysis is not None:
        errors, _ = check_analysis(analysis, snapshot, ws.config, ws.root)
        if errors:
            raise HealthError("findings.json com erros; rode o check:\n  " + "\n  ".join(errors))
    history = ws.history()
    builder = ReportBuilder(ws.root, ws.config, snapshot, analysis, ws.baseline(), history, run.name)
    data = builder.build()
    save_json(run / "data.json", data)
    (run / "index.html").write_text(render_html(data, ws.root, ws.config), encoding="utf-8")
    if builder.partial and not args.record_partial and not args.no_record:
        print("aviso  execução parcial (não mediu: " + ", ".join(tr(n, "pt") for n in data["meta"]["unmeasured"]) + "): fora do histórico, "
              "para não parecer que esses problemas foram resolvidos. Use --record-partial para gravar mesmo assim.")
    elif not args.no_record:
        entries = [h for h in history.get("runs", []) if h.get("run_id") != run.name]
        entries.append(builder.history_entry(data))
        save_json(ws.history_path, {"runs": entries})
    for warning in builder.warnings:
        print("aviso  " + warning)
    score = data["score"]
    delta = "" if score["previous"] is None else f" ({score['overall'] - score['previous']:+d} desde {data['meta']['previous']['commit']})"
    print(f"score {score['overall']}/100{delta}; " + ", ".join(f"{tr(d['name'], 'pt')} {d['score']}" for d in data["dimensions"]))
    counts = {s: sum(f["severity"] == s and f["status"] != "accepted" for f in data["findings"]) for s in ("critical", "warning", "improvement")}
    print(f"achados em aberto: {counts['critical']} críticos, {counts['warning']} de atenção, {counts['improvement']} melhorias"
          f"{'' if analysis else ' (sem análise: textos padrão)'}")
    print(f"relatório: {(run / 'index.html').as_posix()}")
    return 0


def cmd_shots(ws: Workspace, args) -> int:
    run = ws.run_dir(args.run)
    page = run / "index.html"
    if not page.exists():
        raise HealthError("rode o build antes")
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if browser is None:
        raise HealthError("nenhum Edge ou Chrome encontrado para tirar as fotos")
    out = run / "shots"
    out.mkdir(exist_ok=True)
    jobs = []
    for name in args.pages or PAGES:
        profile = tempfile.mkdtemp(prefix="repo-health-shot-")
        target = out / (f"{name}.png" if args.lang == "en" else f"{name}.{args.lang}.png")
        url = page.resolve().as_uri() + f"?lang={args.lang}#{name}"
        jobs.append((target, subprocess.Popen(
            [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
             f"--window-size={args.width},{args.height}", "--virtual-time-budget=4000", f"--screenshot={target}", url],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)))
    for target, process in jobs:
        try:
            process.wait(timeout=180)
        except subprocess.TimeoutExpired:
            process.kill()
        print(("ok     " if target.exists() else "falhou ") + target.as_posix())
    return 0


def cmd_accept(ws: Workspace, args) -> int:
    baseline = ws.baseline()
    fingerprint = ""
    try:
        snapshot = load_json(ws.run_dir(None) / "snapshot.json")
        found = next((s for s in snapshot["signals"] if s["key"] == args.key), None)
        if found is None:
            data = load_json(ws.run_dir(None) / "data.json", {})
            found = next((f for f in data.get("findings", []) if f["key"] == args.key), None)
        if found is None:
            raise HealthError(f"a chave {args.key} não aparece na última execução; confira com o comando signals")
        fingerprint = found.get("fingerprint", "")
    except HealthError:
        if not args.force:
            raise
    baseline.setdefault("accepted", {})[args.key] = {
        "reason": args.reason, "fingerprint": fingerprint, "date": dt.date.today().isoformat()}
    save_json(ws.baseline_path, baseline)
    print(f"aceito: {args.key}" + (f" (vale enquanto o conteúdo não mudar: {fingerprint})" if fingerprint else ""))
    return 0


def cmd_unaccept(ws: Workspace, args) -> int:
    baseline = ws.baseline()
    if baseline.get("accepted", {}).pop(args.key, None) is None:
        raise HealthError(f"{args.key} não está na baseline")
    save_json(ws.baseline_path, baseline)
    print(f"removido da baseline: {args.key}")
    return 0


def cmd_status(ws: Workspace, args) -> int:
    history = ws.history().get("runs", [])
    for h in history[-10:]:
        print(f"{h['date']}  {h['commit']}  score {h['score']}  ({h['run_id']})")
    if not history:
        print("nenhuma execução no histórico")
    accepted = ws.baseline().get("accepted", {})
    print(f"\nbaseline: {len(accepted)} achados aceitos")
    for key, entry in sorted(accepted.items()):
        print(f"  {key}  · {entry.get('reason', '')}  ({entry.get('date', '')})")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="health.py", description="Saúde do repositório: coleta, relatório e baseline.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("collect", help="mede o repositório e cria uma execução")
    p.add_argument("--quick", action="store_true", help="não roda a suíte de testes")
    p.add_argument("--offline", action="store_true", help="não consulta a rede (versões novas e alertas)")
    for name in ("signals", "check"):
        sub.add_parser(name).add_argument("run", nargs="?")
    p = sub.add_parser("build", help="calcula a nota e escreve data.json e index.html")
    p.add_argument("run", nargs="?")
    p.add_argument("--no-record", action="store_true", help="não grava no histórico")
    p.add_argument("--record-partial", action="store_true", help="grava no histórico mesmo se a execução foi parcial")
    p = sub.add_parser("shots", help="tira um PNG de cada página do relatório")
    p.add_argument("run", nargs="?")
    p.add_argument("--pages", nargs="*")
    p.add_argument("--width", type=int, default=1440)
    p.add_argument("--height", type=int, default=1500)
    p.add_argument("--lang", choices=LANGS, default="en", help="idioma do relatório nas fotos (padrão: en)")
    p = sub.add_parser("accept", help="aceita um achado na baseline")
    p.add_argument("key")
    p.add_argument("--reason", required=True)
    p.add_argument("--force", action="store_true", help="aceita mesmo sem a chave na última execução")
    sub.add_parser("unaccept").add_argument("key")
    sub.add_parser("status")
    args = parser.parse_args(argv)

    try:
        ws = Workspace(find_repo_root(Path.cwd()))
        return globals()["cmd_" + args.command](ws, args)
    except HealthError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
