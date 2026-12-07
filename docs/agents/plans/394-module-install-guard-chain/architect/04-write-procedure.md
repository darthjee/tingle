# Recovery step, write procedure, rollback and integrity record

Implement these sections of `install-guard.md`: *Recovery step*, *Write procedure*, *Failed write and rollback*, *The integrity record* and *Interruption guarantee*.

- **`module_recover <install_root> <name> [--dry-run]`.** Runs under the lock, before checks 1 to 11, for the target name only.
  - Removes `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-trash/` and the staged map `commands/vendor/.<name>.json.tingle-new`.
  - Rolls a lone `vendor/.<name>.tingle-old/` back, or removes it, as the spec's table says.
  - With `--dry-run`, it only reports what it would do.
- **Write procedure**, steps 1 to 6 of the spec's table:
  - Stage the snapshot into `vendor/.<name>.tingle-new/`, keeping only the `rwx` bits and adding `u+w` to the folders.
  - Hash the staged files with `tingle_sha256` and write `.tingle-integrity.json` inside the staged folder. The record has `format: 1`, one entry per regular file in `LC_ALL=C` order, no entry for itself, and a `source` block built from `MODULE_ORIGIN*`. For a `--path` origin, `version` and `zip_sha256` are `null`.
  - When replacing, move the old folder aside as `.tingle-old`. An orphan folder is moved aside the same way.
  - Rename the staged folder into place.
  - Write the map last, through a staged `.json.tingle-new` and a rename.
  - Delete `.tingle-old`. If that last step fails, warn and still exit 0.
- **Rollback.** The orchestrator's EXIT trap does the rollback, using `.tingle-trash` for the step-5 rollback. Ignore SIGINT and SIGTERM during the windows the spec names, so that a fresh install interrupted between the code copy and the map write leaves no registered command.
- **File names.** Use NUL-separated loops (`find -print0`), so names holding spaces are recorded correctly. Names holding a newline are already refused by check 9.

## Files to Change
- `install/module.sh` — `module_recover`, the staged write, the integrity record writer, the rollback helpers used by the trap.
