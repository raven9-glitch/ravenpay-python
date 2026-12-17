# MTN MoMo Sandbox — RavenPay Reference

Everything verified against MTN MoMo Open API (Collections) sandbox, using the RavenPay Python SDK.

---

## 1. Environments

| Environment | Base URL | Currency | Target env header |
|---|---|---|---|
| Sandbox | `https://sandbox.momodeveloper.mtn.com` | `EUR` only | `sandbox` |
| Production (Uganda) | `https://proxy.momoapi.mtn.com` | `UGX` | `mtnuganda` |

---

## 2. Sandbox credentials

Three values are needed:

1. `Ocp-Apim-Subscription-Key` — from subscribing to **Collections** at momodeveloper.mtn.com
2. `X-Reference-Id` (API User UUID v4) — provisioned once via `POST /v1_0/apiuser`
3. `apiKey` — returned once by `POST /v1_0/apiuser/{uuid}/apikey`

### Provisioning flow

```bash
# 1. Create API user (X-Reference-Id must be a plain UUID v4)
curl -X POST https://sandbox.momodeveloper.mtn.com/v1_0/apiuser \
  -H "X-Reference-Id: <uuid-v4>" \
  -H "Ocp-Apim-Subscription-Key: <subscription-key>" \
  -H "Content-Type: application/json" \
  -d '{"providerCallbackHost": "webhook.site"}'

# 2. Generate API key
curl -X POST https://sandbox.momodeveloper.mtn.com/v1_0/apiuser/<uuid-v4>/apikey \
  -H "Ocp-Apim-Subscription-Key: <subscription-key>" \
  -H "Content-Type: application/json" \
  -d '{}'

# 3. Get access token
curl -X POST https://sandbox.momodeveloper.mtn.com/collection/token/ \
  -H "Authorization: Basic <base64(uuid:apiKey)>" \
  -H "Ocp-Apim-Subscription-Key: <subscription-key>" \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Gotchas we hit:**
- Every `POST` needs `-d {}`, else MTN returns `411 Length Required`.
- `X-Reference-Id` on `requesttopay` must be a **plain UUID v4**. A prefix (e.g. `ravenpay-...`) causes `400 Bad Request` with an empty response body.

---

## 3. Sandbox test numbers (verified 2026-12-17)

MTN sandbox recognises these Swedish test MSISDNs. **Real Ugandan numbers do not work in sandbox** — production only.

| MSISDN | Simulates | Observed final status | Reason |
|---|---|---|---|
| `46733123450` | Failed | `failed` | `INTERNAL_PROCESSING_ERROR` |
| `46733123451` | Rejected | `failed` | `APPROVAL_REJECTED` |
| `46733123452` | Timeout | `failed` (RavenPay maps → `timeout`) | `EXPIRED` |
| `46733123453` | Stuck pending | stays `pending` for >60s | `None` |
| `46733123454` | **Successful** (~15-30s) | `successful` + `financialTransactionId` | `None` |

> **RavenPay finding:** the common "official" mapping says `46733123453` = success, but our tests show `46733123454` is the one that actually settles to `SUCCESSFUL` and returns a `financialTransactionId`.

---

## 4. Endpoints used

| Method | Path | Purpose |
|---|---|---|
| POST | `/collection/token/` | Get bearer access token (3600s)
| POST | `/collection/v1_0/requesttopay` | Initiate a collect
| GET | `/collection/v1_0/requesttopay/{X-Reference-Id}` | Poll a transaction

### `requesttopay` body

```json
{
  "amount": "100",
  "currency": "EUR",
  "externalId": "<your-app-reference>",
  "payer": { "partyIdType": "MSISDN", "partyId": "46733123454" },
  "payerMessage": "RavenPay collection",
  "payeeNote": "RavenPay collection"
}
```

### Required headers

| Header | Notes |
|---|---|
| `Authorization: Bearer <token>` | From `/collection/token/` |
| `X-Reference-Id` | **Plain UUID v4** for this request |
| `X-Target-Environment` | `sandbox` / `mtnuganda` |
| `Ocp-Apim-Subscription-Key` | Collections subscription key |
| `Content-Type` | `application/json` |

---

## 5. Key ID separation

MTN uses two different identifiers. Never confuse them:

| Concept | Where it lives | Who generates it |
|---|---|---|
| MTN transaction ref | `X-Reference-Id` header | SDK generates plain `uuid4()` |
| App-level reference | `externalId` in body | Caller passes via `CollectRequest.reference` |
| MTN settlement id | `financialTransactionId` in status response | MTN assigns on settlement |

All three are stored on `Transaction`: `provider_transaction_id`, `reference`, `provider_financial_id`.

---

## 6. Known sandbox quirks

Observed during testing (2026-12-17):

- **`bad currency (UGX)` → 500**, not 400. MTN returns an internal error for unsupported sandbox currency.
- **`bad number (256700000000)` → accepted (202)**. Sandbox does not validate MSISDN format at collect time.
- **`46733123453` stays `pending` for >60s.** Do not treat as a success test number.
- **`46733123454` settles to `successful` in ~15-30s** and returns `financialTransactionId`.
- **`EXPIRED` status maps to `TransactionStatus.TIMEOUT`** in RavenPay.
- **Unknown reference on `get_status` → 404.** Correct behavior.
- **A `collect()` 202 means "accepted", not "paid".** Always poll status.

---

## 7. Error semantics

| HTTP | When | RavenPay surface |
|---|---|---|
| 400 | Bad request (e.g. non-UUID X-Reference-Id) | `ProviderError` with empty raw |
| 401 | Bad credentials | `AuthenticationError` |
| 404 | Unknown reference on status | `ProviderError` |
| 500 | Bad currency (UGX) in sandbox | `ProviderError` |

---

## 8. Production migration (Uganda)

- [ ] Production Collections subscription from MTN Uganda
- [ ] Provision API user + key at `proxy.momoapi.mtn.com`
- [ ] Switch `MTNCredentials(environment="production")`
- [ ] `X-Target-Environment: mtnuganda`
- [ ] Currency `UGX`, integer amounts
- [ ] Real Ugandan MSISDNs (`2567...`) now work
- [ ] Register `providerCallbackHost` for webhooks
- [ ] Turn on webhook verification
- [ ] Keep sandbox/production `.env` separate

---

## 9. References

- MTN MoMo Developer Portal: <https://momodeveloper.mtn.com/>
- MTN MoMo API keys explained: <https://momodeveloper.mtn.com/community/understanding-momo-open-api-keys-sandbox-and-production>
- Airtel Money Uganda Python SDK: <https://pypi.org/project/airtelmoney-ug/>
- Awesome African Payment Integrations: <https://github.com/alphaolomi/awesome-payment-intergations>

---

*Maintained by the RavenPay contributors. Update whenever sandbox behavior changes.*
