# MTN MoMo Uganda — Sandbox & Production Reference

Verified end-to-end against MTN MoMo Open API (Collections).

## Environments

| Environment | Base URL | Currency | X-Target-Environment |
|---|---|---|---|
| Sandbox | `https://sandbox.momodeveloper.mtn.com` | `EUR` only | `sandbox` |
| Production (Uganda) | `https://proxy.momoapi.mtn.com` | `UGX` | `mtnuganda` |

## Credentials & Provisioning

Three values are required: `Ocp-Apim-Subscription-Key` (Collections subscription), `X-Reference-Id` (API User UUID v4), and `apiKey`.

- Every `POST` requires `-d {}` (empty JSON body) or MTN returns `411 Length Required`.
- `X-Reference-Id` on `requesttopay` must be a **plain UUID v4**. Prefixing it causes `400 Bad Request` with an empty body.
- `externalId` is your app reference; `X-Reference-Id` is MTN transaction reference; `financialTransactionId` is MTN settlement ID.

## Verified Sandbox Test Numbers (2026-12-17)

| MSISDN | Behavior | Observed Final Status | Reason |
|---|---|---|---|
| `46733123450` | Failed | `failed` | `INTERNAL_PROCESSING_ERROR` |
| `46733123451` | Rejected | `failed` | `APPROVAL_REJECTED` |
| `46733123452` | Timeout | `failed` (mapped to `timeout`) | `EXPIRED` |
| `46733123453` | Stuck pending | stays `pending` >60s | `None` |
| `46733123454` | Successful (~15–30s) | `successful` + `financialTransactionId` | `None` |

## Reliability

- `get_status` retries up to 3 times with exponential backoff on HTTP 5xx and network errors.
- `collect` never retries automatically.
- `WebhookDeduplicator` prevents duplicate callback processing.
- Webhooks are parsed with `verified=False` in sandbox; call `get_status(reference)` to confirm.

## Production Checklist (Uganda)

- Register merchant account with MTN Uganda (TIN + settlement account).
- Subscribe to Collections in production and provision API User/Key at `https://proxy.momoapi.mtn.com`.
- Set `MTNCredentials(environment="production")`.
- Use `UGX` currency and real `2567...` MSISDNs.
- Call `get_status()` to confirm callbacks before trusting.
