# `module_remove_main` in install/module.sh

Add the public orchestrator `module_remove_main <install_root> <name>`,
reading `MODULE_FORCE` and `MODULE_DRY_RUN`, and exiting 0 or 1, never 2.
List it in the header's "Functions" block with a description like
`module_install_main`'s.

Flow (spec "Lock and writability", "Drift guard", "Removal order", "Dry run"):

1. `MODULE_VERB="remove"`. Reset the per-run state (`MODULE_TMP`,
   `MODULE_PHASE`, `MODULE_SIM_RECOVER`, `MODULE_RECOVERED_LEFTOVERS`, and
   `MODULE_CMDS=()`). Install the `module_on_exit` EXIT trap and the INT/TERM
   traps exactly as `module_install_main` does. `module_rollback` must be a
   no-op for remove: `MODULE_PHASE` stays empty, so check that
   `module_rollback` returns early on an empty phase, and guard it if not.
2. `module_name_is_valid "$name"`, or `module_refuse "invalid module name
   '<name>'"`, exit 1. Nothing touches a path before this.
3. `module_check_root_writable`, then `module_take_lock` (under `--check` this
   only reports a live lock), then `module_recover "$root" "$name"
   [--dry-run]`, then `module_check_vendor_writable`. Each one is `|| exit 1`.
   `module_set_paths` has already been called by `module_recover`.
4. Halves: `MODULE_HAS_MAP` is set when `module_present "$MODULE_P_MAP"`.
   `MODULE_HAS_FOLDER` is set when `module_present "$MODULE_P_FOLDER"`, or when
   `MODULE_SIM_RECOVER` is set (under `--check`).
   - Neither half and `MODULE_RECOVERED_LEFTOVERS` set: print `Removed
     leftovers of <name>` (or `Would remove leftovers of <name>`), exit 0.
   - Neither half otherwise: `module_refuse "<name> is not installed"`, exit 1.
5. Commands for the success line: only when the map is a regular file
   (`-f` and not `-L`), read `read_command_map` and fill `MODULE_CMDS` with
   the command names (`LC_ALL=C` sorted at print time, as in
   `module_success_line`). Otherwise `MODULE_CMDS` stays empty, and the line
   renders `(commands: )`.
6. Drift guard (a new internal `module_remove_check_drift`): only when the
   folder half exists and is a real folder (not `-L`). Under `--check` with
   `MODULE_SIM_RECOVER`, hash `.tingle-old` instead (reuse
   `module_folder_to_check`). Run `module_rehash`.
   - Status 0 or 2 (missing, corrupt or unsafe record, or not a folder): go
     on. This differs from `install --replace` on purpose.
   - Status 1 without `MODULE_FORCE`: refuse with `<name> has local changes:`,
     the indented `changed: <file>`/`missing: <file>` lines (sanitized), then
     `use --force to remove it anyway`, and exit 1. Extract the record-listing
     loop that `module_check_drift` already has into a small shared helper
     (`module_print_drift <rehash_out>`), so both callers print identical lines.
     Keep `module_check_drift`'s output byte-identical (its tests must still
     pass).
   - A symlinked folder: skip the rehash (nothing is read through the link).
7. `--check`: print the `Would remove …` line of the case (both halves, orphan
   map, orphan folder), then exit 0. A drift refusal has already exited 1.
8. Removal order:
   1. If the map is present, `rm -f -- "$MODULE_P_MAP"` (the external `rm`,
      never with a trailing slash). On failure, `module_refuse "could not
      delete commands/vendor/<name>.json; …"` and exit 1, deleting nothing
      else.
   2. If the folder is present, `mv -- "$MODULE_P_FOLDER" "$MODULE_P_TRASH"`
      (a symlink is renamed as a link; the path has no trailing slash). On
      failure, refuse and exit 1, which leaves an orphan folder that a retry
      removes.
   3. `module_rm_tree "$MODULE_P_TRASH"`. On failure, print the success line
      and then `module_warn "vendor/.<name>.tingle-trash/ was left behind; the
      next install or remove of <name> deletes it"`, and exit 0.
9. Success line (`module_sanitize`, stdout):
   - both halves: `Removed <name> (commands: <cmds>)`;
   - orphan map: `Removed orphan map for <name>`;
   - orphan folder: `Removed orphan folder vendor/<name>/`.
   Put these and their `Would remove …` forms in a small
   `module_remove_success_line <removed|would>`.

Every check uses `-L` before `-e`/`-d` (`module_present` already does).
`--force` with no drift, or on an orphan map, has no effect.

The exact refusal texts for the map-delete and rename failures are not in the
spec's table. Use `could not delete commands/vendor/<name>.json; fix its
permissions and retry` and `could not move vendor/<name>/ aside; fix the
permissions of vendor/ and retry`, which match `module_recover`'s style, and
tell the guide agent.

## Files to Change
- `install/module.sh`: `module_remove_main`, `module_remove_check_drift`,
  `module_print_drift` (extracted from `module_check_drift`),
  `module_remove_success_line`, and the header "Functions" block.
