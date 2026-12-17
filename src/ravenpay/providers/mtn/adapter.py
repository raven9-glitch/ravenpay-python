"""MTN MoMo adapter — Collections only in v0.1."""

from __future__ import annotations

import base64
import json
import time
import uuid
from decimal import Decimal
from typing import Any

import httpx

from ravenpay.core.exceptions import (
    AuthenticationError,
    ProviderError,
)
from ravenpay.core.models import (
    AccountBalance,
    AccountHolderInfo,
    BasicUserInfo,
    CollectRequest,
    DisbursementRequest,
    Money,
    RefundRequest,
    Transaction,
    TransactionStatus,
    WebhookEvent,
)
from ravenpay.providers.base import BaseProvider
from ravenpay.providers.mtn.credentials import MTNCredentials

_HTTP_OK = 200
_HTTP_ACCEPTED = 202
_HTTP_SERVER_ERROR = 500


class MTNAdapter(BaseProvider):
    name = "mtn"

    def __init__(self, credentials: MTNCredentials, max_retries: int = 3) -> None:
        self._creds = credentials
        self._http = httpx.Client(base_url=credentials.base_url, timeout=30.0)
        self._token: str | None = None
        self._max_retries = max_retries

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

    def get_disbursement_token(self) -> str:
        resp = self._http.post(
            "/disbursement/token/",
            headers={
                "Authorization": self._basic_auth_header(),
                "Ocp-Apim-Subscription-Key": self._disbursement_key(),
                "Content-Type": "application/json",
            },
            json={},
        )
        if resp.status_code != _HTTP_OK:
            raise AuthenticationError(
                f"MTN disbursement token failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        token: str = resp.json()["access_token"]
        self._disbursement_token = token
        return token

    def _disbursement_headers(self, ref: str) -> dict[str, str]:
        token = getattr(self, "_disbursement_token", None) or self.get_disbursement_token()
        return {
            "Authorization": f"Bearer {token}",
            "X-Reference-Id": ref,
            "X-Target-Environment": self._creds.environment,
            "Ocp-Apim-Subscription-Key": self._disbursement_key(),
            "Content-Type": "application/json",
        }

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
        resp: httpx.Response | None = None
        for attempt in range(self._max_retries):
            try:
                resp = self._http.get(
                    f"/collection/v1_0/requesttopay/{mtn_reference}",
                    headers=self._headers(mtn_reference),
                )
                if resp.status_code == _HTTP_OK:
                    break
                if resp.status_code >= _HTTP_SERVER_ERROR and attempt < self._max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise ProviderError(
                    f"MTN status failed: {resp.status_code}",
                    provider="mtn",
                    status_code=resp.status_code,
                    raw=_safe_json(resp),
                )
            except httpx.RequestError as exc:
                if attempt < self._max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise ProviderError(
                    f"MTN status network error: {exc}",
                    provider="mtn",
                ) from exc
        if resp is None:
            raise ProviderError("MTN status failed: no response", provider="mtn")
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

    def disburse(self, request: DisbursementRequest) -> Transaction:
        mtn_ref = str(uuid.uuid4())
        external_id = request.reference or mtn_ref
        body = {
            "amount": str(int(request.amount.amount)),
            "currency": request.amount.currency,
            "externalId": external_id,
            "payee": {"partyIdType": "MSISDN", "partyId": request.msisdn},
            "payerMessage": request.payer_note or "RavenPay disbursement",
            "payeeNote": request.payee_message or "RavenPay disbursement",
        }
        resp = self._http.post(
            "/disbursement/v1_0/transfer",
            headers=self._disbursement_headers(mtn_ref),
            json=body,
        )
        if resp.status_code not in (_HTTP_OK, _HTTP_ACCEPTED):
            raise ProviderError(
                f"MTN disburse failed: {resp.status_code}",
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
            provider_transaction_id=mtn_ref,
        )

    def refund(self, request: RefundRequest) -> Transaction:
        mtn_ref = str(uuid.uuid4())
        body = {
            "amount": str(int(request.amount.amount)),
            "currency": request.amount.currency,
            "externalId": request.reference,
            "payerMessage": request.payer_message or "RavenPay refund",
            "payeeNote": request.payee_note or "RavenPay refund",
            "referenceIdToRefund": request.reference_id_to_refund,
        }
        resp = self._http.post(
            "/disbursement/v1_0/refund",
            headers=self._disbursement_headers(mtn_ref),
            json=body,
        )
        if resp.status_code not in (_HTTP_OK, _HTTP_ACCEPTED):
            raise ProviderError(
                f"MTN refund failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        return Transaction(
            reference=request.reference,
            provider="mtn",
            status=TransactionStatus.PENDING,
            amount=request.amount,
            provider_transaction_id=mtn_ref,
        )

    def get_balance(self) -> AccountBalance:
        resp = self._http.get(
            "/disbursement/v1_0/account/balance",
            headers=self._disbursement_headers(str(uuid.uuid4())),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN balance failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        data = resp.json()
        return AccountBalance(
            available_balance=Decimal(str(data.get("availableBalance", "0"))),
            currency=str(data.get("currency", "")),
        )

    def validate_account_holder(self, msisdn: str) -> AccountHolderInfo:
        resp = self._http.get(
            f"/disbursement/v1_0/accountholder/msisdn/{msisdn}/active",
            headers=self._disbursement_headers(str(uuid.uuid4())),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN validate account holder failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        data = resp.json()
        return AccountHolderInfo(msisdn=msisdn, active=bool(data.get("result", False)))

    def get_basic_user_info(self, msisdn: str) -> BasicUserInfo:
        resp = self._http.get(
            f"/disbursement/v1_0/accountholder/msisdn/{msisdn}/basicuserinfo",
            headers=self._disbursement_headers(str(uuid.uuid4())),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN basic user info failed: {resp.status_code}",
                provider="mtn",
                status_code=resp.status_code,
                raw=_safe_json(resp),
            )
        data = resp.json()
        return BasicUserInfo(
            given_name=data.get("given_name"),
            family_name=data.get("family_name"),
            birthdate=data.get("birthdate"),
            locale=data.get("locale"),
            gender=data.get("gender"),
            status=data.get("status"),
        )

    def get_disbursement_status(self, mtn_reference: str) -> Transaction:
        resp = self._http.get(
            f"/disbursement/v1_0/transfer/{mtn_reference}",
            headers=self._disbursement_headers(mtn_reference),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN disbursement status failed: {resp.status_code}",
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
            reason=_reason(data),
            raw=data,
        )

    def get_refund_status(self, mtn_reference: str) -> Transaction:
        resp = self._http.get(
            f"/disbursement/v1_0/refund/{mtn_reference}",
            headers=self._disbursement_headers(mtn_reference),
        )
        if resp.status_code != _HTTP_OK:
            raise ProviderError(
                f"MTN refund status failed: {resp.status_code}",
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
            reason=_reason(data),
            raw=data,
        )

    def _disbursement_key(self) -> str:
        return self._creds.disbursement_subscription_key or self._creds.subscription_key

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
        verified = False

        return WebhookEvent(
            provider="mtn",
            reference=reference_id,
            status=status,
            verified=verified,
            raw=data,
        )


class WebhookDeduplicator:
    """In-memory duplicate webhook protection."""

    def __init__(self) -> None:
        self._seen: set[tuple[str | None, TransactionStatus]] = set()

    def is_duplicate(self, event: WebhookEvent) -> bool:
        key = (event.reference, event.status)
        if key in self._seen:
            return True
        self._seen.add(key)
        return False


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


def _reason(data: dict[str, Any]) -> str | None:
    reason = data.get("reason")
    if isinstance(reason, dict):
        code = reason.get("code")
        msg = reason.get("message")
        if code and msg:
            return f"{code}: {msg}"
        return code or msg
    if isinstance(reason, str):
        return reason
    return None
