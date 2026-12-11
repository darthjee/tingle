# Plan: module: implement `tingle module check`

Issue: [414-module-implement-tingle-module-check.md](../../issues/414-module-implement-tingle-module-check.md)

## Overview
Add the read-only `tingle module check [<name>...]` subcommand. A new `shell/module/check.sh` sources `install/module.sh` and calls the existing `module_rehash` (shipped by #394) for each module, printing the report fixed by `docs/agents/specs/module/README.md#tingle-module-check`. `main.sh` gains the `check` verb (parsing, usage, `--help`), `executor.sh` dispatches it, and `completion.sh` offers installed names. The hub help text, the user guide and an example are updated.

## Agents involved

- [shell](shell.md)
- [cli](cli.md)
- [guide](guide.md)
- [examples](examples.md)
- [product-owner](product-owner.md)

## Shared contracts

- Command line: `tingle module check [<name>...]`; only `--help`/`-h` and `--` are accepted options, any other option is a usage error (exit 2). Executor call: `executor.sh check [<name>...]` (raw names, validated by `check.sh`).
- Exit status: 0 when every checked module matches, or nothing installed; 1 on drift, a missing/corrupt/unknown-format record, or an unknown or invalid name; 2 usage error (main.sh).
- stdout, per module in `LC_ALL=C` order (or argument order for named modules, duplicates once): `<name>: ok`, or `<name>: drifted` followed by two-space-indented `changed: <f>`, `missing: <f>`, `extra (info): <f>` lines. A module with only extras prints `<name>: ok` followed by the `extra (info): <f>` lines and counts as a match. `<name>: no integrity record` / `<name>: corrupt integrity record`, each followed by `  → tingle module install --replace --force <name>` (`--path <dir>` variant when the record's origin is `path`). Unknown name: `<name>: not installed`. Invalid name: error on stderr prefixed `tingle module check: invalid module name '<name>'`. Nothing installed and no argument: `no modules installed`, exit 0.
- Every file name and name is passed through `module_sanitize` before printing.
- Short summary string for help: "Check installed modules against their integrity record".
