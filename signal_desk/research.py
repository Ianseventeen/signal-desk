"""Research pipeline for one stock: evidence -> isolated reader -> verified facts -> researcher -> verified claims."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from signal_desk import llm
from signal_desk.citations import price_facts, validate_claims, validate_facts
from signal_desk.config import gemini_model
from signal_desk.data.news import news_evidence_for
from signal_desk.data.prices import price_evidence_for
from signal_desk.debate import DebateResult, run_debate
from signal_desk.evidence import Claim, Evidence, Fact
from signal_desk.forecast.anchor import anchor_probability
from signal_desk.forecast.combine import Forecast, combine_forecast
from signal_desk.llm import LLMError, generate_json
from signal_desk.reader import read_news
from signal_desk.shield import ScreenReport, screen
from signal_desk.universe import Stock

SYSTEM = """You are a careful equity research analyst writing for a first-time investor in India.
You only know the numbered facts you are given; you have no other knowledge of this company.
Rules:
- Write 5 to 8 short claims in plain English. Each claim cites one or more fact ids in "fact_ids".
- Every claim must be fully supported by the facts it cites. Use numbers exactly as they appear in those facts.
- Cover both sides: include positives, negatives/risks and neutral context where the facts allow.
- Use both kinds of facts: at most 3 claims from market data ([P*] ids) and the rest from news ([F*] ids),
  so the reader learns what is happening to the business, not only to the share price.
- One idea per claim; keep each claim under 35 words.
- "stance" is one of: positive, negative, neutral.
- This is education, not advice: never tell the reader to buy, sell or hold, and never promise returns.
"""


class ResearchClaim(BaseModel):
    """One claim drafted by the researcher."""
    text: str
    fact_ids: list[str]
    stance: str = "neutral"


class ResearchOutput(BaseModel):
    """Structured output of the researcher."""
    claims: list[ResearchClaim] = Field(default_factory=list)


@dataclass
class ResearchResult:
    """Everything the desk produced for one stock: evidence, facts, claims, debate, forecast, shield reports."""
    stock: Stock
    metrics: dict
    evidence: list[Evidence]
    facts: list[Fact]
    claims: list[Claim]
    rejected_claims: list[Claim]
    rejected_facts: list[tuple[dict, str]] = field(default_factory=list)
    suspicious_ids: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    generated_at: str = ""
    model: str = ""
    anchor: dict = field(default_factory=dict)
    debate: DebateResult | None = None
    forecast: Forecast = field(default_factory=lambda: Forecast())
    shield_reports: list[ScreenReport] = field(default_factory=list)

    @property
    def evidence_by_id(self) -> dict[str, Evidence]:
        """Evidence indexed by id."""
        return {e.id: e for e in self.evidence}


def _fact_list(facts: list[Fact], evidence: dict[str, Evidence]) -> str:
    lines = []
    for f in facts:
        ev = evidence[f.evidence_id]
        origin = "computed from market data" if ev.kind == "price" else f"news, {ev.source_name}, {ev.published_at}"
        lines.append(f"[{f.id}] ({origin}) {f.statement}")
    return "\n".join(lines)


def run_research(stock: Stock) -> ResearchResult:
    """Full pipeline for one stock: evidence, shield, isolated reader, researcher, debate and forecast."""
    warnings: list[str] = []
    price_ev, metrics, w1 = price_evidence_for(stock)
    news_ev, w2 = news_evidence_for(stock)
    warnings += w1 + w2
    evidence = price_ev + news_ev
    by_id = {e.id: e for e in evidence}

    news_facts: list[Fact] = []
    rejected_facts: list[tuple[dict, str]] = []
    suspicious: list[str] = []
    # Deterministic shield first: only items that pass can ever become facts.
    screened, shield_reports = screen(news_ev, stock)
    try:
        reader_out = read_news(stock, screened)
        suspicious = [s for s in reader_out.suspicious_ids if s in by_id]
        for r in shield_reports:
            if r["id"] in suspicious:
                r["status"], r["reasons"] = "blocked", ["the isolated reader detected instructions aimed at the AI"]
        allowed = {e.id for e in screened} - set(suspicious)
        raw = [f.model_dump() for f in reader_out.facts if f.evidence_id in allowed]
        news_facts, rejected_facts = validate_facts(raw, by_id)
    except LLMError as exc:
        warnings.append(f"News reader unavailable: {exc}")

    facts = price_facts(price_ev) + news_facts
    facts_by_id = {f.id: f for f in facts}
    claims: list[Claim] = []
    rejected: list[Claim] = []
    if facts:
        try:
            out = generate_json(
                f"Company: {stock.name} ({stock.ticker}), sector {stock.sector}.\n\nFacts:\n"
                f"{_fact_list(facts, by_id)}",
                ResearchOutput,
                SYSTEM,
                temperature=0.3,
            )
            drafted = [Claim(text=c.text, fact_ids=c.fact_ids, stance=c.stance) for c in out.claims]
            claims, rejected = validate_claims(drafted, facts_by_id, by_id)
        except LLMError as exc:
            warnings.append(f"Researcher unavailable: {exc}")

    anchor: dict = {}
    debate: DebateResult | None = None
    forecast: Forecast = {}
    if metrics.get("history") is not None:
        anchor = anchor_probability(stock.ticker, metrics["history"], metrics["index_history"])
        if facts:
            debate = run_debate(stock, facts, by_id, anchor)
            warnings += debate.warnings
        adjustments = [j["adjustment_pp"] for j in debate.judges] if debate else []
        forecast = combine_forecast(anchor["p"], adjustments)
        forecast["judge_adjustments_pp"] = adjustments

    return ResearchResult(
        shield_reports=shield_reports,
        anchor=anchor,
        debate=debate,
        forecast=forecast,
        stock=stock,
        metrics=metrics,
        evidence=evidence,
        facts=facts,
        claims=claims,
        rejected_claims=rejected,
        rejected_facts=rejected_facts,
        suspicious_ids=suspicious,
        warnings=warnings,
        generated_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        model=llm.last_model_used or gemini_model(),
    )
