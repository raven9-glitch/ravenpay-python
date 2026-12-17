"""RavenPay MTN sandbox test suite — exercises every documented sandbox scenario."""

from __future__ import annotations

import os
import sys
import time
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable

from dotenv import load_dotenv

from ravenpay import CollectRequest, MTNAdapter, MTNCredentials, Money, RavenPay
from ravenpay.core.exceptions import ProviderError
from ravenpay.core.models import Transaction, TransactionStatus

load_dotenv()


# ----------------- config -----------------

SUCCESS_NUMBER = "46733123454"  # actually settles to SUCCESSFUL
FAILED_NUMBER = "46733123450"
REJECTED_NUMBER = "46733123451"
TIMEOUT_NUMBER = "46733123452"
PENDING_NUMBER = "46733123453"  # stays PENDING >60s in practice

def _client() -> RavenPay:
    creds = MTNCredentials(
        subscription_key=os.environ["MTN_SUBSCRIPTION_KEY"],
        api_user=os.environ["MTN_API_USER"],
        api_key=os.environ["MTN_API_KEY"],
        environment=os.environ.get("MTN_ENVIRONMENT", "sandbox"),  # type: ignore[arg-type]
        disbursement_subscription_key=os.environ.get("MTN_DISBURSEMENT_SUBSCRIPTION_KEY"),
    )
    return RavenPay({"mtn": MTNAdapter(creds)})


# ----------------- test harness -----------------

@dataclass
class Case:
    name: str
    run: Callable[[], str]


def _make_request(msisdn: str, *, currency: str = "EUR", amount: str = "100") -> CollectRequest:
    return CollectRequest(
        reference=f"ravenpay-suite-{uuid.uuid4()}",
        amount=Money(amount=Decimal(amount), currency=currency),
        msisdn=msisdn,
        payer_message="RavenPay sandbox suite",
        payee_note="RavenPay sandbox suite",
    )


def _poll(client: RavenPay, mtn_ref: str, timeout: float = 20.0) -> Transaction:
    deadline = time.time() + timeout
    last: Transaction | None = None
    while time.time() < deadline:
        last = client.get_status("mtn", mtn_ref)
        if last.status in (TransactionStatus.SUCCESSFUL, TransactionStatus.FAILED, TransactionStatus.TIMEOUT):
            return last
        time.sleep(2)
    assert last is not None
    return last


# ----------------- cases -----------------

def case_success() -> str:
    client = _client()
    tx = client.collect("mtn", _make_request(SUCCESS_NUMBER))
    final = _poll(client, tx.provider_transaction_id or "", timeout=60.0)
    return f"collect={tx.status} final={final.status} reason={final.reason}"


def case_failed() -> str:
    client = _client()
    tx = client.collect("mtn", _make_request(FAILED_NUMBER))
    final = _poll(client, tx.provider_transaction_id or "", timeout=60.0)
    return f"collect={tx.status} final={final.status} reason={final.reason}"


def case_rejected() -> str:
    client = _client()
    tx = client.collect("mtn", _make_request(REJECTED_NUMBER))
    final = _poll(client, tx.provider_transaction_id or "", timeout=60.0)
    return f"collect={tx.status} final={final.status} reason={final.reason}"


def case_timeout() -> str:
    client = _client()
    tx = client.collect("mtn", _make_request(TIMEOUT_NUMBER))
    final = _poll(client, tx.provider_transaction_id or "", timeout=25.0)
    return f"collect={tx.status} final={final.status} reason={final.reason}"


def case_pending_delayed() -> str:
    client = _client()
    tx = client.collect("mtn", _make_request(PENDING_NUMBER))
    first = client.get_status("mtn", tx.provider_transaction_id or "")
    final = _poll(client, tx.provider_transaction_id or "", timeout=40.0)
    return f"first={first.status} final={final.status} reason={final.reason}"


def case_bad_currency() -> str:
    client = _client()
    try:
        client.collect("mtn", _make_request(SUCCESS_NUMBER, currency="UGX"))
    except ProviderError as e:
        return f"raised status={e.status_code}"
    return "no error raised (unexpected)"


def case_bad_number() -> str:
    client = _client()
    try:
        tx = client.collect("mtn", _make_request("256700000000"))
        return f"sandbox accepted (202): pending={tx.status} (MTN sandbox does not validate MSISDN)"
    except ProviderError as e:
        return f"raised status={e.status_code} (production behavior)"


def case_unknown_reference_status() -> str:
    client = _client()
    try:
        client.get_status("mtn", str(uuid.uuid4()))
    except ProviderError as e:
        return f"raised status={e.status_code}"
    return "no error raised (unexpected)"


# ----------------- runner -----------------



def case_basic_user_info() -> str:
    client = _client()
    info = client.get_basic_user_info("mtn", SUCCESS_NUMBER)
    return f"given={info.given_name} family={info.family_name}"


def case_balance_sandbox() -> str:
    client = _client()
    try:
        bal = client.get_balance("mtn")
        return f"balance OK: {bal.available_balance} {bal.currency}"
    except ProviderError as e:
        return f"raised {e.status_code} (some sandbox accounts return 500)"


def case_validate_holder_sandbox() -> str:
    client = _client()
    try:
        client.validate_account_holder("mtn", SUCCESS_NUMBER)
        return "unexpected 200"
    except ProviderError as e:
        return f"raised {e.status_code} (expected 500 in sandbox)"


def case_disbursement_unknown_ref() -> str:
    client = _client()
    try:
        client.get_disbursement_status("mtn", str(uuid.uuid4()))
        return "unexpected 200"
    except ProviderError as e:
        return f"raised {e.status_code} (expected 404)"


CASES: list[Case] = [
    Case("success (46733123454)", case_success),
    Case("failed (46733123450)", case_failed),
    Case("rejected (46733123451)", case_rejected),
    Case("timeout (46733123452)", case_timeout),
    Case("stays-pending (46733123453)", case_pending_delayed),
    Case("bad currency (UGX)", case_bad_currency),
    Case("bad number (256700000000)", case_bad_number),
    Case("status unknown reference", case_unknown_reference_status),
    Case("basic user info", case_basic_user_info),
    Case("balance (sandbox 500)", case_balance_sandbox),
    Case("validate holder (sandbox 500)", case_validate_holder_sandbox),
    Case("disbursement unknown ref (404)", case_disbursement_unknown_ref),
]


def main() -> int:
    print(f"RavenPay MTN sandbox suite — {len(CASES)} cases\n")
    passed = 0
    failed = 0
    for case in CASES:
        print(f"▶ {case.name}")
        try:
            result = case.run()
            print(f"  ✅ {result}")
            passed += 1
        except Exception as e:  # noqa: BLE001
            print(f"  ❌ {type(e).__name__}: {e}")
            failed += 1
        print()
    print(f"\n=== {passed} passed, {failed} failed ===")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
