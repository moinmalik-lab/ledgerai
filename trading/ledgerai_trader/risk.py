"""Risk management layer.

This module is the only place allowed to authorise risk. Strategy code proposes;
this decides. Execution refuses to send anything that did not come through
:meth:`RiskManager.evaluate`.

Two properties are enforced in code rather than left to configuration:

* **Absolute ceilings.** The ``ABS_*`` constants below are compiled into the
  bounds of :class:`RiskLimits`. A config file can only ever make the system
  *more* conservative -- ``max_risk_per_trade_pct: 25`` fails to load rather
  than quietly running.
* **Persistent circuit breakers.** Breaker state lives on disk, so restarting
  the process after a bad day does not hand the strategy a fresh 5% to lose.
"""

from __future__ import annotations

import math
import os
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import (
    AccountState,
    MarketLimits,
    RiskDecision,
    RiskViolation,
    Severity,
    Side,
    Signal,
    SignalDecision,
    Trade,
    ViolationCode,
    utc_now,
)

# ---------------------------------------------------------------------------
# Hard ceilings. Not configurable -- changing these is a code change and a
# code review. Config may sit anywhere at or below them.
# ---------------------------------------------------------------------------

ABS_MAX_RISK_PER_TRADE_PCT = 2.0
ABS_MAX_POSITION_NOTIONAL_PCT = 25.0
ABS_MAX_PORTFOLIO_RISK_PCT = 6.0
ABS_MAX_DAILY_DRAWDOWN_PCT = 5.0
ABS_MAX_TOTAL_DRAWDOWN_PCT = 20.0
ABS_MAX_OPEN_POSITIONS = 10
ABS_MAX_TRADES_PER_DAY = 25
ABS_MAX_LEVERAGE = 1.0  # Spot only in this foundation. Raising it is a project.
ABS_MIN_REWARD_RISK = 1.0


