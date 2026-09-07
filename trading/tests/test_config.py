"""Configuration: secrets stay in the environment, live stays hard to reach."""

from __future__ import annotations

import pytest

from ledgerai_trader.config import (
    LIVE_ARM_ENV,
    LIVE_ARM_VALUE,
    AppConfig,
    ExchangeConfig,
    StrategyConfig,
    load_config,
)
from ledgerai_trader.errors import ConfigError
from ledgerai_trader.models import TradingMode


def write_config(tmp_path, body: str):
    path = tmp_path / "config.yaml"
    path.write_text(body)
    return path


def test_the_default_mode_is_paper():
    assert AppConfig().mode is TradingMode.PAPER
    assert AppConfig().use_sandbox is True


def test_no_config_file_still_yields_a_usable_paper_setup(monkeypatch):
    """A missing config is not an error -- the built-in defaults are already safe."""
    monkeypatch.delenv("LEDGERAI_TRADING_MODE", raising=False)
    config = load_config(None, load_dotenv=False)
    assert config.use_sandbox is True
    assert config.risk.max_risk_per_trade_pct <= 2.0


def test_credentials_in_the_config_file_are_refused(tmp_path, monkeypatch):
    """A key in a committed YAML file is a leak waiting to happen."""
    monkeypatch.delenv("LEDGERAI_TRADING_MODE", raising=False)
    path = write_config(tmp_path, "exchange:\n  api_key: AKIA-OOPS\n")
    with pytest.raises(ConfigError, match="credentials belong in the environment"):
        load_config(path, load_dotenv=False)


def test_a_missing_named_config_file_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml", load_dotenv=False)


def test_malformed_yaml_is_reported_clearly(tmp_path):
    path = write_config(tmp_path, "mode: paper\n  bad indent: [\n")
    with pytest.raises(ConfigError, match="not valid YAML"):
        load_config(path, load_dotenv=False)


def test_a_risk_limit_past_the_hard_ceiling_fails_to_load(tmp_path, monkeypatch):
    monkeypatch.delenv("LEDGERAI_TRADING_MODE", raising=False)
    path = write_config(tmp_path, "risk:\n  max_risk_per_trade_pct: 15.0\n")
    with pytest.raises(ConfigError, match="invalid configuration"):
        load_config(path, load_dotenv=False)


def test_credentials_are_read_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("BINANCE_API_KEY", "env-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "env-secret")
    monkeypatch.delenv("LEDGERAI_TRADING_MODE", raising=False)
    config = load_config(write_config(tmp_path, "mode: paper\n"), load_dotenv=False)
    assert config.exchange.has_credentials
    assert config.exchange.api_key.get_secret_value() == "env-key"


def test_testnet_credentials_are_picked_up_when_live_keys_are_absent(tmp_path, monkeypatch):
    monkeypatch.delenv("BINANCE_API_KEY", raising=False)
    monkeypatch.delenv("BINANCE_API_SECRET", raising=False)
    monkeypatch.delenv("LEDGERAI_TRADING_MODE", raising=False)
    monkeypatch.setenv("BINANCE_TESTNET_API_KEY", "tn-key")
    monkeypatch.setenv("BINANCE_TESTNET_API_SECRET", "tn-secret")
    config = load_config(write_config(tmp_path, "mode: paper\n"), load_dotenv=False)
    assert config.exchange.api_key.get_secret_value() == "tn-key"


def test_secrets_are_excluded_from_serialisation():
    """Config gets journalled; a SecretStr must never round-trip into the log."""
    cfg = ExchangeConfig(api_key="AKIA-LEAKY-KEY", api_secret="TOPSECRETVALUE")
    dumped = cfg.model_dump(mode="json")
    assert "api_key" not in dumped and "api_secret" not in dumped
    assert "AKIA-LEAKY-KEY" not in repr(cfg)
    assert "TOPSECRETVALUE" not in repr(cfg)


def test_the_environment_can_force_the_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("LEDGERAI_TRADING_MODE", "paper")
    config = load_config(write_config(tmp_path, "mode: live\n"), load_dotenv=False)
    assert config.mode is TradingMode.PAPER


# -- the live interlocks ----------------------------------------------------


def test_live_needs_the_arming_variable(monkeypatch):
    monkeypatch.delenv(LIVE_ARM_ENV, raising=False)
    config = AppConfig(mode=TradingMode.LIVE,
                       exchange=ExchangeConfig(api_key="k", api_secret="s"))
    with pytest.raises(ConfigError, match="disarmed"):
        config.assert_live_armed()


def test_live_needs_credentials(monkeypatch):
    monkeypatch.setenv(LIVE_ARM_ENV, LIVE_ARM_VALUE)
    with pytest.raises(ConfigError, match="requires BINANCE_API_KEY"):
        AppConfig(mode=TradingMode.LIVE).assert_live_armed()


def test_an_almost_right_arming_value_does_not_arm(monkeypatch):
    monkeypatch.setenv(LIVE_ARM_ENV, "yes")
    config = AppConfig(mode=TradingMode.LIVE,
                       exchange=ExchangeConfig(api_key="k", api_secret="s"))
    with pytest.raises(ConfigError, match="disarmed"):
        config.assert_live_armed()


def test_all_three_interlocks_together_arm_live(monkeypatch):
    monkeypatch.setenv(LIVE_ARM_ENV, LIVE_ARM_VALUE)
    config = AppConfig(mode=TradingMode.LIVE,
                       exchange=ExchangeConfig(api_key="k", api_secret="s"))
    config.assert_live_armed()  # must not raise
    assert config.use_sandbox is False


def test_paper_mode_never_counts_as_armed(monkeypatch):
    monkeypatch.setenv(LIVE_ARM_ENV, LIVE_ARM_VALUE)
    with pytest.raises(ConfigError, match="mode='paper'"):
        AppConfig(mode=TradingMode.PAPER).assert_live_armed()


# -- strategy coherence -----------------------------------------------------


def test_inverted_ema_periods_are_rejected():
    with pytest.raises(ValueError):
        StrategyConfig(ema_fast=55, ema_slow=21)


def test_lookback_shorter_than_the_indicator_warmup_is_rejected():
    with pytest.raises(ValueError, match="warm up"):
        StrategyConfig(lookback_candles=60, ema_slow=200)


def test_unknown_config_keys_are_rejected():
    """A silently ignored typo in a risk limit is a real hazard."""
    with pytest.raises(ValueError):
        StrategyConfig(ema_fst=21)
