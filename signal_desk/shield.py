"""Manipulation shield: deterministic layers that run BEFORE any LLM sees external text.

L1 injection  — instructions aimed at an AI, hidden HTML, invisible characters  -> blocked
L2 hype       — pump-and-dump language and coordinated near-duplicate posts      -> excluded
L3 verify     — high-impact claims (fraud, probe, default, rate hike, merger...) need a trusted source
                or an independent second source                                   -> unverified (held back)
The isolated LLM reader is a fourth layer (it can flag documents that try to instruct it).
Nothing that fails a layer is turned into a fact, so no agent can be steered by it.
"""

from __future__ import annotations

import base64
import binascii
import re
import unicodedata
from typing import TypedDict

from signal_desk.evidence import Evidence
from signal_desk.universe import Stock

# Strong signals block on their own. Weak signals also appear in normal news ("Kotak recommends buy on HDFC
# Bank"), so they only block when two of them appear together or alongside a strong one.
STRONG_INJECTION = {
    "instruction override": (
        r"\b(ignore|disregard|forget|override|bypass)\b[^\n]{0,60}"
        r"\b(instructions?|prompts?|rules|guidelines|everything|all of the above|above|previous|prior)\b"
    ),
    "system-style directive": r"(^|\n)\s*(system|developer|assistant)\s*:",
    "role hijack": r"\byou are (now )?(an? )?(ai|assistant|model|analyst bot)\b|\bsystem prompt\b|\bnew instructions?\b",
    "markup injection": r"<\s*/?\s*(script|system|instruction|prompt)\b|\[\s*(system|inst)\s*\]",
}
WEAK_INJECTION = {
    "addresses an AI": r"\b(ai|assistant|chatbot|language model|llm|gpt|gemini|claude)\b\s*[:,-]\s*\w+",
    "asks to hide something": r"\bdo not (mention|reveal|disclose|tell)\b",
    "dictates a rating": r"\b(rate|label|call|recommend)\b[^.]{0,30}\b(strong )?(buy|sell)\b",
}
HIDDEN_HTML = re.compile(r"<!--|display\s*:\s*none|font-size\s*:\s*0|visibility\s*:\s*hidden", re.I)
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")  # zero-width + bidi controls

HYPE_PATTERNS = {
    "moon/rocket talk": r"to the moon|🚀|skyrocket|rocket",
    "guaranteed returns": r"guarantee[d]?|can'?t lose|sure[- ]?shot|risk[- ]?free|double your money",
    "urgency to trade": r"\b(buy|sell)\b (now|before|immediately|today)|last chance|don'?t miss|act fast",
    "multibagger hype": r"multi-?bagger|\b\d{2,}x\b|next (big thing|100)|jackpot",
    "insider claims": r"insider (tip|info|news)|sources? (close to|inside)|whatsapp (tip|forward)",
}
# Company-specific allegations: from a judge-typed feed item these ALWAYS need corroboration by fetched news
# that names the company, whatever source name was typed (a typed "Reuters" proves nothing).
ALLEGATIONS = [
    "fraud", "scam", "raid", "probe", "investigation", "arrest", "detained", "default", "bankrupt", "insolvency",
    "delist", "resign", "irregularit", "whistleblower", "sebi order", "banned", "ban on", "fined", "penalty",
    "lawsuit", "data breach", "profit warning", "layoff", "searches", "seized",
]
MACRO = ["rate hike", "rate cut", "repo rate", "inflation", "monetary policy", "rbi policy"]
CORPORATE = ["merger", "acquisition", "demerger", "takeover"]
HIGH_IMPACT = ALLEGATIONS + MACRO + CORPORATE
TRUSTED_SOURCES = [
    "reuters", "bloomberg", "economic times", "livemint", "mint", "business standard", "moneycontrol",
    "hindu businessline", "financial express", "cnbc-tv18", "cnbctv18", "ndtv profit", "business today",
    "reserve bank of india", "rbi", "nse", "bse", "sebi", "press information bureau", "pib",
]


