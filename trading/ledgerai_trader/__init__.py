"""LedgerAI Trader -- a risk-first crypto trading foundation built on CCXT.

Paper trading is the default. Live trading requires three independent
interlocks (see :meth:`ledgerai_trader.config.AppConfig.assert_live_armed`).
"""

from .backtest import Backtester, BacktestReport
from .config import AppConfig, ExchangeConfig, StrategyConfig, load_config
from .errors import (
    AuthError,
    CircuitBreakerError,
    ConfigError,
    FatalError,
    MalformedResponseError,
    RiskViolationError,
    TradingError,
    TransientError,
)
from .exchange import ExchangeConnector
from .execution import Executor, PaperBroker
from .journal import TradeJournal
from .market_data import MarketDataFeed
from .models import (
    AccountState,
    Candle,
    JournalEvent,
    MarketSnapshot,
    OHLCVSeries,
    OrderIntent,
    OrderResult,
    Position,
    RiskDecision,
    Side,
    Signal,
    SignalDecision,
    Trade,
    TradingMode,
)
from .risk import RiskLimits, RiskManager, RiskState
from .session import TradingSession
from .strategy import MultiFactorTrendStrategy

__version__ = "0.1.0"

__all__ = [
    "AccountState", "AppConfig", "AuthError", "BacktestReport", "Backtester",
    "Candle", "CircuitBreakerError", "ConfigError", "ExchangeConfig",
    "ExchangeConnector", "Executor", "FatalError", "JournalEvent",
    "MalformedResponseError", "MarketDataFeed", "MarketSnapshot",
    "MultiFactorTrendStrategy", "OHLCVSeries", "OrderIntent", "OrderResult",
    "PaperBroker", "Position", "RiskDecision", "RiskLimits", "RiskManager",
    "RiskState", "RiskViolationError", "Side", "Signal", "SignalDecision",
    "StrategyConfig", "Trade", "TradeJournal", "TradingError", "TradingMode",
    "TradingSession", "TransientError", "load_config", "__version__",
]
