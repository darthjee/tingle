# `list.sh`: findings

Implement every finding of `module-list.md` → Findings except "Index changed for an installed version" (deferred to #401). Each finding is placed in its module's block when the module has one, and otherwise under `Other findings:`. The line text and the remedies follow the spec exactly.

- **Orphan folder** (`vendor/<name>/` with no map): `tingle module remove <name>`, or `install --replace`.
- **Orphan map** (a map whose commands are registered but with no `vendor/<name>/`):
  - The map's commands are listed under the finding, indented as in a block.
  - It is replaced by **Interrupted replacement** when `vendor/.<name>.tingle-old/` exists. The same applies when only a `.tingle-old` exists, with neither a map nor a folder.
- **Missing file:**
  - Map paths come from the loader. `--status` does not carry paths, so read the map's entry paths for registered modules with `read_command_map` (the loader's own map-reading contract, already in `install/module.sh`), and only for maps `--status` reports as registered.
  - A path that does not exist or is not executable is flagged.
  - The remedy uses `install --replace --force`, with `--path <dir>` for a `path` or `unknown` origin.
- **Skipped map:**
  - The `skipped` records of `--status`, except the invalid-module-name reason.
  - The line is `! skipped map: commands/vendor/<name>.json: <reason>`, where the reason is reproduced byte for byte.
  - The remedy comes from a prefix table keyed by the six fixed reason prefixes in the spec.
- **Unmanaged entry:**
  - A `skipped` record with the invalid-module-name reason.
  - A **directory** under `vendor/` whose name is neither a valid module name nor one of `.<name>.tingle-{new,old,trash}` with a valid `<name>`.
  - Regular files under `vendor/` and non-`.json` files under `commands/vendor/` are ignored.
  - The remedy is "remove it by hand".
- **Symlink** (`vendor/<name>` or `commands/vendor/<name>.json`, also dangling, or pointing to another module):
  - It is flagged and never followed, and it replaces the orphan finding for that link.
  - It sits in the block when the module is registered and has a folder link, and under `Other findings:` otherwise.
- **Interrupted install:** `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-trash/`, `vendor/.<name>.tingle-old/` next to `vendor/<name>/`, or `commands/vendor/.<name>.json.tingle-new`. The remedy is `tingle module remove <name> cleans it up`. These leftovers are never reported as modules or as orphan folders.
- **Invalid module.json:**
  - Read the file with one `jq -s -j --arg inst "$(module_installed_version "$TINGLE_ROOT")" "$MODULE_JSON_PROGRAM"`, only when `vendor/<name>/module.json` is a regular file and not a symlink, in a folder that is not a symlink.
  - The fixed reasons are emitted in order: `not valid JSON` or `not an object` (exclusive, and no other finding for that file), then `version is not a string` and `description is not a string`. The value is never echoed.
  - A missing `module.json` is not a finding.
- **Compatibility** (from the same `jq` output):
  - `! requires newer tingle: <min> (installed: <installed>)`, remedy `tingle update`, or an older version of the module.
  - `! invalid min_tingle_version: <compact JSON, sanitized>`.
  - No finding when the key is absent or the installed version is unknown.
- **Missing integrity record / Corrupt integrity record:**
  - The corrupt cases are: not valid JSON, unknown `format`, wrong shape, or an unsafe path.
  - The remedy uses `install --replace --force`, with the `--path <dir>` variant.
  - The origin shows `unknown`.

Keep the remedy table and the prefix table as small, named data blocks near the top of `list.sh`, so that the tests can check them against the loader.

## Files to Change
- `shell/module/list.sh` — finding detection, placement and remedy text.
