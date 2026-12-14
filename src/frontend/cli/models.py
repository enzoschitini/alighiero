"""Opções dos seletores /temperature e /thinking e interpretação do que foi digitado."""

from __future__ import annotations

# Opções dos seletores /temperature e /thinking: (rótulo, valor). None = padrão do modelo.
TEMPERATURES: list[tuple[str, float | None]] = [
    ("Model default", None),
    ("0.0  · precise, deterministic", 0.0),
    ("0.3  · balanced", 0.3),
    ("0.7  · creative", 0.7),
    ("1.0  · very creative", 1.0),
]

THINKING_LEVELS: list[tuple[str, str | None]] = [
    ("Model default", None),
    ("Off", "off"),
    ("Low", "low"),
    ("Medium", "medium"),
    ("High", "high"),
]

_THINKING_ALIASES = {
    "default": None, "auto": None, "padrao": None, "padrão": None, "predefinito": None,
    "off": "off", "no": "off", "disattivato": "off", "spento": "off",
    "low": "low", "basso": "low",
    "medium": "medium", "medio": "medium",
    "high": "high", "alto": "high",
}


def parse_temperature(text: str) -> tuple[bool, float | None]:
    """"0.7" -> (True, 0.7); "default" -> (True, None); inválido -> (False, None)."""
    text = text.strip().lower().replace(",", ".")
    if text in {"default", "auto", "padrao", "padrão", "predefinito"}:
        return True, None
    try:
        value = float(text)
    except ValueError:
        return False, None
    return (0.0 <= value <= 2.0), value


def parse_thinking(text: str) -> tuple[bool, str | None]:
    """"high"/"alto" -> (True, "high"); "default" -> (True, None); inválido -> (False, None)."""
    key = text.strip().lower()
    return (key in _THINKING_ALIASES), _THINKING_ALIASES.get(key)
