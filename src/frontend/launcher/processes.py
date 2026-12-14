"""Sobe os alvos escolhidos no mesmo terminal e encerra todos juntos.

- Sem a CLI: os servidores rodam em segundo plano e a saída de cada um aparece aqui, com prefixo (`[web]`).
  Ctrl+C encerra todos.
- Com a CLI: ela fica em primeiro plano (precisa do teclado) e a saída dos servidores vai para
  `local_database/launcher/<nome>.log`, para não se misturar com o chat. Sair da CLI encerra os servidores.

Os servidores nascem num grupo de processos próprio: o Ctrl+C da CLI (cancelar uma resposta) não chega neles.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import IO

from rich.console import Console
from rich.text import Text

from src.frontend.launcher.targets import Target

COLORS = ("cyan", "magenta", "yellow", "green", "blue")
STOP_TIMEOUT_S = 5


def detached() -> dict:
    """Argumentos do `Popen` para o processo não receber o Ctrl+C do terminal."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def stop(proc: subprocess.Popen) -> None:
    """Pede para encerrar e, se não encerrar em alguns segundos, mata."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        proc.terminate()                    # sem grupo de console compartilhado, não há Ctrl+C para mandar
    else:
        proc.send_signal(signal.SIGINT)     # os servidores tratam KeyboardInterrupt e fecham a porta
    try:
        proc.wait(STOP_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


class Launcher:
    """Roda `targets` (no máximo um interativo) e devolve o código de saída."""

    def __init__(self, targets: list[Target], *, agent: str | None, cwd: Path, log_dir: Path,
                 console: Console | None = None, python: str = sys.executable):
        interactive = [t for t in targets if t.interactive]
        if len(interactive) > 1:
            raise ValueError("only one interactive interface at a time")
        self.foreground = interactive[0] if interactive else None
        self.background = [t for t in targets if not t.interactive]
        self.agent, self.cwd, self.log_dir, self.python = agent, cwd, log_dir, python
        self.console = console or Console()
        self.procs: dict[str, subprocess.Popen] = {}
        self._print_lock = threading.Lock()

    def run(self) -> int:
        try:
            return self._with_cli() if self.foreground else self._servers_only()
        finally:
            for proc in self.procs.values():
                stop(proc)

    # --- só servidores: saída de todos aqui, com prefixo

    def _servers_only(self) -> int:
        env = self._env(FORCE_COLOR="1")
        pumps = []
        for i, target in enumerate(self.background):
            proc = self._spawn(target, env, stdout=subprocess.PIPE)
            pump = threading.Thread(target=self._pump, args=(target, proc, COLORS[i % len(COLORS)]), daemon=True)
            pump.start()
            pumps.append(pump)
        self.console.print(f"[dim]Started: {', '.join(t.label for t in self.background)} · Ctrl+C to stop everything[/]\n")
        try:
            while any(p.poll() is None for p in self.procs.values()):
                time.sleep(0.2)
        except KeyboardInterrupt:
            self.console.print("\n[dim]Stopping...[/]")
            return 0
        for pump in pumps:
            pump.join(timeout=1)
        return max((p.returncode or 0 for p in self.procs.values()), default=0)

    def _pump(self, target: Target, proc: subprocess.Popen, color: str) -> None:
        prefix = Text(f"[{target.key}] ".ljust(max(len(t.key) for t in self.background) + 3), style=color)
        assert proc.stdout is not None
        for line in proc.stdout:
            self._say(prefix + Text.from_ansi(line.rstrip("\n")))
        code = proc.wait()
        self._say(prefix + Text(f"exited (code {code})", style="dim" if code == 0 else "red"))

    def _say(self, text: Text) -> None:
        with self._print_lock:
            self.console.print(text, soft_wrap=True, highlight=False)

    # --- com a CLI: CLI em primeiro plano, servidores em arquivo de log

    def _with_cli(self) -> int:
        logs: list[IO[str]] = []
        try:
            if self.background:
                self.log_dir.mkdir(parents=True, exist_ok=True)
            env = self._env()
            for target in self.background:
                path = self.log_dir / f"{target.key}.log"
                log = path.open("w", encoding="utf-8")
                logs.append(log)
                self._spawn(target, env, stdout=log)
                self.console.print(f"[dim]{target.label} started ({target.detail}) · log: {path}[/]")
            return self._run_cli()
        finally:
            for name, proc in self.procs.items():
                if proc.poll() not in (None, 0):
                    self.console.print(f"[red]{name} exited with code {proc.returncode}: "
                                       f"see {self.log_dir / f'{name}.log'}[/]")
            for proc in self.procs.values():
                stop(proc)
            for log in logs:
                log.close()

    def _run_cli(self) -> int:
        """A CLI herda o terminal; o launcher ignora o Ctrl+C enquanto ela roda (é dela)."""
        assert self.foreground is not None
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            return subprocess.call(self.foreground.command(self.python, self.agent), cwd=self.cwd)
        finally:
            signal.signal(signal.SIGINT, previous)

    # --- comum

    def _spawn(self, target: Target, env: dict[str, str], *, stdout) -> subprocess.Popen:
        proc = subprocess.Popen(
            target.command(self.python, self.agent), cwd=self.cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **detached(),
        )
        self.procs[target.key] = proc
        return proc

    @staticmethod
    def _env(**extra: str) -> dict[str, str]:
        """Saída sem buffer e em UTF-8, para as linhas chegarem na hora e sem caracteres trocados."""
        return {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", **extra}
