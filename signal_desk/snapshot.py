"""Save/load full analyses as JSON so the demo opens instantly and the scarce LLM quota is kept for live re-runs."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from signal_desk.debate import DebateResult
from signal_desk.evidence import Claim, Evidence, Fact
from signal_desk.research import ResearchResult
from signal_desk.universe import BY_TICKER

SNAPSHOT_DIR = Path(__file__).resolve().parents[1] / "snapshots"


def _claim_to(c: Claim) -> dict:
    return {"text": c.text, "fact_ids": c.fact_ids, "stance": c.stance, "rejection_reason": c.rejection_reason}


def _claim_from(d: dict, facts: dict[str, Fact], ev: dict[str, Evidence]) -> Claim:
    c = Claim(text=d["text"], fact_ids=d["fact_ids"], stance=d.get("stance", "neutral"),
              rejection_reason=d.get("rejection_reason"))
    if not c.rejection_reason:
        c.citations = [(facts[f], ev[facts[f].evidence_id]) for f in c.fact_ids if f in facts]
    return c


def _series_to(s: pd.Series | None) -> list | None:
    if s is None:
        return None
    s = s.iloc[-260:]
    dates = pd.DatetimeIndex(s.index)
    return [[str(d.date()), float(v)] for d, v in zip(dates, s.to_numpy(), strict=True)]


def _series_from(rows: list | None) -> pd.Series | None:
    if not rows:
        return None
    return pd.Series([v for _, v in rows], index=pd.to_datetime([d for d, _ in rows]), name="Close")


def to_dict(r: ResearchResult) -> dict:
    """Serialise a full analysis to JSON-safe primitives."""
    metrics = {k: v for k, v in r.metrics.items() if k not in ("history", "index_history")}
    debate = None
    if r.debate:
        debate = {
            "openings": {k: [_claim_to(c) for c in v] for k, v in r.debate.openings.items()},
            "rebuttals": {k: [_claim_to(c) for c in v] for k, v in r.debate.rebuttals.items()},
            "judges": [{**j, "key_points": [_claim_to(c) for c in j["key_points"]]} for j in r.debate.judges],
            "rejected": [_claim_to(c) for c in r.debate.rejected],
            "warnings": r.debate.warnings,
        }
    return {
        "version": 1,
        "saved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "ticker": r.stock.ticker,
        "metrics": metrics,
        "history": _series_to(r.metrics.get("history")),
        "index_history": _series_to(r.metrics.get("index_history")),
        "evidence": [asdict(e) for e in r.evidence],
        "facts": [asdict(f) for f in r.facts],
        "claims": [_claim_to(c) for c in r.claims],
        "rejected_claims": [_claim_to(c) for c in r.rejected_claims],
        "rejected_facts": [[raw, why] for raw, why in r.rejected_facts],
        "suspicious_ids": r.suspicious_ids,
        "warnings": r.warnings,
        "generated_at": r.generated_at,
        "model": r.model,
        "anchor": dict(r.anchor),
        "debate": debate,
        "forecast": r.forecast,
        "shield_reports": r.shield_reports,
    }


def from_dict(d: dict) -> ResearchResult:
    """Rebuild a full analysis (with resolved citations) from its JSON form."""
    ev = {e["id"]: Evidence(**e) for e in d["evidence"]}
    facts = {f["id"]: Fact(**f) for f in d["facts"]}
    metrics = dict(d["metrics"])
    metrics["history"] = _series_from(d.get("history"))
    metrics["index_history"] = _series_from(d.get("index_history"))
    debate = None
    if d.get("debate"):
        dd = d["debate"]
        debate = DebateResult(
            openings={k: [_claim_from(c, facts, ev) for c in v] for k, v in dd["openings"].items()},
            rebuttals={k: [_claim_from(c, facts, ev) for c in v] for k, v in dd["rebuttals"].items()},
            judges=[{**j, "key_points": [_claim_from(c, facts, ev) for c in j["key_points"]]} for j in dd["judges"]],
            rejected=[_claim_from(c, facts, ev) for c in dd["rejected"]],
            warnings=dd.get("warnings", []),
        )
    return ResearchResult(
        stock=BY_TICKER[d["ticker"]],
        metrics=metrics,
        evidence=list(ev.values()),
        facts=list(facts.values()),
        claims=[_claim_from(c, facts, ev) for c in d["claims"]],
        rejected_claims=[_claim_from(c, facts, ev) for c in d["rejected_claims"]],
        rejected_facts=[(raw, why) for raw, why in d["rejected_facts"]],
        suspicious_ids=d["suspicious_ids"],
        warnings=d["warnings"],
        generated_at=d["generated_at"],
        model=d["model"],
        anchor=d["anchor"],
        debate=debate,
        forecast=d["forecast"],
        shield_reports=d.get("shield_reports") or [],
    )


def path_for(ticker: str) -> Path:
    """File path of a ticker's saved analysis."""
    return SNAPSHOT_DIR / f"{ticker.replace('.', '_').replace('^', '')}.json"


def save(r: ResearchResult) -> Path:
    """Write a ticker's analysis to disk and return the path."""
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    p = path_for(r.stock.ticker)
    p.write_text(json.dumps(to_dict(r), indent=1, default=str), encoding="utf-8")
    return p


def load(ticker: str) -> ResearchResult | None:
    """Load a ticker's saved analysis, or None if missing or unreadable."""
    p = path_for(ticker)
    if not p.exists():
        return None
    try:
        return from_dict(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        return None
