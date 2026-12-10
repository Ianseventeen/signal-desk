import numpy as np
import pandas as pd
import pytest

from signal_desk.portfolio import (
    MAX_POSITION,
    MAX_SECTOR,
    MIN_CASH,
    backtest,
    betas,
    perf_metrics,
    stress_scenarios,
    target_weights,
    worst_window,
)

SECTORS = {"A": "Fin", "B": "Fin", "C": "Fin", "D": "Tech", "E": "Tech", "F": "Energy"}


def test_weights_respect_position_sector_and_cash_limits():
    vols = {"A": 0.10, "B": 0.10, "C": 0.10, "D": 0.30, "E": 0.30, "F": 0.25}  # low-vol banks would dominate
    probs = dict.fromkeys(vols, 0.5)
    w = target_weights(vols, probs, SECTORS)
    stocks = {k: v for k, v in w.items() if k != "CASH"}
    assert all(v <= MAX_POSITION + 1e-9 for v in stocks.values())
    assert sum(v for k, v in stocks.items() if SECTORS[k] == "Fin") <= MAX_SECTOR + 1e-9
    assert w["CASH"] >= MIN_CASH - 1e-9
    assert sum(w.values()) == pytest.approx(1.0)


def test_higher_forecast_gets_a_bigger_weight_all_else_equal():
    vols = {"D": 0.2, "E": 0.2, "F": 0.2}
    sectors = {"D": "X", "E": "Y", "F": "Z"}
    w = target_weights(vols, {"D": 0.6, "E": 0.5, "F": 0.4}, sectors, max_position=0.9, max_sector=0.9)
    assert w["D"] > w["E"] > w["F"]


def test_perf_metrics_on_known_series():
    r = pd.Series([0.01, -0.02, 0.03, -0.01])
    m = perf_metrics(r, risk_free=0.0)
    equity = (1 + r).cumprod()
    assert m["max_drawdown"] == pytest.approx((equity / equity.cummax() - 1).min())
    assert m["total_return"] == pytest.approx(equity.iloc[-1] - 1)
    assert m["sharpe"] == pytest.approx(r.mean() * 252 / (r.std(ddof=1) * np.sqrt(252)))


def _prices(n=300, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2025-01-01", periods=n)
    market = rng.normal(0, 0.01, n)
    data = {t: 100 * np.exp(np.cumsum(market * (1 + i * 0.2) + rng.normal(0, 0.005, n))) for i, t in enumerate("ABC")}
    index = pd.Series(100 * np.exp(np.cumsum(market)), index=idx)
    return pd.DataFrame(data, index=idx), index


def test_betas_reflect_market_sensitivity():
    prices, index = _prices()
    b = betas(prices, index)
    assert b["A"] < b["B"] < b["C"]
    assert b["A"] == pytest.approx(1.0, abs=0.15)


def test_drawdown_rule_cuts_exposure_in_a_crash():
    idx = pd.bdate_range("2025-01-01", periods=60)
    crash = pd.Series(np.r_[np.full(10, 100.0), np.linspace(100, 60, 50)], index=idx)
    prices = pd.DataFrame({"A": crash})
    with_rule = backtest(prices, {"A": 0.95, "CASH": 0.05}, risk_free=0.0, drawdown_rule=True)
    without = backtest(prices, {"A": 0.95, "CASH": 0.05}, risk_free=0.0, drawdown_rule=False)
    assert perf_metrics(with_rule, 0.0)["max_drawdown"] > perf_metrics(without, 0.0)["max_drawdown"]


def test_stress_scenarios_and_worst_window():
    prices, index = _prices()
    w = {"A": 0.3, "B": 0.3, "C": 0.3, "CASH": 0.1}
    s = stress_scenarios(w, betas(prices, index), {"A": "Financial Services", "B": "Tech", "C": "Tech"})
    assert s["Market falls 20%"] < s["Market falls 10%"] < 0
    assert s["RBI rate hike shock"] == pytest.approx(-(0.3 * 0.06 + 0.6 * 0.03))
    r = backtest(prices, w, risk_free=0.0, drawdown_rule=False)
    assert worst_window(r, 20) <= 0


def test_var_and_cvar_on_known_returns():
    from signal_desk.portfolio import var_cvar

    r = pd.Series([-0.05, -0.04, -0.03, -0.02, -0.01, -0.008] + [0.001] * 94)
    var, cvar = var_cvar(r, 0.95)
    assert var == pytest.approx(-r.quantile(0.05))
    assert cvar >= var > 0
    assert var_cvar(pd.Series(dtype=float)) == (0.0, 0.0)
