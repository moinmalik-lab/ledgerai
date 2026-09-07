"""Shared fixtures. Deterministic data only -- no network, no wall clock."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import pytest

from ledgerai_trader.market_data import series_from_rows, timeframe_seconds
from ledgerai_trader.models import (
    AccountState,
    MarketLimits,
    MarketSnapshot,
    Side,
    Signal,
    SignalDecision,
)

EPOCH = datetime(2024, 1, 1, tzinfo=timezone.utc)


def make_rows(
    n: int, timeframe: str = "1h", start: float = 100.0, drift: float = 0.0,
    wobble: float = 0.0, volume: float = 1_000.0, start_ts: datetime = EPOCH,
) -> list[list[float]]:
    """Deterministic OHLCV rows: linear drift plus a fixed-period sine wobble."""
    step_ms = timeframe_seconds(timeframe) * 1000
    base_ms = int(start_ts.timestamp() * 1000)
    rows = []
    price = start
    for i in range(n):
        prev = price
        price = start * (1 + drift) ** i + wobble * math.sin(i / 6.0)
        high = max(prev, price) * 1.004
        low = min(prev, price) * 0.996
        rows.append([base_ms + i * step_ms, prev, high, low, price, volume])
    return rows


def make_snapshot(
    symbol: str = "BTC/USDT", entry_tf: str = "1h", confirm_tf: str = "4h",
    n: int = 200, drift: float = 0.002, wobble: float = 0.0, volume: float = 1_000.0,
) -> MarketSnapshot:
    entry = series_from_rows(symbol, entry_tf, make_rows(
        n, entry_tf, drift=drift, wobble=wobble, volume=volume))
    confirm = series_from_rows(symbol, confirm_tf, make_rows(
        n, confirm_tf, drift=drift, wobble=wobble, volume=volume))
    last = entry.last
    return MarketSnapshot(
        symbol=symbol, ts=last.ts + timedelta(seconds=timeframe_seconds(entry_tf)),
        series={entry_tf: entry, confirm_tf: confirm}, last_price=last.close,
    )


@pytest.fixture
def account() -> AccountState:
    return AccountState(equity=10_000.0, free_balance=10_000.0)


@pytest.fixture
def market() -> MarketLimits:
    return MarketLimits(
        symbol="BTC/USDT", base="BTC", quote="USDT",
        amount_min=0.00001, cost_min=10.0, amount_step=0.00001,
        price_step=0.01, taker_fee=0.001, maker_fee=0.001,
    )


def make_signal(
    *, side: Side = Side.BUY, entry: float = 50_000.0, stop: float = 49_000.0,
    take_profit: float | None = 52_000.0, score: float = 0.85,
    decision: SignalDecision = SignalDecision.PROCEED, ts: datetime | None = None,
    symbol: str = "BTC/USDT",
) -> Signal:
    return Signal(
        ts=ts or datetime.now(timezone.utc), symbol=symbol, strategy="test",
        timeframe="1h", side=side, decision=decision, score=score,
        entry_price=entry, stop_price=stop, take_profit_price=take_profit,
    )


@pytest.fixture
def signal() -> Signal:
    return make_signal()
