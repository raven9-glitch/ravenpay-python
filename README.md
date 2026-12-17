# RavenPay Python SDK

[![PyPI](https://img.shields.io/pypi/v/ravenpay.svg)](https://pypi.org/project/ravenpay/)
[![CI](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

**One SDK. Multiple languages. African payments.**

Open-source Python SDK for African mobile money — starting with full MTN MoMo Uganda coverage (Collections, Disbursements, Refunds, Account APIs, Webhooks).

## Install

```bash
pip install ravenpay
```

## Provider Capabilities

| Provider | Country | Collections | Disbursements | Refunds | Account | Webhooks |
|---|---|---|---|---|---|---|
| MTN MoMo | Uganda | ✅ | ✅ | ✅ | ✅ | ✅ |
| Airtel Money | Uganda | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |

### MTN Uganda endpoints covered

- **Collections** — `collect()` → `POST /collection/v1_0/requesttopay`
- **Collection status** — `get_status()` → `GET /collection/v1_0/requesttopay/{ref}`
- **Disbursements** — `disburse()` → `POST /disbursement/v1_0/transfer`
- **Disbursement status** — `get_disbursement_status()` → `GET /disbursement/v1_0/transfer/{ref}`
- **Refunds** — `refund()` → `POST /disbursement/v1_0/refund`
- **Refund status** — `get_refund_status()` → `GET /disbursement/v1_0/refund/{ref}`
- **Account balance** — `get_balance()` → `GET /disbursement/v1_0/account/balance`
- **Validate account holder** — `validate_account_holder()` → `GET /disbursement/v1_0/accountholder/msisdn/{id}/active`
- **Basic user info** — `get_basic_user_info()` → `GET /disbursement/v1_0/accountholder/msisdn/{id}/basicuserinfo`
- **Webhooks** — `parse_webhook()` + `WebhookDeduplicator`

## Quickstart — MTN Uganda Sandbox

```python
import os
import uuid
from decimal import Decimal
from dotenv import load_dotenv
from ravenpay import RavenPay, MTNAdapter, MTNCredentials, CollectRequest, Money

load_dotenv()

creds = MTNCredentials(
    subscription_key=os.environ["MTN_SUBSCRIPTION_KEY"],
    api_user=os.environ["MTN_API_USER"],
    api_key=os.environ["MTN_API_KEY"],
    environment="sandbox",
    disbursement_subscription_key=os.environ.get("MTN_DISBURSEMENT_SUBSCRIPTION_KEY"),
)
client = RavenPay({"mtn": MTNAdapter(creds)})

tx = client.collect("mtn", CollectRequest(
    reference=f"app-{uuid.uuid4()}",
    amount=Money(amount=Decimal("100"), currency="EUR"),
    msisdn="46733123454",
))
final = client.wait_for_status("mtn", tx.provider_transaction_id or "", timeout=60)
print(final.status, final.provider_financial_id)
```

### Disbursement example

```python
from ravenpay import DisbursementRequest

tx = client.disburse("mtn", DisbursementRequest(
    reference=f"payout-{uuid.uuid4()}",
    amount=Money(amount=Decimal("50"), currency="EUR"),
    msisdn="46733123454",
))
final = client.wait_for_status("mtn", tx.provider_transaction_id or "", timeout=60)
```

### Refund example

```python
from ravenpay import RefundRequest

tx = client.refund("mtn", RefundRequest(
    reference=f"refund-{uuid.uuid4()}",
    amount=Money(amount=Decimal("50"), currency="EUR"),
    reference_id_to_refund="<original-mtn-reference-id>",
))
```

> ⚠️ **Sandbox note:** Above uses MTN sandbox values (`EUR`, `46733123454`). For production Uganda, use `UGX` and real `256...` MSISDNs, set `MTNCredentials(environment="production")`, and pass the production keys.

## Verified MTN Sandbox Test Numbers

| MSISDN | Result |
|---|---|
| `46733123450` | `failed` (`INTERNAL_PROCESSING_ERROR`) |
| `46733123451` | `failed` (`APPROVAL_REJECTED`) |
| `46733123452` | `timeout` (`EXPIRED`) |
| `46733123453` | stays `pending` |
| `46733123454` | `successful` (~15–30s) |

Full sandbox behavior, quirks, and production migration: [`docs/mtn-sandbox.md`](docs/mtn-sandbox.md).

## Reliability

- Exponential backoff retries on `get_status` (safe retries only on status queries)
- `collect` and `disburse` never retry automatically — prevents double charges
- `wait_for_status` polling helper
- `WebhookDeduplicator` for duplicate callback protection
- Separate Collections and Disbursement tokens/keys routed correctly

## Development

```fish
ruff check src tests
mypy src
pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
