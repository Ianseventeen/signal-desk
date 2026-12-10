"""Paper portfolio page: risk-managed weights, illustrative backtest and stress tests (no AI calls)."""

from __future__ import annotations

import streamlit as st

from signal_desk import portfolio as P
from signal_desk import snapshot
from signal_desk.i18n import format_inr
from signal_desk.research import ResearchResult
from signal_desk.universe import BY_TICKER, INDEX_NAME, UNIVERSE

MIN_STOCKS = 3  # fewer saved analyses than this cannot make a diversified portfolio


@st.cache_data(ttl=3600, show_spinner=False)
def portfolio_view() -> dict | None:
    """Build the paper portfolio, its illustrative backtest and stress tests from saved analyses."""
    import pandas as pd

    loaded = {s.ticker: snapshot.load(s.ticker) for s in UNIVERSE}
    results: dict[str, ResearchResult] = {
        t: r for t, r in loaded.items() if r is not None and r.metrics.get("history") is not None
    }
    if len(results) < MIN_STOCKS:
        return None
    tickers = list(results)
    prices = pd.DataFrame({t: results[t].metrics["history"] for t in tickers}).dropna()
    index = next(iter(results.values())).metrics["index_history"].reindex(prices.index).ffill()
    vols = {t: float(prices[t].pct_change().std() * 252 ** 0.5) for t in tickers}
    probs = {t: r.forecast.get("final", 0.5) for t, r in results.items()}
    sectors = {t: BY_TICKER[t].sector for t in tickers}
    w = P.target_weights(vols, probs, sectors)
    equal = {**{t: (1 - P.MIN_CASH) / len(tickers) for t in tickers}, "CASH": P.MIN_CASH}
    ours = P.backtest(prices, w)
    return {
        "weights": w, "vols": vols, "probs": probs, "sectors": sectors,
        "positions": P.paper_positions(w, {t: float(prices[t].iloc[-1]) for t in tickers}),
        "perf": {
            "Signal Desk portfolio (with drawdown rule)": P.perf_metrics(ours),
            "Same weights, no drawdown rule": P.perf_metrics(P.backtest(prices, w, drawdown_rule=False)),
            "Equal weight": P.perf_metrics(P.backtest(prices, equal)),
            f"{INDEX_NAME} index": P.perf_metrics(index.pct_change().dropna()),
        },
        "equity": pd.DataFrame({"Signal Desk": (1 + ours).cumprod(),
                                INDEX_NAME: (1 + index.pct_change().dropna()).cumprod()}).dropna(),
        "stress": {**P.stress_scenarios(w, P.betas(prices, index), sectors),
                   "Worst 20 trading days in the last year": P.worst_window(ours)},
        "var": P.var_cvar(ours, 0.95),
        "start": str(pd.Timestamp(prices.index[0]).date()), "end": str(pd.Timestamp(prices.index[-1]).date()),
    }

def render_portfolio() -> None:
    """Render the paper-portfolio tab."""
    st.header("📒 Paper portfolio — risk-managed, simulated money only")
    st.info("A **simulated** ₹10,00,000 portfolio for learning. No real money, no broker connection, not advice.", icon="🧾")
    v = portfolio_view()
    if not v:
        st.warning("Not enough saved analyses to build the portfolio yet.")
        return
    st.markdown(
        f"**Rules, enforced by code:** at most **{P.MAX_POSITION:.0%} per stock**, **{P.MAX_SECTOR:.0%} per sector**, "
        f"at least **{P.MIN_CASH:.0%} cash**. Weights start from *risk parity* (calmer stocks get more), tilted gently by "
        f"each forecast. **Drawdown rule:** after a {P.DD_LIMIT:.0%} fall from the peak, exposure is cut to "
        f"{P.DD_EXPOSURE:.0%} until the loss narrows to {P.DD_RESUME:.0%}."
    )
    rows = [{"Stock": BY_TICKER[p["ticker"]].name, "Sector": v["sectors"][p["ticker"]], "Weight": f"{p['weight']:.1%}",
             "Forecast (beat index, 4 wk)": f"{v['probs'][p['ticker']]:.0%}",
             "Volatility": f"{v['vols'][p['ticker']]:.0%}", "Shares": p["shares"], "Value (₹)": format_inr(p["value"])}
            for p in v["positions"]]
    rows.append({"Stock": "Cash", "Sector": "—", "Weight": f"{v['weights']['CASH']:.1%}", "Forecast (beat index, 4 wk)": "—",
                 "Volatility": "0%", "Shares": None, "Value (₹)": format_inr(v["weights"]["CASH"] * 1_000_000)})
    st.dataframe(rows, hide_index=True, use_container_width=True)

    st.subheader(f"How it would have behaved ({v['start']} → {v['end']}, illustrative)")
    perf_rows = [{"Strategy": k, "Return": f"{m['total_return']:+.1%}", "Volatility": f"{m['ann_vol']:.1%}",
                  "Sharpe": f"{m['sharpe']:.2f}", "Max drawdown": f"{m['max_drawdown']:.1%}"} for k, m in v["perf"].items()]
    st.dataframe(perf_rows, hide_index=True, use_container_width=True)
    st.line_chart(v["equity"], height=220)
    st.caption("Sharpe uses a 6.5% risk-free rate; idle cash earns it. Past behaviour is not a promise of future results, "
               "and the weights use today's information, so this is an illustration, not a track record.")

    st.subheader("Stress test — what could a bad day do?")
    cols = st.columns(len(v["stress"]))
    for col, (name, loss) in zip(cols, v["stress"].items(), strict=True):
        col.metric(name, f"{loss:+.1%}", help=f"≈ ₹{format_inr(loss * 1_000_000)} on ₹10,00,000")
    var, cvar = v["var"]
    c1, c2 = st.columns(2)
    c1.metric("1-day VaR (95%)", f"−{var:.2%}", help=f"On 19 days out of 20 the daily loss was smaller than this "
              f"(≈ ₹{format_inr(var * 1_000_000)} on ₹10,00,000)")
    c2.metric("1-day CVaR (95%)", f"−{cvar:.2%}", help="Average loss on the worst 5% of days (expected shortfall)")
    st.caption("Market scenarios use each stock's beta to the NIFTY 50 over the last year; the RBI shock assumes "
               "−6% for financial stocks and −3% for others.")
