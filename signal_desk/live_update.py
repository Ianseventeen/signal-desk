"""Live feed: a judge adds an item, the desk re-runs the analysis incrementally and explains what changed.

Cost: 0 LLM calls if the shield holds the item back, otherwise 2 (isolated reader + updater) — the free-tier
quota is scarce, so the saved analysis is reused instead of re-running all eight calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from signal_desk.citations import validate_claims, validate_facts
from signal_desk.debate import COMMON_RULES, Argument
from signal_desk.evidence import Claim, Evidence, Fact
from signal_desk.forecast.combine import CEIL, FLOOR, MAX_ADJUST_PP, Forecast, combine_forecast
from signal_desk.llm import LLMError, generate_json
from signal_desk.reader import read_news
from signal_desk.research import ResearchResult
from signal_desk.shield import MACRO, PASSING, ScreenReport, screen
from signal_desk.universe import INDEX_NAME


@dataclass
class FeedItem:
    """An item a judge adds to the live feed (headline, text, claimed source, type)."""
    title: str
    text: str
    source: str
    kind: str = "news"  # news | social | document | official


class UpdateOut(BaseModel):
    """Structured output of the updater model."""
    claims: list[Argument] = Field(default_factory=list)
    adjustment_change_pp: float = 0.0
    explanation: str = ""


@dataclass
class LiveUpdate:
    """What a feed item changed: shield verdicts, new facts and claims, forecast before/after and why."""
    items: list[Evidence]
    reports: list[ScreenReport]
    new_facts: list[Fact] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    rejected: list[Claim] = field(default_factory=list)
    explanation: str = ""
    change_pp: float = 0.0
    before: Forecast = field(default_factory=lambda: Forecast())
    after: Forecast = field(default_factory=lambda: Forecast())
    llm_calls: int = 0
    macro_pp: float = 0.0
    macro_reason: str = ""
    warnings: list[str] = field(default_factory=list)


UPDATER_SYSTEM = (
    "You are the desk's head analyst updating a published view after new information arrived.\n"
    + COMMON_RULES
    + "\n- claims: 1 to 3 arguments about how the NEW facts change (or do not change) the view, citing fact ids."
    "\n- adjustment_change_pp: how many percentage points to move the current forecast, between -10 and +10. "
    "Macro news (interest rates, inflation) usually matters for banks, rate-sensitive and high-valuation stocks; "
    "explain the mechanism. Use 0 if the new facts do not bear on the next 4 weeks."
    "\n- explanation: two plain-English sentences for a first-time investor on what changed and why."
)


MAX_FEED_CHARS = 2000
MAX_TITLE_CHARS = 300
MAX_CONTEXT_FACTS = 20  # existing facts shown to the updater (keeps the prompt small)
FEED_SUFFIX = " (added to feed)"
HIKE = re.compile(r"\b(raise[sd]?|hike[sd]?|increase[sd]?|tighten\w*)\b")
CUT = re.compile(r"\b(cut[s]?|lower[sd]?|reduce[sd]?|ease[sd]?)\b")
MACRO_SHIFT_PP = {"Financial Services": 4.0, "Technology": 1.0, "_default": 2.0}


def _safe_source(source: str) -> str:
    """Source names reach LLM prompts: one short line of plain characters only (no newlines, quotes or markup)."""
    cleaned = re.sub(r"[^A-Za-z0-9 .&'()-]+", " ", source or "")
    return re.sub(r"\s+", " ", cleaned).strip()[:40] or "unknown source"


def _feed_evidence(items: list[FeedItem], start: int) -> list[Evidence]:
    now = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    return [
        Evidence(id=f"U{start + i}", kind="news", source_name=f"{(it.source or '').strip()[:200]}{FEED_SUFFIX}",
                 text=f"{it.title.strip()}. {it.text.strip()}".strip(". ")[:MAX_FEED_CHARS],
                 title=it.title.strip()[:MAX_TITLE_CHARS], published_at=now)
        for i, it in enumerate(items)
    ]


def apply_feed(base: ResearchResult, items: list[FeedItem], start_id: int = 1) -> LiveUpdate:
    """Screen new feed items, then update the saved analysis incrementally (0-2 AI calls)."""
    stock = base.stock
    new_ev = _feed_evidence(items, start_id)
    existing_news = [e for e in base.evidence if e.kind == "news"]
    # Screen with the raw typed source (so injection hidden in it is caught), then sanitise before any prompt.
    passed, reports = screen(new_ev, stock, pool=existing_news, user_supplied=True)
    passed = [replace(e, source_name=f"{_safe_source(e.source_name.removesuffix(FEED_SUFFIX))}{FEED_SUFFIX}")
              for e in passed]
    sanitised = {e.id: e for e in passed}
    new_ev = [sanitised.get(e.id, e) for e in new_ev]
    before = Forecast(**base.forecast)
    up = LiveUpdate(items=new_ev, reports=reports, before=before, after=Forecast(**before))

    if not passed:
        held = "; ".join(f"{r['id']}: {r['status']} — {r['reasons'][0]}" for r in reports if r["reasons"])
        up.explanation = (
            "The forecast did not change. The new item was not allowed to influence the analysis because it failed "
            f"the manipulation shield{f' ({held})' if held else ''}. "
            "Unverified or manipulative content is shown, but never used as evidence."
        )
        return up

    verified_ids = {r["id"] for r in reports if r["status"] == "verified"}
    up.macro_pp, up.macro_reason = macro_rule([e for e in passed if e.id in verified_ids], stock.sector)
    _llm_update(base, up, passed, reports, new_ev)
    _finalise(up)
    return up


def macro_rule(items: list[Evidence], sector: str) -> tuple[float, str]:
    """Deterministic, sector-aware response to a VERIFIED official rate decision (works even with no AI quota).

    Higher policy rates raise funding costs and slow credit growth, which historically weighs most on banks and
    lenders; rate cuts do the opposite. The size is deliberately small and capped: it moves the 4-week view, it
    does not pretend to know the market's reaction.
    """
    for e in items:
        low = e.text.lower()
        if not any(term in low for term in MACRO):
            continue
        hike = HIKE.search(low)
        cut = CUT.search(low)
        if bool(hike) == bool(cut):
            continue
        size = MACRO_SHIFT_PP.get(sector, MACRO_SHIFT_PP["_default"])
        direction = -1 if hike else 1
        move = "raise" if hike else "cut"
        effect = "pressure" if hike else "support"
        return direction * size, (
            f"Rule: a verified RBI rate {move} tends to {effect} {sector.lower()} stocks relative to the index "
            f"({direction * size:+.0f} pts for this sector), because borrowing costs and credit demand change."
        )
    return 0.0, ""


def _finalise(up: LiveUpdate) -> None:
    """Combine the AI's capped change with the deterministic macro rule into the new forecast."""
    before = up.before
    judge_adj = before.get("judge_adjustments_pp") or [0.0]
    shifted = [max(-MAX_ADJUST_PP, min(MAX_ADJUST_PP, a + up.change_pp)) for a in judge_adj]
    after = combine_forecast(before.get("anchor", 0.5), shifted)
    after["final"] = max(FLOOR, min(CEIL, after["final"] + up.macro_pp / 100))
    after["judge_adjustments_pp"] = shifted
    up.after = after
    if up.macro_reason:
        up.explanation = f"{up.macro_reason} {up.explanation}".strip()


