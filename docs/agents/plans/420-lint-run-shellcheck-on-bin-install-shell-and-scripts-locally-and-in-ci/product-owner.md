# Product-owner Plan: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

Main plan: [plan.md](plan.md)

## Shared contracts

- `make lint-shell` (run from the repository root; needs Docker and git) lints every tracked shell file with the pinned `koalaman/shellcheck:v0.11.0`. CI gates on it in the `lint-shell` job, and `.claude/scripts/check_shell.sh` wraps it.

## Implementation Steps

### Step 1 — Update todo.md and contributing.md
- `docs/agents/todo.md`: remove the `` `shell` — `shellcheck shell/**/*.sh` `` line under "Lint/check commands per agent". Keep `node` and `cli`. Adjust the intro so it no longer says no linter config exists: `.shellcheckrc` and `.claude/scripts/check_shell.sh` now exist.
- `docs/agents/contributing.md`: in the Style table, change the Shell row's lint column from `shellcheck` to `` `make lint-shell` (ShellCheck, CI-gated) ``, and widen its scope from `shell/` to all shell files. Add a short note after the table: settings are in `.shellcheckrc`; suppressions are line-scoped `# shellcheck disable=SCxxxx  # <reason>`; and fixes must stay bash 3.2 compatible.

## Files to Change
- `docs/agents/todo.md`: drop the `shell` item and fix the intro
- `docs/agents/contributing.md`: document `make lint-shell` and the suppression convention
