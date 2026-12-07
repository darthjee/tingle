# Issue: module: `tingle module remove`

## Description
Implement **`tingle module remove`** (parent #364): removing a module, map first, including orphan halves.

It is number 5 of 5 in the merge order of the specs.

Normative text:

- feature spec: [`docs/agents/specs/module/module-remove.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/module-remove.md);
- shared contracts: [`docs/agents/specs/module/README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md);
- the implementation contract of `module_remove_main`, the lock, recovery and drift guard: [`docs/agents/specs/module/install-guard.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/install-guard.md).

If this description and the specs disagree, the specs win. The specs landed with #368 and live on `main`. The specs folder is temporary.

### Depends on

All resolved:

- #382 (shell test harness)
- #381 (the `tingle module` surface)
- #390 (`list`/`remove` consistency)
- #389 (CLI surface details)
- #396 (`tingle module list`): the previous sub-issue in the merge order

## Expected Behavior
- `tingle module remove [--check] [--force] <name>` behaves as the feature spec says. Every row of its edge-case, messages and exit-code tables holds, and its test list is covered.
- `tingle module --help`, `remove --help`, completion, `tingle module`'s `short_help`/`long_help` and the guides index all list `remove`.
- `docs/guides/module.md` documents `remove`, and no longer says that `remove` is unavailable.

### Out of scope
- The other module features, each of which has its own sub-issue under #364.
- Answering open questions, each of which is tracked by its own issue under #364.
- The items listed as out of scope under *Scope boundaries* below.

## Solution

### Scope boundaries

Follow the layout #395 (`install`) and #396 (`list`) shipped:

- **`install/module.sh`**: add `module_remove_main <install_root> <name>`, which reads `MODULE_FORCE` and `MODULE_DRY_RUN`. Reuse the existing helpers rather than duplicating them: `module_name_is_valid`, `module_check_root_writable`, the lock, `module_recover` (and its `--dry-run`), `module_check_vendor_writable`, `module_set_paths`, `module_present`, `module_rehash`, `module_rm_tree`, `module_refuse`, `module_warn` and `module_sanitize`.
- **`shell/module/main.sh`**: `remove_usage`/`remove_help`, the `remove` line in `module_usage`, parsing of `--check`, `--force`, `--` and `<name>`, the usage errors (exit 2) and `--help`. `main.sh` still never sources `install/module.sh`.
- **`shell/module/executor.sh`**: dispatch `remove`, then source `install/module.sh` and call `module_remove_main`.
- **`shell/module/completion.sh`**: add `remove` to `SUBCOMMANDS` and add a `complete_remove` row (`--check` and `--force`, each not repeated, then valid names from `commands/vendor/*.json` and `vendor/*/`).
- **`commands/shell.json`**: update `short_help` to "Install, list and remove modules (extra commands) of tingle." and add the `remove` usage line and a short paragraph to `long_help`.
- **`docs/guides/module.md`**: add a `remove` section covering usage, flags, the drift guard, orphan halves, leftovers, symlinks, `--check`, messages and exit codes, plus "Switching a module off". Replace the now-stale text at the collision row, *"`tingle module remove` is not available yet: delete … by hand"*, with a pointer to `tingle module remove <other module>`. Reread every other `remove` mention in the guide (the `list` findings and remedies) so it matches what ships.
- **`docs/guides/README.md`**: change the `module` line to the new `short_help`.

Explicitly out of scope:

- Removing Docker images (#410).
- `enable`/`disable` (#380).
- A `clean` or `prune` command.
- A `remove --unmanaged` option.
- A dev-link (follow-symlink) workflow.
- `tingle module check` (the integrity check).
- New `examples/` walkthroughs: the earlier module issues shipped none.

Responsible agents: `shell` (`install/module.sh`, `shell/module/`, `python/tests/shell/`), `architect` (`commands/shell.json`) and `guide` (`docs/guides/`).

### Alternative solutions

The specs already settle these, and they are not reopened here: no prompt and the drift guard plus `--force` (rather than `rm` semantics or a y/N prompt), the rename to `.tingle-trash` before deleting, the recovery step cleaning leftovers (no new command), unlinking symlinks rather than refusing or following them, and keeping the invalid-name refusal final.

### Edge cases

The spec's edge-case table is normative. Decisions on the points it leaves open:

- **Absent `vendor/` or `commands/vendor/`** (no module ever installed): `module_check_vendor_writable` already falls back to the parent folder. The run passes the writability step and ends with `<name> is not installed`, exit 1. It never reports that a missing folder is "not writable".
- **Recovery before the writability check:** the spec's order (lock, then recovery, then the `vendor/` and `commands/vendor/` writability test) matches `install`. When `vendor/` is writable but `commands/vendor/` is not, the recovery step may already have deleted leftovers of the name before the writability refusal. This is accepted, for consistency with `install`. For `remove`, "nothing deleted" on a refusal means that neither half of the module was touched. Recovery-only deletions, which are always safe, may already have happened.
- **`list` running concurrently:** `list` takes no lock and is read-only. It may report a transient state (an orphan folder, or a `.tingle-trash`) during a `remove`. This is accepted; nothing is added.
- **A module command that removes its own module:** the folder is renamed and then deleted while the script may still be running. Accepted: an open file descriptor keeps working, and nothing guards against it.

### Backward compatibility

The change only adds behaviour: a new subcommand, no change to any file format, map, integrity record or lock. Text that already points users to `tingle module remove` (the `list` remedies in `shell/module/list.sh` and the `list` section of the guide) becomes true with this issue. Check each remedy against what `remove` really does for that state (orphan map or folder, symlink, interrupted install or replacement, skipped map). The only user-visible text that becomes wrong is the "not available yet" note in the guide, which is replaced (see Scope boundaries).

### Testing strategy

Follow the #395/#396 precedent in the shell test harness (#382/#421):

- A new `python/tests/shell/test_module_remove.py` covers the spec's test list item by item.
- Extend `test_module_cli.py` with the `remove` usage errors, `--help` and `remove -- --x`, and `test_module_completion.py` with the `remove` completion row.
- Inject failures at steps 2 and 3 with `fake_command` `PATH` shims of `mv` and `rm`. Writability tests use the existing `non_root` fixture.
- Every test runs on both lanes: Debian with bash 5 and GNU tools, and Alpine with bash 3.2 and busybox. That covers the symlink sentinel tests the spec requires on both. Exact message texts are asserted, as with `list`.
- The `--check` tests compare a snapshot of the tree before and after, to assert it is byte-identical.

### Performance & security considerations

Nothing beyond the spec, and the existing helpers enforce it:

- The name is validated before it reaches any path.
- `module_rm_tree` uses `rm -rf -- <path>` with no trailing slash and never follows a symlink. `module_dirs_owner_writable` uses `find` without `-L`.
- The drift guard reads nothing outside `vendor/<name>/` (`module_record_path_is_safe`).
- Every printed path or pid goes through `module_sanitize`.
- Removal is O(size of the module), and there are no new performance concerns.

### Size

The work stays a single issue, not split. #396 (`list`) shipped a feature of the same size (about 2k lines, most of it tests) in one PR, and the parts of `remove` (core removal, leftovers, symlinks, `--check`, CLI and completion) share one function and one test file.
