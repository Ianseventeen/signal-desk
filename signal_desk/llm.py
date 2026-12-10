"""Thin Gemini wrapper: structured JSON output validated against a Pydantic schema, with retries.

Free-tier quotas are small and per model (20 requests/day was hit during development), so calls fall back
through a chain of models: when one returns 429 RESOURCE_EXHAUSTED it is skipped for the rest of the process.
"""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING, TypeVar

from pydantic import BaseModel

from signal_desk.config import gemini_api_key, gemini_models

if TYPE_CHECKING:  # imported lazily at runtime: the SDK is heavy and only needed for live calls
    from google import genai

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """Raised when no Gemini model could produce a valid structured answer."""


_client = None
REQUEST_TIMEOUT_MS = 20_000  # one slow model must not stall a live demo
RETRY_BACKOFF_S = 1.0
HTTP_TOO_MANY_REQUESTS = 429
SKIP_MODEL_STATUSES = {404, 500, 502, 503, 504}  # missing or overloaded model: try the next one
_exhausted: set[str] = set()
_lock = threading.Lock()
last_model_used: str | None = None


def _get_client() -> genai.Client:
    global _client
    with _lock:  # Streamlit and the debate run calls from several threads; build the client once
        return _client if _client is not None else _build_client()


def _build_client() -> genai.Client:
    global _client
    if _client is None:
        key = gemini_api_key()
        if not key:
            raise LLMError("GEMINI_API_KEY is not set (add it to .env locally or to Streamlit secrets).")
        from google import genai
        from google.genai import types

        _client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
    return _client


def _status(exc: Exception) -> int | None:
    """HTTP status of a google-genai APIError (``exc.code``), when available."""
    code = getattr(exc, "code", None)
    return code if isinstance(code, int) else None


def _is_quota_error(exc: Exception) -> bool:
    if _status(exc) is not None:
        return _status(exc) == HTTP_TOO_MANY_REQUESTS
    text = str(exc)
    return "RESOURCE_EXHAUSTED" in text or text.startswith("429")


def _is_unavailable(exc: Exception) -> bool:
    """Overloaded, missing or slow models: move to the next model at once instead of waiting (judges are live)."""
    if _status(exc) is not None:
        return _status(exc) in SKIP_MODEL_STATUSES
    text = str(exc).upper()
    return any(s in text for s in ("503 UNAVAILABLE", "UNAVAILABLE", "NOT_FOUND", "DEADLINE", "TIMEOUT", "TIMED OUT"))


def generate_json(prompt: str, schema: type[T], system: str, temperature: float = 0.2, retries: int = 2) -> T:
    """Call Gemini for JSON matching `schema`, retrying and falling back across models on quota errors."""
    global last_model_used
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_schema=schema,
        temperature=temperature,
    )
    errors: list[str] = []
    for model in gemini_models():
        with _lock:
            if model in _exhausted:
                continue
        for attempt in range(retries):
            try:
                resp = _get_client().models.generate_content(model=model, contents=prompt, config=config)
                parsed = resp.parsed if isinstance(resp.parsed, schema) else schema.model_validate_json(resp.text or "")
                with _lock:
                    last_model_used = model
                return parsed
            except LLMError:
                raise
            except Exception as exc:
                if _is_quota_error(exc):
                    with _lock:
                        _exhausted.add(model)
                    errors.append(f"{model}: quota exhausted")
                    break  # next model
                errors.append(f"{model}: {str(exc)[:120]}")
                if _is_unavailable(exc):
                    break  # next model, no waiting
                time.sleep(RETRY_BACKOFF_S * (attempt + 1))
    raise LLMError("All Gemini models failed — " + "; ".join(errors[-4:]))
