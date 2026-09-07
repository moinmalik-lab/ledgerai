"""Backtesting framework.

Runs the *same* strategy and the *same* :class:`RiskManager` that live trading
uses -- the only substitution is :class:`PaperBroker` in place of the venue. A
backtest that reimplements the strategy tests the reimplementation, not the
system you are going to run.

Fidelity choices, all deliberately pessimistic and all reported:

* Only closed candles are visible. The confirmation timeframe is truncated to
  bars that had *closed* by the entry bar's close, so there is no lookahead.
* Entries and exits pay fees and adverse slippage on both legs.
* When a bar's range spans both the stop and the target, the stop is assumed to
  have hit first.
* Circuit breakers are live during the backtest, so the equity curve reflects
  the halts the system would actually have taken.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

from .config import ExecutionConfig, StrategyConfig
from .execution import PaperBroker, apply_slippage
from .journal import TradeJournal
from .market_data import timeframe_seconds
from .models import (
    AccountState,
    MarketLimits,
    MarketSnapshot,
    OHLCVSeries,
    Position,
    Side,
    Signal,
    SignalDecision,
    Trade,
)
from .risk import RiskLimits, RiskManager
from .strategy import MultiFactorTrendStrategy


class BacktestReport(BaseModel):
    """Everything needed to judge whether a strategy is worth paper trading."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    start: datetime | None = None
    end: datetime | None = None
    bars: int = 0

    initial_equity: float
    final_equity: float
    total_return_pct: float
    max_drawdown_pct: float
    max_drawdown_quote: float

    trades: int = 0
    wins: int = 0
    losses: int = 0
    win_rate_pct: float = 0.0
    profit_factor: float | None = None
    expectancy_quote: float = 0.0
    avg_r_multiple: float | None = None
    best_trade: float = 0.0
    worst_trade: float = 0.0

    total_fees: float = 0.0
    total_slippage_cost: float = 0.0
    #: Fees plus slippage as a percentage of starting equity -- the drag a
    #: paper-perfect equity curve hides.
    cost_drag_pct: float = 0.0

    sharpe: float | None = None
    exposure_pct: float = 0.0
    signals_evaluated: int = 0
    signals_skipped: int = 0
    risk_rejections: int = 0
    circuit_breaker_trips: int = 0

    equity_curve: tuple[tuple[datetime, float], ...] = Field(default=(), repr=False)

    def summary(self) -> str:
        """Operator-readable digest. The numbers people actually argue about."""
        pf = f"{self.profit_factor:.2f}" if self.profit_factor is not None else "n/a"
        sharpe = f"{self.sharpe:.2f}" if self.sharpe is not None else "n/a"
        avg_r = f"{self.avg_r_multiple:+.2f}R" if self.avg_r_multiple is not None else "n/a"
        return "\n".join([
            f"Backtest {self.symbol} {self.timeframe}  "
            f"{self.start:%Y-%m-%d} -> {self.end:%Y-%m-%d}  ({self.bars} bars)"
            if self.start and self.end else f"Backtest {self.symbol} {self.timeframe}",
            f"  equity        {self.initial_equity:,.2f} -> {self.final_equity:,.2f} "
            f"({self.total_return_pct:+.2f}%)",
            f"  max drawdown  {self.max_drawdown_pct:.2f}% "
            f"({self.max_drawdown_quote:,.2f})",
            f"  trades        {self.trades} | win rate {self.win_rate_pct:.1f}% | "
            f"PF {pf} | avg {avg_r}",
            f"  expectancy    {self.expectancy_quote:+,.2f} per trade | "
            f"best {self.best_trade:+,.2f} | worst {self.worst_trade:+,.2f}",
            f"  costs         fees {self.total_fees:,.2f} + slippage "
            f"{self.total_slippage_cost:,.2f} = {self.cost_drag_pct:.2f}% of start",
            f"  sharpe        {sharpe} | exposure {self.exposure_pct:.1f}% of bars",
            f"  gating        {self.signals_evaluated} signals, "
            f"{self.signals_skipped} skipped, {self.risk_rejections} risk-rejected, "
            f"{self.circuit_breaker_trips} breaker trips",
        ])