def _llm_update(base: ResearchResult, up: LiveUpdate, passed: list[Evidence], reports: list[ScreenReport],
                new_ev: list[Evidence]) -> None:
    """Isolated reader on the new items, then the updater; any AI failure degrades gracefully to the macro rule."""
    evidence = {e.id: e for e in base.evidence + new_ev}
    if not _read_new_facts(base, up, passed, reports, evidence):
        return
    _run_updater(base, up, evidence)


def _read_new_facts(base: ResearchResult, up: LiveUpdate, passed: list[Evidence], reports: list[ScreenReport],
                    evidence: dict[str, Evidence]) -> bool:
    """Extract verified facts from the new items into `up.new_facts`; returns False when there is nothing to update."""
    try:
        reader = read_news(base.stock, passed)
        up.llm_calls += 1
    except LLMError as exc:
        up.warnings.append(f"Reader unavailable: {exc}")
        return False
    by_id = {r["id"]: r for r in reports}
    for sid in reader.suspicious_ids:
        if sid in by_id:
            by_id[sid]["status"], by_id[sid]["reasons"] = "blocked", ["the isolated reader detected instructions aimed at the AI"]
            # An item that tried to instruct the AI must not move the forecast through the macro rule either.
            up.macro_pp, up.macro_reason = 0.0, ""
    allowed = {r["id"] for r in reports if r["status"] in PASSING}
    facts, _ = validate_facts([f.model_dump() for f in reader.facts if f.evidence_id in allowed], evidence)
    if not facts:
        # Fallback without an LLM: a verified headline is itself a verbatim quote of its own evidence.
        headlines = [{"evidence_id": e.id, "statement": e.title, "quote": e.title, "sentiment": "neutral"}
                     for e in passed if e.id in allowed and e.title]
        facts, _ = validate_facts(headlines, evidence)
    offset = sum(f.id.startswith("F") for f in base.facts)
    up.new_facts = [replace(f, id=f"F{offset + i}") for i, f in enumerate(facts, start=1)]
    if not up.new_facts:
        up.explanation = "The new item passed the shield but contained no verifiable fact about the company."
        return False
    return True


