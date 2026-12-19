# Plan: module: install by name does not warn about source folders that other users can write to

Issue: [502-module-install-by-name-does-not-warn-about-source-folders-that-other-users-can-write-to.md](../../issues/502-module-install-by-name-does-not-warn-about-source-folders-that-other-users-can-write-to.md)

## Overview
Move the #500 rule for unsafe source paths from `shell/module/check.sh` to `install/sources.sh`, so that one implementation serves both `tingle module check` and a new one-line warning. `shell/module/executor.sh` prints that warning before install by name and `refresh`. The output of `check` does not change. The docs, the guide and the example follow.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)
- [examples](examples.md)

## Shared contracts

**Message** (one line on stderr, exact text):

```
tingle module: warning: other users can change the module sources; run 'tingle module check' for details
```

**Behaviour**

- Printed by `install <name>`, `install <source>/<name>`, `refresh` and `refresh <source>`, as soon as `executor.sh` runs the command: before the tool check, the catalog lookup and any fetch. Also with `--check` and `--replace`.
- At most once per run, whatever the number of findings, including when the install refreshes the catalog by itself.
- Every source path is checked, even when the command uses a single source.
- Never printed by `install --path`, by usage errors or by any other subcommand.
- Never changes stdout, the exit status or what the command does. A failed permission read prints nothing.
- There is no option to silence it.

**Rule** (unchanged from #500): `sources/`, `sources/vendor/` and `sources/cache/` are unsafe with `o+w`. `sources/default.json` and the regular `*.json` files of the two subfolders are unsafe with `o+w`, or with `g+w` when the folder that holds them is not group-writable. Symlinked folders and a symlinked `sources/default.json` are judged by their target; symlinked files, dot-files and `.tingle-*` files in the subfolders are skipped.

**Library functions** (`install/sources.sh`, produced by `shell`, named in the agent docs by `product-owner`): `sources_unsafe_paths <root>` and `sources_warn_unsafe <root>`.
