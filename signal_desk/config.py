"""Settings come from a local .env file or from Streamlit secrets in the cloud. Never hard-code secrets."""

from __future__ import annotations

import logging
import os

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-3.7-flash"
# Fallback chain (each model has its own free-tier quota). Override with GEMINI_MODELS="a,b,c".
DEFAULT_MODELS = (
    "gemini-3.7-flash,gemini-3.5-flash,gemini-3.8-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-4-hydrogen"
)


def get_setting(name: str, default: str | None = None) -> str | None:
    """Read a setting from the environment (.env) or Streamlit secrets, else return the default."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception as exc:  # no secrets.toml locally, or not running under Streamlit
        logger.debug("Streamlit secrets unavailable for %s: %s", name, type(exc).__name__)
    return default


def gemini_api_key() -> str | None:
    """Return the Gemini API key, or None when it is not configured."""
    return get_setting("GEMINI_API_KEY")


def gemini_models() -> list[str]:
    """Return the model fallback chain, with the preferred model (if any) first."""
    preferred = get_setting("GEMINI_MODEL")
    chain = [m.strip() for m in (get_setting("GEMINI_MODELS", DEFAULT_MODELS) or DEFAULT_MODELS).split(",") if m.strip()]
    if preferred and preferred in chain:
        chain.remove(preferred)
    return ([preferred] if preferred else []) + chain


def gemini_model() -> str:
    """Return the first model of the fallback chain."""
    return gemini_models()[0]
