# Plan: module: `tingle module list`

Issue: [396-module-tingle-module-list.md](../../issues/396-module-tingle-module-list.md)

## Overview
Add `tingle module list`, a read-only report of the installed modules and of every inconsistency the spec defines. The `shell` agent adds the CLI surface (`main.sh`, `completion.sh`, `executor.sh`, the `module` entry of `commands/shell.json`), a new `shell/module/list.sh` that reuses the helpers of `install/module.sh`, and `python/tests/shell/test_module_list.py`, which runs in both harness lanes. The `guide` agent extends `docs/guides/module.md` with a `list` section.

Normative text: `docs/agents/specs/module/module-list.md` and `docs/agents/specs/module/README.md`. If this plan and the specs disagree, the specs win, except for the scope cuts that the issue records: the "Index changed for an installed version" finding is deferred to #401.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)

## Shared contracts

The guide documents exactly what `shell` ships. Both rely on the following:

- **Usage line:** `usage: tingle module list`. `list` takes no flag and no argument.
- **`tingle module --help` subcommand line:** `    list       List installed modules and report inconsistencies` (aligned with the existing `install` line).
- **Exit codes:**
  - 0 for every listing, with or without findings, including `no modules installed`.
  - 1 when `commands --status` fails, with `tingle module list: cannot read the loader status` on stderr and nothing else printed.
  - 2 for a usage error, with `tingle module list: unexpected argument '<x>'` or `tingle module list: unknown option '<x>'` followed by the usage line, all on stderr.
  - 0 for `list --help`, with the usage on stdout.
- **Output** (all on stdout):
  - One block per module, sorted by name with `LC_ALL=C`. The header is `<name>  <version>  (<origin>)`, where the version is omitted when the record holds none, and the origin is `default`, `<source>`, `path` or `unknown`.
  - Under the header, one line per command, `  <command>  <short_help>`, sorted by command name. Then that module's own findings, as `  ! <finding>` followed by `    → <remedy>`.
  - Blocks are separated by a blank line.
  - Findings that do not belong to a block go under `Other findings:`, after a blank line.
  - When no block is printed, the first line is `no modules installed`.
- **Finding lines** are exactly as in `module-list.md` → Findings, Skipped maps, Unmanaged entries, Staging leftovers, Symlinks, Integrity findings, Invalid module.json and Compatibility findings. That includes the `--force` and `--path <dir>` variants of the remedies. Every untrusted string is sanitized (control characters and C1 bytes become `?`).
- **Not shipped here:** the "Index changed for an installed version" finding (#401), `--json`, re-hashing (`tingle module check`), any metadata from `module.json` (no description, no declared version).
