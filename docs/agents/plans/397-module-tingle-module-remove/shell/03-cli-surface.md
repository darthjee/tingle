# CLI surface: main.sh, executor.sh, commands/shell.json

**`shell/module/main.sh`:**

- Add `remove_usage`/`remove_help` with the exact texts from the plan's Shared
  contracts. Add the `remove` line to `module_usage`, between `list` and the
  blank line. Add `remove_error` (prefix `tingle module remove: `, then
  `remove_usage` on stderr, then exit 2).
- Add `run_remove`, modelled on `run_install`:
  - first pass: `--help` before `--` prints `remove_help` and exits 0;
  - second pass: `--check` and `--force` set flags (repeats are harmless),
    `--` ends options, and any other `--*`/`-?*` before `--` is `unknown option
    '<x>'`. Positionals are collected.
  - no positional: `missing <name>`. A second positional: `unexpected argument
    '<second>'`.
  - `exec "$SCRIPT_DIR/executor.sh" remove "$check" "$force" "$name"`. The name
    is passed raw: `remove -- --x` reaches `module_remove_main`, which refuses
    it as an invalid name (exit 1).
- Add `remove)` to `run_module`'s case, and update the header comment (usage
  and subcommands).

**`shell/module/executor.sh`:** accept `remove <check> <force> <name>` (exactly
4 args). Source `install/module.sh`, then set `MODULE_DRY_RUN`/`MODULE_FORCE`
after sourcing (leaving `MODULE_REPLACE` empty), and call `module_remove_main
"$INSTALL_ROOT" "$name"`. Keep the internal-error exit 2 for any other shape.
Update the header.

**`commands/shell.json`** (the `module` entry): set `short_help` to `Install,
list and remove modules (extra commands) of tingle.`. In `long_help`, add the
usage line `    tingle module remove [--check] [--force] <name>` and a short
paragraph saying that `remove` deletes the map and then the folder, cleans the
leftovers of the name, refuses local edits unless `--force` is given,
`--check` is a dry run, and nothing prompts. Add the two flags to the Options
block, noting that `--force` now applies to `--replace` **or** `remove`.

## Files to Change
- `shell/module/main.sh`: the usage/help texts, `remove_error`, `run_remove`,
  the dispatch and the header.
- `shell/module/executor.sh`: the `remove` dispatch and the header.
- `commands/shell.json`: `short_help` and `long_help` of `module`.
