# Issue: module: installed files keep group and other write permission as shipped

## Description
Files installed under `vendor/<name>/` keep the `rwx` bits the module ships, whatever the umask of the installing user. A module that ships a file as `0666` or `0777` leaves it writable by every user of the machine.

Found while enhancing #489, which only covers the mode of the command map.

## Problem
- `module_copy_tree` in `install/module.sh` copies under `umask 0`, for both the snapshot and the staged copy. `module_stage` then strips only the setuid, setgid and sticky bits.
- `unzip` keeps these modes too, so modules installed by name are affected, not only `--path` installs.
- On a shared machine, another local user could edit code that the users of the install run. The trust model in `docs/agents/module.md` says only trusted users may write `vendor/`.

## Expected Behavior
A group or other write bit that the installing user's umask does not allow is never present on an installed file or folder. Every other bit is handled as today.

| Umask of the installing user | Shipped `0777` | Shipped `0666` | Shipped `0644` | Shipped `0555` file |
|---|---|---|---|---|
| `022` | `0755` | `0644` | `0644` | `0555` |
| `002` (shared group) | `0775` | `0664` | `0644` | `0555` |
| `077` | `0755` | `0644` | `0644` | `0555` |
| `000` | `0777` | `0666` | `0644` | `0555` |

## Solution
Run the staged copy under `umask & 022` instead of `umask 0`. `cp -RP` without `-p` applies the umask to files and folders, so the unwanted bits are never created in `vendor/`.

- `module_copy_tree` takes the mask to copy under, as an argument.
- `module_snapshot` keeps passing `0`: the snapshot is inside a private `mktemp -d` folder.
- `module_stage` passes the installing user's umask reduced to its group and other write bits (`umask & 022`).
- The arguments of the `cp` call do not change: the tests inject failures and signals through a `PATH` shim of `cp` that matches them.
- The special-bit strip and the `u+w` on folders stay as they are.

Checked with umask `022`: macOS `cp`, GNU `cp` (Debian) and BusyBox `cp` (Alpine) all turn `0777` into `0755` and `0666` into `0644`, folders included. GNU `cp` was also checked with `002` and `000`.

### Why "modes as shipped" can change
The original spec kept file modes for two reasons, and neither needs group or other write:
- check 7 requires the execute bit, which is kept;
- `u+w` on files was rejected because deletion does not need it. This change adds no bit.

That spec already stripped setuid, setgid and sticky bits because they are a risk on a shared install. Unwanted write bits are the same kind of risk.

### Why only write bits
Applying the whole umask would, under `077`, make a module unusable by the other users of a shared install. Reading or running the code is not the risk described here; changing it is.

### Alternatives rejected
- **`chmod` after the copy**: the files are writable by others for a moment inside `vendor/`, and it needs an extra pass.
- **Always strip group and other write (`go-w`)**: breaks group-shared installs that use umask `002`.
- **Apply the whole umask**: see above.
- **Refuse modules that ship such modes**: blocks harmless modules, such as zips built on file systems that report `0777` for everything.

## Scope
In scope: the group and other write bits of the files and folders under `vendor/<name>/`, for installs by name, `--path` and `--replace`.

Out of scope:
- The command map and the integrity record, which follow the full umask since #489.
- The modes of the snapshot, and of `vendor/` and `commands/vendor/` themselves.
- Reporting modules that are already installed with unsafe modes (see #498).
- Adding bits: a file shipped `0600` stays unreadable to other users, and a file shipped `0644` does not gain group write under umask `002`.

## Edge cases
- **Umask `000`**: nothing is removed. This is the installing user's choice, as for the map and the record.
- **Umask `077`**: the map and the record are `0600`, while module files keep their shipped read and execute bits. The difference is accepted.
- **Read-only folder (`0555`)**: still becomes `0755` through the existing `u+w`.
- **Top folder of the module**: `vendor/<name>/` itself follows the same rule.
- **Default ACLs on `vendor/`**: on Linux they replace the umask. They are an explicit choice of the machine's administrator and are not overridden.
- **Failed copy**: the caller's umask is restored, as today.

## Backward compatibility
- Modes are not part of the integrity record: no hash changes, and no installed module shows as drifted.
- Installed modules keep their modes until they are reinstalled with `--replace`.
- A module that ships a world-writable folder for run-time data no longer gets one under umask `022`, so other users of a shared install cannot write there. This is intended: whoever can write in the module's folder can change what it runs. Modules should write per-user data outside `vendor/`.

## Security
Closes the case where the author's file modes decide who may edit installed code. It does not protect against a malicious module, which already runs with the user's permissions.

## Testing
In `python/tests/shell/test_module_write.py`, reusing its `umask` and `mode_of` helpers:
- Files and folders shipped as `0777`, `0666`, `0775`, `0644` and `0555`, under umasks `022`, `002`, `077` and `000`, get the expected modes. Include the module's top folder.
- `--replace` of a module installed with `0777` files leaves none of the unwanted bits.
- The existing setuid, read-only folder, failure, signal and recovery tests pass unchanged.

In `python/tests/shell/test_module_install_by_name.py`: a zip with a `0666` file and a `0777` entry point installs as `0644` and `0755` under umask `022`.

## Documentation
In `docs/agents/module.md`:
- *Write procedure*, step 2: the staged copy drops the group and other write bits masked by the installing user's umask.
- *Trust model*: the same rule, next to "Staging adds only the owner write bit".

In `docs/guides/module.md`, in the point about shared tingle folders: installed files are never writable by more people than the installer's umask allows, and modules installed before this change need a reinstall with `--replace`.
