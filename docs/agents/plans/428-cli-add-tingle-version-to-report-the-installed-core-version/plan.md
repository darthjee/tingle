# Plan: cli: add tingle --version to report the installed core version

Issue: [428-cli-add-tingle-version-to-report-the-installed-core-version.md](../../issues/428-cli-add-tingle-version-to-report-the-installed-core-version.md)

## Overview
Add a `--version` hub verb to `bin/tingle`. It is matched right after the `jq` check and before any command map is loaded. It prints `tingle X.Y.Z` or `tingle unknown` and exits 0. It reads the version through byte-identical copies of `module_installed_version` and `module_version_is_plain` from `install/module.sh`, so the hub and the `min_tingle_version` checks always agree. Tests pin the behavior and the copies, and the user and agent docs describe the new verb.

## Agents involved

- [cli](cli.md)
- [shell](shell.md)
- [guide](guide.md)
- [product-owner](product-owner.md)

## Shared contracts

- **Invocation.** The verb is matched only when `$1 = --version`. It runs after the `jq` check and before the map loading loops: no map is read and no loader warning is printed.
- **Output, `$# -eq 1`:**
  - plain version: stdout `tingle X.Y.Z\n`, empty stderr, exit 0;
  - unknown version: stdout `tingle unknown\n`, empty stderr, exit 0.
- **Output, `$# -gt 1`:** stdout empty, stderr `Error: --version takes no arguments.\n`, exit 1.
- **The version is unknown** exactly when `module_installed_version "$TINGLE_FOLDER"` prints nothing:
  - `<root>/tingle.json` is missing or a symlink;
  - it is corrupt or not an object;
  - `version` is missing or not a string;
  - `version` is not a plain `^[0-9]+\.[0-9]+\.[0-9]+$` (this includes `"unknown"` and `1.2.3-rc1`).
- **Copied functions.** `module_installed_version` and `module_version_is_plain` are defined in `bin/tingle` with text identical to `install/module.sh` (as extracted by `python/tests/shell/support/hub.py`'s `definition()`). `install/module.sh` is not changed in behavior; its comment above `module_installed_version` gains "bin/tingle holds a byte-identical copy." (cli owns that one-line comment edit).
- **The general help is unchanged.** `print_general_help` and the `Commands:` / `Modules:` output stay byte-for-byte the same (`test_loader_surface`).
- **Out of scope:** no `version` command name, no `-v` / `-V`, and no change to completion.
