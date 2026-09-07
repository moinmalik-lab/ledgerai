"""Typed JSON objects for every stage of the pipeline.

Every object that crosses a module boundary -- market data, signals, risk
decisions, order intents, fills, journal entries -- is a pydantic model here.
That gives us validation at the boundary and a lossless JSON representation for
the audit trail, so any decision can be replayed from the journal alone.

Prices and quantities are ``float``. That is a deliberate trade-off for
interoperability with numpy indicators; every value that reaches the venue is
quantized through the market's precision rules in
:mod:`ledgerai_trader.exchange` before it is sent, and money is never compared
for exact equality.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


class Base(BaseModel):
    """Strict, immutable, JSON-round-trippable base for all domain objects."""

    model_config = ConfigDict(frozen=True, extra="forbid", use_enum_values=False)

    def to_json_dict(self) -> dict[str, Any]:
        """Plain JSON-safe dict -- enums as values, datetimes as ISO-8601 UTC."""
        return self.model_dump(mode="json")


# --------------------------------------------------------------------------
# Enums
# --------------------------------------------------------------------------


class TradingMode(str, Enum):
    BACKTEST = "backtest"
    PAPER = "paper"
    LIVE = "live"


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"

    @property
    def opposite(self) -> "Side":
        return Side.SELL if self is Side.BUY else Side.BUY

    @property
    def sign(self) -> int:
        """+1 for a long, -1 for a short. Used for PnL and stop-side math."""
        return 1 if self is Side.BUY else -1


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"


class SignalDecision(str, Enum):
    PROCEED = "proceed"
    SKIP = "skip"


class Severity(str, Enum):
    WARNING = "warning"
    REJECT = "reject"
    HALT = "halt"


class ViolationCode(str, Enum):
    """Stable machine-readable reasons. Never renumber -- the journal cites these."""

    # Circuit breakers / account level
    TRADING_HALTED = "trading_halted"
    DAILY_DRAWDOWN_BREACHED = "daily_drawdown_breached"
    TOTAL_DRAWDOWN_BREACHED = "total_drawdown_breached"
    CONSECUTIVE_LOSS_COOLDOWN = "consecutive_loss_cooldown"
    MAX_TRADES_PER_DAY = "max_trades_per_day"
    MAX_OPEN_POSITIONS = "max_open_positions"
    DUPLICATE_POSITION = "duplicate_position"
    PORTFOLIO_RISK_EXCEEDED = "portfolio_risk_exceeded"
    EQUITY_BELOW_FLOOR = "equity_below_floor"

    # Signal geometry
    STOP_ON_WRONG_SIDE = "stop_on_wrong_side"
    STOP_TOO_TIGHT = "stop_too_tight"
    STOP_TOO_WIDE = "stop_too_wide"
    REWARD_RISK_TOO_LOW = "reward_risk_too_low"
    INVALID_PRICE = "invalid_price"
    SIGNAL_SCORE_TOO_LOW = "signal_score_too_low"
    STALE_SIGNAL = "stale_signal"

    # Sizing
    SIZE_BELOW_MIN = "size_below_min"
    NOTIONAL_BELOW_MIN = "notional_below_min"
    NOTIONAL_CAP_APPLIED = "notional_cap_applied"
    INSUFFICIENT_FREE_BALANCE = "insufficient_free_balance"
    RISK_PER_TRADE_EXCEEDED = "risk_per_trade_exceeded"
    LEVERAGE_EXCEEDED = "leverage_exceeded"

    # Execution
    SLIPPAGE_EXCEEDED = "slippage_exceeded"
    STALE_MARKET_DATA = "stale_market_data"


class EventType(str, Enum):
    """Every journal line is one of these. Nothing happens off the record."""

    SESSION_START = "session_start"
    SESSION_STOP = "session_stop"
    MARKET_DATA = "market_data"
    SIGNAL_EVALUATED = "signal_evaluated"
    SIGNAL_SKIPPED = "signal_skipped"
    RISK_APPROVED = "risk_approved"
    RISK_REJECTED = "risk_rejected"
    ORDER_SUBMITTED = "order_submitted"
    ORDER_FILLED = "order_filled"
    ORDER_REJECTED = "order_rejected"
    ORDER_CANCELLED = "order_cancelled"
    POSITION_OPENED = "position_opened"
    POSITION_CLOSED = "position_closed"
    CIRCUIT_BREAKER_TRIPPED = "circuit_breaker_tripped"
    CIRCUIT_BREAKER_RESET = "circuit_breaker_reset"
    EQUITY_SNAPSHOT = "equity_snapshot"
    ERROR = "error"


# --------------------------------------------------------------------------
# Market data
# --------------------------------------------------------------------------


class Candle(Base):
    ts: datetime = Field(description="Candle OPEN time, UTC.")
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)

    @model_validator(mode="after")
    def _check_bounds(self) -> "Candle":
        if self.high < self.low:
            raise ValueError(f"high {self.high} < low {self.low}")
        if not (self.low <= self.open <= self.high):
            raise ValueError(f"open {self.open} outside [{self.low}, {self.high}]")
        if not (self.low <= self.close <= self.high):
            raise ValueError(f"close {self.close} outside [{self.low}, {self.high}]")
        return self


class OHLCVSeries(Base):
    symbol: str
    timeframe: str
    candles: tuple[Candle, ...]

    @field_validator("candles")
    @classmethod
    def _monotonic(cls, v: tuple[Candle, ...]) -> tuple[Candle, ...]:
        for a, b in zip(v, v[1:]):
            if b.ts <= a.ts:
                raise ValueError(f"candles not strictly increasing at {b.ts.isoformat()}")
        return v

    def __len__(self) -> int:
        return len(self.candles)

    @property
    def closes(self) -> list[float]:
        return [c.close for c in self.candles]

    @property
    def highs(self) -> list[float]:
        return [c.high for c in self.candles]

    @property
    def lows(self) -> list[float]:
        return [c.low for c in self.candles]

    @property
    def volumes(self) -> list[float]:
        return [c.volume for c in self.candles]

    @property
    def last(self) -> Candle:
        return self.candles[-1]


class MarketSnapshot(Base):
    """Everything the strategy is allowed to look at for one symbol, one instant.

    Keyed by timeframe so multi-timeframe confirmation is structurally possible
    rather than something a strategy has to go fetch for itself.
    """

    symbol: str
    ts: datetime
    series: dict[str, OHLCVSeries]
    last_price: float = Field(gt=0)
    quote_volume_24h: float | None = Field(default=None, ge=0)
    spread_bps: float | None = Field(default=None, ge=0)

    def tf(self, timeframe: str) -> OHLCVSeries:
        try:
            return self.series[timeframe]
        except KeyError as exc:
            raise KeyError(
                f"timeframe {timeframe!r} not in snapshot for {self.symbol}; "
                f"have {sorted(self.series)}"
            ) from exc


class MarketLimits(Base):
    """Venue trading rules for one symbol, normalised out of the CCXT market."""

    symbol: str
    base: str
    quote: str
    amount_min: float | None = None
    amount_max: float | None = None
    price_min: float | None = None
    cost_min: float | None = Field(default=None, description="Minimum order notional.")
    amount_step: float | None = Field(
        default=None, gt=0, description="Smallest quantity increment (lot size)."
    )
    price_step: float | None = Field(
        default=None, gt=0, description="Smallest price increment (tick size)."
    )
    taker_fee: float = Field(default=0.001, ge=0, description="Fraction, not bps.")
    maker_fee: float = Field(default=0.001, ge=0)


# --------------------------------------------------------------------------
# Strategy
# --------------------------------------------------------------------------


class FactorResult(Base):
    """One leg of multi-factor validation, kept for the audit trail.

    A signal is never a bare boolean: we record what each factor observed, what
    it needed, and whether it was allowed to veto.
    """

    name: str
    passed: bool
    value: float | None = None
    threshold: float | None = None
    weight: float = Field(default=1.0, ge=0)
    mandatory: bool = False
    detail: str = ""


class Signal(Base):
    id: str = Field(default_factory=lambda: new_id("sig"))
    ts: datetime = Field(default_factory=utc_now)
    symbol: str
    strategy: str
    timeframe: str
    side: Side
    decision: SignalDecision
    score: float = Field(ge=0.0, le=1.0)
    entry_price: float = Field(gt=0)
    stop_price: float = Field(gt=0)
    take_profit_price: float | None = Field(default=None, gt=0)
    atr: float | None = Field(default=None, ge=0)
    factors: tuple[FactorResult, ...] = ()
    rationale: str = ""

    @property
    def stop_distance(self) -> float:
        return abs(self.entry_price - self.stop_price)

    @property
    def stop_distance_pct(self) -> float:
        return 100.0 * self.stop_distance / self.entry_price

    @property
    def reward_risk(self) -> float | None:
        if self.take_profit_price is None or self.stop_distance <= 0:
            return None
        return abs(self.take_profit_price - self.entry_price) / self.stop_distance

    @property
    def failed_factors(self) -> tuple[str, ...]:
        return tuple(f.name for f in self.factors if not f.passed)


# --------------------------------------------------------------------------
# Account & positions
# --------------------------------------------------------------------------


class Position(Base):
    id: str = Field(default_factory=lambda: new_id("pos"))
    symbol: str
    side: Side
    quantity: float = Field(gt=0)
    entry_price: float = Field(gt=0)
    stop_price: float = Field(gt=0)
    take_profit_price: float | None = Field(default=None, gt=0)
    opened_at: datetime = Field(default_factory=utc_now)
    signal_id: str | None = None
    fees_paid: float = Field(default=0.0, ge=0)

    @property
    def notional(self) -> float:
        return self.quantity * self.entry_price

    @property
    def risk_amount(self) -> float:
        """Quote-currency loss if the stop is hit exactly. The open risk we track."""
        return self.quantity * abs(self.entry_price - self.stop_price)

    def unrealized_pnl(self, mark_price: float) -> float:
        return self.side.sign * (mark_price - self.entry_price) * self.quantity


class AccountState(Base):
    ts: datetime = Field(default_factory=utc_now)
    quote_currency: str = "USDT"
    equity: float = Field(ge=0, description="Free balance + mark-to-market positions.")
    free_balance: float = Field(ge=0)
    positions: tuple[Position, ...] = ()

    @property
    def open_risk(self) -> float:
        return sum(p.risk_amount for p in self.positions)

    @property
    def open_notional(self) -> float:
        return sum(p.notional for p in self.positions)

    def position_for(self, symbol: str) -> Position | None:
        return next((p for p in self.positions if p.symbol == symbol), None)


# --------------------------------------------------------------------------
# Risk
# --------------------------------------------------------------------------


class RiskViolation(Base):
    code: ViolationCode
    severity: Severity
    message: str
    observed: float | None = None
    limit: float | None = None


class RiskDecision(Base):
    """The single gate between a signal and an order. Always journalled."""

    id: str = Field(default_factory=lambda: new_id("risk"))
    ts: datetime = Field(default_factory=utc_now)
    signal_id: str
    symbol: str
    side: Side
    approved: bool
    quantity: float = Field(default=0.0, ge=0)
    notional: float = Field(default=0.0, ge=0)
    risk_amount: float = Field(default=0.0, ge=0)
    risk_pct_of_equity: float = Field(default=0.0, ge=0)
    reward_risk: float | None = None
    equity: float = Field(default=0.0, ge=0)
    violations: tuple[RiskViolation, ...] = ()
    warnings: tuple[RiskViolation, ...] = ()
    rationale: str = ""

    @property
    def blocking_codes(self) -> tuple[ViolationCode, ...]:
        return tuple(v.code for v in self.violations)


# --------------------------------------------------------------------------
# Execution
# --------------------------------------------------------------------------


class OrderIntent(Base):
    """What we want to do, before the venue has heard about it."""

    id: str = Field(default_factory=lambda: new_id("ord"))
    client_order_id: str = Field(default_factory=lambda: new_id("cli"))
    ts: datetime = Field(default_factory=utc_now)
    mode: TradingMode
    symbol: str
    side: Side
    order_type: OrderType
    quantity: float = Field(gt=0)
    limit_price: float | None = Field(default=None, gt=0)
    stop_price: float | None = Field(default=None, gt=0)
    take_profit_price: float | None = Field(default=None, gt=0)
    reduce_only: bool = False
    signal_id: str | None = None
    risk_decision_id: str | None = None

    @model_validator(mode="after")
    def _limit_needs_price(self) -> "OrderIntent":
        if self.order_type is OrderType.LIMIT and self.limit_price is None:
            raise ValueError("limit order requires limit_price")
        return self


class OrderResult(Base):
    """What actually happened, including the raw venue payload for forensics."""

    intent_id: str
    ts: datetime = Field(default_factory=utc_now)
    accepted: bool
    status: Literal["filled", "partial", "open", "rejected", "cancelled", "error"]
    exchange_order_id: str | None = None
    filled_quantity: float = Field(default=0.0, ge=0)
    average_price: float | None = Field(default=None, gt=0)
    fee: float = Field(default=0.0, ge=0)
    fee_currency: str | None = None
    slippage_bps: float | None = None
    error: str | None = None
    raw: dict[str, Any] | None = None


class Trade(Base):
    """A closed round trip. The unit the journal's CSV ledger records."""

    id: str = Field(default_factory=lambda: new_id("trd"))
    symbol: str
    side: Side
    quantity: float = Field(gt=0)
    entry_price: float = Field(gt=0)
    exit_price: float = Field(gt=0)
    opened_at: datetime
    closed_at: datetime
    gross_pnl: float
    fees: float = Field(ge=0)
    net_pnl: float
    return_pct: float
    exit_reason: str
    signal_id: str | None = None
    r_multiple: float | None = Field(
        default=None, description="Net PnL divided by the risk taken at entry."
    )


class JournalEvent(Base):
    """One append-only audit line."""

    id: str = Field(default_factory=lambda: new_id("evt"))
    ts: datetime = Field(default_factory=utc_now)
    event: EventType
    mode: TradingMode
    symbol: str | None = None
    message: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
