"""Settings come from a local .env file or from Streamlit secrets in the cloud. Never hard-code secrets."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-4-hydrogen"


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


def gemini_model() -> str:
    return get_setting("GEMINI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL
