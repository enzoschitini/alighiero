"""ChatCLI: orquestra o loop do chat, o histórico e a comunicação com o agente."""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Callable

from rich.console import Console

from src.frontend.cli.banner import Banner
from src.frontend.cli.commands import Command, CommandRegistry
from src.frontend.cli.models import (
    TEMPERATURES,
    THINKING_LEVELS,
    parse_temperature,
    parse_thinking,
)
from src.frontend.cli.prompt import ChatPrompt, SlashCompleter
from src.frontend.cli.live_turn import VERBOSITY_LEVELS
from src.frontend.cli.renderer import Renderer
from src.frontend.cli.theme import APP_NAME, APP_VERSION
from src.harness.streaming import AgentStreamer, StreamOptions
from src.harness.model.catalog import enabled_models, resolve_choice
from src.harness.results import manage_result_json


class ChatCLI:
    """Controla a sessão de chat. A aparência fica no `Renderer`/`Banner`, os comandos no
    `CommandRegistry`; aqui só vivem o loop, o histórico e as chamadas ao agente.

    Para trocar o agente em execução basta instanciar outro `ChatCLI`.
    O JSON completo do último turno é salvo em agent_result.json.
    """

    def __init__(
        self,
        agent: Any,
        gateway: Any,
        *,
        name: str = APP_NAME,
        version: str = APP_VERSION,
        agent_name: str | None = None,
        console: Console | None = None,
        agent_factory: Callable[[Any], tuple[Any, Any]] | None = None,
        models: list | None = None,
        memory: Any | None = None,
        toolkit: Any | None = None,
        stream_options: StreamOptions | None = None,
        tracer: Any | None = None,
    ) -> None:
        """`agent_factory(model_config) -> (agent, gateway)` habilita o comando /model.
        `memory` (um `MemoryBuilder`) habilita as sessões: grava cada turno e o comando /sessions.
        `toolkit` (um `ToolkitBuilder`) dá o canal lateral ao streamer (seção de fontes).
        `stream_options` (`StreamOptions`) configura o streaming da resposta (granularidade etc.).
        `tracer` (um `Tracer`) grava o rastreamento detalhado de cada turno em `data/tracing/`."""
        self.channel = toolkit.channel if toolkit is not None else None
        self.stream_options = stream_options
        self.tracer = tracer
        self.verbosity = "off"   # /details: off (só o essencial) | on (secundários) | debug
        self.agent = agent
        self.gateway = gateway
        self.agent_factory = agent_factory
        self.memory = memory
        self.models = models if models is not None else enabled_models()   # só provedores com chave no .env
        self.agent_name = agent_name or getattr(gateway.config, "model_id", "agent")
        self.console = console or Console()
        self.banner = Banner(name, version, self.agent_name)
        self.view = Renderer(self.console, self.agent_name)
        self._refresh_session()
        self.commands = self._build_commands()
        self.prompt = ChatPrompt(
            self.console,
            SlashCompleter(
                self.commands.listing,
                {
                    "/model": lambda: [m.spec for m in self.models],
                    "/temperature": lambda: ["default"] + [f"{v:.1f}" for _, v in TEMPERATURES if v is not None],
                    "/thinking": lambda: ["default", "off", "low", "medium", "high"],
                    "/details": lambda: list(VERBOSITY_LEVELS),
                    "/sessions": lambda: [s.id for s in self.memory.sessions()] if self.memory else [],
                },
            ),
        )
        self.messages: list = []
        self._running = False

    # ------------------------------------------------------------------ ciclo
    def run(self) -> None:
        self._running = True
        self.banner.render(self.console)
        while self._running:
            text = self._read_input()
            if text is None:
                break
            if not text:
                continue
            if self.commands.is_command(text):
                if not self.commands.dispatch(text):
                    self.view.unknown_command(text)
                continue
            self._send(text)
        self.view.goodbye()

    def _read_input(self) -> str | None:
        try:
            self.view.separator()
            return self.prompt.ask().strip()
        except (EOFError, KeyboardInterrupt):
            return None

    def _send(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})
        streamer = AgentStreamer(self.agent, self.gateway, options=self.stream_options, channel=self.channel,
                                tracer=self.tracer, origin="cli")
        # Cópia: o LangGraph converte, no lugar, os itens da lista recebida em objetos de mensagem.
        handle = streamer.start(list(self.messages))
        try:
            with self.view.live_turn(self.verbosity) as live:
                for event in handle:
                    live.handle(event)
        except KeyboardInterrupt:
            handle.cancel()
            self.messages.pop()
            self.view.notice("\nResponse interrupted.")
            return

        result = handle.result
        if result.error is not None:
            self.messages.pop()  # mantém o histórico consistente
            self.view.error(result.error, f"model call {self.gateway.config.spec}")
            return

        manage_result_json(result.state)   # o resultado completo do turno (com as tools) fica no JSON
        answer = result.answer
        self._remember(answer)
        if not live.metrics_printed and result.report is not None:
            self.view.metrics(result.report, result.stats)
        self._save_turn(text, answer)

    def _remember(self, answer: str) -> None:
        """Guarda no histórico só o texto da resposta, sem as chamadas e os resultados das tools do turno.

        Reenviar `result["messages"]` fazia cada pergunta carregar os resultados brutos de todas as buscas anteriores
        (milhares de tokens por chamada) e, com o resumo de contexto, disparava o resumo do histórico inteiro a cada
        turno: o agente é chamado sem checkpointer, então o resumo anterior se perdia. A resposta já traz o que a
        busca encontrou, e este é o mesmo formato que /sessions usa ao retomar uma sessão."""
        if answer.strip():
            self.messages.append({"role": "assistant", "content": answer})
        else:
            self.messages.pop()  # sem resposta: tira também a pergunta, para o histórico não ficar torto

    # ----------------------------------------------------------------- sessões
    def _refresh_session(self) -> None:
        """Atualiza no banner o ID da sessão atual e o número de mensagens."""
        if self.memory is not None:
            self.banner.session = (self.memory.session_id, self.memory.message_count())

    def _save_turn(self, user_text: str, answer: str) -> None:
        """Grava o turno na sessão atual. Uma falha ao gravar não derruba o chat: só avisa."""
        if self.memory is None:
            return
        try:
            self.memory.record_turn(user_text, answer)
            self._refresh_session()
        except Exception as e:
            self.view.error(e, f"saving the message to session {self.memory.session_id}")

    def _cmd_sessions(self, args: str = "") -> None:
        """`/sessions` abre a lista; `/sessions <id>` retoma direto. A conversa continua com o contexto salvo."""
        sessions = self.memory.sessions()
        if not sessions:
            self.view.notice("No saved sessions.")
            return
        if args:
            chosen = next((s for s in sessions if s.id == args.strip()), None)
        else:
            labels = [self.view.session_label(s, s.id == self.memory.session_id) for s in sessions]
            current = next((i for i, s in enumerate(sessions) if s.id == self.memory.session_id), 0)
            picked = self._pick_setting("Session", labels, current)
            if picked is None:
                self.view.notice("No changes.")
                return
            chosen = sessions[picked]
        if chosen is None:
            self.view.notice("Session not found (use /sessions to see the list).")
            return
        if chosen.id == self.memory.session_id:
            self.view.notice("That session is already active.")
            return
        self.memory.resume(chosen.id)
        self.messages = self.memory.history()
        self._redraw()
        for message in self.messages:  # mostra a conversa anterior para dar contexto visual
            if message["role"] == "user":
                self.view.user_message(message["content"])
            else:
                self.view.agent_message(message["content"])
        self.view.notice(f"Session {chosen.id} resumed: {len(self.messages)} messages (the conversation continues)")

    def _redraw(self) -> None:
        """Limpa a tela e redesenha o banner (com a sessão atual)."""
        self._refresh_session()
        self.console.clear()
        self.banner.render(self.console)

    # --------------------------------------------------------------- comandos
    def _build_commands(self) -> CommandRegistry:
        registry = CommandRegistry()
        registry.register(Command("/help", "show this help", self._cmd_help))
        registry.register(
            Command("/clear", "start a new empty session (and clear the screen)", self._cmd_clear)
        )
        if self.memory is not None:
            registry.register(
                Command("/sessions", "resume a previous session (also: /sessions <id>)", self._cmd_sessions)
            )
        registry.register(
            Command("/details", "agent step details: off, on or debug (no argument shows the current level)", self._cmd_details)
        )
        registry.register(Command("/metrics", "accumulated session totals", self._cmd_metrics))
        registry.register(
            Command("/exit", "quit the chat (also: /quit)", self._cmd_exit, ("/quit", "exit", "quit"))
        )
        if self.agent_factory is not None:
            registry.register(Command("/model", "choose the model (also: /model provider:model)", self._cmd_model))
            registry.register(Command("/temperature", "set the temperature (also: /temperature 0.7)", self._cmd_temperature))
            registry.register(Command("/thinking", "set the thinking level (also: /thinking high)", self._cmd_thinking))
        return registry

    def _cmd_help(self, args: str = "") -> None:
        self.view.commands_table(self.commands.listing())

    def _cmd_clear(self, args: str = "") -> None:
        self.messages = []
        if self.memory is not None:
            self.memory.new_session()  # a sessão anterior continua salva e pode ser retomada com /sessions
        self._redraw()
        self.view.notice("New session started." if self.memory is not None else "History cleared.")

    def _cmd_details(self, args: str = "") -> None:
        """`/details [off|on|debug]`: quanto mostrar dos passos do agente (on = também os secundários, debug = tudo)."""
        level = args.strip().lower()
        if not level:
            self.view.notice(f"Details: {self.verbosity} (use /details off|on|debug)")
        elif level in VERBOSITY_LEVELS:
            self.verbosity = level
            self.view.notice(f"Details set to: {level}")
        else:
            self.view.notice("Invalid level (use: off, on, debug).")

    def _cmd_metrics(self, args: str = "") -> None:
        self.view.totals_table(self.gateway.totals())

    def _cmd_model(self, args: str = "") -> None:
        """`/model` abre o menu; `/model provider:modelo` (ou número) troca direto."""
        current = self.gateway.config
        choice = args
        if not choice:
            choice = self._pick_model(current.spec)
        if not choice:
            self.view.notice("No changes.")
            return
        new_config = resolve_choice(choice, self.models, current)
        if new_config is None:
            self.view.notice("Invalid choice.")
            return
        if new_config.spec == current.spec:
            self.view.notice("That model is already active.")
            return
        self._apply_config(new_config, f"Model set to: {new_config.spec}")

    def _cmd_temperature(self, args: str = "") -> None:
        """`/temperature` abre o seletor; `/temperature 0.7` (ou `default`) aplica direto."""
        current = self.gateway.config
        if args:
            ok, value = parse_temperature(args)
            if not ok:
                self.view.notice("Invalid temperature (use a number between 0 and 2, or 'default').")
                return
        else:
            picked = self._pick_setting(
                "Temperature", [label for label, _ in TEMPERATURES],
                next((i for i, (_, v) in enumerate(TEMPERATURES) if v == current.temperature), 0),
                other="Other… (type a number between 0 and 2)",
            )
            if picked is None:
                self.view.notice("No changes.")
                return
            if picked < len(TEMPERATURES):
                value = TEMPERATURES[picked][1]
            else:
                ok, value = parse_temperature(self._ask_free("0-2"))
                if not ok:
                    self.view.notice("Invalid temperature.")
                    return
        label = "default" if value is None else f"{value:g}"
        self._apply_config(replace(current, temperature=value), f"Temperature set to: {label}")

    def _cmd_thinking(self, args: str = "") -> None:
        """`/thinking` abre o seletor; `/thinking high` (off/low/medium/high/default) aplica direto."""
        current = self.gateway.config
        if args:
            ok, value = parse_thinking(args)
            if not ok:
                self.view.notice("Invalid level (use: default, off, low, medium, high).")
                return
        else:
            picked = self._pick_setting(
                "Thinking", [label for label, _ in THINKING_LEVELS],
                next((i for i, (_, v) in enumerate(THINKING_LEVELS) if v == current.thinking), 0),
            )
            if picked is None:
                self.view.notice("No changes.")
                return
            value = THINKING_LEVELS[picked][1]
        self._apply_config(replace(current, thinking=value), f"Thinking set to: {value or 'default'}")

    # ------------------------------------------------------------ auxiliares
    def _ask_free(self, hint: str) -> str:
        try:
            return self.console.input(f"[grey50]{hint}[/] ❯ ").strip()
        except (EOFError, KeyboardInterrupt):
            return ""

    def _pick_setting(self, title: str, labels: list[str], current: int, other: str | None = None) -> int | None:
        """Seletor com setas (terminal) ou menu numerado (fallback). Devolve o índice ou None.
        O índice `len(labels)` significa a opção extra `other` (texto livre)."""
        options = labels + ([other] if other else [])
        try:
            if self.prompt.interactive:
                return self.prompt.select(options, current, title=f"Choose: {title}")
            for i, label in enumerate(options, start=1):
                self.console.print(f"  [bold]{i}[/]  {label}")
            choice = self._ask_free("number (enter to cancel)")
            if choice.isdigit() and 1 <= int(choice) <= len(options):
                return int(choice) - 1
        except (EOFError, KeyboardInterrupt):
            pass
        return None

    def _apply_config(self, new_config: Any, message: str) -> None:
        """Reconstrói agente/gateway com a nova configuração; em caso de erro mantém a anterior."""
        try:
            with self.view.status(f"applying {new_config.spec}…"):
                agent, gateway = self.agent_factory(new_config)
        except Exception as e:
            self.view.error(e, f"configuring {new_config.spec} (previous model kept)")
            return
        self.agent, self.gateway = agent, gateway
        self.agent_name = new_config.model_id
        self.banner.agent_name = self.view.agent_name = self.agent_name
        self.view.notice(f"{message} (the conversation continues)")

    def _pick_model(self, current_spec: str) -> str:
        """Pede o modelo ao usuário: seletor com setas (terminal) ou menu numerado (fallback)."""
        other = "Other… (type provider:model)"
        try:
            if self.prompt.interactive:
                options = [m.spec for m in self.models] + [other]
                current = next((i for i, m in enumerate(self.models) if m.spec == current_spec), 0)
                picked = self.prompt.select(options, current, title="Choose a model")
                if picked is None:
                    return ""
                if picked < len(self.models):
                    return self.models[picked].spec
                return self.view.model_prompt().strip()  # "Other…": texto livre
            self.view.model_menu(self.models, current_spec)
            return self.view.model_prompt().strip()
        except (EOFError, KeyboardInterrupt):
            return ""

    def _cmd_exit(self, args: str = "") -> None:
        self._running = False
