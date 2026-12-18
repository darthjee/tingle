# Shell Plan: module: install by name does not roll back an interrupted replacement without --replace

Main plan: [plan.md](plan.md)

## Shared contracts

This agent produces the behaviour in the table of [plan.md](plan.md#shared-contracts); the docs agents describe it.

## Implementation Steps

### Step 1 — Recover before the pre-check
In `catalog_install`:

1. Move the three `trap` lines (EXIT, INT, TERM) from part 3 to just before the installed pre-check, so they are set before the lock can be taken. `CATALOG_WORK` is empty until then, which `catalog_fetch_cleanup` already handles.
2. Make `catalog_fetch_cleanup` call `tingle_lock_release` (safe when no lock is held). Once `module_install_main` runs, its own trap replaces this one, as today.
3. In the pre-check block, after `MODULE_NAME="$name"`, call a new internal function, for example `catalog_recover_interrupted <root> <name>`. It returns 0 at once unless the trigger state holds. Otherwise it runs, returning 1 on any failure:
   - `module_check_root_writable "$root"`
   - `module_take_lock "$root"` (under `--check` it only reports a live lock)
   - `module_recover "$root" "$name"`, with `--dry-run` when `MODULE_DRY_RUN` is set
4. Keep `module_check_installed` next, so it runs under the lock. When it passes, call `tingle_lock_release` and reset `MODULE_SIM_RECOVER` with the other globals. The lock must never be held during the download.

Use `module_present` for both path tests. Update the comments in `catalog_install` (part 2 and part 3), the `catalog_install` entry in the file header and the comment on `catalog_fetch_cleanup`. Keep Bash 3.2 compatibility.

### Step 2 — Tests
In `python/tests/shell/test_module_install_by_name.py`, reuse `make_old_state` and `leftovers` from `tests.shell.test_module_write`. Publish and cache the catalog first, and assert `curl.calls() == []` in every refusal. The `refused` fixture asserts an unchanged tree and an empty stdout, so cases that restore the folder or print under `--check` need their own assertions.

- Map and lone `.tingle-old`: "already installed", folder restored, `leftovers(root) == []`, no lock, and `tingle hello` runs the old command.
- The same under `--check`: both messages, tree unchanged.
- Lone `.tingle-old` with no map: restored, then the orphan-folder refusal.
- Live lock (this process's pid): busy refusal, tree unchanged.
- `.tingle-old` is a symlink: `module_recover`'s refusal, tree and link target unchanged.
- `mv` failing on the rename back (`tool_rules` with `fakes.fail_on`): "could not restore" refusal, `.tingle-old` kept, no lock.
- `--replace`: recovered and replaced; under `--check`, "Would recover" is printed once.

`test_an_orphan_map_fails_before_downloading`, `test_the_lock_is_not_held_during_the_fetch` and `test_a_held_lock_does_not_block_the_download` must pass unchanged.

## Files to Change
- `install/sources.sh` — the recovery step, the earlier traps, the lock release, comments
- `python/tests/shell/test_module_install_by_name.py` — the cases above

## CI Checks
- `python/tests/shell/`: `make tests-main` and `make tests-bash32` (CI job: `tests`, plus the bash 3.2 job)
- `python/`: `ruff check .`, run from `python/` (CI job: `lint`)
- `install/`: `make lint-shell` (CI job: `lint-shell`)

## Notes
- `install/module.sh` should need no change. If one seems necessary, keep every write in that file.
- The trigger is tested before the lock is taken. That is safe: `module_recover` re-evaluates the state under the lock.
- An early `return 1` now passes through the EXIT trap, which still exits 1.
