"""Multi-agent debate: bull, bear and skeptic argue from verified facts; three independent judges score it.

Design against "Degeneration-of-Thought" (agents converging on a shared wrong answer):
- openings are written independently and in parallel (no agent sees the others first);
- exactly one rebuttal round;
- a mandatory skeptic attacks weak, stale or single-source evidence;
- three judges run independently; the median of their adjustments is used (see forecast/combine.py).
Agents only ever see verified facts (ids + statements), never raw external text.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel, Field

from signal_desk.citations import validate_claims
from signal_desk.evidence import Claim, Evidence, Fact
from signal_desk.llm import LLMError, generate_json
from signal_desk.universe import INDEX_NAME, Stock

_In = TypeVar("_In")
_Out = TypeVar("_Out")

ROLES = {
    "bull": "the BULL analyst. Make the strongest honest case that the stock will BEAT the index over the next 4 weeks.",
    "bear": "the BEAR analyst. Make the strongest honest case that the stock will LAG the index over the next 4 weeks.",
    "skeptic": (
        "the SKEPTIC. You do not take a side on direction. Attack evidence quality: stale or single-source news, "
        "hype, headlines that are opinion rather than fact, and anything that does not actually bear on the next 4 weeks."
    ),
}

COMMON_RULES = """Rules:
- Use ONLY the numbered facts provided. Every argument cites fact ids in "fact_ids".
- Use numbers exactly as they appear in the cited facts. No other numbers.
- 2 to 4 arguments, each under 35 words, plain English for a first-time investor.
- Education, not advice: never say buy, sell or hold."""


class Argument(BaseModel):
    """One debate argument and the fact ids it cites."""
    text: str
    fact_ids: list[str]


class AgentTurn(BaseModel):
    """Structured output of one analyst's turn."""
    arguments: list[Argument] = Field(default_factory=list)


class Rebuttals(BaseModel):
    """Structured output of the single rebuttal round, one list per role."""
    bull: list[Argument] = Field(default_factory=list)
    bear: list[Argument] = Field(default_factory=list)
    skeptic: list[Argument] = Field(default_factory=list)


class JudgeVerdict(BaseModel):
    """Structured output of one independent judge."""
    key_points: list[Argument] = Field(default_factory=list)
    adjustment_pp: float = 0.0
    verdict: str = ""
    what_would_change: list[str] = Field(default_factory=list)


@dataclass
class DebateResult:
    """Validated openings, rebuttals and judges' verdicts, plus rejected arguments and warnings."""
    openings: dict[str, list[Claim]] = field(default_factory=dict)
    rebuttals: dict[str, list[Claim]] = field(default_factory=dict)
    judges: list[dict] = field(default_factory=list)
    rejected: list[Claim] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _facts_block(facts: list[Fact], evidence: dict[str, Evidence]) -> str:
    lines = []
    for f in facts:
        ev = evidence[f.evidence_id]
        origin = "market data" if ev.kind == "price" else f"news, {ev.source_name}, {(ev.published_at or '')[:10]}"
        lines.append(f"[{f.id}] ({origin}) {f.statement}")
    return "\n".join(lines)


def _context(stock: Stock, facts_block: str, anchor: dict) -> str:
    return (
        f"Company: {stock.name} ({stock.ticker}), sector {stock.sector}.\n"
        f"Question: will {stock.name} beat the {INDEX_NAME} over the next 20 trading days (about 4 weeks)?\n"
        f"Quantitative anchor: {anchor['p']:.0%} (model '{anchor['model']}', chosen by a 10-year walk-forward backtest "
        f"in which no price-based model beat a 50% coin flip at this horizon).\n\nFacts:\n{facts_block}"
    )


def _validate(args: list[Argument], facts: dict[str, Fact], evidence: dict[str, Evidence], rejected: list[Claim]) -> list[Claim]:
    valid, bad = validate_claims([Claim(text=a.text, fact_ids=a.fact_ids) for a in args], facts, evidence)
    rejected += bad
    return valid


def _parallel(fn: Callable[[_In], _Out], items: list[_In]) -> list[_Out]:
    """Run `fn` over `items` concurrently, preserving order."""
    with ThreadPoolExecutor(max_workers=len(items)) as pool:
        return list(pool.map(fn, items))


