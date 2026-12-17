"""MTN MoMo adapter — Collections only in v0.1."""

from __future__ import annotations

import base64
import json
import uuid
from typing import Any

import httpx

from ravenpay.core.exceptions import (
    AuthenticationError,
    ProviderError,
)
from ravenpay.core.models import (
    CollectRequest,
    Money,
    Transaction,
    TransactionStatus,
    WebhookEvent,
)
from ravenpay.providers.base import BaseProvider
from ravenpay.providers.mtn.credentials import MTNCredentials

_HTTP_OK = 200
_HTTP_ACCEPTED = 202


class MTNAdapter(BaseProvider):
    name = "mtn"

    def __init__(self, credentials: MTNCredentials) -> None:
        self._creds = credentials
        self._http = httpx.Client(base_url=credentials.base_url, timeout=30.0)
        self._token: str | None = None

    def _basic_auth_header(self) -> str:
        raw = f"{self._creds.api_user}:{self._creds.api_key}".encode()
        return "Basic " + base64.b64encode(raw).decode()

    def get_access_token(self) -> str:
        resp = self._http.post(
            "/collection/token/",
            headers={
                "Authorization": self._basic_auth_header(),
                "Ocp-Apim-Subscription-Key": self._creds.subscription_key,
                "Content-Type": "application/json",
            },
            json={},
        )
        if resp.status_code != _HTTP_OK:
            raise AuthenticationError(
                f"MTN token request failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        token: str = resp.json()["access_token"]
        self._token = token
        return token

    def _headers(self, mtn_reference: str) -> dict[str, str]:
        token = self._token or self.get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "X-Reference-Id": mtn_reference,
            "X-Target-Environment": self._creds.environment,
            "Ocp-Apim-Subscription-Key": self._creds.subscription_key,
            "Content-Type": "application/json",
        }

    def collect(self, request: CollectRequest) -> Transaction:
        mtn_reference = str(uuid.uuid4())
        external_id = request.reference or mtn_reference
        body = {
            "amount": str(int(request.amount.amount)),
            "currency": request.amount.currency,
            "externalId": external_id,
            "payer": {"partyIdType": "MSISDN", "partyId": request.msisdn},
            "payerMessage": request.payer_message or "RavenPay collection",
            "payeeNote": request.payee_note or "RavenPay collection",
        }
        resp = self._http.post(
            "/collection/v1_0/requesttopay",
            headers=self._headers(mtn_reference),
            json=body,
        )
        if resp.status_code not in (_HTTP_OK, _HTTP_ACCEPTED):
            raise ProviderError(
                f"MTN collect failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        return Transaction(
            reference=request.reference,
            provider="mtn",
            status=TransactionStatus.PENDING,
            amount=request.amount,
            msisdn=request.msisdn,
            provider_transaction_id=mtn_reference,
        )

    def get_status(self, mtn_reference: str) -> Transaction:
        resp = self._http.get(
            f"/collection/v1_0/requesttopay/{mtn_reference}",
            headers=self._headers(mtn_reference),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN status failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        data = resp.json()
        status = _map_status(data.get("status", "UNKNOWN"))
        amount = data.get("amount")
        currency = data.get("currency")
        return Transaction(
            reference=data.get("externalId", mtn_reference),
            provider="mtn",
            status=status,
            amount=Money(amount=amount, currency=currency) if amount and currency else None,
            provider_transaction_id=mtn_reference,
            provider_financial_id=data.get("financialTransactionId"),
            reason=data.get("reason"),
            raw=data,
        )

    def parse_webhook(self, headers: dict[str, str], body: bytes) -> WebhookEvent:
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception as exc:
            raise ProviderError(
                f"Invalid webhook body: {exc}",
                provider="mtn",
            ) from exc

        if not isinstance(data, dict):
            raise ProviderError("Webhook body must be a JSON object.", provider="mtn")

        reference_id = data.get("referenceId")
        raw_status = str(data.get("status", ""))
        status = _map_status(raw_status)

        # Sandbox has no cryptographic signature on callbacks.
        # Callers should confirm with get_status(reference_id) before trusting.
        verified = False

        return WebhookEvent(
            provider="mtn",
            reference=reference_id,
            status=status,
            verified=verified,
            raw=data,
        )


def _map_status(raw: str) -> TransactionStatus:
    mapping = {
        "PENDING": TransactionStatus.PENDING,
        "SUCCESSFUL": TransactionStatus.SUCCESSFUL,
        "FAILED": TransactionStatus.FAILED,
        "TIMEOUT": TransactionStatus.TIMEOUT,
        "EXPIRED": TransactionStatus.TIMEOUT,
        "REJECTED": TransactionStatus.FAILED,
        "CANCELLED": TransactionStatus.CANCELLED,
        "REVERSED": TransactionStatus.REVERSED,
    }
    return mapping.get(raw.upper(), TransactionStatus.UNKNOWN)


def _safe_json(resp: httpx.Response) -> dict[str, Any]:
    try:
        data = resp.json()
        return data if isinstance(data, dict) else {"value": data}
    except Exception:
        return {"text": resp.text[:500]}
