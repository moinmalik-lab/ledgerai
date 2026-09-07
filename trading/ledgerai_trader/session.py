"""Session orchestration -- the loop that ties the modules together.

One pass is always the same sequence, and the order matters:

    refresh equity -> test breakers -> manage open positions -> ingest data
    -> evaluate strategy -> risk gate -> execute -> journal

Equity and breakers come first so a position bleeding out halts the system
*before* it is offered a new entry. Position management comes before signal
generation so a stop that should already have fired is not competing with a
fresh setup for the same capital.

Errors are contained per symbol: a venue failure on one pair is journalled and
skipped, it does not abort the pass for the others. A repeated failure trips the
session's own error breaker.
"""

from __future__ import annotations

import time
from datetime import datetime

from .config import AppConfig
from .errors import FatalError, TradingError, TransientError
from .exchange import ExchangeConnector
from .execution import Executor, PaperBroker, apply_slippage
from .journal import TradeJournal
from .market_data import MarketDataFeed
from .models import (
    AccountState,
    EventType,
    MarketLimits,
    Position,
    Side,
    SignalDecision,
    Trade,
    TradingMode,
    utc_now,
)
from .risk import RiskManager
from .strategy import MultiFactorTrendStrategy

#: Consecutive failed passes before the session stops on its own.
MAX_CONSECUTIVE_ERRORS = 5


