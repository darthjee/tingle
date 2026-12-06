# Issue: module: loader

## Description
Implement the **loader** of the module design (parent #364): the core and vendor registries in `bin/tingle`, read by two loops with one map reader, the hidden `commands` verb (and its `--status` form), the `Modules:` help section, and completion asking the hub.

It is number 1 of 5 in the [merge order](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#merge-order) of the specs, right after the shell test harness (#421).

Normative text:

- feature spec: [`docs/agents/specs/module/loader.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/loader.md);
- shared contracts: [`docs/agents/specs/module/README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md);
- probes and decisions: [`docs/agents/specs/module/technical-checks.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/technical-checks.md).

If this description and the specs disagree, the specs win. The specs folder is temporary.

## Depends on
- #421 (shell test harness: the base harness under `python/tests/shell/`, its two CI lanes and fixtures). **Open**: implementation starts only once it is merged.
- Already resolved: #368 (specs), #382 (harness design), #388 (map reading edge cases), #390 (`commands --status`).

## Problem
`bin/tingle` registers only the core command maps, silently lets the first map win on a name collision, aborts on any unparsable map, and costs 24 `jq` processes per invocation. `completions/bash/tingle.sh` duplicates that loading logic. There is no place for module (vendor) commands, which every later module feature under #364 builds on.

## Expected Behavior
- The feature spec is implemented, and its whole [Tests](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/loader.md#tests) list is covered.
- This sub-issue documents and tests what it ships. It also owns this shared work:
  - `.gitignore` entries `/vendor/` and `/commands/vendor/` (a hand-placed vendor map is live from the loader on).
  - Updater and release tests: `tingle update`, `tingle update --check` and `scripts/release_cli.sh build` with hand-placed module files.
  - `docs/agents/folder-structure.md`: `commands/` and the vendor folders.
  - `docs/agents/architecture.md`: the registries, precedence, the `path` rule, the frozen `run` and `complete` contract, and completion asking the hub.
  - The minimum `jq` version (1.6 or newer) in `README.md` and `docs/guides/install.md`.
  - `README.md`: how a module declares its command map, and the reserved module names.

## Scope boundaries
- **One issue, one PR.** The specs deliberately ship one sub-issue per feature in a fixed merge order; the loader, the `commands` verb, help and completion are not split further. The completion change depends on `tingle commands`, and the help and `--status` output depend on the registries, so a split would only add ordering between PRs.
- To keep the PR reviewable, commits follow this order: (1) reader and registries (`read_command_map`, `append_command`, `register_core_map`, `register_vendor_map`, name/path checks); (2) `commands` and `commands --status`; (3) `Modules:` help section and "command not found" layout; (4) completion asks the hub; (5) shared work (`.gitignore`, updater/release tests, docs).
- New top-level folder `vendor/` (git-ignored, holds installed module trees; `commands/vendor/` sits under the existing `commands/`): owned by `architect`, as a cross-cutting root folder. Its code is not part of the repository; only its rules are (`.gitignore`, the loader's `path` checks, the docs).
- In scope: hand-placed vendor maps under `commands/vendor/` and module trees under `vendor/`. Nothing installs them yet; that is `tingle module install`.

## Alternative solutions
Not reopened here. The specs already record the alternatives and why they were rejected (associative arrays vs. parallel arrays for bash 3.2, raising the `jq` minimum to 1.8.2, completion keeping its own loader, the harness runner). Any new alternative found while implementing goes back to the spec, not into this issue.

## Edge cases
Covered by the spec's [Edge cases](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/loader.md#edge-cases) and test list (invalid/colliding/reserved maps, `path` confinement, control characters and NUL, glob and newline characters in file names, locale-dependent sort and `[a-z]`, `set -u` with empty arrays on bash 3.2). No additions. Edge cases found during implementation are added to the spec as well as to the tests.

## Backward compatibility
- With no `commands/vendor/`: the command list, its order and `--help` stay byte-for-byte the same, and the three released core maps produce the same output as with the previous reader. Both are tests in the spec.
- Intended behaviour change: the stricter reader turns a core map with trailing garbage, several JSON documents or a top-level array into exit 1 (spec D5). The released core maps are unaffected.
- `completions/bash/tingle.sh` now calls `tingle commands` instead of loading maps itself. Hub and completion ship in the same release zip, so no version skew is supported or tested.
- The `run` and `complete` contract for vendor commands is frozen from this issue on. Later features must not change it.

## Testing strategy
- All tests are black-box pytest tests in the shell test harness (`python/tests/shell/`, from #421), on both CI lanes: Debian/bash 5 (main lane) and Alpine/bash 3.2.57 (bash 3.2 lane).
- **`jq` matrix (1.6, 1.7.1, 1.8.1, 1.8.2).** The specs say the matrix "must run before the loader ships", and the harness spec says CI lanes ship only `jq` 1.7 or newer. The two are reconciled like this: CI runs the lanes as they are. Before the PR is marked ready, the reader rows and map-reading edge cases also run once against each `jq` binary in the matrix, with bash 3.2 and 5.2, including `index([$c])` on arrays with `jq` 1.6. The results (versions, platform, pass/fail per row) go into the R matrix table in `technical-checks.md`. Adding `jq` versions to CI is not in scope.
- **D3** (upper-case and accented names under a UTF-8 locale on bash 3.2) reproduces only on macOS. It is checked by hand on a Mac and recorded in `technical-checks.md`, as the harness spec says. The test itself stays in the suite, where it passes trivially on Linux.
- Process count: a `jq` shim on `PATH` logs each call. One `jq` per map is asserted.

## Performance & security considerations
- **Performance:** each map costs at most one `jq` process (24 down to 3 for the released maps; the NUL check adds none). Completion now starts the hub on each level-one completion: one `bash` and one `jq` per map, which is acceptable. No caching.
- **Security:** vendor maps are untrusted input. The `path` rule (relative, no `..` or `//`, inside the module's own `vendor/<name>/` folder) skips the whole map on any violation. File names are checked against `module_name_is_valid` before use, with `set -f` around the sort and `?` in place of control characters in warnings. Help text control characters become `?`. A vendor map can never shadow a core command or the reserved verbs (`help`, `resolve`, `commands`). The loader never reads or hashes the integrity record. Hand-placed vendor code runs with the user's privileges by design: the loader confines paths, it does not sandbox.

## Out of scope
- The other module features, each of which has its own sub-issue under #364.
- Answering open questions, each of which is tracked by its own issue under #364.
- Running the `jq` version matrix in CI.

Responsible agent: `cli` (lead: `bin/tingle`), with `shell` (tests under `python/tests/shell/`, which the harness spec assigns to it), `architect` (completion script, `.gitignore`, `README.md`, release tooling), `guide` (`docs/guides/install.md`) and `product-owner` (`docs/agents/`, including the matrix and D3 results in `technical-checks.md`).
