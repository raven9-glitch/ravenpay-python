# Changelog

## [0.3.2] - 2026-12-17

### Fixed
- Collections vs Disbursement subscription key routing (`_headers` was sending disbursement key; `_disbursement_headers` was sending collections key).
- Added `_disbursement_key()` helper to consistently pick disbursement key with collection fallback.

## [0.3.1] - 2026-12-17

### Fixed
- Wrapped long lines in `adapter.py` for ruff E501 compliance.

### Docs
- Documented verified sandbox account/disbursement behavior.
- Added provider capability tables to README.

## [0.3.0] - 2026-12-17

### Added
- MTN MoMo **Disbursements** (`disburse()`), **Refunds** (`refund()`).
- **Account APIs**: `get_balance()`, `validate_account_holder()`, `get_basic_user_info()`.
- **Status endpoints**: `get_disbursement_status()`, `get_refund_status()`.
- `DisbursementRequest` and `RefundRequest` models.
- Separate disbursement token flow (`/disbursement/token/`).
- `AccountBalance`, `AccountHolderInfo`, `BasicUserInfo` models.
- Optional methods in `BaseProvider` (`disburse`, `refund`, `get_balance`, etc.).

### Tests
- 5 new unit tests for account/disbursement endpoints.
- Total: 26 unit tests.

## [0.2.0] - 2026-12-17

### Added
- `MTNAdapter.disburse()` and `MTNAdapter.refund()` (initial implementation).
- `DisbursementRequest` and `RefundRequest` models.

## [0.1.0] - 2026-12-17

### Added
- Core client, models, exceptions, adapter contract.
- MTN Uganda Collections adapter (token, collect, status, webhooks).
- Retries on `get_status`; webhook deduplicator.
- 26 unit tests + 8-scenario sandbox suite.
