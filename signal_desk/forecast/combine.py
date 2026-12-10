"""Combine the backtested anchor with the AI judges' adjustments, defensively.

Research (docs/research-notes.md §2) shows LLM forecasters are often worse than base rates and tend to extremes,
so the AI may only nudge the anchor: median of several judges, capped at ±10pp, then shrunk by half.
"""

from __future__ import annotations

import statistics
from typing import TypedDict

MAX_ADJUST_PP = 10.0
SHRINK = 0.5
FLOOR, CEIL = 0.05, 0.95


class Forecast(TypedDict, total=False):
    """Probability that the stock beats the index over the next 20 trading days, and how it was built."""

    anchor: float  # backtested quantitative anchor (0-1)
    median_judge_pp: float  # median of the judges' suggested moves, in percentage points
    adjustment_pp: float  # move actually applied after the ±10 cap and halving
    final: float  # published probability (0.05-0.95)
    spread_pp: float  # disagreement between judges = shown as uncertainty
    judge_adjustments_pp: list[float]  # each judge's suggestion, kept for live updates


def combine_forecast(anchor: float, judge_adjustments_pp: list[float]) -> Forecast:
    """Combine the anchor with the judges' median adjustment, capped at ±10 points and halved."""
    if not judge_adjustments_pp:
        return {"anchor": anchor, "median_judge_pp": 0.0, "adjustment_pp": 0.0, "final": anchor, "spread_pp": 0.0}
    med = statistics.median(judge_adjustments_pp)
    capped = max(-MAX_ADJUST_PP, min(MAX_ADJUST_PP, med))
    adj = capped * SHRINK
    final = max(FLOOR, min(CEIL, anchor + adj / 100))
    return {
        "anchor": anchor,
        "median_judge_pp": med,
        "adjustment_pp": adj,
        "final": final,
        "spread_pp": max(judge_adjustments_pp) - min(judge_adjustments_pp),
    }
