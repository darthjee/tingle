# Cli Plan: code_check: remove the deprecated check_file_size alias and config section

Main plan: [plan.md](plan.md)

## Shared contracts

- Produce: `commands/python.json` has no `check_file_size` key. `bin/tingle check_file_size` then falls through to the existing `command_not_found` (stderr `Error: command 'check_file_size' not found.` plus the command list, exit `1`). `bin/tingle` itself is **not** changed.
- Rely on: python deletes `python/check_file_size/` in the same PR, so no registry entry points at a missing file.
- `tingle --help code_check` must no longer say that a legacy `check_file_size` section is read.

## Implementation Steps

### Step 1 — Remove the alias entry
Delete the whole `"check_file_size": { ... }` object at the top of `commands/python.json` (`path: python/check_file_size/main.py` and the deprecated `short_help`/`long_help`). Keep the JSON valid (check the trailing comma on the neighbouring entry) and keep the ordering of the remaining entries unchanged.

### Step 2 — Drop the legacy sentence from the code_check help
In the `code_check` entry's `long_help`, inside the `file_size` subcommand's config paragraph, delete these lines:
```
    A legacy "check_file_size" section is still read, with a deprecation
    warning on stderr; setting both sections is an error (exit 1).
```
along with the blank line that separates them from the next paragraph, so that one blank line remains between the example config and "Keys are the flag names ...". Do not add a "removed" note to the help; the migration lives in the guides.

## Files to Change
- `commands/python.json` — remove the `check_file_size` entry; remove the legacy sentence from `code_check.long_help`.

## Notes
- Validate with `jq . commands/python.json >/dev/null`, then `bin/tingle --help` (no `check_file_size` row), `bin/tingle --help code_check` (no "legacy" sentence) and `bin/tingle check_file_size .` (not-found error, exit 1).
- The bash completion (`completions/bash/tingle.sh`) is built from `commands/*.json`, so it needs no change.
