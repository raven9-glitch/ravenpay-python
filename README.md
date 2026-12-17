# RavenPay Python SDK

[![CI](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

**One SDK. Multiple languages. African payments.**

Open-source Python SDK for African mobile money. Uganda-first.

## Provider support

| Provider | Country | Status |
|---|---|---|
| MTN MoMo (Collections) | Uganda | ✅ **Tested in sandbox** — collect, status, webhooks |
| Airtel Money | Uganda | ⬜ Planned — Phase 2 |
| M-Pesa | Kenya | ⬜ Planned — Phase 7 |

## Install

```bash
pip install -e ".[dev]"
```

## Quickstart — MTN Uganda sandbox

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
    reference=f"my-app-{uuid.uuid4()}",
    amount=Money(amount=Decimal("100"), currency="EUR"),
    msisdn="46733123454",   # sandbox SUCCESSFUL test number
))

final = client.wait_for_status("mtn", tx.provider_transaction_id or "", timeout=60)
print(final.status, final.provider_financial_id)
```

## MTN sandbox test numbers (verified 2026-12-17)

| MSISDN | Behavior |
|---|---|
| `46733123450` | `failed` — `INTERNAL_PROCESSING_ERROR` |
| `46733123451` | `failed` — `APPROVAL_REJECTED` |
| `46733123452` | `failed` — `EXPIRED` (maps to `timeout`) |
| `46733123453` | stays `pending` >60s |
| `46733123454` | **`successful`** (~15-30s) + returns `financialTransactionId` |

Full details: [`docs/mtn-sandbox.md`](docs/mtn-sandbox.md).

## Development

```fish
ruff check src tests
mypy src
pytest -q
python scripts/mtn_sandbox_suite.py
```

## License

MIT — see [LICENSE](LICENSE).
