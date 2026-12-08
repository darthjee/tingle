# Shell Plan: module: sources implementation (default source and `tingle module source`)

Main plan: [plan.md](plan.md)

## Shared contracts

All of [plan.md → Shared contracts](plan.md#shared-contracts): `shell` produces every file, the CLI, the messages and the `install/sources.sh` API.

## Steps

- [01 — Repository files and ignore rules](shell/01-repository-files.md)
- [02 — `install/sources.sh` validation and resolution](shell/02-sources-library.md)
- [03 — `source list|add|remove` bodies](shell/03-source-subcommands.md)
- [04 — CLI dispatch, help and completion](shell/04-cli-and-completion.md)
- [05 — Release build generates `sources/default.json`](shell/05-release-build.md)
- [06 — Updater and release tests](shell/06-updater-release-tests.md)

## CI Checks
- `python/tests/shell`: `make test-shell` (or `cd python && pytest tests/shell`); CI jobs: the shell-harness jobs set up by #421 (both lanes).
- ShellCheck is out of scope (#420), but keep the existing `# shellcheck` directives consistent.

## Notes
- `install/sources.sh` must run, like `install/module.sh`, with the caller's shell options unset (no `set -euo pipefail`), and check every status itself.
- Keep `shell/module/main.sh` free of any `source` of `install/*`: usage errors are found before a library is sourced.
- The `source add` hint points at `tingle module refresh`, which only arrives with #401. This is normative in the spec, and the guide says so.
- No step touches the lock: `source add|remove` take none (see the issue).
- Tests that need install by name ("later installs print nothing", end-to-end `install --replace` ambiguity) are #401's. Do not add them here.
