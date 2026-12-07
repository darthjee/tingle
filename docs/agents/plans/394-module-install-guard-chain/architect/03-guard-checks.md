# Check 0, the snapshot and checks 1 to 10

Implement the checks in the order and with the exact texts of `install-guard.md` *Guard chain* and *Check details*.

- **Check 0 (source location).** Refuse a source that is missing or is not a directory; a regular file gets the unzip hint. Also refuse a source whose resolved `pwd -P` path equals, is inside, or contains the install root. That covers a source inside `vendor/<name>/`, inside a `.tingle-new` leftover, or reached through a symlink into the root.
- **`module_snapshot <source_tree> <dest_dir>`.** Walk the tree once, and refuse special files (FIFO, socket, device) and unreadable entries. Then `cp -RP` into the private `mktemp -d` folder outside the install root. Nothing after check 0 reads the source again.
- **Checks 1 to 9**, all on the snapshot:
  - 1: the map, through `read_command_map`, with its refusals.
  - 2: `module.json` with a string `name`, the name pattern, and `command_name_is_valid` (hub verbs included).
  - 2a: `min_tingle_version` against the installed `tingle.json` version. Handle the `0.10.0` vs `0.9.0` trap. On an `unknown`, missing or corrupt `tingle.json`, warn and carry on.
  - 2b: `version` and `description` are strings when present.
  - 3: reserved module name, meaning a core command or a hub verb.
  - 4: already installed. This covers the map/folder table and the orphan halves. Symlinked halves are refused even with `--replace`.
  - 5: free command names. Count the core maps and every installed map, skipped or not (#390). Another name's orphan map counts too.
  - 6: `command_path_is_safe`.
  - 7: every referenced file is regular and executable.
  - 8: no symlink anywhere in the snapshot.
  - 9: no top-level `.tingle-*` entry, and no newline in any name.
- **Check 10 (writability).** Run `test -w` on the root, `vendor/` and `commands/vendor/`. When one of the folders is absent, test the parent that would create it instead. The root test runs **before** the lock, per *Where the lock is taken*.
- Make each check an internal function that prints its refusal and returns non-zero. The orchestrator (step 05) can then chain them and stop at the first failure.

## Files to Change
- `install/module.sh` — check 0, `module_snapshot`, checks 1 to 10.
