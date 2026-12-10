import pytest

from signal_desk.explain import plain_summary
from signal_desk.i18n import GLOSSARY, LANGS, SPEECH_LANG, T, format_inr, t

METRICS = {"ret_4w": 6.0, "index_ret_4w": 2.52, "vol_annual": 26.4, "pct_from_high": -22.22}
FORECAST = {"final": 0.5}


def test_every_text_exists_in_every_language():
    for key, entry in T.items():
        assert set(entry) == set(LANGS), key
        assert all(v.strip() for v in entry.values()), key
    assert set(GLOSSARY) == set(LANGS) == set(SPEECH_LANG)
    assert len({len(v) for v in GLOSSARY.values()}) == 1  # same terms in each language


@pytest.mark.parametrize("lang", list(LANGS))
def test_summary_numbers_come_from_the_data(lang):
    text = " ".join(plain_summary("ITC Limited", METRICS, FORECAST, lang))
    for number in ("6.0", "+2.5", "26", "22.2", "50"):
        assert number in text, (lang, number)


def test_summary_wording_follows_the_data():
    up = " ".join(plain_summary("X", METRICS, FORECAST, "en"))
    assert "rose" in up and "doing better than" in up and "similar to" in up
    down = " ".join(plain_summary("X", {**METRICS, "ret_4w": -3.0, "vol_annual": 40}, FORECAST, "en"))
    assert "fell 3.0%" in down and "doing worse than" in down and "more volatile" in down


def test_summary_handles_missing_numbers():
    lines = plain_summary("X", {}, {}, "hi")
    assert lines[-1] == t("closing", "hi")


def test_indian_rupee_grouping():
    assert format_inr(1_000_000) == "10,00,000"
    assert format_inr(12_345_678) == "1,23,45,678"
    assert format_inr(999) == "999"
    assert format_inr(1315.6, 2) == "1,315.60"
    assert format_inr(-150000) == "-1,50,000"
