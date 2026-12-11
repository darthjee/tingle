# Shell Plan: module: implement `tingle module show`

Main plan: [plan.md](plan.md)

## Shared contracts

Everything in [plan.md → Shared contracts](plan.md#shared-contracts) except the hub help (owned by `cli`). This agent produces the command surface, the internal call, the refusal texts, the report and the completion row.

## Steps

- [01 — Extract the shared report library](shell/01-extract-report-library.md)
- [02 — Implement show.sh](shell/02-implement-show.md)
- [03 — Wire dispatch, help and completion](shell/03-wire-dispatch.md)
- [04 — Tests](shell/04-tests.md)

## CI Checks

- `python/`: `make tests-main` (CI job: `tests`, main lane), `make tests-bash32` (CI job: `tests`, bash 3.2 lane), `cd python && ruff check .` (CI job: `lint`)

## Notes

- Bash 3.2: parallel arrays only, guard every possibly empty array expansion, no `set -euo pipefail` (as in `list.sh`/`check.sh`).
- The extraction in step 01 is the risky part. Do it first and alone, with `test_module_list.py` and `test_module_check*.py` green before any `show` code is written.
- Never call `catalog_lookup` or `catalog_refresh` from `show.sh`. `catalog_lookup` refreshes when there is no catalog.
