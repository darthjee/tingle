# Plan: module: install by name does not roll back an interrupted replacement without --replace

Issue: [488-module-install-by-name](../../issues/488-module-install-by-name-does-not-roll-back-an-interrupted-replacement-without-replace.md)

## Overview
`catalog_install` (`install/sources.sh`) gains a small recovery step before its installed pre-check. When only `.tingle-old` is left and `--replace` was not given, it takes the write lock, calls the existing `module_recover`, and lets `module_check_installed` refuse, all before any download. No write logic is added outside `install/module.sh`. The docs stop describing the old behaviour as an exception.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

State that triggers the step: no `--replace`, `vendor/.<name>.tingle-old` present (a symlink or wrong type included), `vendor/<name>` not present (a dangling symlink counts as present).

Observable result of `tingle module install <name>` in that state, always exit 1 and with no zip download:

| Case | stdout | stderr |
|---|---|---|
| map present | empty | `tingle module install: <name> is already installed; use --replace to replace it` |
| no map | empty | the existing orphan-folder refusal |
| `--check`, map present | `Would recover <name> from an interrupted replacement` | the "already installed" refusal; nothing is written |
| live lock | empty | the existing "another tingle operation is in progress" refusal (two lines) |

After a real run the old folder is back at `vendor/<name>/`, with no staging entry and no lock. No message text is new. Leftovers beside a present `vendor/<name>/` are not cleaned by install by name without `--replace`.
