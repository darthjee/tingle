# Shell Plan: module: `tingle module remove`

Main plan: [plan.md](plan.md)

## Shared contracts

This agent produces the whole surface in [plan.md → Shared contracts](plan.md#shared-contracts):
the usage and help lines, the `module_usage` line, the `short_help` text, every
message and exit code of `module-remove.md`, the `(commands: )` rendering for
an unreadable map, and the completion row. The guide agent copies these texts,
so do not change them without updating the plan.

## Steps

- [01 — Recovery reports what it cleaned](shell/01-recovery-reports-leftovers.md)
- [02 — `module_remove_main` in install/module.sh](shell/02-module-remove-main.md)
- [03 — CLI surface: main.sh, executor.sh, commands/shell.json](shell/03-cli-surface.md)
- [04 — Completion row](shell/04-completion.md)
- [05 — Tests in the shell harness](shell/05-tests.md)

## CI Checks

- `install/`, `shell/module/`, `python/tests/shell/`: `make tests-main` (CI job: `tests`) and
  `make tests-bash32` (CI job: `tests-bash32`).
- `python/`: `cd python && ruff check .` (CI job: `lint`).
- Run `shellcheck` on the changed shell files (the #396 history fixed
  shellcheck warnings in a follow-up commit, so run it up front).

## Notes

- Bash 3.2 compatible everywhere: no associative arrays, no `mapfile`, and the
  `${arr[@]+"${arr[@]}"}` idiom for possibly-empty arrays.
- `install/module.sh` must keep running with the caller's shell options unset
  (see the `executor.sh` header). Do not add `set -e`.
- Writability order is the spec's (root `test -w`, then the lock, then
  recovery, then `vendor/` and `commands/vendor/`), the same as `install`. A
  recovery-only deletion may precede a writability refusal. That is accepted
  (see the issue's "Edge cases").