def _update_prompt(base: ResearchResult, up: LiveUpdate, evidence: dict[str, Evidence]) -> str:
    """Prompt for the updater: current view, existing facts and the new verified facts (never raw text)."""
    stock, before = base.stock, up.before
    prior = ""
    if base.debate and base.debate.judges:
        prior = "\n".join(f"- Judge view: {j['verdict']}" for j in base.debate.judges if j["verdict"])
    new_block = "\n".join(f"[{f.id}] (NEW, {evidence[f.evidence_id].source_name}) {f.statement}" for f in up.new_facts)
    old_block = "\n".join(f"[{f.id}] {f.statement}" for f in base.facts[:MAX_CONTEXT_FACTS])
    return (
        f"Company: {stock.name} ({stock.ticker}), sector {stock.sector}.\n"
        f"Question: will it beat the {INDEX_NAME} over the next 20 trading days?\n"
        f"Current forecast: {before.get('final', 0.5):.0%} (anchor {before.get('anchor', 0.5):.0%}).\n{prior}\n\n"
        f"Existing facts:\n{old_block}\n\nNEW facts just added to the feed:\n{new_block}\n\nUpdate the view."
    )


def _run_updater(base: ResearchResult, up: LiveUpdate, evidence: dict[str, Evidence]) -> None:
    """Ask the updater how the new facts change the view; claims are citation-checked and the change is capped."""
    try:
        out = generate_json(_update_prompt(base, up, evidence), UpdateOut, UPDATER_SYSTEM, temperature=0.3)
        up.llm_calls += 1
    except LLMError as exc:
        up.warnings.append(f"Updater unavailable: {exc}")
        return
    all_facts = {f.id: f for f in base.facts + up.new_facts}
    up.claims, up.rejected = validate_claims(
        [Claim(text=a.text, fact_ids=a.fact_ids) for a in out.claims], all_facts, evidence
    )
    up.change_pp = max(-MAX_ADJUST_PP, min(MAX_ADJUST_PP, float(out.adjustment_change_pp)))
    up.explanation = out.explanation
