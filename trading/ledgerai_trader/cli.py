"""Command-line entry points.

    python -m ledgerai_trader check                 # validate config + connectivity
    python -m ledgerai_trader status                # risk state and breakers
    python -m ledgerai_trader backtest BTC/USDT --days 365
    python -m ledgerai_trader paper --passes 10
    python -m ledgerai_trader reset-halt

Every command prints its mode first. If it does not say ``paper``, ``backtest``,
or an explicitly armed ``live``, stop and read the config.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .backtest import Backtester
from .config import LIVE_ARM_ENV, AppConfig, load_config
from .errors import TradingError
from .exchange import ExchangeConnector
from .journal import TradeJournal
from .models import OHLCVSeries, TradingMode
from .risk import RiskManager
from .session import TradingSession


def _banner(config: AppConfig) -> None:
    mode = config.mode.value.upper()
    marker = "!! LIVE CAPITAL !!" if config.mode is TradingMode.LIVE else "(no real funds)"
    print(f"=== LedgerAI Trader | mode={mode} {marker} ===")
    print(f"    venue     {config.exchange.exchange_id} ({config.exchange.market_type})")
    print(f"    symbols   {', '.join(config.strategy.symbols)}")
    print(f"    risk      {config.risk.max_risk_per_trade_pct:g}%/trade, "
          f"{config.risk.max_daily_drawdown_pct:g}% daily halt, "
          f"{config.risk.max_portfolio_risk_pct:g}% portfolio")
    print()


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_check(args: argparse.Namespace) -> int:
    """Validate configuration and prove we can reach the venue."""
    config = load_config(args.config)
    _banner(config)

    if config.mode is TradingMode.LIVE:
        try:
            config.assert_live_armed()
            print("    live trading is ARMED. Orders will use real funds.")
        except TradingError as exc:
            print(f"    live mode is configured but DISARMED: {exc}")
            print(f"    set {LIVE_ARM_ENV} to arm it, or set mode: paper.")
            return 1
    print(f"    credentials in environment: {config.exchange.has_credentials}")

    connector = ExchangeConnector.from_config(config)
    print(f"    connection: {json.dumps(connector.describe)}")
    try:
        connector.load_markets()
        for symbol in config.strategy.symbols:
            limits = connector.market_limits(symbol)
            price = connector.fetch_last_price(symbol)
            print(f"    {symbol}: last {price:g} | min qty {limits.amount_min} | "
                  f"min notional {limits.cost_min} | lot {limits.amount_step} | "
                  f"taker {limits.taker_fee:.4%}")
    except TradingError as exc:
        print(f"    VENUE CHECK FAILED: {exc}")
        return 1
    finally:
        connector.close()

    print("\n    config, limits, and connectivity all check out.")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Print persisted risk state -- drawdown, trade counts, active halts."""
    config = load_config(args.config)
    _banner(config)
    risk = RiskManager(config.risk, state_path=config.state_path)
    print(json.dumps(risk.status(), indent=2))
    if risk.state.halted:
        print("\n    TRADING IS HALTED. Review, then: "
              "python -m ledgerai_trader reset-halt")
        return 2
    return 0


def cmd_reset_halt(args: argparse.Namespace) -> int:
    """Clear a circuit breaker after a human has reviewed the cause."""
    config = load_config(args.config)
    risk = RiskManager(config.risk, state_path=config.state_path)
    if not risk.state.halted:
        print("not halted; nothing to reset.")
        return 0
    print(f"clearing halt: {risk.state.halt_reason}")
    if not args.yes:
        answer = input("type 'reset' to confirm: ").strip().lower()
        if answer != "reset":
            print("aborted.")
            return 1
    risk.reset_halt(args.reason)
    print("halt cleared. Consecutive-loss counter reset.")
    return 0


def _load_series_from_file(path: Path, symbol: str, timeframe: str) -> OHLCVSeries:
    """Load ``[[ts, o, h, l, c, v], ...]`` from JSON through the live validator."""
    rows = json.loads(path.read_text())
    return ExchangeConnector.parse_ohlcv(symbol, timeframe, rows)


