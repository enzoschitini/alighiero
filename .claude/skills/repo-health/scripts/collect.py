"""Coletor: mede o repositório e grava snapshot.json. Determinístico; não usa modelo nem interpreta nada.

As medidas genéricas (testes, cobertura, tamanho, complexidade, frequência de mudança, dependências, segredos)
ficam aqui. As regras que só existem neste repositório ficam em checks.py. Cada parte que falha vira um check
"skip" com o motivo, em vez de derrubar a coleta inteira.
"""

from __future__ import annotations

import ast
import datetime as dt
import json
import re
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from common import L, Check, Signal, ljoin, lmap, plural, rel, read_text, run

SCHEMA_VERSION = "1.0"

# Grupos de sinais (prefixo da chave) que cada medida produz. Se a medida não rodou, esses grupos ficam
# "não medidos": a ausência deles não quer dizer que o problema foi resolvido.
MEASURE_GROUPS = {
    "tests": ("tests", "tests-failing", "coverage"),
    "audit": ("advisory",),
    "deps": ("dep-major", "dep-minor"),
    "deps-outdated": ("dep-major", "dep-minor"),
}
MEASURE_NAMES = {"tests": L("tests and coverage", "testes e cobertura", "test e copertura"),
                 "audit": L("security advisories", "alertas de segurança", "avvisi di sicurezza"),
                 "deps": L("new versions", "versões novas", "nuove versioni"),
                 "deps-outdated": L("new versions", "versões novas", "nuove versioni")}


AUDIT_NAME = L("No security advisories in dependencies", "Nenhum alerta de segurança nas dependências",
               "Nessun avviso di sicurezza nelle dipendenze")


# ---------------------------------------------------------------- arquivos

def code_files(root: Path, config: dict, suffixes: tuple[str, ...]) -> list[Path]:
    """Arquivos de código sob code.root, sem os caminhos de code.exclude (trechos de caminho, com barras normais)."""
    base = root / config["code"]["root"]
    excludes = config["code"]["exclude"]
    found = []
    for path in sorted(base.rglob("*")):
        if path.suffix not in suffixes or not path.is_file():
            continue
        text = "/" + rel(path, root) + "/"
        if any(part in text for part in excludes):
            continue
        found.append(path)
    return found


def code_lines(text: str, suffix: str) -> int:
    """Linhas de código: sem linhas em branco nem linhas só de comentário."""
    mark = "#" if suffix == ".py" else "//"
    return sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith(mark))


# ---------------------------------------------------------------- complexidade

class _Complexity(ast.NodeVisitor):
    """Complexidade ciclomática (McCabe) de cada função, sem entrar nas funções e classes de dentro."""

    BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler, ast.match_case)

    def __init__(self):
        self.functions: list[tuple[str, int, int]] = []  # (nome, linha, complexidade)
        self._prefix: list[str] = []

    def _score(self, node) -> int:
        total = 1
        stack = list(ast.iter_child_nodes(node))
        while stack:
            child = stack.pop()
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(child, self.BRANCHES):
                total += 1
            elif isinstance(child, ast.BoolOp):
                total += len(child.values) - 1
            elif isinstance(child, ast.comprehension):
                total += 1 + len(child.ifs)
            stack.extend(ast.iter_child_nodes(child))
        return total

    def _function(self, node):
        name = ".".join([*self._prefix, node.name])
        self.functions.append((name, node.lineno, self._score(node)))
        self._prefix.append(node.name)
        self.generic_visit(node)
        self._prefix.pop()

    visit_FunctionDef = _function
    visit_AsyncFunctionDef = _function

    def visit_ClassDef(self, node):
        self._prefix.append(node.name)
        self.generic_visit(node)
        self._prefix.pop()


