import csv
import io

from signal_desk import snapshot
from signal_desk.ledger import FIELDS, ledger_rows, to_csv
from signal_desk.universe import UNIVERSE


def test_ledger_has_one_scorable_row_per_saved_forecast():
    results = [r for s in UNIVERSE if (r := snapshot.load(s.ticker)) is not None]
    rows = ledger_rows(results)
    assert len(rows) == len(results) >= 3
    for row in rows:
        assert 0.05 <= row["probability"] <= 0.95
        assert row["resolves_on_or_after"] > row["as_of"]
        assert row["price_at_forecast"] > 0
    parsed = list(csv.DictReader(io.StringIO(to_csv(rows))))
    assert list(parsed[0]) == FIELDS and len(parsed) == len(rows)
