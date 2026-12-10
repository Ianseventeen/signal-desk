from signal_desk.data.news import (
    build_news_evidence,
    dedupe,
    is_relevant,
    normalize_yfinance_item,
    parse_google_news,
)
from signal_desk.universe import BY_TICKER

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Google News</title>
<item>
  <title>ITC shares rise 2% after strong Q2 cigarette volumes - Business Standard</title>
  <link>https://news.google.com/articles/abc</link>
  <pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>
  <description>&lt;a href="x"&gt;ITC shares rise 2% after strong Q2 cigarette volumes&lt;/a&gt;</description>
  <source url="https://www.business-standard.com">Business Standard</source>
</item>
<item>
  <title>Nintendo Switch sales slow in India - Gadgets 360</title>
  <link>https://news.google.com/articles/def</link>
  <pubDate>Mon, 07 Dec 2026 09:00:00 GMT</pubDate>
  <description>Switch sales</description>
  <source url="https://gadgets360.com">Gadgets 360</source>
</item>
</channel></rss>"""


def test_parse_google_news_strips_publisher_suffix_and_reads_fields():
    items = parse_google_news(RSS)
    assert len(items) == 2
    first = items[0]
    assert first["title"] == "ITC shares rise 2% after strong Q2 cigarette volumes"
    assert first["source"] == "Business Standard"
    assert first["url"] == "https://news.google.com/articles/abc"
    assert first["published_at"].startswith("2026-12-08")


def test_relevance_uses_whole_words_only():
    itc = BY_TICKER["ITC.NS"]
    assert is_relevant("ITC shares rise 2% after strong Q2", itc)
    assert not is_relevant("Nintendo Switch sales slow in India", itc)  # 'itc' inside 'Switch'


def test_dedupe_ignores_case_and_punctuation():
    items = [{"title": "TCS wins deal!"}, {"title": "tcs wins deal"}, {"title": "TCS loses deal"}]
    assert [i["title"] for i in dedupe(items)] == ["TCS wins deal!", "TCS loses deal"]


def test_normalize_yfinance_item_reads_nested_content():
    raw = {
        "content": {
            "title": "Infosys raises guidance",
            "summary": "The IT firm lifted its revenue outlook.",
            "pubDate": "2026-12-09T15:38:40Z",
            "canonicalUrl": {"url": "https://example.com/infy"},
            "provider": {"displayName": "Reuters"},
        }
    }
    item = normalize_yfinance_item(raw)
    assert item == {
        "title": "Infosys raises guidance",
        "summary": "The IT firm lifted its revenue outlook.",
        "published_at": "2026-12-09T15:38:40Z",
        "url": "https://example.com/infy",
        "source": "Reuters",
    }


def test_build_news_evidence_orders_newest_first_and_limits():
    items = [
        {"title": f"News {d}", "summary": "", "published_at": f"2026-12-0{d}T00:00:00Z", "url": "u", "source": "S"}
        for d in range(1, 6)
    ]
    ev = build_news_evidence(items, limit=3)
    assert [e.id for e in ev] == ["N1", "N2", "N3"]
    assert [e.title for e in ev] == ["News 5", "News 4", "News 3"]
    assert all(e.kind == "news" for e in ev)
    assert ev[0].text.startswith("News 5")
