# RavenPay Python SDK

[![PyPI](https://img.shields.io/pypi/v/ravenpay.svg)](https://pypi.org/project/ravenpay/)
[![CI](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

**One SDK. Multiple languages. African payments.**

Open-source Python SDK for African mobile money. Built and verified end-to-end against MTN MoMo Uganda.

## What RavenPay Does

- **MTN MoMo Uganda (Collections)** — request-to-pay collections, bearer token auth, status polling, and webhook parsing.
- **Reliability built in** — exponential backoff retries on status queries, safe no-retry on payment creation, and in-memory webhook deduplication.
- **Clean core architecture** — Adapter Pattern, strict Pydantic v2 models, full exception hierarchy, strict mypy typing.
- **Multi-provider core** — `RavenPay` client dispatches across registered adapters by provider name.

## Install

```bash
pip install ravenpay
```

## Quickstart — MTN Uganda Sandbox

```python
import os, uuid
from decimal import Decimal
from dotenv import load_dotenv
from ravenpay import CollectRequest, MTNAdapter, MTNCredentials, Money, RavenPay

load_dotenv()

creds = MTNCredentials(
    subscription_key=os.environ["MTN_SUBSCRIPTION_KEY"],
    api_user=os.environ["MTN_API_USER"],
    api_key=os.environ["MTN_API_KEY"],
    environment="sandbox",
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

## Verified MTN Sandbox Test Numbers

| MSISDN | Result |
|---|---|
| `46733123450` | `failed` (`INTERNAL_PROCESSING_ERROR`) |
| `46733123451` | `failed` (`APPROVAL_REJECTED`) |
| `46733123452` | `timeout` (`EXPIRED`) |
| `46733123453` | stays `pending` >60s |
| `46733123454` | `successful` (~15–30s) + `financialTransactionId` |

Full details in [`docs/mtn-sandbox.md`](docs/mtn-sandbox.md).


### MTN Uganda endpoints covered

| Endpoint | Method |
|---|---|
| Collections (request-to-pay) | `collect()` |
| Collections status | `get_status()` |
| Disbursements | `disburse()` |
| Disbursement status | `get_disbursement_status()` |
| Refunds | `refund()` |
| Refund status | `get_refund_status()` |
| Account balance | `get_balance()` *(sandbox returns 500 — see docs)* |
| Validate account holder | `validate_account_holder()` *(sandbox returns 500 — see docs)* |
| Basic user info | `get_basic_user_info()` ✅ returns `Sand Box` in sandbox |
| Webhooks | `parse_webhook()` |

## Development

```fish
ruff check src tests
mypy src
pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
