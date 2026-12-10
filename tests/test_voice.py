"""Gnani text-to-speech client, with the network faked (no key or credits used)."""

import json
import urllib.error

from signal_desk import voice


class _Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.body


def test_synthesize_sends_the_documented_request(monkeypatch):
    sent = {}

    def fake_urlopen(req, timeout):
        sent.update(url=req.full_url, headers=dict(req.header_items()), body=json.loads(req.data))
        return _Resp(b"RIFF....WAVE")

    monkeypatch.setattr(voice, "get_setting", lambda name, default=None: "k-123 ")
    monkeypatch.setattr(voice.urllib.request, "urlopen", fake_urlopen)
    assert voice.synthesize("नमस्ते", "hi") == b"RIFF....WAVE"
    assert sent["url"] == voice.GNANI_TTS_URL
    assert sent["headers"]["X-api-key-id"] == "k-123" and "signal-desk" in sent["headers"]["User-agent"]
    assert sent["body"]["language"] == "hi-IN" and sent["body"]["model"] == "timbre-v3.0"


def test_falls_back_without_key_unsupported_language_or_api_error(monkeypatch):
    monkeypatch.setattr(voice, "get_setting", lambda name, default=None: None)
    assert voice.synthesize("hello", "en") is None and not voice.gnani_available("en")
    monkeypatch.setattr(voice, "get_setting", lambda name, default=None: "k")
    assert voice.synthesize("olá", "pt") is None and not voice.gnani_available("pt") and voice.gnani_available("ta")

    def broken(req, timeout):
        raise urllib.error.HTTPError(voice.GNANI_TTS_URL, 403, "Forbidden", {}, None)

    monkeypatch.setattr(voice.urllib.request, "urlopen", broken)
    assert voice.synthesize("hello", "en") is None
