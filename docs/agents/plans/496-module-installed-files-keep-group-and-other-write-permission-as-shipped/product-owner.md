# Product Owner Plan: module: installed files keep group and other write permission as shipped

Main plan: [plan.md](plan.md)

## Shared contracts

- Installed mode = shipped `rwx` bits minus `umask & 022` of the installing user; folders still get `u+w`; special bits still stripped.
- The snapshot is still copied under `umask 0`; the map and the record are still `0666 & ~umask`.

## Implementation Steps

### Step 1 — Document the rule in module.md
In `docs/agents/module.md`:

- *Write procedure*, step 2: the copy into `vendor/.<name>.tingle-new` runs under `umask & 022` of the installing user, so group and other write bits it masks are never created; the other `rwx` bits are kept as shipped.
- *Trust model*, next to "Staging adds only the owner write bit": staging also never leaves group or other write that the installing user's umask masks. Modules installed before this change keep their modes until `--replace`.

Leave the snapshot row of the guard chain table as it is.

## Files to Change
- `docs/agents/module.md` — write procedure step 2 and trust model