@dataclass
class _OpenTrade:
    position: Position
    units: float           # signed: +long, -short
    entry_fee: float
    entry_slippage_cost: float
    risk_at_entry: float
    bars_held: int = 0


@dataclass
class _Accumulator:
    cash: float
    units: float = 0.0
    fees: float = 0.0
    slippage_cost: float = 0.0
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[tuple[datetime, float]] = field(default_factory=list)
    signals: int = 0
    skipped: int = 0
    rejections: int = 0
    breaker_trips: int = 0
    bars_in_market: int = 0


class Backtester:
    """Event-driven, bar-by-bar backtest over pre-fetched OHLCV."""

    def __init__(
        self,
        *,
        strategy: MultiFactorTrendStrategy | None = None,
        strategy_config: StrategyConfig | None = None,
        risk_limits: RiskLimits | None = None,
        execution_config: ExecutionConfig | None = None,
        market: MarketLimits | None = None,
        initial_equity: float = 10_000.0,
        max_bars_in_trade: int | None = None,
        journal: TradeJournal | None = None,
    ) -> None:
        self.strategy = strategy or MultiFactorTrendStrategy(strategy_config)
        self.risk_limits = risk_limits or RiskLimits()
        self.execution = execution_config or ExecutionConfig()
        self.market = market
        self.initial_equity = initial_equity
        self.max_bars_in_trade = max_bars_in_trade
        self.journal = journal
        self.broker = PaperBroker(
            slippage_bps=self.execution.assumed_slippage_bps,
            fee_rate=self.risk_limits.fee_rate,
            market=market,
        )

    # -- alignment --------------------------------------------------------

    @staticmethod
    def _closed_by(series: OHLCVSeries, cutoff: datetime) -> int:
        """Number of *series* candles that had closed at or before *cutoff*."""
        step = timeframe_seconds(series.timeframe)
        close_times = [
            c.ts.timestamp() + step for c in series.candles
        ]
        return bisect.bisect_right(close_times, cutoff.timestamp())

    def _snapshot_at(
        self, symbol: str, entry: OHLCVSeries, confirm: OHLCVSeries,
        i: int, entry_close: datetime,
    ) -> MarketSnapshot | None:
        n_confirm = self._closed_by(confirm, entry_close)
        if n_confirm == 0:
            return None
        series = {entry.timeframe: entry.model_copy(
            update={"candles": entry.candles[: i + 1]})}
        if confirm.timeframe != entry.timeframe:
            series[confirm.timeframe] = confirm.model_copy(
                update={"candles": confirm.candles[:n_confirm]})
        return MarketSnapshot(
            symbol=symbol, ts=entry_close, series=series,
            last_price=entry.candles[i].close,
        )

    # -- the loop ---------------------------------------------------------

    def run(self, series: dict[str, OHLCVSeries], symbol: str | None = None) -> BacktestReport:
        """Run over *series*, keyed by timeframe. Returns a full report."""
        cfg = self.strategy.config
        entry = series.get(cfg.entry_timeframe)
        if entry is None:
            raise ValueError(
                f"backtest needs the entry timeframe {cfg.entry_timeframe!r}; "
                f"got {sorted(series)}"
            )
        confirm = series.get(cfg.confirm_timeframe, entry)
        symbol = symbol or entry.symbol
        step = timeframe_seconds(entry.timeframe)

        risk = RiskManager(self.risk_limits)  # in-memory: a backtest starts clean
        acc = _Accumulator(cash=self.initial_equity)
        open_trade: _OpenTrade | None = None

        for i, bar in enumerate(entry.candles):
            bar_close = bar.ts + timedelta(seconds=step)

            # 1. Mark to market on this bar's close and refresh the breakers.
            mark = bar.close
            equity = acc.cash + acc.units * mark
            trips = risk.on_equity_update(max(equity, 0.0), now=bar_close)
            acc.breaker_trips += len(trips)
            if self.journal and trips:
                self.journal.circuit_breaker(trips)
            acc.equity_curve.append((bar_close, equity))
            if open_trade is not None:
                acc.bars_in_market += 1

            # 2. Manage the open position against this bar's range.
            if open_trade is not None:
                open_trade.bars_held += 1
                exit_info = self._exit_for_bar(open_trade, bar)
                if exit_info is not None:
                    exit_price, reason = exit_info
                    acc, open_trade = self._close(
                        acc, open_trade, exit_price, reason, bar_close, risk
                    )
                    continue  # one action per bar; do not re-enter on the exit bar

            # 3. Look for a new entry.
            snapshot = self._snapshot_at(symbol, entry, confirm, i, bar_close)
            if snapshot is None:
                continue
            signal = self.strategy.evaluate(snapshot)
            acc.signals += 1
            if self.journal:
                self.journal.signal(signal)
            if signal.decision is not SignalDecision.PROCEED:
                acc.skipped += 1
                continue

            equity = acc.cash + acc.units * mark
            account = AccountState(
                ts=bar_close, equity=max(equity, 0.0),
                free_balance=max(acc.cash, 0.0),
                positions=() if open_trade is None else (open_trade.position,),
            )
            decision = risk.evaluate(signal, account, self.market, now=bar_close)
            if self.journal:
                self.journal.risk_decision(decision)
            if not decision.approved:
                acc.rejections += 1
                continue

            acc, open_trade = self._open(acc, signal, decision, bar_close, risk)

        # Close anything still open at the final bar, so the report is complete.
        if open_trade is not None:
            last = entry.candles[-1]
            last_close = last.ts + timedelta(seconds=step)
            acc, open_trade = self._close(
                acc, open_trade, last.close, "end_of_data", last_close, risk
            )
            acc.equity_curve.append((last_close, acc.cash))

        return self._report(symbol, entry, acc)

    # -- position transitions ---------------------------------------------

    def _open(self, acc, signal: Signal, decision, when: datetime, risk: RiskManager):
        fill = apply_slippage(
            signal.entry_price, signal.side, self.execution.assumed_slippage_bps
        )
        qty = decision.quantity
        fee = fill * qty * self.risk_limits.fee_rate
        slip_cost = abs(fill - signal.entry_price) * qty
        units_delta = signal.side.sign * qty

        acc.cash -= units_delta * fill + fee
        acc.units += units_delta
        acc.fees += fee
        acc.slippage_cost += slip_cost
        risk.register_entry(when)

        position = Position(
            symbol=signal.symbol, side=signal.side, quantity=qty, entry_price=fill,
            stop_price=signal.stop_price, take_profit_price=signal.take_profit_price,
            opened_at=when, signal_id=signal.id, fees_paid=fee,
        )
        return acc, _OpenTrade(
            position=position, units=units_delta, entry_fee=fee,
            entry_slippage_cost=slip_cost,
            risk_at_entry=max(decision.risk_amount, 1e-12),
        )

    def _exit_for_bar(self, trade: _OpenTrade, bar):
        """Decide whether this bar closed the trade, and at what price.

        Stop before target when a bar spans both: within a single bar we cannot
        know the path, and assuming the good outcome inflates every result.
        """
        p = trade.position
        if p.side is Side.BUY:
            if bar.low <= p.stop_price:
                return p.stop_price, "stop_loss"
            if p.take_profit_price is not None and bar.high >= p.take_profit_price:
                return p.take_profit_price, "take_profit"
        else:
            if bar.high >= p.stop_price:
                return p.stop_price, "stop_loss"
            if p.take_profit_price is not None and bar.low <= p.take_profit_price:
                return p.take_profit_price, "take_profit"
        if self.max_bars_in_trade and trade.bars_held >= self.max_bars_in_trade:
            return bar.close, "max_bars"
        return None

    def _close(self, acc, trade: _OpenTrade, exit_price: float, reason: str,
               when: datetime, risk: RiskManager):
        p = trade.position
        # Exiting is also a market order: it pays slippage in the adverse
        # direction for the closing side.
        fill = apply_slippage(
            exit_price, p.side.opposite, self.execution.assumed_slippage_bps
        )
        fill = max(fill, 1e-12)
        qty = p.quantity
        fee = fill * qty * self.risk_limits.fee_rate
        slip_cost = abs(fill - exit_price) * qty
        units_delta = -trade.units

        acc.cash -= units_delta * fill + fee
        acc.units += units_delta
        acc.fees += fee
        acc.slippage_cost += slip_cost

        gross = p.side.sign * (fill - p.entry_price) * qty
        # Entry fee was charged to cash at entry; the trade record carries the
        # full round trip so the ledger and the equity curve agree.
        fees_total = trade.entry_fee + fee
        record = Trade(
            symbol=p.symbol, side=p.side, quantity=qty, entry_price=p.entry_price,
            exit_price=fill, opened_at=p.opened_at, closed_at=when,
            gross_pnl=gross, fees=fees_total, net_pnl=gross - fees_total,
            return_pct=100.0 * (gross - fees_total) / (p.entry_price * qty),
            exit_reason=reason, signal_id=p.signal_id,
            r_multiple=(gross - fees_total) / trade.risk_at_entry,
        )
        acc.trades.append(record)
        if self.journal:
            self.journal.trade_closed(record)
        equity_after = acc.cash + acc.units * fill
        trips = risk.register_trade_closed(record, max(equity_after, 0.0), when)
        acc.breaker_trips += len(trips)
        if self.journal and trips:
            self.journal.circuit_breaker(trips)
        return acc, None

    # -- reporting --------------------------------------------------------

    def _report(self, symbol: str, entry: OHLCVSeries, acc: _Accumulator) -> BacktestReport:
        curve = acc.equity_curve
        final_equity = curve[-1][1] if curve else self.initial_equity

        peak = -math.inf
        max_dd_pct = max_dd_quote = 0.0
        for _, eq in curve:
            peak = max(peak, eq)
            if peak > 0:
                max_dd_pct = max(max_dd_pct, 100.0 * (peak - eq) / peak)
                max_dd_quote = max(max_dd_quote, peak - eq)

        wins = [t for t in acc.trades if t.net_pnl > 0]
        losses = [t for t in acc.trades if t.net_pnl <= 0]
        gross_win = sum(t.net_pnl for t in wins)
        gross_loss = abs(sum(t.net_pnl for t in losses))
        r_values = [t.r_multiple for t in acc.trades if t.r_multiple is not None]

        # Per-bar simple returns, annualised by how many bars fit in a year.
        rets = [
            (curve[i][1] - curve[i - 1][1]) / curve[i - 1][1]
            for i in range(1, len(curve)) if curve[i - 1][1] > 0
        ]
        sharpe = None
        if len(rets) > 2:
            mean = sum(rets) / len(rets)
            var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
            sd = math.sqrt(var)
            if sd > 0:
                periods = 365 * 24 * 3600 / timeframe_seconds(entry.timeframe)
                sharpe = mean / sd * math.sqrt(periods)

        return BacktestReport(
            symbol=symbol, timeframe=entry.timeframe,
            start=entry.candles[0].ts if entry.candles else None,
            end=entry.candles[-1].ts if entry.candles else None,
            bars=len(entry.candles),
            initial_equity=self.initial_equity,
            final_equity=final_equity,
            total_return_pct=(
                100.0 * (final_equity - self.initial_equity) / self.initial_equity
                if self.initial_equity else 0.0
            ),
            max_drawdown_pct=max_dd_pct, max_drawdown_quote=max_dd_quote,
            trades=len(acc.trades), wins=len(wins), losses=len(losses),
            win_rate_pct=100.0 * len(wins) / len(acc.trades) if acc.trades else 0.0,
            profit_factor=(gross_win / gross_loss) if gross_loss > 0 else None,
            expectancy_quote=(
                sum(t.net_pnl for t in acc.trades) / len(acc.trades)
                if acc.trades else 0.0
            ),
            avg_r_multiple=(sum(r_values) / len(r_values)) if r_values else None,
            best_trade=max((t.net_pnl for t in acc.trades), default=0.0),
            worst_trade=min((t.net_pnl for t in acc.trades), default=0.0),
            total_fees=acc.fees, total_slippage_cost=acc.slippage_cost,
            cost_drag_pct=(
                100.0 * (acc.fees + acc.slippage_cost) / self.initial_equity
                if self.initial_equity else 0.0
            ),
            sharpe=sharpe,
            exposure_pct=(
                100.0 * acc.bars_in_market / len(entry.candles) if entry.candles else 0.0
            ),
            signals_evaluated=acc.signals, signals_skipped=acc.skipped,
            risk_rejections=acc.rejections, circuit_breaker_trips=acc.breaker_trips,
            equity_curve=tuple(curve),
        )
