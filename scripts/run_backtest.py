"""Run the walk-forward backtest on 10 years of NSE data and write docs/backtest.json + docs/backtest.md.

Usage: uv run python scripts/run_backtest.py
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from signal_desk.data.prices import fetch_close  # noqa: E402
from signal_desk.forecast.backtest import fit_final, walk_forward  # noqa: E402
from signal_desk.universe import INDEX_NAME, INDEX_TICKER, UNIVERSE  # noqa: E402

FIRST_TEST_YEAR = 2019


def main() -> None:
    index = fetch_close(INDEX_TICKER, period="10y")
    closes = {s.ticker: fetch_close(s.ticker, period="10y") for s in UNIVERSE}
    res = walk_forward(closes, index, first_test_year=FIRST_TEST_YEAR)
    winner = min(res["models"], key=lambda m: res["models"][m]["brier"])
    out = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "question": f"Will the stock beat the {INDEX_NAME} over the next 20 trading days?",
        "data": {"source": "yfinance", "period": "10y", "tickers": list(closes), "index": INDEX_TICKER,
                 "first_test_year": FIRST_TEST_YEAR},
        "winner": winner,
        **res,
        "final_model": fit_final(closes, index),
    }
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "backtest.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    lines = [
        "# Forecast backtest",
        "",
        f"Question: *{out['question']}*  ",
        f"Data: yfinance, 10 years, {len(closes)} NSE stocks vs {INDEX_NAME}. Walk-forward test years "
        f"{FIRST_TEST_YEAR}–present, one sample every 20 trading days (non-overlapping), {res['n_test']} test forecasts.  ",
        f"Observed outperformance rate in the test set: {res['observed_rate']:.1%}.",
        "",
        "| Anchor model | Brier (lower is better) | Brier skill vs 50% | Log loss |",
        "|---|---|---|---|",
    ]
    for name, m in sorted(res["models"].items(), key=lambda kv: kv[1]["brier"]):
        mark = " ✅ selected" if name == winner else ""
        lines.append(f"| {name}{mark} | {m['brier']:.4f} | {m['brier_skill_vs_naive']:+.2%} | {m['log_loss']:.4f} |")
    lines += ["", f"## Calibration of the selected model ({winner})", "", "| Predicted range | n | Avg predicted | Observed |",
              "|---|---|---|---|"]
    for row in res["models"][winner]["calibration"]:
        lines.append(f"| {row['bin']} | {row['n']} | {row['predicted']:.1%} | {row['observed']:.1%} |")
    lines += ["", "The AI judges' news-based adjustment cannot be backtested without look-ahead leakage (historical news "
              "is not available point-in-time), so it is capped at ±10pp and shrunk by half around this anchor."]
    (ROOT / "docs" / "backtest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print("\n".join(lines))


if __name__ == "__main__":
    main()
