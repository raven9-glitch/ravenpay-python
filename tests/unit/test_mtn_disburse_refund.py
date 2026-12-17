from decimal import Decimal

import httpx
import respx

from ravenpay.core.models import (
    DisbursementRequest,
    Money,
    RefundRequest,
    TransactionStatus,
)
from ravenpay.providers.mtn.adapter import MTNAdapter
from ravenpay.providers.mtn.credentials import MTNCredentials

BASE = "https://sandbox.momodeveloper.mtn.com"


def _creds() -> MTNCredentials:
    return MTNCredentials(
        subscription_key="sub-key",
        api_user="11111111-1111-4111-8111-111111111111",
        api_key="api-key",
        environment="sandbox",
    )


@respx.mock
def test_disburse():
    respx.post(f"{BASE}/disbursement/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "dtok"})
    )
    respx.post(f"{BASE}/disbursement/v1_0/transfer").mock(
        return_value=httpx.Response(202)
    )
    adapter = MTNAdapter(_creds())
    tx = adapter.disburse(DisbursementRequest(
        reference="disb-1",
        amount=Money(amount=Decimal("50"), currency="EUR"),
        msisdn="46733123454",
    ))
    assert tx.status == TransactionStatus.PENDING


@respx.mock
def test_refund():
    respx.post(f"{BASE}/disbursement/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "dtok"})
    )
    respx.post(f"{BASE}/disbursement/v1_0/refund").mock(
        return_value=httpx.Response(202)
    )
    adapter = MTNAdapter(_creds())
    tx = adapter.refund(RefundRequest(
        reference="ref-1",
        amount=Money(amount=Decimal("25"), currency="EUR"),
        reference_id_to_refund="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    ))
    assert tx.status == TransactionStatus.PENDING
