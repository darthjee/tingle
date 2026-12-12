# Shell Plan: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

Main plan: [plan.md](plan.md)

## Shared contracts

- The architect provides `make lint-shell` and the root `.shellcheckrc` (`external-sources=true`, `source-path=SCRIPTDIR`).
- Suppression format: `# shellcheck disable=SCxxxx  # <reason>` on the line above the command.
- No bash-4-only constructs (`mapfile`, `readarray`, `${var,,}`).

## Implementation Steps

### Step 1 — Fix the SC1091 source directive in shell/linux/executor.sh
At `shell/linux/executor.sh:45`, the directive `# shellcheck source=./docker_run.sh` is resolved against the working directory rather than the script's folder, so ShellCheck can't find the file. Change it to `# shellcheck source=SCRIPTDIR/docker_run.sh`, the convention the other executors use (e.g. `shell/update/executor.sh`). Don't add `disable=SC1091`: with the right path, the file is followed and linted.

### Step 2 — Suppress SC2016 in install/sources.sh
At `install/sources.sh:174` (`SOURCES_JQ_INDEX_PROGRAM="$SOURCES_JQ_DEFS"'…`), the single-quoted part is a jq program, and `$var` there is jq syntax that must not expand. Add `# shellcheck disable=SC2016  # jq program: $vars are jq's, not the shell's` on the line above.

## Files to Change
- `shell/linux/executor.sh`: fix the `source=` directive path
- `install/sources.sh`: one scoped SC2016 directive

## CI Checks
- `make lint-shell` (CI job: `lint-shell`)
- `make tests-main` and `make tests-bash32` (CI jobs: `tests`, `tests-bash32`): the shell tests must still pass

## Notes
- If following `docker_run.sh` surfaces new findings in that file, fix them while keeping bash 3.2 compatibility, or suppress them in the shared format with a reason.
