# Shell Plan: module: local catalog, refresh and install by name

Main plan: [plan.md](plan.md)

## Shared contracts

The `shell` work produces everything in [plan.md → Shared contracts](plan.md#shared-contracts).

It relies on #467 (merged first) providing, under the `shell` agent's `sources/` scope:
- the source file reader;
- the index validation routine (all-or-nothing, 1 MiB cap, version grammar, `sha256`, duplicate names, unknown `format`);
- the ambiguous-name resolution routine;
- `tingle module source remove`.

Use the function names and file locations that #467 actually ships. If #467 left the validation or resolution inline in its own subcommand, extract it into a shared sourced file first (step 02) rather than duplicating it.

## Steps

- [01 — Argument surface: `refresh` and install by name](shell/01-argument-surface.md)
- [02 — Catalog: refresh, cache storage and reading](shell/02-catalog.md)
- [03 — Fetch step and guard-chain hand-off](shell/03-fetch-step.md)
- [04 — Ignore rule, `source remove` and completion](shell/04-ignore-remove-completion.md)
- [05 — Tests](shell/05-tests.md)

## CI Checks
- `python/` (shell tests, main lane): `make tests-main` (CI job: `tests`)
- `python/` (shell tests, bash 3.2 lane): `make tests-bash32` (CI job: `tests-bash32`). All new shell code must run on bash 3.2 and busybox: no associative arrays, no `mapfile`, no `${var,,}`.
- `python/`: `ruff check .` (CI job: `lint`), for the new test files.

## Notes
- Normative text: `docs/agents/specs/module/catalog.md` (Install argument, Catalog, Fetch step contract, Edge cases, Trust and hardening, Tests).
- The fetch step, check 0 and the snapshot run **outside** the install lock. Keep the lock where `module_install_main` already takes it.
- `install/module.sh` already has the hooks this work needs:
  - `MODULE_ORIGIN`, `MODULE_ORIGIN_VERSION` and `MODULE_ORIGIN_SHA256`, which feed the integrity record and the success line;
  - suppression of the trust notice when the origin is not `path`;
  - `MODULE_CLEANUP_PATHS`, emptied by the orchestrator's EXIT trap.

  Extend them; do not fork the pipeline.
- Never `eval` index values. Validate every module and source name against the name pattern before using it in a path, and every URL against `^https://` before passing it to `curl`.
