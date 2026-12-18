# Issue: module: install --replace --prune-images is silent for a module that was not installed

## Description
`tingle module install --replace --prune-images` prints nothing about images when the module is not installed yet. The flag is accepted and has nothing to do, but the user gets no confirmation of that. The similar cases (an old version without images, an orphan map) do print a line.

Found while folding the module specs into the agent docs (#398, parent #364).

## Problem
`module_install_main` in `install/module.sh` (around line 1780) plans the image pruning only when a map or a module folder already exists under the name. Otherwise it skips `module_plan_images`, so no line is printed. `docs/agents/module.md` ("Pruning on replacement") lists this as a known gap.

The old spec (`install-guard.md`, removed by #398, available in the git history) said this case prints `<name> declares no images; no image was removed`.

## Expected Behavior
When nothing is installed under the name, print this line on stderr, with the usual `tingle module install: ` prefix:

```
tingle module install: <name> was not installed; no image was removed
```

The install then goes on as a plain install.

### Alternatives rejected
- **The message as specified** (`<name> declares no images; ...`): it describes the old version, which does not exist here. It would be false when the module being installed does declare images.
- **Keeping the silence**: the flag already reports when an old version has no images, so silence here is inconsistent.

## Solution

### Scope
In scope: `install --replace --prune-images` when neither the map nor the folder exists under the name, for `--path` and for an install by name.

Out of scope: `remove`, the orphan map and orphan folder cases, an old version without images, and `tingle update --prune-images`. Their messages do not change.

### Details and edge cases
- Print it with `module_warn` at the pruning planning step: after every check passed and before the write, like the existing `declares no images` line. A refused install does not print it.
- `--check` prints the same line.
- No Docker command is called, so the install works without Docker, even when the new module declares images.
- The exit status does not change.
- The decision uses the state after the recovery step. A module rolled back from an interrupted replacement (simulated under `--check`) counts as installed, so it follows the normal pruning path and does not print this line.
- Without `--prune-images`, nothing is printed.

### Backward compatibility
One extra line on stderr for this case only. Stdout and exit statuses stay the same.

### Testing
In `python/tests/shell/test_module_prune_images.py`, with the fake `docker`:
- A fresh install with `--replace --prune-images`, with and without images declared by the new module: exit 0, the module is installed, the exact stderr line, no Docker call.
- The same with `--check`: the same line, nothing written, no Docker call.

The existing test for an old version without images keeps passing unchanged.

### Documentation
- `docs/agents/module.md`, "Pruning on replacement": replace the "known gap, #487" item with the new behaviour.
- `docs/guides/module.md`, "Removing a module's images": mention the line for a module that was not installed.
- `install/module.sh`: update the comment above the planning step.

## Benefits
The flag always reports its outcome, and the message is never false about the module being installed.
