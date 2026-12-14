"""Launcher: um só comando (`uv run alighiero`) que mostra o que dá para iniciar e sobe o que for marcado.

- targets.py   o que pode ser iniciado (web, tracing, CLI) e a linha de comando de cada um
- menu.py      a lista de marcar no terminal (prompt_toolkit)
- processes.py sobe os processos, junta a saída e encerra tudo junto
- __main__.py  ponto de entrada

Cada interface roda no seu próprio processo, pelo nome do módulo: o launcher não importa nenhuma delas.
"""
