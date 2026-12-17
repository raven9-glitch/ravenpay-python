from decimal import Decimal

import pytest

from ravenpay.core.client import RavenPay
from ravenpay.core.exceptions import ProviderNotSupportedError
from ravenpay.core.models import (
    CollectRequest,
    Money,
    Transaction,
    TransactionStatus,
    WebhookEvent,
)
from ravenpay.providers.base import BaseProvider


class _FakeProvider(BaseProvider):
    name = "fake"

    def collect(self, request):
        return Transaction(
            reference=request.reference,
            provider="fake",
            status=TransactionStatus.PENDING,
        )

    def get_status(self, reference):
        return Transaction(
            reference=reference,
            provider="fake",
            status=TransactionStatus.SUCCESSFUL,
        )

    def parse_webhook(self, headers, body):
        return WebhookEvent(provider="fake", status=TransactionStatus.SUCCESSFUL, verified=False)


def test_client_requires_at_least_one_provider():
    with pytest.raises(ValueError):
        RavenPay({})


def test_client_dispatches_to_provider():
    client = RavenPay({"fake": _FakeProvider()})
    tx = client.collect(
        "fake",
        CollectRequest(
            reference="ref-1",
            amount=Money(amount=Decimal("1000"), currency="UGX"),
            msisdn="256700000000",
        ),
    )
    assert tx.status == TransactionStatus.PENDING


def test_client_unknown_provider():
    client = RavenPay({"fake": _FakeProvider()})
    with pytest.raises(ProviderNotSupportedError):
        client.get_status("nope", "ref-1")
