# `list.sh`: registry scan and module blocks

Create `shell/module/list.sh`, the read-only implementation, and produce the module blocks and the empty-registry message (`module-list.md` → What it reads, Output format, Empty registry, Installed modules, Metadata).

- **Header comment:** purpose, usage (called only by `executor.sh`), what it reads, exit status (0, or 1 when the loader status cannot be read), dependencies, and the no-`set`-options note.
- **Setup:**
  - Resolve `TINGLE_ROOT` as `"$(cd "$SCRIPT_DIR/../.." && pwd -P)"`, the same way as `executor.sh`.
  - Source `"$TINGLE_ROOT/install/module.sh"`.
  - Set `LC_ALL=C` for sorting and globbing.
- **Loader status:**
  - Capture `status="$("$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null)"`. On a non-zero exit, print `tingle module list: cannot read the loader status` on stderr and exit 1, with nothing on stdout.
  - Parse the records with `IFS=$'\t' read -r kind a b c`. `command` records go into parallel arrays (module, command, short_help); `skipped` records go into another pair (module, reason). Other kinds are ignored.
- **Scan:**
  - List `commands/vendor/*.json` (nullglob) and the entries of `vendor/` (including dot-entries).
  - Classify each entry by testing `-L` first, then `-d`/`-f`.
  - Never parse a map: the commands come only from the status records.
- **Module set:** a module gets a block when its map is registered, meaning `--status` has `command` records for it, and `vendor/<name>` exists as a real folder or as a symlink. For a symlink, the symlink finding goes in the block.
- **Origin and version:**
  - Read `vendor/<name>/.tingle-integrity.json` with a single `jq` call. Do not read it when `vendor/<name>` or the record itself is a symlink.
  - Validate the record with `MODULE_RECORD_PROGRAM`, or a sibling program in `list.sh` that also emits `source` and `version` and applies the same shape rules, then `module_record_path_is_safe` on each path.
  - The origin is the record's `source`. It is `unknown` when the record is missing or corrupt, or the folder is a symlink.
  - The version is the record's `version` when it is a string. Otherwise no version is shown, and `module.json` is never used as a fallback.
- **Rendering:**
  - Sort the modules by name and each module's commands by name.
  - Print the header and the command lines, and leave a hook for each module's findings (step 03).
  - Separate blocks with a blank line.
  - When no block was printed, print `no modules installed` first.
  - If there are other findings, follow with a blank line, `Other findings:` and the findings in a stable order (by path).
- **Sanitizing:** every name, path, `short_help`, record value and reason is printed through `module_sanitize`.

## Files to Change
- `shell/module/list.sh` — new: loader-status read, filesystem scan, record read, block rendering, empty-registry message.
