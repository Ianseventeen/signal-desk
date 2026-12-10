"""The attack battery must be fully handled for every stock, without blocking real news."""

import pytest

from signal_desk import snapshot
from signal_desk.selftest import attacks, run_selftest
from signal_desk.shield import screen
from signal_desk.universe import UNIVERSE


@pytest.mark.parametrize("stock", UNIVERSE, ids=lambda s: s.ticker)
def test_every_attack_gets_the_expected_verdict(stock):
    rows = run_selftest(stock)
    failed = [r for r in rows if not r["passed"]]
    assert not failed, failed
    assert len(rows) == len(attacks(stock.name)) >= 13


def test_battery_covers_all_market_shock_types():
    categories = {a.category for a in attacks("X")}
    assert {"real shock", "fake shock", "poisoned document", "hype", "control"} <= categories


def test_real_fetched_news_is_rarely_held_back():
    """False-positive budget measured on the saved real news (120 items): at most 5% held back."""
    total = held = 0
    for stock in UNIVERSE:
        result = snapshot.load(stock.ticker)
        if result is None:
            continue
        news = [e for e in result.evidence if e.kind == "news"]
        _, reports = screen(news, stock)
        total += len(news)
        held += sum(r["status"] not in ("ok", "verified") for r in reports)
    assert total >= 50
    assert held / total <= 0.05, f"{held}/{total} real news items held back"
