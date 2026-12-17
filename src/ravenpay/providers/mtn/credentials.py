"""MTN MoMo credentials."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class MTNCredentials:
    subscription_key: str
    api_user: str
    api_key: str
    environment: Literal["sandbox", "production"] = "sandbox"
    target_currency: str = "EUR"
    disbursement_subscription_key: str | None = None

    @property
    def base_url(self) -> str:
        if self.environment == "production":
            return "https://proxy.momoapi.mtn.com"
        return "https://sandbox.momodeveloper.mtn.com"
