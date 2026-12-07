# Plan: module: install guard chain

Issue: [394-module-install-guard-chain.md](../../issues/394-module-install-guard-chain.md)

## Overview
Add `install/module.sh`, the sourced bash 3.2 library that guards and performs a module install: check 0, the snapshot, the lock, the recovery step, checks 1 to 11, the staged write procedure with rollback and the integrity record, replacement with the drift guard, and the `--check` dry run. The lock protocol moves out of `install/update.sh` into a shared `install/lock.sh`, as the specs require, so `tingle update` and module writes share one copy. Nothing user-visible ships: `tingle module install` (#395) is the first caller, and the tests reach the library through the harness's `call_fn`. The normative text is `docs/agents/specs/module/install-guard.md` and `docs/agents/specs/module/README.md`. Where this plan and the specs disagree, the specs win.

## Agents involved

- [architect](architect.md): `install/lock.sh`, `install/module.sh`, `install/update.sh`, `install/installer.sh` header
- [shell](shell.md): harness fixtures and tests under `python/tests/shell/`, and the one-off `jq` matrix run
- [product-owner](product-owner.md): `docs/agents/folder-structure.md`, `docs/agents/specs/module/technical-checks.md`, spec text reconciliation

## Shared contracts

### `install/lock.sh` (new, sourced, bash 3.2, defines functions only)

- `tingle_lock_take <root>`: tries to take `<root>/.tingle-update.lock/` (atomic `mkdir`, `$$` written to `pid`). Never waits.
  - Returns `0` when taken, and sets `TINGLE_LOCK_DIR` to the lock path.
  - Returns `1` when a running process holds it, and sets `TINGLE_LOCK_HOLDER` to that pid. It prints nothing; the caller prints its own refusal text.
  - Returns `2` when it cannot take the lock for another reason (for example, the pid file can't be written). It prints nothing; the caller prints its own message.
  - A stale lock (no pid file, a non-all-digit `pid`, or a pid whose process is gone) is renamed atomically to `<lock>.stale.<$$>`, deleted, and the `mkdir` is retried. Leftover `<lock>.stale.*` folders are removed. The helper calls the caller-supplied `tingle_lock_on_stale <lock> <old pid or empty>` hook when it is defined, so each caller keeps its own warning text.
- `tingle_lock_release`: removes `TINGLE_LOCK_DIR` when this process holds it, then clears the variable. It is safe to call twice.
- `install/update.sh` sources it from its own folder and uses it in `update_take_lock` and `update_on_exit`. `tingle update`'s texts and behaviour are unchanged, apart from the stale-lock race fix the spec names.
- `install/installer.sh`'s helper check list gains `lock.sh`, because the installer now sources it indirectly through `update.sh`. This list is still "the helpers the installer sources". `module.sh` is **not** added (spec: *Installer helper list*).

### `install/module.sh` (new)

- Public interface, exactly as in `install-guard.md`, *Public functions*: `module_install_main <install_root> <source_tree>`, `module_snapshot <source_tree> <dest_dir>`, `module_recover <install_root> <name> [--dry-run]`, `module_rehash <module_dir>`, `read_command_map <file>`, `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe`. `module_remove_main` is **not** added here; #397 adds it.
- Request globals, declared empty when sourced: `MODULE_REPLACE`, `MODULE_FORCE`, `MODULE_DRY_RUN`, `MODULE_ORIGIN`, `MODULE_ORIGIN_VERSION`, `MODULE_ORIGIN_SHA256`, and the array `MODULE_CLEANUP_PATHS`.
- Byte-identical copies of `JQ_MAP_PROGRAM`, `read_command_map`, `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe` from `bin/tingle`. The shell tests extract each definition from both files with `support/hub.py` (`definition` / `extract_functions`) and compare the text.
- Return and exit rules: step and query functions print refusals on stderr and return non-zero. `module_install_main` exits 0 or 1 and never 2. Its single EXIT, INT and TERM trap runs, in order: rollback, `tingle_lock_release`, then removal of the snapshot and of `MODULE_CLEANUP_PATHS`.
- `module_rehash` writes NUL-terminated `<kind>\t<path>` records on stdout, where `<kind>` is `changed`, `missing` or `extra`, with the `extra` records last. It returns 0, 1 or 2.
- Integrity record: `vendor/<name>/.tingle-integrity.json`, `format: 1`, written inside the staged folder before the folder is moved into place. Its schema is in `README.md`, *Integrity record*.
- Every refusal text is the exact text set by `install-guard.md` and `module-install.md` (*Messages*). Every untrusted value goes through the sanitizer of *Untrusted text on the terminal*.

### Test-facing hooks

- The harness's `mv`, `cp` and `rm` rules (fail, or send TERM to the parent, when the arguments match) are the only way tests inject a failure or an interruption between write steps. `install/module.sh` therefore calls `mv`, `cp` and `rm` through `PATH`, never as absolute paths or builtins-only workarounds.

### `jq` matrix results

The shell agent runs the new test files once on `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2 in both lanes, and on native macOS. It hands the pass and skip counts per cell to product-owner, in the same shape as section L1 of `technical-checks.md`.
