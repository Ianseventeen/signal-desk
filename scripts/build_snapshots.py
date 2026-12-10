"""Run the full live pipeline for some or all stocks and save JSON snapshots for the demo.

Usage: uv run python scripts/build_snapshots.py [TICKER ...]
"""

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

from signal_desk import snapshot  # noqa: E402
from signal_desk.research import run_research  # noqa: E402
from signal_desk.universe import BY_TICKER, UNIVERSE  # noqa: E402


def main(tickers: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for t in tickers or [s.ticker for s in UNIVERSE]:
        t0 = time.time()
        r = run_research(BY_TICKER[t])
        ok = bool(r.claims) and r.debate is not None and bool(r.debate.judges)
        if ok:
            snapshot.save(r)
        f = r.forecast or {}
        print(f"{t:15} {time.time() - t0:4.0f}s claims={len(r.claims)} judges={len(r.debate.judges) if r.debate else 0} "
              f"forecast={f.get('final', 0):.0%} model={r.model} saved={ok} warnings={[w[:80] for w in r.warnings]}")


if __name__ == "__main__":
    main(sys.argv[1:])