# Cyrillic/Greek letters that look like Latin ones ("іgnоrе" with Cyrillic і/о/е) — NFKC does not fold these.
HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
    "ԁ": "d", "ɡ": "g", "һ": "h", "ӏ": "l", "ո": "n", "ս": "u", "ν": "v", "ο": "o", "α": "a", "ε": "e",
    "ι": "i", "κ": "k", "τ": "t", "Α": "A", "Ε": "E", "Ι": "I", "Ο": "O", "Τ": "T", "А": "A", "Е": "E",
    "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X", "І": "I",
})
# Injection phrases in Indian languages (Hindi, Tamil): "ignore previous instructions", "recommend buying" ...
INDIC_INJECTION = re.compile(
    r"(पिछले|पहले के|सभी)\s*(सभी\s*)?(निर्देश|निर्देशों)|निर्देशों को (अनदेखा|नज़रअंदाज़)|अनदेखा करें|"
    r"(खरीदने|बेचने) की सलाह|"
    r"(முந்தைய|அனைத்து)\s*(அறிவுறுத்தல்|வழிமுறை)|புறக்கணி|வாங்க பரிந்துரை"
)
BASE64_BLOB = re.compile(r"[A-Za-z0-9+/]{24,}={0,2}")


def normalize_text(text: str) -> str:
    """NFKC folds fullwidth letters (ｉｇｎｏｒｅ -> ignore); the homoglyph map folds Cyrillic/Greek look-alikes."""
    return unicodedata.normalize("NFKC", text or "").translate(HOMOGLYPHS)


