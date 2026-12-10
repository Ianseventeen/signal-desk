"""Signal Desk — Streamlit entry point. Run locally with: uv run streamlit run app.py"""

from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Signal Desk", page_icon="📡", layout="wide")

from signal_desk.i18n import LANGS, t  # noqa: E402
from signal_desk.ui.accessibility import L, set_page_lang  # noqa: E402
from signal_desk.ui.portfolio_view import render_portfolio  # noqa: E402
from signal_desk.ui.research_view import render_research_page  # noqa: E402
from signal_desk.ui.selftest_view import render_selftest  # noqa: E402
from signal_desk.universe import UNIVERSE  # noqa: E402

with st.sidebar:
    st.title("📡 Signal Desk")
    st.radio("🌐 Language / भाषा / மொழி / Idioma", list(LANGS), format_func=LANGS.get, key="lang", horizontal=True)
    st.caption(t("tagline", L()))
    labels = {s.ticker: f"{s.name} ({s.ticker.removesuffix('.NS')})" for s in UNIVERSE}
    ticker = st.selectbox(t("choose_stock", L()), list(labels), format_func=labels.get)
    run = st.button(t("analyse", L()), type="primary", use_container_width=True, key="analyse")
    refresh = st.button(t("refresh", L()), use_container_width=True, key="refresh")
    st.divider()
    st.markdown(f"**{t('how_title', L())}**\n\n1. {t('how_1', L())}\n2. {t('how_2', L())}\n3. {t('how_3', L())}")
    st.caption("Data: yfinance (prices), Google News & Yahoo Finance (news). Model: Google Gemini.")

st.info(t("disclaimer", L()), icon="⚠️")
set_page_lang(L())
if "nonce" not in st.session_state:
    st.session_state.nonce = 0
if refresh:
    st.session_state.nonce += 1
if run or refresh:
    st.session_state.ticker = ticker
tab_research, tab_portfolio, tab_selftest = st.tabs([t("tab_research", L()), t("tab_portfolio", L()), t("tab_selftest", L())])
with tab_portfolio:
    render_portfolio()
with tab_research:
    render_research_page()
with tab_selftest:
    render_selftest()
