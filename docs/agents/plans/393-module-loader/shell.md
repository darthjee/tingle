# Shell Plan: module: loader

Main plan: [plan.md](plan.md)

## Shared contracts

`shell` **relies on** `cli` producing the verbs, stderr texts, help layout and completion behaviour listed in the main plan's Shared contracts, and on the #421 harness (`run_tingle`, `call_fn`, the copied root, `fake_command`, `write_map`). Use the helper names #421 actually ships.

`shell` **produces** the fixtures that later sub-issues reuse: module-tree fixtures, the call-counting `jq` shim and `installed_root`. Give them stable, documented names in `conftest.py`. It also produces the matrix and D3 results that `product-owner` records.

## Steps

- [01 — Loader fixtures](shell/01-fixtures.md)
- [02 — Registration and map-reading tests](shell/02-registration-tests.md)
- [03 — Help, verbs, dispatch, completion and integrity tests](shell/03-surface-tests.md)
- [04 — Updater and release tests](shell/04-updater-release-tests.md)
- [05 — One-off `jq`/bash matrix and D3 check](shell/05-matrix-and-d3.md)

## CI Checks
- `python/`: `make tests` (Debian, bash 5).
- `python/tests/shell/`: the bash 3.2 lane from #421 (`pytest tests/shell --no-cov`).
- `python/`: `ruff check .`

## Notes
- Every test from loader.md "Tests" must exist, one test (or one parametrized case) per bullet, so a reviewer can tick them off.
- The D3 test stays in the suite. On Linux it passes trivially; its meaningful run is the manual macOS check in step 05.
- Tests that need glibc `en_US.UTF-8` (sort and name checks) run in the Debian lane; skip them with a clear reason where the locale is missing (Alpine). This is a skip for a missing locale, not for a missing tool, which must still fail per the harness rules.
