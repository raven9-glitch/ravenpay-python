"""Airtel Money adapter — placeholder for Phase 2."""

from __future__ import annotations

from dataclasses import dataclass

from ravenpay.core.exceptions import ProviderNotImplementedError
from ravenpay.core.models import CollectRequest, Transaction, WebhookEvent
from ravenpay.providers.base import BaseProvider


@dataclass(frozen=True)
class AirtelCredentials:
    client_id: str
    client_secret: str
    environment: str = "uat"


class AirtelAdapter(BaseProvider):
    name = "airtel"

    def __init__(self, credentials: AirtelCredentials) -> None:
        self._creds = credentials

    def collect(self, request: CollectRequest) -> Transaction:
        raise ProviderNotImplementedError(
            "Airtel adapter is not implemented yet.", provider="airtel"
        )

    def get_status(self, reference: str) -> Transaction:
        raise ProviderNotImplementedError(
            "Airtel adapter is not implemented yet.", provider="airtel"
        )

    def parse_webhook(self, headers: dict[str, str], body: bytes) -> WebhookEvent:
        raise ProviderNotImplementedError(
            "Airtel adapter is not implemented yet.", provider="airtel"
        )
