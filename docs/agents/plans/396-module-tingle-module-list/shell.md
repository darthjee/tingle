# Shell Plan: module: `tingle module list`

Main plan: [plan.md](plan.md)

## Shared contracts

`shell` produces everything in the main plan's Shared contracts: the usage line, the `tingle module --help` line, the exit codes, the output layout and the finding lines. `guide` documents them as shipped, so any deviation from `module-list.md` found during implementation must be reflected in the final output, and the guide follows the code.

`shell` relies on these existing interfaces:

- `"$TINGLE_ROOT/bin/tingle" commands --status`. It emits one tab-separated record per line: `command<TAB><module><TAB><name><TAB><short_help>` for each registered vendor command, and `skipped<TAB><module><TAB><reason>` for each skipped vendor map. The fields are already sanitized and never empty. An unknown record kind is ignored.
- From `install/module.sh` (sourced, never modified in a way that changes `install`): `module_name_is_valid`, `module_sanitize`, `module_installed_version`, `module_version_is_plain`, `MODULE_JSON_PROGRAM`, `MODULE_RECORD_PROGRAM` and `module_record_path_is_safe`.

## Steps

- [01 — CLI surface for `list`](shell/01-cli-surface.md)
- [02 — `list.sh`: registry scan and module blocks](shell/02-registry-and-blocks.md)
- [03 — `list.sh`: findings](shell/03-findings.md)
- [04 — Tests](shell/04-tests.md)

## CI Checks
- `shell/`, `install/`, `python/tests/shell/`: `make tests-main` (CI job: Tests, Debian with bash 5, the whole suite) and `make tests-bash32` (CI job: Tests (bash 3.2), Alpine with bash 3.2.57 and busybox).
- `python/tests/`: `ruff check .` (CI job: Lint).

## Notes
- **bash 3.2:** no associative arrays, no `mapfile`/`readarray`, no `${var,,}`. Use parallel arrays and `LC_ALL=C sort`. Under `set -u`, never expand a possibly empty array as `"${arr[@]}"`; use `${arr[@]+"${arr[@]}"}`, as the hub does.
- `install/module.sh` is written to run with no `set` options. `list.sh` follows the same rule as `executor.sh`: no `set -euo pipefail` around the sourced code.
- `list` takes no lock and recovers nothing. It may briefly report an in-flight state while another process writes.
- **Spec fallback not applied:** #395 already writes the integrity record, so "Missing integrity record" is a real finding. The spec's softened "integrity unknown" note is not used.
- **Out of scope:** the "Index changed for an installed version" finding. `list` must not read `sources/cache/` at all; #401 adds it.
