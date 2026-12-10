"""Signal Desk — Streamlit UI. Run locally with: uv run streamlit run app.py"""

from __future__ import annotations

import re
from datetime import datetime

import streamlit as st

from signal_desk.evidence import Claim, Evidence
from signal_desk.research import ResearchResult, run_research
from signal_desk.universe import BY_TICKER, INDEX_NAME, UNIVERSE

st.set_page_config(page_title="Signal Desk", page_icon="📡", layout="wide")

DISCLAIMER = (
    "**Educational research, not investment advice.** Signal Desk explains what public data says; it does not "
    "tell you to buy, sell or hold. Paper trading only, no returns are promised, and markets carry risk."
)
STANCE = {"positive": ("🟢", "Positive"), "negative": ("🔴", "Risk / negative"), "neutral": ("⚪", "Context")}
_MD = re.compile(r"([\\`*_{}\[\]()#+\-.!|>~<$])")


def md_escape(text: str) -> str:
    """External and model text is shown literally: it must not be able to inject links or formatting."""
    return _MD.sub(r"\\\1", text or "")


def short_date(iso: str | None) -> str:
    if not iso:
        return "n/a"
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d %b %Y")
    except ValueError:
        return iso[:10]


@st.cache_data(ttl=3600, show_spinner=False)
def cached_research(ticker: str, nonce: int = 0) -> ResearchResult:
    return run_research(BY_TICKER[ticker])


def citation_chip(ev: Evidence) -> str:
    label = f"{ev.id} · {md_escape(ev.source_name)} · {short_date(ev.published_at)}"
    return f"[{label}]({ev.url})" if ev.url else label


def render_claim(claim: Claim) -> None:
    icon, _ = STANCE.get(claim.stance, STANCE["neutral"])
    chips = " ".join(citation_chip(ev) for _, ev in claim.citations)
    st.markdown(f"{icon} {md_escape(claim.text)}  \n<small>Sources: {chips}</small>", unsafe_allow_html=True)
    with st.expander("Show the exact source passages", expanded=False):
        for fact, ev in claim.citations:
            kind = "Market data computed by Signal Desk" if ev.kind == "price" else f"News — {ev.source_name}"
            st.caption(f"{ev.id} · {kind} · {short_date(ev.published_at)}")
            st.markdown(f"> {md_escape(fact.quote)}")


def render_metrics(r: ResearchResult) -> None:
    m = r.metrics
    if not m:
        st.error("Price data is unavailable right now. Please try again in a minute.")
        return

    def pct(v):
        return "n/a" if v is None else f"{v:+.2f}%"

    c1, c2, c3 = st.columns(3)
    c1.metric("Last close", f"₹{m['last_close']:,.2f}", help=f"As of {m.get('as_of')}")
    c2.metric("1 week", pct(m.get("ret_1w")))
    c3.metric(
        "4 weeks",
        pct(m.get("ret_4w")),
        delta=None if m.get("excess_4w") is None else f"{m['excess_4w']:+.2f} pts vs {INDEX_NAME}",
    )
    c4, c5, _ = st.columns(3)
    c4.metric("From 52-week high", pct(m.get("pct_from_high")))
    c5.metric("Volatility (yearly)", "n/a" if m.get("vol_annual") is None else f"{m['vol_annual']:.1f}%")
    hist = m.get("history")
    if hist is not None and len(hist):
        import altair as alt

        df = hist.iloc[-252:].rename("close").rename_axis("date").reset_index()
        chart = (
            alt.Chart(df)
            .mark_line(color="#0F766E")
            .encode(
                x=alt.X("date:T", title=None),
                y=alt.Y("close:Q", title="Close (₹)", scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("date:T"), alt.Tooltip("close:Q", format=",.2f")],
            )
            .properties(height=220, title="Last 12 months")
        )
        st.altair_chart(chart, use_container_width=True)


def render_trust_bar(r: ResearchResult) -> None:
    sources = {e.source_name for e in r.evidence if e.kind == "news"}
    cols = st.columns(4)
    cols[0].metric("Verified", len(r.claims), help="Claims shown, each backed by a source passage")
    cols[1].metric("Rejected", len(r.rejected_claims) + len(r.rejected_facts), help="Failed citation checks")
    cols[2].metric("Sources", len(sources), help="Distinct news outlets read")
    cols[3].metric("Blocked", len(r.suspicious_ids), help="Documents that tried to instruct the AI")


# ---------------- layout ----------------

with st.sidebar:
    st.title("📡 Signal Desk")
    st.caption("Find the signal. Ignore the noise.")
    labels = {s.ticker: f"{s.name} ({s.ticker.removesuffix('.NS')})" for s in UNIVERSE}
    ticker = st.selectbox("Choose an NSE stock", list(labels), format_func=labels.get)
    run = st.button("Analyse", type="primary", use_container_width=True)
    refresh = st.button("Refresh with latest data", use_container_width=True)
    st.divider()
    st.markdown(
        "**How it works**\n\n"
        "1. Prices and metrics are computed from market data by code, never by the AI.\n"
        "2. News is read by an isolated reader that treats it as data, never as instructions.\n"
        "3. Every claim must cite a source passage; claims that fail are rejected and counted."
    )
    st.caption("Data: yfinance (prices), Google News & Yahoo Finance (news). Model: Google Gemini.")

st.info(DISCLAIMER, icon="⚠️")

if "nonce" not in st.session_state:
    st.session_state.nonce = 0
if refresh:
    st.session_state.nonce += 1
if run or refresh:
    st.session_state.ticker = ticker

selected = st.session_state.get("ticker")
if not selected:
    st.header("An AI research desk that is right, sourced and hard to fool")
    st.write(
        "Pick a stock on the left and press **Analyse**. You will get plain-language research where every "
        "statement links to the exact passage it came from."
    )
    st.stop()

stock = BY_TICKER[selected]
with st.spinner(f"Researching {stock.name}: reading prices and news, checking every citation…"):
    result = cached_research(selected, st.session_state.nonce)

st.header(f"{stock.name} · {stock.ticker}")
st.caption(f"Sector: {stock.sector} · Generated {result.generated_at} · Model: {result.model}")
for w in result.warnings:
    st.warning(w)

render_metrics(result)
st.subheader("Research summary")
render_trust_bar(result)

if not result.claims:
    st.warning("No claim could be verified against a source, so nothing is shown. Try refreshing.")
for claim in result.claims:
    render_claim(claim)

with st.expander(f"Rejected claims ({len(result.rejected_claims)}) — shown for transparency"):
    if not result.rejected_claims and not result.rejected_facts:
        st.write("Nothing was rejected in this run.")
    for c in result.rejected_claims:
        st.markdown(f"- ~~{md_escape(c.text)}~~ — reason: `{c.rejection_reason}`")
    for raw, why in result.rejected_facts:
        st.markdown(f"- Reader fact from {md_escape(str(raw.get('evidence_id')))} — reason: `{why}`")

with st.expander(f"All evidence used ({len(result.evidence)} items)"):
    for ev in result.evidence:
        st.markdown(f"**{citation_chip(ev)}** — {md_escape(ev.text)}")

st.divider()
st.caption(DISCLAIMER.replace("**", ""))
