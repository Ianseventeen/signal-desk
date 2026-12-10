"""Price metrics are computed by code, never by the LLM, so no number shown to the user can be invented."""

from __future__ import annotations

import math

import pandas as pd

from signal_desk.evidence import Evidence
from signal_desk.universe import INDEX_NAME, INDEX_TICKER, Stock

TRADING_DAYS = {"1w": 5, "4w": 20, "12w": 60}
YEAR = 252
VOL_WINDOW = 60


def _ret(series: pd.Series, n: int) -> float | None:
    if len(series) <= n:
        return None
    base = float(series.iloc[-1 - n])
    if base == 0:
        return None
    return (float(series.iloc[-1]) / base - 1) * 100


def compute_metrics(stock_close: pd.Series, index_close: pd.Series) -> dict:
    """Compute returns, excess return vs the index, 52-week range and volatility from closing prices."""
    s = stock_close.dropna()
    i = index_close.dropna()
    last = float(s.iloc[-1])
    m: dict = {"last_close": last}
    for key, n in TRADING_DAYS.items():
        m[f"ret_{key}"] = _ret(s, n)
    m["index_ret_4w"] = _ret(i, TRADING_DAYS["4w"])
    m["excess_4w"] = (
        m["ret_4w"] - m["index_ret_4w"] if m["ret_4w"] is not None and m["index_ret_4w"] is not None else None
    )
    window = s.iloc[-YEAR:]
    m["high_52w"] = float(window.max())
    m["low_52w"] = float(window.min())
    m["pct_from_high"] = (last / m["high_52w"] - 1) * 100 if m["high_52w"] else None
    daily = s.iloc[-(VOL_WINDOW + 1):].pct_change().dropna()
    if len(daily) >= 2:
        vol = float(daily.std(ddof=1)) * math.sqrt(YEAR) * 100
        m["vol_annual"] = 0.0 if math.isnan(vol) else vol
    else:
        m["vol_annual"] = None
    return m


def build_price_evidence(stock: Stock, m: dict, as_of: str, fundamentals: dict | None = None) -> list[Evidence]:
    """Turn computed metrics into citable price Evidence P1..Pn (numbers written by code, never by the AI)."""
    name, t = stock.name, stock.ticker
    texts: list[str] = [f"{name} ({t}) closed at INR {m['last_close']:.2f} on {as_of}."]
    if m.get("ret_1w") is not None:
        texts.append(f"{name} returned {m['ret_1w']:.2f}% over the last 1 week (5 trading days).")
    if m.get("ret_4w") is not None and m.get("index_ret_4w") is not None:
        texts.append(
            f"Over the last 4 weeks (20 trading days) {name} returned {m['ret_4w']:.2f}% versus "
            f"{m['index_ret_4w']:.2f}% for the {INDEX_NAME}, a difference of {m['excess_4w']:.2f} percentage points."
        )
    if m.get("ret_12w") is not None:
        texts.append(f"{name} returned {m['ret_12w']:.2f}% over the last 12 weeks (60 trading days).")
    texts.append(
        f"Over the last 52 weeks {name} traded between INR {m['low_52w']:.2f} and INR {m['high_52w']:.2f}; "
        f"the latest close is {m['pct_from_high']:.2f}% from the 52-week high."
    )
    if m.get("vol_annual") is not None:
        texts.append(
            f"The annualised volatility of {name} over the last {VOL_WINDOW} trading days is {m['vol_annual']:.2f}%."
        )
    if fundamentals:
        if fundamentals.get("trailingPE"):
            texts.append(f"{name} trades at a trailing P/E ratio of {float(fundamentals['trailingPE']):.2f}.")
        if fundamentals.get("sector"):
            texts.append(f"{name} is classified in the {fundamentals['sector']} sector.")
    url = f"https://finance.yahoo.com/quote/{t}/history"
    return [
        Evidence(id=f"P{n}", kind="price", source_name="yfinance", text=txt, url=url, published_at=as_of)
        for n, txt in enumerate(texts, start=1)
    ]


def fetch_close(ticker: str, period: str = "2y") -> pd.Series:
    """Download auto-adjusted daily closing prices (timezone-naive index)."""
    import yfinance as yf

    hist = yf.Ticker(ticker).history(period=period, auto_adjust=True)
    close = hist["Close"].dropna()
    if getattr(close.index, "tz", None) is not None:  # empty results come back with a RangeIndex
        close.index = close.index.tz_localize(None)
    return close


def fetch_fundamentals(ticker: str) -> dict:
    """Fetch sector and trailing P/E; returns an empty dict when unavailable."""
    import yfinance as yf

    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        return {}
    return {k: info.get(k) for k in ("sector", "trailingPE")}


def price_evidence_for(stock: Stock) -> tuple[list[Evidence], dict, list[str]]:
    """Live fetch. Returns (evidence, metrics, warnings); never raises to the UI."""
    warnings: list[str] = []
    try:
        close = fetch_close(stock.ticker)
        index = fetch_close(INDEX_TICKER)
    except Exception as exc:  # network or provider failure
        return [], {}, [f"Price data unavailable for {stock.ticker}: {exc}"]
    if close.empty:
        return [], {}, [f"No price history returned for {stock.ticker}."]
    m = compute_metrics(close, index)
    m["as_of"] = str(close.index[-1].date())
    m["history"] = close
    m["index_history"] = index
    ev = build_price_evidence(stock, m, as_of=m["as_of"], fundamentals=fetch_fundamentals(stock.ticker))
    return ev, m, warnings
