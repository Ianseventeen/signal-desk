"""Combine the backtested anchor with the AI judges' adjustments, defensively.

Research (docs/research-notes.md §2) shows LLM forecasters are often worse than base rates and tend to extremes,
so the AI may only nudge the anchor: median of several judges, capped at ±10pp, then shrunk by half.
"""

from __future__ import annotations

import statistics

MAX_ADJUST_PP = 10.0
SHRINK = 0.5
FLOOR, CEIL = 0.05, 0.95


def combine_forecast(anchor: float, judge_adjustments_pp: list[float]) -> dict:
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
