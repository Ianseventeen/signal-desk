"""Language state, page language for screen readers, and read-aloud voice (browser speech engine)."""

from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

from signal_desk.i18n import SPEECH_LANG, t


def L() -> str:
    """Current interface language (en / hi / pt)."""
    return st.session_state.get("lang", "en")

def set_page_lang(lang: str) -> None:
    """Sets <html lang> so screen readers pronounce the page in the chosen language."""
    components.html(f"<script>try{{window.parent.document.documentElement.lang={json.dumps(lang)};}}catch(e){{}}</script>",
                    height=0)

def speak_button(text: str, lang: str) -> None:
    """Read-aloud with the browser's own speech engine (free, no API key). Voice: en-IN / hi-IN / pt-BR."""
    payload = json.dumps(text).replace("</", "<\\/")
    style = ("font:600 15px sans-serif;padding:8px 14px;margin-right:8px;border-radius:8px;cursor:pointer;"
             "border:1px solid #0F766E;")
    components.html(f"""
<button id="say" aria-label="{t('listen', lang)}" style="{style}background:#0F766E;color:#fff">{t('listen', lang)}</button>
<button id="hush" aria-label="{t('stop', lang)}" style="{style}background:#fff;color:#0F766E">{t('stop', lang)}</button>
<script>
const text = {payload}; const lang = {json.dumps(SPEECH_LANG[lang])};
function pick() {{ const vs = speechSynthesis.getVoices();
  return vs.find(v => v.lang === lang) || vs.find(v => v.lang.startsWith(lang.slice(0, 2))); }}
document.getElementById("say").onclick = () => {{ speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); u.lang = lang; const v = pick(); if (v) u.voice = v; u.rate = 0.95;
  speechSynthesis.speak(u); }};
document.getElementById("hush").onclick = () => speechSynthesis.cancel();
</script>""", height=52)


def _luminance(hex_colour: str) -> float:
    """WCAG relative luminance of a #RRGGBB colour."""
    rgb = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]  # noqa: PLR2004 - WCAG constants
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG 2.2 contrast ratio between two colours (4.5 is the AA minimum for normal text)."""
    light, dark = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)
