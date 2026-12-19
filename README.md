<!-- Built by RSSA — Raven Software and Systems Architecture -->
# RavenPay Python SDK

[![PyPI](https://img.shields.io/pypi/v/ravenpay.svg)](https://pypi.org/project/ravenpay/)
[![CI](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/ci.yml)
[![Weekly Sandbox](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/mtn-sandbox-weekly.yml/badge.svg)](https://github.com/raven9-glitch/ravenpay-python/actions/workflows/mtn-sandbox-weekly.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

**One SDK. Multiple languages. African payments.**

Open-source Python SDK for African mobile money — starting with complete MTN MoMo Uganda coverage: Collections, Disbursements, Refunds, Account APIs, and Webhooks.

**v0.3.4** — verified under 50-thread concurrency, 429 rate-limit, and timeout chaos tests (30 unit tests, 12 live sandbox cases).


> ⚠️ **Honest status:** MTN Uganda, **sandbox-verified**. Not audited. Not yet tested with production merchant keys. Use at your own risk for real money. See [SECURITY.md](SECURITY.md) for details.

## Install

> **Tip — use a virtual environment.** Modern Linux/macOS pip refuses global installs (`externally-managed-environment`).

```bash
python -m venv .venv
source .venv/bin/activate      # fish: source .venv/bin/activate.fish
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
import os, uuid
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
info = client.get_basic_user_info("mtn", "46733123454")
holder = client.validate_account_holder("mtn", "46733123454")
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

## Reliability & Testing

- Exponential backoff retries on `get_status` (safe retries on status queries only)
- `collect` and `disburse` never retry automatically — prevents double charges
- `wait_for_status` polling helper with timeout safety
- `WebhookDeduplicator` for duplicate callback protection
- Separate Collections and Disbursement tokens / keys routed correctly
- **50-thread concurrent collect test** — proven thread-safe, unique UUIDs per call
- **Chaos tests** — 500 retries, 429 rate-limit, timeout handling
- 30 unit tests (`respx`-mocked, no network) + 12-case live sandbox suite (weekly CI)
- CI on Python 3.11 / 3.12 / 3.13

## Versioning

Follows [Semantic Versioning](https://semver.org/). Pre-1.0 (0.x.x) may include breaking changes between minor versions. Check [`CHANGELOG.md`](CHANGELOG.md) before upgrading.

## Updating

```bash
pip install --upgrade ravenpay
```

## Documentation

- [`docs/mtn-sandbox.md`](docs/mtn-sandbox.md) — verified sandbox behavior + quirks
- [`docs/mtn-complete-reference.md`](docs/mtn-complete-reference.md) — full MTN reference (setup, endpoints, errors, fixes)
- [`CHANGELOG.md`](CHANGELOG.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md)



## Version highlights

| Version | What landed |
|---|---|
| **0.3.4** | 50-thread concurrency test, 429 retries, timeout safety — production-grade reliability |
| 0.3.2 | Key routing fix — Collections vs Disbursements separate keys |
| 0.3.0 | Full MTN Uganda coverage: Account APIs, disbursement status, refund status |
| 0.2.0 | Disbursements + Refunds |
| 0.1.0 | Collections + status + webhooks |



> **What \`pip install ravenpay\` ships:** only \`src/ravenpay/\` — the SDK library. The tests, scripts, docs, and examples are in the GitHub repo, not in the installed package. That keeps the package tiny (~13 KB) and fast to install.

## Repository layout

\`\`\`text
ravenpay-python/
├── src/ravenpay/              # The SDK itself (what pip install ships)
│   ├── core/                  # Shared logic — no provider-specific code
│   │   ├── client.py          #   RavenPay class — dispatches to adapters
│   │   ├── models.py          #   Pydantic models: Money, CollectRequest, Transaction, etc.
│   │   └── exceptions.py      #   Error hierarchy: RavenPayError, ProviderError, ...
│   │
│   └── providers/             # One folder per provider
│       ├── base.py            #   BaseProvider ABC — contract every adapter implements
│       ├── mtn/               #   MTN MoMo Uganda (complete)
│       │   ├── adapter.py     #     MTNAdapter — all MTN endpoints
│       │   └── credentials.py #     MTNCredentials dataclass
│       └── airtel/            #   Airtel Uganda (skeleton — awaiting contributor)
│
├── tests/                     # Unit tests (mocked, no network)
│   ├── unit/                  #   One test file per feature area
│   └── fixtures/              #   Recorded MTN responses for respx mocks
│
├── scripts/
│   ├── mtn_sandbox_suite.py   # Live sandbox suite (12 cases, weekly CI)
│   ├── sync_secrets.fish      # Pushes .env values to GitHub Actions Secrets
│   └── release.fish           # One-command release: test → bump → tag → publish
│
├── examples/                  # Copy-paste runnable scripts
│   └── mtn_collect_example.py # First real payment in 20 lines
│
├── docs/                      # Long-form reference documentation
│   ├── mtn-sandbox.md         # Verified sandbox quirks + production migration
│   └── mtn-complete-reference.md  # Full MTN reference (endpoints, errors, fixes)
│
├── .github/workflows/         # GitHub Actions — runs on every push
│   ├── ci.yml                 #   ruff + mypy + pytest on Python 3.11/3.12/3.13
│   ├── publish.yml            #   Auto-publishes to PyPI on GitHub Release
│   └── mtn-sandbox-weekly.yml #   Weekly live sandbox test (Monday 06:00 UTC)
│
├── pyproject.toml             # Package metadata + tool config (ruff, mypy, pytest)
├── CHANGELOG.md               # What changed in each version
├── CONTRIBUTING.md            # How to contribute — providers, tests, docs
├── SECURITY.md                # Honest limitations + disclosure
├── LICENSE                    # MIT
└── README.md                  # You are here
\`\`\`

### Where to add a new provider

1. Copy \`src/ravenpay/providers/mtn/\` → \`src/ravenpay/providers/<new>/\`
2. Rename classes: \`MTNAdapter\` → \`AirtelAdapter\`, etc.
3. Implement the 3 required methods from \`BaseProvider\`: \`collect\`, \`get_status\`, \`parse_webhook\`
4. Add tests in \`tests/unit/test_<new>_adapter.py\`
5. Add a live sandbox suite in \`scripts/<new>_sandbox_suite.py\`
6. Document quirks in \`docs/<new>-sandbox.md\`
7. Export from \`src/ravenpay/__init__.py\`

### Where the SDK code stops and tests begin

- **\`src/ravenpay/\`** — production code. Everything imported by end users.
- **\`tests/\`** — never imported by the package. Only run by pytest.
- **\`scripts/\`** — dev tooling. Not shipped with the package.
- **\`examples/\`** — copy-paste sample code.
- **\`docs/\`** — markdown docs. Not shipped with the package (except links in README).

## Development

```fish
ruff check src tests
mypy src
pytest -q
python scripts/mtn_sandbox_suite.py
```

## Built by

**RSSA — Raven Software and Systems Architecture**

RavenPay is developed and maintained under RSSA, building open-source infrastructure for African payments.

## License

MIT — see [LICENSE](LICENSE).
