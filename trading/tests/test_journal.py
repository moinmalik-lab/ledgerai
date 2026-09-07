"""Journal: everything is recorded, nothing sensitive is."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone

from conftest import make_signal
from ledgerai_trader.journal import TradeJournal, scrub
from ledgerai_trader.models import (
    EventType,
    OrderIntent,
    OrderResult,
    OrderType,
    RiskDecision,
    RiskViolation,
    Severity,
    Side,
    SignalDecision,
    Trade,
    TradingMode,
    ViolationCode,
)

NOW = datetime(2024, 6, 1, 12, 0, tzinfo=timezone.utc)


def journal(tmp_path) -> TradeJournal:
    return TradeJournal(tmp_path, mode=TradingMode.PAPER, echo=False)


def read_lines(j: TradeJournal) -> list[dict]:
    return [json.loads(line) for line in j.event_path().read_text().splitlines()]


def test_events_are_appended_as_json_lines(tmp_path):
    j = journal(tmp_path)
    j.write(EventType.SESSION_START, "up")
    j.write(EventType.ERROR, "down")
    lines = read_lines(j)
    assert [e["event"] for e in lines] == ["session_start", "error"]
    assert all(e["mode"] == "paper" for e in lines)


def test_a_skipped_signal_is_journalled_just_like_a_taken_one(tmp_path):
    """A skip that is not written down is indistinguishable from a missed bar."""
    j = journal(tmp_path)
    j.signal(make_signal(decision=SignalDecision.SKIP, score=0.3))
    j.signal(make_signal(decision=SignalDecision.PROCEED, score=0.9))
    events = [e["event"] for e in read_lines(j)]
    assert events == ["signal_skipped", "signal_evaluated"]


def test_risk_rejections_record_every_blocking_code(tmp_path):
    j = journal(tmp_path)
    decision = RiskDecision(
        signal_id="sig_1", symbol="BTC/USDT", side=Side.BUY, approved=False,
        violations=(
            RiskViolation(code=ViolationCode.STOP_TOO_TIGHT, severity=Severity.REJECT,
                          message="stop too tight", observed=0.01, limit=0.15),
            RiskViolation(code=ViolationCode.MAX_TRADES_PER_DAY,
                          severity=Severity.REJECT, message="too many trades"),
        ),
        rationale="blocked",
    )
    j.risk_decision(decision)
    payload = read_lines(j)[0]
    assert payload["event"] == "risk_rejected"
    codes = [v["code"] for v in payload["payload"]["violations"]]
    assert codes == ["stop_too_tight", "max_trades_per_day"]


def test_credentials_are_scrubbed_before_they_reach_disk(tmp_path):
    j = journal(tmp_path)
    j.write(EventType.SESSION_START, "start", payload={
        "apiKey": "AKIA-REAL-KEY",
        "nested": {"api_secret": "hunter2", "safe": "keep-me"},
        "signature": "abc123",
    })
    raw = j.event_path().read_text()
    assert "AKIA-REAL-KEY" not in raw
    assert "hunter2" not in raw
    assert "abc123" not in raw
    assert "keep-me" in raw


def test_scrub_handles_lists_and_nesting():
    cleaned = scrub({"list": [{"token": "t"}, {"ok": 1}], "password": "p"})
    assert cleaned["password"] == "<redacted>"
    assert cleaned["list"][0]["token"] == "<redacted>"
    assert cleaned["list"][1]["ok"] == 1


def test_closed_trades_land_in_the_csv_ledger(tmp_path):
    j = TradeJournal(tmp_path, mode=TradingMode.PAPER, echo=False, write_trade_csv=True)
    trade = Trade(
        symbol="BTC/USDT", side=Side.BUY, quantity=0.1, entry_price=50_000.0,
        exit_price=52_000.0, opened_at=NOW, closed_at=NOW, gross_pnl=200.0,
        fees=10.2, net_pnl=189.8, return_pct=3.796, exit_reason="take_profit",
        r_multiple=1.9,
    )
    j.trade_closed(trade)
    rows = list(csv.DictReader(j.trades_path.open()))
    assert len(rows) == 1
    assert rows[0]["symbol"] == "BTC/USDT"
    assert float(rows[0]["net_pnl"]) == 189.8
    assert rows[0]["exit_reason"] == "take_profit"


def test_csv_header_is_written_once(tmp_path):
    j = TradeJournal(tmp_path, mode=TradingMode.PAPER, echo=False)
    trade = Trade(symbol="BTC/USDT", side=Side.BUY, quantity=1.0, entry_price=1.0,
                  exit_price=2.0, opened_at=NOW, closed_at=NOW, gross_pnl=1.0,
                  fees=0.0, net_pnl=1.0, return_pct=100.0, exit_reason="tp")
    j.trade_closed(trade)
    j.trade_closed(trade)
    lines = j.trades_path.read_text().strip().splitlines()
    assert len(lines) == 3 and lines[0].startswith("id,")


def test_order_lifecycle_is_recorded_end_to_end(tmp_path):
    j = journal(tmp_path)
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=0.1)
    j.order_submitted(intent)
    j.order_result(intent, OrderResult(
        intent_id=intent.id, accepted=True, status="filled", filled_quantity=0.1,
        average_price=50_010.0, fee=5.0, slippage_bps=2.0,
    ))
    events = [e["event"] for e in read_lines(j)]
    assert events == ["order_submitted", "order_filled"]


def test_rejected_orders_are_recorded_with_the_reason(tmp_path):
    j = journal(tmp_path)
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=0.1)
    j.order_result(intent, OrderResult(intent_id=intent.id, accepted=False,
                                       status="rejected", error="min notional"))
    entry = read_lines(j)[0]
    assert entry["event"] == "order_rejected"
    assert "min notional" in entry["message"]


def test_circuit_breaker_trips_are_recorded(tmp_path):
    j = journal(tmp_path)
    j.circuit_breaker([RiskViolation(
        code=ViolationCode.DAILY_DRAWDOWN_BREACHED, severity=Severity.HALT,
        message="daily drawdown 5.2%", observed=5.2, limit=5.0,
    )])
    entry = read_lines(j)[0]
    assert entry["event"] == "circuit_breaker_tripped"
    assert entry["payload"]["observed"] == 5.2


def test_journal_can_be_replayed(tmp_path):
    j = journal(tmp_path)
    j.write(EventType.SESSION_START, "a")
    j.write(EventType.SIGNAL_SKIPPED, "b", symbol="ETH/USDT")
    replayed = list(j.read_events())
    assert [e.event.value for e in replayed] == ["session_start", "signal_skipped"]
    assert replayed[1].symbol == "ETH/USDT"


def test_malformed_journal_lines_are_skipped_on_replay(tmp_path):
    j = journal(tmp_path)
    j.write(EventType.SESSION_START, "good")
    with j.event_path().open("a") as fh:
        fh.write("{not json\n")
    assert len(list(j.read_events())) == 1


def test_signal_alert_names_pair_timeframe_and_score(tmp_path):
    alert = TradeJournal.alert_for_signal(make_signal(score=0.83))
    assert "BTC/USDT" in alert and "1h" in alert and "0.83" in alert
    assert "entry 50000" in alert and "stop 49000" in alert
