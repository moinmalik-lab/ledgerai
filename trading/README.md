# LedgerAI Trader

A risk-first foundation for algorithmic crypto trading on CCXT venues.

The design premise is capital preservation, not profit maximisation. The
strategy is the least important part of this package and the easiest to replace;
the parts that matter are the ones that decide **how much** and **whether at
all**, and those are enforced in code rather than trusted to configuration or to
whoever is running it.

> **Status: foundation.** The included strategy is a plain multi-factor trend
> follower and has **not** been validated on real market data. Nothing here is
> financial advice. Do not point this at live capital until you have run your own
> backtests on real history and a long paper period, and understand every limit
> below.

---

## Layout

```
trading/
├── ledgerai_trader/
│   ├── models.py        typed JSON objects for every stage (pydantic)
│   ├── config.py        YAML config + environment secrets, live interlocks
│   ├── errors.py        retryable vs fatal error taxonomy
│   ├── exchange.py      CCXT connector: sandbox default, backoff, validation
│   ├── market_data.py   multi-timeframe ingestion, staleness and freshness
│   ├── indicators.py    EMA / RSI / ATR / breakout levels (numpy, no lookahead)
│   ├── strategy.py      multi-factor, multi-timeframe signal generation
│   ├── risk.py          position sizing, hard ceilings, circuit breakers
│   ├── execution.py     order construction, paper broker, the risk gate
│   ├── journal.py       append-only JSONL audit trail + CSV trade ledger
│   ├── backtest.py      event-driven backtester with fees and slippage
│   ├── session.py       the live decision loop
│   └── cli.py           check / status / backtest / paper / journal
├── config/config.example.yaml
├── scripts/demo_backtest.py
├── tests/               153 tests
└── .env.example
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e "trading[dev]"

cp trading/.env.example trading/.env
cp trading/config/config.example.yaml trading/config/config.yaml

# See the whole pipeline offline -- no keys, no network:
python trading/scripts/demo_backtest.py

# Validate config and reach the venue:
python -m ledgerai_trader check

# Backtest on real history (downloads public candles, cannot place orders):
python -m ledgerai_trader backtest BTC/USDT --days 365 --save-dir trading/data

# Paper trade against Binance testnet:
python -m ledgerai_trader paper --interval 60

# Inspect what it decided and why:
python -m ledgerai_trader status
python -m ledgerai_trader journal --event risk_rejected
```

`python -m ledgerai_trader` works from the `trading/` directory; after
`pip install -e trading` the `ledgerai-trader` command works anywhere.

---

## The three safety layers

### 1. Live trading takes three independent keys

Real orders require **all** of:

1. `mode: live` in `config.yaml` (or `LEDGERAI_TRADING_MODE=live`),
2. `LEDGERAI_ALLOW_LIVE_TRADING=yes-i-accept-the-risk` in the environment,
3. real API credentials in the environment.

Anything short of all three runs against the venue testnet. The check happens on
**every order**, not once at startup, so a mode changed at runtime cannot slip an
order onto the real venue. `backtest` mode is built without credentials at all
and its connector refuses `create_order` outright.

Credentials are read from the environment only. `load_config` raises if it finds
`api_key` or `api_secret` in a YAML file, and the journal scrubs anything whose
key looks like a secret before writing.

### 2. Risk limits are ceilings in code, not suggestions in a file

`risk.py` defines `ABS_*` constants that bound the config schema itself:

| Limit | Default | Hard ceiling |
|---|---|---|
| Risk per trade | 1.0% | **2.0%** |
| Position notional | 20% of equity | 25% |
| Portfolio open risk | 4.0% | 6.0% |
| Daily drawdown halt | 5.0% | **5.0%** |
| Total drawdown halt | 15% | 20% |
| Open positions | 3 | 10 |
| Trades per day | 8 | 25 |
| Leverage | 1.0x (spot) | 1.0x |

`max_risk_per_trade_pct: 10` does not run — it fails to load. Config can only
ever tighten. Raising a ceiling is a code change and a code review.

Sizing works backwards from the stop, and charges the cost of trading:

```
loss_per_unit = stop_distance + entry x slippage_bps + entry x fee_rate x 2
quantity      = (equity x risk_pct) / loss_per_unit
```

then clamps against the notional cap, free balance, venue lot size and minimum
notional — always rounding **down** — and re-checks the per-trade and portfolio
budgets afterwards. Sizing on the raw stop distance systematically over-risks by
the round-trip cost; this does not.

### 3. Circuit breakers survive a restart

| Breaker | Trips when | Clears |
|---|---|---|
| Daily drawdown | equity falls 5% below the day's open | next UTC day |
| Total drawdown | equity falls 15% below the high-water mark | manual reset only |
| Consecutive losses | 4 losses in a row | after a 12h cooldown |
| Trades per day | 8 entries in one UTC day | next UTC day |
| Equity floor | equity below an absolute floor | manual reset |

Breaker state is written atomically to `trading/state/risk_state.json`. Killing
and restarting the process does **not** hand the strategy a fresh 5% to lose.
Clearing a total-drawdown halt is deliberately a human action:

```bash
python -m ledgerai_trader reset-halt
```

---

## Multi-factor signal validation

No signal reaches the risk layer on a single condition. Seven factors are
evaluated on every bar; four can veto outright regardless of the aggregate score.

| Factor | Mandatory | Passes when |
|---|---|---|
| `data_sufficiency` | yes | every indicator has warmed up |
| `htf_trend` | yes | 4h EMA21 > EMA55 — the higher timeframe agrees |
| `entry_trend` | yes | 1h EMAs aligned and price on the right side of EMA21 |
| `volume` | yes | the bar's volume clears its 20-bar average |
| `momentum` | no | RSI(14) inside `[45, 72]` — moving, not exhausted |
| `volatility` | no | ATR% inside `[0.3%, 12%]` — not dead, not disorderly |
| `structure` | no | close breaks the prior 20-bar extreme |

