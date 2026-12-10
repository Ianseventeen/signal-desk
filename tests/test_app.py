"""End-to-end UI tests with Streamlit's AppTest. Offline: analyses load from the saved snapshots."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from signal_desk.ui.formatting import md_escape, safe_url

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=60).run()


def _analyse(at: AppTest, ticker: str = "ITC.NS") -> AppTest:
    at.selectbox[0].set_value(ticker)
    at.button(key="analyse").click()
    return at.run()


def _all_markdown(at: AppTest) -> str:
    return " ".join(m.value for m in at.markdown)


def test_app_loads_with_disclaimer_and_no_errors():
    at = _app()
    assert not at.exception
    assert "Educational research, not investment advice" in at.info[0].value


def test_analysis_shows_forecast_and_cited_claims():
    at = _analyse(_app())
    assert not at.exception
    text = _all_markdown(at)
    assert "Sources:" in text and "yfinance" in text
    assert any(m.label == "Probability" for m in at.metric)


def test_hindi_interface_translates_disclaimer_and_summary():
    at = _app()
    at.radio[0].set_value("hi")
    at = _analyse(at.run())
    assert not at.exception
    assert "शैक्षिक शोध" in at.info[0].value
    assert "आपके लिए इसका क्या मतलब है" in " ".join(s.value for s in at.subheader)


def test_poisoned_document_is_blocked_from_the_ui():
    at = _analyse(_app())
    at.button(key="preset_poison").click()
    at = at.run()
    next(b for b in at.button if b.label == "Add to feed and re-run analysis").click()
    at = at.run()
    assert not at.exception
    assert "Blocked" in _all_markdown(at)


def test_paper_portfolio_tab_renders():
    at = _app()
    assert not at.exception
    assert any("Paper portfolio" in h.value for h in at.header)


@pytest.mark.parametrize("url,expected", [
    ("https://example.com/a b", "https://example.com/a%20b"),
    ("javascript:alert(1)", None),
    ("ftp://x", None),
    (None, None),
])
def test_safe_url_allows_only_http_links(url, expected):
    assert safe_url(url) == expected


def test_md_escape_neutralises_links_and_html():
    escaped = md_escape("[click](https://evil) <b>x</b>")
    assert "\\[" in escaped and "\\(" in escaped and "\\<" in escaped
