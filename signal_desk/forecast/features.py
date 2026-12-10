"""Price-only signals for the forecast anchor. Features at date t use data up to t only; the target looks ahead."""

from __future__ import annotations

import math

import pandas as pd

HORIZON = 20  # trading days, about 4 weeks
FEATURES = ["exc_20", "exc_60", "vol_20", "dist_high"]


def build_features(stock: pd.Series, index: pd.Series) -> pd.DataFrame:
    """Compute price signals known at date t and the next-HORIZON-days outperformance target."""
    df = pd.concat({"s": stock, "i": index}, axis=1).dropna()
    s, i = df["s"], df["i"]
    f = pd.DataFrame(index=df.index)
    f["exc_20"] = (s / s.shift(20) - 1) - (i / i.shift(20) - 1)
    f["exc_60"] = (s / s.shift(60) - 1) - (i / i.shift(60) - 1)
    f["vol_20"] = s.pct_change().rolling(20).std() * math.sqrt(252)
    f["dist_high"] = s / s.rolling(252, min_periods=60).max() - 1
    forward = (s.shift(-HORIZON) / s - 1) - (i.shift(-HORIZON) / i - 1)
    f["target"] = (forward > 0).astype(float).where(forward.notna())
    return f
