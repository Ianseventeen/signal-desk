import numpy as np
import pandas as pd
import pytest

from signal_desk.forecast.anchor import apply_logistic
from signal_desk.forecast.backtest import brier, calibration_table, walk_forward
from signal_desk.forecast.combine import combine_forecast
from signal_desk.forecast.features import FEATURES, HORIZON, build_features


def _walk(n, seed, drift=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(drift, 0.01, n))), index=idx)


def test_brier_score_basics():
    assert brier([1.0, 0.0], [1, 0]) == pytest.approx(0.0)
    assert brier([0.5, 0.5], [1, 0]) == pytest.approx(0.25)
    assert brier([0.0], [1]) == pytest.approx(1.0)


def test_features_never_use_future_prices():
    stock, index = _walk(600, 1), _walk(600, 2)
    base = build_features(stock, index)
    t = stock.index[400]
    stock2 = stock.copy()
    stock2[stock2.index > t] *= 3  # change only the future
    changed = build_features(stock2, index)
    pd.testing.assert_series_equal(base.loc[t, FEATURES], changed.loc[t, FEATURES], check_names=False)


def test_target_is_outperformance_over_the_next_horizon():
    idx = pd.bdate_range("2020-01-01", periods=300)
    index = pd.Series(100.0, index=idx)
    stock = pd.Series(np.linspace(100, 200, 300), index=idx)  # always rising vs a flat index
    f = build_features(stock, index)
    assert f["target"].dropna().eq(1.0).all()
    assert f["target"].iloc[-HORIZON:].isna().all()  # unknown future is not labelled


def test_walk_forward_reports_all_models_and_trains_only_on_the_past():
    closes = {f"S{i}": _walk(2600, 10 + i) for i in range(3)}
    index = _walk(2600, 99)
    res = walk_forward(closes, index, first_test_year=2019)
    assert {"naive", "base_rate", "logistic"} <= set(res["models"])
    assert res["models"]["naive"]["brier"] == pytest.approx(0.25)
    assert all(row["train_end"] < row["test_start"] for row in res["folds"])
    assert res["n_test"] > 50


def test_calibration_table_groups_predictions():
    p = np.array([0.1, 0.15, 0.55, 0.6, 0.9])
    y = np.array([0, 0, 1, 0, 1])
    table = calibration_table(p, y, bins=(0, 0.33, 0.66, 1.0))
    assert [row["n"] for row in table] == [2, 2, 1]
    assert table[2]["observed"] == pytest.approx(1.0)


def test_apply_logistic_matches_formula():
    model = {"features": ["a", "b"], "mean": [0.0, 1.0], "scale": [1.0, 2.0], "coef": [1.0, -1.0], "intercept": 0.5}
    p = apply_logistic(model, {"a": 1.0, "b": 3.0})
    z = 0.5 + 1.0 * 1.0 - 1.0 * 1.0
    assert p == pytest.approx(1 / (1 + np.exp(-z)))


def test_combine_forecast_clamps_shrinks_and_uses_the_median():
    out = combine_forecast(anchor=0.50, judge_adjustments_pp=[30.0, 4.0, 6.0])
    # median 6pp -> within ±10 cap -> shrink 50% -> +3pp
    assert out["final"] == pytest.approx(0.53)
    assert out["adjustment_pp"] == pytest.approx(3.0)
    assert out["spread_pp"] == pytest.approx(26.0)
    capped = combine_forecast(anchor=0.50, judge_adjustments_pp=[40.0, 40.0, 40.0])
    assert capped["final"] == pytest.approx(0.55)  # +10 cap, halved


def test_combine_forecast_stays_inside_bounds():
    assert combine_forecast(anchor=0.97, judge_adjustments_pp=[10, 10, 10])["final"] <= 0.95
    assert combine_forecast(anchor=0.02, judge_adjustments_pp=[-10, -10, -10])["final"] >= 0.05
    assert combine_forecast(anchor=0.5, judge_adjustments_pp=[])["final"] == pytest.approx(0.5)
