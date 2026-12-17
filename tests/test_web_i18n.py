"""Traduções do web chat: toda chave usada no código tem tradução, sem sobras e com os mesmos marcadores."""

import pytest

from src.frontend.web import i18n

KEYS = i18n.all_keys()


def test_extrai_chaves_do_codigo_e_do_html():
    assert "Settings" in KEYS  # tr() em js/views/settings/view.js
    assert "Search chats" in KEYS  # placeholder do index.html
    assert all(key == key.strip() and key for key in KEYS)


def test_extrai_textos_que_o_servidor_manda():
    data = i18n.data_keys()
    assert any(where.startswith("applications:") for places in data.values() for where in places)
    assert any(where.startswith("knowledge:") for places in data.values() for where in places)
    assert any(where.startswith("agents:") for places in data.values() for where in places)


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_toda_chave_tem_traducao(language):
    texts = i18n.load(language)
    missing = sorted(key for key in KEYS if key not in texts)
    assert not missing, f"{len(missing)} keys without {language} translation; run `python -m src.frontend.web.i18n --missing {language}`: {missing[:10]}"


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_nenhuma_traducao_sobrando(language):
    unused = sorted(key for key in i18n.load(language) if key not in KEYS)
    assert not unused, f"{language} has translations no code uses (text changed in English?): {unused[:10]}"


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_traducao_mantem_marcadores(language):
    wrong = {key: value for key, value in i18n.load(language).items()
             if not value.strip() or i18n.placeholders(key) != i18n.placeholders(value)}
    assert not wrong, f"{language}: empty translation or different {{placeholders}}: {wrong}"


def test_primeiro_argumento_de_tr_e_sempre_literal():
    """`tr(variavel)` escapa da extração e o texto ficaria sem tradução sem ninguém ver."""
    import re

    dynamic = re.compile(r"\btr\(\s*(?![\"\s)])")
    offenders = [f"{path.relative_to(i18n.CHAT).as_posix()}:{number}"
                 for path in i18n.js_files() if path.name != "i18n.js"
                 for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
                 if dynamic.search(line)]
    assert not offenders, f"tr() with a non-literal first argument: {offenders}"
