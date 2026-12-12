# Shell Plan: cli: add tingle --version to report the installed core version

Main plan: [plan.md](plan.md)

## Shared contracts

- `tingle --version`: stdout `tingle X.Y.Z\n` or `tingle unknown\n`, empty stderr, exit 0.
- `tingle --version <arg>...`: empty stdout, stderr `Error: --version takes no arguments.\n`, exit 1.
- The version is unknown when `<root>/tingle.json` is:
  - missing or a symlink;
  - corrupt JSON or not an object;
  - holds a `version` that is missing, not a string, `"unknown"`, or not plain `X.Y.Z` (e.g. `1.2.3-rc1`).
- `bin/tingle` defines `module_installed_version` and `module_version_is_plain` with text identical to `install/module.sh`.
- The verb runs before any map is loaded: a broken core map (`commands/*.json` not valid JSON) or a skipped vendor map produces no stderr output and does not change the result.

## Implementation Steps

### Step 1 — Pin the copies
In `python/tests/shell/support/hub.py`, add a tuple `VERSION_READER = ("module_installed_version", "module_version_is_plain")`. Keep it separate from `READER_AND_CHECKS`, which `extract_functions` uses by default for the map reader. In `python/tests/shell/test_module_interface.py`, add a test parametrized over `hub.VERSION_READER` that asserts `hub.definition(module_text, name) == hub.definition(hub_text, name)`, mirroring `test_copies_are_byte_identical`.

### Step 2 — Hub `--version` tests
Add `python/tests/shell/test_hub_version.py`, using the `tingle_env` / `run_tingle` fixtures and `support/modules.py`'s `set_version` (or by writing `tingle.json` directly for malformed cases). Cover:
- a plain version → `tingle 1.2.3\n`, exit 0, empty stderr;
- each unknown case: no `tingle.json`, a symlink to a valid `tingle.json`, corrupt JSON, a JSON array, `version` missing, `version` a number, `"unknown"`, `"1.2.3-rc1"` → `tingle unknown\n`, exit 0;
- `--version extra` and `--version --help` → the stderr message, empty stdout, exit 1;
- a broken core map, written with `write_map(..., core=True)` or a raw invalid file under `commands/`, and a skipped vendor map: still `tingle 1.2.3\n`, exit 0, **empty stderr**;
- the general help is unaffected (`test_loader_surface` already covers this; no new test needed).

## Files to Change
- `python/tests/shell/support/hub.py` — the `VERSION_READER` tuple.
- `python/tests/shell/test_module_interface.py` — the byte-identical test for the version reader.
- `python/tests/shell/test_hub_version.py` — new: hub `--version` behavior.

## CI Checks
- `ruff check .` (CI job: Lint)
- `make tests-main` and `make tests-bash32` (CI jobs: Tests, Tests (bash 3.2))

## Notes
- Check that the sandboxed root from `root_template` has no `tingle.json` by default (a git checkout layout). If it does, remove or overwrite it in each test.
