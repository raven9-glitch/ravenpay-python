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


---

## 10. Account & Disbursement endpoints — sandbox reality (verified 2026-12-17)

Test setup: existing Collections + Disbursement subscription keys, sandbox environment, MSISDN `46733123454`.

| Method | Endpoint | Sandbox result | Notes |
|---|---|---|---|
| `get_basic_user_info(msisdn)` | `GET /disbursement/v1_0/accountholder/msisdn/{id}/basicuserinfo` | **✅ Works** | Returns MTN sandbox dummy user: `given_name="Sand"`, `family_name="Box"` |
| `get_balance()` | `GET /disbursement/v1_0/account/balance` | **500** | MTN sandbox does not implement balance for Collection-only sandbox accounts. Production does. |
| `validate_account_holder(msisdn)` | `GET /disbursement/v1_0/accountholder/msisdn/{id}/active` | **500** | Same — sandbox limitation, production supported. |
| `get_disbursement_status(ref)` | `GET /disbursement/v1_0/transfer/{ref}` | **404** for unknown UUID | Expected — the UUID does not correspond to any transfer. |
| `get_refund_status(ref)` | `GET /disbursement/v1_0/refund/{ref}` | **404** for unknown UUID | Expected. |

**Important:** Disbursement endpoints require a **separate subscription key** from Collections (`MTN_DISBURSEMENT_SUBSCRIPTION_KEY`). Using the Collections key against `/disbursement/token/` returns `401 Unauthorized`.

### Disbursement token

- Endpoint: `POST /disbursement/token/`
- Body: `{}` (empty JSON required)
- Headers: `Authorization: Basic <uuid:apiKey>` + `Ocp-Apim-Subscription-Key: <disbursement-key>`
- Separate token from Collections — cache them independently.

### Recommended production caveat

Do not call `get_balance()` / `validate_account_holder()` in sandbox expecting 200. In production Uganda, with a funded merchant account, these work. In sandbox, they return 500 with empty body. The SDK surfaces this honestly as `ProviderError(status_code=500)`.


## Verified sandbox behavior (v0.3.2 — updated)

| Case | Sandbox behavior | Production behavior |
|---|---|---|
| `bad number (256700000000)` | **accepted (202)** — sandbox does not validate MSISDN | rejected (400 `PAYER_NOT_FOUND`) |
| `get_balance()` | **works** — returns 200 with balance | works |
| `validate_account_holder(46733123454)` | 500 | works |
| `get_basic_user_info(46733123454)` | works — returns dummy user `Sand Box` | works |
| `get_disbursement_status(unknown uuid)` | 404 | 404 |

**Note:** Sandbox behavior can change without warning. The SDK surfaces every response honestly — if MTN accepts a weird number, that's the sandbox telling you it accepts it.
