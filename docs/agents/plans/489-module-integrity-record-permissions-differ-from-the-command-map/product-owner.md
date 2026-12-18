# Product Owner Plan: module: integrity record permissions differ from the command map

Main plan: [plan.md](plan.md)

## Shared contracts

- `commands/vendor/<name>.json` and `vendor/<name>/.tingle-integrity.json` are both created by tingle with mode `0666 & ~umask` of the installing user, whatever mode the module ships for `commands.json`.
- The map is still staged as `commands/vendor/.<name>.json.tingle-new` and renamed into place; its content stays byte-identical to `commands.json`.
- The modes of the files under `vendor/<name>/` do not change (#496).

## Implementation Steps

### Step 1 — Document the rule
In `docs/agents/module.md`:

- *Write procedure*, step 5: the staged map is created empty first, so its mode follows the umask of the installing user and not the mode of the shipped `commands.json`; then `commands.json` is copied onto it and it is renamed into place.
- *Integrity record*: add that the record also follows the umask, so it has the same permissions as the map.

Keep the rest of the write procedure as it is.

## Files to Change
- `docs/agents/module.md` — permissions of the map and of the record

## Notes
- `docs/guides/module.md` needs no change.
