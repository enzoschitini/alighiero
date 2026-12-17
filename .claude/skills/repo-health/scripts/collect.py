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

from common import Check, Signal, rel, read_text, run

SCHEMA_VERSION = "1.0"

# Grupos de sinais (prefixo da chave) que cada medida produz. Se a medida não rodou, esses grupos ficam
# "não medidos": a ausência deles não quer dizer que o problema foi resolvido.
MEASURE_GROUPS = {
    "tests": ("tests", "tests-failing", "coverage"),
    "audit": ("advisory",),
    "deps": ("dep-major", "dep-minor"),
    "deps-outdated": ("dep-major", "dep-minor"),
}
MEASURE_NAMES = {"tests": "testes e cobertura", "audit": "alertas de segurança", "deps": "versões novas",
                 "deps-outdated": "versões novas"}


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
                self.checks.append(Check(f"collector-{name}", f"Coleta: {name}", "skip",
                                         f"a medida falhou: {type(error).__name__}: {error}", "collect.py"))

        from checks import ProjectChecks  # depois das medidas: alguns checks usam o resultado delas
        project = ProjectChecks(self.root, self.config, snapshot, self.tools)
        snapshot["architecture"] = project.architecture()
        self.checks += project.run_all()

        skipped = [c.id for c in self.checks if c.status == "skip"]
        if self.offline and "audit" not in {c.id for c in self.checks}:
            skipped.append("audit")
        meta["unmeasured"] = sorted({g for cid in skipped for g in MEASURE_GROUPS.get(cid, ())} |
                                    {g for c in self.checks if c.status == "skip" for g in self._check_groups(c)})
        meta["unmeasured_names"] = sorted({MEASURE_NAMES.get(cid, cid) for cid in skipped})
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
        check = self.add(Check("tests", "Suíte de testes passa", source=" ".join(cfg["command"][-4:])))
        if self.quick:
            check.status, check.detail = "skip", "modo rápido: a suíte não rodou"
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
            check.detail = f"a suíte não chegou a rodar (código {code})"
            tail = "\n".join((err or out).strip().splitlines()[-12:])
            check.signals.append(Signal(
                "tests:not-run", "tests", "critical", "A suíte de testes não rodou",
                location=" ".join(cfg["command"]), detail="O pytest terminou sem gerar o relatório JUnit; nenhum teste foi medido.",
                evidence=tail, recommendation="Rodar o comando à mão e corrigir o erro de coleta ou de ambiente.", penalty=40, source="pytest"))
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
            check.signals.append(Signal(
                f"tests-failing:{file}", "tests", "critical",
                f"{len(failures)} teste{'s' if len(failures) > 1 else ''} falhando em {file.rsplit('/', 1)[-1]}",
                location=file, detail="Testes que falharam nesta execução: " + ", ".join(names) + ".",
                evidence="\n".join(f"FAILED {f['name']}\n  {f['reason']}" for f in failures[:6]),
                recommendation="Rodar o arquivo isolado (uv run python -m pytest " + file + ") e corrigir o código ou o teste.",
                penalty=10 + 2 * (len(failures) - 1), fingerprint=",".join(sorted(names)), source="pytest"))
        failed, errors = result["failed"], result["errors"]
        check.status = "fail" if failed or errors else "pass"
        check.detail = (f"{result['passed']} aprovados, {failed} falharam, {errors} erros, {result['skipped']} pulados "
                        f"em {result['duration_s']:.0f} s")
        check.facts = {k: result[k] for k in ("passed", "failed", "errors", "skipped", "duration_s")}

        target = self.config["tests"].get("coverage_target")
        if coverage and target and coverage["total"] < target:
            gap = target - coverage["total"]
            lowest = sorted(coverage["packages"], key=lambda p: p["percent"])[:3]
            check.signals.append(Signal(
                "coverage:below-target", "tests", "warning" if gap > 5 else "improvement",
                f"Cobertura de {coverage['total']:.0f}%, abaixo da meta de {target}%",
                location=self.config["tests"]["coverage_source"],
                detail=f"A suíte cobre {coverage['total']:.1f}% das linhas de {self.config['tests']['coverage_source']}/. "
                       "Os pacotes menos cobertos: " + ", ".join(f"{p['package']} ({p['percent']:.0f}%)" for p in lowest) + ".",
                evidence="\n".join(f"{p['package']:<16} {p['percent']:5.1f}%  {p['covered']}/{p['statements']} linhas"
                                   for p in sorted(coverage["packages"], key=lambda p: p["percent"])),
                recommendation="Começar pelos pacotes de menor cobertura que mudam com frequência (ver Hotspots).",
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
            package = parts[1] if len(parts) > 2 and parts[0] == source else "(raiz)"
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
            package = parts[0] if len(parts) > 1 else "(raiz)"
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
        check = self.add(Check("complexity", "Funções e arquivos dentro dos limites de tamanho",
                               source=f"complexidade ≤ {limit} · arquivo ≤ {max_lines} linhas"))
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
                check.signals.append(Signal(
                    f"hotspot:{name}", "maintain", "warning", f"Hotspot: {name.rsplit('/', 1)[-1]} muda muito e é complexo",
                    location=f"{name}:{worst[1]}",
                    detail=f"{churn[name]} commits em {cfg['days']} dias e uma função com complexidade {top} "
                           f"({worst[0]}). Arquivos assim concentram a maior parte dos bugs.",
                    evidence="\n".join(f"{f}  linha {line}  complexidade {c}" for f, line, c in sorted(over, key=lambda x: -x[2])[:6]),
                    recommendation="Quebrar as funções mais complexas e cobrir com testes antes da próxima mudança.",
                    effort="M", fingerprint=str(top), source="hotspots"))
            elif over:
                check.signals.append(Signal(
                    f"complex:{name}", "maintain", "improvement",
                    f"{len(over)} função{'ões' if len(over) > 1 else ''} acima da complexidade {limit} em {name.rsplit('/', 1)[-1]}",
                    location=f"{name}:{over[0][1]}",
                    detail="Funções com muitos caminhos são difíceis de testar e de mudar com segurança.",
                    evidence="\n".join(f"{f}  linha {line}  complexidade {c}" for f, line, c in sorted(over, key=lambda x: -x[2])[:6]),
                    recommendation="Extrair os ramos em funções menores na próxima vez que mexer no arquivo.",
                    penalty=1.0, source="complexidade"))
            if loc > max_lines:
                check.signals.append(Signal(
                    f"large-file:{name}", "maintain", "improvement", f"{name.rsplit('/', 1)[-1]} tem {loc} linhas de código",
                    location=name, detail=f"Acima do limite de {max_lines} linhas: o arquivo provavelmente tem mais de uma responsabilidade.",
                    evidence=f"{loc} linhas de código (sem brancos e comentários)",
                    recommendation="Separar as responsabilidades em módulos próprios.", effort="M", penalty=1.5, source="tamanho"))
        zone_count = sum(1 for f in files if f["churn"] >= zone["churn"] and f["complexity"] >= zone["complexity"])
        check.status = "warn" if check.signals else "pass"
        check.detail = (f"{len(complex_functions)} funções acima de {limit}; {zone_count} arquivos na zona de risco"
                        if check.signals else "nenhuma função ou arquivo acima dos limites")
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
                self.add(Check("deps-outdated", "Consulta de versões novas", "skip", (err or "sem resposta").strip()[:200], "uv pip list --outdated"))

        rows = []
        for name, spec in sorted(direct.items()):
            current = locked.get(name, "")
            latest = outdated.get(name)
            if not latest:
                continue
            note = f"Limitado no pyproject.toml ({spec})." if "<" in spec else ""
            rows.append({"name": name, "current": current, "latest": latest, "kind": self._kind(current, latest),
                         "advisory": None, "note": note, "direct": True})
        for folder in cfg.get("vendored", []):
            for path in sorted((self.root / folder).glob("*.js")):
                head = read_text(path)[:400]
                version = re.search(r"v?(\d+\.\d+\.\d+)", head)
                rows.append({"name": f"{path.stem} (vendorizado)", "current": version.group(1) if version else "?",
                             "latest": "—", "kind": "unknown", "advisory": None, "direct": True,
                             "note": f"Copiado em {folder}; o uv não acompanha. Conferir à mão."})

        advisories = self.audit() if cfg.get("audit") and not self.offline else None
        if advisories:
            by_name = {r["name"]: r for r in rows}
            for adv in advisories:
                row = by_name.get(adv["name"])
                if row is None:
                    row = {"name": adv["name"], "current": adv["version"], "latest": adv["fix"] or "—",
                           "kind": self._kind(adv["version"], adv["fix"]) if adv["fix"] else "unknown",
                           "advisory": None, "note": "Dependência indireta.", "direct": adv["name"] in direct}
                    rows.append(row)
                    by_name[adv["name"]] = row
                row["advisory"] = adv["id"]
                if adv["fix"]:
                    row["note"] = (row["note"] + f" Corrigido em {adv['fix']}.").strip()

        check = self.add(Check("deps", "Dependências diretas atualizadas", source="uv.lock · uv pip list --outdated"))
        majors = [r for r in rows if r["kind"] == "major"]
        minors = [r for r in rows if r["kind"] in ("minor", "patch") and not r["advisory"]]
        for row in majors:
            check.signals.append(Signal(
                f"dep-major:{row['name']}", "deps", "warning", f"{row['name']}: versão major nova ({row['current']} → {row['latest']})",
                location="pyproject.toml", detail="Uma versão major costuma trazer mudanças incompatíveis; quanto mais tempo parada, maior o salto.",
                evidence=f"{row['name']} {row['current']} → {row['latest']}" + (f"\n{row['note']}" if row["note"] else ""),
                recommendation="Ler o changelog, atualizar numa branch e rodar a suíte inteira.", effort="M",
                penalty=4, fingerprint=row["latest"].split(".")[0], source="uv"))
        if minors:
            check.signals.append(Signal(
                "dep-minor", "deps", "improvement", f"{len(minors)} dependências com versão minor ou patch nova",
                location="uv.lock", detail="Atualizações pequenas acumuladas. Isoladas são baratas; juntas viram um salto difícil.",
                evidence="\n".join(f"{r['name']:<28} {r['current']} → {r['latest']}" for r in minors),
                recommendation="Rodar uv lock --upgrade numa branch e a suíte de testes.", penalty=min(6.0, 0.5 * len(minors)),
                source="uv"))
        check.status = "warn" if majors else "pass"
        check.detail = (f"{len(majors)} {'atualização' if len(majors) == 1 else 'atualizações'} major, "
                        f"{len(minors)} minor/patch")
        if self.offline:
            check.status, check.detail = "skip", "modo offline: versões novas não consultadas"
        return {"rows": rows, "direct": len(direct), "locked": len(locked), "audit_ran": advisories is not None}

    def audit(self) -> list[dict] | None:
        """Alertas de segurança das dependências (pip-audit via uvx); None se não deu para rodar."""
        req = self.work / "requirements.txt"
        code, _, err, _ = run(["uv", "export", "--format", "requirements-txt", "--no-hashes", "--no-dev",
                               "--no-emit-project", "-q", "-o", str(req)], self.root, 120)
        if code != 0:
            self.add(Check("audit", "Alertas de segurança nas dependências", "skip", err.strip()[:200], "pip-audit"))
            return None
        code, out, err, _ = run(["uvx", "pip-audit", "-r", str(req), "--no-deps", "--disable-pip", "--format", "json",
                                 "--progress-spinner", "off"], self.root, 600)
        if code not in (0, 1) or not out.strip().startswith("{"):
            self.add(Check("audit", "Alertas de segurança nas dependências", "skip",
                           ("pip-audit não rodou: " + (err.strip().splitlines() or ["?"])[-1])[:200], "pip-audit"))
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
        check = self.add(Check("audit", "Nenhum alerta de segurança nas dependências", source="pip-audit (OSV/PyPI)"))
        for adv in found:
            count = len(adv["ids"])
            check.signals.append(Signal(
                f"advisory:{adv['name']}", "security", "critical",
                f"{count} alerta{'s' if count > 1 else ''} de segurança em {adv['name']} {adv['version']}", location="uv.lock",
                detail=(adv["descriptions"][0] if adv["descriptions"] else "Vulnerabilidade publicada para a versão travada.")
                       + (f" (e mais {count - 1})" if count > 1 else ""),
                evidence=f"{adv['name']} {adv['version']}\n" + "\n".join(adv["ids"])
                         + (f"\ncorrigido em {adv['fix']}" if adv["fix"] else "\nsem versão corrigida publicada"),
                recommendation=(f"Atualizar para {adv['fix']} ou mais nova: uv lock --upgrade-package {adv['name']}, depois a suíte."
                                if adv["fix"] else "Sem versão corrigida ainda: avaliar se o código usa a parte afetada."),
                penalty=min(16.0, 8 + 2 * (count - 1)), fingerprint=",".join(sorted(adv["ids"])), source="pip-audit"))
        check.status = "fail" if found else "pass"
        total = sum(len(a["ids"]) for a in found)
        check.detail = (f"{total} alertas em {len(found)} pacotes" if found else "nenhum alerta conhecido nas versões travadas")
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
        check = self.add(Check("secrets", "Nenhum segredo nos arquivos versionados", source="git ls-files"))
        env_files = [f for f in tracked if re.search(r"(^|/)\.env(\.[^/]*)?$", f) and not f.endswith((".example", ".sample", ".template"))]
        for env in env_files:
            check.signals.append(Signal(
                f"env-tracked:{env}", "security", "critical", f"{env} está versionado no git", location=env,
                detail="Arquivos .env guardam chaves de API; versionado, ele vai junto em todo clone e push.",
                evidence=f"git ls-files → {env}", recommendation="git rm --cached o arquivo, incluir no .gitignore e trocar as chaves expostas.",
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
                    check.signals.append(Signal(
                        f"secret:{name}:{label}", "security", "critical", f"Possível {label} em {name.rsplit('/', 1)[-1]}",
                        location=f"{name}:{number}", detail="Um valor com o formato de credencial está num arquivo versionado.",
                        evidence=f"{name}:{number}  {shown} (mascarado)",
                        recommendation="Se for real: revogar a chave, tirar do arquivo e ler do .env. Se for exemplo: trocar por um marcador óbvio (ex.: sk-...).",
                        penalty=25, fingerprint=str(number), source="segredos"))
                    break
        check.status = "fail" if check.signals else "pass"
        check.detail = (f"{len(env_files)} .env versionados, {hits} possíveis segredos" if check.signals
                        else f"{len(tracked)} arquivos versionados lidos; nada com formato de credencial")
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
            self.add(Check("todo", "Poucos TODO/FIXME no código", "warn", f"{len(items)} marcadores", "src",
                           signals=[Signal("todo", "maintain", "improvement", f"{len(items)} marcadores TODO/FIXME no código",
                                           location="src", detail="Trabalho adiado que ficou no código, sem dono nem prazo.",
                                           evidence="\n".join(items[:12]),
                                           recommendation="Transformar os que importam em tarefas e apagar o resto.",
                                           penalty=min(5.0, len(items) / 10), source="grep")]))
        return {"count": len(items), "items": items[:40]}
