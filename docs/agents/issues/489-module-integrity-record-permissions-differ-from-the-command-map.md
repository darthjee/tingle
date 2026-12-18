# Issue: module: integrity record permissions differ from the command map

## Description
The integrity record of a module is not written with the same permissions as its command map.

- The record (`vendor/<name>/.tingle-integrity.json`) is created by tingle and follows the umask of the installing user (`module_write_record` in `install/module.sh`).
- The map (`commands/vendor/<name>.json`) is created with `cp`, so its mode is the mode of the module's `commands.json`, reduced by the umask (step 5 of `module_write` in `install/module.sh`).

Found while folding the module specs into the agent docs (#398, parent #364). The removed spec `install-guard.md` said the record is written with the same permissions as the map; no current doc says it.

## Problem
With umask `022`:

| Shipped `commands.json` | Map | Record |
|---|---|---|
| `0644` | `0644` | `0644` |
| `0600` | `0600` | `0644` |
| `0444` | `0444` | `0644` |
| `0755` | `0755` | `0644` |

The mode chosen by the module author should not decide who can read the map. On a shared install, a module that ships `commands.json` as `0600` is usable only by the user who installed it. For every other user, each `tingle` run prints a raw `Permission denied` from `bin/tingle` plus `Warning: skipping command map ...: not a valid command map.`, and `tingle module list` reports the map as invalid.

The impact is low: it needs an unusual mode in the module.

## Expected Behavior
The map and the record both get `0666 & ~umask` of the installing user, whatever mode the module ships for `commands.json`. With umask `022` both are `0644`.

## Solution
Make the map follow the umask, like the record. Both files then get `0666 & ~umask` whatever the module ships.

In step 5 of `module_write`, create the staged map empty before copying onto it. `cp` without `-p` keeps the mode of an existing destination:

```bash
: > "$MODULE_P_SMAP" || return 1    # created by tingle: the mode follows the umask
cp -- "$tree/commands.json" "$MODULE_P_SMAP" 2>/dev/null || return 1
```

(Illustrative: an error of the redirection must be silenced too, as for the other write steps.)

The `cp` call itself must not change: the tests inject failures and signals through a `PATH` shim of `cp` that matches its arguments.

### Alternatives rejected
- **Keep the code and document the difference**: leaves the shared install problem above.
- **Give the record the mode of `commands.json`**: spreads the author's mode to a second file.
- **Copy, then `chmod 644`**: ignores a restrictive umask such as `077`, and would differ from the record.
- **Write the map with `cat`**: bypasses the external `cp` the failure tests rely on.

## Scope
In scope: the mode of `commands/vendor/<name>.json`, its tests and its documentation.

Out of scope:
- The record, which already behaves as wanted.
- The modes of the files under `vendor/<name>/`, which are kept as shipped on purpose (see #496).
- The hub's message for an unreadable map.

## Edge cases
- **Restrictive umask (`077`)**: both files are `0600`. This is the installing user's choice and is respected.
- **Group umask (`002`)**: both files are `0664`.
- **Read-only `commands.json` (`0444`)**: the map becomes owner-writable. Nothing depends on it being read-only.
- **Replacement**: the staged map is a new file renamed over the old one, so the old map's mode is never inherited.
- **Failed or interrupted step 5**: an empty staged map can be left behind for a moment. It uses the existing staging name, so the rollback and the recovery step already delete it, and the loader never reads it.

## Backward compatibility
- No migration: an installed map keeps its mode until the module is reinstalled with `--replace`.
- The content of the map, the record format and the hashes do not change (modes are not hashed).
- Modules that ship `0644` see no difference under the usual umasks.

## Security
The map can never be more permissive than the installing user's umask allows, as today. For a `commands.json` shipped as `0600` the map becomes readable by others under umask `022`; it holds only command names, paths and help texts, and the record is already readable.

## Testing
In `python/tests/shell/test_module_write.py`:
- Install modules whose `commands.json` is `0600`, `0444`, `0644` and `0755`, under umasks `022`, `077` and `002`: the map and the record both have mode `0666 & ~umask`.
- Replace a module whose installed map is `0600`: the new map follows the umask.
- The existing step 5 failure, signal and recovery tests keep passing unchanged.

## Documentation
In `docs/agents/module.md`:
- *Write procedure*, step 5: the map is created with the umask of the installing user, not with the mode of `commands.json`.
- *Integrity record*: the record follows the same rule.

The user guide needs no change.
