"""Lista de marcar no terminal: setas movem, espaço marca, enter confirma, Esc/q/Ctrl+C cancela.

A lógica fica em `MenuState` (testável sem terminal); `choose` só liga as teclas e desenha.
"""

from dataclasses import dataclass, field

from prompt_toolkit.application import Application
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import FormattedTextControl, Layout, Window
from prompt_toolkit.styles import Style

from src.frontend.launcher.targets import Target

STYLE = Style.from_dict({
    "title": "bold", "cursor": "bold ansicyan", "marked": "ansigreen", "detail": "ansibrightblack", "hint": "ansibrightblack",
})


@dataclass
class MenuState:
    targets: list[Target]
    cursor: int = 0
    marked: set[str] = field(default_factory=set)

    def move(self, step: int) -> None:
        self.cursor = (self.cursor + step) % len(self.targets)

    def toggle(self) -> None:
        self.marked ^= {self.targets[self.cursor].key}

    def toggle_all(self) -> None:
        keys = {t.key for t in self.targets}
        self.marked = set() if self.marked == keys else keys

    def result(self) -> list[Target]:
        """O que foi marcado; sem nada marcado, o item sob o cursor (enter direto = iniciar só ele)."""
        chosen = [t for t in self.targets if t.key in self.marked]
        return chosen or [self.targets[self.cursor]]

    def render(self, agent: str | None) -> StyleAndTextTuples:
        lines: StyleAndTextTuples = [("class:title", "Alighiero · what do you want to start?\n\n")]
        width = max(len(t.label) for t in self.targets)
        for i, t in enumerate(self.targets):
            here = i == self.cursor
            box = "[x]" if t.key in self.marked else "[ ]"
            detail = t.detail + (f" · agent {agent}" if agent and t.takes_agent else "")
            lines += [
                ("class:cursor", "› " if here else "  "),
                ("class:marked" if t.key in self.marked else "", f"{box} "),
                ("class:cursor" if here else "", t.label.ljust(width)),
                ("class:detail", f"   {detail}\n"),
            ]
        lines.append(("class:hint", "\n↑/↓ move · space select · a all · enter start · esc quit"))
        return lines


def choose(targets: list[Target], agent: str | None = None) -> list[Target] | None:
    """Mostra a lista e devolve o que foi escolhido, ou `None` se a pessoa cancelou."""
    state = MenuState(list(targets))
    keys = KeyBindings()

    @keys.add("up")
    @keys.add("k")
    def _up(event):
        state.move(-1)

    @keys.add("down")
    @keys.add("j")
    def _down(event):
        state.move(1)

    @keys.add("space")
    def _toggle(event):
        state.toggle()

    @keys.add("a")
    def _all(event):
        state.toggle_all()

    @keys.add("enter")
    def _confirm(event):
        event.app.exit(result=state.result())

    @keys.add("escape", eager=True)
    @keys.add("q")
    @keys.add("c-c")
    def _cancel(event):
        event.app.exit(result=None)

    window = Window(FormattedTextControl(lambda: state.render(agent), show_cursor=False), dont_extend_height=True)
    app: Application[list[Target] | None] = Application(
        layout=Layout(window), key_bindings=keys, style=STYLE, full_screen=False, erase_when_done=True,
    )
    return app.run()
