# Plan: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

Issue: [420-lint-run-shellcheck-on-bin-install-shell-and-scripts-locally-and-in-ci.md](../../issues/420-lint-run-shellcheck-on-bin-install-shell-and-scripts-locally-and-in-ci.md)

## Overview
Add a `make lint-shell` target that runs a pinned ShellCheck (`koalaman/shellcheck:v0.11.0`) Docker image on every tracked shell file. Gate CircleCI on it with a new `lint-shell` job, and expose it to arcanum through `.claude/scripts/check_shell.sh`. Project settings live in a root `.shellcheckrc`. The 11 existing findings are suppressed per line with a reason, or fixed (SC1091), so the baseline is zero. Everything stays bash 3.2 compatible.

## Agents involved

- [architect](architect.md): `.shellcheckrc`, Makefile, CircleCI, `.claude/scripts/check_shell.sh`, and the findings in root-level files (`install/module.sh`, `completions/bash/`)
- [shell](shell.md): the findings in `shell/` and `install/sources.sh`
- [cli](cli.md): the findings in `bin/tingle`
- [product-owner](product-owner.md): `docs/agents/todo.md` and `docs/agents/contributing.md`

## Shared contracts

- **Command:** `make lint-shell`, run from the repository root. It exits 0 when there are no findings and non-zero on any finding (default severity `style`). It needs Docker and git on the host.
- **File set:** `git ls-files '*.sh' '*.bash'` plus `bin/tingle`. Every tracked shell file is linted, including `.claude/scripts/check_shell.sh` itself.
- **`.shellcheckrc`** at the repository root:
  ```
  external-sources=true
  source-path=SCRIPTDIR
  ```
  There is no project-wide `disable=`.
- **Suppression format:** a line directive directly above the offending command, with the reason on the same line, matching the existing style in `install/lock.sh`:
  `# shellcheck disable=SC2207  # <why it is safe here>`
- **bash 3.2:** no `mapfile`, `readarray`, `${var,,}` or `globstar` in any fix.
- **Verification:** each agent runs `make lint-shell` (once the architect's Makefile step lands), or `shellcheck <file>` with ShellCheck 0.11.0 on its own files, and expects no findings in them.
