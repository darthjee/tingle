# Shell Plan: module: `tingle module install`

Main plan: [plan.md](plan.md)

## Shared contracts

- You produce `shell/module/main.sh`, `shell/module/executor.sh` and `shell/module/completion.sh` with the exact roles in [plan.md → Command layout](plan.md#command-layout): `main.sh` parses and validates, then runs `exec executor.sh install <check> <replace> <force> <dir>`, and the executor sources `install/module.sh` and calls `module_install_main`.
- You rely on the coordinator adding the `module` entry to `commands/shell.json` (`path` `shell/module/main.sh`). Your end-to-end tests run through the hub and need it.
- You rely on `install/module.sh` (#394) as it is. Do not change it. If a test shows that it needs a change, keep that change minimal and note it in the PR.
- Only `install` is a known subcommand in this version.

## Steps

- [01 — Command skeleton and install parser](shell/01-command-skeleton-and-parser.md)
- [02 — Executor](shell/02-executor.md)
- [03 — Completion](shell/03-completion.md)
- [04 — CLI and completion tests](shell/04-cli-and-completion-tests.md)
- [05 — End-to-end install tests](shell/05-end-to-end-install-tests.md)

## CI Checks

- `python/tests/shell/`: `make tests` runs both lanes: `make tests-main` (Debian, bash 5) and `make tests-bash32` (Alpine, bash 3.2). CI job: `tests` (steps "Tests" and "Tests (bash 3.2)").
- Lint: the CI job `lint` (`.circleci/config.yml`) runs on the Python test code.

## Notes

- Everything must stay bash 3.2 compatible: no associative arrays, no `mapfile`, no `${var,,}`, and take care with empty arrays under `set -u` (use the `${arr[@]+"${arr[@]}"}` idiom).
- `module_install_main` already prints the trust notice and the success lines (`Installed …`, `Replaced …`, `Would install …`, `Would replace …`), and owns the trap and the lock. The executor must not print anything of its own.
- Adding `module` as a core command changes the derived core-name sets. Tests that derive them at runtime (`core_command_names`) need no change, but check `test_completion.py`, `test_loader_surface.py` and any test that hard-codes the core list or the `tingle --help` output, and update them.
- `tests/shell/support/install.py` already holds the `install` texts (`msg`, `notice`, `installed_line`). Reuse it and extend it with the usage texts.
