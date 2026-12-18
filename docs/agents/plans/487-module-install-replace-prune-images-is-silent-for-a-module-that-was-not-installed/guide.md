# Guide Plan: module: install --replace --prune-images is silent for a module that was not installed

Main plan: [plan.md](plan.md)

## Shared contracts

- Case: `tingle module install --replace --prune-images` (with or without `--check`, from `--path` or by name) when, after the recovery step, neither `commands/vendor/<name>.json` nor `vendor/<name>/` exists.
- Exact line, on stderr: `tingle module install: <name> was not installed; no image was removed`
- Printed after every check passed and before the write. A refused install does not print it.
- No Docker command is called, stdout and the exit status do not change, and the plain install goes on.
- Every other message stays as it is (`<name> declares no images; ...` for an old version without images and for orphan halves, and all of `remove`).

## Implementation Steps

### Step 1 — Document the line
In "Removing a module's images", after the paragraph about `install --replace --prune-images` and the **old** version, say that a module that was not installed yet has no old version, so nothing is removed, Docker is not needed, and tingle says so. Show the line in a code block, with `my-module` as the name.

## Files to Change
- `docs/guides/module.md` — the addition above
