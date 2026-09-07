"""Session loop, driven by a fake connector.

This environment's network policy blocks exchange hosts, so venue calls are
stubbed here. What is under test is the wiring and the ordering: breakers before
entries, position management before new signals, and errors contained per symbol.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from conftest import make_rows
from ledgerai_trader.config import (
    AppConfig,
    ExchangeConfig,
    ExecutionConfig,
    JournalConfig,
    StrategyConfig,
)
from ledgerai_trader.errors import TradingError, TransientError
from ledgerai_trader.market_data import series_from_rows
from ledgerai_trader.models import AccountState, MarketLimits, Side, TradingMode
from ledgerai_trader.risk import RiskLimits, RiskManager
from ledgerai_trader.session import TradingSession

SYMBOL = "BTC/USDT"


class FakeConnector:
    """Implements only what TradingSession actually calls."""

    def __init__(self, *, price: float | None = None, drift: float = 0.004,
                 fail_with: Exception | None = None, n: int = 300):
        self.config = ExchangeConfig(max_data_staleness_s=10_000_000.0)
        self.mode = TradingMode.PAPER
        self.sandbox = True
        self.read_only = False
        self.fail_with = fail_with
        self.drift = drift
        self.n = n
        self._price = price
        self.closed = False
        self.orders: list = []

    describe = {"exchange_id": "fake", "sandbox": True}

    def load_markets(self, reload: bool = False):
        return {SYMBOL: {}}

    def market_limits(self, symbol: str) -> MarketLimits:
        return MarketLimits(symbol=symbol, base="BTC", quote="USDT",
                            amount_min=0.00001, cost_min=10.0, amount_step=0.00001)

    def fetch_ohlcv(self, symbol, timeframe, limit=300, since=None):
        if self.fail_with:
            raise self.fail_with
        # End the series on the most recent closed bar so nothing looks stale.
        start = datetime.now(timezone.utc) - timedelta(hours=self.n + 1)
        rows = make_rows(self.n, timeframe, drift=self.drift, wobble=1.5,
                         start_ts=start.replace(minute=0, second=0, microsecond=0))
        return series_from_rows(symbol, timeframe, rows)

    def fetch_last_price(self, symbol: str) -> float:
        if self._price is not None:
            return self._price
        return self.fetch_ohlcv(symbol, "1h").last.close

    def fetch_account_state(self, quote=None, marks=None) -> AccountState:
        return AccountState(equity=10_000.0, free_balance=10_000.0)

    def close(self):
        self.closed = True


def build_session(tmp_path, connector: FakeConnector, **overrides) -> TradingSession:
    config = AppConfig(
        mode=TradingMode.PAPER,
        strategy=StrategyConfig(symbols=(SYMBOL,), volume_multiple=0.5,
                                lookback_candles=300),
        risk=RiskLimits(),
        execution=ExecutionConfig(assumed_slippage_bps=5.0),
        journal=JournalConfig(directory=tmp_path / "journal", echo_to_stdout=False),
        state_path=tmp_path / "state.json",
        **overrides,
    )
    return TradingSession(config, connector=connector)


def events(session) -> list[str]:
    return [e.event.value for e in session.journal.read_events()]


# -- lifecycle --------------------------------------------------------------


def test_backtest_mode_is_refused_by_the_session(tmp_path):
    config = AppConfig(mode=TradingMode.BACKTEST)
    with pytest.raises(ValueError, match="use Backtester"):
        TradingSession(config, connector=FakeConnector())


def test_start_journals_the_config_and_seeds_risk_state(tmp_path):
    session = build_session(tmp_path, FakeConnector())
    session.start(paper_starting_equity=10_000.0)
    assert "session_start" in events(session)
    assert session.risk.state.day_start_equity > 0


def test_stop_closes_the_connector(tmp_path):
    connector = FakeConnector()
    session = build_session(tmp_path, connector)
    session.start()
    session.stop()
    assert connector.closed
    assert "session_stop" in events(session)


# -- one pass ---------------------------------------------------------------


def test_a_pass_over_an_uptrend_opens_a_position(tmp_path):
    session = build_session(tmp_path, FakeConnector(drift=0.004))
    session.start()
    session.run_once()
    assert SYMBOL in session.positions
    recorded = events(session)
    assert "position_opened" in recorded
    assert "order_filled" in recorded
    assert "risk_approved" in recorded


def test_a_pass_over_a_downtrend_opens_nothing_but_still_journals(tmp_path):
    """A skipped signal must leave a trace; silence is indistinguishable from a bug."""
    session = build_session(tmp_path, FakeConnector(drift=-0.004))
    session.start()
    session.run_once()
    assert not session.positions
    assert "signal_skipped" in events(session)


def test_every_pass_records_an_equity_snapshot(tmp_path):
    session = build_session(tmp_path, FakeConnector())
    session.start()
    session.run_once()
    assert "equity_snapshot" in events(session)


def test_a_halted_session_takes_no_new_positions(tmp_path):
    session = build_session(tmp_path, FakeConnector(drift=0.004))
    session.start()
    session.risk.state.halted = True
    session.risk.state.halt_reason = "manual test halt"
    session.run_once()
    assert not session.positions
    assert "risk_rejected" in events(session)


def test_an_open_position_blocks_a_second_entry_on_the_same_symbol(tmp_path):
    session = build_session(tmp_path, FakeConnector(drift=0.004))
    session.start()
    session.run_once()
    opened = session.positions[SYMBOL]
    session.run_once()
    assert session.positions[SYMBOL].id == opened.id


# -- exits ------------------------------------------------------------------


def test_a_price_through_the_stop_closes_the_position(tmp_path):
    connector = FakeConnector(drift=0.004)
    session = build_session(tmp_path, connector)
    session.start()
    session.run_once()
    position = session.positions[SYMBOL]

    connector._price = position.stop_price * 0.99  # gap below the stop
    session.run_once()
    assert SYMBOL not in session.positions
    trade = [e for e in session.journal.read_events()
             if e.event.value == "position_closed"]
    assert trade and trade[0].payload["exit_reason"] == "stop_loss"


def test_a_price_through_the_target_closes_the_position(tmp_path):
    connector = FakeConnector(drift=0.004)
    session = build_session(tmp_path, connector)
    session.start()
    session.run_once()
    position = session.positions[SYMBOL]

    connector._price = position.take_profit_price * 1.01
    session.run_once()
    assert SYMBOL not in session.positions
    closed = [e for e in session.journal.read_events()
              if e.event.value == "position_closed"]
    assert closed[0].payload["exit_reason"] == "take_profit"


def test_a_closed_trade_updates_the_risk_manager(tmp_path):
    connector = FakeConnector(drift=0.004)
    session = build_session(tmp_path, connector)
    session.start()
    session.run_once()
    position = session.positions[SYMBOL]

    connector._price = position.stop_price * 0.99
    session.run_once()
    assert session.risk.state.consecutive_losses == 1


def test_closing_an_unheld_symbol_is_a_no_op(tmp_path):
    session = build_session(tmp_path, FakeConnector())
    session.start()
    assert session.close_position("ETH/USDT", 100.0, "manual") is None


# -- error containment ------------------------------------------------------


def test_a_transient_venue_error_is_journalled_not_raised(tmp_path):
    session = build_session(tmp_path, FakeConnector())
    session.start()
    session.connector.fail_with = TransientError("venue hiccup")
    session.run_once()
    assert "error" in events(session)


def test_repeated_failures_stop_the_session(tmp_path):
    """Trading blind after five straight failures is worse than stopping."""
    from ledgerai_trader.session import MAX_CONSECUTIVE_ERRORS

    session = build_session(tmp_path, FakeConnector())
    session.start()
    session.connector.fail_with = TransientError("venue down")
    with pytest.raises(TradingError, match="consecutive failures"):
        for _ in range(MAX_CONSECUTIVE_ERRORS + 1):
            session.run_once()


def test_the_run_loop_honours_a_pass_limit(tmp_path):
    session = build_session(tmp_path, FakeConnector(drift=-0.004))
    session.start()
    session.run(interval_s=0.0, max_passes=2)
    assert events(session).count("equity_snapshot") == 2