def function_complexity(text: str) -> list[tuple[str, int, int]]:
    """(nome, linha, complexidade) de cada função do código; vazio se não compila."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    visitor = _Complexity()
    visitor.visit(tree)
    return visitor.functions


# ---------------------------------------------------------------- coletor

class Collector:
    """Faz todas as medidas e monta o snapshot.

    Parâmetros:
        root: raiz do repositório.
        config: o config.json do repositório.
        quick: não roda a suíte de testes (usa a última, se houver).
        offline: não consulta a rede (dependências desatualizadas e alertas).
        work: pasta temporária desta coleta.
    """

    def __init__(self, root: Path, config: dict, quick: bool = False, offline: bool = False, work: Path | None = None):
        self.root = root
        self.config = config
        self.quick = quick
        self.offline = offline
        self.work = work or Path(tempfile.mkdtemp(prefix="repo-health-"))
        self.tools: dict[str, str] = {}
        self.checks: list[Check] = []

    # ---------- execução

    def collect(self) -> dict:
        """Todas as medidas, na ordem; devolve o snapshot."""
        start = time.monotonic()
        meta = self.meta()
        steps = [
            ("tests", self.tests), ("size", self.size), ("hotspots", self.hotspots),
            ("dependencies", self.dependencies), ("security", self.security), ("todo", self.todo),
        ]
        snapshot: dict = {"schema_version": SCHEMA_VERSION, "meta": meta}
        for name, step in steps:
            try:
                snapshot[name] = step()
            except Exception as error:  # uma medida quebrada não derruba as outras
                snapshot[name] = None
                failure = f"{type(error).__name__}: {error}"
                self.checks.append(Check(f"collector-{name}", L(f"Collection: {name}", f"Coleta: {name}", f"Raccolta: {name}"), "skip",
                                         L(f"the measurement failed: {failure}", f"a medida falhou: {failure}",
                                           f"la misurazione è fallita: {failure}"), "collect.py"))

        from checks import ProjectChecks  # depois das medidas: alguns checks usam o resultado delas
        project = ProjectChecks(self.root, self.config, snapshot, self.tools)
        snapshot["architecture"] = project.architecture()
        self.checks += project.run_all()

        skipped = [c.id for c in self.checks if c.status == "skip"]
        if self.offline and "audit" not in {c.id for c in self.checks}:
            skipped.append("audit")
        meta["unmeasured"] = sorted({g for cid in skipped for g in MEASURE_GROUPS.get(cid, ())} |
                                    {g for c in self.checks if c.status == "skip" for g in self._check_groups(c)})
        names = {}
        for cid in skipped:
            name = MEASURE_NAMES.get(cid, cid)
            names[name["en"] if isinstance(name, dict) else name] = name
        meta["unmeasured_names"] = [names[k] for k in sorted(names)]
        snapshot["checks"] = [c.to_dict() for c in self.checks]
        snapshot["signals"] = [s.to_dict() for c in self.checks for s in c.signals]
        meta["tools"] = [{"name": k, "version": v} for k, v in self.tools.items()]
        meta["duration_s"] = round(time.monotonic() - start, 1)
        return snapshot

    @staticmethod
    def _check_groups(check: Check) -> set[str]:
        """Grupos de um check do projeto que não rodou: o próprio id, que é o prefixo das chaves dele."""
        return {check.id} if not check.id.startswith("collector-") else set()

    def add(self, check: Check) -> Check:
        self.checks.append(check)
        return check

    def git(self, *args: str, timeout: float = 60) -> str:
        code, out, _, _ = run(["git", *args], self.root, timeout)
        return out.strip() if code == 0 else ""

    # ---------- meta

    def meta(self) -> dict:
        self.tools["git"] = self.git("--version").replace("git version ", "")
        code, out, _, _ = run(["uv", "--version"], self.root, 20)
        if code == 0:
            self.tools["uv"] = out.split()[1]
        dirty = [line for line in self.git("status", "--porcelain").splitlines() if line.strip()]
        return {
            "repo": self.config.get("repo_name") or self.root.name,
            "branch": self.git("rev-parse", "--abbrev-ref", "HEAD"),
            "commit": self.git("rev-parse", "--short", "HEAD"),
            "commit_full": self.git("rev-parse", "HEAD"),
            "commit_subject": self.git("log", "-1", "--format=%s"),
            "generated_at": dt.datetime.now().replace(microsecond=0).isoformat(),
            "dirty_files": len(dirty),
            "dirty": [line[3:] for line in dirty][:50],
        }

    # ---------- testes

    def tests(self) -> dict:
        cfg = self.config["tests"]
        check = self.add(Check("tests", L("Test suite passes", "Suíte de testes passa", "La suite di test passa"),
                               source=" ".join(cfg["command"][-4:])))
        if self.quick:
            check.status = "skip"
            check.detail = L("quick mode: the suite did not run", "modo rápido: a suíte não rodou", "modalità rapida: la suite non è stata eseguita")
            return {"ran": False}
        junit, cov = self.work / "junit.xml", self.work / "coverage.json"
        cmd = [*cfg["command"], f"--junitxml={junit}"]
        if cfg.get("coverage_source"):
            cmd += [f"--cov={cfg['coverage_source']}", f"--cov-report=json:{cov}"]
        code, out, err, seconds = run(cmd, self.root, cfg.get("timeout_s", 1200))
        _, vout, verr, _ = run([*cfg["command"][:cfg["command"].index("pytest") + 1], "--version"], self.root, 60) \
            if "pytest" in cfg["command"] else (0, "", "", 0)
        version = re.search(r"pytest[- ](\d+\.\d+(?:\.\d+)?)", vout + verr)
        self.tools["pytest"] = version.group(1) if version else ""
        if not junit.exists():
            check.status = "fail"
            check.detail = L(f"the suite never ran (exit code {code})", f"a suíte não chegou a rodar (código {code})",
                             f"la suite non è partita (codice {code})")
            tail = "\n".join((err or out).strip().splitlines()[-12:])
            check.signals.append(Signal(
                "tests:not-run", "tests", "critical", L("The test suite did not run", "A suíte de testes não rodou", "La suite di test non è stata eseguita"),
                location=" ".join(cfg["command"]),
                detail=L("pytest ended without writing the JUnit report; no test was measured.",
                         "O pytest terminou sem gerar o relatório JUnit; nenhum teste foi medido.",
                         "pytest è terminato senza scrivere il report JUnit; nessun test è stato misurato."),
                evidence=tail,
                recommendation=L("Run the command by hand and fix the collection or environment error.",
                                 "Rodar o comando à mão e corrigir o erro de coleta ou de ambiente.",
                                 "Eseguire il comando a mano e correggere l'errore di raccolta o di ambiente."),
                penalty=40, source="pytest"))
            return {"ran": False, "exit_code": code}

        result = self._parse_junit(junit, seconds)
        coverage = self._parse_coverage(cov) if cov.exists() else None
        if coverage is not None:
            self.tools["coverage"] = "pytest-cov"
        result["coverage"] = coverage

        by_file = defaultdict(list)
        for failure in result["failing"]:
            by_file[failure["file"]].append(failure)
        for file, failures in sorted(by_file.items()):
            names = [f["name"].split("::", 1)[-1] for f in failures]
            short, n, listed = file.rsplit('/', 1)[-1], len(failures), ", ".join(names)
            check.signals.append(Signal(
                f"tests-failing:{file}", "tests", "critical",
                ljoin("", [plural(n, ("{n} test failing in ", "{n} tests failing in "), ("{n} teste falhando em ", "{n} testes falhando em "),
                                  ("{n} test fallito in ", "{n} test falliti in ")), short]),
                location=file,
                detail=L(f"Tests that failed in this run: {listed}.", f"Testes que falharam nesta execução: {listed}.",
                         f"Test falliti in questa esecuzione: {listed}."),
                evidence="\n".join(f"FAILED {f['name']}\n  {f['reason']}" for f in failures[:6]),
                recommendation=L(f"Run the file on its own (uv run python -m pytest {file}) and fix the code or the test.",
                                 f"Rodar o arquivo isolado (uv run python -m pytest {file}) e corrigir o código ou o teste.",
                                 f"Eseguire il file da solo (uv run python -m pytest {file}) e correggere il codice o il test."),
                penalty=10 + 2 * (len(failures) - 1), fingerprint=",".join(sorted(names)), source="pytest"))
        failed, errors = result["failed"], result["errors"]
        check.status = "fail" if failed or errors else "pass"
        ok, skip, secs = result["passed"], result["skipped"], f"{result['duration_s']:.0f}"
        check.detail = L(f"{ok} passed, {failed} failed, {errors} errors, {skip} skipped in {secs} s",
                         f"{ok} aprovados, {failed} falharam, {errors} erros, {skip} pulados em {secs} s",
                         f"{ok} superati, {failed} falliti, {errors} errori, {skip} saltati in {secs} s")
        check.facts = {k: result[k] for k in ("passed", "failed", "errors", "skipped", "duration_s")}

        target = self.config["tests"].get("coverage_target")
        if coverage and target and coverage["total"] < target:
            gap = target - coverage["total"]
            lowest = sorted(coverage["packages"], key=lambda p: p["percent"])[:3]
            total, src = coverage["total"], self.config["tests"]["coverage_source"]
            worst = ", ".join(f"{p['package']} ({p['percent']:.0f}%)" for p in lowest)
            rows = sorted(coverage["packages"], key=lambda p: p["percent"])
            table = lambda word: "\n".join(f"{p['package']:<16} {p['percent']:5.1f}%  {p['covered']}/{p['statements']} {word}" for p in rows)
            check.signals.append(Signal(
                "coverage:below-target", "tests", "warning" if gap > 5 else "improvement",
                L(f"Coverage at {total:.0f}%, below the {target}% target", f"Cobertura de {total:.0f}%, abaixo da meta de {target}%",
                  f"Copertura al {total:.0f}%, sotto l'obiettivo del {target}%"),
                location=src,
                detail=L(f"The suite covers {total:.1f}% of the lines in {src}/. Least covered packages: {worst}.",
                         f"A suíte cobre {total:.1f}% das linhas de {src}/. Os pacotes menos cobertos: {worst}.",
                         f"La suite copre il {total:.1f}% delle righe di {src}/. Pacchetti meno coperti: {worst}."),
                evidence=L(table("lines"), table("linhas"), table("righe")),
                recommendation=L("Start with the least covered packages that change often (see Hotspots).",
                                 "Começar pelos pacotes de menor cobertura que mudam com frequência (ver Hotspots).",
                                 "Partire dai pacchetti meno coperti che cambiano spesso (vedi Hotspot)."),
                effort="L", penalty=round(min(15.0, gap / 2), 1), source="pytest-cov"))
        return result

    def _test_file(self, classname: str) -> str:
        """Arquivo do teste a partir do classname do JUnit (tests.x.test_y ou tests.x.test_y.Classe)."""
        parts = classname.split(".")
        for cut in range(len(parts), 0, -1):
            candidate = "/".join(parts[:cut]) + ".py"
            if (self.root / candidate).exists():
                return candidate
        return "/".join(parts) + ".py"

    def _parse_junit(self, path: Path, wall: float) -> dict:
        tree = ET.parse(path)
        passed = failed = errors = skipped = 0
        failing, per_file = [], defaultdict(float)
        for case in tree.iter("testcase"):
            classname = case.get("classname", "")
            file = self._test_file(classname) if classname else case.get("name", "?")
            per_file[file] += float(case.get("time") or 0)
            problem = case.find("failure") if case.find("failure") is not None else case.find("error")
            if problem is not None:
                if problem.tag == "failure":
                    failed += 1
                else:
                    errors += 1
                message = (problem.get("message") or problem.text or "").strip().splitlines()
                failing.append({"name": f"{file}::{case.get('name')}", "file": file,
                                "reason": (message[0] if message else problem.tag)[:240], "kind": problem.tag})
            elif case.find("skipped") is not None:
                skipped += 1
            else:
                passed += 1
        suites = list(tree.iter("testsuite"))
        duration = sum(float(s.get("time") or 0) for s in suites) or wall
        slowest = sorted(per_file.items(), key=lambda item: -item[1])[:8]
        return {"ran": True, "passed": passed, "failed": failed, "errors": errors, "skipped": skipped,
                "duration_s": round(duration, 1), "failing": failing,
                "slowest": [{"file": f.removeprefix("tests/"), "s": round(s, 1)} for f, s in slowest],
                "files": len(per_file)}

    def _parse_coverage(self, path: Path) -> dict:
        data = json.loads(path.read_text(encoding="utf-8"))
        packages = defaultdict(lambda: [0, 0])
        source = self.config["tests"]["coverage_source"]
        for name, info in data["files"].items():
            parts = name.replace("\\", "/").split("/")
            package = parts[1] if len(parts) > 2 and parts[0] == source else "(root)"
            packages[package][0] += info["summary"]["covered_lines"]
            packages[package][1] += info["summary"]["num_statements"]
        rows = [{"package": p, "covered": c, "statements": n, "percent": round(100 * c / n, 1)}
                for p, (c, n) in sorted(packages.items()) if n]
        return {"total": round(data["totals"]["percent_covered"], 1), "packages": rows}

    # ---------- tamanho

    def size(self) -> list[dict]:
        totals = defaultdict(lambda: {"py": 0, "js": 0, "files": 0})
        base = self.root / self.config["code"]["root"]
        for path in code_files(self.root, self.config, (".py", ".js")):
            parts = path.relative_to(base).parts
            package = parts[0] if len(parts) > 1 else "(root)"
            kind = "py" if path.suffix == ".py" else "js"
            totals[package][kind] += code_lines(read_text(path), path.suffix)
            totals[package]["files"] += 1
        rows = [{"module": name, **values} for name, values in totals.items()]
        return sorted(rows, key=lambda r: -(r["py"] + r["js"]))

    # ---------- hotspots e complexidade

    def churn(self) -> Counter:
        days = self.config["hotspots"]["days"]
        log = self.git("log", f"--since={days}.days", "--name-only", "--format=", "--", self.config["code"]["root"], timeout=120)
        return Counter(line.strip() for line in log.splitlines() if line.strip())

    def hotspots(self) -> dict:
        cfg = self.config["hotspots"]
        churn = self.churn()
        limit, max_lines = cfg["function_complexity_limit"], cfg["file_lines_limit"]
        zone = cfg["zone"]
        files, complex_functions = [], []
        check = self.add(Check("complexity", L("Functions and files within size limits", "Funções e arquivos dentro dos limites de tamanho",
                                               "Funzioni e file entro i limiti di dimensione"),
                               source=L(f"complexity ≤ {limit} · file ≤ {max_lines} lines", f"complexidade ≤ {limit} · arquivo ≤ {max_lines} linhas",
                                        f"complessità ≤ {limit} · file ≤ {max_lines} righe")))
        listing = lambda items, line, cx: "\n".join(f"{f}  {line} {n}  {cx} {c}" for f, n, c in sorted(items, key=lambda x: -x[2])[:6])
        list_l = lambda items: L(listing(items, "line", "complexity"), listing(items, "linha", "complexidade"), listing(items, "riga", "complessità"))
        for path in code_files(self.root, self.config, (".py",)):
            text = read_text(path)
            name = rel(path, self.root)
            functions = function_complexity(text)
            loc = code_lines(text, ".py")
            top = max((c for _, _, c in functions), default=0)
            files.append({"file": name, "churn": churn.get(name, 0), "complexity": top, "loc": loc})
            over = [(f, line, c) for f, line, c in functions if c > limit]
            complex_functions += [{"file": name, "function": f, "line": line, "complexity": c} for f, line, c in over]
            in_zone = churn.get(name, 0) >= zone["churn"] and top >= zone["complexity"]
            if in_zone:
                worst = max(over or functions, key=lambda item: item[2])
                short, commits, days = name.rsplit('/', 1)[-1], churn[name], cfg["days"]
                check.signals.append(Signal(
                    f"hotspot:{name}", "maintain", "warning",
                    L(f"Hotspot: {short} changes often and is complex", f"Hotspot: {short} muda muito e é complexo",
                      f"Hotspot: {short} cambia spesso ed è complesso"),
                    location=f"{name}:{worst[1]}",
                    detail=L(f"{commits} commits in {days} days and a function with complexity {top} ({worst[0]}). "
                             "Files like this hold most of the bugs.",
                             f"{commits} commits em {days} dias e uma função com complexidade {top} ({worst[0]}). "
                             "Arquivos assim concentram a maior parte dos bugs.",
                             f"{commits} commit in {days} giorni e una funzione con complessità {top} ({worst[0]}). "
                             "File così concentrano la maggior parte dei bug."),
                    evidence=list_l(over),
                    recommendation=L("Split the most complex functions and cover them with tests before the next change.",
                                     "Quebrar as funções mais complexas e cobrir com testes antes da próxima mudança.",
                                     "Spezzare le funzioni più complesse e coprirle con test prima della prossima modifica."),
                    effort="M", fingerprint=str(top), source="hotspots"))
            elif over:
                short = name.rsplit('/', 1)[-1]
                check.signals.append(Signal(
                    f"complex:{name}", "maintain", "improvement",
                    ljoin("", [plural(len(over), ("{n} function", "{n} functions"), ("{n} função", "{n} funções"), ("{n} funzione", "{n} funzioni")),
                               L(f" above complexity {limit} in {short}", f" acima da complexidade {limit} em {short}",
                                 f" sopra la complessità {limit} in {short}")]),
                    location=f"{name}:{over[0][1]}",
                    detail=L("Functions with many paths are hard to test and to change safely.",
                             "Funções com muitos caminhos são difíceis de testar e de mudar com segurança.",
                             "Le funzioni con molti percorsi sono difficili da testare e da modificare in sicurezza."),
                    evidence=list_l(over),
                    recommendation=L("Extract the branches into smaller functions next time you touch the file.",
                                     "Extrair os ramos em funções menores na próxima vez que mexer no arquivo.",
                                     "Estrarre i rami in funzioni più piccole la prossima volta che si tocca il file."),
                    penalty=1.0, source="complexidade"))
            if loc > max_lines:
                short = name.rsplit('/', 1)[-1]
                check.signals.append(Signal(
                    f"large-file:{name}", "maintain", "improvement",
                    L(f"{short} has {loc} lines of code", f"{short} tem {loc} linhas de código", f"{short} ha {loc} righe di codice"),
                    location=name,
                    detail=L(f"Above the {max_lines}-line limit: the file probably has more than one responsibility.",
                             f"Acima do limite de {max_lines} linhas: o arquivo provavelmente tem mais de uma responsabilidade.",
                             f"Sopra il limite di {max_lines} righe: probabilmente il file ha più di una responsabilità."),
                    evidence=L(f"{loc} lines of code (no blanks or comments)", f"{loc} linhas de código (sem brancos e comentários)",
                               f"{loc} righe di codice (senza righe vuote e commenti)"),
                    recommendation=L("Split the responsibilities into their own modules.", "Separar as responsabilidades em módulos próprios.",
                                     "Separare le responsabilità in moduli propri."),
                    effort="M", penalty=1.5, source="tamanho"))
        zone_count = sum(1 for f in files if f["churn"] >= zone["churn"] and f["complexity"] >= zone["complexity"])
        check.status = "warn" if check.signals else "pass"
        nf = len(complex_functions)
        check.detail = (L(f"{nf} functions above {limit}; {zone_count} files in the risk zone",
                          f"{nf} funções acima de {limit}; {zone_count} arquivos na zona de risco",
                          f"{nf} funzioni sopra {limit}; {zone_count} file nella zona di rischio")
                        if check.signals else L("no function or file above the limits", "nenhuma função ou arquivo acima dos limites",
                                                "nessuna funzione o file sopra i limiti"))
        ranked = sorted((f for f in files if f["churn"] > 0), key=lambda f: -(f["churn"] * max(f["complexity"], 1)))
        return {"files": ranked[: cfg["top"]], "zone": zone, "days": cfg["days"],
                "complex_functions": sorted(complex_functions, key=lambda f: -f["complexity"])[:40],
                "python_files": len(files)}

    # ---------- dependências

    def dependencies(self) -> dict:
        cfg = self.config["dependencies"]
        pyproject = tomllib.loads(read_text(self.root / "pyproject.toml"))
        lock_path = self.root / "uv.lock"
        lock = tomllib.loads(read_text(lock_path)) if lock_path.exists() else {"package": []}
        locked = {self._norm(p["name"]): p.get("version", "") for p in lock.get("package", [])}
        direct = {}
        for spec in pyproject.get("project", {}).get("dependencies", []):
            name = self._norm(re.split(r"[<>=!~;\[ ]", spec, maxsplit=1)[0])
            direct[name] = spec

        outdated = {}
        if cfg.get("outdated") and not self.offline:
            code, out, err, _ = run(["uv", "pip", "list", "--outdated", "--format", "json"], self.root, 180)
            if code == 0 and out.strip():
                for item in json.loads(out):
                    outdated[self._norm(item["name"])] = item["latest_version"]
            else:
                self.add(Check("deps-outdated", L("New versions lookup", "Consulta de versões novas", "Ricerca di nuove versioni"), "skip",
                               (err or "no response").strip()[:200], "uv pip list --outdated"))

        rows = []
        for name, spec in sorted(direct.items()):
            current = locked.get(name, "")
            latest = outdated.get(name)
            if not latest:
                continue
            note = L(f"Capped in pyproject.toml ({spec}).", f"Limitado no pyproject.toml ({spec}).",
                     f"Limitato in pyproject.toml ({spec}).") if "<" in spec else ""
            rows.append({"name": name, "current": current, "latest": latest, "kind": self._kind(current, latest),
                         "advisory": None, "note": note, "direct": True})
        for folder in cfg.get("vendored", []):
            for path in sorted((self.root / folder).glob("*.js")):
                head = read_text(path)[:400]
                version = re.search(r"v?(\d+\.\d+\.\d+)", head)
                rows.append({"name": path.stem, "vendored": True, "current": version.group(1) if version else "?",
                             "latest": "—", "kind": "unknown", "advisory": None, "direct": True,
                             "note": L(f"Copied into {folder}; uv does not track it. Check by hand.",
                                       f"Copiado em {folder}; o uv não acompanha. Conferir à mão.",
                                       f"Copiato in {folder}; uv non lo segue. Controllare a mano.")})

        advisories = self.audit() if cfg.get("audit") and not self.offline else None
        if advisories:
            by_name = {r["name"]: r for r in rows}
            for adv in advisories:
                row = by_name.get(adv["name"])
                if row is None:
                    row = {"name": adv["name"], "current": adv["version"], "latest": adv["fix"] or "—",
                           "kind": self._kind(adv["version"], adv["fix"]) if adv["fix"] else "unknown",
                           "advisory": None, "note": L("Indirect dependency.", "Dependência indireta.", "Dipendenza indiretta."),
                           "direct": adv["name"] in direct}
                    rows.append(row)
                    by_name[adv["name"]] = row
                row["advisory"] = adv["id"]
                if adv["fix"]:
                    fix = adv["fix"]
                    row["note"] = ljoin("", [row["note"], L(f" Fixed in {fix}.", f" Corrigido em {fix}.", f" Corretto in {fix}.")])
                    row["note"] = {k: v.strip() for k, v in row["note"].items()}

        check = self.add(Check("deps", L("Direct dependencies up to date", "Dependências diretas atualizadas", "Dipendenze dirette aggiornate"),
                               source="uv.lock · uv pip list --outdated"))
        majors = [r for r in rows if r["kind"] == "major"]
        minors = [r for r in rows if r["kind"] in ("minor", "patch") and not r["advisory"]]
        for row in majors:
            jump = f"{row['current']} → {row['latest']}"
            check.signals.append(Signal(
                f"dep-major:{row['name']}", "deps", "warning",
                L(f"{row['name']}: new major version ({jump})", f"{row['name']}: versão major nova ({jump})",
                  f"{row['name']}: nuova versione major ({jump})"),
                location="pyproject.toml",
                detail=L("A major version usually brings breaking changes; the longer it waits, the bigger the jump.",
                         "Uma versão major costuma trazer mudanças incompatíveis; quanto mais tempo parada, maior o salto.",
                         "Una versione major porta di solito modifiche incompatibili; più si aspetta, più grande è il salto."),
                evidence=ljoin("\n", [f"{row['name']} {jump}", row["note"]]) if row["note"] else f"{row['name']} {jump}",
                recommendation=L("Read the changelog, upgrade on a branch and run the whole suite.",
                                 "Ler o changelog, atualizar numa branch e rodar a suíte inteira.",
                                 "Leggere il changelog, aggiornare su un branch ed eseguire tutta la suite."), effort="M",
                penalty=4, fingerprint=row["latest"].split(".")[0], source="uv"))
        if minors:
            check.signals.append(Signal(
                "dep-minor", "deps", "improvement",
                plural(len(minors), ("{n} dependency with a new minor or patch version", "{n} dependencies with a new minor or patch version"),
                       ("{n} dependência com versão minor ou patch nova", "{n} dependências com versão minor ou patch nova"),
                       ("{n} dipendenza con nuova versione minor o patch", "{n} dipendenze con nuova versione minor o patch")),
                location="uv.lock",
                detail=L("Small updates piling up. One at a time they are cheap; together they become a hard jump.",
                         "Atualizações pequenas acumuladas. Isoladas são baratas; juntas viram um salto difícil.",
                         "Piccoli aggiornamenti accumulati. Uno alla volta costano poco; insieme diventano un salto difficile."),
                evidence="\n".join(f"{r['name']:<28} {r['current']} → {r['latest']}" for r in minors),
                recommendation=L("Run uv lock --upgrade on a branch, then the test suite.", "Rodar uv lock --upgrade numa branch e a suíte de testes.",
                                 "Eseguire uv lock --upgrade su un branch e poi la suite di test."), penalty=min(6.0, 0.5 * len(minors)),
                source="uv"))
        check.status = "warn" if majors else "pass"
        check.detail = ljoin(", ", [plural(len(majors), ("{n} major update", "{n} major updates"), ("{n} atualização major", "{n} atualizações major"),
                                           ("{n} aggiornamento major", "{n} aggiornamenti major")), f"{len(minors)} minor/patch"])
        if self.offline:
            check.status = "skip"
            check.detail = L("offline mode: new versions not looked up", "modo offline: versões novas não consultadas",
                             "modalità offline: nuove versioni non cercate")
        return {"rows": rows, "direct": len(direct), "locked": len(locked), "audit_ran": advisories is not None}

    def audit(self) -> list[dict] | None:
        """Alertas de segurança das dependências (pip-audit via uvx); None se não deu para rodar."""
        req = self.work / "requirements.txt"
        code, _, err, _ = run(["uv", "export", "--format", "requirements-txt", "--no-hashes", "--no-dev",
                               "--no-emit-project", "-q", "-o", str(req)], self.root, 120)
        if code != 0:
            self.add(Check("audit", AUDIT_NAME, "skip", err.strip()[:200], "pip-audit"))
            return None
        code, out, err, _ = run(["uvx", "pip-audit", "-r", str(req), "--no-deps", "--disable-pip", "--format", "json",
                                 "--progress-spinner", "off"], self.root, 600)
        if code not in (0, 1) or not out.strip().startswith("{"):
            last = (err.strip().splitlines() or ["?"])[-1][:180]
            self.add(Check("audit", AUDIT_NAME, "skip", L(f"pip-audit did not run: {last}", f"pip-audit não rodou: {last}",
                                                          f"pip-audit non è stato eseguito: {last}"), "pip-audit"))
            return None
        self.tools["pip-audit"] = ""
        found = []  # um item por pacote, com todos os alertas dele
        for dep in json.loads(out).get("dependencies", []):
            vulns = dep.get("vulns") or []
            if not vulns:
                continue
            fixes = sorted({v for vuln in vulns for v in (vuln.get("fix_versions") or [])}, key=self._version_key)
            found.append({"name": self._norm(dep["name"]), "version": dep.get("version", ""),
                          "ids": [v["id"] for v in vulns], "id": vulns[0]["id"] + (f" +{len(vulns) - 1}" if len(vulns) > 1 else ""),
                          "fix": fixes[-1] if fixes else "",
                          "descriptions": [self._first_sentence(v.get("description") or "") for v in vulns if v.get("description")]})
        check = self.add(Check("audit", AUDIT_NAME, source="pip-audit (OSV/PyPI)"))
        for adv in found:
            count, pkg, fix = len(adv["ids"]), f"{adv['name']} {adv['version']}", adv["fix"]
            first = adv["descriptions"][0] if adv["descriptions"] else None  # texto do OSV, sempre em inglês
            more = L(f" (and {count - 1} more)", f" (e mais {count - 1})", f" (e altri {count - 1})") if count > 1 else ""
            head = f"{pkg}\n" + "\n".join(adv["ids"])
            check.signals.append(Signal(
                f"advisory:{adv['name']}", "security", "critical",
                ljoin("", [plural(count, ("{n} security advisory", "{n} security advisories"), ("{n} alerta de segurança", "{n} alertas de segurança"),
                                  ("{n} avviso di sicurezza", "{n} avvisi di sicurezza")), L(f" in {pkg}", f" em {pkg}", f" in {pkg}")]),
                location="uv.lock",
                detail=ljoin("", [first or L("Vulnerability published for the locked version.", "Vulnerabilidade publicada para a versão travada.",
                                             "Vulnerabilità pubblicata per la versione bloccata."), more]),
                evidence=L(head + (f"\nfixed in {fix}" if fix else "\nno fixed version published"),
                           head + (f"\ncorrigido em {fix}" if fix else "\nsem versão corrigida publicada"),
                           head + (f"\ncorretto in {fix}" if fix else "\nnessuna versione corretta pubblicata")),
                recommendation=(L(f"Upgrade to {fix} or newer: uv lock --upgrade-package {adv['name']}, then the suite.",
                                  f"Atualizar para {fix} ou mais nova: uv lock --upgrade-package {adv['name']}, depois a suíte.",
                                  f"Aggiornare a {fix} o successiva: uv lock --upgrade-package {adv['name']}, poi la suite.")
                                if fix else L("No fixed version yet: check whether the code uses the affected part.",
                                              "Sem versão corrigida ainda: avaliar se o código usa a parte afetada.",
                                              "Ancora nessuna versione corretta: valutare se il codice usa la parte interessata.")),
                penalty=min(16.0, 8 + 2 * (count - 1)), fingerprint=",".join(sorted(adv["ids"])), source="pip-audit"))
        check.status = "fail" if found else "pass"
        total = sum(len(a["ids"]) for a in found)
        check.detail = (L(f"{total} advisories in {len(found)} packages", f"{total} alertas em {len(found)} pacotes",
                          f"{total} avvisi in {len(found)} pacchetti") if found
                        else L("no known advisory for the locked versions", "nenhum alerta conhecido nas versões travadas",
                               "nessun avviso noto per le versioni bloccate"))
        return found

    @staticmethod
    def _first_sentence(text: str) -> str:
        """Primeira linha de texto de uma descrição em markdown, sem títulos ("## Summary")."""
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
        return (lines[0] if lines else "")[:240]

    @staticmethod
    def _version_key(version: str) -> tuple:
        return tuple(int(n) for n in re.findall(r"\d+", version)[:4])

    @staticmethod
    def _norm(name: str) -> str:
        return re.sub(r"[-_.]+", "-", name).lower().strip()

    @staticmethod
    def _kind(current: str, latest: str) -> str:
        a, b = re.findall(r"\d+", current), re.findall(r"\d+", latest)
        if not a or not b:
            return "unknown"
        if a[0] != b[0]:
            return "major"
        if a[1:2] != b[1:2]:
            return "minor"
        return "patch"

    # ---------- segurança: segredos e .env

    # O primeiro item é parte da chave do sinal (estável entre execuções); o texto mostrado vem de SECRET_LABELS.
    SECRET_LABELS = {
        "chave Anthropic": L("Anthropic key", "chave Anthropic", "chiave Anthropic"),
        "chave OpenAI": L("OpenAI key", "chave OpenAI", "chiave OpenAI"),
        "chave AWS": L("AWS key", "chave AWS", "chiave AWS"),
        "chave Pinecone": L("Pinecone key", "chave Pinecone", "chiave Pinecone"),
        "chave Tavily": L("Tavily key", "chave Tavily", "chiave Tavily"),
        "token GitHub": L("GitHub token", "token GitHub", "token GitHub"),
        "chave privada": L("private key", "chave privada", "chiave privata"),
        "segredo atribuído": L("assigned secret", "segredo atribuído", "segreto assegnato"),
    }
    SECRET_PATTERNS = [
        ("chave Anthropic", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
        ("chave OpenAI", re.compile(r"sk-(?:proj-)?[A-Za-z0-9]{32,}")),
        ("chave AWS", re.compile(r"AKIA[0-9A-Z]{16}")),
        ("chave Pinecone", re.compile(r"pcsk_[A-Za-z0-9_]{30,}")),
        ("chave Tavily", re.compile(r"tvly-[A-Za-z0-9\-]{20,}")),
        ("token GitHub", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")),
        ("chave privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
        ("segredo atribuído", re.compile(r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*[\"'][A-Za-z0-9_\-/+]{24,}[\"']")),
    ]

    def security(self) -> dict:
        tracked = self.git("ls-files", timeout=60).splitlines()
        check = self.add(Check("secrets", L("No secrets in tracked files", "Nenhum segredo nos arquivos versionados",
                                            "Nessun segreto nei file versionati"), source="git ls-files"))
        env_files = [f for f in tracked if re.search(r"(^|/)\.env(\.[^/]*)?$", f) and not f.endswith((".example", ".sample", ".template"))]
        for env in env_files:
            check.signals.append(Signal(
                f"env-tracked:{env}", "security", "critical",
                L(f"{env} is tracked in git", f"{env} está versionado no git", f"{env} è versionato in git"), location=env,
                detail=L(".env files hold API keys; tracked, the file goes along with every clone and push.",
                         "Arquivos .env guardam chaves de API; versionado, ele vai junto em todo clone e push.",
                         "I file .env contengono chiavi API; se versionato, il file segue ogni clone e push."),
                evidence=f"git ls-files → {env}",
                recommendation=L("git rm --cached the file, add it to .gitignore and rotate the exposed keys.",
                                 "git rm --cached o arquivo, incluir no .gitignore e trocar as chaves expostas.",
                                 "git rm --cached sul file, aggiungerlo a .gitignore e sostituire le chiavi esposte."),
                penalty=30, source="git"))
        hits = 0
        for name in tracked:
            path = self.root / name
            if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2", ".pdf", ".xlsx",
                                       ".docx", ".pptx", ".zip", ".lock") or not path.is_file() or path.stat().st_size > 1_000_000:
                continue
            for number, line in enumerate(read_text(path).splitlines(), 1):
                for label, pattern in self.SECRET_PATTERNS:
                    match = pattern.search(line)
                    if not match or self._placeholder(match.group(0)):
                        continue
                    hits += 1
                    shown = match.group(0)[:10] + "…"  # nunca o segredo inteiro no relatório
                    short, what = name.rsplit('/', 1)[-1], self.SECRET_LABELS[label]
                    check.signals.append(Signal(
                        f"secret:{name}:{label}", "security", "critical",
                        lmap(lambda w, pre, mid: f"{pre}{w}{mid}{short}", what, L("Possible ", "Possível ", "Possibile "), L(" in ", " em ", " in ")),
                        location=f"{name}:{number}",
                        detail=L("A value shaped like a credential is in a tracked file.",
                                 "Um valor com o formato de credencial está num arquivo versionado.",
                                 "Un valore con il formato di una credenziale è in un file versionato."),
                        evidence=L(f"{name}:{number}  {shown} (masked)", f"{name}:{number}  {shown} (mascarado)", f"{name}:{number}  {shown} (mascherato)"),
                        recommendation=L("If real: revoke the key, remove it from the file and read it from .env. If an example: use an obvious placeholder (e.g. sk-...).",
                                         "Se for real: revogar a chave, tirar do arquivo e ler do .env. Se for exemplo: trocar por um marcador óbvio (ex.: sk-...).",
                                         "Se è reale: revocare la chiave, toglierla dal file e leggerla da .env. Se è un esempio: usare un segnaposto evidente (es.: sk-...)."),
                        penalty=25, fingerprint=str(number), source="segredos"))
                    break
        check.status = "fail" if check.signals else "pass"
        ne, nt = len(env_files), len(tracked)
        check.detail = (L(f"{ne} tracked .env files, {hits} possible secrets", f"{ne} .env versionados, {hits} possíveis segredos",
                          f"{ne} file .env versionati, {hits} possibili segreti") if check.signals
                        else L(f"{nt} tracked files read; nothing shaped like a credential",
                               f"{nt} arquivos versionados lidos; nada com formato de credencial",
                               f"{nt} file versionati letti; niente con il formato di una credenziale"))
        return {"tracked_files": len(tracked), "env_files": env_files, "secret_hits": hits}

    @staticmethod
    def _placeholder(value: str) -> bool:
        lowered = value.lower()
        return any(word in lowered for word in ("xxxx", "your", "example", "placeholder", "dummy", "fake", "test", "aaaaaaaa", "..."))

    # ---------- TODO

    def todo(self) -> dict:
        pattern = re.compile(r"(?:#|//)\s*(TODO|FIXME|XXX|HACK)\b")
        items = []
        for path in code_files(self.root, self.config, (".py", ".js")):
            for number, line in enumerate(read_text(path).splitlines(), 1):
                if pattern.search(line):
                    items.append(f"{rel(path, self.root)}:{number}  {line.strip()[:100]}")
        if len(items) >= 10:
            n = len(items)
            self.add(Check("todo", L("Few TODO/FIXME in the code", "Poucos TODO/FIXME no código", "Pochi TODO/FIXME nel codice"), "warn",
                           L(f"{n} markers", f"{n} marcadores", f"{n} marcatori"), "src",
                           signals=[Signal("todo", "maintain", "improvement",
                                           L(f"{n} TODO/FIXME markers in the code", f"{n} marcadores TODO/FIXME no código", f"{n} marcatori TODO/FIXME nel codice"),
                                           location="src",
                                           detail=L("Deferred work left in the code, with no owner or deadline.",
                                                    "Trabalho adiado que ficou no código, sem dono nem prazo.",
                                                    "Lavoro rimandato rimasto nel codice, senza responsabile né scadenza."),
                                           evidence="\n".join(items[:12]),
                                           recommendation=L("Turn the ones that matter into tasks and delete the rest.",
                                                            "Transformar os que importam em tarefas e apagar o resto.",
                                                            "Trasformare quelli che contano in attività e cancellare il resto."),
                                           penalty=min(5.0, len(items) / 10), source="grep")]))
        return {"count": len(items), "items": items[:40]}
