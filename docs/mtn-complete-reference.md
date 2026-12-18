# RavenPay — MTN Uganda Complete Reference

**Version 0.3.3** · Last updated 2026-12-18

This document contains everything learned while building and shipping the MTN Uganda adapter: setup, endpoints, verified sandbox behavior, every error encountered, every fix, release process, and troubleshooting.

---

## 1. Quick Start

### Install

\`\`\`bash
python -m venv .venv
source .venv/bin/activate   # fish: source .venv/bin/activate.fish
pip install ravenpay
\`\`\`

### Configure \`.env\`

\`\`\`env
MTN_SUBSCRIPTION_KEY=<Collections Primary Key>
MTN_API_USER=<UUID v4>
MTN_API_KEY=<from /apikey endpoint>
MTN_DISBURSEMENT_SUBSCRIPTION_KEY=<Disbursements Primary Key>
MTN_ENVIRONMENT=sandbox
\`\`\`

### First collection

\`\`\`python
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
\`\`\`

---

## 2. Credentials — How to Get Them

1. Go to https://momodeveloper.mtn.com/ and sign up.
2. Subscribe to **Collections** product.
3. Subscribe to **Disbursements** product (separate subscription).
4. Copy both Primary Keys.
5. Provision API User (UUID v4) + generate API Key via `/v1_0/apiuser` endpoints.
6. Save all 4 values in \`.env\`.

---

## 3. Endpoint Reference (all verified)

### Collections
- \`collect()\` → \`POST /collection/v1_0/requesttopay\`
- \`get_status()\` → \`GET /collection/v1_0/requesttopay/{mtn_ref}\`
- \`get_access_token()\` → \`POST /collection/token/\`

### Disbursements
- \`disburse()\` → \`POST /disbursement/v1_0/transfer\`
- \`get_disbursement_status()\` → \`GET /disbursement/v1_0/transfer/{mtn_ref}\`
- \`get_disbursement_token()\` → \`POST /disbursement/token/\`

### Refunds
- \`refund()\` → \`POST /disbursement/v1_0/refund\`
- \`get_refund_status()\` → \`GET /disbursement/v1_0/refund/{mtn_ref}\`

### Account
- \`get_balance()\` → \`GET /disbursement/v1_0/account/balance\`
- \`validate_account_holder()\` → \`GET /disbursement/v1_0/accountholder/msisdn/{id}/active\`
- \`get_basic_user_info()\` → \`GET /disbursement/v1_0/accountholder/msisdn/{id}/basicuserinfo\`

---

## 4. Verified Sandbox Behavior

| MSISDN | Result | Reason |
|---|---|---|
| 46733123450 | failed | INTERNAL_PROCESSING_ERROR |
| 46733123451 | failed | APPROVAL_REJECTED |
| 46733123452 | failed → maps to timeout | EXPIRED |
| 46733123453 | stays pending (>60s) | None |
| 46733123454 | successful (~15–30s) | returns financialTransactionId |

### Account API
- \`get_balance()\` → 200 in sandbox
- \`validate_account_holder()\` → 500 in sandbox
- \`get_basic_user_info(46733123454)\` → returns dummy user Sand Box

### Quirks
- Sandbox currency is EUR only
- Sandbox does not validate MSISDN
- X-Reference-Id must be plain UUID v4
- Collections vs Disbursements keys are separate
- POST requires {} body (411 otherwise)

---

## 5. Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| 411 Length Required | POST without body | Send json={} |
| 400 empty body | X-Reference-Id prefixed | Use plain uuid4() |
| 401 invalid subscription key | Wrong key for endpoint family | Use _headers vs _disbursement_headers correctly |
| 500 bad currency | Sandbox is EUR only | Use EUR in sandbox |
| ModuleNotFoundError | System pip vs venv | Activate venv first |
| 404 unknown ref | Reference does not exist | Expected behavior |

---

## 6. Reliability

- Exponential backoff retries on \`get_status\` (max 3, 2^n seconds)
- \`collect\`, \`disburse\`, \`refund\` NEVER auto-retry
- \`wait_for_status\` polling helper
- \`WebhookDeduplicator\` prevents duplicate callbacks

---

## 7. Release Process

\`\`\`fish
ruff check src tests
mypy src
pytest -q
python scripts/mtn_sandbox_suite.py
git add -A
git commit -m "chore: release vX.Y.Z"
git push
git tag -a vX.Y.Z -m "vX.Y.Z — summary"
git push origin vX.Y.Z
gh release create vX.Y.Z --title "vX.Y.Z — summary" --notes "details"
\`\`\`

GitHub Actions auto-publishes to PyPI on release.

---

## 8. Monitoring

| Workflow | Trigger | Purpose |
|---|---|---|
| ci.yml | Every push | ruff + mypy + pytest |
| publish.yml | Release published | Build + PyPI upload |
| mtn-sandbox-weekly.yml | Monday 06:00 UTC | 12-case live sandbox suite |

---

## 9. Production Migration Checklist

- Register merchant with MTN Uganda
- Subscribe in production
- Provision API user/key at proxy.momoapi.mtn.com
- Use MTNCredentials(environment="production")
- Currency UGX, real 256... numbers
- Register providerCallbackHost
- Separate .env for prod

---

## 10. Security

- .env is gitignored
- Never share keys in chat or screenshots
- GitHub Secrets encrypted
- MTN sandbox webhooks do not sign — verified=False; production verify via get_status()
- WebhookDeduplicator in-memory — swap for Redis in prod

---

*RavenPay — One SDK. Multiple languages. African payments.*

*Built by RSSA — Raven Software and Systems Architecture.*
