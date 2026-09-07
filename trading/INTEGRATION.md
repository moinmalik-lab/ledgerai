# Connecting to Binance and going live

A staged path from "installed" to "trading real money", with a gate at each
stage. The gates are the point. Skipping them is how people fund their
education rather than their account.

| Stage | What runs | Real money at risk | Gate to the next stage |
|---|---|---|---|
| 0 | Offline demo | none | tests pass, demo runs |
| 1 | Backtest on real Binance history | none | the strategy survives 2 years of real data |
| 2 | Binance **testnet** (paper) | none | 4+ weeks running clean, no crashes, journal makes sense |
| 3 | Live, minimum size | small, capped | 3+ months matching paper behaviour |

Most people should stop at stage 2 for a long time. There is no deadline.

---

## Stage 0 — Install and verify offline

```bash
git clone git@github.com:moinmalik-lab/ledgerai-trader.git
cd ledgerai-trader

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

pytest -q                          # 153 tests, no network needed
python scripts/demo_backtest.py    # whole pipeline, synthetic data
```

Then create your local config and secrets files:

```bash
cp config/config.example.yaml config/config.yaml
cp .env.example .env
```

Both are gitignored. `.env` is the only place credentials ever go — the config
loader raises an error if it finds `api_key` in a YAML file.

**Gate:** 153 tests pass and the demo prints a report.

---

## Stage 1 — Backtest on real Binance history

No keys needed. In `backtest` mode the connector is built **without**
credentials and refuses `create_order`, so it physically cannot trade. It reads
Binance's public candle endpoint.

```bash
python -m ledgerai_trader backtest BTC/USDT --days 730 --save-dir data
python -m ledgerai_trader backtest ETH/USDT --days 730 --save-dir data
```

`--save-dir` caches the raw candles so you can re-run instantly against the same
data while tuning:

```bash
python -m ledgerai_trader backtest BTC/USDT --data-dir data
```

### Reading the result honestly

```
  equity        10,000.00 -> 11,240.00 (+12.40%)
  max drawdown  8.30% (912.00)
  trades        74 | win rate 41.9% | PF 1.44 | avg +0.31R
  costs         fees 421.00 + slippage 210.00 = 6.31% of start
  gating        4,180 signals, 3,090 skipped, 1,016 risk-rejected, 2 breaker trips
```

What to actually look at, in order:

1. **Trade count.** Under ~50 trades, the result is noise. Any conclusion from
   12 trades is a story you told yourself.
2. **Cost drag.** If fees + slippage are a large fraction of gross profit, the
   edge does not survive contact with a real venue. This line is why it is
   printed separately.
3. **Max drawdown**, not return. Ask whether you would still be running the
   system on the worst day of that curve. Most people would not.
4. **Profit factor** below ~1.3 after costs is not an edge, it is a coin flip
   with extra steps.
5. **Out-of-sample.** Run 2023 and 2024 separately. If the parameters that shine
   on one year are mediocre on the other, you have fitted noise.

> The bundled strategy is a **reference implementation of the interface**, not a
> researched edge. I have not validated it on real market data, and you should
> assume it does not work until your own backtests say otherwise. The synthetic
> numbers in `README.md` are a wiring demonstration and prove nothing.

**Gate:** the strategy is profitable after costs, on 2+ years, across at least
two symbols, with a drawdown you could actually sit through. If it is not, tune
`config/config.yaml` or replace `strategy.py` — do not proceed on hope.

---

## Stage 2 — Binance testnet (paper trading)

Free, instant, and no real money. Testnet accounts come pre-funded with fake
balances.

### Get testnet keys

1. Go to **https://testnet.binance.vision**
2. Log in with GitHub (no Binance account needed)
3. Click **Generate HMAC_SHA256 Key**
4. Copy both the key and the secret — the secret is shown once

### Configure

In `.env`:

```bash
LEDGERAI_TRADING_MODE=paper
BINANCE_TESTNET_API_KEY=your_testnet_key_here
BINANCE_TESTNET_API_SECRET=your_testnet_secret_here
```

Leave `BINANCE_API_KEY` / `BINANCE_API_SECRET` empty and
`LEDGERAI_ALLOW_LIVE_TRADING` commented out.

### Verify and run

```bash
python -m ledgerai_trader check
```

Expect `mode=PAPER`, `"sandbox": true`, and a line per symbol with the live
minimum notional and lot size. If `check` fails here, fix it before running the
loop — it is deliberately the cheapest place to find a problem.

