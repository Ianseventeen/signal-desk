"""Risk-managed PAPER portfolio (no real money, no broker). Pure functions, no LLM.

Weights: inverse-volatility (risk parity) tilted gently by each stock's forecast, then capped:
max 20% per stock, max 35% per sector, at least 5% cash. A drawdown rule halves exposure after a 10% fall from
the peak until the loss narrows to 5%. Stress tests use history (worst 20-day window) and beta-based scenarios.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

MAX_POSITION = 0.20
MAX_SECTOR = 0.35
MIN_CASH = 0.05
DD_LIMIT = 0.10
DD_RESUME = 0.05
DD_EXPOSURE = 0.5
RISK_FREE = 0.065  # approx. Indian risk-free rate (annual), used for Sharpe and for idle cash
TRADING_DAYS = 252
RATE_HIKE_SHOCK = {"Financial Services": -0.06, "_other": -0.03}


def target_weights(vols: dict[str, float], probs: dict[str, float], sectors: dict[str, str],
                   max_position: float = MAX_POSITION, max_sector: float = MAX_SECTOR,
                   min_cash: float = MIN_CASH) -> dict[str, float]:
    """Inverse-volatility weights tilted by each forecast, capped per stock and sector, with a cash floor."""
    raw = {t: (1 / max(v, 1e-6)) * max(0.0, 1 + 2 * (probs.get(t, 0.5) - 0.5)) for t, v in vols.items()}
    budget = 1 - min_cash
    total = sum(raw.values()) or 1.0
    w = {t: raw[t] / total * budget for t in raw}

    def sector_total(s: str) -> float:
        """Current total weight of one sector."""
        return sum(w[t] for t in w if sectors[t] == s)

    for _ in range(100):
        for s in set(sectors[t] for t in w):
            tot = sector_total(s)
            if tot > max_sector:
                for t in w:
                    if sectors[t] == s:
                        w[t] *= max_sector / tot
        for t in w:
            w[t] = min(w[t], max_position)
        free = budget - sum(w.values())
        eligible = [t for t in w if w[t] < max_position - 1e-9 and sector_total(sectors[t]) < max_sector - 1e-9]
        if free < 1e-9 or not eligible:
            break
        share = sum(raw[t] for t in eligible) or 1.0
        for t in eligible:
            w[t] += free * raw[t] / share
    w = {t: math.floor(v * 1e6) / 1e6 for t, v in w.items()}  # round DOWN so caps are never breached
    w["CASH"] = 1 - sum(w.values())
    return w


def perf_metrics(daily: pd.Series, risk_free: float = RISK_FREE) -> dict:
    """Total return, CAGR, annualised volatility, Sharpe ratio and maximum drawdown of daily returns."""
    daily = daily.dropna()
    equity = (1 + daily).cumprod()
    years = len(daily) / TRADING_DAYS
    total = float(equity.iloc[-1] - 1) if len(equity) else 0.0
    ann_ret = float(daily.mean() * TRADING_DAYS)
    ann_vol = float(daily.std(ddof=1) * math.sqrt(TRADING_DAYS)) if len(daily) > 1 else 0.0
    return {
        "total_return": total,
        "cagr": (1 + total) ** (1 / years) - 1 if years > 0 else 0.0,
        "ann_vol": ann_vol,
        "sharpe": (ann_ret - risk_free) / ann_vol if ann_vol else 0.0,
        "max_drawdown": float((equity / equity.cummax() - 1).min()) if len(equity) else 0.0,
    }


def backtest(prices: pd.DataFrame, weights: dict[str, float], risk_free: float = RISK_FREE,
             drawdown_rule: bool = True) -> pd.Series:
    """Daily returns of a portfolio rebalanced daily to fixed weights, with the optional drawdown rule."""
    rets = prices.pct_change().dropna()
    stock_w = pd.Series({t: weights.get(t, 0.0) for t in prices.columns})
    cash_w = 1 - stock_w.sum()
    base = rets.mul(stock_w, axis=1).sum(axis=1)
    cash_daily = risk_free / TRADING_DAYS
    out, equity, peak, defensive = [], 1.0, 1.0, False
    for r in base:
        exposure = DD_EXPOSURE if (drawdown_rule and defensive) else 1.0
        day = exposure * r + (cash_w + (1 - exposure) * stock_w.sum()) * cash_daily
        out.append(day)
        equity *= 1 + day
        peak = max(peak, equity)
        dd = 1 - equity / peak
        if dd >= DD_LIMIT:
            defensive = True
        elif defensive and dd <= DD_RESUME:
            defensive = False
    return pd.Series(out, index=base.index)


def betas(prices: pd.DataFrame, index: pd.Series) -> dict[str, float]:
    """Each stock's beta to the index from daily returns."""
    rets = prices.pct_change().dropna()
    ir = index.pct_change().reindex(rets.index).dropna()
    rets = rets.loc[ir.index]
    var = float(ir.var(ddof=1)) or 1e-9
    return {t: float(np.cov(rets[t], ir, ddof=1)[0, 1] / var) for t in rets.columns}


def stress_scenarios(weights: dict[str, float], beta: dict[str, float], sectors: dict[str, str]) -> dict[str, float]:
    """Estimated portfolio loss for market falls (via beta) and an RBI rate-hike shock (via sector)."""
    stocks = {t: w for t, w in weights.items() if t != "CASH"}
    out = {}
    for fall in (0.10, 0.20):
        out[f"Market falls {int(fall * 100)}%"] = sum(w * beta.get(t, 1.0) * -fall for t, w in stocks.items())
    out["RBI rate hike shock"] = sum(
        w * RATE_HIKE_SHOCK.get(sectors.get(t, ""), RATE_HIKE_SHOCK["_other"]) for t, w in stocks.items()
    )
    return out


def worst_window(daily: pd.Series, days: int = 20) -> float:
    """Worst cumulative return over any `days`-long window."""
    equity = (1 + daily).cumprod()
    return float((equity / equity.shift(days) - 1).min())


def paper_positions(weights: dict[str, float], last_prices: dict[str, float], capital: float = 1_000_000) -> list[dict]:
    """Whole-share paper positions for a capital amount at the latest prices."""
    rows = []
    for t, w in weights.items():
        if t == "CASH":
            continue
        price = last_prices[t]
        shares = int(w * capital // price)
        rows.append({"ticker": t, "weight": w, "price": price, "shares": shares, "value": shares * price})
    return rows


def var_cvar(daily: pd.Series, level: float = 0.95) -> tuple[float, float]:
    """Historical 1-day Value-at-Risk and Conditional VaR (expected loss on the worst days), as positive losses."""
    r = daily.dropna()
    if r.empty:
        return 0.0, 0.0
    cutoff = float(r.quantile(1 - level))
    tail = r[r <= cutoff]
    return -cutoff, -float(tail.mean()) if len(tail) else -cutoff
