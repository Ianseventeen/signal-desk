"""Settings come from a local .env file or from Streamlit secrets in the cloud. Never hard-code secrets."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-3.7-flash"
# Fallback chain (each model has its own free-tier quota). Override with GEMINI_MODELS="a,b,c".
DEFAULT_MODELS = (
    "gemini-3.7-flash,gemini-3.5-flash,gemini-3.8-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-4-hydrogen"
)


def get_setting(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return default


def gemini_api_key() -> str | None:
    return get_setting("GEMINI_API_KEY")


def gemini_models() -> list[str]:
    preferred = get_setting("GEMINI_MODEL")
    chain = [m.strip() for m in (get_setting("GEMINI_MODELS", DEFAULT_MODELS) or DEFAULT_MODELS).split(",") if m.strip()]
    if preferred and preferred in chain:
        chain.remove(preferred)
    return ([preferred] if preferred else []) + chain


def gemini_model() -> str:
    return gemini_models()[0]
