# Issue: module: install guard chain

## Description
Implement the **install guard chain** of the module design (parent #364): `install/module.sh`, with the checks that run before a module is installed and the procedure that writes it.

It is number 2 of 5 in the merge order of the specs, after the loader (#393) and before `tingle module install` (#395).

Normative text:

- feature spec: [`docs/agents/specs/module/install-guard.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/install-guard.md);
- shared contracts: [`docs/agents/specs/module/README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md).

If this description and the specs disagree, the specs win. The specs folder is temporary.

### Depends on
All resolved; implementation can start.

- #421 (shell test harness, the implementation of #382)
- #385 (install source and the meaning of "installed")
- #386 (write-procedure robustness)
- #387 (`install/module.sh` interface)
- #388 (map reading edge cases): the shared map reader
- #389 (CLI surface details): hub verbs as module names, exit codes
- #390 (`list`/`remove` consistency): names claimed by skipped maps
- #391 (metadata): `module.json` validated at install (check 2b)
- #393 (loader): the previous sub-issue in the merge order
- #373 (runtime dependencies): the whole module tree, including any venv or `node_modules`, lives in `vendor/<name>/` and is staged, replaced and removed as one unit.

## Problem
The module design (#364) needs one implementation of the checks that guard a module install and of the procedure that writes it, so every `tingle module` subcommand shares them. The loader (#393) can already read hand-placed modules, but nothing installs one safely yet.

## Expected Behavior
- The feature spec is implemented, and its test list (section *Tests* of `install-guard.md`) is covered.
- `install/module.sh` is a new sourced helper library next to `install/manifest.sh` and `install/update.sh`. It runs on bash 3.2, sets no shell options and runs nothing when sourced. It reuses `tingle_sha256` from `install/manifest.sh`.
- No user-visible change ships: nothing calls `install/module.sh` until `tingle module install` (#395). The tests reach it through the harness's `call_fn`. `install/installer.sh` and its helper list do not change. A release test checks that the file is in the zip (the `install/` folder is already in the allowlist).
- This sub-issue documents and tests what it ships. It also owns this shared work (from the *Shared work* and *Who builds what* tables of the specs README):
  - `docs/agents/folder-structure.md`: `install/` and `install/module.sh`;
  - harness fixtures: the non-root guarantee, with permission tests that fail loudly when run as root;
  - harness fixtures: the `mv`/`cp`/`rm` rules (fail, or send TERM to their parent, on matching arguments).

## Solution
- **Scope.** The spec's *Scope* section draws the line: this issue ships the library (interface, guard chain with checks 0 to 9 plus 2a and 2b, lock, recovery step, write procedure with rollback, integrity record, replacement with the drift guard and `--force`, and the `--check` dry run). The `tingle module` command, `commands/shell.json` entry, `shell/module/` and `docs/guides/module.md` belong to #395. `module_remove_main` is part of the same interface, but it is added by `tingle module remove` (#397), whose behaviour and tests are in `module-remove.md`. This issue builds the shared steps it reuses: the lock, `module_recover` and `module_rehash`.
- **Alternatives.** Already settled in the spec (*Interface alternatives considered* and *Alternatives to the overall approach*). Nothing to reopen.
- **Edge cases.** Covered by the spec's *Edge cases* section and the #385 and #390 test rows. Nothing to add.
- **Duplicated name checks and map reader.** As the specs require, `install/module.sh` holds byte-identical copies of `module_name_is_valid`, `command_name_is_valid`, `command_path_is_safe`, `JQ_MAP_PROGRAM` and `read_command_map` from `bin/tingle` (#393). A test asserts that the copies are byte-identical. There is no shared library (`architecture.md`).
- **The `jq` and bash matrix.** CI runs the two existing lanes (Debian with bash 5, and Alpine with bash 3.2). Following #393's precedent, the implementer also runs the new test files once on each of `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2 in both lanes, plus native macOS, and records the result as a new section in `docs/agents/specs/module/technical-checks.md`, like *L1: loader tests on each `jq`*. Per-version `jq` lanes are not added to CI.
- **Performance and security.** These are spec-defined: the lock, symlink refusal, overlap refusal (check 0), the private snapshot, the drift guard and the integrity record. There is no separate performance requirement beyond one `jq` process per map read, as in the loader.
- **Size.** It stays one issue and one PR, as the merge order sets out ("one per feature") and as #393 did. The orchestrator `module_install_main` can't be shipped without the checks and the write procedure it sequences. The plan should stage the work in reviewable commits: interface and copies, then guard checks, then lock and recovery, then the write procedure and integrity record, then replacement, drift and dry run, then docs.

### Out of scope
- The other module features, each with its own sub-issue under #364 (`tingle module install` #395, `list` #396, `remove` #397, catalog #401).
- `docs/guides/module.md` and `docs/agents/architecture.md` trust model (#395).

Responsible agents: `architect` (`install/module.sh`, per `AGENTS.md`), `shell` (`python/tests/shell/` tests and fixtures), `product-owner` (`docs/agents/folder-structure.md`, `technical-checks.md`).
