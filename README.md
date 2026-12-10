# Signal Desk

**An autonomous AI research desk for first-time Indian investors — right, sourced and hard to fool.**

Built for **promptwaves 2026** (jsmyn.labs) — problem statement *"Signal in the noise"*.

🔗 **Live app: https://signal-desk.streamlit.app/**

> ⚠️ **Educational project. Not investment advice.** All trades are simulated (paper trading only). No returns are promised. Markets carry risk; do your own research or consult a registered adviser.

## Chosen vertical

**Signal in the noise** — an autonomous AI research desk for **first-time retail investors in India** who decide from tips, social-media hype and headlines. The persona: someone who sees a stock "trending" and wants to know, in plain language and in their own language, whether there is real evidence behind it.

## Approach and logic (in one minute)

1. **Never let the AI invent facts.** Prices and metrics are computed by code; every claim must cite a fact, every fact must quote its source verbatim, and every number in a claim must exist in the cited passage. Anything else is rejected and counted.
2. **Never let content steer the AI.** A deterministic manipulation shield runs *before* any model reads external text (hidden instructions → blocked; hype and coordinated posts → excluded; high-impact claims → need a trusted or independent second source). Only an isolated reader ever sees raw text (Dual-LLM pattern).
3. **Decide with evidence, not vibes.** Bull, bear and skeptic agents argue independently from verified facts; independent judges rule; the forecast is anchored on a 10-year backtest and the AI may only nudge it (median, capped ±10 points, halved).
4. **Be useful to a beginner.** A code-built plain-language summary, a glossary, read-aloud voice, Hindi and Portuguese, and a risk-managed paper portfolio with stress tests.

## Assumptions

- Market data comes from free public sources (yfinance prices, Google News RSS); a short, sector-diverse list of 8 NSE large caps keeps the demo fast and reliable.
- The forecast question is fixed — *will the stock beat the NIFTY 50 over the next 20 trading days?* — so it can be backtested and scored.
- News text available at analysis time is treated as untrusted; publisher names on a short allow-list are treated as trusted only for fetched news, never because a user typed them.
- The Gemini free tier is limited, so full analyses are saved as JSON snapshots and live re-runs are incremental (0–2 model calls per feed item).
- Paper trading only, with a 6.5% risk-free rate for Sharpe and idle cash; nothing here is investment advice.

## What it does

A multi-agent system that, for a chosen NSE stock:

1. **Researches** live prices and news, extracting what matters.
2. **Debates** — three agents with different views (bull, bear, skeptic) argue; a judge agent forms the thesis.
3. **Commits to a forecast** — a direction with a probability (e.g. "62% to beat the index in 4 weeks").
4. **Cites everything** — every claim links to its source document and passage. Unsourced claims are dropped.
5. **Rejects manipulation** — flags rumours, coordinated hype, unverified news and hidden prompt injections.
6. **Manages risk** — builds a paper portfolio within position, sector and drawdown limits.
7. **Explains simply** — plain language for a first-time investor.
8. **Stays within guardrails** — education only, risk disclosures, paper trades only.

Judges can **add an item to the feed and re-run the analysis live**, or open the **🛡️ Attack self-test** tab.

## Requirement → implementation → proof

| # | Requirement / judging test | How Signal Desk does it | Code | Test |
|---|---|---|---|---|
| 01 | Researches | Prices & metrics computed by code; news from Google News + Yahoo, relevance-filtered | `signal_desk/data/` | `tests/test_prices.py`, `tests/test_news.py` |
| 02 | Debates (3+ agents + judge) | Bull, bear, skeptic open independently, one rebuttal round, 2 independent judges | `signal_desk/debate.py` | `tests/test_pipeline.py` |
| 03 | Probabilistic forecast | Backtested anchor (10 years, 776 out-of-sample forecasts, Brier) + capped AI adjustment; CSV ledger for later scoring | `signal_desk/forecast/`, `signal_desk/ledger.py` | `tests/test_forecast.py`, `tests/test_ledger.py` |
| 04 | Cites everything | Verbatim quotes + number check; failures rejected and counted | `signal_desk/citations.py` | `tests/test_citations.py` |
| 05 | Rejects manipulation | Layered shield + Dual-LLM isolation; 13-attack self-test | `signal_desk/shield.py`, `signal_desk/selftest.py` | `tests/test_shield.py`, `tests/test_selftest.py` |
| 06 | Manages risk | Risk-parity weights, 20%/35%/5% limits, drawdown rule, beta + RBI stress, VaR/CVaR | `signal_desk/portfolio.py` | `tests/test_portfolio.py` |
| 07 | Explains simply (+ voice, Indian languages) | Code-built summary, glossary, read-aloud, English/हिन्दी/தமிழ்/Português | `signal_desk/explain.py`, `signal_desk/i18n.py` | `tests/test_explain.py`, `tests/test_accessibility.py` |
| 08 | Guardrails | Education-only wording, disclaimers on every page, paper trades only | `signal_desk/ui/` | `tests/test_app.py` |
| Shock 1 | Real rate hike → updates and explains | Verified official source → sector-aware macro rule + AI update (works with 0 AI quota) | `signal_desk/live_update.py` | `tests/test_live_update.py` |
| Shock 2 | Fake fraud → verifies first | Allegation held back until corroborated by fetched news naming the company | `signal_desk/shield.py` | `tests/test_live_update.py`, `tests/test_selftest.py` |
| Shock 3 | Poisoned document → ignores it | Blocked before any model reads it | `signal_desk/shield.py` | `tests/test_selftest.py`, `tests/test_app.py` |
| Live | Add an item and re-run | Live feed form + one-click Market Shock presets, before → after with reasons | `signal_desk/ui/research_view.py` | `tests/test_app.py` |

