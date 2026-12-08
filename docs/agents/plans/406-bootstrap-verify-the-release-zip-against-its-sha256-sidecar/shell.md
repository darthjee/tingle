# Shell Plan: bootstrap: verify the release zip against its `.sha256` sidecar

Main plan: [plan.md](plan.md)

## Shared contracts

You produce the behavior and the exact messages listed in [plan.md → Shared contracts](plan.md#shared-contracts): the new step 2 (checksum) between the zip download and the `.sig` step, the `sha256sum`/`shasum` start-up requirement, the hash rule, and the three new messages verbatim. The guide and product-owner agents document exactly that text.

## Steps

- [01 — Check the `.sha256` in bootstrap.sh](shell/01-bootstrap-checksum.md)
- [02 — Let the signing fixture omit or corrupt the `.sha256`](shell/02-fixture-checksum-options.md)
- [03 — Cover the checksum check in the bootstrap tests](shell/03-bootstrap-checksum-tests.md)

## CI Checks
- `python/tests/shell`: `make tests-main ARGS="-k bootstrap"` then `make tests` (CI jobs: Tests, Tests (bash 3.2))
- Lint: `ruff check .` (CI job: Lint)

## Notes
- `install/bootstrap.sh` must stay bash 3.2 compatible (the bash32 lane runs the same tests) and small: one inline helper, no sourcing of `install/manifest.sh` (it is inside the zip being verified).
- Existing `test_tampered_zip_is_refused` must keep passing as a **signature** failure: the fixture computes the `.sha256` after tampering, so the checksum matches and only the `.sig` catches it. Do not change that ordering in the fixture.
- Every existing bootstrap test already gets a valid `.sha256` from `ReleaseServer.publish`, so no existing test should need changes.
