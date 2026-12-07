# Plan: module: `tingle module remove`

Issue: [397-module-tingle-module-remove.md](../../issues/397-module-tingle-module-remove.md)

## Overview

Ship `tingle module remove [--check] [--force] <name>` as normatively specified in
[`docs/agents/specs/module/module-remove.md`](../../specs/module/module-remove.md).
The orchestration lives in a new `module_remove_main` in `install/module.sh`,
built from the helpers `install` already uses (lock, recovery step, writability
checks, `module_rehash`, `module_rm_tree`). The CLI surface (`main.sh`,
`executor.sh`, `completion.sh`, `commands/shell.json`) follows the layout of
`install` and `list`. The `shell` agent ships the code and the shell-harness
tests (the #395/#396 precedent). The `guide` agent documents it.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)

## Shared contracts

The user-visible surface the guide documents. It must match the code and the
spec byte for byte:

- **Usage line:** `usage: tingle module remove [--check] [--force] <name>`
- **`remove --help`:** the usage line, a blank line, `Options:`, then one line
  per flag:
  - `    --check       Dry run: print what would be removed, delete nothing`
  - `    --force       Remove even when the module's files were edited locally`
  - `    --help        Print this help and exit`
- **`module_usage` line:** `    remove     Remove an installed module, or the leftovers of one`
- **`commands/shell.json` `short_help` and guides-index text:**
  `Install, list and remove modules (extra commands) of tingle.`
- **Messages, exit codes and edge cases:** exactly the tables in
  `module-remove.md` ("Messages", "Exit codes", "Edge cases"). Refusals are
  prefixed `tingle module remove: `.
- **Success line with no readable commands:** when the map half is a symlink,
  or is not a valid command map, `<cmds>` is empty, and the line renders
  literally as `Removed <name> (commands: )`. The map is never read through a
  link. This is the literal rendering of the spec's template for an empty list.
- **Completion after `remove`:** `--check` and `--force` (each not repeated),
  then the valid module names from `commands/vendor/*.json` and `vendor/*/`
  (orphan halves included, `.tingle-*` and invalid names hidden). Nothing
  after `--`.

## Notes

- Specs win over this plan if they disagree.
- Run `make tests` (both lanes) before opening the PR.
- Delete `docs/agents/plans/397-*` and `docs/agents/issues/397-*` in the
  final cleanup commit, as #395/#396 did.
