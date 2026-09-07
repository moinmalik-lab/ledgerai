"""Order execution.

Two invariants live here, and they are the reason this module exists at all:

1. **Nothing is sent that risk did not approve.** :meth:`Executor.submit` takes a
   :class:`RiskDecision` and refuses any that is not approved, or that does not
   belong to the signal being executed. Bypassing the gate requires editing this
   file, which is a reviewable act.
2. **Live is opt-in at the moment of sending.** The live interlocks are checked
   on every order, not once at startup, so a mode changed at runtime cannot
   sneak an order onto the real venue.

:class:`PaperBroker` is a deterministic simulator used for paper trading and by
the backtester, so the same execution path is exercised in all three modes.
"""

from __future__ import annotations

from datetime import datetime

from .config import AppConfig, ExecutionConfig
from .errors import ConfigError, RiskViolationError
from .exchange import ExchangeConnector
from .journal import TradeJournal
from .models import (
    EventType,
    MarketLimits,
    OrderIntent,
    OrderResult,
    OrderType,
    Position,
    RiskDecision,
    Side,
    Signal,
    TradingMode,
    utc_now,
)


def apply_slippage(price: float, side: Side, slippage_bps: float) -> float:
    """Move *price* against us by *slippage_bps*. Buys fill higher, sells lower."""
    return price * (1.0 + side.sign * slippage_bps / 10_000.0)


class PaperBroker:
    """Deterministic fill simulator. No network, no surprises.

    Market orders fill at the reference price plus a fixed adverse slippage;
    fees are charged at the taker rate. Optimistic in that it assumes infinite
    depth at one tick of slippage -- that assumption is stated in the backtest
    report rather than hidden.
    """

    def __init__(
        self,
        *,
        slippage_bps: float = 5.0,
        fee_rate: float = 0.001,
        market: MarketLimits | None = None,
    ) -> None:
        self.slippage_bps = slippage_bps
        self.fee_rate = fee_rate
        self.market = market

    def place(
        self, intent: OrderIntent, reference_price: float,
        now: datetime | None = None,
    ) -> OrderResult:
        if reference_price <= 0:
            return OrderResult(intent_id=intent.id, accepted=False, status="rejected",
                               error=f"non-positive reference price {reference_price}")

        if intent.order_type is OrderType.MARKET:
            fill = apply_slippage(reference_price, intent.side, self.slippage_bps)
        else:
            # A limit order only fills if the market reached the limit price; when
            # it does, it fills at the limit, not through it.
            assert intent.limit_price is not None
            reached = (
                reference_price <= intent.limit_price if intent.side is Side.BUY
                else reference_price >= intent.limit_price
            )
            if not reached:
                return OrderResult(intent_id=intent.id, accepted=True, status="open",
                                   ts=now or utc_now())
            fill = intent.limit_price

        fee = fill * intent.quantity * self.fee_rate
        slippage_bps = 10_000.0 * intent.side.sign * (fill - reference_price) / reference_price
        return OrderResult(
            intent_id=intent.id, accepted=True, status="filled",
            exchange_order_id=f"paper-{intent.client_order_id}",
            filled_quantity=intent.quantity, average_price=fill, fee=fee,
            fee_currency=self.market.quote if self.market else None,
            slippage_bps=slippage_bps, ts=now or utc_now(),
            raw={"simulated": True, "reference_price": reference_price},
        )


