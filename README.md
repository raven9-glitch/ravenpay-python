<!-- Built by RSSA — Raven Software and Systems Architecture -->

# RavenPay Python SDK

[![PyPI](https://img.shields.io/pypi/v/ravenpay.svg)](https://pypi.org/project/ravenpay/)
[![CI](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml)
[![Weekly Sandbox](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/mtn-sandbox-weekly.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/mtn-sandbox-weekly.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

**One SDK. Multiple languages. African payments.**

Open-source Python SDK for African mobile money — starting with complete MTN MoMo Uganda coverage: Collections, Disbursements, Refunds, Account APIs, and Webhooks.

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

| Operation | Method | Endpoint |
|---|---|---|
| Collections | `collect()` | `POST /collection/v1_0/requesttopay` |
| Collection status | `get_status()` | `GET /collection/v1_0/requesttopay/{ref}` |
| Disbursements | `disburse()` | `POST /disbursement/v1_0/transfer` |
| Disbursement status | `get_disbursement_status()` | `GET /disbursement/v1_0/transfer/{ref}` |
| Refunds | `refund()` | `POST /disbursement/v1_0/refund` |
| Refund status | `get_refund_status()` | `GET /disbursement/v1_0/refund/{ref}` |
| Account balance | `get_balance()` | `GET /disbursement/v1_0/account/balance` |
| Validate account holder | `validate_account_holder()` | `GET /disbursement/v1_0/accountholder/msisdn/{id}/active` |
| Basic user info | `get_basic_user_info()` | `GET /disbursement/v1_0/accountholder/msisdn/{id}/basicuserinfo` |
| Webhooks | `parse_webhook()` | Incoming callbacks from MTN |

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

### Disbursement

```python
from ravenpay import DisbursementRequest

tx = client.disburse("mtn", DisbursementRequest(
    reference=f"payout-{uuid.uuid4()}",
    amount=Money(amount=Decimal("50"), currency="EUR"),
    msisdn="46733123454",
))
final = client.wait_for_status("mtn", tx.provider_transaction_id or "", timeout=60)
```

### Refund

```python
from ravenpay import RefundRequest

tx = client.refund("mtn", RefundRequest(
    reference=f"refund-{uuid.uuid4()}",
    amount=Money(amount=Decimal("50"), currency="EUR"),
    reference_id_to_refund="<original-mtn-reference-id>",
))
```

### Account lookup

```python
bal = client.get_balance("mtn")
print(bal.available_balance, bal.currency)

info = client.get_basic_user_info("mtn", "46733123454")
print(info.given_name, info.family_name)

holder = client.validate_account_holder("mtn", "46733123454")
print(holder.active)
```

> ⚠️ **Sandbox vs Production:** Sandbox uses `EUR` and Swedish test MSISDNs (`46733123450`–`46733123454`). Production Uganda uses `UGX` and real `256...` numbers, with `MTNCredentials(environment="production")` and production keys.

## Verified MTN Sandbox Test Numbers

| MSISDN | Result |
|---|---|
| `46733123450` | `failed` (`INTERNAL_PROCESSING_ERROR`) |
| `46733123451` | `failed` (`APPROVAL_REJECTED`) |
| `46733123452` | `timeout` (`EXPIRED`) |
| `46733123453` | stays `pending` |
| `46733123454` | `successful` (~15–30s) + `financialTransactionId` |

## Reliability

- Exponential backoff retries on `get_status` (safe retries on status queries only)
- `collect` and `disburse` never retry automatically — prevents double charges
- `wait_for_status` polling helper
- `WebhookDeduplicator` for duplicate callback protection
- Separate Collections and Disbursement tokens / keys routed correctly
- 26 unit tests + 12-case sandbox verification suite (weekly on CI)

## Versioning

RavenPay follows [Semantic Versioning](https://semver.org/). Pre-1.0 (0.x.x) releases may include breaking changes between minor versions. Check [`CHANGELOG.md`](CHANGELOG.md) before upgrading.

- `0.x.y` → `0.x.z` (patch): safe — bug fixes only
- `0.x.0` → `0.y.0` (minor, pre-1.0): may include breaking changes
- `1.0.0+`: stable — additive changes only

## Updating

```bash
pip install --upgrade ravenpay
```

Pin a version in your app:

```text
ravenpay==0.3.2
```

Watch releases at: https://github.com/raven9-glitch/ravenpay-python/releases

## Documentation

- [`docs/mtn-sandbox.md`](docs/mtn-sandbox.md) — verified MTN sandbox behavior, quirks, and production migration checklist
- [`examples/mtn_collect_example.py`](examples/mtn_collect_example.py) — copy-paste runnable sample
- [`CHANGELOG.md`](CHANGELOG.md) — version-by-version changes
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to contribute

## Development

```fish
ruff check src tests
mypy src
pytest -q
python scripts/mtn_sandbox_suite.py
```

## License

MIT — see [LICENSE](LICENSE).
