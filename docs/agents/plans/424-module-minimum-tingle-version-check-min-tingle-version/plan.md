# Plan: module: minimum tingle version check (min_tingle_version)

Issue: [424-module-minimum-tingle-version-check-min-tingle-version.md](../../issues/424-module-minimum-tingle-version-check-min-tingle-version.md)

## Overview
The `min_tingle_version` check itself is already implemented: the install guard (`install/module.sh`, check 2a), the `list` findings, the `show` field, and most tests. This plan closes the three remaining gaps from #376: document the key in the `module.json` format section of the user guide, and add two missing tests (a `--replace` refused because of the minimum, and the loader ignoring the key). No behaviour changes.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)

## Shared contracts

The guide must describe the key exactly as it is implemented (and as the tests pin it):

- Key: `min_tingle_version`, optional, in `module.json`.
- Value: a JSON string matching `^[0-9]+\.[0-9]+\.[0-9]+$` (`X.Y.Z`). It is a minimum only: no ranges, no maximum, no `v` prefix.
- Compared per component as integers with `<root>/tingle.json`'s `version` (so `0.10.0` is above `0.9.0`).
- Checked by `tingle module install`, `install --replace` and `--check`. Above the installed version: refused with `<name> requires tingle >= <min>; this is tingle <installed>. Run 'tingle update' first.` (nothing written; on `--replace`, the old module stays). Invalid value: refused with `<name> has an invalid min_tingle_version <json>; use a plain X.Y.Z version`. Installed version unknown: warning `cannot check min_tingle_version of <name>: tingle version unknown`, then the install proceeds. There is no override flag.
- Reported by `tingle module list` (`Requires newer tingle`, `Invalid min_tingle_version`; exit 0) and `tingle module show` (`min tingle version: <value>`).
- Never read by the loader: a module whose minimum is above the installed version still runs.