```bash
python -m ledgerai_trader paper --interval 300      # a pass every 5 minutes
```

Run it continuously under `tmux`, `screen`, or systemd:

```bash
tmux new -s trader
source .venv/bin/activate
python -m ledgerai_trader paper --interval 300
# detach: Ctrl-b then d
```

<details>
<summary>systemd unit (Linux server)</summary>

```ini
# /etc/systemd/system/ledgerai-trader.service
[Unit]
Description=LedgerAI Trader (paper)
After=network-online.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/home/youruser/ledgerai-trader
ExecStart=/home/youruser/ledgerai-trader/.venv/bin/python -m ledgerai_trader paper --interval 300
Restart=on-failure
RestartSec=30

[Install]
WantedBy=multi-user.target
```

Restarting is safe: circuit-breaker state is persisted to `state/risk_state.json`,
so a restart does not reset a halt or the day's drawdown budget.
</details>

### Watch it

```bash
python -m ledgerai_trader status                    # drawdown, breakers, trades today
python -m ledgerai_trader journal                   # today's decisions
python -m ledgerai_trader journal --event risk_rejected
python -m ledgerai_trader journal --event signal_skipped
tail -f journal/events-$(date -u +%F).jsonl | jq .  # live stream
```

Read the `risk_rejected` and `signal_skipped` lines especially. They tell you
what the system *declined* to do and why — which is most of what it does, and
the fastest way to find a misconfigured limit.

### Testnet caveats

- Testnet order books are thin and prices drift from the real market. **Fill
  quality on testnet tells you nothing** about real slippage.
- Binance periodically wipes testnet accounts and keys. Regenerate when it stops
  authenticating.
- What testnet *does* prove: your keys work, the loop survives days of running,
  errors are handled, and the journal tells a coherent story.

**Gate:** 4+ weeks of continuous running with no unhandled crash, a journal you
can read and understand, and behaviour that matches what the backtest led you to
expect.

---

## Stage 3 — Going live

Read the **Before you arm this** section below first. All of it.

### Create a live API key

1. Binance → **Profile → API Management → Create API**
2. Choose **System generated** (HMAC), label it something identifiable
3. Permissions:
   - **Enable Reading** — yes
   - **Enable Spot & Margin Trading** — yes
   - **Enable Withdrawals** — **NO. Never.** A leaked key with withdrawal rights
     empties the account; without it, the worst case is unwanted trades.
   - Futures / margin — no, this system is spot-only and sizes for spot
4. **Restrict access to trusted IPs** and enter your server's IP. Binance
   requires this for trading permissions to persist, and it is the single most
   effective control you have.
5. Copy the secret immediately — it is shown once.

**Use a subaccount** (Binance → Subaccounts) funded only with money you can
lose entirely. The key then cannot touch your main balance at all.

### Arm it — all three interlocks

Live orders require **all three**, and they are re-checked on *every order*, not
once at startup:

```yaml
# config/config.yaml
mode: live
```

```bash
# .env
BINANCE_API_KEY=your_live_key
BINANCE_API_SECRET=your_live_secret
LEDGERAI_ALLOW_LIVE_TRADING=yes-i-accept-the-risk    # exact string, uncommented
```

Confirm before running:

```bash
python -m ledgerai_trader check
```

You want to see `mode=LIVE !! LIVE CAPITAL !!` and
`live trading is ARMED`. If it says **DISARMED**, one interlock is missing and
nothing will be sent — that is the design working.

### Start smaller than feels sensible

For the first month, tighten `config/config.yaml` well below defaults:

```yaml
risk:
  max_risk_per_trade_pct: 0.25    # a quarter of the 1% default
  max_position_notional_pct: 5.0
  max_open_positions: 1
  max_trades_per_day: 2
  max_daily_drawdown_pct: 2.0
  max_total_drawdown_pct: 5.0     # halts and requires a manual reset
strategy:
  symbols:
    - BTC/USDT                    # one symbol until you trust it
```

At 0.25% risk on a €1,000 subaccount you are risking €2.50 per trade. That is
the correct order of magnitude for month one. The purpose is to find the bugs
that only appear with real money — a wrong minimum notional, an unexpected
rejection — while those bugs are cheap.

Scale up only after the live journal matches the paper journal.

### To stop