class Executor:
    """Turns an approved :class:`RiskDecision` into an order and a position."""

    def __init__(
        self,
        journal: TradeJournal,
        *,
        mode: TradingMode = TradingMode.PAPER,
        config: ExecutionConfig | None = None,
        connector: ExchangeConnector | None = None,
        paper_broker: PaperBroker | None = None,
        app_config: AppConfig | None = None,
    ) -> None:
        self.journal = journal
        self.mode = mode
        self.config = config or ExecutionConfig()
        self.connector = connector
        self.app_config = app_config
        self.paper_broker = paper_broker or PaperBroker(
            slippage_bps=self.config.assumed_slippage_bps
        )
        if mode is TradingMode.LIVE and connector is None:
            raise ConfigError("live mode requires an ExchangeConnector")

    # -- the gate ---------------------------------------------------------

    def build_intent(self, signal: Signal, decision: RiskDecision) -> OrderIntent:
        """Construct the order, refusing anything risk did not authorise."""
        if not decision.approved:
            raise RiskViolationError(
                f"refusing to execute {signal.symbol}: risk decision {decision.id} was "
                f"rejected ({', '.join(c.value for c in decision.blocking_codes)})"
            )
        if decision.signal_id != signal.id:
            raise RiskViolationError(
                f"risk decision {decision.id} was issued for signal "
                f"{decision.signal_id}, not {signal.id}"
            )
        if decision.quantity <= 0:
            raise RiskViolationError(
                f"risk decision {decision.id} approved a non-positive quantity"
            )

        order_type = OrderType(self.config.order_type)
        return OrderIntent(
            mode=self.mode,
            symbol=signal.symbol,
            side=signal.side,
            order_type=order_type,
            quantity=decision.quantity,
            limit_price=signal.entry_price if order_type is OrderType.LIMIT else None,
            stop_price=signal.stop_price,
            take_profit_price=signal.take_profit_price,
            signal_id=signal.id,
            risk_decision_id=decision.id,
        )

    def submit(
        self, signal: Signal, decision: RiskDecision,
        reference_price: float | None = None,
    ) -> OrderResult:
        """Send the order for *signal* and journal both the intent and outcome."""
        intent = self.build_intent(signal, decision)
        self.journal.order_submitted(intent)

        if self.mode is TradingMode.LIVE:
            # Re-checked here, per order, not just at startup.
            if self.app_config is None:
                raise ConfigError("live execution requires the AppConfig to verify arming")
            self.app_config.assert_live_armed()
            assert self.connector is not None
            result = self.connector.create_order(intent)
        else:
            price = reference_price if reference_price is not None else signal.entry_price
            result = self.paper_broker.place(intent, price)

        self.journal.order_result(intent, result)
        self._check_slippage(intent, result, signal.entry_price)
        return result

    def _check_slippage(
        self, intent: OrderIntent, result: OrderResult, decision_price: float
    ) -> None:
        """Flag a fill materially worse than the price the decision was made at.

        A market order cannot be un-filled, so this is an alert and an audit
        record, not a rollback -- but a run that keeps tripping it is telling you
        the size is too large for the book.
        """
        if result.average_price is None or decision_price <= 0:
            return
        realised_bps = (
            10_000.0 * intent.side.sign
            * (result.average_price - decision_price) / decision_price
        )
        if realised_bps > self.config.max_slippage_bps:
            self.journal.write(
                EventType.ERROR,
                f"fill was {realised_bps:.1f} bps worse than the decision price "
                f"{decision_price:g} (tolerance {self.config.max_slippage_bps:.1f} bps)",
                symbol=intent.symbol,
                payload={"realised_slippage_bps": realised_bps,
                         "tolerance_bps": self.config.max_slippage_bps,
                         "intent_id": intent.id},
                alert=f"!! SLIPPAGE {intent.symbol}: {realised_bps:.1f} bps against us",
            )

    # -- position bookkeeping ---------------------------------------------

    @staticmethod
    def position_from_fill(
        signal: Signal, result: OrderResult, now: datetime | None = None
    ) -> Position:
        """Build the position record from what actually filled, not what we asked for."""
        if result.average_price is None or result.filled_quantity <= 0:
            raise ValueError("cannot open a position from an unfilled order")
        return Position(
            symbol=signal.symbol, side=signal.side,
            quantity=result.filled_quantity, entry_price=result.average_price,
            stop_price=signal.stop_price, take_profit_price=signal.take_profit_price,
            opened_at=now or utc_now(), signal_id=signal.id, fees_paid=result.fee,
        )
