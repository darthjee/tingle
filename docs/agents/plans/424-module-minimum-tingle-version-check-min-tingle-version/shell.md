# Shell Plan: module: minimum tingle version check (min_tingle_version)

Main plan: [plan.md](plan.md)

## Shared contracts

Pin the behaviour described in [plan.md](plan.md#shared-contracts): a `--replace` refused by the minimum leaves the old module and the lock untouched, and the loader never reads `module.json`. Test only; do not change `install/module.sh` or the loader. If a test reveals a behaviour mismatch, stop and report it instead of changing the code.

## Implementation Steps

### Step 1 — `--replace` refused because of the minimum
In `python/tests/shell/test_module_replace.py`, next to `test_refused_replacement_releases_the_lock`, add a test: install the old `hello` (the `old` fixture), set `<root>/tingle.json`'s `version` to `1.2.3` (write it as the `set_version` helpers in `test_module_guard_chain.py` / `test_module_list.py` do; a local helper is fine, or move a shared one into `python/tests/shell/support/` if that reads better), make the replacement source with `module_json={"name": "hello", "min_tingle_version": "1.10.0"}` (`1.10.0` also exercises the numeric comparison), and assert with `refused(..., replace=True)` that it fails with `msg("hello requires tingle >= 1.10.0; this is tingle 1.2.3. Run 'tingle update' first.")`. The `refused` fixture already asserts exit 1, nothing written (the old module untouched) and the lock as before. Parametrize over `check` (`False`/`True`) if `refused` there supports it, so `--replace --check` is covered too.

### Step 2 — the loader ignores the key
In `python/tests/shell/test_loader_registration.py` (or `test_loader_surface.py` if it fits better), add a test: set `tingle.json`'s `version` to `1.0.0`, create a module with `make_module("hello", module_json={"name": "hello", "min_tingle_version": "9.9.9"})`, then assert that `tingle hello x` runs the entry point (exit 0, its `arg:` output) with empty stderr, and that `tingle commands` and `tingle help` give the same output as for the same module without the key (no warning, no extra line). Add a second case with an invalid value (`"v1"`), which the loader must ignore just the same.

## Files to Change
- `python/tests/shell/test_module_replace.py` — the `--replace` refusal test (Step 1).
- `python/tests/shell/test_loader_registration.py` (or `test_loader_surface.py`) — the loader test (Step 2).
- `python/tests/shell/support/` — only if a shared `set_version` helper is extracted.

## CI Checks
- `python/tests/shell`: `make tests-main` (CI job: Tests) and `make tests-bash32` (CI job: Tests (bash 3.2)); both must pass.
- `ruff check .` (CI job: Lint).

## Notes
- Both tests should pass at once against the current code; they pin existing behaviour.
