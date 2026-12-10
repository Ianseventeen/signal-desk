"""The stocks the desk covers. A short, sector-diverse list keeps analysis fast and the demo reliable."""

from __future__ import annotations

from dataclasses import dataclass

INDEX_TICKER = "^NSEI"
INDEX_NAME = "NIFTY 50"


@dataclass(frozen=True)
class Stock:
    """A covered NSE stock: ticker, name, sector, news query and relevance keywords."""
    ticker: str
    name: str
    sector: str
    news_query: str
    keywords: tuple[str, ...]  # any of these in a headline makes the news relevant


UNIVERSE: tuple[Stock, ...] = (
    Stock("RELIANCE.NS", "Reliance Industries", "Energy", "Reliance Industries", ("reliance", "ril", "jio")),
    Stock("TCS.NS", "Tata Consultancy Services", "Technology", "Tata Consultancy Services TCS", ("tcs", "tata consultancy")),
    Stock("HDFCBANK.NS", "HDFC Bank", "Financial Services", "HDFC Bank", ("hdfc bank",)),
    Stock("INFY.NS", "Infosys", "Technology", "Infosys", ("infosys", "infy")),
    Stock("ITC.NS", "ITC Limited", "Consumer Defensive", "ITC Limited share", ("itc",)),
    Stock("ICICIBANK.NS", "ICICI Bank", "Financial Services", "ICICI Bank", ("icici bank", "icici")),
    Stock("BHARTIARTL.NS", "Bharti Airtel", "Communication Services", "Bharti Airtel", ("airtel", "bharti")),
    Stock("SBIN.NS", "State Bank of India", "Financial Services", "State Bank of India SBI", ("sbi", "state bank")),
)

BY_TICKER = {s.ticker: s for s in UNIVERSE}
