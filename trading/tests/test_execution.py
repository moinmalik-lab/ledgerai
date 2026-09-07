"""Execution: the risk gate cannot be bypassed, and fills are costed honestly."""

from __future__ import annotations

import pytest

from conftest import make_signal
from ledgerai_trader.config import AppConfig, ExecutionConfig
from ledgerai_trader.errors import ConfigError, RiskViolationError
from ledgerai_trader.execution import Executor, PaperBroker, apply_slippage
from ledgerai_trader.journal import TradeJournal
from ledgerai_trader.models import (
    OrderIntent,
    OrderType,
    RiskDecision,
    Side,
    TradingMode,
)


def approved_for(signal, quantity: float = 0.1) -> RiskDecision:
    return RiskDecision(
        signal_id=signal.id, symbol=signal.symbol, side=signal.side, approved=True,
        quantity=quantity, notional=quantity * signal.entry_price,
        risk_amount=quantity * signal.stop_distance, risk_pct_of_equity=1.0,
        equity=10_000.0, rationale="ok",
    )


@pytest.fixture
def executor(tmp_path) -> Executor:
    return Executor(
        TradeJournal(tmp_path, mode=TradingMode.PAPER, echo=False),
        mode=TradingMode.PAPER,
        config=ExecutionConfig(assumed_slippage_bps=5.0),
    )


# -- the gate ---------------------------------------------------------------


def test_a_rejected_risk_decision_cannot_be_executed(executor, signal):
    rejected = RiskDecision(signal_id=signal.id, symbol=signal.symbol,
                            side=signal.side, approved=False)
    with pytest.raises(RiskViolationError, match="was rejected"):
        executor.submit(signal, rejected)


def test_a_decision_for_a_different_signal_is_refused(executor, signal):
    """Prevents an approval for one setup being reused for another."""
    other = approved_for(make_signal())
    with pytest.raises(RiskViolationError, match="was issued for signal"):
        executor.submit(signal, other)


def test_a_zero_quantity_approval_is_refused(executor, signal):
    with pytest.raises(RiskViolationError, match="non-positive quantity"):
        executor.submit(signal, approved_for(signal, quantity=0.0))


def test_live_mode_requires_a_connector(tmp_path):
    with pytest.raises(ConfigError, match="requires an ExchangeConnector"):
        Executor(TradeJournal(tmp_path, echo=False), mode=TradingMode.LIVE)


def test_the_intent_carries_the_stop_and_the_decision_id(executor, signal):
    decision = approved_for(signal)
    intent = executor.build_intent(signal, decision)
    assert intent.stop_price == signal.stop_price
    assert intent.take_profit_price == signal.take_profit_price
    assert intent.risk_decision_id == decision.id
    assert intent.mode is TradingMode.PAPER


# -- fills ------------------------------------------------------------------


def test_slippage_always_moves_against_us():
    assert apply_slippage(100.0, Side.BUY, 10.0) > 100.0
    assert apply_slippage(100.0, Side.SELL, 10.0) < 100.0


def test_a_paper_market_order_pays_slippage_and_fees():
    broker = PaperBroker(slippage_bps=10.0, fee_rate=0.001)
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=0.1)
    result = broker.place(intent, 50_000.0)
    assert result.status == "filled"
    assert result.average_price == pytest.approx(50_050.0)
    assert result.fee == pytest.approx(50_050.0 * 0.1 * 0.001)
    assert result.slippage_bps == pytest.approx(10.0)


def test_a_paper_limit_order_that_is_not_reached_stays_open():
    broker = PaperBroker()
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.LIMIT, quantity=0.1, limit_price=49_000.0)
    result = broker.place(intent, 50_000.0)
    assert result.status == "open" and result.filled_quantity == 0


def test_a_paper_limit_order_fills_at_the_limit_not_through_it():
    broker = PaperBroker()
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.LIMIT, quantity=0.1, limit_price=49_000.0)
    result = broker.place(intent, 48_500.0)
    assert result.status == "filled"
    assert result.average_price == 49_000.0


def test_a_non_positive_reference_price_is_rejected():
    broker = PaperBroker()
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=0.1)
    assert broker.place(intent, 0.0).status == "rejected"


def test_submit_journals_the_intent_and_the_fill(executor, signal, tmp_path):
    executor.submit(signal, approved_for(signal))
    events = [e.event.value for e in executor.journal.read_events()]
    assert "order_submitted" in events and "order_filled" in events


def test_excess_slippage_raises_an_alert_in_the_journal(tmp_path, signal):
    """A market order cannot be un-filled, so the response is a loud record."""
    executor = Executor(
        TradeJournal(tmp_path, mode=TradingMode.PAPER, echo=False),
        mode=TradingMode.PAPER,
        config=ExecutionConfig(assumed_slippage_bps=100.0, max_slippage_bps=30.0),
    )
    executor.submit(signal, approved_for(signal))
    errors = [e for e in executor.journal.read_events() if e.event.value == "error"]
    assert len(errors) == 1
    assert errors[0].payload["realised_slippage_bps"] == pytest.approx(100.0, rel=1e-3)


def test_the_position_records_the_actual_fill_not_the_requested_price(signal):
    broker = PaperBroker(slippage_bps=20.0, fee_rate=0.001)
    intent = OrderIntent(mode=TradingMode.PAPER, symbol=signal.symbol, side=signal.side,
                         order_type=OrderType.MARKET, quantity=0.1)
    result = broker.place(intent, signal.entry_price)
    position = Executor.position_from_fill(signal, result)
    assert position.entry_price == result.average_price
    assert position.entry_price > signal.entry_price
    assert position.stop_price == signal.stop_price
    assert position.fees_paid == result.fee


def test_a_position_cannot_be_opened_from_an_unfilled_order(signal):
    from ledgerai_trader.models import OrderResult

    unfilled = OrderResult(intent_id="x", accepted=True, status="open")
    with pytest.raises(ValueError, match="unfilled"):
        Executor.position_from_fill(signal, unfilled)
