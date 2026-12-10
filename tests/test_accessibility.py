"""Accessibility checks that can run without a browser (WCAG 2.2 AA where Streamlit lets us control it)."""

import tomllib
from pathlib import Path

import pytest

from signal_desk.i18n import LANGS, SPEECH_LANG, t
from signal_desk.ui.accessibility import contrast_ratio

THEME = tomllib.loads((Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml").read_text())["theme"]
AA_NORMAL_TEXT = 4.5


@pytest.mark.parametrize(("fg", "bg"), [
    ("textColor", "backgroundColor"),
    ("textColor", "secondaryBackgroundColor"),
    ("primaryColor", "backgroundColor"),
])
def test_theme_colours_meet_wcag_aa_contrast(fg, bg):
    assert contrast_ratio(THEME[fg], THEME[bg]) >= AA_NORMAL_TEXT


def test_white_text_on_primary_buttons_meets_aa():
    assert contrast_ratio("#FFFFFF", THEME["primaryColor"]) >= AA_NORMAL_TEXT


def test_contrast_ratio_reference_values():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast_ratio("#777777", "#777777") == pytest.approx(1.0)


@pytest.mark.parametrize("lang", list(LANGS))
def test_every_language_has_a_voice_and_a_chart_description(lang):
    assert SPEECH_LANG[lang].count("-") == 1  # BCP-47 tag such as hi-IN, used for <html lang> and speech
    assert "{lo}" not in t("chart_desc", lang, lo="1", hi="2", last="3")


def test_read_aloud_buttons_are_labelled(monkeypatch):
    import signal_desk.ui.accessibility as a11y

    captured = {}
    monkeypatch.setattr(a11y.components, "html", lambda html, height: captured.setdefault("html", html))
    a11y.speak_button("Hello", "hi")
    html = captured["html"]
    assert 'aria-label="🔊 सुनें"' in html and '"hi-IN"' in html and "speechSynthesis" in html
