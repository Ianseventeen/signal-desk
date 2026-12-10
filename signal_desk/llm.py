"""Thin Gemini wrapper: structured JSON output validated against a Pydantic schema, with retries."""

from __future__ import annotations

import time
from typing import TypeVar

from pydantic import BaseModel

from signal_desk.config import gemini_api_key, gemini_model

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


_client = None


def _get_client():
    global _client
    if _client is None:
        key = gemini_api_key()
        if not key:
            raise LLMError("GEMINI_API_KEY is not set (add it to .env locally or to Streamlit secrets).")
        from google import genai

        _client = genai.Client(api_key=key)
    return _client


def generate_json(prompt: str, schema: type[T], system: str, temperature: float = 0.2, retries: int = 3) -> T:
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_schema=schema,
        temperature=temperature,
    )
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = _get_client().models.generate_content(model=gemini_model(), contents=prompt, config=config)
            if isinstance(resp.parsed, schema):
                return resp.parsed
            return schema.model_validate_json(resp.text or "")
        except LLMError:
            raise
        except Exception as exc:  # transient API or parsing error
            last_exc = exc
            time.sleep(1.5 * (attempt + 1))
    raise LLMError(f"Gemini call failed after {retries} attempts: {last_exc}")
