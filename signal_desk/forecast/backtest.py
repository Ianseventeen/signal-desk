"""Walk-forward backtest that picks the forecast anchor with numbers, not opinion.

Question forecast: "Will this stock beat the NIFTY 50 over the next 20 trading days?"
Models compared: naive 50%, the stock's historical base rate, and a pooled logistic regression on price signals.
Samples are taken every 20 trading days (non-overlapping labels). Each test year is predicted by models trained
only on data whose labels were fully known before that year started.
"""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from signal_desk.forecast.features import FEATURES, HORIZON, build_features


def brier(p: ArrayLike, y: ArrayLike) -> float:
    """Mean squared error between probabilities and 0/1 outcomes (lower is better)."""
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    return float(np.mean((p - y) ** 2))


def log_loss(p: ArrayLike, y: ArrayLike) -> float:
    """Mean negative log-likelihood of the outcomes under the probabilities."""
    pa = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    ya = np.asarray(y, dtype=float)
    return float(-np.mean(ya * np.log(pa) + (1 - ya) * np.log(1 - pa)))


def calibration_table(p: ArrayLike, y: ArrayLike,
                      bins: tuple[float, ...] = (0, 0.4, 0.45, 0.5, 0.55, 0.6, 1.0)) -> list[dict]:
    """Group forecasts into probability bins and compare average prediction with observed frequency."""
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    rows = []
    for lo, hi in zip(bins[:-1], bins[1:], strict=True):
        mask = (p >= lo) & (p < hi) if hi < 1.0 else (p >= lo) & (p <= hi)
        if mask.any():
            rows.append({"bin": f"{lo:.2f}-{hi:.2f}", "n": int(mask.sum()), "predicted": float(p[mask].mean()),
                         "observed": float(y[mask].mean())})
    return rows


def build_dataset(closes: dict[str, pd.Series], index: pd.Series) -> pd.DataFrame:
    """Build non-overlapping feature/target samples (one every HORIZON days) for all stocks."""
    frames = []
    for ticker, series in closes.items():
        f = build_features(series, index).dropna(subset=FEATURES)
        f = f.iloc[::HORIZON].copy()  # non-overlapping samples
        f["ticker"] = ticker
        frames.append(f)
    return pd.concat(frames).sort_index()


REGULARISATION_C = 0.3  # strong L2 shrinkage: with ~800 noisy samples, a small model generalises better


def _logistic() -> LogisticRegression:
    """scikit-learn >= 1.10 renamed C to alpha (= 1/C); support both without deprecation warnings."""
    if "alpha" in inspect.signature(LogisticRegression).parameters:
        return LogisticRegression(alpha=1 / REGULARISATION_C, max_iter=1000)
    return LogisticRegression(C=REGULARISATION_C, max_iter=1000)


def _fit_logistic(train: pd.DataFrame) -> tuple[StandardScaler, LogisticRegression]:
    scaler = StandardScaler().fit(train[FEATURES])
    model = _logistic().fit(scaler.transform(train[FEATURES]), train["target"])
    return scaler, model


def walk_forward(closes: dict[str, pd.Series], index: pd.Series, first_test_year: int) -> dict:
    """Compare naive, base-rate and logistic anchors year by year, training only on fully known past labels."""
    data = build_dataset(closes, index)
    labelled = data.dropna(subset=["target"])
    last_year = int(labelled.index.max().year)
    preds: dict[str, list[float]] = {"naive": [], "base_rate": [], "logistic": []}
    ys: list[float] = []
    folds: list[dict] = []
    for year in range(first_test_year, last_year + 1):
        test_start = pd.Timestamp(f"{year}-01-01")
        # A label needs HORIZON future days; keep a gap so no training label peeks into the test year.
        train_end = test_start - pd.tseries.offsets.BDay(HORIZON + 1)
        train = labelled[labelled.index <= train_end]
        test = labelled[(labelled.index >= test_start) & (labelled.index < pd.Timestamp(f"{year + 1}-01-01"))]
        if len(train) < 50 or test.empty:
            continue
        rates = train.groupby("ticker")["target"].mean()
        pooled = float(train["target"].mean())
        scaler, model = _fit_logistic(train)
        preds["naive"] += [0.5] * len(test)
        preds["base_rate"] += [float(rates.get(t, pooled)) for t in test["ticker"]]
        preds["logistic"] += list(model.predict_proba(scaler.transform(test[FEATURES]))[:, 1])
        ys += list(test["target"])
        folds.append({"year": year, "train_end": str(train_end.date()), "test_start": str(test_start.date()),
                      "n_train": int(len(train)), "n_test": int(len(test))})
    y = np.asarray(ys)
    b_naive = brier(preds["naive"], y)
    models = {}
    for name, p in preds.items():
        b = brier(p, y)
        models[name] = {"brier": b, "brier_skill_vs_naive": 1 - b / b_naive if b_naive else 0.0,
                        "log_loss": log_loss(p, y), "calibration": calibration_table(p, y)}
    return {"models": models, "folds": folds, "n_test": int(len(y)), "observed_rate": float(y.mean()) if len(y) else None}


def fit_final(closes: dict[str, pd.Series], index: pd.Series) -> dict:
    """Fit on all labelled data; export everything needed to score live without refitting."""
    data = build_dataset(closes, index).dropna(subset=["target"])
    scaler, model = _fit_logistic(data)
    return {
        "logistic": {"features": FEATURES, "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                     "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0])},
        "base_rates": {t: float(r) for t, r in data.groupby("ticker")["target"].mean().items()},
        "pooled_base_rate": float(data["target"].mean()),
        "n_samples": int(len(data)),
    }
