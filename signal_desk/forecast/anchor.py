"""Live anchor probability from the backtest winner stored in docs/backtest.json (no refitting at request time)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from signal_desk.forecast.features import FEATURES, build_features

BACKTEST_FILE = Path(__file__).resolve().parents[2] / "docs" / "backtest.json"


def load_backtest() -> dict | None:
    """Load the saved backtest results (docs/backtest.json), or None if missing."""
    if not BACKTEST_FILE.exists():
        return None
    return json.loads(BACKTEST_FILE.read_text(encoding="utf-8"))


def apply_logistic(model: dict, values: dict) -> float:
    """Score one observation with the exported logistic model (standardise, dot product, sigmoid)."""
    z = model["intercept"]
    for name, mean, scale, coef in zip(model["features"], model["mean"], model["scale"], model["coef"], strict=True):
        z += coef * ((values[name] - mean) / (scale or 1.0))
    return 1 / (1 + math.exp(-z))


def anchor_probability(ticker: str, stock: pd.Series, index: pd.Series) -> dict:
    """Returns the anchor probability, which model produced it, and the signal values used."""
    bt = load_backtest()
    if not bt:
        return {"p": 0.5, "model": "naive", "signals": {}, "note": "No backtest file found; using 50%."}
    winner = bt["winner"]
    final = bt["final_model"]
    feats = build_features(stock, index).dropna(subset=FEATURES)
    signals = {k: float(feats[k].iloc[-1]) for k in FEATURES} if len(feats) else {}
    base_rate = final["base_rates"].get(ticker, final["pooled_base_rate"])
    if winner == "logistic" and signals:
        p = apply_logistic(final["logistic"], signals)
    elif winner == "base_rate":
        p = base_rate
    else:
        p = 0.5
    return {"p": float(p), "model": winner, "signals": signals, "base_rate": float(base_rate)}
