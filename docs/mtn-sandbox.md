# MTN MoMo Sandbox — RavenPay Reference

Everything verified against MTN MoMo Open API (Collections) sandbox, using the RavenPay Python SDK.

## 1. Environments

| Environment | Base URL | Currency | Target env header |
|---|---|---|---|
| Sandbox | `https://sandbox.momodeveloper.mtn.com` | `EUR` only | `sandbox` |
| Production (Uganda) | `https://proxy.momoapi.mtn.com` | `UGX` | `mtnuganda` |

## 2. Verified Sandbox Test Numbers (2026-12-17)

| MSISDN | Simulates | Observed final status | Reason |
|---|---|---|---|
| `46733123450` | Failed | `failed` | `INTERNAL_PROCESSING_ERROR` |
| `46733123451` | Rejected | `failed` | `APPROVAL_REJECTED` |
| `46733123452` | Timeout | `failed` (RavenPay maps -> `timeout`) | `EXPIRED` |
| `46733123453` | Stuck pending | stays `pending` for >60s | `None` |
| `46733123454` | Successful (~15-30s) | `successful` + `financialTransactionId` | `None` |

## 3. Reliability & Retries (Phase 3)

- `get_status` retries up to 3 times with exponential backoff on HTTP 5xx or network errors.
- `collect` NEVER retries automatically — to prevent duplicate customer charges.
- `WebhookDeduplicator` provides in-memory duplicate callback protection.

## 4. Production Migration (Uganda)

- [ ] Register merchant with MTN Uganda.
- [ ] Subscribe to Collections in production.
- [ ] Provision API user + key at `https://proxy.momoapi.mtn.com`.
- [ ] Switch `MTNCredentials(environment="production")`.
- [ ] Real Ugandan MSISDNs (`2567...`) now work. Currency is `UGX`.
- [ ] Webhooks: production does not sign body — verify via `get_status(ref)`.
