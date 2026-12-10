# Signal Desk

**An autonomous AI research desk for first-time Indian investors — right, sourced and hard to fool.**

Built for **promptwaves 2026** (jsmyn.labs) — problem statement *"Signal in the noise"*.

> ⚠️ **Educational project. Not investment advice.** All trades are simulated (paper trading only). No returns are promised. Markets carry risk; do your own research or consult a registered adviser.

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

Judges can **add an item to the feed and re-run the analysis live**.

## Status

🚧 In progress during the hackathon (9–10 Dec 2026). See the product requirements in [`.claude/prds/signal-desk.prd.md`](.claude/prds/signal-desk.prd.md).

## Getting started

> Setup steps will be finalised once the stack is built.

```bash
git clone https://github.com/Ianseventeen/signal-desk.git
cd signal-desk
cp .env.example .env   # then fill in GEMINI_API_KEY
```

## Data sources

| Source | Used for | Notes |
|---|---|---|
| [yfinance](https://github.com/ranaroussi/yfinance) | NSE prices, volumes, company news | Free, no API key. Tickers end in `.NS`. Data from Yahoo Finance, subject to its terms. |

## AI models and tools used

- **Model:** Google Gemini (via `google-genai`).
- **AI coding assistants (disclosure required by the rules):** Claude Code (Anthropic) was used to plan and write code.

## License

[MIT](LICENSE) © 2026 Ian Morais