```bash
# graceful: Ctrl-C, or
systemctl stop ledgerai-trader

# hard disarm, from anywhere:
unset LEDGERAI_ALLOW_LIVE_TRADING
# or set mode: paper in config.yaml, or LEDGERAI_TRADING_MODE=paper in .env
```

`LEDGERAI_TRADING_MODE` overrides the config file, so a single environment
variable forces paper mode without editing anything.

Stopping the process does **not** close open positions. Flatten them in the
Binance UI if you are stopping for good.

---

## Before you arm this — the honest list

### The gap that matters most: stops are not resting at the venue

Right now `session.py` monitors the stop **in process**. If the process dies, the
machine reboots, or the network drops, an open position has **no protection at
the exchange**. A weekend gap or a flash crash with the process down is an
uncapped loss — which defeats the entire point of the risk layer.

Before live trading with any size that matters, the system should place a
venue-resident **OCO order** (stop-loss + take-profit as one Binance order)
immediately after each entry, so the exchange enforces the stop whether or not
the bot is alive. CCXT supports this for Binance spot.

**This is not built yet.** I can add it — say the word and it is the next commit.
Until then, treat every position as unprotected whenever the process is not
running, and size accordingly.

### The others

- **The strategy is unvalidated.** See stage 1. It is a working example of the
  interface, not an edge I have tested on real markets.
- **No reconciliation on restart.** The session does not re-read open orders and
  positions from Binance at startup, so a restart loses track of anything it had
  open. Flatten positions before restarting, or accept the gap.
- **Backtest slippage is modelled, not measured.** Fixed bps, infinite depth
  assumed. Real fills on size are worse. Treat every backtest as an optimistic
  upper bound.
- **Single process, single account.** Two instances on one account would each
  size against the full balance and blow through the portfolio risk limit.
- **US users:** Binance.com is not available to you. Binance.US is a different
  venue with different symbols, fees, and liquidity — set
  `exchange_id: binanceus` in `config.yaml`. It has **no testnet**, which means
  stage 2 is unavailable there; use `mode: paper` without credentials (the
  system then simulates the account) and understand you are skipping a real gate.
- **Tax and reporting are your problem.** The journal's `trades.csv` is a
  starting point, not a tax return.
- **Nothing here is financial advice.** Automated trading can lose money faster
  than manual trading, including all of it.

---

## Tuning

Everything in `config/config.yaml` is documented inline. The values worth
revisiting first:

| Setting | Effect |
|---|---|
| `strategy.min_score` | raise (→0.85) for fewer, higher-conviction entries |
| `strategy.entry_timeframe` / `confirm_timeframe` | `4h`/`1d` trades far less often than `1h`/`4h` |
| `strategy.atr_stop_multiple` | wider stops = fewer stop-outs, smaller positions |
| `strategy.target_reward_risk` | raising it lowers win rate, raises payoff per win |
| `risk.max_risk_per_trade_pct` | the single biggest lever on your equity curve's volatility |
| `risk.fee_rate` | set to your actual Binance tier, or sizing is wrong |

Set `risk.fee_rate` to your real fee tier before trusting any backtest. The
default 0.001 (0.1%) is Binance's standard spot taker fee; BNB discounts and VIP
tiers lower it.

**Any value you set is still bounded by the `ABS_*` ceilings in
`ledgerai_trader/risk.py`.** A config that tries to exceed one fails to load
rather than running. Raising a ceiling is a code change — that friction is
deliberate.

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `check` fails on `load_markets` | network, firewall, or Binance is geo-blocked for you. Try `curl https://api.binance.com/api/v3/ping` |
| `AuthError: credentials rejected` | wrong key/secret, key deleted, or IP not whitelisted |
| `live trading is DISARMED` | one of the three interlocks is missing — the check message says which |
| `notional_below_min` on every signal | account too small for the symbol's minimum order (Binance spot is ~10 USDT). Fund more, or lower `max_position_notional_pct` won't help — you need more equity |
| `stale_signal` rejections | `--interval` is longer than `risk.max_signal_age_s` |
| `MalformedResponseError` | Binance returned something unexpected. This is intentional — the system halts rather than trading on a payload it does not understand. Check the journal `error` event for the raw payload |
| Trading halted, won't resume | a breaker tripped. `python -m ledgerai_trader status` explains which; review, then `python -m ledgerai_trader reset-halt` |
| Timestamp / recvWindow errors | server clock drift. `sudo timedatectl set-ntp true` |
