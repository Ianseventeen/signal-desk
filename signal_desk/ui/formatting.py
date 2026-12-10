"""Pure formatting helpers. External and model text is always escaped before it reaches the page."""

from __future__ import annotations

import re
import urllib.parse
from datetime import datetime

from signal_desk.evidence import Claim, Evidence

_MD = re.compile(r"([\\`*_{}\[\]()#+\-.!|>~<$])")

def md_escape(text: str) -> str:
    """External and model text is shown literally: it must not be able to inject links or formatting."""
    return _MD.sub(r"\\\1", text or "")

def short_date(iso: str | None) -> str:
    """Format an ISO date as '10 Dec 2026' (or 'n/a')."""
    if not iso:
        return "n/a"
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d %b %Y")
    except ValueError:
        return iso[:10]

def safe_url(url: str | None) -> str | None:
    """Only http(s) links, percent-encoded so a crafted URL cannot break out of the markdown link."""
    if not url or not url.lower().startswith(("http://", "https://")):
        return None
    return urllib.parse.quote(url, safe=":/?&=#%~+.,-_")

def citation_chip(ev: Evidence) -> str:
    """Markdown link 'N3 · Source · date' to the evidence, escaped and limited to http(s)."""
    label = f"{ev.id} · {md_escape(ev.source_name)} · {short_date(ev.published_at)}"
    url = safe_url(ev.url)
    return f"[{label}]({url})" if url else label

def chips(claim: Claim) -> str:
    """All citation chips of a claim, space-separated."""
    return " ".join(citation_chip(ev) for _, ev in claim.citations)
