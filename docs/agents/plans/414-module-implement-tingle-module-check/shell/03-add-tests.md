# Add pytest tests
Under `python/tests/shell/` (reuse the existing `run_tingle` helper and module fixtures used by the `list`/`remove` tests; keep one test file per concern, small files) cover the spec's Tests list: `ok`, `drifted` (changed, missing, extra as information), only-extras (`ok` + extra lines, exit 0), no record, corrupt record, `--path` origin remedy, mixed/duplicate/unknown/invalid names with exit statuses, symlink or folder at a recorded path, symlinked `vendor/<name>`, unsafe record paths (absolute, `..`, empty, through a symlinked folder) with no file outside opened, batched hashing, nothing installed (message, exit 0), usage errors (exit 2), `--help`, completion, control characters sanitized in file names, and a byte-identical install root afterwards (read-only). Run `make tests`, including the bash 3.2 lane.

## Files to Change
- `python/tests/shell/` — new `test_module_check_*.py` files and any fixture additions.
