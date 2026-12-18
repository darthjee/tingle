# Plan: module: tingle --help module omits --prune-images

Issue: [486-module-tingle-help-module-omits-prune-images.md](../../issues/486-module-tingle-help-module-omits-prune-images.md)

## Overview
Add `--prune-images` to the `long_help` of `module` in `commands/shell.json`: four usage lines and one entry in the options block. Add a test that keeps the usage lines of that help identical to the usage of the subcommands, and replace the "known gap" note in the agent docs. The behaviour of the flag does not change.

## Agents involved

- [cli](cli.md)
- [shell](shell.md)
- [product-owner](product-owner.md)

## Shared contracts

The `long_help` of `module` in `commands/shell.json` (written by `cli`, checked by `shell`):

- The usage block starts after the line `Usage:` and ends at the first empty line. Each line is indented by 4 spaces.
- Without the indentation, its lines are the same as the usage lines of `tingle module <sub> --help` for `install`, `list`, `check`, `show`, `refresh`, `remove` and `source`. The order may differ.
- The four lines that change become:

  ```
  tingle module install [--check] [--replace [--force] [--prune-images]] <name>
  tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>
  tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>
  tingle module remove [--check] [--force] [--prune-images] <name>
  ```

- The options block starts after the line `Options:` and ends at the first empty line. It has the line `    --prune-images` (4 spaces, nothing after the flag), with the description on the next lines.
