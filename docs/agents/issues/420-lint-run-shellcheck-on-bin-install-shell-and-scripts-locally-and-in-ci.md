# Issue: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

## Description
Run ShellCheck on tingle's shell code locally and as a CircleCI gate.

Spun off from #382 (shell test harness), where it was ruled out of scope: it is static analysis, independent of the test runner.

Responsible agent: `shell` for `.shellcheckrc`, the findings and `check_shell.sh`; `architect` for the Makefile, CircleCI, and `todo.md`/`contributing.md`.

## Problem
Today ShellCheck only runs on PRs through Codacy (e.g. #64 was ShellCheck's SC2034 reported by Codacy). Nothing runs it locally or in CircleCI: the `lint` job is ruff only, and there is no `.shellcheckrc`. `docs/agents/todo.md` already lists it as outstanding ("`shell` — `shellcheck shell/**/*.sh`", to be wired into `.claude/scripts/check_shell.sh`). That script doesn't exist yet, and there is no Makefile lint target.

ShellCheck 0.11.0 currently reports 11 findings across the shell files (see Solution).

## Expected Behavior
- A `.shellcheckrc` at the repository root holding the project-wide settings:
  - `external-sources=true`, so the existing `# shellcheck source=` directives are followed without passing `-x`;
  - `source-path=SCRIPTDIR`.
  - No project-wide `disable=`: every suppression is scoped to a line (see [Existing findings](#existing-findings)).
- A `make lint-shell` target that runs ShellCheck **in the pinned `koalaman/shellcheck:v0.11.0` Docker image**, with the repository mounted as the working directory, on every tracked shell file:
  - the file list is `git ls-files '*.sh' '*.bash'` plus `bin/tingle` (it has no extension), computed by the Makefile on the host;
  - today that is `bin/tingle`, `install/*.sh`, `shell/**/*.sh`, `scripts/*.sh`, `completions/bash/*.sh`, `completions/tingle.bash` and `python/docker/test-entrypoint.sh`. New shell files are picked up automatically;
  - the default severity (`style`) is kept, so `make lint-shell` fails on any finding.
- A new **`lint-shell` CircleCI job** in the `build` workflow, beside `lint`, running `make lint-shell` on the same `ubuntu-2404:current` machine executor the `tests` jobs use. It fails the build on any finding. The existing `lint` job (ruff, `cimg/python`) is unchanged.
- A new `.claude/scripts/check_shell.sh` that runs `make lint-shell` from the repository root and exits with its status. arcanum's `auto-fix-issue` runs `.claude/scripts/check_<agent>.sh` after a specialist's changes, so this hooks the `shell` agent's work into the gate.
- `docs/agents/todo.md`: the `shell` line is removed (`node` and `cli` stay).
- `docs/agents/contributing.md` (and AGENTS.md if it lists the dev commands) mentions `make lint-shell`.
- Every existing finding is fixed or suppressed (see Existing findings), so the baseline is zero.

## Solution
### Alternative solutions (decided)
- **ShellCheck from a pinned Docker image, not a host binary.** The project already runs its tests through Docker (`make tests-main` / `tests-bash32`), so Docker is a prerequisite anyway. A pinned image keeps local runs and CI on the same ShellCheck version. A host binary (Homebrew/apt) drifts between machines and the version would need pinning separately in CI.
- **A separate `lint-shell` job, not a step in `lint`.** `lint` runs in `cimg/python` with `working_directory: python` and has neither ShellCheck nor Docker. A separate machine-executor job reuses `make lint-shell` as-is (one command, local = CI) and fails independently of ruff.
- **The file list comes from `git ls-files`, not a glob.** macOS ships bash 3.2, which has no `globstar`, so `shell/**/*.sh` doesn't recurse. `git ls-files` also skips untracked or ignored files (e.g. worktrees under `.git/`).
- **Codacy's ShellCheck is kept.** It still annotates PRs, and running both is harmless. Changing `.codacy.yml` is out of scope.

### Existing findings
The baseline, from ShellCheck 0.11.0 with `-x`: 11 findings. How each is handled:

| Code | Where | Resolution |
|---|---|---|
| SC2207 | `bin/tingle:251-252` (`IFS=$'\n' arr=($(… \| sort))`) | Scoped `# shellcheck disable=SC2207` with a comment. The split is intentional and guarded by `set -f` and `IFS=$'\n'`, and `mapfile`/`readarray` don't exist in bash 3.2. |
| SC2207 | `completions/bash/commands.sh:21,49`, `completions/bash/tingle.sh:27` (`COMPREPLY=($(compgen …))`) | Scoped disable with a comment. This is the idiomatic completion form, and bash 3.2 has no `mapfile`. |
| SC2016 | `bin/tingle:96`, `install/module.sh:226,510`, `install/sources.sh:174` | Scoped disable with a comment. These are single-quoted jq programs where `$var` is jq syntax and must not expand. |
| SC2034 | `install/module.sh:771` (`long_help`) | Scoped disable with a comment. The `read` consumes the fourth NUL-terminated field to keep the stream in step, even though the value is unused. |
| SC1091 | `shell/linux/executor.sh:46` | Fix the directive to `# shellcheck source=SCRIPTDIR/docker_run.sh`, the convention the other files use. |

Fixes must stay bash 3.2 compatible: no `mapfile`, `readarray` or `${var,,}`. The `tests-bash32` lane must still pass.

### Testing strategy
- `make lint-shell` exits 0 on the branch. Temporarily seeding a finding (e.g. an unquoted `$var` in a `shell/` file, not committed) makes it exit non-zero and print the finding.
- `.claude/scripts/check_shell.sh` exits 0 and runs the same check.
- The new `lint-shell` CircleCI job is green on the PR. `tests-main` and `tests-bash32` still pass, which shows the suppressions and fixes didn't change behavior.
- No pytest test is added for the lint target itself.

### Out of scope
- The shell test harness (#382).
- Linting `node/` (eslint) or the `cli` check, the other `todo.md` items.
- Changing Codacy's configuration.

## Benefits
- Shell regressions are caught locally and in CI before Codacy comments on the PR, with the same pinned ShellCheck version everywhere.
- arcanum's `auto-fix-issue` runs `.claude/scripts/check_shell.sh`, so the `shell` agent's changes go through the gate automatically.
- A zero-finding baseline, so any new finding is a clear signal.