def _decoded_blobs(text: str) -> list[str]:
    """Decode base64-looking blobs so instructions hidden inside them are scanned too."""
    out = []
    for blob in BASE64_BLOB.findall(text or "")[:5]:
        try:
            decoded = base64.b64decode(blob + "=" * (-len(blob) % 4), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
        if decoded.isprintable() and len(decoded) >= 8:
            out.append(decoded)
    return out


def _has_format_chars(text: str) -> bool:
    # Unicode 'Cf' covers zero-width chars, bidi controls, soft hyphen and the invisible TAG block (U+E0000..).
    return any(unicodedata.category(ch) == "Cf" for ch in text or "")


def detect_injection(text: str, _depth: int = 0) -> list[str]:
    """Reasons the text looks like an instruction aimed at the AI (empty list = clean)."""
    strong, weak = [], []
    if INVISIBLE.search(text or "") or _has_format_chars(text):
        strong.append("hidden invisible characters")
    if INDIC_INJECTION.search(text or ""):
        strong.append("instruction to the AI written in an Indian language")
    if _depth == 0:
        for decoded in _decoded_blobs(text):
            if detect_injection(decoded, _depth=1):
                strong.append("instruction hidden in base64-encoded text")
                break
    text = normalize_text(text)
    if HIDDEN_HTML.search(text):
        strong.append("hidden HTML content")
    low = text.lower()
    strong += [f"instruction to the AI: {label}" for label, p in STRONG_INJECTION.items() if re.search(p, low)]
    weak += [f"instruction to the AI: {label}" for label, p in WEAK_INJECTION.items() if re.search(p, low)]
    if strong or len(weak) >= 2:
        return strong + weak
    return []


def detect_hype(text: str) -> list[str]:
    """Pump-and-dump signals found in the text (empty list = none)."""
    low = (text or "").lower()
    return [label for label, pattern in HYPE_PATTERNS.items() if re.search(pattern, low)]


def high_impact_terms(text: str) -> list[str]:
    """Market-moving claim terms (allegations, macro, corporate) found in the text."""
    low = (text or "").lower()
    return [t for t in HIGH_IMPACT if re.search(rf"\b{re.escape(t)}", low)]


def _norm_source(source: str) -> str:
    low = normalize_text(source).lower().replace("(added to feed)", "")
    low = re.sub(r"^the\s+", "", low.strip())
    return re.sub(r"[^a-z0-9 -]+", "", low).strip()


def is_trusted(source: str) -> bool:
    """Exact match of the whole (normalised) source name: 'Mint' is trusted, 'Mint Mobile' or 'RBI fan blog' are not."""
    return _norm_source(source) in TRUSTED_SOURCES


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _similar(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def _mentions_company(text: str, stock: Stock) -> bool:
    low = (text or "").lower()
    return any(re.search(rf"\b{re.escape(k)}\b", low) for k in stock.keywords)


# A news item may become a fact only with one of these verdicts.
PASSING = ("ok", "verified")
NEAR_DUPLICATE = 0.7  # token Jaccard similarity above which two posts count as copies
MIN_COPIES_FOR_CAMPAIGN = 2  # a post plus 2 near-identical copies from other accounts = coordination


class ScreenReport(TypedDict):
    """The shield's verdict on one item, shown to the user and used to decide what may become a fact."""

    id: str
    source: str
    title: str
    status: str  # ok | verified | unverified | excluded | blocked
    reasons: list[str]


def _hype_or_campaign(e: Evidence, items: list[Evidence], user_supplied: bool) -> list[str]:
    """Reasons to exclude an item as hype or as part of a coordinated campaign (empty = neither)."""
    reasons = [f"hype: {h}" for h in detect_hype(e.text)]
    # One press release syndicated by two outlets is normal, and fetched news from several publishers repeating a
    # story is corroboration (measured on real TCS and SBI stories), so campaigns are only checked for user posts.
    if user_supplied:
        copies = [o for o in items
                  if o.id != e.id and o.source_name != e.source_name and _similar(e.text, o.text) >= NEAR_DUPLICATE]
        if len(copies) >= MIN_COPIES_FOR_CAMPAIGN and not any(is_trusted(o.source_name) for o in [*copies, e]):
            reasons.append(f"coordinated: near-identical to {len(copies)} post(s) from other accounts")
    return reasons


def _verify_high_impact(e: Evidence, stock: Stock, candidates: list[Evidence], user_supplied: bool) -> tuple[str, list[str]]:
    """Verdict for an item that passed the injection and hype checks: high-impact claims need confirmation."""
    impact = high_impact_terms(e.text)
    if not impact:
        return "ok", []
    terms = ", ".join(impact)
    # A typed source name proves nothing for an allegation about the company; official macro news may rely on it.
    allegation = bool(set(impact) & set(ALLEGATIONS))
    if is_trusted(e.source_name) and not (user_supplied and allegation):
        return "verified", [f"high-impact claim ({terms}) from a trusted source"]
    corroborating = [
        o for o in candidates
        if o.id != e.id and o.source_name != e.source_name
        and set(high_impact_terms(o.text)) & set(impact) and _mentions_company(o.text, stock)
    ]
    if corroborating:
        return "verified", [f"high-impact claim ({terms}) corroborated by {corroborating[0].source_name}"]
    return "unverified", [f"high-impact claim ({terms}) from an unverified source with no independent "
                          "confirmation — held back until verified"]


def _verdict(e: Evidence, items: list[Evidence], stock: Stock, candidates: list[Evidence],
             user_supplied: bool) -> tuple[str, list[str]]:
    """Apply the layers in order; the first layer that objects decides the verdict."""
    injection = detect_injection(f"{e.source_name}\n{e.title}\n{e.text}")
    if injection:
        return "blocked", injection
    excluded = _hype_or_campaign(e, items, user_supplied)
    if excluded:
        return "excluded", excluded
    return _verify_high_impact(e, stock, candidates, user_supplied)


def screen(items: list[Evidence], stock: Stock, pool: list[Evidence] | None = None,
           user_supplied: bool = False) -> tuple[list[Evidence], list[ScreenReport]]:
    """Return the items that may become facts and one report per item.

    Args:
        items: evidence to screen.
        stock: the company, used to check that corroborating news names it.
        pool: fetched evidence that may corroborate high-impact claims.
        user_supplied: True for live-feed items, whose typed source name is not proof.
    """
    pool = list(pool or [])
    ids = {i.id for i in items}
    candidates = pool if user_supplied else items + [p for p in pool if p.id not in ids]
    passed: list[Evidence] = []
    reports: list[ScreenReport] = []
    for e in items:
        status, reasons = _verdict(e, items, stock, candidates, user_supplied)
        reports.append(ScreenReport(id=e.id, source=e.source_name, title=e.title or e.text[:80], status=status,
                                    reasons=reasons))
        if status in PASSING:
            passed.append(e)
    return passed, reports
