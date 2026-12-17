"""Provider adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ravenpay.core.models import CollectRequest, Transaction, WebhookEvent


class BaseProvider(ABC):
    """Every provider adapter implements this interface."""

    name: str

    @abstractmethod
    def collect(self, request: CollectRequest) -> Transaction:
        """Initiate a payment collection from a customer."""

    @abstractmethod
    def get_status(self, reference: str) -> Transaction:
        """Fetch the current state of a transaction by reference."""

    @abstractmethod
    def parse_webhook(self, headers: dict[str, str], body: bytes) -> WebhookEvent:
        """Verify (when supported) and parse an incoming webhook."""
