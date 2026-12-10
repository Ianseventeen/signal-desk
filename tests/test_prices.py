import math

import pandas as pd
import pytest

from signal_desk.data.prices import build_price_evidence, compute_metrics
from signal_desk.universe import BY_TICKER


def _series(values, start="2025-01-01"):
    idx = pd.bdate_range(start=start, periods=len(values))
    return pd.Series(values, index=idx, dtype=float)


def test_returns_and_excess_vs_index():
    stock = _series([100.0] * 260 + [110.0])  # +10% on the last day
    index = _series([200.0] * 260 + [202.0])  # +1% on the last day
    m = compute_metrics(stock, index)
    assert m["last_close"] == pytest.approx(110.0)
    assert m["ret_1w"] == pytest.approx(10.0)
    assert m["ret_4w"] == pytest.approx(10.0)
    assert m["index_ret_4w"] == pytest.approx(1.0)
    assert m["excess_4w"] == pytest.approx(9.0)


def test_52_week_high_low_and_distance_from_high():
    values = [100.0 + (i % 10) for i in range(300)] + [95.0]
    m = compute_metrics(_series(values), _series([1.0] * 301))
    assert m["high_52w"] == pytest.approx(109.0)
    assert m["low_52w"] == pytest.approx(95.0)
    assert m["pct_from_high"] == pytest.approx((95.0 / 109.0 - 1) * 100)


def test_volatility_is_zero_for_flat_prices_and_positive_otherwise():
    flat = compute_metrics(_series([50.0] * 100), _series([1.0] * 100))
    assert flat["vol_annual"] == pytest.approx(0.0)
    wiggly = compute_metrics(_series([50.0, 51.0] * 50), _series([1.0] * 100))
    assert wiggly["vol_annual"] > 0 and not math.isnan(wiggly["vol_annual"])


def test_short_history_skips_metrics_it_cannot_compute():
    m = compute_metrics(_series([10.0, 11.0, 12.0]), _series([1.0, 1.0, 1.0]))
    assert m["last_close"] == pytest.approx(12.0)
    assert m["ret_12w"] is None


def test_price_evidence_has_ids_source_and_numbers_from_metrics():
    stock = _series([100.0] * 260 + [110.0])
    index = _series([200.0] * 260 + [202.0])
    m = compute_metrics(stock, index)
    ev = build_price_evidence(BY_TICKER["TCS.NS"], m, as_of="2026-12-10")
    assert [e.id for e in ev] == [f"P{i}" for i in range(1, len(ev) + 1)]
    assert all(e.kind == "price" and e.source_name == "yfinance" for e in ev)
    joined = " ".join(e.text for e in ev)
    assert "110.00" in joined and "9.00" in joined
    assert all(e.published_at == "2026-12-10" for e in ev)