class RiskLimits(BaseModel):
    """Operator-tunable limits, bounded by the ``ABS_*`` ceilings above."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    # -- Per-trade sizing -------------------------------------------------
    max_risk_per_trade_pct: float = Field(
        default=1.0, gt=0, le=ABS_MAX_RISK_PER_TRADE_PCT,
        description="Percent of equity lost if the stop is hit. The sizing input.",
    )
    max_position_notional_pct: float = Field(
        default=20.0, gt=0, le=ABS_MAX_POSITION_NOTIONAL_PCT,
        description="Cap on a single position's notional as a percent of equity.",
    )
    max_leverage: float = Field(default=1.0, gt=0, le=ABS_MAX_LEVERAGE)

    # -- Portfolio --------------------------------------------------------
    max_portfolio_risk_pct: float = Field(
        default=4.0, gt=0, le=ABS_MAX_PORTFOLIO_RISK_PCT,
        description="Total open risk across all positions if every stop hits at once.",
    )
    max_open_positions: int = Field(default=3, ge=1, le=ABS_MAX_OPEN_POSITIONS)
    allow_multiple_positions_per_symbol: bool = False

    # -- Circuit breakers -------------------------------------------------
    max_daily_drawdown_pct: float = Field(
        default=5.0, gt=0, le=ABS_MAX_DAILY_DRAWDOWN_PCT,
        description="Halt all new risk if equity falls this far below the day's open.",
    )
    max_total_drawdown_pct: float = Field(
        default=15.0, gt=0, le=ABS_MAX_TOTAL_DRAWDOWN_PCT,
        description="Halt if equity falls this far below the all-time high-water mark.",
    )
    max_trades_per_day: int = Field(default=8, ge=1, le=ABS_MAX_TRADES_PER_DAY)
    max_consecutive_losses: int = Field(
        default=4, ge=1, le=20, description="Losses in a row before a cooldown."
    )
    consecutive_loss_cooldown_hours: float = Field(default=12.0, gt=0, le=168)
    min_equity_floor: float = Field(
        default=0.0, ge=0,
        description="Stop trading outright below this equity. 0 disables the floor.",
    )

    # -- Signal geometry --------------------------------------------------
    min_stop_distance_pct: float = Field(
        default=0.15, gt=0,
        description="Stops closer than this are noise -- fees and spread dominate.",
    )
    max_stop_distance_pct: float = Field(
        default=15.0, gt=0, description="Stops wider than this mean the setup is unclear."
    )
    min_reward_risk: float = Field(default=1.5, ge=ABS_MIN_REWARD_RISK, le=20)
    require_take_profit: bool = True
    max_signal_age_s: float = Field(
        default=300.0, gt=0, description="Refuse to act on a stale signal."
    )

    # -- Cost assumptions used when sizing --------------------------------
    fee_rate: float = Field(
        default=0.001, ge=0, le=0.01, description="Per-side taker fee as a fraction."
    )
    slippage_buffer_bps: float = Field(
        default=5.0, ge=0, le=200,
        description="Assumed adverse fill, added to the modelled loss per unit.",
    )
    free_balance_buffer_pct: float = Field(
        default=2.0, ge=0, le=50,
        description="Fraction of free balance kept unspent as headroom.",
    )

    @model_validator(mode="after")
    def _coherent(self) -> "RiskLimits":
        if self.min_stop_distance_pct >= self.max_stop_distance_pct:
            raise ValueError("min_stop_distance_pct must be below max_stop_distance_pct")
        if self.max_risk_per_trade_pct > self.max_portfolio_risk_pct:
            raise ValueError(
                "max_risk_per_trade_pct cannot exceed max_portfolio_risk_pct -- "
                "a single trade would breach the portfolio budget on entry"
            )
        if self.max_daily_drawdown_pct > self.max_total_drawdown_pct:
            raise ValueError(
                "max_daily_drawdown_pct cannot exceed max_total_drawdown_pct"
            )
        return self


class RiskState(BaseModel):
    """Mutable, persisted breaker state. Survives restarts on purpose."""

    model_config = ConfigDict(extra="forbid")

    trading_day: date = Field(default_factory=lambda: utc_now().date())
    day_start_equity: float = 0.0
    day_low_equity: float = 0.0
    day_realized_pnl: float = 0.0
    day_trade_count: int = 0
    peak_equity: float = 0.0
    consecutive_losses: int = 0
    halted: bool = False
    halt_reason: str | None = None
    halt_code: ViolationCode | None = None
    halted_at: datetime | None = None
    #: Set for time-boxed halts (loss cooldown). ``None`` means until a human resets.
    halted_until: datetime | None = None
    last_equity: float = 0.0
    updated_at: datetime = Field(default_factory=utc_now)


def quantize_down(value: float, step: float | None) -> float:
    """Round *value* down to a multiple of *step*.

    Always downward: rounding a quantity up would silently take more risk than
    the sizing math approved.
    """
    if step is None or step <= 0:
        return value
    return math.floor(value / step + 1e-9) * step


class RiskManager:
    """Stateful gatekeeper. One instance per trading session.

    Usage is always the same three beats: refresh equity, evaluate a signal,
    report the outcome of any trade that closes.
    """

    def __init__(
        self,
        limits: RiskLimits | None = None,
        *,
        state: RiskState | None = None,
        state_path: str | Path | None = None,
    ) -> None:
        self.limits = limits or RiskLimits()
        self.state_path = Path(state_path) if state_path else None
        if state is not None:
            self.state = state
        elif self.state_path is not None and self.state_path.exists():
            self.state = self._read_state(self.state_path)
        else:
            self.state = RiskState()

    # -- persistence ------------------------------------------------------

    @staticmethod
    def _read_state(path: Path) -> RiskState:
        return RiskState.model_validate_json(path.read_text())

    def save(self) -> None:
        """Atomically persist breaker state; a torn write would erase a halt."""
        if self.state_path is None:
            return
        self.state.updated_at = utc_now()
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.state_path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write(self.state.model_dump_json(indent=2))
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.state_path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    # -- breaker lifecycle ------------------------------------------------

    def on_equity_update(
        self, equity: float, now: datetime | None = None
    ) -> list[RiskViolation]:
        """Mark equity to market, roll the UTC day, and test every breaker.

        Call this on every loop iteration, not just after a fill: an open
        position bleeding out must trip the daily breaker before the next entry,
        not after it.
        """
        now = now or utc_now()
        if equity < 0:
            raise ValueError(f"equity cannot be negative: {equity}")
        s = self.state

        if s.day_start_equity <= 0:  # first observation ever
            s.trading_day = now.date()
            s.day_start_equity = equity
            s.day_low_equity = equity
        elif now.date() != s.trading_day:
            self._roll_day(now, equity)

        s.last_equity = equity
        s.day_low_equity = min(s.day_low_equity, equity) if s.day_low_equity else equity
        s.peak_equity = max(s.peak_equity, equity)

        tripped = self._check_breakers(equity, now)
        self.save()
        return tripped

    def _roll_day(self, now: datetime, equity: float) -> None:
        """New UTC day: reset daily counters and lift daily-scoped halts.

        Drawdown-from-peak and the loss cooldown are *not* daily, so they
        survive the rollover.
        """
        s = self.state
        s.trading_day = now.date()
        s.day_start_equity = equity
        s.day_low_equity = equity
        s.day_realized_pnl = 0.0
        s.day_trade_count = 0
        if s.halted and s.halt_code is ViolationCode.DAILY_DRAWDOWN_BREACHED:
            s.halted = False
            s.halt_reason = None
            s.halt_code = None
            s.halted_at = None
            s.halted_until = None

    def _check_breakers(self, equity: float, now: datetime) -> list[RiskViolation]:
        s, lim = self.state, self.limits
        tripped: list[RiskViolation] = []

        # A time-boxed halt that has expired clears itself.
        if s.halted and s.halted_until is not None and now >= s.halted_until:
            s.halted = False
            s.halt_reason = None
            s.halt_code = None
            s.halted_at = None
            s.halted_until = None

        if lim.min_equity_floor > 0 and equity < lim.min_equity_floor:
            tripped.append(
                self._halt(
                    ViolationCode.EQUITY_BELOW_FLOOR,
                    f"equity {equity:.2f} is below the floor {lim.min_equity_floor:.2f}",
                    now, observed=equity, limit=lim.min_equity_floor,
                )
            )

        if s.day_start_equity > 0:
            day_dd = 100.0 * (s.day_start_equity - equity) / s.day_start_equity
            if day_dd >= lim.max_daily_drawdown_pct:
                tripped.append(
                    self._halt(
                        ViolationCode.DAILY_DRAWDOWN_BREACHED,
                        f"daily drawdown {day_dd:.2f}% reached the "
                        f"{lim.max_daily_drawdown_pct:.2f}% limit; no new risk until "
                        "the next UTC day",
                        now, observed=day_dd, limit=lim.max_daily_drawdown_pct,
                    )
                )

        if s.peak_equity > 0:
            total_dd = 100.0 * (s.peak_equity - equity) / s.peak_equity
            if total_dd >= lim.max_total_drawdown_pct:
                tripped.append(
                    self._halt(
                        ViolationCode.TOTAL_DRAWDOWN_BREACHED,
                        f"drawdown from peak is {total_dd:.2f}%, at or beyond the "
                        f"{lim.max_total_drawdown_pct:.2f}% limit; manual reset required",
                        now, observed=total_dd, limit=lim.max_total_drawdown_pct,
                    )
                )
        return tripped

    def _halt(
        self,
        code: ViolationCode,
        message: str,
        now: datetime,
        *,
        observed: float | None = None,
        limit: float | None = None,
        until: datetime | None = None,
    ) -> RiskViolation:
        s = self.state
        # An open-ended halt outranks a time-boxed one; never downgrade.
        if not (s.halted and s.halted_until is None and until is not None):
            s.halted = True
            s.halt_reason = message
            s.halt_code = code
            s.halted_at = now
            s.halted_until = until
        return RiskViolation(
            code=code, severity=Severity.HALT, message=message,
            observed=observed, limit=limit,
        )

    def reset_halt(self, reason: str = "manual reset") -> None:
        """Clear a halt. Deliberately manual -- an operator decides to resume."""
        s = self.state
        s.halted = False
        s.halt_reason = reason
        s.halt_code = None
        s.halted_at = None
        s.halted_until = None
        s.consecutive_losses = 0
        self.save()

    # -- the gate ---------------------------------------------------------

    def evaluate(
        self,
        signal: Signal,
        account: AccountState,
        market: MarketLimits | None = None,
        *,
        now: datetime | None = None,
    ) -> RiskDecision:
        """Approve or reject a signal, and size it if approved.

        Collects *every* violation rather than short-circuiting on the first, so
        the journal records the full picture of why a trade did not happen.
        """
        now = now or utc_now()
        lim = self.limits
        violations: list[RiskViolation] = []
        warnings: list[RiskViolation] = []
        equity = account.equity

        def reject(code: ViolationCode, msg: str, obs=None, cap=None) -> None:
            violations.append(
                RiskViolation(code=code, severity=Severity.REJECT, message=msg,
                              observed=obs, limit=cap)
            )

        def warn(code: ViolationCode, msg: str, obs=None, cap=None) -> None:
            warnings.append(
                RiskViolation(code=code, severity=Severity.WARNING, message=msg,
                              observed=obs, limit=cap)
            )

        def decide(qty: float, notional: float, risk_amt: float, why: str) -> RiskDecision:
            return RiskDecision(
                signal_id=signal.id, symbol=signal.symbol, side=signal.side,
                approved=not violations, quantity=qty, notional=notional,
                risk_amount=risk_amt,
                risk_pct_of_equity=(100.0 * risk_amt / equity) if equity > 0 else 0.0,
                reward_risk=signal.reward_risk, equity=equity, ts=now,
                violations=tuple(violations), warnings=tuple(warnings), rationale=why,
            )

        # 1. Account-level gates ------------------------------------------
        violations.extend(self._check_breakers(equity, now))
        if self.state.halted:
            reject(
                self.state.halt_code or ViolationCode.TRADING_HALTED,
                f"trading halted: {self.state.halt_reason}",
            )

        if signal.decision is not SignalDecision.PROCEED:
            reject(
                ViolationCode.SIGNAL_SCORE_TOO_LOW,
                f"signal decision is {signal.decision.value!r}, not 'proceed'",
                signal.score,
            )

        age_s = (now - signal.ts).total_seconds()
        if age_s > lim.max_signal_age_s:
            reject(ViolationCode.STALE_SIGNAL,
                   f"signal is {age_s:.0f}s old, limit {lim.max_signal_age_s:.0f}s",
                   age_s, lim.max_signal_age_s)

        if self.state.consecutive_losses >= lim.max_consecutive_losses:
            until = now + timedelta(hours=lim.consecutive_loss_cooldown_hours)
            violations.append(
                self._halt(
                    ViolationCode.CONSECUTIVE_LOSS_COOLDOWN,
                    f"{self.state.consecutive_losses} consecutive losses; cooling down "
                    f"for {lim.consecutive_loss_cooldown_hours:g}h",
                    now, observed=float(self.state.consecutive_losses),
                    limit=float(lim.max_consecutive_losses), until=until,
                )
            )

        if self.state.day_trade_count >= lim.max_trades_per_day:
            reject(ViolationCode.MAX_TRADES_PER_DAY,
                   f"{self.state.day_trade_count} trades today, limit "
                   f"{lim.max_trades_per_day}",
                   float(self.state.day_trade_count), float(lim.max_trades_per_day))

        if len(account.positions) >= lim.max_open_positions:
            reject(ViolationCode.MAX_OPEN_POSITIONS,
                   f"{len(account.positions)} positions open, limit "
                   f"{lim.max_open_positions}",
                   float(len(account.positions)), float(lim.max_open_positions))

        if not lim.allow_multiple_positions_per_symbol and account.position_for(signal.symbol):
            reject(ViolationCode.DUPLICATE_POSITION,
                   f"already holding {signal.symbol}; stacking is disabled")

        if equity <= 0:
            reject(ViolationCode.EQUITY_BELOW_FLOOR, f"equity is {equity:.2f}")
            return decide(0.0, 0.0, 0.0, "no equity to risk")

        # 2. Signal geometry ----------------------------------------------
        entry, stop = signal.entry_price, signal.stop_price
        wrong_side = (
            (signal.side is Side.BUY and stop >= entry)
            or (signal.side is Side.SELL and stop <= entry)
        )
        if wrong_side:
            reject(ViolationCode.STOP_ON_WRONG_SIDE,
                   f"{signal.side.value} stop {stop:g} is on the wrong side of entry "
                   f"{entry:g}", stop, entry)
            return decide(0.0, 0.0, 0.0, "stop is on the wrong side of the entry")

        stop_pct = signal.stop_distance_pct
        if stop_pct < lim.min_stop_distance_pct:
            reject(ViolationCode.STOP_TOO_TIGHT,
                   f"stop is {stop_pct:.3f}% away, minimum {lim.min_stop_distance_pct:.3f}%",
                   stop_pct, lim.min_stop_distance_pct)
        if stop_pct > lim.max_stop_distance_pct:
            reject(ViolationCode.STOP_TOO_WIDE,
                   f"stop is {stop_pct:.3f}% away, maximum {lim.max_stop_distance_pct:.3f}%",
                   stop_pct, lim.max_stop_distance_pct)

        rr = signal.reward_risk
        if signal.take_profit_price is None:
            if lim.require_take_profit:
                reject(ViolationCode.REWARD_RISK_TOO_LOW,
                       "no take-profit set and require_take_profit is on")
        elif rr is not None and rr < lim.min_reward_risk:
            reject(ViolationCode.REWARD_RISK_TOO_LOW,
                   f"reward:risk {rr:.2f} is below the {lim.min_reward_risk:.2f} minimum",
                   rr, lim.min_reward_risk)

        if signal.take_profit_price is not None:
            tp_wrong = (
                (signal.side is Side.BUY and signal.take_profit_price <= entry)
                or (signal.side is Side.SELL and signal.take_profit_price >= entry)
            )
            if tp_wrong:
                reject(ViolationCode.INVALID_PRICE,
                       f"take-profit {signal.take_profit_price:g} is on the wrong side "
                       f"of entry {entry:g} for a {signal.side.value}")

        # 3. Sizing --------------------------------------------------------
        # Loss per unit is the stop distance *plus* the costs of getting in and
        # out. Sizing on the raw stop distance systematically over-risks.
        slip_per_unit = entry * lim.slippage_buffer_bps / 10_000.0
        fee_per_unit = entry * lim.fee_rate * 2.0
        loss_per_unit = signal.stop_distance + slip_per_unit + fee_per_unit
        if loss_per_unit <= 0:
            reject(ViolationCode.INVALID_PRICE, "modelled loss per unit is not positive")
            return decide(0.0, 0.0, 0.0, "degenerate stop distance")

        risk_budget = equity * lim.max_risk_per_trade_pct / 100.0
        qty = risk_budget / loss_per_unit
        sizing_notes: list[str] = [
            f"risk budget {risk_budget:.2f} / loss-per-unit {loss_per_unit:.6f}"
        ]

        notional_cap = equity * lim.max_position_notional_pct / 100.0 * lim.max_leverage
        if qty * entry > notional_cap:
            qty = notional_cap / entry
            warn(ViolationCode.NOTIONAL_CAP_APPLIED,
                 f"size cut to the {lim.max_position_notional_pct:g}% notional cap "
                 f"({notional_cap:.2f})", qty * entry, notional_cap)
            sizing_notes.append("notional cap applied")

        spendable = account.free_balance * (1.0 - lim.free_balance_buffer_pct / 100.0)
        if signal.side is Side.BUY and qty * entry > spendable:
            qty = spendable / entry if entry > 0 else 0.0
            warn(ViolationCode.INSUFFICIENT_FREE_BALANCE,
                 f"size cut to spendable free balance {spendable:.2f}",
                 account.free_balance, spendable)
            sizing_notes.append("free-balance cap applied")

        if market is not None:
            if market.amount_max is not None and qty > market.amount_max:
                qty = market.amount_max
                sizing_notes.append("venue max amount applied")
            qty = quantize_down(qty, market.amount_step)
            sizing_notes.append("quantized to lot size")

        qty = max(qty, 0.0)
        notional = qty * entry
        risk_amount = qty * loss_per_unit

        if qty <= 0:
            reject(ViolationCode.SIZE_BELOW_MIN,
                   "computed size rounded to zero at this equity and stop distance")
        if market is not None:
            if market.amount_min is not None and 0 < qty < market.amount_min:
                reject(ViolationCode.SIZE_BELOW_MIN,
                       f"size {qty:g} is below the venue minimum {market.amount_min:g}",
                       qty, market.amount_min)
            if market.cost_min is not None and 0 < notional < market.cost_min:
                reject(ViolationCode.NOTIONAL_BELOW_MIN,
                       f"notional {notional:.2f} is below the venue minimum "
                       f"{market.cost_min:.2f}", notional, market.cost_min)

        # 4. Post-sizing invariants ---------------------------------------
        # Belt and braces: whatever the path above, the approved size must still
        # satisfy the per-trade and portfolio budgets.
        risk_pct = 100.0 * risk_amount / equity
        if risk_pct > lim.max_risk_per_trade_pct * 1.001:
            reject(ViolationCode.RISK_PER_TRADE_EXCEEDED,
                   f"sized risk {risk_pct:.3f}% exceeds the "
                   f"{lim.max_risk_per_trade_pct:.3f}% per-trade limit",
                   risk_pct, lim.max_risk_per_trade_pct)

        portfolio_risk_pct = 100.0 * (account.open_risk + risk_amount) / equity
        if portfolio_risk_pct > lim.max_portfolio_risk_pct:
            reject(ViolationCode.PORTFOLIO_RISK_EXCEEDED,
                   f"open risk would reach {portfolio_risk_pct:.2f}%, limit "
                   f"{lim.max_portfolio_risk_pct:.2f}%",
                   portfolio_risk_pct, lim.max_portfolio_risk_pct)

        gross_exposure = (account.open_notional + notional) / equity
        if gross_exposure > lim.max_leverage * 1.001:
            reject(ViolationCode.LEVERAGE_EXCEEDED,
                   f"gross exposure {gross_exposure:.2f}x exceeds max leverage "
                   f"{lim.max_leverage:.2f}x", gross_exposure, lim.max_leverage)

        if violations:
            qty = notional = risk_amount = 0.0
            why = "; ".join(v.message for v in violations)
        else:
            why = (
                f"{signal.side.value} {qty:g} {signal.symbol} @ ~{entry:g}: risking "
                f"{risk_amount:.2f} ({risk_pct:.2f}% of {equity:.2f}) to the stop at "
                f"{stop:g} ({stop_pct:.2f}% away)"
                + (f", target R:R {rr:.2f}" if rr else "")
                + f" [{'; '.join(sizing_notes)}]"
            )
        return decide(qty, notional, risk_amount, why)

    # -- outcome reporting ------------------------------------------------

    def register_entry(self, now: datetime | None = None) -> None:
        """Count a trade against the daily budget once it is actually filled."""
        self.state.day_trade_count += 1
        self.save()

    def register_trade_closed(
        self, trade: Trade, equity_after: float, now: datetime | None = None
    ) -> list[RiskViolation]:
        """Fold a closed trade into breaker state and re-test the breakers."""
        now = now or utc_now()
        s = self.state
        s.day_realized_pnl += trade.net_pnl
        if trade.net_pnl < 0:
            s.consecutive_losses += 1
        else:
            s.consecutive_losses = 0
        return self.on_equity_update(equity_after, now)

    # -- reporting --------------------------------------------------------

    def status(self) -> dict:
        """Operator-facing snapshot. Safe to log and to print in alerts."""
        s, lim = self.state, self.limits
        day_dd = (
            100.0 * (s.day_start_equity - s.last_equity) / s.day_start_equity
            if s.day_start_equity > 0 else 0.0
        )
        total_dd = (
            100.0 * (s.peak_equity - s.last_equity) / s.peak_equity
            if s.peak_equity > 0 else 0.0
        )
        return {
            "trading_day": s.trading_day.isoformat(),
            "equity": round(s.last_equity, 2),
            "day_start_equity": round(s.day_start_equity, 2),
            "day_realized_pnl": round(s.day_realized_pnl, 2),
            "day_drawdown_pct": round(day_dd, 3),
            "day_drawdown_limit_pct": lim.max_daily_drawdown_pct,
            "total_drawdown_pct": round(total_dd, 3),
            "total_drawdown_limit_pct": lim.max_total_drawdown_pct,
            "trades_today": s.day_trade_count,
            "trades_per_day_limit": lim.max_trades_per_day,
            "consecutive_losses": s.consecutive_losses,
            "halted": s.halted,
            "halt_reason": s.halt_reason,
            "halted_until": s.halted_until.isoformat() if s.halted_until else None,
        }
