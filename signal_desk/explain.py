"""Plain-language summary for a first-time investor, built by code from verified numbers (no LLM, no quota)."""

from __future__ import annotations

from signal_desk.forecast.combine import Forecast
from signal_desk.i18n import t

CALM_BELOW, WILD_ABOVE = 22.0, 32.0  # annualised volatility (%) bands for large Indian stocks


def _fmt(x: float) -> str:
    return f"{abs(x):.1f}"


def plain_summary(name: str, metrics: dict, forecast: Forecast, lang: str = "en") -> list[str]:
    """Build the beginner summary sentences from verified numbers in the chosen language."""
    out: list[str] = []
    r4, i4 = metrics.get("ret_4w"), metrics.get("index_ret_4w")
    if r4 is not None and i4 is not None:
        key = "perf_up" if r4 >= 0 else "perf_down"
        cmp = t("better", lang) if r4 >= i4 else t("worse", lang)
        out.append(t(key, lang, name=name, x=_fmt(r4), cmp=cmp, y=f"{i4:+.1f}"))
    vol = metrics.get("vol_annual")
    if vol is not None:
        level = "calmer" if vol < CALM_BELOW else "wilder" if vol > WILD_ABOVE else "similar"
        out.append(t("risk", lang, v=f"{vol:.0f}", level=t(level, lang)))
    dist = metrics.get("pct_from_high")
    if dist is not None and dist < -1:
        out.append(t("from_high", lang, d=_fmt(dist)))
    if forecast.get("final") is not None:
        out.append(t("forecast", lang, p=f"{forecast['final'] * 100:.0f}"))
    out.append(t("watch", lang))
    out.append(t("closing", lang))
    return out
