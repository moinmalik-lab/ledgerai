"""Strategy logic -- multi-factor, multi-timeframe trend continuation.

The point of this module is not the particular indicator set; it is the shape of
the contract. A signal is only ever emitted with:

* a per-factor breakdown that says what each check observed and needed,
* mandatory factors that can veto regardless of the aggregate score,
* an explicit stop and target derived from measured volatility, not a guess.

Both outcomes are returned as a :class:`Signal` -- a skip is a decision and gets
journalled like any other. Nothing here touches sizing or the account; that is
the risk layer's job.
"""

from __future__ import annotations

import numpy as np

from .config import StrategyConfig
from .indicators import atr, ema, rolling_max, rolling_min, rsi, sma
from .models import (
    FactorResult,
    MarketSnapshot,
    OHLCVSeries,
    Side,
    Signal,
    SignalDecision,
)

#: Used only to keep a data-starved SKIP signal structurally valid. Never traded:
#: the mandatory data_sufficiency factor fails, so the signal cannot be approved.
_PLACEHOLDER_STOP_FRACTION = 0.01


class MultiFactorTrendStrategy:
    """Trend continuation confirmed on a higher timeframe.

    Long setup (short is the mirror image, and only if ``allow_shorts``):

    ==================  =========  ==================================================
    Factor              Mandatory  Passes when
    ==================  =========  ==================================================
    data_sufficiency    yes        every indicator has warmed up
    htf_trend           yes        fast EMA above slow EMA on the confirmation TF
    entry_trend         yes        fast EMA above slow EMA and price above fast EMA
    volume              yes        last bar's volume clears its moving average
    momentum            no         RSI inside the entry band -- with room to run
    volatility          no         ATR%% inside the tradeable band
    structure           no         close breaks the prior N-bar extreme
    ==================  =========  ==================================================
    """

    name = "multi_factor_trend"

    def __init__(self, config: StrategyConfig | None = None) -> None:
        self.config = config or StrategyConfig()

    # -- public API -------------------------------------------------------

    def evaluate(self, snapshot: MarketSnapshot) -> Signal:
        """Score *snapshot* and return a PROCEED or SKIP signal."""
        cfg = self.config
        entry_series = snapshot.tf(cfg.entry_timeframe)
        confirm_series = snapshot.tf(cfg.confirm_timeframe)
        price = snapshot.last_price

        ready, missing = self._warmed_up(entry_series, confirm_series)
        if not ready:
            return self._skip_for_data(snapshot, missing)

        e = self._features(entry_series)
        c = self._features(confirm_series)

        side = self._direction(e, c)
        factors = self._score_factors(side, e, c, entry_series)

        score = self._weighted_score(factors)
        mandatory_ok = all(f.passed for f in factors if f.mandatory)
        proceed = mandatory_ok and score >= cfg.min_score

        stop_distance = cfg.atr_stop_multiple * e["atr"]
        stop = price - side.sign * stop_distance
        target = price + side.sign * stop_distance * cfg.target_reward_risk

        # A stop through zero means the ATR is nonsense relative to price;
        # refuse rather than emit an unusable geometry.
        if stop <= 0 or target <= 0:
            proceed = False
            stop = max(stop, price * _PLACEHOLDER_STOP_FRACTION)
            target = max(target, price * (1 + _PLACEHOLDER_STOP_FRACTION))

        return Signal(
            ts=snapshot.ts,
            symbol=snapshot.symbol,
            strategy=self.name,
            timeframe=cfg.entry_timeframe,
            side=side,
            decision=SignalDecision.PROCEED if proceed else SignalDecision.SKIP,
            score=round(score, 4),
            entry_price=price,
            stop_price=stop,
            take_profit_price=target,
            atr=e["atr"],
            factors=tuple(factors),
            rationale=self._rationale(side, score, factors, proceed, mandatory_ok, e),
        )

    # -- internals --------------------------------------------------------

    def _warmup_bars(self) -> int:
        cfg = self.config
        return max(cfg.ema_slow, cfg.rsi_period + 1, cfg.atr_period,
                   cfg.volume_ma_period, cfg.breakout_lookback) + 2

    def _warmed_up(
        self, entry: OHLCVSeries, confirm: OHLCVSeries
    ) -> tuple[bool, str]:
        need = self._warmup_bars()
        if len(entry) < need:
            return False, f"{entry.timeframe} has {len(entry)} candles, needs {need}"
        if len(confirm) < need:
            return False, f"{confirm.timeframe} has {len(confirm)} candles, needs {need}"
        return True, ""

    def _features(self, series: OHLCVSeries) -> dict[str, float]:
        """Latest value of every indicator this strategy consults."""
        cfg = self.config
        closes = np.asarray(series.closes, dtype=float)
        highs = np.asarray(series.highs, dtype=float)
        lows = np.asarray(series.lows, dtype=float)
        volumes = np.asarray(series.volumes, dtype=float)

        atr_now = float(atr(highs, lows, closes, cfg.atr_period)[-1])
        close = float(closes[-1])
        return {
            "close": close,
            "ema_fast": float(ema(closes, cfg.ema_fast)[-1]),
            "ema_slow": float(ema(closes, cfg.ema_slow)[-1]),
            "rsi": float(rsi(closes, cfg.rsi_period)[-1]),
            "atr": atr_now,
            "atr_pct": 100.0 * atr_now / close if close else float("nan"),
            "volume": float(volumes[-1]),
            "volume_ma": float(sma(volumes, cfg.volume_ma_period)[-1]),
            # Breakout levels exclude the current bar: comparing a bar's close to
            # a window that contains that same bar is trivially self-confirming.
            "prior_high": float(rolling_max(highs[:-1], cfg.breakout_lookback)[-1]),
            "prior_low": float(rolling_min(lows[:-1], cfg.breakout_lookback)[-1]),
        }

    def _direction(self, e: dict[str, float], c: dict[str, float]) -> Side:
        """Trade with the higher timeframe; default long when shorts are off."""
        bearish = c["ema_fast"] < c["ema_slow"] and e["ema_fast"] < e["ema_slow"]
        if bearish and self.config.allow_shorts:
            return Side.SELL
        return Side.BUY

    def _score_factors(
        self, side: Side, e: dict[str, float], c: dict[str, float],
        entry_series: OHLCVSeries,
    ) -> list[FactorResult]:
        cfg = self.config
        sign = side.sign
        htf_spread = sign * (c["ema_fast"] - c["ema_slow"])
        entry_spread = sign * (e["ema_fast"] - e["ema_slow"])
        price_vs_fast = sign * (e["close"] - e["ema_fast"])
        breakout_level = e["prior_high"] if side is Side.BUY else e["prior_low"]
        breakout_edge = sign * (e["close"] - breakout_level)
        rsi_ok = cfg.rsi_min_entry <= e["rsi"] <= cfg.rsi_max_entry
        if side is Side.SELL:  # mirror the band around 50 for shorts
            rsi_ok = (100 - cfg.rsi_max_entry) <= e["rsi"] <= (100 - cfg.rsi_min_entry)

        return [
            FactorResult(
                name="data_sufficiency", passed=True, mandatory=True,
                value=float(len(entry_series)), threshold=float(self._warmup_bars()),
                detail="all indicators warmed up",
            ),
            FactorResult(
                name="htf_trend", passed=htf_spread > 0, mandatory=True, weight=2.0,
                value=htf_spread, threshold=0.0,
                detail=f"{cfg.confirm_timeframe} EMA{cfg.ema_fast} vs EMA{cfg.ema_slow} "
                       f"aligned with a {side.value}",
            ),
            FactorResult(
                name="entry_trend",
                passed=entry_spread > 0 and price_vs_fast > 0, mandatory=True, weight=2.0,
                value=entry_spread, threshold=0.0,
                detail=f"{cfg.entry_timeframe} EMAs aligned and price on the "
                       f"{side.value} side of EMA{cfg.ema_fast}",
            ),
            FactorResult(
                name="volume",
                passed=bool(e["volume"] >= e["volume_ma"] * cfg.volume_multiple),
                mandatory=True, weight=1.0,
                value=e["volume"], threshold=e["volume_ma"] * cfg.volume_multiple,
                detail=f"participation vs {cfg.volume_ma_period}-bar average "
                       f"x{cfg.volume_multiple:g}",
            ),
            FactorResult(
                name="momentum", passed=bool(rsi_ok), weight=1.0,
                value=e["rsi"], threshold=cfg.rsi_max_entry,
                detail=f"RSI{cfg.rsi_period} inside the entry band "
                       f"[{cfg.rsi_min_entry:g}, {cfg.rsi_max_entry:g}]",
            ),
            FactorResult(
                name="volatility",
                passed=bool(cfg.min_atr_pct <= e["atr_pct"] <= cfg.max_atr_pct),
                weight=1.0, value=e["atr_pct"], threshold=cfg.max_atr_pct,
                detail=f"ATR% inside [{cfg.min_atr_pct:g}, {cfg.max_atr_pct:g}] -- "
                       "not dead, not disorderly",
            ),
            FactorResult(
                name="structure", passed=breakout_edge > 0, weight=1.0,
                value=e["close"], threshold=breakout_level,
                detail=f"close beyond the prior {cfg.breakout_lookback}-bar "
                       f"{'high' if side is Side.BUY else 'low'}",
            ),
        ]

    @staticmethod
    def _weighted_score(factors: list[FactorResult]) -> float:
        total = sum(f.weight for f in factors)
        if total <= 0:
            return 0.0
        return sum(f.weight for f in factors if f.passed) / total

    def _skip_for_data(self, snapshot: MarketSnapshot, missing: str) -> Signal:
        price = snapshot.last_price
        return Signal(
            ts=snapshot.ts, symbol=snapshot.symbol, strategy=self.name,
            timeframe=self.config.entry_timeframe, side=Side.BUY,
            decision=SignalDecision.SKIP, score=0.0, entry_price=price,
            stop_price=price * (1 - _PLACEHOLDER_STOP_FRACTION),
            take_profit_price=price * (1 + _PLACEHOLDER_STOP_FRACTION),
            factors=(
                FactorResult(
                    name="data_sufficiency", passed=False, mandatory=True,
                    detail=missing,
                ),
            ),
            rationale=f"insufficient history to evaluate: {missing}",
        )

    def _rationale(
        self, side: Side, score: float, factors: list[FactorResult],
        proceed: bool, mandatory_ok: bool, e: dict[str, float],
    ) -> str:
        cfg = self.config
        failed = [f.name for f in factors if not f.passed]
        head = (
            f"{side.value} setup scored {score:.2f} vs the {cfg.min_score:.2f} minimum "
            f"(ATR {e['atr']:.6g}, {e['atr_pct']:.2f}% of price; RSI {e['rsi']:.1f})"
        )
        if proceed:
            return f"{head}; all mandatory factors confirmed"
        if not mandatory_ok:
            vetoed = [f.name for f in factors if f.mandatory and not f.passed]
            return f"{head}; vetoed by mandatory factor(s): {', '.join(vetoed)}"
        return f"{head}; below threshold, failed: {', '.join(failed) or 'none'}"
