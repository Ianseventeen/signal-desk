"""Network and AI boundaries exercised offline with fakes: Google News, yfinance, Gemini client, live updates."""

import sys
import urllib.error
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from signal_desk import live_update, llm
from signal_desk.data import news, prices
from signal_desk.debate import Argument
from signal_desk.live_update import FeedItem, UpdateOut, apply_feed
from signal_desk.reader import ReaderFact, ReaderOutput
from signal_desk.research import ResearchResult
from signal_desk.universe import BY_TICKER

ITC = BY_TICKER["ITC.NS"]
HDFC = BY_TICKER["HDFCBANK.NS"]
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>ITC shares rise after results - Mint</title><link>https://news.google.com/a</link>
<pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>ITC wins award - Some Site</title><link>https://news.google.com/b</link></item>
</channel></rss>"""


class _Resp:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.body


def _http_429():
    return urllib.error.HTTPError("https://news.google.com", 429, "Too Many Requests", {}, None)


def test_google_news_retries_on_429_then_parses(monkeypatch):
    calls = iter([_http_429(), _Resp(RSS)])

    def fake_urlopen(req, timeout):
        nxt = next(calls)
        if isinstance(nxt, Exception):
            raise nxt
        assert req.full_url.startswith("https://news.google.com/")
        return nxt

    monkeypatch.setattr(news.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(news.time, "sleep", lambda _s: None)
    items = news.fetch_google_news("ITC")
    assert [i["title"] for i in items] == ["ITC shares rise after results", "ITC wins award"]
    assert items[1]["source"] == "Some Site" and items[1]["published_at"] is None


def test_google_news_gives_up_after_last_attempt(monkeypatch):
    def always_429(req, timeout):
        raise _http_429()

    monkeypatch.setattr(news.urllib.request, "urlopen", always_429)
    monkeypatch.setattr(news.time, "sleep", lambda _s: None)
    with pytest.raises(urllib.error.HTTPError):
        news.fetch_google_news("ITC", retries=2)


def _fake_yf(history=None, info=None, news_items=None, fail_info=False):
    class Ticker:
        def __init__(self, _t):
            self.news = news_items or []

        def history(self, period, auto_adjust):
            return history

        @property
        def info(self):
            if fail_info:
                raise RuntimeError("rate limited")
            return info or {}

    return SimpleNamespace(Ticker=Ticker)


def test_news_evidence_combines_sources_and_reports_failures(monkeypatch):
    monkeypatch.setattr(news, "fetch_google_news", lambda q: (_ for _ in ()).throw(RuntimeError("offline")))
    yf_item = {"content": {"title": "ITC Hotels profit rises", "pubDate": "2026-12-09T00:00:00Z",
                           "canonicalUrl": {"url": "https://x"}, "provider": {"displayName": "Reuters"}}}
    monkeypatch.setitem(sys.modules, "yfinance", _fake_yf(news_items=[yf_item]))
    ev, warnings = news.news_evidence_for(ITC)
    assert [e.title for e in ev] == ["ITC Hotels profit rises"] and "Google News unavailable" in warnings[0]


def test_news_evidence_warns_when_nothing_is_relevant(monkeypatch):
    monkeypatch.setattr(news, "fetch_google_news", lambda q: [])
    monkeypatch.setattr(news, "fetch_yfinance_news", lambda t: (_ for _ in ()).throw(RuntimeError("down")))
    ev, warnings = news.news_evidence_for(ITC)
    assert not ev and any("No relevant news" in w for w in warnings) and any("yfinance" in w for w in warnings)


def _history(n=300):
    idx = pd.bdate_range("2025-01-01", periods=n, tz="Asia/Kolkata")
    return pd.DataFrame({"Close": 100 * np.exp(np.cumsum(np.full(n, 0.001)))}, index=idx)


def test_price_evidence_live_path_with_fake_yfinance(monkeypatch):
    monkeypatch.setitem(sys.modules, "yfinance", _fake_yf(history=_history(), info={"sector": "Energy", "trailingPE": 21.5}))
    ev, m, warnings = prices.price_evidence_for(ITC)
    assert not warnings and m["history"].index.tz is None
    assert any("P/E ratio of 21.50" in e.text for e in ev) and any("Energy sector" in e.text for e in ev)


def test_price_evidence_handles_failures_and_empty_history(monkeypatch):
    monkeypatch.setitem(sys.modules, "yfinance", _fake_yf(history=pd.DataFrame({"Close": []}), fail_info=True))
    assert prices.price_evidence_for(ITC)[2][0].startswith("No price history")
    assert prices.fetch_fundamentals("ITC.NS") == {}
    monkeypatch.setattr(prices, "fetch_close", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("offline")))
    assert "unavailable" in prices.price_evidence_for(ITC)[2][0]


def test_gemini_client_requires_a_key_and_is_built_once(monkeypatch):
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm, "gemini_api_key", lambda: None)
    with pytest.raises(llm.LLMError, match="GEMINI_API_KEY"):
        llm._get_client()
    built = []
    import google.genai as genai

    monkeypatch.setattr(genai, "Client", lambda **kw: built.append(kw) or SimpleNamespace(models=None))
    monkeypatch.setattr(llm, "gemini_api_key", lambda: "test-key")
    first, second = llm._get_client(), llm._get_client()
    assert first is second and len(built) == 1 and built[0]["api_key"] == "test-key"
    monkeypatch.setattr(llm, "_client", None)


def _bank_base():
    return ResearchResult(stock=HDFC, metrics={}, evidence=[], facts=[], claims=[], rejected_claims=[],
                          forecast={"anchor": 0.5, "final": 0.5, "judge_adjustments_pp": [0.0, 0.0]})


RBI = FeedItem(title="RBI raises repo rate by 50 basis points", text="To curb inflation.",
               source="Reserve Bank of India", kind="official")


def test_live_update_full_ai_path(monkeypatch):
    monkeypatch.setattr(live_update, "read_news", lambda s, n: ReaderOutput(facts=[ReaderFact(
        evidence_id="U1", statement="RBI raised the repo rate by 50 basis points.",
        quote="raises repo rate by 50 basis points")]))
    monkeypatch.setattr(live_update, "generate_json", lambda *a, **k: UpdateOut(
        claims=[Argument(text="The RBI raised the repo rate by 50 basis points.", fact_ids=["F1"])],
        adjustment_change_pp=-2, explanation="Higher rates weigh on banks."))
    up = apply_feed(_bank_base(), [RBI])
    assert up.llm_calls == 2 and [c.text for c in up.claims] == ["The RBI raised the repo rate by 50 basis points."]
    assert up.after["final"] == pytest.approx(0.5 - 0.01 - 0.04)  # AI −2 halved + macro rule −4
    assert up.explanation.startswith("Rule:")


def test_live_update_when_reader_flags_the_item_or_updater_fails(monkeypatch):
    monkeypatch.setattr(live_update, "read_news", lambda s, n: ReaderOutput(suspicious_ids=["U1"]))
    up = apply_feed(_bank_base(), [RBI])
    assert up.reports[0]["status"] == "blocked" and up.after["final"] == 0.5  # macro rule cancelled too

    monkeypatch.setattr(live_update, "read_news", lambda s, n: ReaderOutput())
    def updater_down(*_a, **_k):
        raise llm.LLMError("quota")
    monkeypatch.setattr(live_update, "generate_json", updater_down)
    up = apply_feed(_bank_base(), [RBI])
    assert up.new_facts and any("Updater unavailable" in w for w in up.warnings)
    assert up.after["final"] == pytest.approx(0.46)  # deterministic rule still applies


def test_live_update_item_without_any_verifiable_fact(monkeypatch):
    monkeypatch.setattr(live_update, "read_news", lambda s, n: ReaderOutput())
    item = FeedItem(title="", text="ITC said nothing new today.", source="Mint")
    up = apply_feed(_bank_base(), [item])
    assert "no verifiable fact" in up.explanation and up.llm_calls == 1


def test_api_errors_are_classified_by_http_status_not_by_message_text():
    class APIError(Exception):
        def __init__(self, code, msg):
            super().__init__(msg)
            self.code = code

    assert llm._is_quota_error(APIError(429, "quota"))
    assert not llm._is_quota_error(APIError(503, "mentions 429 in passing"))
    assert llm._is_unavailable(APIError(503, "busy")) and llm._is_unavailable(APIError(404, "no model"))
    assert not llm._is_unavailable(APIError(400, "bad request with 404 in the text"))
    assert llm._is_quota_error(RuntimeError("429 RESOURCE_EXHAUSTED"))  # fallback when there is no status code
