"""Market data ingestion.

Assembles a :class:`MarketSnapshot` per symbol -- every timeframe the strategy
needs, fetched together and staleness-checked once, so downstream code cannot
accidentally mix a fresh 1h candle with a four-hour-old 4h candle.

Only *closed* candles are handed to the strategy. The in-progress candle is
dropped by default: acting on a bar that is still forming is the most common way
a backtest and its live counterpart quietly disagree.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .errors import MalformedResponseError
from .exchange import ExchangeConnector
from .models import MarketSnapshot, OHLCVSeries, utc_now

#: Timeframe suffix -> seconds.
_TF_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86_400, "w": 604_800}


def timeframe_seconds(timeframe: str) -> int:
    """Parse a CCXT timeframe string such as ``"15m"`` or ``"4h"`` into seconds."""
    tf = timeframe.strip().lower()
    if len(tf) < 2 or tf[-1] not in _TF_UNITS or not tf[:-1].isdigit():
        raise ValueError(f"unrecognised timeframe {timeframe!r}")
    return int(tf[:-1]) * _TF_UNITS[tf[-1]]


def drop_forming_candle(series: OHLCVSeries, now: datetime | None = None) -> OHLCVSeries:
    """Drop the final candle if its interval has not elapsed yet."""
    if not series.candles:
        return series
    now = now or utc_now()
    closes_at = series.last.ts + timedelta(seconds=timeframe_seconds(series.timeframe))
    if closes_at > now:
        return series.model_copy(update={"candles": series.candles[:-1]})
    return series


class MarketDataFeed:
    """Pulls multi-timeframe OHLCV for one or more symbols."""

    def __init__(
        self,
        connector: ExchangeConnector,
        *,
        timeframes: tuple[str, ...],
        lookback: int = 400,
        max_staleness_s: float | None = None,
        include_forming_candle: bool = False,
    ) -> None:
        if not timeframes:
            raise ValueError("at least one timeframe is required")
        self.connector = connector
        self.timeframes = tuple(dict.fromkeys(timeframes))  # de-dup, keep order
        self.lookback = lookback
        self.max_staleness_s = (
            max_staleness_s if max_staleness_s is not None
            else connector.config.max_data_staleness_s
        )
        self.include_forming_candle = include_forming_candle

    def snapshot(self, symbol: str, now: datetime | None = None) -> MarketSnapshot:
        """Fetch every configured timeframe for *symbol* and validate freshness."""
        now = now or utc_now()
        series: dict[str, OHLCVSeries] = {}
        for tf in self.timeframes:
            fetched = self.connector.fetch_ohlcv(symbol, tf, limit=self.lookback)
            if not self.include_forming_candle:
                fetched = drop_forming_candle(fetched, now)
            if not fetched.candles:
                raise MalformedResponseError(
                    f"{symbol} {tf}: no closed candles available"
                )
            series[tf] = fetched

        last_price = self.connector.fetch_last_price(symbol)
        snapshot = MarketSnapshot(
            symbol=symbol, ts=now, series=series, last_price=last_price
        )
        self.assert_fresh(snapshot, now)
        return snapshot

    def assert_fresh(self, snapshot: MarketSnapshot, now: datetime | None = None) -> None:
        """Raise if any timeframe's newest closed candle is too old to trade on.

        Tolerance is one full bar plus the configured slack, because a just-closed
        candle is legitimately one interval behind.
        """
        now = now or utc_now()
        for tf, series in snapshot.series.items():
            bar_s = timeframe_seconds(tf)
            age = (now - series.last.ts).total_seconds()
            tolerance = bar_s * 2 + self.max_staleness_s
            if age > tolerance:
                raise MalformedResponseError(
                    f"{snapshot.symbol} {tf} data is stale: newest candle opened "
                    f"{age:.0f}s ago, tolerance {tolerance:.0f}s. Refusing to trade "
                    "on it."
                )


def series_from_rows(symbol: str, timeframe: str, rows) -> OHLCVSeries:
    """Build a validated series from raw ``[ts, o, h, l, c, v]`` rows.

    The entry point for backtests and fixtures -- same validation path as live.
    """
    return ExchangeConnector.parse_ohlcv(symbol, timeframe, rows)
