# Plan: module: integrity record permissions differ from the command map

Issue: [489-module-integrity-record-permissions-differ-from-the-command-map.md](../../issues/489-module-integrity-record-permissions-differ-from-the-command-map.md)

## Overview
The installed command map takes its mode from the module's `commands.json`, while the integrity record follows the umask. Step 5 of the write procedure will create the staged map itself before copying onto it, so both files follow the umask. Tests cover the modes, and `docs/agents/module.md` states the rule.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)

## Shared contracts

- `commands/vendor/<name>.json` and `vendor/<name>/.tingle-integrity.json` are both created by tingle with mode `0666 & ~umask` of the installing user, whatever mode the module ships for `commands.json`.
- The map is still staged as `commands/vendor/.<name>.json.tingle-new` and renamed into place; its content stays byte-identical to `commands.json`.
- The modes of the files under `vendor/<name>/` do not change (#496).