A weighted score must reach `min_score` (0.70) **and** every mandatory factor
must pass. Stops are `2 x ATR` from entry and targets are a configured multiple
of that distance, so both scale with measured volatility rather than a fixed
percentage.

Breakout levels exclude the current bar — comparing a bar's close to a window
containing that same bar is trivially self-confirming. Indicators use only data
at or before the bar being evaluated, so a backtest and live agree by
construction.

---

## Audit trail

Every decision is one JSON object, appended to `trading/journal/events-<UTC
date>.jsonl`, including the decisions to do nothing:

```
session_start · market_data · signal_evaluated · signal_skipped
risk_approved · risk_rejected · order_submitted · order_filled · order_rejected
position_opened · position_closed · circuit_breaker_tripped · equity_snapshot · error
```

A skipped signal that is not written down is indistinguishable from a signal the
system never saw — that is the difference between a diagnosable strategy and a
mystery. Closed trades are additionally mirrored to `trading/journal/trades.csv`.

Alerts name the pair, timeframe, setup score and the per-factor breakdown:

```
--- SIGNAL SKIP | BTC/USDT | 1h | score 0.62 | BUY
    entry 63120.5  stop 61847.2 (2.02%)  target 65667.1  R:R 2.00
    [PASS] htf_trend (mandatory) observed=412.7 threshold=0 ...
    [FAIL] volume (mandatory) observed=812.4 threshold=1100.0 ...
    rationale: buy setup scored 0.62 vs the 0.70 minimum; vetoed by
               mandatory factor(s): volume
```

Replay any day with `python -m ledgerai_trader journal --date 2026-09-07 --raw`.

---

## Backtesting

The backtester runs the **same** strategy and the **same** `RiskManager` that
live trading uses; only the broker is swapped for a simulator. A backtest that
reimplements the strategy tests the reimplementation.

Fidelity choices, all deliberately pessimistic:

* only closed candles are visible, and the confirmation timeframe is truncated
  to bars that had closed by the entry bar's close — no lookahead,
* fees and adverse slippage are charged on **both** legs,
* when a bar's range spans both stop and target, the **stop** is assumed first,
* circuit breakers are live, so the equity curve reflects halts actually taken.

The report separates cost drag from strategy edge, and counts what the gates
rejected:

```
  equity        10,000.00 -> 12,293.76 (+22.94%)
  max drawdown  0.60% (74.44)
  trades        26 | win rate 96.2% | PF 37.34 | avg +1.58R
  costs         fees 118.32 + slippage 59.16 = 1.77% of start
  gating        571 signals, 302 skipped, 243 risk-rejected, 0 breaker trips
```

**Read backtest numbers sceptically.** Slippage is modelled as a fixed spread and
real fills on size are worse; the simulator assumes infinite depth at one tick.
Treat any backtest result as an optimistic upper bound. The numbers above come
from the synthetic demo and say nothing about real markets.

---

## Network and error handling

`ExchangeConnector` wraps CCXT with an explicit retry policy:

| Failure | Reads | Order placement |
|---|---|---|
| `RateLimitExceeded`, `DDoSProtection` | retry with backoff | retry — the venue rejected it, nothing executed |
| `ExchangeNotAvailable`, `OnMaintenance` | retry with backoff | retry |
| `RequestTimeout`, `NetworkError` | retry with backoff | **never** — raise for reconciliation |
| `AuthenticationError`, `InvalidOrder`, `InsufficientFunds` | fatal | fatal |

Retrying an order after an ambiguous timeout is how you end up with double size,
so the connector refuses and tells you to reconcile. Backoff is exponential with
full jitter, client-side rate limiting is on by default.

Every response is validated before the strategy sees it. A malformed OHLCV row,
an out-of-order candle, a fill with no price, a ticker with no last price — all
raise `MalformedResponseError` rather than becoming a number to trade on. A
repeated newest candle (normal across pages) is deduped rather than rejected.

---

## Tests

```bash
cd trading && python -m pytest         # 153 tests
```

Coverage is weighted towards the guardrails, because those are the tests whose
regression costs money:

* `test_risk.py` — hard ceilings, sizing under every cap, all five breakers,
  persistence across restarts
* `test_exchange.py` — sandbox defaults, the never-retry-an-ambiguous-order rule,
  malformed payload rejection
* `test_config.py` — credentials refused in YAML, all three live interlocks
* `test_execution.py` — the risk gate cannot be bypassed or reused
* `test_backtest.py` — no lookahead, cost accounting, an 83% price crash
  producing a ~1% account drawdown
* `test_session.py` / `test_strategy.py` / `test_journal.py` — loop wiring,
  factor vetoes, audit completeness

---

## Known limits

Things a production deployment needs that this foundation does not have:

* **Stops are not resting at the venue.** `session.py` monitors the stop in
  process. A disconnected process means an unprotected position. Place a real
  stop order with the entry before running this with meaningful size.
* **No order reconciliation on restart.** The session does not re-read open
  orders and positions from the venue at startup.
* **Spot long only by default.** `allow_shorts` exists and the risk layer sizes
  shorts, but nothing here models margin, funding, or liquidation.
* **Single-process, single-account.** No concurrency control; two instances
  sharing one account would each size against the full balance.
* **Fixed slippage model.** No order book depth, no market impact.
* **The strategy is unvalidated.** It is a reference implementation of the
  interface, not a researched edge.
