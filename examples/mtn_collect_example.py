"""Run this once your .env has real MTN sandbox values."""

from __future__ import annotations

import os
import uuid
from decimal import Decimal

from dotenv import load_dotenv

from ravenpay import CollectRequest, MTNAdapter, MTNCredentials, Money, RavenPay
from ravenpay.core.exceptions import ProviderError

load_dotenv()

creds = MTNCredentials(
    subscription_key=os.environ["MTN_SUBSCRIPTION_KEY"],
    api_user=os.environ["MTN_API_USER"],
    api_key=os.environ["MTN_API_KEY"],
    environment=os.environ.get("MTN_ENVIRONMENT", "sandbox"),
)
client = RavenPay({"mtn": MTNAdapter(creds)})

request = CollectRequest(
    reference=f"ravenpay-{uuid.uuid4()}",
    amount=Money(amount=Decimal("100"), currency="EUR"),
    msisdn="46733123453",
    payer_message="RavenPay sandbox test",
    payee_note="RavenPay sandbox test",
)

try:
    tx = client.collect("mtn", request)
    print("collect: status=", tx.status, "mtn_ref=", tx.provider_transaction_id)
except ProviderError as e:
    print("ProviderError status:", e.status_code)
    print("ProviderError raw:", e.raw)
    raise

status = client.get_status("mtn", tx.provider_transaction_id or "")
print("status: ", status.status, status.reason)
