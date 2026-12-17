"""Exception hierarchy for RavenPay."""

from __future__ import annotations

from typing import Any


class RavenPayError(Exception):
    """Base exception for all RavenPay errors."""


class ConfigurationError(RavenPayError):
    """Raised when the client or a provider is misconfigured."""


class ValidationError(RavenPayError):
    """Raised when user input fails validation."""


class ProviderNotSupportedError(RavenPayError):
    """Raised when an operation is requested for an unknown provider."""


class ProviderError(RavenPayError):
    """Raised when a provider returns an error response."""

    def __init__(
        self,
        message: str,
        *,
        provider: str | None = None,
        status_code: int | None = None,
        code: str | None = None,
        raw: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code
        self.code = code
        self.raw = raw or {}


class AuthenticationError(ProviderError):
    """Raised when provider authentication fails."""


class TransactionNotFoundError(ProviderError):
    """Raised when a transaction reference is not found."""


class WebhookVerificationError(RavenPayError):
    """Raised when a webhook signature is missing or invalid."""


class ProviderNotImplementedError(ProviderError):
    """Raised when an adapter method is a placeholder."""
