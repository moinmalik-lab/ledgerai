"""Risk layer -- the tests that matter most.

If any of these regress, the system can lose more than it is allowed to.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from conftest import make_signal
from ledgerai_trader.models import AccountState, Position, Side, SignalDecision, Trade
from ledgerai_trader.risk import (
    ABS_MAX_DAILY_DRAWDOWN_PCT,
    ABS_MAX_RISK_PER_TRADE_PCT,
    RiskLimits,
    RiskManager,
    quantize_down,
)

NOW = datetime(2024, 6, 1, 12, 0, tzinfo=timezone.utc)


# -- hard ceilings ----------------------------------------------------------


@pytest.mark.parametrize(
    "field,value",
    [
        ("max_risk_per_trade_pct", ABS_MAX_RISK_PER_TRADE_PCT + 0.01),
        ("max_risk_per_trade_pct", 25.0),
        ("max_daily_drawdown_pct", ABS_MAX_DAILY_DRAWDOWN_PCT + 0.01),
        ("max_total_drawdown_pct", 50.0),
        ("max_position_notional_pct", 100.0),
        ("max_portfolio_risk_pct", 30.0),
        ("max_leverage", 5.0),
        ("max_open_positions", 50),
        ("min_reward_risk", 0.5),
    ],
)
def test_limits_above_the_hard_ceiling_are_rejected(field, value):
    """Config can only tighten. Loosening past a ceiling must fail to load."""
    with pytest.raises(ValidationError):
        RiskLimits(**{field: value})


def test_limits_below_the_ceiling_are_accepted():
    limits = RiskLimits(max_risk_per_trade_pct=0.5, max_daily_drawdown_pct=2.0)
    assert limits.max_risk_per_trade_pct == 0.5


def test_incoherent_limit_combinations_are_rejected():
    with pytest.raises(ValidationError):
        RiskLimits(max_risk_per_trade_pct=2.0, max_portfolio_risk_pct=1.0)
    with pytest.raises(ValidationError):
        RiskLimits(min_stop_distance_pct=10.0, max_stop_distance_pct=5.0)


# -- position sizing --------------------------------------------------------


def test_sizing_never_risks_more_than_the_per_trade_limit(account):
    """The core promise: an approved trade cannot exceed the risk budget."""
    rm = RiskManager(RiskLimits(max_risk_per_trade_pct=1.0,
                                max_position_notional_pct=25.0))
    rm.on_equity_update(account.equity, NOW)
    # A tight stop makes the risk-based size large; the cap must still bind.
    signal = make_signal(entry=50_000, stop=49_900, take_profit=50_400, ts=NOW)
    decision = rm.evaluate(signal, account, now=NOW)
    assert decision.approved, decision.rationale
    assert decision.risk_pct_of_equity <= 1.0 + 1e-9
    assert decision.quantity > 0


def test_sizing_accounts_for_fees_and_slippage(account):
    """Sizing off the raw stop distance would over-risk by the cost of trading."""
    limits = RiskLimits(max_risk_per_trade_pct=1.0, max_position_notional_pct=25.0,
                        fee_rate=0.001, slippage_buffer_bps=5.0)
    rm = RiskManager(limits)
    rm.on_equity_update(account.equity, NOW)
    signal = make_signal(entry=50_000, stop=49_500, take_profit=51_000, ts=NOW)
    decision = rm.evaluate(signal, account, now=NOW)

    naive_qty = (account.equity * 0.01) / abs(50_000 - 49_500)
    assert decision.quantity < naive_qty, "costs must reduce the approved size"


def test_notional_cap_binds_before_the_risk_budget(account):
    rm = RiskManager(RiskLimits(max_risk_per_trade_pct=2.0,
                                max_position_notional_pct=10.0))
    rm.on_equity_update(account.equity, NOW)
    signal = make_signal(entry=50_000, stop=49_900, take_profit=50_300, ts=NOW)
    decision = rm.evaluate(signal, account, now=NOW)
    assert decision.approved
    assert decision.notional <= account.equity * 0.10 + 1e-6


def test_size_is_quantized_down_to_the_lot_size(account, market):
    rm = RiskManager(RiskLimits())
    rm.on_equity_update(account.equity, NOW)
    decision = rm.evaluate(make_signal(ts=NOW), account, market, now=NOW)
    assert decision.approved
    steps = decision.quantity / market.amount_step
    assert abs(steps - round(steps)) < 1e-6, "quantity is not a whole number of lots"


def test_quantize_down_never_rounds_up():
    assert quantize_down(0.123456789, 0.001) == pytest.approx(0.123)
    assert quantize_down(0.9999, 1.0) == 0.0
    assert quantize_down(5.0, None) == 5.0


def test_order_below_venue_minimum_notional_is_rejected(market):
    # 20% of 30 USDT is a 6 USDT position -- under Binance's 10 USDT minimum.
    tiny = AccountState(equity=30.0, free_balance=30.0)
    rm = RiskManager(RiskLimits())
    rm.on_equity_update(tiny.equity, NOW)
    decision = rm.evaluate(make_signal(ts=NOW), tiny, market, now=NOW)
    assert not decision.approved
    assert "notional_below_min" in [c.value for c in decision.blocking_codes]


# -- signal geometry --------------------------------------------------------


def test_stop_on_the_wrong_side_is_rejected(account):
    rm = RiskManager()
    rm.on_equity_update(account.equity, NOW)
    bad = make_signal(side=Side.BUY, entry=50_000, stop=51_000, ts=NOW)
    decision = rm.evaluate(bad, account, now=NOW)
    assert not decision.approved
    assert "stop_on_wrong_side" in [c.value for c in decision.blocking_codes]
    assert decision.quantity == 0


def test_reward_risk_below_the_minimum_is_rejected(account):
    rm = RiskManager(RiskLimits(min_reward_risk=2.0))
    rm.on_equity_update(account.equity, NOW)
    poor = make_signal(entry=50_000, stop=49_000, take_profit=50_500, ts=NOW)
    decision = rm.evaluate(poor, account, now=NOW)
    assert not decision.approved
    assert "reward_risk_too_low" in [c.value for c in decision.blocking_codes]


def test_stale_signals_are_rejected(account):
    rm = RiskManager(RiskLimits(max_signal_age_s=60))
    rm.on_equity_update(account.equity, NOW)
    old = make_signal(ts=NOW - timedelta(minutes=10))
    decision = rm.evaluate(old, account, now=NOW)
    assert not decision.approved
    assert "stale_signal" in [c.value for c in decision.blocking_codes]


def test_a_skip_signal_is_never_approved(account):
    rm = RiskManager()
    rm.on_equity_update(account.equity, NOW)
    skip = make_signal(decision=SignalDecision.SKIP, score=0.2, ts=NOW)
    assert not rm.evaluate(skip, account, now=NOW).approved


def test_every_violation_is_collected_not_just_the_first(account):
    """The journal needs the whole picture, not the first thing that failed."""
    rm = RiskManager(RiskLimits(min_reward_risk=3.0, max_signal_age_s=1))
    rm.on_equity_update(account.equity, NOW)
    bad = make_signal(entry=50_000, stop=49_990, take_profit=50_010,
                      ts=NOW - timedelta(minutes=5))
    decision = rm.evaluate(bad, account, now=NOW)
    codes = {c.value for c in decision.blocking_codes}
    assert {"stale_signal", "reward_risk_too_low", "stop_too_tight"} <= codes


# -- circuit breakers -------------------------------------------------------


def test_daily_drawdown_breaker_halts_trading(account):
    rm = RiskManager(RiskLimits(max_daily_drawdown_pct=5.0))
    rm.on_equity_update(10_000.0, NOW)
    assert not rm.state.halted

    tripped = rm.on_equity_update(9_499.0, NOW + timedelta(hours=1))  # -5.01%
    assert rm.state.halted
    assert [v.code.value for v in tripped] == ["daily_drawdown_breached"]

    decision = rm.evaluate(make_signal(ts=NOW + timedelta(hours=1)),
                           AccountState(equity=9_499.0, free_balance=9_499.0),
                           now=NOW + timedelta(hours=1))
    assert not decision.approved
    assert decision.quantity == 0


def test_daily_breaker_clears_on_the_next_utc_day(account):
    rm = RiskManager(RiskLimits(max_daily_drawdown_pct=5.0))
    rm.on_equity_update(10_000.0, NOW)
    rm.on_equity_update(9_400.0, NOW + timedelta(hours=2))
    assert rm.state.halted

    rm.on_equity_update(9_400.0, NOW + timedelta(days=1))
    assert not rm.state.halted
    assert rm.state.day_start_equity == 9_400.0
    assert rm.state.day_trade_count == 0


def test_total_drawdown_breaker_survives_the_day_rollover():
    """A peak-to-trough breach is not a daily problem and must not self-clear."""
    rm = RiskManager(RiskLimits(max_total_drawdown_pct=10.0,
                                max_daily_drawdown_pct=5.0))
    rm.on_equity_update(10_000.0, NOW)
    rm.on_equity_update(8_900.0, NOW + timedelta(hours=1))  # -11% from peak
    assert rm.state.halted

    rm.on_equity_update(8_900.0, NOW + timedelta(days=1))
    assert rm.state.halted, "peak drawdown halt must not clear at midnight"


def test_consecutive_losses_trigger_a_cooldown(account):
    limits = RiskLimits(max_consecutive_losses=2, consecutive_loss_cooldown_hours=6)
    rm = RiskManager(limits)
    rm.on_equity_update(10_000.0, NOW)
    rm.state.consecutive_losses = 2

    decision = rm.evaluate(make_signal(ts=NOW), account, now=NOW)
    assert not decision.approved
    assert rm.state.halted and rm.state.halted_until is not None

    # The cooldown is time-boxed and lifts on its own.
    later = NOW + timedelta(hours=7)
    rm.on_equity_update(10_000.0, later)
    assert not rm.state.halted


def test_daily_trade_count_limit(account):
    rm = RiskManager(RiskLimits(max_trades_per_day=2))
    rm.on_equity_update(10_000.0, NOW)
    rm.register_entry(NOW)
    rm.register_entry(NOW)
    decision = rm.evaluate(make_signal(ts=NOW), account, now=NOW)
    assert "max_trades_per_day" in [c.value for c in decision.blocking_codes]


def test_portfolio_risk_budget_blocks_the_next_entry():
    # The held position already risks 1% of a 10k account; the new trade's own
    # risk (capped by the notional limit to ~0.45%) pushes the total past 1.2%.
    limits = RiskLimits(max_risk_per_trade_pct=1.0, max_portfolio_risk_pct=1.2,
                        max_open_positions=5)
    rm = RiskManager(limits)
    held = Position(symbol="ETH/USDT", side=Side.BUY, quantity=1.0,
                    entry_price=3_000.0, stop_price=2_900.0)
    account = AccountState(equity=10_000.0, free_balance=7_000.0, positions=(held,))
    rm.on_equity_update(account.equity, NOW)
    decision = rm.evaluate(make_signal(ts=NOW), account, now=NOW)
    assert not decision.approved
    assert "portfolio_risk_exceeded" in [c.value for c in decision.blocking_codes]


def test_duplicate_symbol_position_is_blocked():
    held = Position(symbol="BTC/USDT", side=Side.BUY, quantity=0.01,
                    entry_price=50_000.0, stop_price=49_000.0)
    account = AccountState(equity=100_000.0, free_balance=90_000.0, positions=(held,))
    rm = RiskManager()
    rm.on_equity_update(account.equity, NOW)
    decision = rm.evaluate(make_signal(ts=NOW), account, now=NOW)
    assert "duplicate_position" in [c.value for c in decision.blocking_codes]


def test_max_open_positions_is_enforced():
    positions = tuple(
        Position(symbol=f"C{i}/USDT", side=Side.BUY, quantity=1.0,
                 entry_price=100.0, stop_price=99.9)
        for i in range(3)
    )
    account = AccountState(equity=1_000_000.0, free_balance=900_000.0,
                           positions=positions)
    rm = RiskManager(RiskLimits(max_open_positions=3))
    rm.on_equity_update(account.equity, NOW)
    decision = rm.evaluate(make_signal(ts=NOW), account, now=NOW)
    assert "max_open_positions" in [c.value for c in decision.blocking_codes]


# -- persistence ------------------------------------------------------------


def test_halt_survives_a_restart(tmp_path):
    """Restarting the process must not hand the strategy a fresh daily budget."""
    path = tmp_path / "risk_state.json"
    rm = RiskManager(RiskLimits(max_daily_drawdown_pct=5.0), state_path=path)
    rm.on_equity_update(10_000.0, NOW)
    rm.on_equity_update(9_000.0, NOW + timedelta(hours=1))
    assert rm.state.halted

    revived = RiskManager(RiskLimits(max_daily_drawdown_pct=5.0), state_path=path)
    assert revived.state.halted
    assert revived.state.halt_code.value == "daily_drawdown_breached"
    assert revived.state.day_start_equity == 10_000.0


def test_reset_halt_clears_state_and_losses(tmp_path):
    path = tmp_path / "risk_state.json"
    rm = RiskManager(RiskLimits(max_daily_drawdown_pct=5.0), state_path=path)
    rm.on_equity_update(10_000.0, NOW)
    rm.on_equity_update(9_000.0, NOW + timedelta(hours=1))
    rm.state.consecutive_losses = 3
    rm.reset_halt()

    revived = RiskManager(state_path=path)
    assert not revived.state.halted
    assert revived.state.consecutive_losses == 0


def test_closing_a_loser_increments_the_streak_and_a_winner_resets_it():
    rm = RiskManager()
    rm.on_equity_update(10_000.0, NOW)
    loser = Trade(symbol="BTC/USDT", side=Side.BUY, quantity=0.1,
                  entry_price=50_000.0, exit_price=49_000.0, opened_at=NOW,
                  closed_at=NOW, gross_pnl=-100.0, fees=10.0, net_pnl=-110.0,
                  return_pct=-2.2, exit_reason="stop_loss")
    rm.register_trade_closed(loser, 9_890.0, NOW)
    assert rm.state.consecutive_losses == 1

    winner = loser.model_copy(update={"net_pnl": 200.0, "exit_reason": "take_profit"})
    rm.register_trade_closed(winner, 10_090.0, NOW)
    assert rm.state.consecutive_losses == 0


def test_status_reports_the_numbers_an_operator_needs():
    rm = RiskManager()
    rm.on_equity_update(10_000.0, NOW)
    rm.on_equity_update(9_800.0, NOW + timedelta(hours=1))
    status = rm.status()
    assert status["day_drawdown_pct"] == pytest.approx(2.0)
    assert status["halted"] is False
    assert status["day_drawdown_limit_pct"] == 5.0
