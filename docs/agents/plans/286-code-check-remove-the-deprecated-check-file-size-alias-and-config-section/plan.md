# Plan: code_check: remove the deprecated check_file_size alias and config section

Issue: [286-code-check-remove-the-deprecated-check-file-size-alias-and-config-section.md](../../issues/286-code-check-remove-the-deprecated-check-file-size-alias-and-config-section.md)

## Overview
Remove both compatibility shims left by #279: the `tingle check_file_size` CLI alias (`python/check_file_size/` plus its `commands/python.json` entry) and the legacy `check_file_size` section of `~/.tingle/code_check/config.json`. After the change, `tingle code_check file_size` and its `file_size` section are the only names. The old command falls through to the hub's generic "command not found" error, and a leftover `check_file_size` key is silently ignored. Both outcomes are documented in short migration notes. No version bump happens here; the next release must be a minor, and its GitHub release body must carry a breaking-change line.

## Agents involved

- [python](python.md): remove the shim package, make `file_size` read only its own section, update the tests and the coverage config.
- [cli](cli.md): remove the alias from `commands/python.json` and the legacy sentence from the `code_check` `long_help`.
- [guide](guide.md): delete the deprecated guide and rewrite the migration and legacy-section docs.
- [product-owner](product-owner.md): generalize the shim rule in `docs/agents/architecture.md`.

The coordinator (`architect`) also owns one root-level change:
- `README.md`: remove the `check_file_size` row from the commands table (line 83). No replacement row is needed: `code_check` already has its own row.

## Shared contracts

### Runtime behaviour after the change
- `tingle check_file_size ...` → `bin/tingle`'s `command_not_found`: stderr `Error: command 'check_file_size' not found.` followed by the command list, exit status `1`. No code is written for this; it follows from removing the `commands/python.json` entry (cli) and `python/check_file_size/` (python).
- `tingle code_check file_size` reads **only** the `file_size` section, via `code_check.config.load_section("file_size", path)`. A `check_file_size` top-level key is never read or validated, prints nothing, and never changes the exit status. That holds when it is the only section, when it is invalid (e.g. `"not an object"`, `{"warn": "x"}`), and when `file_size` is also set.
- When only `check_file_size` is present, the run uses the built-in defaults and the header has **no** `Config:` line (the same as "file exists but has no `file_size` key").
- Removed messages, which must not appear anywhere in code or docs after the change:
  - `Warning: 'tingle check_file_size' is deprecated; use 'tingle code_check file_size'.`
  - `Warning: <path>: 'check_file_size' section is deprecated; rename it to 'file_size'.`
  - `Error: <path>: both 'file_size' and 'check_file_size' sections are set; keep only 'file_size'`

### Documentation anchors and wording
- `docs/guides/code_check.md` keeps the heading `## Migrating from \`check_file_size\``, so the anchor `#migrating-from-check_file_size` keeps working.
- `docs/guides/code_check/file_size.md` replaces `### Legacy \`check_file_size\` section` (anchor `#legacy-check_file_size-section`) with `### Leftover \`check_file_size\` section` (anchor `#leftover-check_file_size-section`). Every link to the old anchor (`docs/guides/code_check.md:148` and `docs/guides/code_check/file_size.md:498`) moves to the new one or is removed.
- Version wording in docs: "removed after 0.9.0" (deprecated since 0.5.0).
- `docs/guides/check_file_size.md` is deleted. Every link to it (`README.md:83`, `docs/guides/README.md:20`) is removed in the same change.

### Release note, restated in the PR description
The implementation PR description must restate this line for whoever cuts the next (minor) release, to be added to its GitHub release body:
`Breaking: the deprecated 'tingle check_file_size' alias and the legacy 'check_file_size' config section were removed. Use 'tingle code_check file_size' and rename the config section to 'file_size'; a leftover 'check_file_size' section is now ignored.`

The PR description must also record the manual alias check (see [python.md](python.md) Notes): `bin/tingle check_file_size .` → not-found error and exit 1; `bin/tingle --help` no longer lists it; `tingle <TAB>` no longer offers it.

## CI Checks
- `python/`: `ruff check .` (CI job: `lint`) and `pytest` (CI job: `tests`), locally via `make tests` (`docker-compose run --rm tingle_tests pytest`).

## Final check (all agents)
- `grep -rn check_file_size` over the repo (excluding `dist/` and this issue/plan) matches only the migration notes in `docs/guides/code_check.md` and `docs/guides/code_check/file_size.md`, the "leftover section is ignored" tests in `python/tests/code_check/file_size/test_executor_config.py`. Nothing in `commands/`, `README.md`, `docs/agents/architecture.md` or `python/` outside that test file may match.
