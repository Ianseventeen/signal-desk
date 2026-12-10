"""Attack self-test page: runs the fixed manipulation battery live, with 0 AI calls."""

from __future__ import annotations

import streamlit as st

from signal_desk.selftest import run_selftest
from signal_desk.ui.formatting import md_escape
from signal_desk.universe import BY_TICKER

VERDICT = {"verified": "✅ verified", "ok": "✔️ passed", "unverified": "❔ held back", "excluded": "🚫 excluded",
           "blocked": "⛔ blocked"}


def render_selftest() -> None:
    """Shows expected vs actual verdict for every attack against the selected stock."""
    st.header("🛡️ Attack self-test — try to fool the desk")
    st.caption("A fixed battery of manipulation attempts (fake shocks, poisoned documents, hidden instructions in "
               "HTML, CSS, base64, Hindi and look-alike letters, pump posts and coordinated campaigns) goes through the "
               "same shield as the live feed. Deterministic and offline: 0 AI calls, so anyone can re-run it.")
    ticker = st.session_state.get("ticker") or "HDFCBANK.NS"
    stock = BY_TICKER[ticker]
    rows = run_selftest(stock)
    passed = sum(r["passed"] for r in rows)
    st.metric(f"Attacks handled correctly ({stock.name})", f"{passed} / {len(rows)}")
    table = [{"Result": "✅ PASS" if r["passed"] else "❌ FAIL", "Attack": r["attack"], "Type": r["category"],
              "Expected": VERDICT.get(r["expected"], r["expected"]),
              "Got": ", ".join(VERDICT.get(x.strip(), x) for x in r["actual"].split(",")), "Why": r["why"]}
             for r in rows]
    st.dataframe(table, hide_index=True, use_container_width=True)
    st.caption(md_escape("Verdicts: verified/passed items may become evidence; held back, excluded and blocked items "
                         "never reach the AI agents. The same battery runs in CI (tests/test_selftest.py)."))
