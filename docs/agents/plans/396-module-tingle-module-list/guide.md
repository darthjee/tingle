# Guide Plan: module: `tingle module list`

Main plan: [plan.md](plan.md)

## Shared contracts

`guide` relies on `shell` shipping exactly the main plan's Shared contracts: the usage line `tingle module list`, exit codes 0, 1 and 2, the block layout (`<name>  <version>  (<origin>)`, the command lines, `! finding` / `→ remedy`), `no modules installed` and `Other findings:`. Before writing, read the final output of `shell/module/list.sh` and copy the example output from a real run, not from the spec, if they differ.

## Implementation Steps

### Step 1 — Add a `tingle module list` section
In `docs/guides/module.md`, after the `tingle module install` section and before `## Examples`, add `## \`tingle module list\`` with:
- **Usage:** `tingle module list` (no flags or arguments; `--help`).
- **What it shows:** one block per module with its origin (`default`, a source name, `path`, or `unknown`), the recorded version when there is one, and its commands. It is read-only: it never changes, fixes, locks or re-hashes anything. `tingle module check` is the integrity check, and it is not shipped yet, so don't link it as available.
- **An example output** with one healthy module, one module with a finding, and an `Other findings:` section.
- **Findings:** a table of the findings, with a plain-language meaning and the suggested fix for each (orphan folder or map, missing file, skipped map, unmanaged entry, symlink, interrupted install or replacement, invalid `module.json`, missing or corrupt integrity record, requires newer tingle, invalid `min_tingle_version`). Explain that a replace remedy uses `--force`, and `--path <dir>` for a module installed from a folder. Say that findings never change the exit status.
- **No modules:** the `no modules installed` first line, and that findings can still follow it.
- **Exit status:** 0, 1 (cannot read the loader status) and 2 (usage error).

### Step 2 — Update cross-references
- Update the page intro and `## What it does` (and any "only `install` exists" wording) to mention `list`.
- Add one `tingle module list` example under `## Examples`.
- Make sure the "Index changed" finding, `--json` and module metadata (description) are not described as `list` features.

## Files to Change
- `docs/guides/module.md` — the new `list` section, intro wording, one example.

## Notes
- `docs/guides/README.md` already indexes `module.md`. Change it only if its one-line summary says the command only installs.