def cmd_backtest(args: argparse.Namespace) -> int:
    """Fetch (or load) history and run the strategy over it."""
    config = load_config(args.config)
    config = config.model_copy(update={"mode": TradingMode.BACKTEST})
    _banner(config)
    scfg = config.strategy
    symbol = args.symbol or scfg.symbols[0]
    entry_tf, confirm_tf = scfg.entry_timeframe, scfg.confirm_timeframe

    series: dict[str, OHLCVSeries] = {}
    if args.data_dir:
        data_dir = Path(args.data_dir)
        for tf in {entry_tf, confirm_tf}:
            fname = f"{symbol.replace('/', '')}-{tf}.json"
            series[tf] = _load_series_from_file(data_dir / fname, symbol, tf)
            print(f"    loaded {len(series[tf])} {tf} candles from {fname}")
    else:
        connector = ExchangeConnector.from_config(config)
        since = int(
            (datetime.now(timezone.utc) - timedelta(days=args.days)).timestamp() * 1000
        )
        try:
            for tf in {entry_tf, confirm_tf}:
                print(f"    downloading {symbol} {tf} for {args.days}d ...")
                series[tf] = connector.fetch_ohlcv_history(symbol, tf, since_ms=since)
                print(f"      {len(series[tf])} candles "
                      f"{series[tf].candles[0].ts:%Y-%m-%d} -> "
                      f"{series[tf].candles[-1].ts:%Y-%m-%d}")
            if args.save_dir:
                out = Path(args.save_dir)
                out.mkdir(parents=True, exist_ok=True)
                for tf, s in series.items():
                    rows = [[int(c.ts.timestamp() * 1000), c.open, c.high, c.low,
                             c.close, c.volume] for c in s.candles]
                    (out / f"{symbol.replace('/', '')}-{tf}.json").write_text(
                        json.dumps(rows))
                print(f"    saved raw candles to {out}")
        except TradingError as exc:
            print(f"    DOWNLOAD FAILED: {exc}")
            return 1
        finally:
            connector.close()

    journal = None
    if args.journal:
        journal = TradeJournal(config.journal.directory, mode=TradingMode.BACKTEST,
                               echo=args.verbose)
    tester = Backtester(
        strategy_config=scfg, risk_limits=config.risk,
        execution_config=config.execution, initial_equity=args.equity,
        max_bars_in_trade=args.max_bars, journal=journal,
    )
    report = tester.run(series, symbol)
    print()
    print(report.summary())
    print("\n    Costs above are modelled, not measured. Real slippage on size is "
          "\n    worse than a fixed bps assumption -- treat this as an upper bound.")
    if args.json_out:
        Path(args.json_out).write_text(
            report.model_dump_json(indent=2, exclude={"equity_curve"})
        )
        print(f"    report written to {args.json_out}")
    return 0


def cmd_paper(args: argparse.Namespace) -> int:
    """Run the live decision loop against the testnet (or a simulated account)."""
    config = load_config(args.config)
    if config.mode is TradingMode.BACKTEST:
        print("mode is 'backtest'; use the backtest command.")
        return 1
    _banner(config)
    if config.mode is TradingMode.LIVE:
        config.assert_live_armed()
        print("    !! LIVE. Ctrl-C now if this was not deliberate.\n")

    session = TradingSession(config)
    try:
        session.start(paper_starting_equity=args.equity)
        session.run(interval_s=args.interval, max_passes=args.passes)
    except TradingError as exc:
        session.journal.error(exc, "session aborted")
        print(f"session aborted: {exc}")
        return 1
    return 0


def cmd_journal(args: argparse.Namespace) -> int:
    """Replay a day's journal from disk."""
    config = load_config(args.config)
    journal = TradeJournal(config.journal.directory, mode=config.mode, echo=False)
    when = datetime.strptime(args.date, "%Y-%m-%d").replace(tzinfo=timezone.utc) \
        if args.date else datetime.now(timezone.utc)
    count = 0
    for entry in journal.read_events(when):
        if args.event and entry.event.value != args.event:
            continue
        count += 1
        print(json.dumps(entry.to_json_dict()) if args.raw
              else f"[{entry.ts:%H:%M:%S}] {entry.event.value:22} "
                   f"{entry.symbol or '-':12} {entry.message}")
    print(f"\n    {count} events in {journal.event_path(when).name}")
    return 0


# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ledgerai_trader",
        description="Risk-first crypto trading foundation. Defaults to paper trading.",
    )
    parser.add_argument("--config", help="path to config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check", help="validate config and venue connectivity").set_defaults(
        func=cmd_check)
    sub.add_parser("status", help="show risk state and circuit breakers").set_defaults(
        func=cmd_status)

    reset = sub.add_parser("reset-halt", help="clear a circuit breaker (after review)")
    reset.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    reset.add_argument("--reason", default="manual reset after review")
    reset.set_defaults(func=cmd_reset_halt)

    bt = sub.add_parser("backtest", help="run the strategy over historical candles")
    bt.add_argument("symbol", nargs="?", help="defaults to the first configured symbol")
    bt.add_argument("--days", type=int, default=365)
    bt.add_argument("--equity", type=float, default=10_000.0)
    bt.add_argument("--max-bars", type=int, default=None,
                    help="force an exit after N bars in a trade")
    bt.add_argument("--data-dir", help="load candles from JSON instead of downloading")
    bt.add_argument("--save-dir", help="save downloaded candles here for reuse")
    bt.add_argument("--json-out", help="write the report as JSON")
    bt.add_argument("--journal", action="store_true", help="journal every decision")
    bt.add_argument("--verbose", action="store_true")
    bt.set_defaults(func=cmd_backtest)

    paper = sub.add_parser("paper", help="run the decision loop (paper by default)")
    paper.add_argument("--interval", type=float, default=60.0, help="seconds per pass")
    paper.add_argument("--passes", type=int, default=None, help="stop after N passes")
    paper.add_argument("--equity", type=float, default=10_000.0,
                       help="simulated starting equity when no testnet keys are set")
    paper.set_defaults(func=cmd_paper)

    jr = sub.add_parser("journal", help="replay journalled events")
    jr.add_argument("--date", help="UTC date, YYYY-MM-DD (default: today)")
    jr.add_argument("--event", help="filter to one event type")
    jr.add_argument("--raw", action="store_true", help="print raw JSON lines")
    jr.set_defaults(func=cmd_journal)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except TradingError as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ninterrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
