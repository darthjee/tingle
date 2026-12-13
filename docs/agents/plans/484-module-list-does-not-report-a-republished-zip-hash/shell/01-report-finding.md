# Add the finding to report.sh and read the catalog in list.sh
Compute the new finding in the shared library so `list` and `show` print it identically.

- `shell/module/report.sh`:
  - Add a `block_zips` parallel array, filled by `add_block` with `REC_ZIP_SHA256` (empty unless the record is `ok`), next to `block_origins`/`block_versions`/`block_records`.
  - Add `REMEDY_INDEX_CHANGED="check with the source, then <install>"`, rendered through the existing `remedy` helper (a source origin always yields `tingle module install --replace --force <name>`).
  - Add a lazy catalog reader, e.g. `report_catalog_read`, guarded by a `REPORT_CATALOG_READ` flag: it calls `catalog_read "$TINGLE_ROOT"` once, in the current shell, and sets the flag. Document that `CATALOG_SPECS`/`CATALOG_EXISTS` are left set for the sourcing script.
  - Add `add_index_findings <name> <origin> <version> <zip>`: returns at once unless the origin is neither `path` nor `unknown`, the record state is `ok` and `<zip>` is non-empty; then calls `report_catalog_read`, finds the origin's spec in `CATALOG_SPECS` (`<source>=<file>`), runs `sources_resolve "<origin>/<name>" "<spec>"` and, when it succeeds, reads the tab-separated `src name version url sha256` line and adds the block finding when the version matches and the sha256 differs (see the shared contract).
  - Call it in `module_block_findings`'s second loop, after the missing/corrupt record `case` and before `add_compat_findings`.
  - Update the header: the caller must now also source `install/sources.sh`; the library reads `sources/` and `sources/cache/` (never fetches, never writes); list `add_index_findings` and the lazy reader among the entry points.
- `shell/module/list.sh`: source `"$TINGLE_ROOT/install/sources.sh"` after `install/module.sh` (with the same `shellcheck source=` directive as `show.sh`), and update the header's *What it reads* (the sources files and `sources/cache/*.json`, through `catalog_read`/`sources_resolve`, only when a module has a source origin; never `catalog_lookup`/`catalog_refresh`/`curl`) and its *Dependencies*. Mention that stderr may carry `catalog_read`'s warnings while the exit status stays 0.

## Files to Change
- `shell/module/report.sh` — `block_zips`, the remedy, the lazy catalog reader, `add_index_findings`, its call in `module_block_findings`, the header.
- `shell/module/list.sh` — source `install/sources.sh`; header (*What it reads*, *Dependencies*, stderr note).
