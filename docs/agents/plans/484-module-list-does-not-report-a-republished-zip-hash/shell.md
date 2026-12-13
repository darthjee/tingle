# Shell Plan: module: list does not report a republished zip hash

Main plan: [plan.md](plan.md)

## Shared contracts

Implement exactly the finding text, remedy, position and firing rule of [plan.md's Shared contracts](plan.md#shared-contracts). The docs (product-owner, guide) describe that contract verbatim, so any wording change must be reflected there.

## Steps

- [01 — Add the finding to report.sh and read the catalog in list.sh](shell/01-report-finding.md)
- [02 — Reuse the catalog read in show.sh](shell/02-show-reuse-catalog.md)
- [03 — Tests for list and show](shell/03-tests.md)

## CI Checks
- `shell/`: `make lint-shell` (CI job: ShellCheck)
- `python/tests/shell/`: `make tests-main` (CI job: Tests) and `make tests-bash32` (CI job: Tests (bash 3.2))
- repo: `ruff check .` (CI job: Lint)

## Notes
- Bash 3.2 compatibility: parallel arrays only, guard every possibly empty array expansion, no associative arrays.
- `catalog_read` must run in the current shell (it sets `CATALOG_SPECS`/`CATALOG_EXISTS`); never call it inside `$(...)`.
- Keep the read lazy: an install with only `path` modules must not start printing `SOURCES_DEFAULT_WARNING` on stderr (`sources_read` warns when `sources/default.json` is missing).
