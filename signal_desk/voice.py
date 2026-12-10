"""Natural Indian-language voice for the plain-language summary, via Gnani's Timbre text-to-speech (sponsor credits).

Falls back to the browser's own speech engine (no key needed) when there is no key, the language is unsupported
(Portuguese) or the API fails, so the read-aloud button always works.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from signal_desk.config import get_setting

logger = logging.getLogger(__name__)

GNANI_TTS_URL = "https://api.vachana.ai/api/v1/tts/inference"
MODEL = "timbre-v3.0"
VOICE = "Shivani"  # every Timbre v3.0 voice speaks all supported Indian languages
GNANI_LANG = {"en": "en-IN", "hi": "hi-IN", "ta": "ta-IN"}  # Portuguese is not supported → browser voice
MAX_CHARS = 2048  # API limit per request
SAMPLE_RATE = 22050
TIMEOUT_S = 20
USER_AGENT = "signal-desk/0.1 (+https://github.com/Ianseventeen/signal-desk)"  # the default urllib agent is refused


def gnani_available(lang: str) -> bool:
    """True when a Gnani key is configured and the language has a Gnani voice."""
    return lang in GNANI_LANG and bool(get_setting("GNANI_API_KEY"))


def synthesize(text: str, lang: str) -> bytes | None:
    """WAV audio of `text` in an Indian voice, or None when Gnani cannot be used (caller falls back)."""
    key = get_setting("GNANI_API_KEY")
    if not key or lang not in GNANI_LANG or not text.strip():
        return None
    body = json.dumps({
        "text": text[:MAX_CHARS], "voice": VOICE, "model": MODEL, "language": GNANI_LANG[lang],
        "audio_config": {"sample_rate": SAMPLE_RATE, "container": "wav"},
    }).encode("utf-8")
    req = urllib.request.Request(  # noqa: S310 - fixed https endpoint, never user-supplied
        GNANI_TTS_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "X-API-Key-ID": key.strip(), "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:  # noqa: S310 - fixed https endpoint
            audio = resp.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.warning("Gnani TTS unavailable (%s); using the browser voice", type(exc).__name__)
        return None
    return audio or None
