# Product Owner Plan: module: install --replace --prune-images is silent for a module that was not installed

Main plan: [plan.md](plan.md)

## Shared contracts

- Case: `tingle module install --replace --prune-images` (with or without `--check`, from `--path` or by name) when, after the recovery step, neither `commands/vendor/<name>.json` nor `vendor/<name>/` exists.
- Exact line, on stderr: `tingle module install: <name> was not installed; no image was removed`
- Printed after every check passed and before the write. A refused install does not print it.
- No Docker command is called, stdout and the exit status do not change, and the plain install goes on.
- Every other message stays as it is (`<name> declares no images; ...` for an old version without images and for orphan halves, and all of `remove`).

## Implementation Steps

### Step 1 — Replace the known gap
In "Pruning on replacement", replace the last item ("When nothing is installed under the name, pruning does nothing and prints nothing (known gap, #487).") with the new behaviour: the exact line as a warning, no Docker command, `--check` included, and the plain install goes on.

## Files to Change
- `docs/agents/module.md` — the item above
