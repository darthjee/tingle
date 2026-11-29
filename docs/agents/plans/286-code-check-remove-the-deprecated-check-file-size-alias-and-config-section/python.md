# Python Plan: code_check: remove the deprecated check_file_size alias and config section

Main plan: [plan.md](plan.md)

## Shared contracts

- Produce: `tingle code_check file_size` reads **only** the `file_size` section through `code_check.config.load_section("file_size", path)`. A `check_file_size` key is never read or validated, prints nothing on stderr, and never changes the exit status: alone, invalid, or next to `file_size`. When it is the only section, the built-in defaults apply and the header has no `Config:` line.
- Produce: `python/check_file_size/` no longer exists (cli removes the registry entry that points at `python/check_file_size/main.py`; both land in the same PR).
- Removed strings, which must not remain in `python/`: the two deprecation warnings and the "both sections are set" error (see [plan.md](plan.md#shared-contracts)).
- `python/code_check/config.py` (`load_sections`, `load_section`, `ConfigError`) is **not** changed.

## Steps

- [01 — Remove the shim package and its coverage entry](python/01-remove-shim-package.md)
- [02 — Read only the file_size config section](python/02-read-only-file-size-section.md)
- [03 — Replace the legacy config tests](python/03-replace-legacy-config-tests.md)

## CI Checks
- `python/`: `ruff check .` (CI job: `lint`), `pytest` (CI job: `tests`); locally `make tests` from the repo root.

## Notes
- After step 02, `load_sections` has no direct caller outside `code_check/config.py` (it is used by `load_section`). This is intentional; leave it and its tests alone.
- Ruff may flag the now-unused `Palette` import only if `_fail` also stopped using it. `_fail` still uses it, so `Palette` stays; just make sure no `load_sections` import is left behind.
- Manual check of the alias, to record in the PR description (no automated test, since nothing in the suite exercises `bin/tingle`): `bin/tingle check_file_size .` prints `Error: command 'check_file_size' not found.` plus the command list on stderr and exits 1; `bin/tingle --help` no longer lists `check_file_size`; `tingle <TAB>` completion no longer offers it (the completion is built from `commands/*.json`).
