# Cli Plan: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

Main plan: [plan.md](plan.md)

## Shared contracts

- The architect provides `make lint-shell` and the root `.shellcheckrc`. `bin/tingle` is linted explicitly, because it has no extension.
- Suppression format: `# shellcheck disable=SCxxxx  # <reason>` on the line above the command.
- No bash-4-only constructs (`mapfile`, `readarray`).

## Implementation Steps

### Step 1 — Suppress the findings in bin/tingle
- `bin/tingle:96` (`JQ_MAP_PROGRAM='…`): `# shellcheck disable=SC2016  # jq program: $vars are jq's, not the shell's`.
- `bin/tingle:251-252` (`IFS=$'\n' core_files=($(… | LC_ALL=C sort))` and the same for `vendor_files`): one `# shellcheck disable=SC2207` above each line, with a reason: the newline split is intentional and guarded by `set -f`/`IFS=$'\n'`, and bash 3.2 has no `mapfile`. Don't rewrite the sort: the deterministic order and the bash 3.2 support are covered by tests.

## Files to Change
- `bin/tingle`: three scoped directives (1× SC2016, 2× SC2207)

## CI Checks
- `make lint-shell` (CI job: `lint-shell`)
- `make tests-main` and `make tests-bash32` (CI jobs: `tests`, `tests-bash32`)
