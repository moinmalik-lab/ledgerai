"""CCXT connection layer -- Binance by default, sandbox unless explicitly armed.

Three jobs, and nothing else:

1. **Connect safely.** Sandbox/testnet is the default. Live requires the three
   interlocks in :meth:`AppConfig.assert_live_armed`.
2. **Survive the network.** Exponential backoff with jitter on transient
   failures, and a hard rule that non-idempotent calls are only retried when the
   venue told us the request was *rejected* (so it cannot have executed). An
   ambiguous timeout on an order raises for reconciliation instead of blindly
   re-sending.
3. **Distrust the payload.** Every response is validated before it reaches the
   strategy. A malformed OHLCV row or a fill with no price is a
   :class:`MalformedResponseError`, not a number to trade on.
"""

from __future__ import annotations

import random
import time
from datetime import datetime, timezone
from typing import Any, Callable, TypeVar

import ccxt

from .config import AppConfig, ExchangeConfig
from .errors import (
    AuthError,
    ConfigError,
    ExchangeUnavailableError,
    InsufficientFundsError,
    MalformedResponseError,
    OrderRejectedError,
    RateLimitError,
    TransientError,
)
from .models import (
    AccountState,
    Candle,
    MarketLimits,
    OHLCVSeries,
    OrderIntent,
    OrderResult,
    OrderType,
    Side,
    TradingMode,
)

T = TypeVar("T")

#: Venue said "no" without executing anything -- safe to re-send an order.
_REJECTED_BEFORE_EXECUTION = (ccxt.RateLimitExceeded, ccxt.DDoSProtection,
                              ccxt.ExchangeNotAvailable, ccxt.OnMaintenance)
#: Ambiguous or transport-level -- safe to retry reads, never order placement.
_TRANSPORT = (ccxt.RequestTimeout, ccxt.NetworkError)


def _to_utc(ms: int | float) -> datetime:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)


def _step_from_precision(precision: Any, mode: int) -> float | None:
    """Normalise a CCXT precision value into a minimum increment.

    CCXT reports precision differently per venue (tick size vs decimal places);
    the risk layer only ever wants "what is the smallest step", so resolve it
    here rather than making every caller branch on ``precisionMode``.
    """
    if precision is None:
        return None
    try:
        p = float(precision)
    except (TypeError, ValueError):
        return None
    if p <= 0:
        return None
    if mode == ccxt.TICK_SIZE:
        return p
    if mode == ccxt.DECIMAL_PLACES:
        return 10.0 ** -int(p)
    return None  # SIGNIFICANT_DIGITS has no fixed step; fall back to ccxt rounding


