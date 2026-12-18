# Shell Plan: module: integrity record permissions differ from the command map

Main plan: [plan.md](plan.md)

## Shared contracts

- `commands/vendor/<name>.json` and `vendor/<name>/.tingle-integrity.json` are both created by tingle with mode `0666 & ~umask` of the installing user, whatever mode the module ships for `commands.json`.
- The map is still staged as `commands/vendor/.<name>.json.tingle-new` and renamed into place; its content stays byte-identical to `commands.json`.
- The modes of the files under `vendor/<name>/` do not change (#496).

## Implementation Steps

### Step 1 — Create the staged map before copying onto it
In step 5 of `module_write` (`install/module.sh`), right after `MODULE_FAILED` is set for the map phase and before the `cp`, create the staged map empty. `cp` without `-p` keeps the mode of an existing destination, so the map gets the mode of a file created under the caller's umask:

```bash
# Created here, not by cp: the mode follows the umask, like the record, and
# not the mode of the shipped commands.json.
{ : > "$MODULE_P_SMAP"; } 2>/dev/null || return 1
cp -- "$tree/commands.json" "$MODULE_P_SMAP" 2>/dev/null || return 1
```

- The braces silence the redirection error itself, so a failure prints only the usual refusal.
- Keep the `cp` and `mv` lines as they are: the tests match their arguments through `PATH` shims.
- Keep `MODULE_PHASE="map"` set before the new line: the rollback of that phase already deletes the staged map.
- Do not change `module_write_record`, `module_stage` or `module_copy_tree`.

### Step 2 — Test the modes
In `python/tests/shell/test_module_write.py`, next to the valid install tests:

- Parametrized over shipped modes `0600`, `0444`, `0644`, `0755` and umasks `022`, `077`, `002`: install a module whose `commands.json` has that mode; the map and the record both have mode `0o666 & ~umask`, and the map is byte-identical to `commands.json`.
- Replacement: with an installed map changed to `0600`, `replace=True` under umask `022` gives a `0644` map and no leftovers.

Set the umask with `os.umask` around the install only, and always restore it (a small context manager or fixture); the install subprocess inherits it.

The existing step 5 failure, signal, crash and recovery tests must pass unchanged.

## Files to Change
- `install/module.sh` — create the staged map under the umask in step 5 of `module_write`
- `python/tests/shell/test_module_write.py` — mode tests for the map and the record

## CI Checks
- `install/`: `make lint-shell` (CI job: `lint-shell`)
- `python/`: `ruff check .` from `python/` (CI job: `lint`)
- `python/tests/shell/`: `make tests-main ARGS="-k module_write"`, then `make tests-main` (CI job: `tests`)
- `python/tests/shell/`: `make tests-bash32` (bash 3.2 and busybox `cp`)

## Notes
- The fix relies on `cp` keeping the mode of an existing destination, which must hold for the macOS, GNU and busybox `cp`. It was tried on macOS during the issue discussion; the two test lanes cover the other two.
- No migration: an installed map keeps its mode until it is reinstalled.
