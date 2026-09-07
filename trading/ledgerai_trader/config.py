"""Configuration loading.

Two sources, deliberately separated:

* **YAML** holds everything safe to commit -- symbols, timeframes, risk limits,
  strategy thresholds.
* **Environment** holds every secret. API keys are read from the environment
  only. They are never accepted from YAML, never logged, and never serialised
  into the journal.

The default trading mode is ``paper``. Reaching ``live`` requires three
independent things to line up (see :func:`AppConfig.assert_live_armed`), so no
single typo or stale config file can put real capital at risk.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from .errors import ConfigError
from .models import TradingMode
from .risk import RiskLimits

#: Set this in the environment, to exactly this value, to permit live orders.
LIVE_ARM_ENV = "LEDGERAI_ALLOW_LIVE_TRADING"
LIVE_ARM_VALUE = "yes-i-accept-the-risk"

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "config.yaml"


class Section(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ExchangeConfig(Section):
    """Venue connection settings. Credentials come from the environment."""

    exchange_id: str = "binance"
    #: CCXT market type: "spot" is the only one this foundation sizes for.
    market_type: str = "spot"
    quote_currency: str = "USDT"
    timeout_ms: int = Field(default=20_000, ge=1_000, le=120_000)
    max_retries: int = Field(default=4, ge=0, le=10)
    retry_base_delay_s: float = Field(default=1.0, gt=0, le=30)
    retry_max_delay_s: float = Field(default=30.0, gt=0, le=300)
    #: CCXT throttles client-side when true. Turning this off is asking for a ban.
    enable_rate_limit: bool = True
    #: Reject market data older than this before acting on it.
    max_data_staleness_s: float = Field(default=120.0, gt=0)

    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    api_secret: SecretStr | None = Field(default=None, exclude=True, repr=False)

    @property
    def has_credentials(self) -> bool:
        return self.api_key is not None and self.api_secret is not None


class StrategyConfig(Section):
    name: str = "multi_factor_trend"
    symbols: tuple[str, ...] = ("BTC/USDT",)
    #: Timeframe signals are generated on.
    entry_timeframe: str = "1h"
    #: Higher timeframe that must agree before any entry is allowed.
    confirm_timeframe: str = "4h"
    lookback_candles: int = Field(default=400, ge=60, le=1500)

    ema_fast: int = Field(default=21, ge=2)
    ema_slow: int = Field(default=55, ge=3)
    rsi_period: int = Field(default=14, ge=2)
    rsi_max_entry: float = Field(default=72.0, gt=0, le=100)
    rsi_min_entry: float = Field(default=45.0, ge=0, lt=100)
    atr_period: int = Field(default=14, ge=2)
    #: Stop distance = atr_stop_multiple * ATR. Take profit = R multiple of that.
    atr_stop_multiple: float = Field(default=2.0, gt=0, le=10)
    target_reward_risk: float = Field(default=2.0, ge=1.0, le=10)
    #: Volatility sanity band, ATR as a percentage of price.
    min_atr_pct: float = Field(default=0.3, ge=0)
    max_atr_pct: float = Field(default=12.0, gt=0)
    volume_ma_period: int = Field(default=20, ge=2)
    volume_multiple: float = Field(default=1.1, gt=0)
    breakout_lookback: int = Field(default=20, ge=2)
    #: Spot accounts cannot go short. Leave off unless the venue and account
    #: genuinely support it -- the risk layer sizes shorts, it does not margin them.
    allow_shorts: bool = False
    #: Weighted factor score a signal must reach. Mandatory factors also apply.
    min_score: float = Field(default=0.70, gt=0, le=1.0)

    @model_validator(mode="after")
    def _coherent(self) -> "StrategyConfig":
        if self.ema_fast >= self.ema_slow:
            raise ValueError("ema_fast must be shorter than ema_slow")
        if self.rsi_min_entry >= self.rsi_max_entry:
            raise ValueError("rsi_min_entry must be below rsi_max_entry")
        if self.min_atr_pct >= self.max_atr_pct:
            raise ValueError("min_atr_pct must be below max_atr_pct")
        warmup = max(self.ema_slow, self.rsi_period, self.atr_period,
                     self.volume_ma_period, self.breakout_lookback) + 5
        if self.lookback_candles < warmup:
            raise ValueError(
                f"lookback_candles={self.lookback_candles} is below the "
                f"{warmup} candles the indicators need to warm up"
            )
        return self


class JournalConfig(Section):
    directory: Path = Path("trading/journal")
    #: Mirror closed trades into a CSV ledger alongside the JSONL event log.
    write_trade_csv: bool = True
    echo_to_stdout: bool = True


class ExecutionConfig(Section):
    order_type: str = "market"
    #: Abort a fill that came back worse than this versus the decision price.
    max_slippage_bps: float = Field(default=30.0, gt=0, le=500)
    #: Assumed slippage used when sizing and when backtesting.
    assumed_slippage_bps: float = Field(default=5.0, ge=0, le=500)
    poll_fill_timeout_s: float = Field(default=20.0, gt=0)


class AppConfig(Section):
    mode: TradingMode = TradingMode.PAPER
    exchange: ExchangeConfig = ExchangeConfig()
    strategy: StrategyConfig = StrategyConfig()
    risk: RiskLimits = RiskLimits()
    execution: ExecutionConfig = ExecutionConfig()
    journal: JournalConfig = JournalConfig()
    state_path: Path = Path("trading/state/risk_state.json")

    @property
    def use_sandbox(self) -> bool:
        """Anything that is not armed live runs against the venue testnet."""
        return self.mode is not TradingMode.LIVE

    def assert_live_armed(self) -> None:
        """Raise unless all three live-trading interlocks are satisfied.

        1. ``mode: live`` in the config file,
        2. ``LEDGERAI_ALLOW_LIVE_TRADING`` set to the exact opt-in phrase,
        3. real API credentials present in the environment.

        Called by the executor before the first live order, not merely at
        startup, so a mode flipped at runtime cannot slip through.
        """
        if self.mode is not TradingMode.LIVE:
            raise ConfigError(
                f"live trading requested while mode={self.mode.value!r}"
            )
        if os.environ.get(LIVE_ARM_ENV) != LIVE_ARM_VALUE:
            raise ConfigError(
                f"live trading is disarmed: set {LIVE_ARM_ENV}={LIVE_ARM_VALUE!r} "
                "in the environment to enable it"
            )
        if not self.exchange.has_credentials:
            raise ConfigError(
                "live trading requires BINANCE_API_KEY and BINANCE_API_SECRET "
                "in the environment"
            )


def _env_credentials(exchange_id: str) -> dict[str, Any]:
    """Read venue credentials from the environment.

    Looks for ``<EXCHANGE>_API_KEY`` / ``<EXCHANGE>_API_SECRET`` first, then the
    testnet-specific pair, so a sandbox key can sit beside a live key without
    either being reachable by accident.
    """
    prefix = exchange_id.upper()
    key = os.environ.get(f"{prefix}_API_KEY") or os.environ.get(f"{prefix}_TESTNET_API_KEY")
    secret = os.environ.get(f"{prefix}_API_SECRET") or os.environ.get(
        f"{prefix}_TESTNET_API_SECRET"
    )
    out: dict[str, Any] = {}
    if key:
        out["api_key"] = SecretStr(key)
    if secret:
        out["api_secret"] = SecretStr(secret)
    return out


def load_config(path: str | Path | None = None, *, load_dotenv: bool = True) -> AppConfig:
    """Build an :class:`AppConfig` from YAML plus environment secrets.

    A missing config file is not an error -- the built-in defaults are already a
    safe paper-trading setup. A malformed one is.
    """
    if load_dotenv:
        try:
            from dotenv import load_dotenv as _load

            _load(Path("trading/.env"))
            _load()
        except ImportError:  # python-dotenv is optional at runtime
            pass

    raw: dict[str, Any] = {}
    cfg_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if cfg_path.exists():
        try:
            loaded = yaml.safe_load(cfg_path.read_text()) or {}
        except yaml.YAMLError as exc:
            raise ConfigError(f"{cfg_path} is not valid YAML: {exc}") from exc
        if not isinstance(loaded, dict):
            raise ConfigError(f"{cfg_path} must contain a YAML mapping at the top level")
        raw = loaded
    elif path is not None:
        raise ConfigError(f"config file not found: {cfg_path}")

    for forbidden in ("api_key", "api_secret"):
        if forbidden in raw.get("exchange", {}):
            raise ConfigError(
                f"{cfg_path}: refusing to read {forbidden!r} from a config file -- "
                "credentials belong in the environment only"
            )

    # An explicit LEDGERAI_TRADING_MODE always wins, so operators can force
    # paper mode without editing a file.
    if env_mode := os.environ.get("LEDGERAI_TRADING_MODE"):
        raw["mode"] = env_mode.strip().lower()

    exchange_raw = dict(raw.get("exchange", {}))
    exchange_raw.update(_env_credentials(exchange_raw.get("exchange_id", "binance")))
    raw["exchange"] = exchange_raw

    try:
        return AppConfig(**raw)
    except Exception as exc:  # pydantic ValidationError and friends
        raise ConfigError(f"invalid configuration in {cfg_path}: {exc}") from exc
