"""Exception taxonomy for the trading system.

The split matters operationally: :class:`TransientError` subclasses are safe to
retry with backoff, :class:`FatalError` subclasses are not and must surface to
the operator. Never retry an order submission unless it is provably idempotent.
"""

from __future__ import annotations


class TradingError(Exception):
    """Base class for every error raised by this package."""


class ConfigError(TradingError):
    """Configuration or credentials are missing, malformed, or unsafe."""


class TransientError(TradingError):
    """Retryable: network blip, rate limit, venue temporarily unavailable."""


class RateLimitError(TransientError):
    """The venue rejected us for sending too many requests."""


class ExchangeUnavailableError(TransientError):
    """Venue is in maintenance or returned a 5xx."""


class FatalError(TradingError):
    """Not retryable. Retrying would compound the problem."""


class AuthError(FatalError):
    """Credentials rejected. Never retried -- repeated attempts get keys banned."""


class MalformedResponseError(FatalError):
    """The venue returned a response that failed schema/sanity validation.

    Treated as fatal on purpose: acting on a half-understood payload is how
    accounts get liquidated. Halt and let a human look at it.
    """


class InsufficientFundsError(FatalError):
    """Not enough free balance to place the order."""


class OrderRejectedError(FatalError):
    """Venue rejected the order (bad price, below min notional, bad precision)."""


class RiskViolationError(FatalError):
    """An order was attempted that the risk layer did not approve."""


class CircuitBreakerError(FatalError):
    """Trading is halted by a circuit breaker. No new risk may be taken."""
