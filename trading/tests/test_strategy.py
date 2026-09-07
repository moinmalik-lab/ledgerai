"""Strategy: multi-factor gating, mandatory vetoes, and no lookahead."""

from __future__ import annotations

import pytest

from conftest import make_snapshot
from ledgerai_trader.config import StrategyConfig
from ledgerai_trader.market_data import series_from_rows
from ledgerai_trader.models import MarketSnapshot, Side, SignalDecision
from ledgerai_trader.strategy import MultiFactorTrendStrategy


def test_a_clean_uptrend_produces_a_long_signal():
    strategy = MultiFactorTrendStrategy(StrategyConfig(volume_multiple=0.5))
    signal = strategy.evaluate(make_snapshot(drift=0.004, wobble=1.0))
    assert signal.side is Side.BUY
    assert signal.decision is SignalDecision.PROCEED, signal.rationale
    assert signal.score >= strategy.config.min_score


def test_a_downtrend_is_skipped_when_shorts_are_disabled():
    """Spot-only means no short. The mandatory trend factors must veto."""
    strategy = MultiFactorTrendStrategy(StrategyConfig(allow_shorts=False))
    signal = strategy.evaluate(make_snapshot(drift=-0.004, wobble=1.0))
    assert signal.side is Side.BUY
    assert signal.decision is SignalDecision.SKIP
    assert "htf_trend" in signal.failed_factors


def test_shorts_are_taken_only_when_explicitly_enabled():
    strategy = MultiFactorTrendStrategy(
        StrategyConfig(allow_shorts=True, volume_multiple=0.5)
    )
    signal = strategy.evaluate(make_snapshot(drift=-0.004, wobble=1.0))
    assert signal.side is Side.SELL
    assert signal.stop_price > signal.entry_price
    assert signal.take_profit_price < signal.entry_price


def test_every_signal_carries_a_full_factor_breakdown():
    """Auditability: a decision must explain itself without a re-run."""
    signal = MultiFactorTrendStrategy().evaluate(make_snapshot(drift=0.003))
    names = {f.name for f in signal.factors}
    assert names == {
        "data_sufficiency", "htf_trend", "entry_trend", "volume",
        "momentum", "volatility", "structure",
    }
    assert signal.rationale
    for factor in signal.factors:
        assert factor.detail, f"{factor.name} has no human-readable detail"


def test_a_failed_mandatory_factor_vetoes_a_high_score():
    """Score alone can never carry a setup past a mandatory check."""
    strategy = MultiFactorTrendStrategy(
        StrategyConfig(min_score=0.1, volume_multiple=50.0)  # volume can't pass
    )
    signal = strategy.evaluate(make_snapshot(drift=0.004))
    assert signal.score >= 0.1
    assert signal.decision is SignalDecision.SKIP
    assert "volume" in signal.failed_factors
    assert "mandatory" in signal.rationale


def test_low_volume_alone_blocks_an_otherwise_perfect_trend():
    strategy = MultiFactorTrendStrategy(StrategyConfig(volume_multiple=10.0))
    signal = strategy.evaluate(make_snapshot(drift=0.004, wobble=1.0))
    assert signal.decision is SignalDecision.SKIP
    assert "volume" in signal.failed_factors


def test_insufficient_history_is_a_skip_not_a_crash():
    strategy = MultiFactorTrendStrategy()
    snapshot = make_snapshot(n=20)
    signal = strategy.evaluate(snapshot)
    assert signal.decision is SignalDecision.SKIP
    assert "data_sufficiency" in signal.failed_factors
    assert "insufficient history" in signal.rationale


def test_stop_and_target_derive_from_measured_volatility():
    cfg = StrategyConfig(atr_stop_multiple=2.0, target_reward_risk=2.0,
                         volume_multiple=0.5)
    signal = MultiFactorTrendStrategy(cfg).evaluate(make_snapshot(drift=0.003, wobble=1.0))
    assert signal.atr is not None and signal.atr > 0
    assert signal.stop_distance == pytest.approx(2.0 * signal.atr, rel=1e-6)
    assert signal.reward_risk == pytest.approx(2.0, rel=1e-6)
    assert signal.stop_price < signal.entry_price < signal.take_profit_price


def test_a_missing_timeframe_is_reported_clearly():
    snapshot = make_snapshot()
    stripped = MarketSnapshot(
        symbol=snapshot.symbol, ts=snapshot.ts, last_price=snapshot.last_price,
        series={"1h": snapshot.series["1h"]},
    )
    with pytest.raises(KeyError, match="4h"):
        MultiFactorTrendStrategy(StrategyConfig()).evaluate(stripped)


def test_breakout_level_excludes_the_current_bar():
    """A bar compared against a window containing itself always 'breaks out'."""
    strategy = MultiFactorTrendStrategy(StrategyConfig())
    snapshot = make_snapshot(drift=0.004)
    features = strategy._features(snapshot.series["1h"])
    highs = snapshot.series["1h"].highs
    expected = max(highs[-1 - strategy.config.breakout_lookback:-1])
    assert features["prior_high"] == pytest.approx(expected)


def test_evaluation_is_deterministic():
    snapshot = make_snapshot(drift=0.003, wobble=1.0)
    strategy = MultiFactorTrendStrategy(StrategyConfig(volume_multiple=0.5))
    a, b = strategy.evaluate(snapshot), strategy.evaluate(snapshot)
    assert a.score == b.score
    assert a.decision == b.decision
    assert a.stop_price == b.stop_price


def test_flat_market_fails_the_volatility_floor():
    strategy = MultiFactorTrendStrategy(StrategyConfig(min_atr_pct=5.0))
    signal = strategy.evaluate(make_snapshot(drift=0.001))
    volatility = next(f for f in signal.factors if f.name == "volatility")
    assert not volatility.passed
