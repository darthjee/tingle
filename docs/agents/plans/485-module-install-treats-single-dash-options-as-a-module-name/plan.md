# Plan: module: install treats single-dash options as a module name

Issue: [485-module-install-treats-single-dash-options-as-a-module-name.md](../../issues/485-module-install-treats-single-dash-options-as-a-module-name.md)

## Overview
Make `tingle module install` treat any word starting with a single dash (plus at least one more character) before `--` as an unknown option: usage error, exit 2. This matches every other `module` verb. The `shell` agent changes the parser and the tests. The `guide` agent removes the documented "one exception to the rule" from the module guide.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)

## Shared contracts

The new user-visible behaviour of `tingle module install`, which the code, tests and guide must all describe the same way:

- A word matching `-?*` (a dash plus at least one character) before `--` that is not a known option → stderr `tingle module install: unknown option '<word>'`, then the install usage lines; exit **2**. This covers `-x`, `-h` and `-x hello` / `hello -x` (options are parsed left to right).
- `-h` is **not** a help alias for `install`. Only `check` and `show` accept `-h`.
- Unchanged: a lone `-` is a positional → `invalid module name '-'`, exit 1. After `--`, a dash word is a name (`install -- -x` → `invalid module name '-x'`, exit 1). `--path <word>` takes the next word as `<dir>` whatever it looks like. `--help` anywhere before `--` wins (exit 0).
