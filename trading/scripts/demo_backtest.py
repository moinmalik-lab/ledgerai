#!/usr/bin/env python3
"""Offline end-to-end demo -- no network, no API keys, no venue account.

Generates synthetic candles, runs them through the real strategy, the real risk
manager and the real journal, and prints the report plus a sample of the audit
trail. Use it to see the shape of the system before pointing it at an exchange.

    python trading/scripts/demo_backtest.py

The synthetic series is a smooth trend with a crash bolted on. It is a wiring
demonstration, NOT evidence that the strategy is profitable -- a made-up price
path proves nothing about a real market.
"""

from __future__ import annotations

import math
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ledgerai_trader.backtest import Backtester            # noqa: E402
from ledgerai_trader.config import ExecutionConfig, StrategyConfig  # noqa: E402
from ledgerai_trader.journal import TradeJournal           # noqa: E402
from ledgerai_trader.market_data import series_from_rows   # noqa: E402
from ledgerai_trader.models import TradingMode             # noqa: E402
from ledgerai_trader.risk import RiskLimits                # noqa: E402

SYMBOL = "BTC/USDT"
START = datetime(2024, 1, 1, tzinfo=timezone.utc)


def synthetic_rows(n: int, timeframe_s: int, drift: float, crash_after: int | None = None):
    """A deterministic trend with a sine wobble, optionally followed by a crash."""
    base_ms = int(START.timestamp() * 1000)
    step_ms = timeframe_s * 1000
    rows, price = [], 100.0
    for i in range(n):
        prev = price
        if crash_after is not None and i > crash_after:
            price = prev * 0.97
        else:
            price = 100.0 * (1 + drift) ** i + 1.5 * math.sin(i / 6.0)
        rows.append([
            base_ms + i * step_ms, prev,
            max(prev, price) * 1.004, min(prev, price) * 0.996, price, 1_000.0,
        ])
    return rows


def main() -> int:
    print(__doc__.split("\n\n")[0])
    print("=" * 78)

    series = {
        "1h": series_from_rows(SYMBOL, "1h", synthetic_rows(600, 3_600, 0.004, 520)),
        "4h": series_from_rows(SYMBOL, "4h", synthetic_rows(150, 14_400, 0.016)),
    }
    print(f"synthetic data: {len(series['1h'])} x 1h candles, "
          f"{len(series['4h'])} x 4h candles")
    peak = max(c.close for c in series["1h"].candles)
    trough = series["1h"].last.close
    print(f"price path: peak {peak:,.2f} -> final {trough:,.2f} "
          f"({100 * (trough - peak) / peak:+.1f}%)\n")

    with tempfile.TemporaryDirectory() as tmp:
        journal = TradeJournal(tmp, mode=TradingMode.BACKTEST, echo=False)
        report = Backtester(
            strategy_config=StrategyConfig(volume_multiple=0.5),
            risk_limits=RiskLimits(),                     # 1%/trade, 5% daily halt
            execution_config=ExecutionConfig(assumed_slippage_bps=5.0),
            initial_equity=10_000.0,
            journal=journal,
        ).run(series, SYMBOL)

        print(report.summary())
        print(f"\nAccount drawdown {report.max_drawdown_pct:.2f}% against a "
              f"{abs(100 * (trough - peak) / peak):.0f}% price collapse -- that gap is "
              "\nwhat position sizing and stops are for.")

        events = list(journal.read_events())
        print(f"\n--- audit trail: {len(events)} events journalled ---")
        counts: dict[str, int] = {}
        for event in events:
            counts[event.event.value] = counts.get(event.event.value, 0) + 1
        for name, count in sorted(counts.items(), key=lambda kv: -kv[1]):
            print(f"    {count:5d}  {name}")

        print("\n--- sample decisions ---")
        for event in events:
            if event.event.value in ("risk_approved", "position_closed"):
                print(f"    [{event.ts:%m-%d %H:%M}] {event.event.value:16} "
                      f"{event.message[:96]}")
        print("\nEvery line above is one JSON object on disk, replayable with:"
              "\n    python -m ledgerai_trader journal --raw")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
