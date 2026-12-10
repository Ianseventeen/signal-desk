"""News evidence: Google News RSS (India edition) as the main source, yfinance news only when relevant.

Live test on 10 Dec 2026: yfinance news alone was noisy (TCS returned a Best Buy article, ITC returned
nothing), while Google News RSS returned 47-81 relevant items per company over 14 days.
"""

from __future__ import annotations

import html
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from calendar import timegm
from datetime import UTC, datetime

import feedparser

from signal_desk.evidence import Evidence
from signal_desk.universe import Stock

GOOGLE_NEWS = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
USER_AGENT = "Mozilla/5.0 (compatible; SignalDesk/0.1; research demo)"
_TAG = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", text or ""))).strip()


def _iso(struct_time: time.struct_time | None) -> str | None:
    if not struct_time:
        return None
    return datetime.fromtimestamp(timegm(struct_time), tz=UTC).isoformat().replace("+00:00", "Z")


def parse_google_news(xml: str) -> list[dict]:
    """Parse a Google News RSS document into headline dicts (title, summary, date, url, source)."""
    feed = feedparser.parse(xml)
    items = []
    for e in feed.entries:
        source = (e.get("source") or {}).get("title") or ""
        title = _strip_html(e.get("title", ""))
        if source and title.endswith(f" - {source}"):
            title = title[: -len(f" - {source}")]
        elif not source and " - " in title:
            title, source = title.rsplit(" - ", 1)
        summary = _strip_html(e.get("summary", ""))
        if summary.lower().startswith(title.lower()[:40]):
            summary = ""  # Google News descriptions usually just repeat the headline
        items.append(
            {
                "title": title.strip(),
                "summary": summary,
                "published_at": _iso(e.get("published_parsed")),
                "url": e.get("link"),
                "source": source.strip() or "Google News",
            }
        )
    return items


def normalize_yfinance_item(raw: dict) -> dict:
    """Flatten one yfinance news item into the same dict shape as Google News items."""
    c = raw.get("content", raw)
    url = c.get("canonicalUrl")
    url = url.get("url") if isinstance(url, dict) else c.get("link")
    provider = c.get("provider")
    source = provider.get("displayName") if isinstance(provider, dict) else c.get("publisher")
    return {
        "title": (c.get("title") or "").strip(),
        "summary": (c.get("summary") or "").strip(),
        "published_at": c.get("pubDate"),
        "url": url,
        "source": source or "Yahoo Finance",
    }


def is_relevant(title: str, stock: Stock) -> bool:
    """True when a headline names the company as a whole word (avoids 'ITC' matching 'Switch')."""
    low = title.lower()
    return any(re.search(rf"\b{re.escape(k)}\b", low) for k in stock.keywords)


def _key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def dedupe(items: list[dict]) -> list[dict]:
    """Drop repeated headlines, ignoring case and punctuation."""
    seen, out = set(), []
    for it in items:
        k = _key(it["title"])
        if k and k not in seen:
            seen.add(k)
            out.append(it)
    return out


def build_news_evidence(items: list[dict], limit: int = 15) -> list[Evidence]:
    """Turn news dicts into Evidence items N1..Nn, newest first, capped at `limit`."""
    ordered = sorted(items, key=lambda it: it.get("published_at") or "", reverse=True)[:limit]
    evidence = []
    for n, it in enumerate(ordered, start=1):
        text = it["title"] if not it.get("summary") else f"{it['title']}. {it['summary']}"
        evidence.append(
            Evidence(
                id=f"N{n}",
                kind="news",
                source_name=it.get("source") or "news",
                text=text,
                url=it.get("url"),
                published_at=it.get("published_at"),
                title=it["title"],
            )
        )
    return evidence


def fetch_google_news(query: str, days: int = 14, timeout: int = 15, retries: int = 3) -> list[dict]:
    """Google News rate-limits bursts (HTTP 429 seen in testing), so back off and retry."""
    url = GOOGLE_NEWS.format(q=urllib.parse.quote(f"{query} when:{days}d"))
    if not url.startswith("https://news.google.com/"):  # fixed host and scheme; never a user-supplied URL
        raise ValueError("unexpected news URL")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310 - https only, checked above
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https host
                return parse_google_news(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable: the last attempt either returns or raises")  # pragma: no cover


def fetch_yfinance_news(ticker: str) -> list[dict]:
    """Fetch and normalise Yahoo Finance news for a ticker."""
    import yfinance as yf

    return [normalize_yfinance_item(r) for r in (yf.Ticker(ticker).news or [])]


def news_evidence_for(stock: Stock, limit: int = 15) -> tuple[list[Evidence], list[str]]:
    """Live fetch from both sources; never raises to the UI."""
    warnings: list[str] = []
    items: list[dict] = []
    try:
        items += fetch_google_news(stock.news_query)
    except Exception as exc:
        warnings.append(f"Google News unavailable: {exc}")
    try:
        items += fetch_yfinance_news(stock.ticker)
    except Exception as exc:
        warnings.append(f"yfinance news unavailable: {exc}")
    relevant = dedupe([it for it in items if it["title"] and is_relevant(it["title"], stock)])
    if not relevant:
        warnings.append(f"No relevant news found for {stock.name} in the last 14 days.")
    return build_news_evidence(relevant, limit=limit), warnings
