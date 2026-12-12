# Architect Plan: lint: run ShellCheck on bin/, install/, shell/ and scripts/ locally and in CI

Main plan: [plan.md](plan.md)

## Shared contracts

- Produces `make lint-shell` and the root `.shellcheckrc` (`external-sources=true`, `source-path=SCRIPTDIR`, no `disable=`) that every other agent verifies against.
- Lints `git ls-files '*.sh' '*.bash'` plus `bin/tingle` with `koalaman/shellcheck:v0.11.0`.
- Suppression format: `# shellcheck disable=SCxxxx  # <reason>` on the line above the command.
- No bash-4-only constructs.

## Steps

- [01 — Add .shellcheckrc and the make lint-shell target](architect/01-shellcheckrc-and-make-target.md)
- [02 — Add the lint-shell CircleCI job](architect/02-circleci-job.md)
- [03 — Add .claude/scripts/check_shell.sh](architect/03-check-shell-script.md)
- [04 — Handle the findings in install/module.sh and completions/bash/](architect/04-root-level-findings.md)

## CI Checks
- shell files: `make lint-shell` (CI job: `lint-shell`, new)
- behaviour unchanged: `make tests-main` (CI job: `tests`) and `make tests-bash32` (CI job: `tests-bash32`)

## Notes
- The `koalaman/shellcheck` image's entrypoint is `shellcheck` and its working directory is `/mnt`, so mount the repository there and pass relative paths. ShellCheck reads `.shellcheckrc` from the file's directory upwards, so the root rc is picked up.
- `make lint-shell` only reads files, so the container doesn't need `--user`.
- Seed a temporary finding (not committed) to confirm the target exits non-zero.
