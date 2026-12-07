# Completion row

In `shell/module/completion.sh`:

- `SUBCOMMANDS="install list remove"` (it must match `run_module`).
- Add `complete_remove <committed words after remove…>`:
  - return nothing after `--`;
  - offer `--check` and `--force`, unless already committed;
  - once a positional (non-flag) word has been committed, offer nothing more
    (`remove` takes one name);
  - otherwise also offer the module names: the basenames of
    `<root>/commands/vendor/*.json` (with `.json` stripped) and of
    `<root>/vendor/*/`, kept only when they pass the module-name pattern.
    Dedupe them and sort with `LC_ALL=C`. Missing folders give no names. The
    root is two levels above the script (`cd "$SCRIPT_DIR/../.." && pwd -P`),
    as in `executor.sh`.
- `completion.sh` must not source `install/module.sh` (it reads no file
  today). Copy `module_name_is_valid` locally, with a comment that it must stay
  equal to the copies in `bin/tingle` and `install/module.sh`. If the interface
  test that compares copies can easily include it, add this copy to that test.
- Update the header comment: `remove` now offers flags and names. Reading
  directory names is the only file access, with no jq and no lock.

## Files to Change
- `shell/module/completion.sh`: `SUBCOMMANDS`, `complete_remove`, the local
  name check and the header.
