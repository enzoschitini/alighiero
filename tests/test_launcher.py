"""Launcher (`uv run alighiero`): escolha dos alvos, menu e processos. Sem custo e sem subir os servidores reais."""

import io
import subprocess
import sys

import pytest
from rich.console import Console

from src.frontend.launcher.__main__ import main
from src.frontend.launcher.menu import MenuState
from src.frontend.launcher.processes import Launcher, stop
from src.frontend.launcher.targets import TARGETS, Target, resolve

# `python -m this` imprime um texto e termina: faz o papel de um servidor sem abrir porta.
ECHO = Target("echo", "Echo", "this", "-")
ECHO_CLI = Target("cli", "Echo CLI", "this", "-", interactive=True)


def test_every_target_is_a_module_of_the_frontend():
    assert {t.key for t in TARGETS} == {"web", "tracing", "website", "cli"}
    assert all(t.module.startswith("src.frontend.") for t in TARGETS)
    assert sum(t.interactive for t in TARGETS) == 1


def test_resolve_keeps_the_catalog_order_and_drops_repeats():
    assert [t.key for t in resolve(["cli", "web", "cli"])] == ["web", "cli"]


def test_resolve_rejects_an_unknown_name():
    with pytest.raises(ValueError, match="nope"):
        resolve(["web", "nope"])


def test_agent_goes_only_to_the_targets_that_accept_it():
    web, tracing, *_ = TARGETS
    assert web.command("py", "laura-deep") == ["py", "-m", "src.frontend.web.server", "--agent", "laura-deep"]
    assert tracing.command("py", "laura-deep") == ["py", "-m", "src.frontend.tracing"]
    assert web.command("py") == ["py", "-m", "src.frontend.web.server"]


def test_menu_marks_several_and_returns_them_in_order():
    state = MenuState(list(TARGETS))
    state.move(3)
    state.toggle()
    state.move(-3)
    state.toggle()
    assert [t.key for t in state.result()] == ["web", "cli"]


def test_menu_enter_without_marks_starts_the_item_under_the_cursor():
    state = MenuState(list(TARGETS))
    state.move(-1)                       # dá a volta: último item
    assert [t.key for t in state.result()] == ["cli"]


def test_menu_toggle_all_marks_then_clears():
    state = MenuState(list(TARGETS))
    state.toggle_all()
    assert len(state.result()) == len(TARGETS)
    state.toggle_all()
    assert state.marked == set()


def test_menu_shows_the_agent_only_where_it_applies():
    text = "".join(part for _, part in MenuState(list(TARGETS)).render("laura-deep"))
    assert text.count("agent laura-deep") == 2


def test_only_one_interactive_target_at_a_time(tmp_path):
    with pytest.raises(ValueError):
        Launcher([ECHO_CLI, ECHO_CLI], agent=None, cwd=tmp_path, log_dir=tmp_path)


def test_servers_share_the_terminal_with_a_prefix(tmp_path):
    out = io.StringIO()
    console = Console(file=out, width=200, color_system=None)
    code = Launcher([ECHO], agent=None, cwd=tmp_path, log_dir=tmp_path, console=console).run()
    text = out.getvalue()
    assert code == 0
    assert "[echo] Beautiful is better than ugly." in text
    assert "exited (code 0)" in text


def test_with_the_cli_the_servers_write_to_a_log_file(tmp_path):
    out = io.StringIO()
    console = Console(file=out, width=200, color_system=None)
    code = Launcher([ECHO, ECHO_CLI], agent=None, cwd=tmp_path, log_dir=tmp_path / "logs", console=console).run()
    assert code == 0
    assert "Beautiful is better than ugly." in (tmp_path / "logs" / "echo.log").read_text(encoding="utf-8")


def test_stop_ends_a_process_that_keeps_running():
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    stop(proc)
    assert proc.poll() is not None


def test_list_and_unknown_name_from_the_command_line(capsys):
    assert main(["--list"]) == 0
    assert "tracing" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["nope"])
