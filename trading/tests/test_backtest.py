"""Backtester: no lookahead, honest costs, and live risk limits still binding."""

from __future__ import annotations

from datetime import timedelta

import pytest

from conftest import make_rows
from ledgerai_trader.backtest import Backtester
from ledgerai_trader.config import ExecutionConfig, StrategyConfig
from ledgerai_trader.market_data import series_from_rows, timeframe_seconds
from ledgerai_trader.models import OHLCVSeries
from ledgerai_trader.risk import RiskLimits

SYMBOL = "BTC/USDT"


def build_series(n=600, drift=0.002, wobble=1.5, volume=1_000.0) -> dict[str, OHLCVSeries]:
    return {
        "1h": series_from_rows(SYMBOL, "1h", make_rows(
            n, "1h", drift=drift, wobble=wobble, volume=volume)),
        "4h": series_from_rows(SYMBOL, "4h", make_rows(
            n // 4, "4h", drift=drift * 4, wobble=wobble, volume=volume)),
    }


def make_tester(**kwargs) -> Backtester:
    defaults = dict(
        strategy_config=StrategyConfig(volume_multiple=0.5),
        risk_limits=RiskLimits(),
        execution_config=ExecutionConfig(assumed_slippage_bps=5.0),
        initial_equity=10_000.0,
    )
    return Backtester(**{**defaults, **kwargs})


# -- mechanics --------------------------------------------------------------


def test_a_backtest_runs_end_to_end_and_reports():
    report = make_tester().run(build_series(), SYMBOL)
    assert report.bars > 0
    assert report.signals_evaluated > 0
    assert report.symbol == SYMBOL
    assert report.summary()


def test_results_are_deterministic():
    """Same input, same numbers -- otherwise no result can be trusted."""
    series = build_series()
    a, b = make_tester().run(series, SYMBOL), make_tester().run(series, SYMBOL)
    assert a.final_equity == b.final_equity
    assert a.trades == b.trades and a.total_fees == b.total_fees


def test_the_entry_timeframe_must_be_present():
    with pytest.raises(ValueError, match="entry timeframe"):
        make_tester().run({"15m": build_series()["1h"]}, SYMBOL)


def test_no_lookahead_on_the_confirmation_timeframe():
    """Only confirmation bars that had CLOSED by the entry bar's close are visible."""
    bt = make_tester()
    confirm = build_series()["4h"]
    step = timeframe_seconds("4h")
    third_close = confirm.candles[2].ts + timedelta(seconds=step)

    assert bt._closed_by(confirm, third_close) == 3
    assert bt._closed_by(confirm, third_close - timedelta(seconds=1)) == 2
    assert bt._closed_by(confirm, confirm.candles[0].ts) == 0


# -- cost accounting --------------------------------------------------------


def test_fees_and_slippage_are_charged_and_reported():
    report = make_tester().run(build_series(), SYMBOL)
    if report.trades == 0:
        pytest.skip("no trades generated on this fixture")
    assert report.total_fees > 0
    assert report.total_slippage_cost > 0
    assert report.cost_drag_pct > 0


def test_higher_costs_produce_a_worse_result():
    """A cost model that does not bite is not modelling anything."""
    series = build_series()
    cheap = make_tester(execution_config=ExecutionConfig(assumed_slippage_bps=1.0),
                   risk_limits=RiskLimits(fee_rate=0.0001)).run(series, SYMBOL)
    dear = make_tester(execution_config=ExecutionConfig(assumed_slippage_bps=50.0),
                  risk_limits=RiskLimits(fee_rate=0.005)).run(series, SYMBOL)
    if cheap.trades == 0:
        pytest.skip("no trades generated on this fixture")
    assert dear.total_fees + dear.total_slippage_cost > \
        cheap.total_fees + cheap.total_slippage_cost


def test_the_equity_curve_starts_at_the_initial_equity():
    report = make_tester(initial_equity=25_000.0).run(build_series(), SYMBOL)
    assert report.initial_equity == 25_000.0
    assert report.equity_curve[0][1] == pytest.approx(25_000.0)


def test_max_drawdown_is_never_negative():
    report = make_tester().run(build_series(drift=-0.002), SYMBOL)
    assert report.max_drawdown_pct >= 0
    assert report.max_drawdown_quote >= 0


# -- risk limits stay live inside the backtest ------------------------------

def test_risk_limits_bind_during_the_backtest():
    """The backtest must use the real RiskManager, not a permissive stand-in."""
    strict = make_tester(risk_limits=RiskLimits(max_trades_per_day=1))
    loose = make_tester(risk_limits=RiskLimits(max_trades_per_day=25))
    series = build_series()
    strict_report = strict.run(series, SYMBOL)
    loose_report = loose.run(series, SYMBOL)
    assert strict_report.trades <= loose_report.trades
    assert strict_report.risk_rejections >= loose_report.risk_rejections


def test_an_unreachable_reward_risk_blocks_every_trade():
    report = make_tester(
        strategy_config=StrategyConfig(volume_multiple=0.5, target_reward_risk=1.2),
        risk_limits=RiskLimits(min_reward_risk=5.0),
    ).run(build_series(), SYMBOL)
    assert report.trades == 0
    assert report.risk_rejections > 0


def test_skipped_signals_are_counted_separately_from_rejections():
    report = make_tester(
        strategy_config=StrategyConfig(volume_multiple=99.0)  # nothing passes volume
    ).run(build_series(), SYMBOL)
    assert report.signals_skipped == report.signals_evaluated
    assert report.trades == 0


# -- trade mechanics --------------------------------------------------------


def test_a_bar_spanning_both_stop_and_target_is_treated_as_a_stop():
    """Within one bar the path is unknown; assuming the win inflates every result."""
    from ledgerai_trader.backtest import _OpenTrade
    from ledgerai_trader.models import Candle, Position, Side, utc_now

    bt = make_tester()
    position = Position(symbol=SYMBOL, side=Side.BUY, quantity=1.0,
                        entry_price=100.0, stop_price=95.0, take_profit_price=110.0)
    trade = _OpenTrade(position=position, units=1.0, entry_fee=0.0,
                       entry_slippage_cost=0.0, risk_at_entry=5.0)
    spanning = Candle(ts=utc_now(), open=100.0, high=111.0, low=94.0,
                      close=105.0, volume=10.0)
    price, reason = bt._exit_for_bar(trade, spanning)
    assert reason == "stop_loss" and price == 95.0


def test_max_bars_in_trade_forces_an_exit():
    """A one-bar cap should leave the system barely exposed at all."""
    forced = make_tester(max_bars_in_trade=1).run(build_series(), SYMBOL)
    if forced.trades == 0:
        pytest.skip("no trades generated on this fixture")
    unforced = make_tester().run(build_series(), SYMBOL)
    assert forced.exposure_pct < unforced.exposure_pct


def test_a_market_crash_is_contained_by_stops_and_position_sizing():
    """The whole thesis in one assertion.

    Price falls >80% from its peak. Because every position is sized to risk ~1%
    to a measured stop and capped at 20% of equity, the *account* must barely
    notice. If this ever regresses, sizing or stop handling is broken.
    """
    rows = make_rows(400, "1h", drift=0.004, wobble=1.5)
    last_ts, price = rows[-1][0], rows[-1][4]
    for i in range(1, 60):  # bolt a sharp sell-off onto the end of the uptrend
        prev, price = price, price * 0.97
        rows.append([last_ts + i * 3_600_000, prev, prev * 1.001, price * 0.999,
                     price, 1_000.0])
    crash = {
        "1h": series_from_rows(SYMBOL, "1h", rows),
        "4h": series_from_rows(SYMBOL, "4h", make_rows(
            120, "4h", drift=0.016, wobble=1.5)),
    }
    peak_price = max(r[4] for r in rows)
    price_drawdown_pct = 100.0 * (peak_price - rows[-1][4]) / peak_price
    assert price_drawdown_pct > 80.0, "fixture should be a severe crash"

    report = make_tester().run(crash, SYMBOL)
    assert report.max_drawdown_pct < 5.0, (
        f"account drew down {report.max_drawdown_pct:.2f}% on an "
        f"{price_drawdown_pct:.0f}% price crash"
    )
    assert report.trades > 0, "the fixture should actually have traded"


def test_an_open_position_is_closed_at_the_end_of_the_data():
    """A report with a dangling position would overstate or hide the outcome."""
    report = make_tester().run(build_series(), SYMBOL)
    curve_end = report.equity_curve[-1][1]
    assert report.final_equity == pytest.approx(curve_end)


def test_r_multiples_are_recorded_for_closed_trades():
    report = make_tester().run(build_series(), SYMBOL)
    if report.trades == 0:
        pytest.skip("no trades generated on this fixture")
    assert report.avg_r_multiple is not None
