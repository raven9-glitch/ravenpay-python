# Changelog

## [0.1.0] - 2026-12-17

### Core
- `RavenPay` client with provider registry and `wait_for_status` polling helper.
- Strict Pydantic v2 models: `Money`, `CollectRequest`, `Transaction`, `WebhookEvent`, `TransactionStatus`.
- Full exception hierarchy (`RavenPayError`, `ProviderError`, `AuthenticationError`, etc.).
- `BaseProvider` abstract adapter contract.

### MTN MoMo Uganda (Collections)
- OAuth token generation (`POST /collection/token/`).
- Request-to-pay collection (`POST /collection/v1_0/requesttopay`) with plain UUID v4 `X-Reference-Id` separation.
- Transaction status polling (`GET /collection/v1_0/requesttopay/{ref}`) with `provider_financial_id` extraction and status mapping.
- Webhook parsing (`parse_webhook`) and `WebhookDeduplicator`.
- Exponential backoff retries on `get_status` (5xx and network errors); no automatic retry on `collect`.
- Verified sandbox truth table and production migration reference in `docs/mtn-sandbox.md`.

### Distribution & Quality
- 19 unit tests + 8-scenario sandbox suite.
- Ruff + strict mypy + pytest on Python 3.11/3.12/3.13 via GitHub Actions.
- Automated PyPI publishing on GitHub Release.
