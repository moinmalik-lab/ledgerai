"""Technical indicators.

Pure numpy, no pandas: the outputs are plain float arrays aligned to the input
candles, with ``nan`` in the warm-up region. Every function is deterministic and
uses only data at or before index ``i`` to compute the value at ``i``, so the
same code is correct in a backtest and live -- no lookahead by construction.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]


def _as_array(values) -> Array:
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(f"expected a 1-D series, got shape {arr.shape}")
    return arr


def sma(values, period: int) -> Array:
    """Simple moving average. ``nan`` until *period* samples are available."""
    v = _as_array(values)
    if period < 1:
        raise ValueError("period must be >= 1")
    out = np.full(v.size, np.nan)
    if v.size < period:
        return out
    cumsum = np.cumsum(np.insert(v, 0, 0.0))
    out[period - 1:] = (cumsum[period:] - cumsum[:-period]) / period
    return out


def ema(values, period: int) -> Array:
    """Exponential moving average, seeded with the first SMA of *period*."""
    v = _as_array(values)
    if period < 1:
        raise ValueError("period must be >= 1")
    out = np.full(v.size, np.nan)
    if v.size < period:
        return out
    alpha = 2.0 / (period + 1.0)
    out[period - 1] = v[:period].mean()
    for i in range(period, v.size):
        out[i] = alpha * v[i] + (1.0 - alpha) * out[i - 1]
    return out


def rsi(values, period: int = 14) -> Array:
    """Wilder's RSI. Returns values in [0, 100]."""
    v = _as_array(values)
    out = np.full(v.size, np.nan)
    if v.size <= period:
        return out
    delta = np.diff(v)
    gains = np.where(delta > 0, delta, 0.0)
    losses = np.where(delta < 0, -delta, 0.0)

    avg_gain = gains[:period].mean()
    avg_loss = losses[:period].mean()
    out[period] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    for i in range(period + 1, v.size):
        avg_gain = (avg_gain * (period - 1) + gains[i - 1]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i - 1]) / period
        out[i] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    return out


def true_range(highs, lows, closes) -> Array:
    """True range. Index 0 is high-low, since there is no prior close."""
    h, l, c = _as_array(highs), _as_array(lows), _as_array(closes)
    if not (h.size == l.size == c.size):
        raise ValueError("high/low/close must be the same length")
    tr = np.empty(h.size)
    if h.size == 0:
        return tr
    tr[0] = h[0] - l[0]
    prev_close = c[:-1]
    tr[1:] = np.maximum.reduce([
        h[1:] - l[1:],
        np.abs(h[1:] - prev_close),
        np.abs(l[1:] - prev_close),
    ])
    return tr


def atr(highs, lows, closes, period: int = 14) -> Array:
    """Wilder's Average True Range."""
    tr = true_range(highs, lows, closes)
    out = np.full(tr.size, np.nan)
    if tr.size < period:
        return out
    out[period - 1] = tr[:period].mean()
    for i in range(period, tr.size):
        out[i] = (out[i - 1] * (period - 1) + tr[i]) / period
    return out


def rolling_max(values, period: int) -> Array:
    v = _as_array(values)
    out = np.full(v.size, np.nan)
    for i in range(period - 1, v.size):
        out[i] = v[i - period + 1:i + 1].max()
    return out


def rolling_min(values, period: int) -> Array:
    v = _as_array(values)
    out = np.full(v.size, np.nan)
    for i in range(period - 1, v.size):
        out[i] = v[i - period + 1:i + 1].min()
    return out


def slope(values, period: int) -> Array:
    """Change over *period* bars, as a fraction of the earlier value.

    Used as a coarse trend-strength read that is scale-free across symbols.
    """
    v = _as_array(values)
    out = np.full(v.size, np.nan)
    if v.size <= period:
        return out
    prior = v[:-period]
    with np.errstate(divide="ignore", invalid="ignore"):
        out[period:] = np.where(prior != 0, (v[period:] - prior) / np.abs(prior), np.nan)
    return out


def last_valid(values: Array) -> float | None:
    """Most recent non-``nan`` value, or ``None`` if the series never warmed up."""
    v = _as_array(values)
    finite = np.isfinite(v)
    if not finite.any():
        return None
    return float(v[np.flatnonzero(finite)[-1]])
