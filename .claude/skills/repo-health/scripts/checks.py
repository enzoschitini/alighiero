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
from common import L, Check, Signal, ljoin, lmap, plural, read_text, rel, run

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
                checks.append(Check(check_id, check_id, "skip", L("unknown check: no method for this id", "check desconhecido: não há método para este id",
                                                                  "check sconosciuto: nessun metodo per questo id"), "checks.py"))
                continue
            try:
                checks.append(method())
            except Exception as error:
                failure = f"{type(error).__name__}: {error}"
                checks.append(Check(check_id, check_id, "skip", L(f"the check crashed: {failure}", f"o check quebrou: {failure}",
                                                                  f"il check si è interrotto: {failure}"), "checks.py"))
        self.tools["project checks"] = str(len(checks))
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
                failure = f"{type(error).__name__}: {error}"
                self._rules_error = L(f"could not load {file.name}: {failure}", f"não deu para carregar {file.name}: {failure}",
                                      f"impossibile caricare {file.name}: {failure}")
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
        check = Check("layers", L("Dependency direction between layers", "Direção de dependência entre camadas", "Direzione delle dipendenze tra i livelli"),
                      source=source)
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
            arrow = f"{mod.split('.', 1)[1]} → {name.split('.')[1]}"
            rule = "storage ← harness ← agents/applications ← frontend"
            check.signals.append(Signal(
                f"layer:{key}", "architecture", "critical",
                L(f"Forbidden import: {arrow}", f"Import proibido: {arrow}", f"Import vietato: {arrow}"),
                location=f"{file}:{line}",
                detail=L(f"{mod} imports {name}, which the layer rule does not allow ({rule}; the frontend only uses the catalog.py files).",
                         f"{mod} importa {name}, o que a regra de camadas não permite ({rule}; o frontend só usa os catalog.py).",
                         f"{mod} importa {name}, cosa che la regola dei livelli non permette ({rule}; il frontend usa solo i catalog.py)."),
                evidence=L(f"{file}:{line}  imports {name}", f"{file}:{line}  importa {name}", f"{file}:{line}  importa {name}"),
                recommendation=L("Expose what is missing through the right layer's catalog.py, or move the code to a layer that may import it.",
                                 "Expor o que falta pelo catalog.py da camada certa, ou mover o código para a camada que pode importar.",
                                 "Esporre ciò che manca tramite il catalog.py del livello giusto, o spostare il codice in un livello che può importarlo."),
                source="test_layers"))
        if gone:
            ng = len(gone)
            check.signals.append(Signal(
                "layer-debt:stale-list", "architecture", "warning",
                L(f"{ng} KNOWN_VIOLATIONS items are already fixed", f"{ng} itens de KNOWN_VIOLATIONS já foram resolvidos",
                  f"{ng} voci di KNOWN_VIOLATIONS sono già risolte"),
                location=source,
                detail=L("The import is gone from the code but still on the debt list; the test fails until the list is updated.",
                         "O import sumiu do código, mas continua na lista de dívida; o teste falha até a lista ser atualizada.",
                         "L'import è sparito dal codice ma resta nella lista del debito; il test fallisce finché la lista non viene aggiornata."),
                evidence="\n".join(gone[:10]),
                recommendation=L("Remove these items from KNOWN_VIOLATIONS.", "Tirar esses itens de KNOWN_VIOLATIONS.", "Togliere queste voci da KNOWN_VIOLATIONS."),
                fingerprint=_sha(*gone), source="test_layers"))
        if known & current:
            debt = sorted(known & current)
            by_module = {}
            for item in debt:
                by_module.setdefault(item.split(" importa ")[0], 0)
                by_module[item.split(" importa ")[0]] += 1
            nd = len(debt)
            check.signals.append(Signal(
                "layer-debt", "architecture", "improvement",
                L(f"{nd} known forbidden imports (listed debt)", f"{nd} imports proibidos conhecidos (dívida listada)",
                  f"{nd} import vietati noti (debito elencato)"),
                location=source,
                detail=L("Layer debt recorded in KNOWN_VIOLATIONS: the test passes with it, but each item is a shortcut between layers.",
                         "Dívida de camadas registrada em KNOWN_VIOLATIONS: o teste passa com ela, mas cada item é um atalho entre camadas.",
                         "Debito di livelli registrato in KNOWN_VIOLATIONS: il test passa, ma ogni voce è una scorciatoia tra livelli."),
                evidence="\n".join(f"{m}  ({n})" for m, n in sorted(by_module.items(), key=lambda x: -x[1])),
                recommendation=L("Pay the debt module by module, starting with those with the most items; remove each from the list when it is gone.",
                                 "Pagar a dívida módulo a módulo, começando pelos que têm mais itens; tirar cada um da lista quando sumir.",
                                 "Ripagare il debito modulo per modulo, partendo da quelli con più voci; togliere ciascuna dalla lista quando sparisce."),
                effort="L", penalty=min(8.0, 0.3 * len(debt)), source="test_layers"))
        check.status = "fail" if new or gone else ("warn" if known & current else "pass")
        nn, nk, ng = len(new), len(known & current), len(gone)
        check.detail = ljoin("", [L(f"{nn} new forbidden imports; {nk} in the known debt", f"{nn} imports proibidos novos; {nk} na dívida conhecida",
                                    f"{nn} nuovi import vietati; {nk} nel debito noto"),
                                  L(f"; {ng} already fixed but still listed", f"; {ng} já resolvidos ainda listados", f"; {ng} già risolti ma ancora elencati") if gone else ""])
        check.facts = {"new": len(new), "known": len(known & current), "stale": len(gone)}
        return check

    def check_harness_names(self) -> Check:
        check = Check("harness-names", L("The harness names no agent, subagent or tool", "O harness não cita agente, subagente nem ferramenta",
                                         "L'harness non nomina agenti, subagenti né strumenti"), source=self.config["code"]["packages_layers_rule"])
        rules = self.rules()
        if rules is None:
            check.status, check.detail = "skip", self._rules_error
            return check
        words = getattr(rules, "AGENT_WORDS", ())
        hits = [f"{rel(path, self.root)}:{n}  {word}" for path, _, source in rules.sources("harness")
                for n, line in enumerate(source.splitlines(), 1) for word in words if word in line]
        if hits:
            nh = len(hits)
            check.signals.append(Signal(
                "harness-names", "architecture", "critical",
                L(f"The harness names {nh} agents or tools", f"O harness cita {nh} nomes de agentes ou ferramentas", f"L'harness nomina {nh} agenti o strumenti"),
                location=hits[0].split("  ")[0],
                detail=L("The harness is generic: naming a specific agent or tool ties the base to one case.",
                         "O harness é genérico: citar um agente ou ferramenta específica prende a base a um caso.",
                         "L'harness è generico: nominare un agente o uno strumento specifico lega la base a un caso."),
                evidence="\n".join(hits[:10]),
                recommendation=L("Move the name into the agent and receive it as a parameter (AgentSpec, ToolGroup).",
                                 "Mover o nome para o agente e receber por parâmetro (AgentSpec, ToolGroup).",
                                 "Spostare il nome nell'agente e riceverlo come parametro (AgentSpec, ToolGroup)."),
                fingerprint=_sha(*hits), source="test_layers"))
        check.status = "fail" if hits else "pass"
        listed = ", ".join(words)
        check.detail = L(f"{len(hits)} mentions in src/harness", f"{len(hits)} citações em src/harness", f"{len(hits)} citazioni in src/harness") if hits \
            else L(f"none of the words ({listed}) in src/harness", f"nenhuma das palavras ({listed}) em src/harness", f"nessuna delle parole ({listed}) in src/harness")
        return check

    def check_loose_packages(self) -> Check:
        check = Check("loose-packages", L("Code only inside the layers", "Código só dentro das camadas", "Codice solo dentro i livelli"),
                      source=self.config["code"]["packages_layers_rule"])
        rules = self.rules()
        if rules is None:
            check.status, check.detail = "skip", self._rules_error
            return check
        arch = self.architecture() or {"outside": []}
        new = [o for o in arch["outside"] if not o["known"]]
        known = [o for o in arch["outside"] if o["known"]]
        for item in new:
            pkg, loc = f"src/{item['name']}", item["loc"]
            check.signals.append(Signal(
                f"loose:{item['name']}", "architecture", "warning",
                L(f"New package outside the layers: {pkg}", f"Pacote novo fora das camadas: {pkg}", f"Nuovo pacchetto fuori dai livelli: {pkg}"),
                location=pkg,
                detail=L("Code outside storage/harness/agents/applications/frontend has no import rule.",
                         "Código fora de storage/harness/agents/applications/frontend não tem regra de import.",
                         "Il codice fuori da storage/harness/agents/applications/frontend non ha regole di import."),
                evidence=L(f"{pkg}: {loc} lines", f"{pkg}: {loc} linhas", f"{pkg}: {loc} righe"),
                recommendation=L("Move it into the layer that uses it.", "Mover para a camada que o usa.", "Spostarlo nel livello che lo usa."),
                source="test_layers"))
        check.status = "fail" if new else ("warn" if known else "pass")
        names = ", ".join(o["name"] for o in known)
        check.detail = ljoin("", [
            L(f"{len(new)} new packages outside the layers; ", f"{len(new)} pacotes novos fora das camadas; ",
              f"{len(new)} nuovi pacchetti fuori dai livelli; ") if new else "",
            L(f"{len(known)} known ({names})", f"{len(known)} conhecidos ({names})", f"{len(known)} noti ({names})") if known
            else L("no package outside the layers", "nenhum pacote fora das camadas", "nessun pacchetto fuori dai livelli")])
        return check

    # ---------------------------------------------------------------- convenções

    def check_entry_points(self) -> Check:
        check = Check("entry-points", L("Entry points set sys.path before importing src", "Entry points ajustam o sys.path antes de importar src",
                                        "Gli entry point impostano sys.path prima di importare src"), source="CLAUDE.md · Conventions")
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
            short = file.rsplit('/', 1)[-1]
            check.signals.append(Signal(
                f"entry-point:{file}", "docs", "warning",
                L(f"{short} does not run from the Play button", f"{short} não roda pelo botão Play", f"{short} non parte dal pulsante Play"),
                location=f"{file}:{line}",
                detail=L("The file has a __main__ block and imports src before putting the repo root on sys.path.",
                         "O arquivo tem um bloco __main__ e importa src antes de colocar a raiz do repo no sys.path.",
                         "Il file ha un blocco __main__ e importa src prima di mettere la radice del repo in sys.path."),
                evidence=L(f"{file}:{line}  first src import, with no sys.path.insert before it",
                           f"{file}:{line}  primeiro import de src, sem sys.path.insert antes",
                           f"{file}:{line}  primo import di src, senza sys.path.insert prima"),
                recommendation=L("Copy the _RAIZ / sys.path.insert block from src/frontend/cli/__main__.py to the top and mark the imports with # noqa: E402.",
                                 "Copiar o bloco _RAIZ / sys.path.insert de src/frontend/cli/__main__.py para o topo e marcar os imports com # noqa: E402.",
                                 "Copiare il blocco _RAIZ / sys.path.insert da src/frontend/cli/__main__.py in cima e marcare gli import con # noqa: E402."),
                penalty=2, source="entry-points"))
        check.status = "warn" if missing else "pass"
        nm = len(missing)
        check.detail = L(f"{nm} of {total} entry points without the fix", f"{nm} de {total} entry points sem o ajuste",
                         f"{nm} di {total} entry point senza l'impostazione") if missing \
            else L(f"{total} entry points checked", f"{total} entry points conferidos", f"{total} entry point controllati")
        return check

    @staticmethod
    def _import_names(node) -> list[str]:
        if isinstance(node, ast.Import):
            return [a.name for a in node.names]
        return [node.module or ""] if node.level == 0 else []

    def check_prompt_parity(self) -> Check:
        check = Check("prompt-parity", L("Prompts match between the agents", "Prompts iguais entre os agentes", "Prompt uguali tra gli agenti"),
                      source="CLAUDE.md · How an agent is assembled")
        diffs, only = [], []
        for left, right in self.project.get("prompt_pairs", []):
            a, b = self.path(left), self.path(right)
            files = sorted({p.relative_to(a).as_posix() for p in a.rglob("*.md")} | {p.relative_to(b).as_posix() for p in b.rglob("*.md")})
            for name in files:
                fa, fb = a / name, b / name
                if not fa.exists() or not fb.exists():
                    only.append((name, left if fa.exists() else right))
                    continue
                ta, tb = read_text(fa), read_text(fb)
                if ta != tb:
                    la, lb = set(ta.splitlines()), set(tb.splitlines())
                    changed = len(la ^ lb)
                    diffs.append((name, changed, _sha(ta, tb), left, right))
        for name, changed, fingerprint, left, right in diffs:
            diff_cmd = f"diff {left}/{name} {right}/{name}"
            check.signals.append(Signal(
                f"prompt-diff:{name}", "docs", "warning",
                L(f"Prompt differs between the agents: {name}", f"Prompt diferente entre os agentes: {name}", f"Prompt diverso tra gli agenti: {name}"),
                location=f"{left}/{name} · {right}/{name}",
                detail=L("Each agent has its own copy of the prompts. A difference may be on purpose (the research agent has another flow) "
                         "or a change made on one side only.",
                         "Os dois agentes têm cópias próprias dos prompts. Uma diferença pode ser de propósito "
                         "(o fluxo do agente de pesquisa é outro) ou uma mudança feita só num lado.",
                         "Ogni agente ha la sua copia dei prompt. Una differenza può essere voluta (l'agente di ricerca ha un altro flusso) "
                         "o una modifica fatta da un lato solo."),
                evidence=L(f"{changed} lines differ\n{diff_cmd}", f"{changed} linhas diferentes\n{diff_cmd}", f"{changed} righe diverse\n{diff_cmd}"),
                recommendation=L("If the difference is on purpose, accept it in the baseline (it comes back if the text changes). If not, copy the change to the other side.",
                                 "Se a diferença é de propósito, aceitar na baseline (ela volta a aparecer se o texto mudar). Se não, copiar a mudança para o outro lado.",
                                 "Se la differenza è voluta, accettarla nella baseline (ricompare se il testo cambia). Altrimenti, copiare la modifica dall'altro lato."),
                penalty=2, fingerprint=fingerprint, source="prompt-parity"))
        if only:
            no = len(only)
            check.signals.append(Signal(
                "prompt-only-one-side", "docs", "warning",
                L(f"{no} prompts exist in only one of the agents", f"{no} prompts existem só num dos agentes", f"{no} prompt esistono in un solo agente"),
                location=self.project["prompt_pairs"][0][0],
                detail=L("A rule or skill file was created in one agent and not in the other.", "Um arquivo de regra ou skill foi criado num agente e não no outro.",
                         "Un file di regola o skill è stato creato in un agente e non nell'altro."),
                evidence=L("\n".join(f"{n} only in {w}" for n, w in only), "\n".join(f"{n} só em {w}" for n, w in only),
                           "\n".join(f"{n} solo in {w}" for n, w in only)),
                recommendation=L("Create the copy in the other agent, or accept it in the baseline if it is on purpose.",
                                 "Criar a cópia no outro agente ou aceitar na baseline se for de propósito.",
                                 "Creare la copia nell'altro agente, o accettarla nella baseline se è voluto."),
                penalty=2, fingerprint=_sha(*(f"{n} só em {w}" for n, w in only)), source="prompt-parity"))
        check.status = "warn" if diffs or only else "pass"
        nd, no = len(diffs), len(only)
        check.detail = ljoin("", [L(f"{nd} files differ", f"{nd} arquivos diferentes", f"{nd} file diversi"),
                                  L(f", {no} on one side only", f", {no} só num lado", f", {no} solo da un lato") if only else ""]) if diffs or only \
            else L("all shared prompts match", "todos os prompts compartilhados são iguais", "tutti i prompt condivisi sono uguali")
        check.facts = {"different": [d[0] for d in diffs], "only": [f"{n} só em {w}" for n, w in only]}
        return check

    def check_pricing(self) -> Check:
        file = self.project["pricing_file"]
        check = Check("pricing", L("Every model in use has a price", "Todo modelo usado tem preço", "Ogni modello usato ha un prezzo"), source=file)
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
            table, np_ = self.project.get("pricing_table", "DEFAULT_PRICES"), len(prices)
            check.signals.append(Signal(
                f"pricing:{model}", "docs", "warning",
                L(f"Model without a price: {model}", f"Modelo sem preço: {model}", f"Modello senza prezzo: {model}"), location=where,
                detail=L("Without a price in pricing.py, the cost of this model's calls is null in tracing.",
                         "Sem preço em pricing.py, o custo das chamadas desse modelo fica nulo no tracing.",
                         "Senza prezzo in pricing.py, il costo delle chiamate di questo modello è nullo nel tracing."),
                evidence=L(f"{where} uses {model}\n{file}: {np_} models with a price, {model} is not among them",
                           f"{where} usa {model}\n{file}: {np_} modelos com preço, {model} não está entre eles",
                           f"{where} usa {model}\n{file}: {np_} modelli con prezzo, {model} non è tra questi"),
                recommendation=L(f"Add {model} to {table} with the official price and the date.",
                                 f"Adicionar {model} em {table} com o preço oficial e a data.",
                                 f"Aggiungere {model} in {table} con il prezzo ufficiale e la data."),
                penalty=4, source="pricing"))
        check.status = "warn" if missing else "pass"
        ratio, absent = f"{len(models) - len(missing)}/{len(models)}", ", ".join(sorted(missing))
        check.detail = ljoin("", [L(f"{ratio} models in use have a price", f"{ratio} modelos usados têm preço", f"{ratio} modelli usati hanno un prezzo"),
                                  L(f"; missing {absent}", f"; faltam {absent}", f"; mancano {absent}") if missing else ""])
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
        check = Check("app-registry", L("Applications registered in all 3 places", "Aplicações registradas nos 3 lugares",
                                        "Applicazioni registrate in tutti e 3 i posti"), source="catalog.py · RUNNERS · registry.js")
        catalog = self._dict_keys(self.path(p["app_catalog"]), "APPLICATIONS")
        runners = self._dict_keys(self.path(p["app_runners"]), "RUNNERS")
        js = read_text(self.path(p["app_registry_js"]))
        workspaces = set(re.findall(r"^\s*([a-z_]+):\s*\{\s*script", self._js_block(js, "WORKSPACES"), re.M))
        previews = set(re.findall(r"\"([a-z_]+)\"", re.search(r"PREVIEWS\s*=\s*new Set\(\[(.*?)\]\)", js, re.S).group(1))) \
            if "PREVIEWS" in js else set()
        texts = [  # (en, pt, it); o pt entra no fingerprint, que precisa ficar estável
            (catalog - workspaces, "in the catalog, no screen in registry.js", "no catálogo, sem tela em registry.js", "nel catalogo, senza schermata in registry.js"),
            (workspaces - catalog, "screen in registry.js, not in the catalog", "tela em registry.js, fora do catálogo", "schermata in registry.js, fuori dal catalogo"),
            (catalog - runners - previews, "in the catalog, no runner and not marked as a preview", "no catálogo, sem runner e não marcada como prévia",
             "nel catalogo, senza runner e non segnata come anteprima"),
            (runners - catalog, "runner with no catalog entry", "runner sem entrada no catálogo", "runner senza voce nel catalogo"),
            (previews & runners, "marked as a preview, but already has a runner", "marcada como prévia, mas já tem runner",
             "segnata come anteprima, ma ha già un runner"),
        ]
        problems = [L(f"{a}: {en}", f"{a}: {pt}", f"{a}: {it}") for names, en, pt, it in texts for a in sorted(names)]
        if problems:
            check.signals.append(Signal(
                "app-registry", "architecture", "warning",
                L(f"{len(problems)} inconsistencies in the application registry", f"{len(problems)} inconsistências no registro das aplicações",
                  f"{len(problems)} incoerenze nel registro delle applicazioni"),
                location=p["app_catalog"],
                detail=L("An application must be in applications/catalog.py, in RUNNERS and in registry.js (or be a preview).",
                         "Uma aplicação precisa estar em applications/catalog.py, em RUNNERS e em registry.js (ou ser prévia).",
                         "Un'applicazione deve stare in applications/catalog.py, in RUNNERS e in registry.js (o essere un'anteprima)."),
                evidence=ljoin("\n", problems),
                recommendation=L("Complete the missing registration, in all three places.", "Completar o registro que falta, nos três lugares.",
                                 "Completare la registrazione mancante, in tutti e tre i posti."),
                fingerprint=_sha(*(x["pt"] for x in problems)), source="app-registry"))
        check.status = "warn" if problems else "pass"
        shown = ", ".join(sorted(previews))
        check.detail = ljoin("; ", problems) if problems else \
            L(f"{len(catalog)} consistent applications; {shown or 'none'} preview only",
              f"{len(catalog)} aplicações consistentes; {shown or 'nenhuma'} só prévia",
              f"{len(catalog)} applicazioni coerenti; {shown or 'nessuna'} solo anteprima")
        return check

    @staticmethod
    def _js_block(js: str, name: str) -> str:
        start = js.find(name)
        if start < 0:
            return ""
        end = js.find("};", start)
        return js[start:end]

    def check_english_ui(self) -> Check:
        check = Check("english-ui", L("User-facing texts in English", "Textos para o usuário em inglês", "Testi per l'utente in inglese"),
                      source=L("CLAUDE.md · Conventions (heuristic)", "CLAUDE.md · Conventions (heurística)", "CLAUDE.md · Conventions (euristica)"))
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
            short = name.rsplit('/', 1)[-1]
            check.signals.append(Signal(
                f"english-ui:{name}", "docs", "improvement",
                L(f"User-facing text in Portuguese in {short}", f"Texto para o usuário em português em {short}", f"Testo per l'utente in portoghese in {short}"),
                location=lines[0].split("  ")[0],
                detail=L("The project convention is English for everything the user sees (CLI, errors, logs, help).",
                         "A convenção do projeto é inglês em tudo que o usuário vê (CLI, erros, logs, help).",
                         "La convenzione del progetto è l'inglese per tutto ciò che l'utente vede (CLI, errori, log, help)."),
                evidence="\n".join(lines[:6]),
                recommendation=L("Translate the messages into English; comments and docstrings stay in Portuguese.",
                                 "Traduzir as mensagens para inglês; comentários e docstrings continuam em português.",
                                 "Tradurre i messaggi in inglese; commenti e docstring restano in portoghese."),
                penalty=1, fingerprint=str(len(lines)), source="english-ui"))
        check.status = "warn" if hits else "pass"
        nt, nf = sum(len(v) for v in hits.values()), len(hits)
        check.detail = L(f"{nt} texts in {nf} files", f"{nt} textos em {nf} arquivos", f"{nt} testi in {nf} file") if hits else \
            L("no print, log, error or help with Portuguese text", "nenhum print, log, erro ou help com texto em português",
              "nessun print, log, errore o help con testo in portoghese")
        return check

    def check_stale_docs(self) -> Check:
        check = Check("stale-docs", L("Docs only mention modules that exist", "Documentação cita só módulos que existem",
                                      "La documentazione cita solo moduli esistenti"), source="CLAUDE.md · Outdated documentation")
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
            nr = len(refs)
            check.signals.append(Signal(
                f"stale-docs:{name}", "docs", "improvement",
                L(f"{name} mentions {nr} paths that no longer exist", f"{name} cita {nr} caminhos que não existem mais",
                  f"{name} cita {nr} percorsi che non esistono più"),
                location=lines[0].split("  ")[0],
                detail=L("The docs point to renamed modules or folders; whoever follows the text gets lost.",
                         "A documentação aponta para módulos ou pastas renomeados; quem segue o texto se perde.",
                         "La documentazione punta a moduli o cartelle rinominati; chi segue il testo si perde."),
                evidence="\n".join(lines[:8]),
                recommendation=L("Update the paths to the current layered structure.", "Atualizar os caminhos para a estrutura atual em camadas.",
                                 "Aggiornare i percorsi alla struttura attuale a livelli."),
                penalty=1.5, fingerprint=_sha(*refs), source="stale-docs"))
        check.status = "warn" if problems else "pass"
        nb, nf, nd = sum(len(v) for v in problems.values()), len(problems), len(set(files))
        check.detail = L(f"{nb} broken references in {nf} files", f"{nb} referências quebradas em {nf} arquivos",
                         f"{nb} riferimenti rotti in {nf} file") if problems \
            else L(f"{nd} documents checked", f"{nd} documentos conferidos", f"{nd} documenti controllati")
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
        check = Check("i18n", L("Chat texts translated", "Textos do chat traduzidos", "Testi della chat tradotti"), source=f"python -m {module} --missing")
        missing = {}
        for lang in self.project.get("i18n_languages", []):
            code, out, err, _ = run(["uv", "run", "python", "-m", module, "--missing", lang], self.root, 120)
            if code != 0:
                tail = (err or out).strip()[-200:]
                check.status = "skip"
                check.detail = L(f"--missing {lang} failed: {tail}", f"--missing {lang} falhou: {tail}", f"--missing {lang} è fallito: {tail}")
                return check
            missing[lang] = json.loads(out or "{}")
        total = sum(len(v) for v in missing.values())
        for lang, keys in missing.items():
            if keys:
                sample = list(keys)[:6]
                nk = len(keys)
                check.signals.append(Signal(
                    f"i18n:{lang}", "frontend", "critical",
                    L(f"{nk} chat texts without a {lang} translation", f"{nk} textos do chat sem tradução em {lang}",
                      f"{nk} testi della chat senza traduzione in {lang}"),
                    location=f"src/frontend/web/chat/js/i18n/{lang}.js",
                    detail=L("New texts in tr() without the matching translation: they show in English and the i18n test fails.",
                             "Textos novos em tr() sem a tradução correspondente: aparecem em inglês e o teste de i18n falha.",
                             "Testi nuovi in tr() senza la traduzione corrispondente: appaiono in inglese e il test di i18n fallisce."),
                    evidence="\n".join(f"\"{k}\"" for k in sample) + (f"\n… +{len(keys) - 6}" if len(keys) > 6 else ""),
                    recommendation=L(f"uv run python -m {module} --missing {lang} > missing.json, translate and apply with --merge {lang}.",
                                     f"uv run python -m {module} --missing {lang} > faltando.json, traduzir e aplicar com --merge {lang}.",
                                     f"uv run python -m {module} --missing {lang} > mancanti.json, tradurre e applicare con --merge {lang}."),
                    penalty=min(15.0, 4 + 0.5 * len(keys)), fingerprint=_sha(*sorted(keys)), source="i18n"))
        check.status = "fail" if total else "pass"
        langs = ", ".join(missing)
        check.detail = ljoin(", ", [L(f"{len(v)} untranslated in {k}", f"{len(v)} sem tradução em {k}", f"{len(v)} non tradotti in {k}")
                                    for k, v in missing.items()]) if total else \
            L(f"all keys translated in {langs}", f"todas as chaves traduzidas em {langs}", f"tutte le chiavi tradotte in {langs}")
        return check

    def check_csp(self) -> Check:
        chat = self.path(self.project["chat_dir"])
        check = Check("csp", L("Chat with no inline scripts or handlers", "Chat sem scripts nem handlers inline", "Chat senza script né handler inline"),
                      source=f"{self.project['chat_dir']} · CSP script-src 'self'")
        rules = [
            (".html", re.compile(r"<script(?![^>]*\bsrc=)[^>]*>\s*\S", re.I), L("inline script", "script inline", "script inline")),
            (".html", re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I), L("inline handler", "handler inline", "handler inline")),
            (".js", re.compile(r"[`\"'][^`\"']*\son[a-z]+=\\?[\"'][^`\"']*[`\"']"),
             L("inline handler in built HTML", "handler inline em HTML montado", "handler inline in HTML costruito")),
            (".js", re.compile(r"\beval\s*\(|\bnew Function\s*\("), "eval / new Function"),
            (".js", re.compile(r"javascript:"), L("javascript: URL", "URL javascript:", "URL javascript:")),
        ]
        hits: dict[str, list] = {}
        for path in sorted(chat.rglob("*")):
            if path.suffix not in (".html", ".js") or "vendor" in path.parts:
                continue
            name = rel(path, self.root)
            for number, line in enumerate(read_text(path).splitlines(), 1):
                for suffix, pattern, label in rules:
                    if path.suffix == suffix and pattern.search(line) and not line.strip().startswith(("//", "*")):
                        code_line = line.strip()[:80]
                        hits.setdefault(name, []).append(lmap(lambda lb: f"{name}:{number}  {lb}: {code_line}", label))
        for name, lines in sorted(hits.items()):
            short = name.rsplit('/', 1)[-1]
            check.signals.append(Signal(
                f"csp:{name}", "frontend", "warning",
                L(f"Inline code the CSP blocks in {short}", f"Código inline que a CSP bloqueia em {short}", f"Codice inline che la CSP blocca in {short}"),
                location=lines[0]["en"].split("  ")[0],
                detail=L("With script-src 'self', inline scripts and handlers do not run: the feature breaks silently.",
                         "Com script-src 'self', scripts e handlers inline não rodam: o recurso quebra em silêncio.",
                         "Con script-src 'self', script e handler inline non vengono eseguiti: la funzione si rompe in silenzio."),
                evidence=ljoin("\n", lines[:6]),
                recommendation=L("Replace it with addEventListener in a .js file of the chat itself.", "Trocar por addEventListener num arquivo .js do próprio chat.",
                                 "Sostituirlo con addEventListener in un file .js della chat stessa."),
                penalty=4, fingerprint=str(len(lines)), source="csp"))
        check.status = "warn" if hits else "pass"
        nt, nf = sum(len(v) for v in hits.values()), len(hits)
        check.detail = L(f"{nt} occurrences in {nf} files", f"{nt} ocorrências em {nf} arquivos", f"{nt} occorrenze in {nf} file") if hits else \
            L("no inline script, handler, eval or javascript:", "nenhum script, handler, eval ou javascript: inline",
              "nessuno script, handler, eval o javascript: inline")
        return check

    def check_no_cdn(self) -> Check:
        check = Check("no-cdn", L("No CDN or external resources", "Sem CDN nem recursos externos", "Nessuna CDN né risorsa esterna"),
                      source="CLAUDE.md · Web frontend")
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
            nh = len(hits)
            check.signals.append(Signal(
                "no-cdn", "frontend", "warning",
                L(f"{nh} resources loaded from outside", f"{nh} recursos carregados de fora", f"{nh} risorse caricate dall'esterno"),
                location=hits[0].split("  ")[0],
                detail=L("The frontend is served locally only; an external resource breaks offline and leaks access to third parties.",
                         "O frontend é servido só localmente; um recurso externo quebra offline e vaza o acesso a terceiros.",
                         "Il frontend è servito solo in locale; una risorsa esterna si rompe offline e rivela l'accesso a terzi."),
                evidence="\n".join(hits[:8]),
                recommendation=L("Copy the resource into the frontend folder (like vendor/) and point to the local path.",
                                 "Copiar o recurso para a pasta do frontend (como vendor/) e apontar para o caminho local.",
                                 "Copiare la risorsa nella cartella del frontend (come vendor/) e puntare al percorso locale."),
                fingerprint=_sha(*hits), source="no-cdn"))
        check.status = "warn" if hits else "pass"
        check.detail = L(f"{len(hits)} external references", f"{len(hits)} referências externas", f"{len(hits)} riferimenti esterni") if hits else \
            L("all scripts, styles and fonts are local", "todos os scripts, estilos e fontes são locais", "tutti gli script, stili e font sono locali")
        return check

    def check_tracing_check(self) -> Check:
        cmd = self.project["tracing_check"]
        check = Check("tracing-check", L("Tracing JS and CSS without syntax errors", "JS e CSS do tracing sem erro de sintaxe",
                                         "JS e CSS del tracing senza errori di sintassi"), source=" ".join(cmd[2:]))
        code, out, err, _ = run(cmd, self.root, 180)
        if code in (124, 127):
            check.status, check.detail = "skip", err
            return check
        if code != 0:
            check.signals.append(Signal(
                "tracing-check", "frontend", "critical",
                L("The tracing dashboard has a syntax error", "O dashboard de tracing tem erro de sintaxe", "La dashboard di tracing ha un errore di sintassi"),
                location="src/frontend/tracing/src",
                detail=L("The tracing --check failed: the page is built with a broken file.", "O --check do tracing falhou: a página monta com um arquivo quebrado.",
                         "Il --check del tracing è fallito: la pagina viene costruita con un file rotto."),
                evidence=(err or out).strip()[-600:],
                recommendation=L("Run the command by hand and fix the file it points to.", "Rodar o comando à mão e corrigir o arquivo apontado.",
                                 "Eseguire il comando a mano e correggere il file indicato."), penalty=20, source="tracing --check"))
        check.status = "fail" if code else "pass"
        check.detail = (out or err).strip().splitlines()[-1][:160] if (out or err).strip() else L(f"exit code {code}", f"código {code}", f"codice {code}")
        return check

    # ---------------------------------------------------------------- dependências e segurança

    def check_lock(self) -> Check:
        check = Check("lock", L("uv.lock in sync with pyproject.toml", "uv.lock em dia com o pyproject.toml", "uv.lock allineato con pyproject.toml"),
                      source="uv lock --check")
        code, out, err, _ = run(["uv", "lock", "--check"], self.root, 120)
        if code in (124, 127):
            check.status, check.detail = "skip", err
            return check
        if code != 0:
            check.signals.append(Signal(
                "lock", "deps", "critical",
                L("uv.lock out of date with pyproject.toml", "uv.lock desatualizado em relação ao pyproject.toml", "uv.lock non aggiornato rispetto a pyproject.toml"),
                location="uv.lock",
                detail=L("Whoever clones the repository installs versions different from the declared ones.",
                         "Quem clonar o repositório instala versões diferentes das declaradas.",
                         "Chi clona il repository installa versioni diverse da quelle dichiarate."),
                evidence=(err or out).strip()[-400:],
                recommendation=L("Run uv lock and commit uv.lock together with pyproject.toml.", "Rodar uv lock e commitar o uv.lock junto com o pyproject.toml.",
                                 "Eseguire uv lock e fare commit di uv.lock insieme a pyproject.toml."), penalty=15, source="uv"))
        check.status = "fail" if code else "pass"
        check.detail = L("the lock matches pyproject.toml", "o lock confere com o pyproject.toml", "il lock corrisponde a pyproject.toml") if code == 0 \
            else L("the lock does not match", "o lock não confere", "il lock non corrisponde")
        return check