def run_debate(stock: Stock, facts: list[Fact], evidence: dict[str, Evidence], anchor: dict, n_judges: int = 2) -> DebateResult:
    """Run independent openings, one rebuttal round and independent judges over verified facts only."""
    out = DebateResult()
    facts_by_id = {f.id: f for f in facts}
    ctx = _context(stock, _facts_block(facts, evidence), anchor)

    def opening(role: str) -> AgentTurn:
        """Ask one role for its independent opening arguments."""
        return generate_json(f"{ctx}\n\nWrite your opening arguments.", AgentTurn,
                             f"You are {ROLES[role]}\n{COMMON_RULES}", temperature=0.4)

    try:
        openings = dict(zip(ROLES, _parallel(opening, list(ROLES)), strict=True))
    except LLMError as exc:
        out.warnings.append(f"Debate unavailable: {exc}")
        return out
    for role, turn in openings.items():
        out.openings[role] = _validate(turn.arguments, facts_by_id, evidence, out.rejected)

    def transcript(exclude: str | None = None) -> str:
        """Render the validated openings as text, optionally excluding one role."""
        parts = []
        for role, claims in out.openings.items():
            if role != exclude:
                parts.append(f"{role.upper()} said:\n" + "\n".join(f"- {c.text} {c.fact_ids}" for c in claims))
        return "\n\n".join(parts)

    # One call writes all three rebuttals (saves 2 of the scarce free-tier calls); openings stayed independent.
    roles_text = "\n".join(f"- {r}: {desc}" for r, desc in ROLES.items())
    try:
        reb = generate_json(
            f"{ctx}\n\nOpening arguments:\n{transcript()}\n\n"
            "Now write the rebuttal round. For EACH role, write 1 to 2 rebuttals that answer the strongest points "
            "of the OTHER roles, staying in that role's perspective and citing facts.",
            Rebuttals, f"You write the rebuttals for three analysts:\n{roles_text}\n{COMMON_RULES}", temperature=0.4)
        for role in ROLES:
            out.rebuttals[role] = _validate(getattr(reb, role), facts_by_id, evidence, out.rejected)
    except LLMError as exc:
        out.warnings.append(f"Rebuttal round skipped: {exc}")

    full = transcript() + "\n\n" + "\n\n".join(
        f"{r.upper()} rebuttal:\n" + "\n".join(f"- {c.text} {c.fact_ids}" for c in cl) for r, cl in out.rebuttals.items()
    )
    judge_system = (
        "You are an impartial JUDGE of an equity research debate.\n" + COMMON_RULES + "\n"
        "- key_points: the 2 to 4 arguments that should matter most, each citing fact ids.\n"
        "- adjustment_pp: how many percentage points to move the quantitative anchor, between -10 and +10. "
        "Use 0 unless the cited evidence clearly bears on the next 4 weeks. Weak or hype-driven evidence means 0.\n"
        "- verdict: one plain-English sentence WITHOUT any digits.\n"
        "- what_would_change: 2 or 3 concrete future events that would change this view (no digits)."
    )

    def judge(i: int) -> JudgeVerdict:
        """Ask one independent judge for key points, a capped adjustment and what would change the view."""
        return generate_json(f"{ctx}\n\nDebate transcript:\n{full}\n\nGive your judgement.", JudgeVerdict,
                             judge_system, temperature=0.7)

    try:
        verdicts = _parallel(judge, list(range(n_judges)))
    except LLMError as exc:
        out.warnings.append(f"Judges unavailable: {exc}")
        return out
    for v in verdicts:
        out.judges.append({
            "key_points": _validate(v.key_points, facts_by_id, evidence, out.rejected),
            "adjustment_pp": max(-10.0, min(10.0, float(v.adjustment_pp))),
            # Free text from the judge carries no citation, so it may not carry numbers either.
            "verdict": v.verdict if not re.search(r"\d", v.verdict) else "",
            "what_would_change": [w for w in v.what_would_change if not re.search(r"\d", w)][:3],
        })
    return out
