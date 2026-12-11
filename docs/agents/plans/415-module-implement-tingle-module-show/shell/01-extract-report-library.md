# Extract the shared report library

Move the per-module readers and finding logic of `list.sh` into a new sourced file, so `show.sh` prints exactly what `list` prints for one module.

- Create `shell/module/report.sh`, sourced by `list.sh` (and later `show.sh`). Move into it, unchanged in behaviour:
  - the loader status reader (`read_status` and the `cmd_*`/`skip_*` arrays). It takes the subcommand name for its error prefix (`tingle module list:` / `tingle module show:`);
  - `read_record`, extended to also set `REC_ZIP_SHA256` (`zip_sha256`, or empty for `null`). Extend `LIST_RECORD_PROGRAM` accordingly;
  - the `module.json` reader (`check_module_json`, `LIST_JSON_PROGRAM`/`MODULE_JSON_PROGRAM`), extended to also return the sanitized-ready `version`, `description`, `min_tingle_version` and `images` values that `show` displays (keep the current 8-field contract for `list`, or bump it in both callers together);
  - the finding machinery: the `bf_*` arrays, `add_block_finding`, `add_other_finding`, `remedy`, `skip_remedy`, `origin_of`, `add_compat_findings`, `check_files`, `has_folder`/`has_block`/`present`/`is_registered`, the `REMEDY_*` and `SKIP_*` tables, and `print_finding`;
  - a new `module_block_findings <name>` that runs, for one module, every check `list` runs for a module block (symlink, missing half, skipped maps, record state, files, `module.json`, compatibility), so both callers share one entry point.
- `list.sh` keeps its scanning (`scan_maps`, `scan_vendor`, `scan_skipped`, staging and unmanaged entries) and output, and calls the moved functions.
- The `list` output and exit status are byte-for-byte unchanged.

## Files to Change
- `shell/module/report.sh` — new: shared readers and findings.
- `shell/module/list.sh` — source `report.sh` and drop the moved code.