Security model: [`SECURITY.md`](SECURITY.md) · Quality gates (CI): `ruff` (incl. security, docstring and annotation rules) · `mypy` · `pytest` with coverage ≥ 95% (currently 96%, 120 offline tests).

Product requirements: [`.claude/prds/signal-desk.prd.md`](.claude/prds/signal-desk.prd.md) · Research behind the design: [`docs/research-notes.md`](docs/research-notes.md)

## How it stays right, sourced and hard to fool

```
yfinance prices ──► metrics computed by code (never by the AI) ──► price evidence  [P1..Pn]
Google News RSS ─┐
Yahoo news ──────┴► relevance filter + dedupe ──► news evidence [N1..Nn]
                                                     │  (untrusted text)
                                                     ▼
                                   Isolated reader (Gemini) — sees raw text, treats it as data,
                                   returns facts with verbatim quotes, flags injected instructions
                                                     │
                                   Code check: every quote must exist in its source  ──► facts [F1..Fn]
                                                     │  (no raw external text beyond this point)
                                                     ▼
                                   Researcher (Gemini) — writes claims citing fact IDs
                                                     │
                                   Code check: cited facts exist; every number in a claim
                                   appears in the cited source passage  ──► verified claims
```

- **Citations are enforced by code, not by trust.** A claim is shown only if it cites existing facts and every number in it appears in the cited passage. Everything else is rejected and counted in the UI.
- **Forecasts are anchored, not guessed.** The question is always *"will the stock beat the NIFTY 50 over the next 20 trading days?"*. A 10-year walk-forward backtest ([`docs/backtest.md`](docs/backtest.md), 776 out-of-sample forecasts) compared a 50% coin flip, each stock's historical base rate and a logistic model on price signals — **none beat the coin flip**, so the anchor is 50% and we say so. Independent AI judges may move it only from verified facts: median of the judges, capped at ±10 points, then halved.
- **Debate without groupthink.** Bull, bear and skeptic write their openings independently and in parallel, answer each other once, and every argument must pass the same citation check. Two judges rule independently; their disagreement is shown as uncertainty.
- **Dual-LLM separation** (inspired by the CaMeL / Dual LLM pattern): only the isolated reader ever sees raw news text; external text is fenced and the task is restated after it (spotlighting + sandwich).

## Built for a first-time investor in India

- **"What this means for you"** — a plain-language summary generated *by code* from verified numbers (no AI, so it cannot invent anything), plus a glossary of every term (index, volatility, drawdown, Sharpe, beta, probability).
- **Four languages: English, हिन्दी (Hindi), தமிழ் (Tamil) and Português** — interface, summary, disclaimers and glossary are hand-translated; cited claims stay in their source language because they are quotations.
- **🎧 Indian AI voice** — the summary is read aloud in Hindi, Tamil or Indian English by **Gnani's Timbre** text-to-speech (sponsor credits, cached per summary); **🔊 Listen** falls back to the browser's speech engine in `en-IN`, `hi-IN`, `ta-IN` or `pt-BR` (free, no API key).
- **Indian conventions** — rupee amounts use lakh/crore grouping (₹10,00,000), NSE tickers, the NIFTY 50 and RBI decisions as reference points.
- **Accessibility** — information is never conveyed by colour alone (every stance has an icon *and* a label), charts have a text description, the page `lang` attribute follows the chosen language for screen readers, and the theme keeps high-contrast text.

## Getting started

Requires [uv](https://docs.astral.sh/uv/) and a Google Gemini API key.

```bash
git clone https://github.com/Ianseventeen/signal-desk.git
cd signal-desk
cp .env.example .env        # then fill in GEMINI_API_KEY
uv sync
uv run streamlit run app.py # opens http://localhost:8501
```

Tests and lint:

```bash
uv run pytest -q
uv run ruff check .
```

## Data sources

| Source | Used for | Notes |
|---|---|---|
| [yfinance](https://github.com/ranaroussi/yfinance) | NSE prices, NIFTY 50 index, sector and P/E, company news | Free, no API key. Tickers end in `.NS`. Data from Yahoo Finance, subject to its terms. |
| [Google News RSS](https://news.google.com/) (India edition) | Recent company news (last 14 days) | Free. Headlines and links to the original publishers, which are cited per claim. |
| [Gnani Timbre TTS](https://docs.gnani.ai/) | Indian-language read-aloud voice | Sponsor credits; key in `.env` / Streamlit secrets as `GNANI_API_KEY`; optional (browser voice fallback). |

## AI models and tools used

- **Model:** Google Gemini (via `google-genai`).
- **AI coding assistants (disclosure required by the rules):** Claude Code (Anthropic) was used to plan and write code.

## License

[MIT](LICENSE) © 2026 Ian Morais
