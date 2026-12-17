"""The main RavenPay client."""

from __future__ import annotations

import time

from ravenpay.core.exceptions import ProviderNotSupportedError
from ravenpay.core.models import (
    AccountBalance,
    AccountHolderInfo,
    BasicUserInfo,
    CollectRequest,
    DisbursementRequest,
    RefundRequest,
    Transaction,
    TransactionStatus,
    WebhookEvent,
)
from ravenpay.providers.base import BaseProvider


class RavenPay:
    """Entry point for all RavenPay operations."""

    def __init__(self, providers: dict[str, BaseProvider]) -> None:
        if not providers:
            raise ValueError("At least one provider must be configured.")
        self._providers: dict[str, BaseProvider] = dict(providers)

    @property
    def providers(self) -> tuple[str, ...]:
        return tuple(self._providers.keys())

    def _get(self, name: str) -> BaseProvider:
        try:
            return self._providers[name]
        except KeyError as exc:
            raise ProviderNotSupportedError(
                f"Provider {name!r} is not configured. Available: {self.providers}"
            ) from exc

    # ---- collections ----
    def collect(self, provider: str, request: CollectRequest) -> Transaction:
        return self._get(provider).collect(request)

    def get_status(self, provider: str, reference: str) -> Transaction:
        return self._get(provider).get_status(reference)

    def parse_webhook(
        self, provider: str, headers: dict[str, str], body: bytes
    ) -> WebhookEvent:
        return self._get(provider).parse_webhook(headers, body)

    # ---- disbursements / refunds ----
    def disburse(self, provider: str, request: DisbursementRequest) -> Transaction:
        return self._get(provider).disburse(request)

    def refund(self, provider: str, request: RefundRequest) -> Transaction:
        return self._get(provider).refund(request)

    def get_disbursement_status(self, provider: str, reference: str) -> Transaction:
        return self._get(provider).get_disbursement_status(reference)

    def get_refund_status(self, provider: str, reference: str) -> Transaction:
        return self._get(provider).get_refund_status(reference)

    # ---- account ----
    def get_balance(self, provider: str) -> AccountBalance:
        return self._get(provider).get_balance()

    def validate_account_holder(self, provider: str, msisdn: str) -> AccountHolderInfo:
        return self._get(provider).validate_account_holder(msisdn)

    def get_basic_user_info(self, provider: str, msisdn: str) -> BasicUserInfo:
        return self._get(provider).get_basic_user_info(msisdn)

    # ---- polling ----
    def wait_for_status(
        self,
        provider: str,
        reference: str,
        *,
        timeout: float = 30.0,
        interval: float = 2.0,
    ) -> Transaction:
        """Poll provider until the transaction reaches a terminal state or times out."""
        terminal = {
            TransactionStatus.SUCCESSFUL,
            TransactionStatus.FAILED,
            TransactionStatus.TIMEOUT,
            TransactionStatus.CANCELLED,
            TransactionStatus.REVERSED,
        }
        deadline = time.time() + timeout
        last = self.get_status(provider, reference)
        while time.time() < deadline and last.status not in terminal:
            time.sleep(interval)
            last = self.get_status(provider, reference)
        return last
