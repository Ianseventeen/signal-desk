"""Forecast ledger: every published forecast with what is needed to score it later (Brier) — no hindsight edits."""

from __future__ import annotations

import csv
import io

import pandas as pd

from signal_desk.forecast.features import HORIZON
from signal_desk.research import ResearchResult

FIELDS = ["generated_at", "ticker", "question", "probability", "anchor", "ai_adjustment_pp", "price_at_forecast",
          "index_at_forecast", "as_of", "resolves_on_or_after", "model"]


def ledger_rows(results: list[ResearchResult]) -> list[dict]:
    """One scorable row per saved forecast: probability, price and index at the time, resolution date."""
    rows = []
    for r in results:
        if not r.forecast or not r.metrics:
            continue
        idx = r.metrics.get("index_history")
        as_of = r.metrics.get("as_of", "")
        resolves = (pd.Timestamp(as_of) + pd.tseries.offsets.BDay(HORIZON)).date().isoformat() if as_of else ""
        rows.append({
            "generated_at": r.generated_at, "ticker": r.stock.ticker,
            "question": f"Will {r.stock.ticker} beat the NIFTY 50 over the next {HORIZON} trading days?",
            "probability": round(float(r.forecast.get("final", 0.5)), 4),
            "anchor": round(float(r.forecast.get("anchor", 0.5)), 4),
            "ai_adjustment_pp": round(float(r.forecast.get("adjustment_pp", 0.0)), 2),
            "price_at_forecast": round(float(r.metrics.get("last_close", 0.0)), 2),
            "index_at_forecast": round(float(idx.iloc[-1]), 2) if idx is not None and len(idx) else "",
            "as_of": as_of, "resolves_on_or_after": resolves, "model": r.model,
        })
    return rows


def to_csv(rows: list[dict]) -> str:
    """Serialise ledger rows as CSV text with a fixed column order."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
