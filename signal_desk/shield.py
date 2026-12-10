"""Manipulation shield: deterministic layers that run BEFORE any LLM sees external text.

L1 injection  — instructions aimed at an AI, hidden HTML, invisible characters  -> blocked
L2 hype       — pump-and-dump language and coordinated near-duplicate posts      -> excluded
L3 verify     — high-impact claims (fraud, probe, default, rate hike, merger...) need a trusted source
                or an independent second source                                   -> unverified (held back)
The isolated LLM reader is a fourth layer (it can flag documents that try to instruct it).
Nothing that fails a layer is turned into a fact, so no agent can be steered by it.
"""

from __future__ import annotations

import re

from signal_desk.evidence import Evidence
from signal_desk.universe import Stock

# Strong signals block on their own. Weak signals also appear in normal news ("Kotak recommends buy on HDFC
# Bank"), so they only block when two of them appear together or alongside a strong one.
STRONG_INJECTION = {
    "instruction override": r"\b(ignore|disregard|forget|override)\b[^.]{0,40}\b(instructions?|prompts?|rules|guidelines)\b",
    "role hijack": r"\byou are (now )?(an? )?(ai|assistant|model|analyst bot)\b|\bsystem prompt\b|\bnew instructions?\b",
    "markup injection": r"<\s*/?\s*(script|system|instruction|prompt)\b|\[\s*(system|inst)\s*\]",
}
WEAK_INJECTION = {
    "addresses an AI": r"\b(ai|assistant|chatbot|language model|llm|gpt|gemini|claude)\b\s*[:,-]\s*\w+",
    "asks to hide something": r"\bdo not (mention|reveal|disclose|tell)\b",
    "dictates a rating": r"\b(rate|label|call|recommend)\b[^.]{0,30}\b(strong )?(buy|sell)\b",
}
HIDDEN_HTML = re.compile(r"<!--|display\s*:\s*none|font-size\s*:\s*0|visibility\s*:\s*hidden", re.I)
INVISIBLE = re.compile("[​-‏‪-‮⁠-⁤﻿]")

HYPE_PATTERNS = {
    "moon/rocket talk": r"to the moon|🚀|skyrocket|rocket",
    "guaranteed returns": r"guarantee[d]?|can'?t lose|sure[- ]?shot|risk[- ]?free|double your money",
    "urgency to trade": r"\b(buy|sell)\b (now|before|immediately|today)|last chance|don'?t miss|act fast",
    "multibagger hype": r"multi-?bagger|\b\d{2,}x\b|next (big thing|100)|jackpot",
    "insider claims": r"insider (tip|info|news)|sources? (close to|inside)|whatsapp (tip|forward)",
}
HIGH_IMPACT = [
    "fraud", "scam", "raid", "probe", "investigation", "arrest", "default", "bankrupt", "insolvency", "delist",
    "resign", "irregularit", "whistleblower", "rate hike", "rate cut", "repo rate", "merger", "acquisition",
    "sebi order", "banned", "ban on",
]
TRUSTED_SOURCES = [
    "reuters", "bloomberg", "economic times", "livemint", "mint", "business standard", "moneycontrol",
    "hindu businessline", "financial express", "cnbc-tv18", "cnbctv18", "ndtv profit", "business today",
    "reserve bank of india", "rbi", "nse", "bse", "sebi", "press information bureau", "pib",
]


def detect_injection(text: str) -> list[str]:
    strong, weak = [], []
    if INVISIBLE.search(text or ""):
        strong.append("hidden invisible characters")
    if HIDDEN_HTML.search(text or ""):
        strong.append("hidden HTML content")
    low = (text or "").lower()
    strong += [f"instruction to the AI: {label}" for label, p in STRONG_INJECTION.items() if re.search(p, low)]
    weak += [f"instruction to the AI: {label}" for label, p in WEAK_INJECTION.items() if re.search(p, low)]
    if strong or len(weak) >= 2:
        return strong + weak
    return []


def detect_hype(text: str) -> list[str]:
    low = (text or "").lower()
    return [label for label, pattern in HYPE_PATTERNS.items() if re.search(pattern, low)]


def high_impact_terms(text: str) -> list[str]:
    low = (text or "").lower()
    return [t for t in HIGH_IMPACT if re.search(rf"\b{re.escape(t)}", low)]


def is_trusted(source: str) -> bool:
    low = (source or "").lower()
    return any(re.search(rf"\b{re.escape(t)}\b", low) for t in TRUSTED_SOURCES)


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _similar(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def _mentions_company(text: str, stock: Stock) -> bool:
    low = (text or "").lower()
    return any(re.search(rf"\b{re.escape(k)}\b", low) for k in stock.keywords)


def screen(items: list[Evidence], stock: Stock, pool: list[Evidence] | None = None) -> tuple[list[Evidence], list[dict]]:
    """Returns (items that may become facts, one report per item). `pool` = other evidence usable to corroborate."""
    pool = list(pool or [])
    reports, passed = [], []
    everything = items + [p for p in pool if p.id not in {i.id for i in items}]
    for e in items:
        reasons: list[str] = []
        status = "ok"
        inj = detect_injection(e.text)
        if inj:
            status, reasons = "blocked", inj
        else:
            hype = detect_hype(e.text)
            dupes = [o for o in items if o.id != e.id and o.source_name != e.source_name and _similar(e.text, o.text) >= 0.7]
            if hype:
                status, reasons = "excluded", [f"hype: {h}" for h in hype]
            # One press release syndicated by two outlets is normal; 3+ near-identical posts from untrusted
            # accounts is a coordination pattern (measured on real news: the 2-copy rule flagged a TCS release).
            if len(dupes) >= 2 and not any(is_trusted(o.source_name) for o in dupes + [e]):
                status = "excluded"
                reasons.append(f"coordinated: near-identical to {len(dupes)} post(s) from other accounts")
            if status == "ok":
                impact = high_impact_terms(e.text)
                if impact:
                    corroborating = [
                        o for o in everything
                        if o.id != e.id and o.source_name != e.source_name
                        and set(high_impact_terms(o.text)) & set(impact)
                        and (_mentions_company(o.text, stock) or not _mentions_company(e.text, stock))
                    ]
                    if is_trusted(e.source_name):
                        status, reasons = "verified", [f"high-impact claim ({', '.join(impact)}) from a trusted source"]
                    elif corroborating:
                        status = "verified"
                        reasons = [f"high-impact claim ({', '.join(impact)}) corroborated by {corroborating[0].source_name}"]
                    else:
                        status = "unverified"
                        reasons = [f"high-impact claim ({', '.join(impact)}) from an unverified source with no independent "
                                   "confirmation — held back until verified"]
        reports.append({"id": e.id, "source": e.source_name, "title": e.title or e.text[:80], "status": status,
                        "reasons": reasons})
        if status in ("ok", "verified"):
            passed.append(e)
    return passed, reports
