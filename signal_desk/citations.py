"""Citation enforcement. Unsourced = hallucination, so anything that fails here is never shown as a claim.

Two gates:
1. Facts (from the isolated reader) must quote their evidence verbatim.
2. Claims (from the researcher) must cite existing facts, and every number in a claim must appear in the
   facts it cites.
"""

from __future__ import annotations

import re

from signal_desk.evidence import Claim, Evidence, Fact

MIN_QUOTE_CHARS = 8
# Horizon/label numbers that appear in wording ("4 weeks", "52-week", "NIFTY 50") rather than as data.
NEUTRAL_NUMBERS = {1.0, 4.0, 12.0, 50.0, 52.0}
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def normalize(text: str) -> str:
    """Lower-case text and fold whitespace and curly quotes so quotes match their source."""
    return re.sub(r"\s+", " ", (text or "").translate(_QUOTES)).strip().lower()


def numbers_in(text: str) -> list[float]:
    """Extract every number in the text as floats (thousand separators removed)."""
    out = []
    for tok in _NUM.findall(text or ""):
        try:
            out.append(float(tok.replace(",", "")))
        except ValueError:
            continue
    return out


def _supported(x: float, pool: list[float]) -> bool:
    if x in NEUTRAL_NUMBERS:
        return True
    for y in pool:
        if abs(x - y) <= 0.051:  # same value at 1-2 decimals
            return True
        if float(x).is_integer() and abs(x - y) < 1.0 and round(y) == x:  # honest rounding: 301.2 -> 301
            return True
        if abs(x - round(y, 1)) < 1e-9:  # 6.54 -> 6.5
            return True
    return False


MAX_STATEMENT_CHARS = 300


def _statement_is_safe(statement: str, source_text: str) -> bool:
    from signal_desk.shield import detect_injection

    if not statement.strip() or len(statement) > MAX_STATEMENT_CHARS or detect_injection(statement):
        return False
    pool = numbers_in(source_text)  # numbers may come from the same document, never from nowhere
    return all(_supported(x, pool) for x in numbers_in(statement))


def validate_facts(raw_facts: list[dict], evidence: dict[str, Evidence]) -> tuple[list[Fact], list[tuple[dict, str]]]:
    """Keep reader facts whose quote is verbatim in their evidence and whose statement is safe; reject the rest with a reason."""
    facts: list[Fact] = []
    rejected: list[tuple[dict, str]] = []
    for raw in raw_facts:
        ev = evidence.get(str(raw.get("evidence_id", "")))
        quote = str(raw.get("quote", ""))
        if ev is None:
            rejected.append((raw, "unknown_evidence"))
        elif len(quote.strip()) < MIN_QUOTE_CHARS or normalize(quote) not in normalize(ev.text):
            rejected.append((raw, "quote_not_in_source"))
        elif not _statement_is_safe(str(raw.get("statement", "")), ev.text):
            # The reader saw untrusted text; its paraphrase reaches other agents, so it gets the same gates.
            rejected.append((raw, "unsafe_statement"))
        else:
            facts.append(
                Fact(
                    id=f"F{len(facts) + 1}",
                    evidence_id=ev.id,
                    statement=str(raw.get("statement", "")).strip(),
                    quote=quote.strip(),
                    sentiment=str(raw.get("sentiment", "neutral")),
                )
            )
    return facts, rejected


def price_facts(price_evidence: list[Evidence]) -> list[Fact]:
    """Price evidence is computed by our own code, so it is already a trusted fact."""
    return [Fact(id=e.id, evidence_id=e.id, statement=e.text, quote=e.text) for e in price_evidence]


def validate_claims(
    claims: list[Claim], facts: dict[str, Fact], evidence: dict[str, Evidence]
) -> tuple[list[Claim], list[Claim]]:
    """Keep claims that cite existing facts and use only numbers found in those facts' quotes; reject the rest."""
    valid: list[Claim] = []
    rejected: list[Claim] = []
    for claim in claims:
        if not claim.fact_ids:
            claim.rejection_reason = "no_citation"
        elif any(fid not in facts for fid in claim.fact_ids):
            claim.rejection_reason = "unknown_fact"
        else:
            cited = [facts[fid] for fid in claim.fact_ids]
            # Numbers may only come from the cited evidence quotes themselves: never from the reader's own
            # paraphrase, because the reader saw untrusted text and could have invented a figure.
            pool = [n for f in cited for n in numbers_in(f.quote)]
            if any(not _supported(x, pool) for x in numbers_in(claim.text)):
                claim.rejection_reason = "number_not_in_source"
            else:
                claim.citations = [(f, evidence[f.evidence_id]) for f in cited]
        (rejected if claim.rejection_reason else valid).append(claim)
    return valid, rejected
