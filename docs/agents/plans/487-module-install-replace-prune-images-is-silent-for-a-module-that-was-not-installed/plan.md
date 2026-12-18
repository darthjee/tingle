# Plan: module: install --replace --prune-images is silent for a module that was not installed

Issue: [487-module-install-replace-prune-images-is-silent-for-a-module-that-was-not-installed.md](../../issues/487-module-install-replace-prune-images-is-silent-for-a-module-that-was-not-installed.md)

## Overview
When nothing is installed under the name, `install --replace --prune-images` prints one line on stderr saying that no image was removed, instead of staying silent. The change is one extra branch in `install/module.sh`, its tests, and the two module docs.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

- Case: `tingle module install --replace --prune-images` (with or without `--check`, from `--path` or by name) when, after the recovery step, neither `commands/vendor/<name>.json` nor `vendor/<name>/` exists.
- Exact line, on stderr: `tingle module install: <name> was not installed; no image was removed`
- Printed after every check passed and before the write. A refused install does not print it.
- No Docker command is called, stdout and the exit status do not change, and the plain install goes on.
- Every other message stays as it is (`<name> declares no images; ...` for an old version without images and for orphan halves, and all of `remove`).
