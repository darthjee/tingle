# Issue: module: `tingle module list`

## Description
Implement **`tingle module list`** (parent #364): the installed modules, their commands, origin and recorded version, and the inconsistencies it flags. It is read-only and shows no `module.json` metadata.

It is number 4 of 5 in the merge order of the specs.

Normative text:

- feature spec: [`docs/agents/specs/module/module-list.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/module-list.md);
- shared contracts: [`docs/agents/specs/module/README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md).

If this description and the specs disagree, the specs win. The specs folder is temporary (removed by #398).

### Depends on
All resolved, so this issue is unblocked:
- #421 / #382 (shell test harness)
- #381 (the `tingle module` surface)
- #378 (module version visibility)
- #391 (Metadata)
- #390 (`list`/`remove` consistency)
- #389 (CLI surface details)
- #393 (loader, which provides `commands --status`)
- #395 (`tingle module install`): the previous sub-issue in the merge order. It ships the integrity record, so "Missing integrity record" is reported as a real finding. The spec's softened "integrity unknown" fallback does not apply.

### Scope
In scope:
- `shell/module/main.sh`: the `list` subcommand. That covers parsing, `list --help`, usage errors (`unexpected argument`, `unknown option`, exit 2), and the `list` line in `module_usage`.
- `shell/module/completion.sh`: `list` offered at the first level, and nothing suggested after it.
- `shell/module/executor.sh`: a `list` branch.
- The `list` implementation itself (see Implementation shape). It covers the output format, the empty-registry message, `Other findings:`, every finding of the spec's table, the skipped-map remedy table, and exit codes 0, 1 and 2.
- **The compatibility findings** (`Requires newer tingle` and `Invalid min_tingle_version`). They are in `module-list.md`'s findings, edge cases and tests, and the specs win, so they ship here. #424's "`tingle module list`: new findings" bullet is therefore covered by this issue. #424 keeps the install guard, `show` and the guide parts.
- **The "Index changed for an installed version" finding**, built against the cache format already specified in `catalog.md` (`sources/cache/<source>.json`). #401 (catalog) is still open, so no real producer of that cache exists yet. The finding is tested with hand-written cache fixtures, and it is silent when `sources/cache/` is absent.
- `docs/guides/module.md`: a `list` section.

Out of scope:
- `tingle module remove` (#397), `check` (#414), `show` (#415) and the catalog (#401).
- `--json` output (deferred in the specs).
- Re-hashing files, which belongs to `check`. Taking the lock, and any recovery or cleanup: `list` is strictly read-only.
- Any change to install behaviour. Helpers in `install/module.sh` may be reused, but not altered in a way that changes `install`.

## Expected Behavior
- The feature spec is implemented, and its test list is covered.
- This sub-issue documents and tests what it ships. It also owns this shared work:
  - Extend `docs/guides/module.md` with `list`.

### Testing strategy
- A new `python/tests/shell/test_module_list.py` runs in both harness lanes (bash 5 and bash 3.2). It uses the existing fixtures in `python/tests/shell/support/modules.py` (`make_module`, `write_record`, `integrity_record`, `write_map`) and `run_tingle`.
- It covers every bullet of the spec's Tests section, including:
  - the loader-prefix test: one fixture per row of the warning-text table, asserting that `list`'s reason equals the `commands --status` reason byte for byte, and that each reason's prefix is a key of the skipped-map remedy table;
  - the remedy test: every remedy except "remove it by hand" names a module name accepted by `module_name_is_valid` (the name pattern `remove` will enforce). `remove` merges after this issue, so the end-to-end assertion that `remove` actually accepts each remedy is added by #397.
- Usage, help and exit-code tests extend `test_module_cli.py`. The completion row extends `test_module_completion.py`.

## Solution
### Implementation shape
Several alternatives were considered. The chosen option is:
- **A new `shell/module/list.sh`**, called by `executor.sh list`, which sources `install/module.sh` only for its shared helpers. The helpers are `module_name_is_valid`, `module_sanitize`, `module_installed_version`, `module_version_is_plain`, `MODULE_JSON_PROGRAM` (the one-`jq` `module.json` read, which already computes the `min_tingle_version` state and "above" comparison), and `module_record_path_is_safe` for the record shape.
  - Rejected: adding `module_list_main` to `install/module.sh`. That file is already more than 1400 lines and is the write/guard library. `list` is read-only and should not grow it.
  - Rejected: re-implementing the name pattern, the version comparison or the sanitizer in `list.sh`. Duplicated policy drifts.
- **The registered commands and skip reasons come only from `"$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null`**, read with `IFS=<TAB> read`. `list` never parses `commands/vendor/*.json` itself.
- The staging-form/name classifier (`.<name>.tingle-{new,old,trash}`, `.<name>.json.tingle-new`) lives in `list.sh` for now. `remove` (#397) may lift it into `install/module.sh` if it needs the same classification.

### Edge cases
The spec's Edge cases table is complete for behaviour. Implementation-level additions:
- **bash 3.2** (the `tests-bash32` lane: Alpine, bash 3.2.57, busybox). That rules out associative arrays, `mapfile`/`readarray` and `${var,,}`. Use parallel arrays as the hub does, and sort with `LC_ALL=C sort`, which is busybox-compatible.
- **Sorting**: module blocks are sorted by name, and the commands inside a block by command name. `Other findings:` follows a stable, deterministic order (by path) so the tests can match the output exactly.
- **Every untrusted string is sanitized before it is printed.** That covers names, paths, reasons from `--status`, `short_help` and record values, so control characters and C1 bytes become `?`.
- **`-L` is tested before `-d`/`-f`** on `vendor/<name>` and `commands/vendor/<name>.json`, and nothing is read through a link.
- **The tingle root is resolved the same way as for `install`** (`pwd -P` two levels above `shell/module/`).

### Backward compatibility
- The subcommand is new, so no existing behaviour changes except the `tingle module --help` text (a new `list` line) and first-level completion (`list` is offered). The existing tests that snapshot either one (`test_module_cli.py`, `test_module_completion.py`) are updated in this issue.
- `install/module.sh` is only read from, through sourcing. If a helper has to be split out for reuse, the install tests must stay green unchanged.

### Performance & security
- Cost: one `commands --status` call, at most one `jq` per `module.json`, one per integrity record, and one per source cache file, each cache read once and not once per module. Nothing is re-hashed, and no network is used.
- `list` is read-only and lock-free. It never follows a symlink under `vendor/` or `commands/vendor/`, never echoes a raw `min_tingle_version` value (it uses `jq -c` and then sanitizes it), and never uses `module.json`'s self-declared `source`/`version` as the origin or version.

Responsible agent: `shell` (`shell/module/`, `python/tests/shell/`), with `guide` (`docs/guides/`).
