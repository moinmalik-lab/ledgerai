"""Structured trade journal.

Append-only JSONL, one file per UTC day, plus a CSV ledger of closed trades for
spreadsheet-level review. Every decision the system makes goes here -- including
the ones where it decided to do nothing. A skipped signal that is not written
down is indistinguishable from a signal the system never saw, and that is the
difference between a diagnosable strategy and a mystery.

The journal never receives credentials: :meth:`TradeJournal.write` scrubs any
key whose name looks like a secret before serialising.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from .models import (
    EventType,
    JournalEvent,
    OrderIntent,
    OrderResult,
    RiskDecision,
    RiskViolation,
    Signal,
    SignalDecision,
    Trade,
    TradingMode,
    utc_now,
)

#: Substrings that mark a field as a secret. Matched case-insensitively.
_SECRET_HINTS = ("key", "secret", "token", "password", "passphrase", "signature", "auth")

_TRADE_CSV_COLUMNS = [
    "id", "closed_at", "opened_at", "symbol", "side", "quantity", "entry_price",
    "exit_price", "gross_pnl", "fees", "net_pnl", "return_pct", "r_multiple",
    "exit_reason", "signal_id",
]


def scrub(value: Any) -> Any:
    """Recursively redact anything that looks like a credential."""
    if isinstance(value, dict):
        return {
            k: ("<redacted>" if any(h in str(k).lower() for h in _SECRET_HINTS)
                else scrub(v))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [scrub(v) for v in value]
    return value


class TradeJournal:
    """Writes the audit trail. Cheap to construct, safe to share within a run."""

    def __init__(
        self,
        directory: str | Path = "trading/journal",
        *,
        mode: TradingMode = TradingMode.PAPER,
        echo: bool = True,
        write_trade_csv: bool = True,
        stream: Any = None,
    ) -> None:
        self.directory = Path(directory)
        self.mode = mode
        self.echo = echo
        self.write_trade_csv = write_trade_csv
        self.stream = stream or sys.stdout
        self.directory.mkdir(parents=True, exist_ok=True)

    # -- paths ------------------------------------------------------------

    def event_path(self, ts: datetime | None = None) -> Path:
        day = (ts or utc_now()).strftime("%Y-%m-%d")
        return self.directory / f"events-{day}.jsonl"

    @property
    def trades_path(self) -> Path:
        return self.directory / "trades.csv"

    # -- core write -------------------------------------------------------

    def write(
        self,
        event: EventType,
        message: str = "",
        *,
        symbol: str | None = None,
        payload: dict[str, Any] | None = None,
        alert: str | None = None,
    ) -> JournalEvent:
        """Append one event. Journalling failures never take the process down.

        A disk problem must not become a reason to leave an open position
        unmanaged, so a write error is reported on stderr and swallowed.
        """
        entry = JournalEvent(
            event=event, mode=self.mode, symbol=symbol, message=message,
            payload=scrub(payload or {}),
        )
        line = json.dumps(entry.to_json_dict(), separators=(",", ":"), sort_keys=True)
        try:
            path = self.event_path(entry.ts)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()
                os.fsync(fh.fileno())
        except OSError as exc:  # pragma: no cover - disk failure path
            print(f"[journal] WRITE FAILED ({exc}): {line}", file=sys.stderr)
        if self.echo:
            print(alert or self._format(entry), file=self.stream, flush=True)
        return entry

    @staticmethod
    def _format(entry: JournalEvent) -> str:
        stamp = entry.ts.strftime("%Y-%m-%d %H:%M:%S")
        where = f" {entry.symbol}" if entry.symbol else ""
        return f"[{stamp}] {entry.event.value.upper()}{where} :: {entry.message}"

    # -- typed helpers ----------------------------------------------------

    def session_start(self, config_summary: dict[str, Any]) -> JournalEvent:
        return self.write(
            EventType.SESSION_START,
            f"session started in {self.mode.value} mode",
            payload=config_summary,
        )

    def session_stop(self, summary: dict[str, Any] | None = None) -> JournalEvent:
        return self.write(EventType.SESSION_STOP, "session stopped", payload=summary or {})

    def signal(self, signal: Signal) -> JournalEvent:
        """Record a signal, taken or skipped, with the full factor breakdown."""
        taken = signal.decision is SignalDecision.PROCEED
        event = EventType.SIGNAL_EVALUATED if taken else EventType.SIGNAL_SKIPPED
        failed = signal.failed_factors
        message = (
            f"{signal.strategy} {signal.side.value} setup scored {signal.score:.2f}"
            + ("" if taken else f"; skipped -- failed: {', '.join(failed) or 'score'}")
        )
        return self.write(
            event, message, symbol=signal.symbol, payload=signal.to_json_dict(),
            alert=self.alert_for_signal(signal),
        )

    def risk_decision(self, decision: RiskDecision) -> JournalEvent:
        event = EventType.RISK_APPROVED if decision.approved else EventType.RISK_REJECTED
        return self.write(
            event, decision.rationale, symbol=decision.symbol,
            payload=decision.to_json_dict(),
            alert=self.alert_for_risk(decision),
        )

    def order_submitted(self, intent: OrderIntent) -> JournalEvent:
        return self.write(
            EventType.ORDER_SUBMITTED,
            f"{intent.side.value} {intent.quantity:g} {intent.symbol} "
            f"({intent.order_type.value})",
            symbol=intent.symbol, payload=intent.to_json_dict(),
        )

    def order_result(self, intent: OrderIntent, result: OrderResult) -> JournalEvent:
        if result.accepted:
            event = EventType.ORDER_FILLED
            message = (
                f"filled {result.filled_quantity:g} {intent.symbol} @ "
                f"{result.average_price:g}" if result.average_price
                else f"accepted, status={result.status}"
            )
            if result.slippage_bps is not None:
                message += f" (slippage {result.slippage_bps:+.1f} bps)"
        else:
            event = EventType.ORDER_REJECTED
            message = f"order rejected: {result.error}"
        return self.write(
            event, message, symbol=intent.symbol,
            payload={"intent": intent.to_json_dict(), "result": result.to_json_dict()},
        )

    def trade_closed(self, trade: Trade) -> JournalEvent:
        entry = self.write(
            EventType.POSITION_CLOSED,
            f"{trade.side.value} {trade.symbol} closed on {trade.exit_reason}: "
            f"net {trade.net_pnl:+.2f} ({trade.return_pct:+.2f}%"
            + (f", {trade.r_multiple:+.2f}R" if trade.r_multiple is not None else "")
            + ")",
            symbol=trade.symbol, payload=trade.to_json_dict(),
        )
        if self.write_trade_csv:
            self._append_trade_csv(trade)
        return entry

    def circuit_breaker(self, violations: list[RiskViolation]) -> list[JournalEvent]:
        return [
            self.write(
                EventType.CIRCUIT_BREAKER_TRIPPED, v.message,
                payload=v.to_json_dict(),
                alert=(
                    f"!! CIRCUIT BREAKER [{v.code.value}] {v.message} "
                    f"(observed {v.observed}, limit {v.limit})"
                ),
            )
            for v in violations
        ]

    def equity_snapshot(self, status: dict[str, Any]) -> JournalEvent:
        return self.write(
            EventType.EQUITY_SNAPSHOT,
            f"equity {status.get('equity')} | day dd "
            f"{status.get('day_drawdown_pct')}% | halted={status.get('halted')}",
            payload=status,
        )

    def error(self, exc: BaseException, context: str = "", **extra: Any) -> JournalEvent:
        return self.write(
            EventType.ERROR,
            f"{context}: {type(exc).__name__}: {exc}" if context
            else f"{type(exc).__name__}: {exc}",
            payload={"error_type": type(exc).__name__, "error": str(exc), **extra},
            alert=f"!! ERROR {context or ''} {type(exc).__name__}: {exc}".strip(),
        )

    # -- CSV ledger -------------------------------------------------------

    def _append_trade_csv(self, trade: Trade) -> None:
        try:
            exists = self.trades_path.exists()
            with self.trades_path.open("a", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=_TRADE_CSV_COLUMNS)
                if not exists:
                    writer.writeheader()
                row = trade.to_json_dict()
                writer.writerow({k: row.get(k) for k in _TRADE_CSV_COLUMNS})
        except OSError as exc:  # pragma: no cover - disk failure path
            print(f"[journal] trade CSV write failed: {exc}", file=sys.stderr)

    # -- operator-facing alerts -------------------------------------------

    @staticmethod
    def alert_for_signal(signal: Signal) -> str:
        """Human-readable rationale: pair, timeframe, score, and what decided it."""
        verdict = "TAKE" if signal.decision is SignalDecision.PROCEED else "SKIP"
        lines = [
            f"--- SIGNAL {verdict} | {signal.symbol} | {signal.timeframe} | "
            f"score {signal.score:.2f} | {signal.side.value.upper()}",
            f"    entry {signal.entry_price:g}  stop {signal.stop_price:g} "
            f"({signal.stop_distance_pct:.2f}%)"
            + (f"  target {signal.take_profit_price:g}"
               if signal.take_profit_price else "")
            + (f"  R:R {signal.reward_risk:.2f}" if signal.reward_risk else ""),
        ]
        for f in signal.factors:
            mark = "PASS" if f.passed else "FAIL"
            flag = " (mandatory)" if f.mandatory else ""
            observed = f" observed={f.value:.4g}" if f.value is not None else ""
            needed = f" threshold={f.threshold:.4g}" if f.threshold is not None else ""
            lines.append(f"    [{mark}] {f.name}{flag}{observed}{needed} {f.detail}")
        if signal.rationale:
            lines.append(f"    rationale: {signal.rationale}")
        return "\n".join(lines)

    @staticmethod
    def alert_for_risk(decision: RiskDecision) -> str:
        head = "APPROVED" if decision.approved else "REJECTED"
        lines = [
            f"--- RISK {head} | {decision.symbol} | {decision.side.value.upper()} | "
            f"qty {decision.quantity:g} | risk {decision.risk_amount:.2f} "
            f"({decision.risk_pct_of_equity:.2f}% of equity)"
        ]
        for v in decision.violations:
            lines.append(f"    [BLOCK] {v.code.value}: {v.message}")
        for w in decision.warnings:
            lines.append(f"    [WARN ] {w.code.value}: {w.message}")
        if decision.approved:
            lines.append(f"    rationale: {decision.rationale}")
        return "\n".join(lines)

    # -- replay -----------------------------------------------------------

    def read_events(self, ts: datetime | None = None) -> Iterator[JournalEvent]:
        """Re-read a day's journal. Malformed lines are skipped, not fatal."""
        path = self.event_path(ts)
        if not path.exists():
            return
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield JournalEvent.model_validate_json(line)
                except ValueError:
                    print(f"[journal] skipping malformed line in {path}", file=sys.stderr)
