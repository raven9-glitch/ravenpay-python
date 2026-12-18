"""Thread-safety, retries, rate-limit, and timeout behavior tests."""

from __future__ import annotations

import concurrent.futures
import time
import uuid
from decimal import Decimal

import httpx
import pytest
import respx

from ravenpay import RavenPay
from ravenpay.core.exceptions import ProviderError
from ravenpay.core.models import CollectRequest, Money, TransactionStatus
from ravenpay.providers.mtn.adapter import MTNAdapter
from ravenpay.providers.mtn.credentials import MTNCredentials

BASE = "https://sandbox.momodeveloper.mtn.com"
HTTP_OK = 200
HTTP_ACCEPTED = 202
HTTP_TOO_MANY = 429
HTTP_SERVER_ERR = 500
WAIT_TIMEOUT_MAX = 6
THREAD_COUNT = 50


def _creds() -> MTNCredentials:
    return MTNCredentials(
        subscription_key="sub-key",
        api_user="11111111-1111-4111-8111-111111111111",
        api_key="api-key",
        environment="sandbox",
    )


def _req(ref: str) -> CollectRequest:
    return CollectRequest(
        reference=ref,
        amount=Money(amount=Decimal("100"), currency="EUR"),
        msisdn="46733123454",
    )


@respx.mock
def test_50_concurrent_collects_distinct_references():
    """Fire 50 collects from 50 threads — no UUID collision, no crash."""
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(HTTP_OK, json={"access_token": "tok"})
    )
    respx.post(f"{BASE}/collection/v1_0/requesttopay").mock(
        return_value=httpx.Response(HTTP_ACCEPTED)
    )

    def fire(i: int) -> str:
        adapter = MTNAdapter(_creds())
        ref = f"student-{i}-{uuid.uuid4()}"
        tx = adapter.collect(_req(ref))
        return tx.provider_transaction_id or ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(fire, range(THREAD_COUNT)))

    assert len(results) == THREAD_COUNT
    assert len(set(results)) == THREAD_COUNT  # all distinct UUIDs
    assert all(r for r in results)


@respx.mock
def test_retry_then_success_on_5xx():
    """500 twice then 200 — backoff recovers."""
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(HTTP_OK, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        side_effect=[
            httpx.Response(HTTP_SERVER_ERR),
            httpx.Response(HTTP_SERVER_ERR),
            httpx.Response(HTTP_OK, json={"status": "SUCCESSFUL", "externalId": "e1"}),
        ]
    )
    adapter = MTNAdapter(_creds(), max_retries=3)
    tx = adapter.get_status(ref)
    assert tx.status == TransactionStatus.SUCCESSFUL


@respx.mock
def test_rate_limit_429_raises_provider_error():
    """429 must surface as ProviderError, not crash the app."""
    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(HTTP_OK, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        return_value=httpx.Response(HTTP_TOO_MANY)
    )
    adapter = MTNAdapter(_creds())
    with pytest.raises(ProviderError) as ei:
        adapter.get_status(ref)
    assert ei.value.status_code == HTTP_TOO_MANY


@respx.mock
def test_wait_for_status_times_out_gracefully():
    """PENDING forever must exit at timeout — not hang."""

    respx.post(f"{BASE}/collection/token/").mock(
        return_value=httpx.Response(HTTP_OK, json={"access_token": "tok"})
    )
    ref = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    respx.get(f"{BASE}/collection/v1_0/requesttopay/{ref}").mock(
        return_value=httpx.Response(HTTP_OK, json={"status": "PENDING", "externalId": "e1"})
    )

    client = RavenPay({"mtn": MTNAdapter(_creds())})
    start = time.time()
    tx = client.wait_for_status("mtn", ref, timeout=3, interval=1)
    elapsed = time.time() - start
    assert tx.status == TransactionStatus.PENDING
    assert elapsed < WAIT_TIMEOUT_MAX
