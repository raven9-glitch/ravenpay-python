# Changelog

## [0.1.0] - 2026-12-17

### Added
- Core client, models, exceptions, and `BaseProvider` adapter contract.
- MTN Uganda Collections adapter (token, collect, status, webhooks).
- Exponential backoff retries on `get_status` (never on `collect`).
- `WebhookDeduplicator` for duplicate webhook protection.
- 19 unit tests + 8-scenario sandbox verification suite.
- Full `docs/mtn-sandbox.md` with verified quirks.
- PyPI publishing via GitHub Actions.
