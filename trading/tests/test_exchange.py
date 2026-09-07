"""Connector: sandbox defaults, retry discipline, and payload validation."""

from __future__ import annotations

import ccxt
import pytest

from ledgerai_trader.config import ExchangeConfig
from ledgerai_trader.errors import (
    AuthError,
    ConfigError,
    ExchangeUnavailableError,
    InsufficientFundsError,
    MalformedResponseError,
    OrderRejectedError,
    RateLimitError,
    TransientError,
)
from ledgerai_trader.exchange import ExchangeConnector, _step_from_precision
from ledgerai_trader.models import OrderIntent, OrderType, Side, TradingMode

FAST = ExchangeConfig(retry_base_delay_s=0.001, retry_max_delay_s=0.002, max_retries=2)


class FakeClient:
    """Minimal CCXT stand-in. Records calls, raises a scripted error sequence."""

    precisionMode = ccxt.TICK_SIZE

    def __init__(self, errors=(), result=None):
        self.errors = list(errors)
        self.result = result
        self.calls = 0
        self.markets = {}

    def __call__(self, *args, **kwargs):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return self.result

    def close(self):
        pass


def connector(client=None, mode=TradingMode.PAPER) -> ExchangeConnector:
    return ExchangeConnector(FAST, mode=mode, client=client or FakeClient())


# -- safety defaults --------------------------------------------------------


def test_paper_mode_uses_the_sandbox():
    conn = ExchangeConnector(ExchangeConfig(), mode=TradingMode.PAPER)
    assert conn.sandbox is True
    assert "testnet" in str(conn.client.urls["api"]).lower()


def test_backtest_mode_is_read_only_and_unauthenticated():
    """Backtests read real public candles but must be unable to place orders."""
    conn = ExchangeConnector(ExchangeConfig(), mode=TradingMode.BACKTEST)
    assert conn.read_only is True
    assert conn.client.apiKey in (None, "")
    intent = OrderIntent(mode=TradingMode.BACKTEST, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=1.0)
    with pytest.raises(ConfigError):
        conn.create_order(intent)


def test_paper_intent_is_refused_by_a_live_connector():
    conn = ExchangeConnector(FAST, mode=TradingMode.LIVE, client=FakeClient())
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=1.0)
    with pytest.raises(ConfigError):
        conn.create_order(intent)


def test_describe_never_leaks_credentials():
    conn = ExchangeConnector(
        ExchangeConfig(api_key="secret-key", api_secret="secret-secret"),
        mode=TradingMode.PAPER,
    )
    assert "secret-key" not in str(conn.describe)
    assert conn.describe["authenticated"] is True


# -- retry discipline -------------------------------------------------------


def test_transient_read_errors_are_retried_then_succeed():
    client = FakeClient(errors=[ccxt.NetworkError("blip")], result="ok")
    conn = connector(client)
    assert conn._call(client, op="read", idempotent=True) == "ok"
    assert client.calls == 2


def test_retries_are_bounded_and_then_raise():
    client = FakeClient(errors=[ccxt.NetworkError("down")] * 10)
    conn = connector(client)
    with pytest.raises(TransientError):
        conn._call(client, op="read", idempotent=True)
    assert client.calls == FAST.max_retries + 1


def test_a_timeout_on_a_non_idempotent_call_is_never_retried():
    """The critical rule: an ambiguous order failure must not be re-sent."""
    client = FakeClient(errors=[ccxt.RequestTimeout("gateway timeout")])
    conn = connector(client)
    with pytest.raises(TransientError, match="NOT retried"):
        conn._call(client, op="create_order", idempotent=False)
    assert client.calls == 1


def test_a_rate_limit_on_an_order_is_retried_because_nothing_executed():
    client = FakeClient(errors=[ccxt.RateLimitExceeded("slow down")], result="ok")
    conn = connector(client)
    assert conn._call(client, op="create_order", idempotent=False) == "ok"
    assert client.calls == 2


def test_persistent_rate_limiting_raises_rate_limit_error():
    client = FakeClient(errors=[ccxt.DDoSProtection("banned")] * 10)
    conn = connector(client)
    with pytest.raises(RateLimitError):
        conn._call(client, op="read")


def test_maintenance_raises_exchange_unavailable():
    client = FakeClient(errors=[ccxt.OnMaintenance("upgrade")] * 10)
    with pytest.raises(ExchangeUnavailableError):
        connector(client)._call(client, op="read")