class ExchangeConnector:
    """Thin, defensive wrapper over one CCXT exchange instance."""

    def __init__(
        self,
        config: ExchangeConfig | None = None,
        *,
        mode: TradingMode = TradingMode.PAPER,
        client: Any = None,
    ) -> None:
        self.config = config or ExchangeConfig()
        self.mode = mode
        # PAPER runs against the venue testnet. BACKTEST reads real public market
        # data -- testnet candle history is synthetic and worthless for research --
        # but is constructed without credentials, so it physically cannot trade.
        self.sandbox = mode is TradingMode.PAPER
        self.read_only = mode is TradingMode.BACKTEST
        self._markets_loaded = False
        self.client = client if client is not None else self._build_client()

    # -- construction -----------------------------------------------------

    def _build_client(self) -> Any:
        cfg = self.config
        try:
            factory = getattr(ccxt, cfg.exchange_id)
        except AttributeError as exc:
            raise ConfigError(f"unknown exchange id {cfg.exchange_id!r}") from exc

        params: dict[str, Any] = {
            "enableRateLimit": cfg.enable_rate_limit,
            "timeout": cfg.timeout_ms,
            "options": {"defaultType": cfg.market_type, "adjustForTimeDifference": True},
        }
        if cfg.api_key and cfg.api_secret and not self.read_only:
            params["apiKey"] = cfg.api_key.get_secret_value()
            params["secret"] = cfg.api_secret.get_secret_value()

        client = factory(params)
        if self.sandbox:
            try:
                client.set_sandbox_mode(True)
            except (ccxt.NotSupported, AttributeError) as exc:
                raise ConfigError(
                    f"{cfg.exchange_id} has no sandbox/testnet in CCXT; refusing to "
                    "fall through to live endpoints. Use mode=backtest, or pick a "
                    "venue with a testnet."
                ) from exc
        return client

    @classmethod
    def from_config(cls, config: AppConfig, *, client: Any = None) -> "ExchangeConnector":
        """Build from an :class:`AppConfig`, enforcing the live interlocks."""
        if config.mode is TradingMode.LIVE:
            config.assert_live_armed()
        return cls(config.exchange, mode=config.mode, client=client)

    @property
    def describe(self) -> dict[str, Any]:
        """Connection summary safe to journal -- contains no credentials."""
        return {
            "exchange_id": self.config.exchange_id,
            "market_type": self.config.market_type,
            "mode": self.mode.value,
            "sandbox": self.sandbox,
            "authenticated": self.config.has_credentials and not self.read_only,
            "read_only": self.read_only,
            "rate_limit_enabled": self.config.enable_rate_limit,
        }

    # -- retry engine -----------------------------------------------------

    def _call(
        self,
        fn: Callable[..., T],
        *args: Any,
        op: str = "",
        idempotent: bool = True,
        **kwargs: Any,
    ) -> T:
        """Invoke a CCXT method with backoff, mapping errors to our taxonomy.

        ``idempotent=False`` narrows retries to failures the venue reported as
        outright rejections. Anything ambiguous -- a timeout, a dropped socket --
        propagates, because re-sending an order that may already be live is how
        you end up with double size.
        """
        cfg = self.config
        attempts = cfg.max_retries + 1
        last: Exception | None = None

        for attempt in range(attempts):
            try:
                return fn(*args, **kwargs)
            except ccxt.AuthenticationError as exc:
                raise AuthError(f"{op}: credentials rejected by venue: {exc}") from exc
            except ccxt.PermissionDenied as exc:
                raise AuthError(f"{op}: permission denied: {exc}") from exc
            except ccxt.InsufficientFunds as exc:
                raise InsufficientFundsError(f"{op}: {exc}") from exc
            except ccxt.InvalidOrder as exc:
                raise OrderRejectedError(f"{op}: {exc}") from exc
            except _REJECTED_BEFORE_EXECUTION as exc:
                last = exc
                if attempt == attempts - 1:
                    break
                self._sleep_backoff(attempt)
            except _TRANSPORT as exc:
                last = exc
                if not idempotent:
                    raise TransientError(
                        f"{op}: transport failure on a non-idempotent call "
                        f"({type(exc).__name__}: {exc}). NOT retried -- reconcile "
                        "open orders against the venue before acting."
                    ) from exc
                if attempt == attempts - 1:
                    break
                self._sleep_backoff(attempt)
            except ccxt.ExchangeError as exc:
                raise OrderRejectedError(f"{op}: exchange error: {exc}") from exc

        assert last is not None
        if isinstance(last, (ccxt.RateLimitExceeded, ccxt.DDoSProtection)):
            raise RateLimitError(f"{op}: rate limited after {attempts} attempts: {last}")
        if isinstance(last, (ccxt.ExchangeNotAvailable, ccxt.OnMaintenance)):
            raise ExchangeUnavailableError(
                f"{op}: venue unavailable after {attempts} attempts: {last}"
            )
        raise TransientError(f"{op}: failed after {attempts} attempts: {last}")

    def _sleep_backoff(self, attempt: int) -> None:
        """Exponential backoff with full jitter, so retries do not synchronise."""
        cfg = self.config
        ceiling = min(cfg.retry_base_delay_s * (2 ** attempt), cfg.retry_max_delay_s)
        time.sleep(random.uniform(0.0, ceiling))

    # -- markets ----------------------------------------------------------

    def load_markets(self, reload: bool = False) -> dict[str, Any]:
        markets = self._call(
            self.client.load_markets, reload, op="load_markets", idempotent=True
        )
        if not isinstance(markets, dict) or not markets:
            raise MalformedResponseError("load_markets returned no markets")
        self._markets_loaded = True
        return markets

    def market_limits(self, symbol: str) -> MarketLimits:
        """Venue trading rules for *symbol*, normalised for the risk layer."""
        if not self._markets_loaded:
            self.load_markets()
        market = self.client.markets.get(symbol)
        if market is None:
            raise MalformedResponseError(
                f"{symbol} is not listed on {self.config.exchange_id} "
                f"({self.mode.value} endpoint)"
            )
        limits = market.get("limits") or {}
        precision = market.get("precision") or {}
        mode = getattr(self.client, "precisionMode", ccxt.DECIMAL_PLACES)
        amount_min = (limits.get("amount") or {}).get("min")
        return MarketLimits(
            symbol=symbol,
            base=market.get("base") or symbol.split("/")[0],
            quote=market.get("quote") or symbol.split("/")[-1],
            amount_min=amount_min,
            amount_max=(limits.get("amount") or {}).get("max"),
            price_min=(limits.get("price") or {}).get("min"),
            cost_min=(limits.get("cost") or {}).get("min"),
            amount_step=_step_from_precision(precision.get("amount"), mode) or amount_min,
            price_step=_step_from_precision(precision.get("price"), mode),
            taker_fee=float(market.get("taker") or 0.001),
            maker_fee=float(market.get("maker") or 0.001),
        )

    def amount_to_precision(self, symbol: str, amount: float) -> float:
        try:
            return float(self.client.amount_to_precision(symbol, amount))
        except Exception:  # venue helper unavailable for this symbol
            return amount

    def price_to_precision(self, symbol: str, price: float) -> float:
        try:
            return float(self.client.price_to_precision(symbol, price))
        except Exception:
            return price

    # -- market data ------------------------------------------------------

    def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int = 300,
                    since: int | None = None) -> OHLCVSeries:
        """Fetch candles and validate every row before returning them."""
        raw = self._call(
            self.client.fetch_ohlcv, symbol, timeframe, since, limit,
            op=f"fetch_ohlcv {symbol} {timeframe}", idempotent=True,
        )
        return self.parse_ohlcv(symbol, timeframe, raw)

    @staticmethod
    def parse_ohlcv(symbol: str, timeframe: str, raw: Any) -> OHLCVSeries:
        """Validate a raw CCXT OHLCV payload into an :class:`OHLCVSeries`.

        Separated from the fetch so the same validation runs over cached or
        recorded data in tests and backtests.
        """
        if not isinstance(raw, (list, tuple)) or not raw:
            raise MalformedResponseError(
                f"empty or non-list OHLCV for {symbol} {timeframe}: {type(raw).__name__}"
            )
        candles: list[Candle] = []
        for i, row in enumerate(raw):
            if not isinstance(row, (list, tuple)) or len(row) < 6:
                raise MalformedResponseError(
                    f"{symbol} {timeframe} row {i} is not a 6-field OHLCV: {row!r}"
                )
            ts, o, h, l, c, v = row[:6]
            if any(x is None for x in (ts, o, h, l, c, v)):
                raise MalformedResponseError(
                    f"{symbol} {timeframe} row {i} contains nulls: {row!r}"
                )
            try:
                candle = Candle(ts=_to_utc(ts), open=float(o), high=float(h),
                                low=float(l), close=float(c), volume=float(v))
            except (ValueError, TypeError, OverflowError) as exc:
                raise MalformedResponseError(
                    f"{symbol} {timeframe} row {i} failed validation: {row!r} ({exc})"
                ) from exc
            candles.append(candle)

        # Venues occasionally repeat the newest candle across pages.
        deduped = [candles[0]]
        for candle in candles[1:]:
            if candle.ts > deduped[-1].ts:
                deduped.append(candle)
            elif candle.ts == deduped[-1].ts:
                deduped[-1] = candle
            else:
                raise MalformedResponseError(
                    f"{symbol} {timeframe} candles are out of order at {candle.ts}"
                )
        return OHLCVSeries(symbol=symbol, timeframe=timeframe, candles=tuple(deduped))

    def fetch_ohlcv_history(
        self, symbol: str, timeframe: str, *, since_ms: int, until_ms: int | None = None,
        page_limit: int = 1000, max_pages: int = 200,
    ) -> OHLCVSeries:
        """Page backwards-compatibly through history from *since_ms*.

        Venues cap a single OHLCV call (1000 candles on Binance), so a multi-year
        backtest needs pagination. Stops on an empty page, on no forward
        progress, or at *max_pages* -- never spins.
        """
        step_ms = self.client.parse_timeframe(timeframe) * 1000
        cursor = since_ms
        rows: list[list[Any]] = []
        for _ in range(max_pages):
            page = self._call(
                self.client.fetch_ohlcv, symbol, timeframe, cursor, page_limit,
                op=f"fetch_ohlcv_history {symbol} {timeframe}", idempotent=True,
            )
            if not page:
                break
            rows.extend(page)
            advanced = page[-1][0] + step_ms
            if advanced <= cursor:  # venue is not moving forward; stop rather than loop
                break
            cursor = advanced
            if until_ms is not None and cursor >= until_ms:
                break
            if len(page) < page_limit:
                break
        if until_ms is not None:
            rows = [r for r in rows if r[0] < until_ms]
        return self.parse_ohlcv(symbol, timeframe, rows)

    def fetch_ticker(self, symbol: str) -> dict[str, Any]:
        ticker = self._call(
            self.client.fetch_ticker, symbol, op=f"fetch_ticker {symbol}", idempotent=True
        )
        if not isinstance(ticker, dict):
            raise MalformedResponseError(f"ticker for {symbol} is not a dict")
        last = ticker.get("last") or ticker.get("close")
        if last is None or float(last) <= 0:
            raise MalformedResponseError(
                f"ticker for {symbol} has no usable last price: {ticker.get('last')!r}"
            )
        return ticker

    def fetch_last_price(self, symbol: str) -> float:
        return float(self.fetch_ticker(symbol)["last"])

    # -- account ----------------------------------------------------------

    def fetch_account_state(self, quote: str | None = None,
                            marks: dict[str, float] | None = None) -> AccountState:
        """Free quote balance plus mark-to-market value of non-quote holdings.

        Spot-only: "positions" are just balances. Anything without a mark price
        is excluded from equity rather than valued at a guess.
        """
        quote = quote or self.config.quote_currency
        balance = self._call(self.client.fetch_balance, op="fetch_balance", idempotent=True)
        if not isinstance(balance, dict):
            raise MalformedResponseError("fetch_balance did not return a dict")

        free_map = balance.get("free") or {}
        total_map = balance.get("total") or {}
        try:
            free_quote = float(free_map.get(quote, 0.0) or 0.0)
        except (TypeError, ValueError) as exc:
            raise MalformedResponseError(
                f"free {quote} balance is not numeric: {free_map.get(quote)!r}"
            ) from exc

        equity = float(total_map.get(quote, 0.0) or 0.0)
        for asset, amount in (total_map or {}).items():
            if asset == quote or not amount:
                continue
            mark = (marks or {}).get(f"{asset}/{quote}")
            if mark:
                equity += float(amount) * float(mark)
        return AccountState(quote_currency=quote, equity=max(equity, 0.0),
                            free_balance=max(free_quote, 0.0))

    # -- orders -----------------------------------------------------------

    def create_order(self, intent: OrderIntent,
                     params: dict[str, Any] | None = None) -> OrderResult:
        """Place an order. Never retried on an ambiguous transport failure."""
        if self.read_only:
            raise ConfigError("this connector is read-only (backtest mode)")
        if intent.mode is TradingMode.LIVE and self.sandbox:
            raise ConfigError("live order intent on a sandbox connector")
        if intent.mode is not TradingMode.LIVE and not self.sandbox:
            raise ConfigError(
                f"{intent.mode.value} order intent on a live connector"
            )

        amount = self.amount_to_precision(intent.symbol, intent.quantity)
        price = (
            self.price_to_precision(intent.symbol, intent.limit_price)
            if intent.limit_price is not None else None
        )
        request = {"clientOrderId": intent.client_order_id, **(params or {})}
        try:
            raw = self._call(
                self.client.create_order, intent.symbol, intent.order_type.value,
                intent.side.value, amount, price, request,
                op=f"create_order {intent.symbol}", idempotent=False,
            )
        except (OrderRejectedError, InsufficientFundsError) as exc:
            return OrderResult(intent_id=intent.id, accepted=False, status="rejected",
                               error=str(exc))
        return self.parse_order(intent, raw)

    @staticmethod
    def parse_order(intent: OrderIntent, raw: Any) -> OrderResult:
        """Normalise a CCXT order payload, refusing to invent missing numbers."""
        if not isinstance(raw, dict):
            raise MalformedResponseError(
                f"create_order for {intent.symbol} returned {type(raw).__name__}, "
                "expected a dict"
            )
        status_raw = (raw.get("status") or "").lower()
        filled = float(raw.get("filled") or 0.0)
        avg = raw.get("average") or raw.get("price")
        avg = float(avg) if avg else None

        if status_raw == "closed" and filled > 0:
            status = "filled"
        elif status_raw in ("canceled", "cancelled"):
            status = "cancelled"
        elif status_raw == "rejected":
            status = "rejected"
        elif filled > 0:
            status = "partial"
        else:
            status = "open"

        if status in ("filled", "partial") and (avg is None or avg <= 0):
            raise MalformedResponseError(
                f"{intent.symbol} reports filled={filled} with no usable average "
                f"price: {raw.get('average')!r}"
            )

        fee_info = raw.get("fee") or {}
        slippage = None
        if avg and intent.limit_price:
            slippage = (
                10_000.0 * intent.side.sign * (avg - intent.limit_price)
                / intent.limit_price
            )
        return OrderResult(
            intent_id=intent.id,
            accepted=status not in ("rejected",),
            status=status,
            exchange_order_id=str(raw["id"]) if raw.get("id") is not None else None,
            filled_quantity=filled,
            average_price=avg,
            fee=float(fee_info.get("cost") or 0.0),
            fee_currency=fee_info.get("currency"),
            slippage_bps=slippage,
            raw=raw,
        )

    def fetch_order(self, order_id: str, symbol: str) -> dict[str, Any]:
        return self._call(self.client.fetch_order, order_id, symbol,
                          op=f"fetch_order {order_id}", idempotent=True)

    def cancel_order(self, order_id: str, symbol: str) -> dict[str, Any]:
        # Cancelling twice is harmless; retrying it is safe.
        return self._call(self.client.cancel_order, order_id, symbol,
                          op=f"cancel_order {order_id}", idempotent=True)

    def close(self) -> None:
        closer = getattr(self.client, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:  # pragma: no cover - best-effort teardown
                pass
