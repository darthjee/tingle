# Shell Plan: update: remove old core Docker image tags after tingle update

Main plan: [plan.md](plan.md)

## Shared contracts

The shell agent produces everything in [plan.md#shared-contracts](plan.md#shared-contracts): `install/docker.sh`, `install/core_images.sh`, the `--prune-images` parsing and `TINGLE_UPDATE_PRUNE_IMAGES` handoff in `shell/update/executor.sh`, `shell/update/after_pull.sh`, and the `update` completion. Owner note: `install/*.sh` has no named owner in the agent files; the architect assigns them to `shell` for this issue (as #410/#420 did in practice).

## Steps

- [01 — Extract Docker helpers into install/docker.sh](shell/01-extract-docker-helpers.md)
- [02 — Core image selection and pruning (install/core_images.sh)](shell/02-core-images.md)
- [03 — Executor: flag, preflight, min version, up-to-date and --check paths](shell/03-executor-flag.md)
- [04 — Run the prune after a successful update (web and git)](shell/04-post-update-prune.md)
- [05 — Bash completion for tingle update](shell/05-completion.md)
- [06 — Tests](shell/06-tests.md)

## CI Checks
- `install/`, `shell/`: `make lint-shell` (CI job: `lint-shell`)
- `python/tests/`: `make tests-main` (CI job: `tests`), `make tests-bash32` (CI job: `tests-bash32`)
- Python test code: `ruff check .` (CI job: `lint`)

## Notes
- #410 behaviour must stay byte-identical: every existing `test_module_prune_images.py` test must pass unchanged after step 01.
- `module.sh` runs without `set -e`, but `executor.sh` and `installer.sh` run with `set -euo pipefail`. The new helpers must not trip `-e`/`-u` (use explicit `|| status=$?` patterns and initialise every variable).
- `support/signing.py build_zip` keeps `shell/linux/VERSION` at 1.0.0 in every test release. Tests that need a distinct installed core tag must rewrite it per published version.
