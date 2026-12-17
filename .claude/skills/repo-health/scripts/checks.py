"""Checks do projeto: as regras que só existem neste repositório (CLAUDE.md, tests/architecture, convenções).

Cada check devolve um `Check` com status e os `Signal`s que encontrou. Os caminhos e nomes vêm do bloco
"project" do config.json; a lista "checks" diz quais rodam. Para criar um check: escreva um método
`check_<id com _>` que devolve um Check e acrescente o id em config.json (ver references/checks.md).
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from collect import code_files, code_lines
from common import Check, Signal, read_text, rel, run

PORTUGUESE = re.compile(r"[ãõçáéíóúâêôà]|\b(?:não|você|arquivo|usuário|pasta|nenhum|nenhuma|também|está|então)\b", re.I)


def _sha(*texts: str) -> str:
    return hashlib.sha1("\0".join(texts).encode("utf-8")).hexdigest()[:10]


class ProjectChecks:
    """Roda os checks do projeto.

    Parâmetros:
        root: raiz do repositório.
        config: o config.json.
        snapshot: as medidas já feitas pelo coletor (alguns checks reaproveitam).
        tools: dicionário de ferramentas usadas, para o relatório citar.
    """

    def __init__(self, root: Path, config: dict, snapshot: dict, tools: dict):
        self.root = root
        self.config = config
        self.project = config.get("project", {})
        self.snapshot = snapshot
        self.tools = tools
        self._rules = None
        self._rules_error = ""

    def run_all(self) -> list[Check]:
        checks = []
        for check_id in self.config.get("checks", []):
            method = getattr(self, "check_" + check_id.replace("-", "_"), None)
            if method is None:
                checks.append(Check(check_id, check_id, "skip", "check desconhecido: não há método para este id", "checks.py"))
                continue
            try:
                checks.append(method())
            except Exception as error:
                checks.append(Check(check_id, check_id, "skip", f"o check quebrou: {type(error).__name__}: {error}", "checks.py"))
        self.tools["checks do projeto"] = str(len(checks))
        return checks

    def path(self, value: str) -> Path:
        return self.root / value

    # ---------------------------------------------------------------- camadas

    def rules(self):
        """O módulo de teste que define as camadas (LAYERS, violations, KNOWN_*), carregado como biblioteca."""
        if self._rules is None and not self._rules_error:
            file = self.path(self.config["code"]["packages_layers_rule"])
            try:
                if str(self.root) not in sys.path:
                    sys.path.insert(0, str(self.root))
                spec = importlib.util.spec_from_file_location("repo_health_layer_rules", file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self._rules = module
            except Exception as error:
                self._rules_error = f"não deu para carregar {file.name}: {type(error).__name__}: {error}"
        return self._rules

    def _layer_scan(self) -> tuple[list[tuple[str, str, int, str]], dict]:
        """(módulo, nome importado, linha, chave sem linha) de cada import proibido, e estatísticas por camada."""
        rules = self.rules()
        found, stats = [], {}
        for layer in rules.LAYERS:
            modules = loc = 0
            for path, module, source in rules.sources(layer):
                modules += 1
                loc += code_lines(source, ".py")
                for item in rules.violations(source, module):
                    mod_line, name = item.split(" importa ", 1)
                    mod, line = mod_line.rsplit(":", 1)
                    found.append((mod, name, int(line), f"{mod} importa {name}"))
            stats[layer] = {"modules": modules, "loc": loc}
        return found, stats

    def architecture(self) -> dict | None:
        """Dados da página de arquitetura: camadas, violações e pacotes fora delas."""
        rules = self.rules()
        if rules is None:
            return None
        found, stats = self._layer_scan()
        known = set(getattr(rules, "KNOWN_VIOLATIONS", set()))
        layers = []
        for layer in rules.LAYERS:
            new = [f for f in found if f[0].split(".")[1] == layer and f[3] not in known]
            debt = [f for f in found if f[0].split(".")[1] == layer and f[3] in known]
            layers.append({"id": layer, "name": layer, **stats[layer], "violations": len(new), "debt": len(debt)})
        base = self.path(self.config["code"]["root"])
        outside = []
        for folder in sorted(p for p in base.iterdir() if p.is_dir()):
            if folder.name in rules.LAYERS or folder.name in ("docs", "data", "__pycache__"):
                continue
            files = list(folder.rglob("*.py"))
            if files:
                outside.append({"name": folder.name, "loc": sum(code_lines(read_text(f), ".py") for f in files),
                                "known": folder.name in getattr(rules, "KNOWN_LOOSE_PACKAGES", set())})
        return {"layers": layers, "outside": outside, "known_debt": len([f for f in found if f[3] in known]),
                "rule_source": self.config["code"]["packages_layers_rule"]}

    def check_layers(self) -> Check:
        source = self.config["code"]["packages_layers_rule"]
        check = Check("layers", "Direção de dependência entre camadas", source=source)
        if self.rules() is None:
            check.status, check.detail = "skip", self._rules_error
            return check
        found, _ = self._layer_scan()
        known = set(getattr(self.rules(), "KNOWN_VIOLATIONS", set()))
        current = {f[3] for f in found}
        new = [f for f in found if f[3] not in known]
        gone = sorted(known - current)
        for mod, name, line, key in new:
            file = mod.replace(".", "/") + ".py"
            check.signals.append(Signal(
                f"layer:{key}", "architecture", "critical", f"Import proibido: {mod.split('.', 1)[1]} → {name.split('.')[1]}",
                location=f"{file}:{line}",
                detail=f"{mod} importa {name}, o que a regra de camadas não permite "
                       "(storage ← harness ← agents/applications ← frontend; o frontend só usa os catalog.py).",
                evidence=f"{file}:{line}  importa {name}",
                recommendation="Expor o que falta pelo catalog.py da camada certa, ou mover o código para a camada que pode importar.",
                source="test_layers"))
        if gone:
            check.signals.append(Signal(
                "layer-debt:stale-list", "architecture", "warning", f"{len(gone)} itens de KNOWN_VIOLATIONS já foram resolvidos",
                location=source, detail="O import sumiu do código, mas continua na lista de dívida; o teste falha até a lista ser atualizada.",
                evidence="\n".join(gone[:10]), recommendation="Tirar esses itens de KNOWN_VIOLATIONS.", fingerprint=_sha(*gone), source="test_layers"))
        if known & current:
            debt = sorted(known & current)
            by_module = {}
            for item in debt:
                by_module.setdefault(item.split(" importa ")[0], 0)
                by_module[item.split(" importa ")[0]] += 1
            check.signals.append(Signal(
                "layer-debt", "architecture", "improvement", f"{len(debt)} imports proibidos conhecidos (dívida listada)",
                location=source, detail="Dívida de camadas registrada em KNOWN_VIOLATIONS: o teste passa com ela, mas cada item é um atalho entre camadas.",
                evidence="\n".join(f"{m}  ({n})" for m, n in sorted(by_module.items(), key=lambda x: -x[1])),
                recommendation="Pagar a dívida módulo a módulo, começando pelos que têm mais itens; tirar cada um da lista quando sumir.",
                effort="L", penalty=min(8.0, 0.3 * len(debt)), source="test_layers"))
        check.status = "fail" if new or gone else ("warn" if known & current else "pass")
        check.detail = (f"{len(new)} imports proibidos novos; {len(known & current)} na dívida conhecida"
                        + (f"; {len(gone)} já resolvidos ainda listados" if gone else ""))
        check.facts = {"new": len(new), "known": len(known & current), "stale": len(gone)}
        return check

    def check_harness_names(self) -> Check:
        check = Check("harness-names", "O harness não cita agente, subagente nem ferramenta", source=self.config["code"]["packages_layers_rule"])
        rules = self.rules()
        if rules is None:
            check.status, check.detail = "skip", self._rules_error
            return check
        words = getattr(rules, "AGENT_WORDS", ())
        hits = [f"{rel(path, self.root)}:{n}  {word}" for path, _, source in rules.sources("harness")
                for n, line in enumerate(source.splitlines(), 1) for word in words if word in line]
        if hits:
            check.signals.append(Signal(
                "harness-names", "architecture", "critical", f"O harness cita {len(hits)} nomes de agentes ou ferramentas",
                location=hits[0].split("  ")[0], detail="O harness é genérico: citar um agente ou ferramenta específica prende a base a um caso.",
                evidence="\n".join(hits[:10]), recommendation="Mover o nome para o agente e receber por parâmetro (AgentSpec, ToolGroup).",
                fingerprint=_sha(*hits), source="test_layers"))
        check.status = "fail" if hits else "pass"
        check.detail = f"{len(hits)} citações em src/harness" if hits else f"nenhuma das palavras ({', '.join(words)}) em src/harness"
        return check

    def check_loose_packages(self) -> Check:
        check = Check("loose-packages", "Código só dentro das camadas", source=self.config["code"]["packages_layers_rule"])
        rules = self.rules()
        if rules is None:
            check.status, check.detail = "skip", self._rules_error
            return check
        arch = self.architecture() or {"outside": []}
        new = [o for o in arch["outside"] if not o["known"]]
        known = [o for o in arch["outside"] if o["known"]]
        for item in new:
            check.signals.append(Signal(
                f"loose:{item['name']}", "architecture", "warning", f"Pacote novo fora das camadas: src/{item['name']}",
                location=f"src/{item['name']}", detail="Código fora de storage/harness/agents/applications/frontend não tem regra de import.",
                evidence=f"src/{item['name']}: {item['loc']} linhas", recommendation="Mover para a camada que o usa.", source="test_layers"))
        check.status = "fail" if new else ("warn" if known else "pass")
        check.detail = (f"{len(new)} pacotes novos fora das camadas; " if new else "") + \
            (f"{len(known)} conhecidos ({', '.join(o['name'] for o in known)})" if known else "nenhum pacote fora das camadas")
        return check

    # ---------------------------------------------------------------- convenções

    def check_entry_points(self) -> Check:
        check = Check("entry-points", "Entry points ajustam o sys.path antes de importar src", source="CLAUDE.md · Conventions")
        missing, total = [], 0
        for path in code_files(self.root, self.config, (".py",)):
            text = read_text(path)
            if "__main__" not in text:
                continue
            try:
                tree = ast.parse(text)
            except SyntaxError:
                continue
            main = any(isinstance(n, ast.If) and "__main__" in ast.unparse(n.test) for n in tree.body)
            if not main:
                continue
            total += 1
            first_src = next((n.lineno for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
                              and any(name.startswith("src") for name in self._import_names(n))), None)
            if first_src is None:
                continue
            insert = next((n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and "sys.path.insert" in ast.unparse(n.func)), None)
            if insert is None or insert > first_src:
                missing.append((rel(path, self.root), first_src))
        for file, line in missing:
            check.signals.append(Signal(
                f"entry-point:{file}", "docs", "warning", f"{file.rsplit('/', 1)[-1]} não roda pelo botão Play",
                location=f"{file}:{line}", detail="O arquivo tem um bloco __main__ e importa src antes de colocar a raiz do repo no sys.path.",
                evidence=f"{file}:{line}  primeiro import de src, sem sys.path.insert antes",
                recommendation="Copiar o bloco _RAIZ / sys.path.insert de src/frontend/cli/__main__.py para o topo e marcar os imports com # noqa: E402.",
                penalty=2, source="entry-points"))
        check.status = "warn" if missing else "pass"
        check.detail = f"{len(missing)} de {total} entry points sem o ajuste" if missing else f"{total} entry points conferidos"
        return check

    @staticmethod
    def _import_names(node) -> list[str]:
        if isinstance(node, ast.Import):
            return [a.name for a in node.names]
        return [node.module or ""] if node.level == 0 else []

    def check_prompt_parity(self) -> Check:
        check = Check("prompt-parity", "Prompts iguais entre os agentes", source="CLAUDE.md · How an agent is assembled")
        diffs, only = [], []
        for left, right in self.project.get("prompt_pairs", []):
            a, b = self.path(left), self.path(right)
            files = sorted({p.relative_to(a).as_posix() for p in a.rglob("*.md")} | {p.relative_to(b).as_posix() for p in b.rglob("*.md")})
            for name in files:
                fa, fb = a / name, b / name
                if not fa.exists() or not fb.exists():
                    only.append(f"{name} só em {left if fa.exists() else right}")
                    continue
                ta, tb = read_text(fa), read_text(fb)
                if ta != tb:
                    la, lb = set(ta.splitlines()), set(tb.splitlines())
                    changed = len(la ^ lb)
                    diffs.append((name, changed, _sha(ta, tb), left, right))
        for name, changed, fingerprint, left, right in diffs:
            check.signals.append(Signal(
                f"prompt-diff:{name}", "docs", "warning", f"Prompt diferente entre os agentes: {name}",
                location=f"{left}/{name} · {right}/{name}",
                detail="Os dois agentes têm cópias próprias dos prompts. Uma diferença pode ser de propósito "
                       "(o fluxo do agente de pesquisa é outro) ou uma mudança feita só num lado.",
                evidence=f"{changed} linhas diferentes\ndiff {left}/{name} {right}/{name}",
                recommendation="Se a diferença é de propósito, aceitar na baseline (ela volta a aparecer se o texto mudar). Se não, copiar a mudança para o outro lado.",
                penalty=2, fingerprint=fingerprint, source="prompt-parity"))
        if only:
            check.signals.append(Signal(
                "prompt-only-one-side", "docs", "warning", f"{len(only)} prompts existem só num dos agentes",
                location=self.project["prompt_pairs"][0][0], detail="Um arquivo de regra ou skill foi criado num agente e não no outro.",
                evidence="\n".join(only), recommendation="Criar a cópia no outro agente ou aceitar na baseline se for de propósito.",
                penalty=2, fingerprint=_sha(*only), source="prompt-parity"))
        check.status = "warn" if diffs or only else "pass"
        check.detail = (f"{len(diffs)} arquivos diferentes" + (f", {len(only)} só num lado" if only else "")) if diffs or only \
            else "todos os prompts compartilhados são iguais"
        check.facts = {"different": [d[0] for d in diffs], "only": only}
        return check

    def check_pricing(self) -> Check:
        file = self.project["pricing_file"]
        check = Check("pricing", "Todo modelo usado tem preço", source=file)
        prices = self._dict_keys(self.path(file), self.project.get("pricing_table", "DEFAULT_PRICES"))
        suffix = re.compile(r"-(\d{4}-\d{2}-\d{2}|\d{8})$")
        models: dict[str, str] = {}
        catalog = self.path(self.project.get("model_catalog", ""))
        if catalog.is_file():
            for node in ast.walk(ast.parse(read_text(catalog))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "ModelConfig":
                    kw = {k.arg: k.value.value for k in node.keywords if isinstance(k.value, ast.Constant)}
                    if "model_id" in kw:
                        models.setdefault(kw["model_id"], f"{rel(catalog, self.root)}:{node.lineno}")
        pattern = re.compile(r"[\"'](?:openai|anthropic|google_genai|azure_openai|bedrock[a-z_]*):([A-Za-z0-9._-]+)[\"']")
        excludes = self.project.get("model_scan_exclude", [])
        ignore = {m.lower() for m in self.project.get("model_scan_ignore", [])}
        for path in code_files(self.root, self.config, (".py",)):
            name = rel(path, self.root)
            if name == file or any(part in "/" + name for part in excludes):
                continue
            for number, line in enumerate(read_text(path).splitlines(), 1):
                for model in pattern.findall(line):
                    if model.lower() not in ignore:
                        models.setdefault(model, f"{name}:{number}")
        missing = {m: where for m, where in models.items() if m not in prices and suffix.sub("", m) not in prices}
        for model, where in sorted(missing.items()):
            check.signals.append(Signal(
                f"pricing:{model}", "docs", "warning", f"Modelo sem preço: {model}", location=where,
                detail="Sem preço em pricing.py, o custo das chamadas desse modelo fica nulo no tracing.",
                evidence=f"{where} usa {model}\n{file}: {len(prices)} modelos com preço, {model} não está entre eles",
                recommendation=f"Adicionar {model} em {self.project.get('pricing_table', 'DEFAULT_PRICES')} com o preço oficial e a data.",
                penalty=4, source="pricing"))
        check.status = "warn" if missing else "pass"
        check.detail = f"{len(models) - len(missing)}/{len(models)} modelos usados têm preço" + (f"; faltam {', '.join(sorted(missing))}" if missing else "")
        return check

    @staticmethod
    def _dict_keys(path: Path, name: str) -> set[str]:
        for node in ast.walk(ast.parse(read_text(path))):
            target = node.target if isinstance(node, ast.AnnAssign) else (node.targets[0] if isinstance(node, ast.Assign) else None)
            if getattr(target, "id", None) == name and isinstance(node.value, ast.Dict):
                return {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
        return set()

    def check_app_registry(self) -> Check:
        p = self.project
        check = Check("app-registry", "Aplicações registradas nos 3 lugares", source="catalog.py · RUNNERS · registry.js")
        catalog = self._dict_keys(self.path(p["app_catalog"]), "APPLICATIONS")
        runners = self._dict_keys(self.path(p["app_runners"]), "RUNNERS")
        js = read_text(self.path(p["app_registry_js"]))
        workspaces = set(re.findall(r"^\s*([a-z_]+):\s*\{\s*script", self._js_block(js, "WORKSPACES"), re.M))
        previews = set(re.findall(r"\"([a-z_]+)\"", re.search(r"PREVIEWS\s*=\s*new Set\(\[(.*?)\]\)", js, re.S).group(1))) \
            if "PREVIEWS" in js else set()
        problems = []
        problems += [f"{a}: no catálogo, sem tela em registry.js" for a in sorted(catalog - workspaces)]
        problems += [f"{a}: tela em registry.js, fora do catálogo" for a in sorted(workspaces - catalog)]
        problems += [f"{a}: no catálogo, sem runner e não marcada como prévia" for a in sorted(catalog - runners - previews)]
        problems += [f"{a}: runner sem entrada no catálogo" for a in sorted(runners - catalog)]
        problems += [f"{a}: marcada como prévia, mas já tem runner" for a in sorted(previews & runners)]
        if problems:
            check.signals.append(Signal(
                "app-registry", "architecture", "warning", f"{len(problems)} inconsistências no registro das aplicações",
                location=p["app_catalog"], detail="Uma aplicação precisa estar em applications/catalog.py, em RUNNERS e em registry.js (ou ser prévia).",
                evidence="\n".join(problems), recommendation="Completar o registro que falta, nos três lugares.",
                fingerprint=_sha(*problems), source="app-registry"))
        check.status = "warn" if problems else "pass"
        check.detail = "; ".join(problems) if problems else \
            f"{len(catalog)} aplicações consistentes; {', '.join(sorted(previews)) or 'nenhuma'} só prévia"
        return check

    @staticmethod
    def _js_block(js: str, name: str) -> str:
        start = js.find(name)
        if start < 0:
            return ""
        end = js.find("};", start)
        return js[start:end]

    def check_english_ui(self) -> Check:
        check = Check("english-ui", "Textos para o usuário em inglês", source="CLAUDE.md · Conventions (heurística)")
        sinks = re.compile(r"^(print|\w+\.print|\w+\.(debug|info|warning|error|exception|critical)|add_argument|ArgumentParser|\w*(Error|Exception))$")
        hits: dict[str, list[str]] = {}
        for folder in self.project.get("english_ui_dirs", []):
            for path in sorted(self.path(folder).rglob("*.py")):
                name = rel(path, self.root)
                if any(part in "/" + name + "/" for part in self.config["code"]["exclude"]):
                    continue
                try:
                    tree = ast.parse(read_text(path))
                except SyntaxError:
                    continue
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    func = ast.unparse(node.func)
                    if func.endswith("AssertionError") or (not sinks.match(func) and not func.endswith(("Error", "Exception"))):
                        continue  # AssertionError é autoteste interno, não mensagem para o usuário
                    values = list(node.args[:1]) + [k.value for k in node.keywords if k.arg in ("help", "description", "epilog")]
                    for value in values:
                        text = " ".join(c.value for c in ast.walk(value) if isinstance(c, ast.Constant) and isinstance(c.value, str))
                        if text and PORTUGUESE.search(text):
                            hits.setdefault(name, []).append(f"{name}:{node.lineno}  {func}(\"{text[:70]}\")")
        for name, lines in sorted(hits.items()):
            check.signals.append(Signal(
                f"english-ui:{name}", "docs", "improvement", f"Texto para o usuário em português em {name.rsplit('/', 1)[-1]}",
                location=lines[0].split("  ")[0], detail="A convenção do projeto é inglês em tudo que o usuário vê (CLI, erros, logs, help).",
                evidence="\n".join(lines[:6]), recommendation="Traduzir as mensagens para inglês; comentários e docstrings continuam em português.",
                penalty=1, fingerprint=str(len(lines)), source="english-ui"))
        check.status = "warn" if hits else "pass"
        check.detail = f"{sum(len(v) for v in hits.values())} textos em {len(hits)} arquivos" if hits else \
            "nenhum print, log, erro ou help com texto em português"
        return check

    def check_stale_docs(self) -> Check:
        check = Check("stale-docs", "Documentação cita só módulos que existem", source="CLAUDE.md · Outdated documentation")
        files = []
        for pattern in self.project.get("stale_doc_files", []):
            files += sorted(self.root.glob(pattern))
        dotted = re.compile(r"`?(src(?:\.[A-Za-z_][A-Za-z0-9_]*)+)`?")
        slashed = re.compile(r"`(src/[A-Za-z0-9_./-]+)`")
        problems: dict[str, list[str]] = {}
        for path in dict.fromkeys(files):
            name = rel(path, self.root)
            for number, line in enumerate(read_text(path).splitlines(), 1):
                for ref in dotted.findall(line):
                    if not self._module_exists(ref):
                        problems.setdefault(name, []).append(f"{name}:{number}  {ref}")
                for ref in slashed.findall(line):
                    if any(ch in ref for ch in "*<>{") or ref.endswith("/..."):
                        continue
                    if not self.path(ref.rstrip("/.")).exists():
                        problems.setdefault(name, []).append(f"{name}:{number}  {ref}")
        for name, lines in sorted(problems.items()):
            refs = sorted({l.split("  ", 1)[1] for l in lines})
            check.signals.append(Signal(
                f"stale-docs:{name}", "docs", "improvement", f"{name} cita {len(refs)} caminhos que não existem mais",
                location=lines[0].split("  ")[0], detail="A documentação aponta para módulos ou pastas renomeados; quem segue o texto se perde.",
                evidence="\n".join(lines[:8]), recommendation="Atualizar os caminhos para a estrutura atual em camadas.",
                penalty=1.5, fingerprint=_sha(*refs), source="stale-docs"))
        check.status = "warn" if problems else "pass"
        check.detail = f"{sum(len(v) for v in problems.values())} referências quebradas em {len(problems)} arquivos" if problems \
            else f"{len(set(files))} documentos conferidos"
        return check

    def _module_exists(self, dotted: str) -> bool:
        path = self.root
        for part in dotted.split("."):
            if (path / part).is_dir():
                path = path / part
            elif (path / f"{part}.py").exists():
                return True
            else:
                return path != self.root and path.name != "src" and (path / "__init__.py").exists()
        return True

    # ---------------------------------------------------------------- frontend

    def check_i18n(self) -> Check:
        module = self.project["i18n_module"]
        check = Check("i18n", "Textos do chat traduzidos", source=f"python -m {module} --missing")
        missing = {}
        for lang in self.project.get("i18n_languages", []):
            code, out, err, _ = run(["uv", "run", "python", "-m", module, "--missing", lang], self.root, 120)
            if code != 0:
                check.status, check.detail = "skip", f"--missing {lang} falhou: {(err or out).strip()[-200:]}"
                return check
            missing[lang] = json.loads(out or "{}")
        total = sum(len(v) for v in missing.values())
        for lang, keys in missing.items():
            if keys:
                sample = list(keys)[:6]
                check.signals.append(Signal(
                    f"i18n:{lang}", "frontend", "critical", f"{len(keys)} textos do chat sem tradução em {lang}",
                    location=f"src/frontend/web/chat/js/i18n/{lang}.js",
                    detail="Textos novos em tr() sem a tradução correspondente: aparecem em inglês e o teste de i18n falha.",
                    evidence="\n".join(f"\"{k}\"" for k in sample) + (f"\n… +{len(keys) - 6}" if len(keys) > 6 else ""),
                    recommendation=f"uv run python -m {module} --missing {lang} > faltando.json, traduzir e aplicar com --merge {lang}.",
                    penalty=min(15.0, 4 + 0.5 * len(keys)), fingerprint=_sha(*sorted(keys)), source="i18n"))
        check.status = "fail" if total else "pass"
        check.detail = ", ".join(f"{len(v)} sem tradução em {k}" for k, v in missing.items()) if total else \
            f"todas as chaves traduzidas em {', '.join(missing)}"
        return check

    def check_csp(self) -> Check:
        chat = self.path(self.project["chat_dir"])
        check = Check("csp", "Chat sem scripts nem handlers inline", source=f"{self.project['chat_dir']} · CSP script-src 'self'")
        rules = [
            (".html", re.compile(r"<script(?![^>]*\bsrc=)[^>]*>\s*\S", re.I), "script inline"),
            (".html", re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I), "handler inline"),
            (".js", re.compile(r"[`\"'][^`\"']*\son[a-z]+=\\?[\"'][^`\"']*[`\"']"), "handler inline em HTML montado"),
            (".js", re.compile(r"\beval\s*\(|\bnew Function\s*\("), "eval / new Function"),
            (".js", re.compile(r"javascript:"), "URL javascript:"),
        ]
        hits: dict[str, list[str]] = {}
        for path in sorted(chat.rglob("*")):
            if path.suffix not in (".html", ".js") or "vendor" in path.parts:
                continue
            name = rel(path, self.root)
            for number, line in enumerate(read_text(path).splitlines(), 1):
                for suffix, pattern, label in rules:
                    if path.suffix == suffix and pattern.search(line) and not line.strip().startswith(("//", "*")):
                        hits.setdefault(name, []).append(f"{name}:{number}  {label}: {line.strip()[:80]}")
        for name, lines in sorted(hits.items()):
            check.signals.append(Signal(
                f"csp:{name}", "frontend", "warning", f"Código inline que a CSP bloqueia em {name.rsplit('/', 1)[-1]}",
                location=lines[0].split("  ")[0], detail="Com script-src 'self', scripts e handlers inline não rodam: o recurso quebra em silêncio.",
                evidence="\n".join(lines[:6]), recommendation="Trocar por addEventListener num arquivo .js do próprio chat.",
                penalty=4, fingerprint=str(len(lines)), source="csp"))
        check.status = "warn" if hits else "pass"
        check.detail = f"{sum(len(v) for v in hits.values())} ocorrências em {len(hits)} arquivos" if hits else \
            "nenhum script, handler, eval ou javascript: inline"
        return check

    def check_no_cdn(self) -> Check:
        check = Check("no-cdn", "Sem CDN nem recursos externos", source="CLAUDE.md · Web frontend")
        patterns = [
            re.compile(r"<script[^>]+src=[\"']https?://", re.I),
            re.compile(r"<link[^>]+href=[\"']https?://[^\"']+\.(?:css|js)", re.I),
            re.compile(r"@import\s+(?:url\()?[\"']?https?://", re.I),
            re.compile(r"\bimport\b[^;\n]*from\s+[\"']https?://"),
            re.compile(r"url\([\"']?https?://[^)]+\.(?:woff2?|ttf|otf)", re.I),
        ]
        hits = []
        for folder in self.project.get("frontend_dirs", []):
            for path in sorted(self.path(folder).rglob("*")):
                if path.suffix not in (".html", ".css", ".js") or "vendor" in path.parts:
                    continue
                for number, line in enumerate(read_text(path).splitlines(), 1):
                    if any(p.search(line) for p in patterns):
                        hits.append(f"{rel(path, self.root)}:{number}  {line.strip()[:90]}")
        if hits:
            check.signals.append(Signal(
                "no-cdn", "frontend", "warning", f"{len(hits)} recursos carregados de fora",
                location=hits[0].split("  ")[0], detail="O frontend é servido só localmente; um recurso externo quebra offline e vaza o acesso a terceiros.",
                evidence="\n".join(hits[:8]), recommendation="Copiar o recurso para a pasta do frontend (como vendor/) e apontar para o caminho local.",
                fingerprint=_sha(*hits), source="no-cdn"))
        check.status = "warn" if hits else "pass"
        check.detail = f"{len(hits)} referências externas" if hits else "todos os scripts, estilos e fontes são locais"
        return check

    def check_tracing_check(self) -> Check:
        cmd = self.project["tracing_check"]
        check = Check("tracing-check", "JS e CSS do tracing sem erro de sintaxe", source=" ".join(cmd[2:]))
        code, out, err, _ = run(cmd, self.root, 180)
        if code in (124, 127):
            check.status, check.detail = "skip", err
            return check
        if code != 0:
            check.signals.append(Signal(
                "tracing-check", "frontend", "critical", "O dashboard de tracing tem erro de sintaxe", location="src/frontend/tracing/src",
                detail="O --check do tracing falhou: a página monta com um arquivo quebrado.", evidence=(err or out).strip()[-600:],
                recommendation="Rodar o comando à mão e corrigir o arquivo apontado.", penalty=20, source="tracing --check"))
        check.status = "fail" if code else "pass"
        check.detail = (out or err).strip().splitlines()[-1][:160] if (out or err).strip() else f"código {code}"
        return check

    # ---------------------------------------------------------------- dependências e segurança

    def check_lock(self) -> Check:
        check = Check("lock", "uv.lock em dia com o pyproject.toml", source="uv lock --check")
        code, out, err, _ = run(["uv", "lock", "--check"], self.root, 120)
        if code in (124, 127):
            check.status, check.detail = "skip", err
            return check
        if code != 0:
            check.signals.append(Signal(
                "lock", "deps", "critical", "uv.lock desatualizado em relação ao pyproject.toml", location="uv.lock",
                detail="Quem clonar o repositório instala versões diferentes das declaradas.", evidence=(err or out).strip()[-400:],
                recommendation="Rodar uv lock e commitar o uv.lock junto com o pyproject.toml.", penalty=15, source="uv"))
        check.status = "fail" if code else "pass"
        check.detail = "o lock confere com o pyproject.toml" if code == 0 else "o lock não confere"
        return check