class TradingSession:
    """A single running strategy across one or more symbols."""

    def __init__(
        self,
        config: AppConfig,
        *,
        connector: ExchangeConnector | None = None,
        journal: TradeJournal | None = None,
        risk: RiskManager | None = None,
    ) -> None:
        if config.mode is TradingMode.BACKTEST:
            raise ValueError("use Backtester for backtest mode, not TradingSession")

        self.config = config
        self.journal = journal or TradeJournal(
            config.journal.directory, mode=config.mode,
            echo=config.journal.echo_to_stdout,
            write_trade_csv=config.journal.write_trade_csv,
        )
        self.connector = connector or ExchangeConnector.from_config(config)
        self.risk = risk or RiskManager(config.risk, state_path=config.state_path)
        self.strategy = MultiFactorTrendStrategy(config.strategy)
        self.feed = MarketDataFeed(
            self.connector,
            timeframes=(config.strategy.entry_timeframe, config.strategy.confirm_timeframe),
            lookback=config.strategy.lookback_candles,
        )
        self.executor = Executor(
            self.journal, mode=config.mode, config=config.execution,
            connector=self.connector, app_config=config,
            paper_broker=PaperBroker(
                slippage_bps=config.execution.assumed_slippage_bps,
                fee_rate=config.risk.fee_rate,
            ),
        )
        #: Positions this session opened, keyed by symbol.
        self.positions: dict[str, Position] = {}
        self._markets: dict[str, MarketLimits] = {}
        self._paper_equity = 0.0
        self._consecutive_errors = 0

    # -- setup ------------------------------------------------------------

    def start(self, paper_starting_equity: float = 10_000.0) -> None:
        """Load markets, seed equity, and open the journal for this run."""
        self.connector.load_markets()
        for symbol in self.config.strategy.symbols:
            self._markets[symbol] = self.connector.market_limits(symbol)

        if self.config.mode is TradingMode.PAPER and not self.config.exchange.has_credentials:
            # No testnet keys: simulate the account rather than refusing to run.
            self._paper_equity = paper_starting_equity

        self.journal.session_start({
            "connection": self.connector.describe,
            "strategy": self.config.strategy.model_dump(mode="json"),
            "risk_limits": self.config.risk.model_dump(mode="json"),
            "execution": self.config.execution.model_dump(mode="json"),
            "symbols": list(self.config.strategy.symbols),
            "simulated_account": self._paper_equity > 0,
        })
        self.risk.on_equity_update(self.account_state().equity)

    def stop(self) -> None:
        self.journal.session_stop(self.risk.status())
        self.connector.close()

    # -- account ----------------------------------------------------------

    def account_state(self) -> AccountState:
        """Current equity and free balance, plus the positions we are tracking."""
        positions = tuple(self.positions.values())
        if self._paper_equity > 0:
            committed = sum(p.notional for p in positions)
            unrealised = sum(
                p.unrealized_pnl(self._mark(p.symbol, p.entry_price)) for p in positions
            )
            return AccountState(
                quote_currency=self.config.exchange.quote_currency,
                equity=max(self._paper_equity + unrealised, 0.0),
                free_balance=max(self._paper_equity - committed, 0.0),
                positions=positions,
            )
        marks = {p.symbol: self._mark(p.symbol, p.entry_price) for p in positions}
        state = self.connector.fetch_account_state(
            self.config.exchange.quote_currency, marks
        )
        return state.model_copy(update={"positions": positions})

    def _mark(self, symbol: str, fallback: float) -> float:
        try:
            return self.connector.fetch_last_price(symbol)
        except TradingError:
            return fallback

    # -- one pass ---------------------------------------------------------

    def run_once(self, now: datetime | None = None) -> None:
        """One full decision pass over every configured symbol."""
        now = now or utc_now()
        account = self.account_state()
        trips = self.risk.on_equity_update(account.equity, now)
        if trips:
            self.journal.circuit_breaker(trips)
        self.journal.equity_snapshot(self.risk.status())

        for symbol in self.config.strategy.symbols:
            try:
                # A symbol that just exited is not a candidate again this pass.
                # Re-entering on the same tick that stopped us out is how a
                # whipsaw turns one loss into several.
                if not self._manage_position(symbol, now):
                    self._look_for_entry(symbol, now)
                self._consecutive_errors = 0
            except TransientError as exc:
                self._consecutive_errors += 1
                self.journal.error(exc, f"{symbol}: transient failure, skipping pass")
            except FatalError as exc:
                self._consecutive_errors += 1
                self.journal.error(exc, f"{symbol}: fatal error")
            if self._consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                raise TradingError(
                    f"{self._consecutive_errors} consecutive failures; stopping the "
                    "session rather than trading blind"
                )

    def _manage_position(self, symbol: str, now: datetime) -> bool:
        """Close a tracked position whose stop or target has been reached.

        Returns ``True`` if a position was closed on this pass, which bars a new
        entry in the same symbol until the next one.

        Deliberately conservative: the check runs off the last traded price, and
        a real deployment should also rest a stop order at the venue so a
        disconnected process is not the only thing standing between the account
        and a gap.
        """
        position = self.positions.get(symbol)
        if position is None:
            return False
        price = self.connector.fetch_last_price(symbol)
        hit_stop = (
            price <= position.stop_price if position.side is Side.BUY
            else price >= position.stop_price
        )
        hit_target = position.take_profit_price is not None and (
            price >= position.take_profit_price if position.side is Side.BUY
            else price <= position.take_profit_price
        )
        if not (hit_stop or hit_target):
            return False
        self.close_position(symbol, price, "stop_loss" if hit_stop else "take_profit", now)
        return True

    def _look_for_entry(self, symbol: str, now: datetime) -> None:
        if symbol in self.positions:
            return
        snapshot = self.feed.snapshot(symbol, now)
        signal = self.strategy.evaluate(snapshot)
        self.journal.signal(signal)
        if signal.decision is not SignalDecision.PROCEED:
            return

        account = self.account_state()
        decision = self.risk.evaluate(signal, account, self._markets.get(symbol), now=now)
        self.journal.risk_decision(decision)
        if not decision.approved:
            return

        result = self.executor.submit(signal, decision, snapshot.last_price)
        if not result.accepted or result.filled_quantity <= 0:
            return

        position = Executor.position_from_fill(signal, result, now)
        self.positions[symbol] = position
        self.risk.register_entry(now)
        if self._paper_equity > 0:
            self._paper_equity -= result.fee
        self.journal.write(
            EventType.POSITION_OPENED,
            f"opened {position.side.value} {position.quantity:g} {symbol} @ "
            f"{position.entry_price:g}, stop {position.stop_price:g}",
            symbol=symbol, payload=position.to_json_dict(),
        )

    # -- exits ------------------------------------------------------------

    def close_position(
        self, symbol: str, price: float, reason: str, now: datetime | None = None
    ) -> Trade | None:
        """Flatten *symbol* and record the round trip."""
        position = self.positions.pop(symbol, None)
        if position is None:
            return None
        now = now or utc_now()

        fill = apply_slippage(
            price, position.side.opposite, self.config.execution.assumed_slippage_bps
        )
        fee = fill * position.quantity * self.config.risk.fee_rate
        gross = position.side.sign * (fill - position.entry_price) * position.quantity
        fees_total = position.fees_paid + fee
        risk_at_entry = max(position.risk_amount, 1e-12)

        trade = Trade(
            symbol=symbol, side=position.side, quantity=position.quantity,
            entry_price=position.entry_price, exit_price=fill,
            opened_at=position.opened_at, closed_at=now,
            gross_pnl=gross, fees=fees_total, net_pnl=gross - fees_total,
            return_pct=100.0 * (gross - fees_total) / position.notional,
            exit_reason=reason, signal_id=position.signal_id,
            r_multiple=(gross - fees_total) / risk_at_entry,
        )
        self.journal.trade_closed(trade)
        if self._paper_equity > 0:
            self._paper_equity += trade.net_pnl + position.fees_paid

        account = self.account_state()
        trips = self.risk.register_trade_closed(trade, account.equity, now)
        if trips:
            self.journal.circuit_breaker(trips)
        return trade

    # -- loop -------------------------------------------------------------

    def run(self, interval_s: float, max_passes: int | None = None) -> None:
        """Poll every *interval_s* seconds until interrupted or halted."""
        passes = 0
        try:
            while max_passes is None or passes < max_passes:
                started = time.monotonic()
                self.run_once()
                passes += 1
                if self.risk.state.halted and self.risk.state.halted_until is None:
                    self.journal.write(
                        EventType.SESSION_STOP,
                        f"stopping: {self.risk.state.halt_reason}. A human must review "
                        "and call reset_halt() before trading resumes.",
                    )
                    break
                if max_passes is not None and passes >= max_passes:
                    break
                time.sleep(max(0.0, interval_s - (time.monotonic() - started)))
        except KeyboardInterrupt:
            self.journal.write(EventType.SESSION_STOP, "interrupted by operator")
        finally:
            self.stop()
