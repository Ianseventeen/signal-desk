"""Evidence is the only thing claims may rest on. Every item has a stable ID that claims cite."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Evidence:
    """A citable source item: computed price data (P*), fetched news (N*) or a feed item (U*)."""
    id: str  # "P1" for price data computed by us, "N1" for news
    kind: str  # "price" | "news"
    source_name: str
    text: str
    url: str | None = None
    published_at: str | None = None
    title: str = ""


@dataclass(frozen=True)
class Fact:
    """A single fact extracted from one evidence item, with a verbatim quote from that item."""

    id: str
    evidence_id: str
    statement: str
    quote: str
    sentiment: str = "neutral"  # positive | negative | neutral


@dataclass
class Claim:
    """A statement shown to the user, the facts it cites and, once validated, its resolved citations."""
    text: str
    fact_ids: list[str]
    stance: str = "neutral"  # positive | negative | neutral
    rejection_reason: str | None = None
    citations: list[tuple[Fact, Evidence]] = field(default_factory=list)


def number_ids(prefix: str, count: int) -> list[str]:
    """Return sequential ids such as P1..Pn."""
    return [f"{prefix}{i}" for i in range(1, count + 1)]
