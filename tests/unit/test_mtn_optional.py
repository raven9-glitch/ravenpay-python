from decimal import Decimal

import httpx
import respx

from ravenpay.core.models import TransactionStatus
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


def _mock_token():
    respx.post(f"{BASE}/disbursement/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "dtok"})
    )


@respx.mock
def test_get_balance():
    _mock_token()
    respx.get(f"{BASE}/disbursement/v1_0/account/balance").mock(
        return_value=httpx.Response(200, json={"availableBalance": "5000", "currency": "EUR"})
    )
    adapter = MTNAdapter(_creds())
    bal = adapter.get_balance()
    assert bal.available_balance == Decimal("5000")
    assert bal.currency == "EUR"


@respx.mock
def test_validate_account_holder():
    _mock_token()
    respx.get(f"{BASE}/disbursement/v1_0/accountholder/msisdn/46733123454/active").mock(
        return_value=httpx.Response(200, json={"result": True})
    )
    adapter = MTNAdapter(_creds())
    info = adapter.validate_account_holder("46733123454")
    assert info.active is True


@respx.mock
def test_get_basic_user_info():
    _mock_token()
    respx.get(f"{BASE}/disbursement/v1_0/accountholder/msisdn/46733123454/basicuserinfo").mock(
        return_value=httpx.Response(200, json={"given_name": "John", "family_name": "Doe"})
    )
    adapter = MTNAdapter(_creds())
    info = adapter.get_basic_user_info("46733123454")
    assert info.given_name == "John"
    assert info.family_name == "Doe"


@respx.mock
def test_get_disbursement_status():
    _mock_token()
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/disbursement/v1_0/transfer/{ref}").mock(
        return_value=httpx.Response(200, json={
            "status": "SUCCESSFUL",
            "externalId": "ext-1",
            "amount": "100",
            "currency": "EUR",
            "financialTransactionId": "fin-1",
        })
    )
    adapter = MTNAdapter(_creds())
    tx = adapter.get_disbursement_status(ref)
    assert tx.status == TransactionStatus.SUCCESSFUL
    assert tx.provider_financial_id == "fin-1"


@respx.mock
def test_get_refund_status():
    _mock_token()
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/disbursement/v1_0/refund/{ref}").mock(
        return_value=httpx.Response(200, json={
            "status": "FAILED",
            "externalId": "ext-2",
            "reason": {"code": "NOT_ENOUGH_FUNDS", "message": "no funds"},
        })
    )
    adapter = MTNAdapter(_creds())
    tx = adapter.get_refund_status(ref)
    assert tx.status == TransactionStatus.FAILED
    assert tx.reason == "NOT_ENOUGH_FUNDS: no funds"