@pytest.mark.parametrize(
    "raised,expected",
    [
        (ccxt.AuthenticationError("bad key"), AuthError),
        (ccxt.PermissionDenied("no"), AuthError),
        (ccxt.InsufficientFunds("broke"), InsufficientFundsError),
        (ccxt.InvalidOrder("bad size"), OrderRejectedError),
    ],
)
def test_fatal_errors_are_never_retried(raised, expected):
    client = FakeClient(errors=[raised, raised, raised])
    with pytest.raises(expected):
        connector(client)._call(client, op="x")
    assert client.calls == 1


# -- payload validation -----------------------------------------------------


def test_valid_ohlcv_parses():
    rows = [[1_700_000_000_000 + i * 3_600_000, 10, 11, 9, 10.5, 100] for i in range(3)]
    series = ExchangeConnector.parse_ohlcv("BTC/USDT", "1h", rows)
    assert len(series) == 3
    assert series.last.close == 10.5


@pytest.mark.parametrize(
    "rows,reason",
    [
        ([], "empty"),
        ("not a list", "wrong type"),
        ([[1, 2, 3]], "short row"),
        ([[1_700_000_000_000, None, 11, 9, 10.5, 100]], "null field"),
        ([[1_700_000_000_000, 10, 5, 9, 10.5, 100]], "high below low"),
        ([[1_700_000_000_000, 10, 11, 9, 99, 100]], "close outside the range"),
        ([[1_700_000_000_000, 10, 11, 9, 10.5, -5]], "negative volume"),
    ],
)
def test_malformed_ohlcv_is_rejected(rows, reason):
    """Never trade on a payload we do not fully understand."""
    with pytest.raises(MalformedResponseError):
        ExchangeConnector.parse_ohlcv("BTC/USDT", "1h", rows)


def test_out_of_order_candles_are_rejected():
    rows = [
        [1_700_003_600_000, 10, 11, 9, 10.5, 100],
        [1_700_000_000_000, 10, 11, 9, 10.5, 100],
    ]
    with pytest.raises(MalformedResponseError):
        ExchangeConnector.parse_ohlcv("BTC/USDT", "1h", rows)


def test_a_repeated_last_candle_is_deduped_not_rejected():
    """Venues re-send the newest bar across pages; that is normal, not corrupt."""
    row = [1_700_000_000_000, 10, 11, 9, 10.5, 100]
    series = ExchangeConnector.parse_ohlcv("BTC/USDT", "1h", [row, row])
    assert len(series) == 1


def test_fill_without_a_price_is_malformed():
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=1.0)
    with pytest.raises(MalformedResponseError):
        ExchangeConnector.parse_order(
            intent, {"id": "1", "status": "closed", "filled": 1.0, "average": None}
        )


def test_order_response_that_is_not_a_dict_is_malformed():
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=1.0)
    with pytest.raises(MalformedResponseError):
        ExchangeConnector.parse_order(intent, ["unexpected"])


def test_filled_order_is_normalised():
    intent = OrderIntent(mode=TradingMode.PAPER, symbol="BTC/USDT", side=Side.BUY,
                         order_type=OrderType.MARKET, quantity=0.5)
    result = ExchangeConnector.parse_order(intent, {
        "id": "42", "status": "closed", "filled": 0.5, "average": 50_100.0,
        "fee": {"cost": 25.05, "currency": "USDT"},
    })
    assert result.accepted and result.status == "filled"
    assert result.exchange_order_id == "42"
    assert result.fee == 25.05


def test_ticker_without_a_last_price_is_malformed():
    conn = connector(FakeClient(result={"symbol": "BTC/USDT", "last": None}))
    conn.client.fetch_ticker = conn.client
    with pytest.raises(MalformedResponseError):
        conn.fetch_ticker("BTC/USDT")


# -- precision normalisation ------------------------------------------------


def test_tick_size_precision_is_used_directly():
    assert _step_from_precision(0.001, ccxt.TICK_SIZE) == 0.001


def test_decimal_places_precision_becomes_a_step():
    assert _step_from_precision(3, ccxt.DECIMAL_PLACES) == pytest.approx(0.001)


def test_unknown_precision_falls_back_to_none():
    assert _step_from_precision(None, ccxt.TICK_SIZE) is None
    assert _step_from_precision(4, ccxt.SIGNIFICANT_DIGITS) is None
