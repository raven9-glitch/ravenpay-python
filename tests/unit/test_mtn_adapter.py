from decimal import Decimal

import httpx
import pytest
import respx

from ravenpay.core.exceptions import AuthenticationError, ProviderError
from ravenpay.core.models import CollectRequest, Money, TransactionStatus
from ravenpay.providers.mtn.adapter import MTNAdapter
from ravenpay.providers.mtn.credentials import MTNCredentials

BASE = "https://sandbox.momodeveloper.mtn.com"
HTTP_BAD_REQUEST = 400


def _creds() -> MTNCredentials:
    return MTNCredentials(
        subscription_key="sub-key",
        api_user="11111111-1111-4111-8111-111111111111",
        api_key="api-key",
        environment="sandbox",
    )


@respx.mock
def test_token_flow():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
    )
    adapter = MTNAdapter(_creds())
    assert adapter.get_access_token() == "tok"


@respx.mock
def test_token_failure_raises_authentication_error():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(401, json={"error": "bad key"})
    )
    adapter = MTNAdapter(_creds())
    with pytest.raises(AuthenticationError):
        adapter.get_access_token()


@respx.mock
def test_collect_accepts_202_and_returns_pending():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok"})
    )
    respx.post(f"{BASE}/collection/v1_0/requesttopay").mock(
        return_value=httpx.Response(202)
    )
    adapter = MTNAdapter(_creds())
    req = CollectRequest(
        reference="app-ref-1",
        amount=Money(amount=Decimal("100"), currency="EUR"),
        msisdn="46733123454",
    )
    tx = adapter.collect(req)
    assert tx.status == TransactionStatus.PENDING
    assert tx.provider_transaction_id is not None
    assert tx.provider_transaction_id != "app-ref-1"


@respx.mock
def test_collect_raises_on_400():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok"})
    )
    respx.post(f"{BASE}/collection/v1_0/requesttopay").mock(
        return_value=httpx.Response(400, text="")
    )
    adapter = MTNAdapter(_creds())
    req = CollectRequest(
        reference="app-ref-1",
        amount=Money(amount=Decimal("100"), currency="UGX"),
        msisdn="46733123454",
    )
    with pytest.raises(ProviderError) as ei:
        adapter.collect(req)
    assert ei.value.status_code == HTTP_BAD_REQUEST


@respx.mock
def test_status_maps_successful():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        return_value=httpx.Response(200, json={
            "externalId": "app-ref-1",
            "status": "SUCCESSFUL",
            "amount": "100",
            "currency": "EUR",
            "financialTransactionId": "999",
        })
    )
    adapter = MTNAdapter(_creds())
    tx = adapter.get_status(ref)
    assert tx.status == TransactionStatus.SUCCESSFUL
    assert tx.provider_financial_id == "999"
