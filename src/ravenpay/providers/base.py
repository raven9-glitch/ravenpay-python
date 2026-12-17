"""Provider adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ravenpay.core.models import (
    AccountBalance,
    AccountHolderInfo,
    BasicUserInfo,
    CollectRequest,
    DisbursementRequest,
    RefundRequest,
    Transaction,
    WebhookEvent,
)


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

    def disburse(self, request: DisbursementRequest) -> Transaction:
        """Send money to a recipient."""
        raise NotImplementedError(f"{self.name}: disburse not supported")

    def refund(self, request: RefundRequest) -> Transaction:
        """Refund a previous collection."""
        raise NotImplementedError(f"{self.name}: refund not supported")

    def get_balance(self) -> AccountBalance:
        raise NotImplementedError(f"{self.name}: get_balance not supported")

    def validate_account_holder(self, msisdn: str) -> AccountHolderInfo:
        raise NotImplementedError(f"{self.name}: validate_account_holder not supported")

    def get_basic_user_info(self, msisdn: str) -> BasicUserInfo:
        raise NotImplementedError(f"{self.name}: get_basic_user_info not supported")

    def get_disbursement_status(self, reference: str) -> Transaction:
        raise NotImplementedError(f"{self.name}: get_disbursement_status not supported")

    def get_refund_status(self, reference: str) -> Transaction:
        raise NotImplementedError(f"{self.name}: get_refund_status not supported")

