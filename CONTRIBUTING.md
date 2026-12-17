# Contributing to RavenPay

Thanks for wanting to help! RavenPay is community-driven and every contribution matters — from docs fixes to new provider adapters.

## Development setup

```fish
git clone https://github.com/raven9-glitch/ravenpay-python.git
cd ravenpay-python
python -m venv .venv
source .venv/bin/activate.fish
pip install -e ".[dev]"
```

## Before every commit

All of these must pass:

```fish
ruff check src tests
mypy src
pytest -q
```

The default `pytest` run excludes live sandbox tests (they need real credentials). Run those separately with:

```fish
python scripts/mtn_sandbox_suite.py
```

## How to add a new provider

1. Create `src/ravenpay/providers/<name>/`
2. Add `credentials.py` (dataclass with `base_url`)
3. Add `adapter.py` implementing `BaseProvider`
4. Add unit tests under `tests/unit/test_<name>_adapter.py` using `respx` (mocked HTTP)
5. Add a sandbox suite under `scripts/<name>_sandbox_suite.py`
6. Document verified sandbox behavior in `docs/<name>-sandbox.md`
7. Register the adapter in `src/ravenpay/__init__.py`

## Reporting a provider quirk

If MTN or another provider behaves differently than documented, open an issue with:
- Provider name + environment (sandbox / production)
- MSISDN / test value used
- Expected result vs actual result
- Raw response (redact keys and tokens)

We document every quirk honestly — that is our differentiator.

## Pull request checklist

- [ ] One feature per PR
- [ ] Tests added or updated
- [ ] Docs updated if behavior changed
- [ ] `ruff check src tests` clean
- [ ] `mypy src` clean
- [ ] `pytest -q` passes
- [ ] CHANGELOG.md updated if user-facing change

## Release process

Releases are made by maintainers using `fish scripts/release.fish <version> "<summary>"`.
That script runs checks, bumps versions, tags, pushes, and creates a GitHub Release — which auto-publishes to PyPI via GitHub Actions.
