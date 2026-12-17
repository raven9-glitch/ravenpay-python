from decimal import Decimal

import pytest
from pydantic import ValidationError as PydanticValidationError

from ravenpay.core.models import CollectRequest, Money, Transaction, TransactionStatus


def test_money_uppercases_currency():
    m = Money(amount=Decimal("1000"), currency="ugx")
    assert m.currency == "UGX"


def test_money_rejects_negative():
    with pytest.raises(PydanticValidationError):
        Money(amount=Decimal("-1"), currency="UGX")


def test_collect_request_requires_reference():
    with pytest.raises(PydanticValidationError):
        CollectRequest(
            amount=Money(amount=Decimal("100"), currency="UGX"),
            msisdn="256700000000",
        )


def test_transaction_defaults():
    t = Transaction(reference="abc", provider="mtn", status=TransactionStatus.PENDING)
    assert t.raw == {}
