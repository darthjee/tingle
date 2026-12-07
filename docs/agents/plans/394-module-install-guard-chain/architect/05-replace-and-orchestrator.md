# Re-hash, drift guard and dry run; the install orchestrator

- **`module_rehash <module_dir>`**, per *The re-hash routine*:
  - Prints NUL-terminated records in record order, with the `extra` records last. Returns 0, 1 or 2.
  - Returns 2 for a missing or corrupt record, an unknown `format`, or an entry whose path is absolute, holds `..`, is empty or goes through a symlinked folder. With status 2 it prints nothing on stdout and never opens a file outside `<module_dir>`.
  - Reports a recorded path that is now a symlink or a folder as `changed`, and never follows it.
  - An extra run-time file on its own is not drift.
- **Check 11, the drift guard**, per *Replacement and the drift guard*:
  - Runs only when `MODULE_REPLACE=1` and the module is installed.
  - Refuses on drift, or on re-hash status 2, unless `MODULE_FORCE=1`. The refusal lists the files on stderr, sanitized, with the exact text.
  - Allows reinstalling the same version and zip hash.
- **`module_install_main <install_root> <source_tree>`**, in the order of *Where the lock is taken*:
  - Before anything that creates a temporary path, install the single trap on EXIT, INT and TERM. It runs the rollback, then `tingle_lock_release`, then removes the snapshot and `MODULE_CLEANUP_PATHS`.
  - Refuse `--force` without `--replace` (fail closed).
  - Run check 0 and the snapshot, then the root writability test.
  - Call `tingle_lock_take`. When the lock is busy, print the busy text and its "remove by hand" line.
  - Run `module_recover`, then checks 1 to 11, then the write procedure.
  - Exit 0 or 1.
- **Dry run** (`MODULE_DRY_RUN=1`), per *Dry run*:
  - Takes no lock, and reports a live lock as the refusal the real run would get.
  - Runs recovery in `--dry-run` mode and all the checks, and writes nothing.
  - Removes the temp dir, prints the trust notice, and exits with the same status as the real run.
  - Doesn't refresh the catalog.

## Files to Change
- `install/module.sh` — `module_rehash`, check 11, the dry run and `module_install_main`.
