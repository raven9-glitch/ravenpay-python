import httpx
import pytest
import respx

from ravenpay.core.exceptions import ProviderError
from ravenpay.core.models import TransactionStatus, WebhookEvent
from ravenpay.providers.mtn.adapter import MTNAdapter, WebhookDeduplicator
from ravenpay.providers.mtn.credentials import MTNCredentials

BASE = "https://sandbox.momodeveloper.mtn.com"
HTTP_SERVER_ERROR = 500
EXPECTED_RETRY_CALLS = 2


def _creds() -> MTNCredentials:
    return MTNCredentials(
        subscription_key="sub-key",
        api_user="11111111-1111-4111-8111-111111111111",
        api_key="api-key",
        environment="sandbox",
    )


@respx.mock
def test_get_status_retries_on_500():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    route = respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        side_effect=[
            httpx.Response(HTTP_SERVER_ERROR),
            httpx.Response(200, json={"status": "SUCCESSFUL", "externalId": "ext-1"}),
        ]
    )
    adapter = MTNAdapter(_creds(), max_retries=3)
    tx = adapter.get_status(ref)
    assert tx.status == TransactionStatus.SUCCESSFUL
    assert route.call_count == EXPECTED_RETRY_CALLS


@respx.mock
def test_get_status_network_error_raises():
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(200, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        side_effect=httpx.ConnectError("no network")
    )
    adapter = MTNAdapter(_creds(), max_retries=1)
    with pytest.raises(ProviderError):
        adapter.get_status(ref)


def test_webhook_deduplicator():
    dedup = WebhookDeduplicator()
    event = WebhookEvent(
        provider="mtn",
        reference="ref-1",
        status=TransactionStatus.SUCCESSFUL,
        verified=False,
    )
    assert dedup.is_duplicate(event) is False
    assert dedup.is_duplicate(event) is True
