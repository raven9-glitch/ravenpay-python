import json

import pytest

from ravenpay.core.exceptions import ProviderError
from ravenpay.core.models import TransactionStatus
from ravenpay.providers.mtn.adapter import MTNAdapter
from ravenpay.providers.mtn.credentials import MTNCredentials


def _adapter() -> MTNAdapter:
    creds = MTNCredentials(
        subscription_key="s",
        api_user="u",
        api_key="k",
    )
    return MTNAdapter(creds)


def test_webhook_parse_successful():
    adapter = _adapter()
    body = json.dumps({"referenceId": "123", "status": "SUCCESSFUL"}).encode()
    event = adapter.parse_webhook({}, body)
    assert event.provider == "mtn"
    assert event.reference == "123"
    assert event.status == TransactionStatus.SUCCESSFUL
    assert event.verified is False


def test_webhook_parse_failed():
    adapter = _adapter()
    body = json.dumps({"referenceId": "abc", "status": "FAILED"}).encode()
    event = adapter.parse_webhook({}, body)
    assert event.status == TransactionStatus.FAILED


def test_webhook_parse_expired_maps_to_timeout():
    adapter = _adapter()
    body = json.dumps({"referenceId": "x", "status": "EXPIRED"}).encode()
    event = adapter.parse_webhook({}, body)
    assert event.status == TransactionStatus.TIMEOUT


def test_webhook_invalid_json_raises():
    adapter = _adapter()
    with pytest.raises(ProviderError):
        adapter.parse_webhook({}, b"not json")
