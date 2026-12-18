# Security

## Reporting a vulnerability

Email `jovanraven9@gmail.com` with a description. Do not open a public issue.

## Current limitations (honest)

- **In-memory webhook dedup** — `WebhookDeduplicator` stores seen events in process memory. On process restart, or with multiple instances, dedup state is lost. For production, replace with a persistent store (Redis/Postgres). This is a known limitation of v0.3.x.
- **Sandbox-verified, not audited** — the SDK has been tested against the MTN sandbox (12 scenarios). It has not been tested with production merchant keys or audited by a third party.
- **No real users yet** — this project has not been battle-tested in production traffic.

## PyPI supply chain

Only the maintainer (`raven9-glitch`) has publish rights via a scoped API token stored in GitHub Actions Secrets. If you believe the published package has been tampered with, open an issue immediately.
