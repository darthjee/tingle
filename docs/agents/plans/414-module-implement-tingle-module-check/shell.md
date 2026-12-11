# Shell Plan: module: implement `tingle module check`

Main plan: [plan.md](plan.md)

## Shared contracts

See `plan.md`: executor call `executor.sh check [<name>...]`, report format and exit statuses are fixed there and in `docs/agents/specs/module/README.md#tingle-module-check`.

## Steps

- [01 — Add check.sh](shell/01-add-check-sh.md)
- [02 — Wire dispatch, usage and completion](shell/02-wire-dispatch-usage-completion.md)
- [03 — Add pytest tests](shell/03-add-tests.md)

## CI Checks
- `python`: `make tests` (CI job: `tests`, includes the bash 3.2 lane `tests-bash32`)
- shell: run `shellcheck` on the changed scripts if the repo's CI does

## Notes
- Code must stay Bash 3.2 compatible (parallel arrays, guard empty-array expansions), with no `set -euo pipefail` in files that source `install/module.sh`, like `list.sh`.
- `check` takes no write lock and never writes or fetches.
