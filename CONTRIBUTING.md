# Contributing to RavenPay

Thanks for wanting to help! This project is community-driven.

## Development setup

```fish
git clone https://github.com/raven9-glitch/ravenpay-python.git
cd ravenpay-python
python -m venv .venv
source .venv/bin/activate.fish
pip install -e ".[dev]"
```

## Before every commit

Run all four — they must be green:

```fish
ruff check src tests
mypy src
pytest -q
```

## Pull requests

- One feature per PR
- Add tests for new behavior
- Update docs if behavior changes
- Link to related issues

## Sandbox testing (MTN Uganda)

Copy `.env.example` → `.env` and fill in your own sandbox credentials.
Run `python scripts/mtn_sandbox_suite.py` — should be 8/8 green.

## Reporting a provider quirk

If you find behavior that is not in `docs/mtn-sandbox.md`, open an issue
with: MSISDN used, expected result, actual result, and raw response from MTN.
We document every quirk honestly.
