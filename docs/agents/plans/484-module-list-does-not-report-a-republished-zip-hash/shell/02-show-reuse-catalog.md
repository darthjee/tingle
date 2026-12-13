# Reuse the catalog read in show.sh
`show_installed` runs `module_block_findings "$NAME"` before its own `catalog_read`, so for a module with a source origin the catalog is now read twice, and a corrupt-cache warning would be printed twice.

- In `show_installed`, call the lazy reader from `report.sh` (e.g. `report_catalog_read`) instead of `catalog_read` directly, so the catalog is read at most once per run. `show_catalog_only` can keep calling `catalog_read` (no findings run there), or use the same reader for consistency.
- The new finding appears among the block findings printed by `print_findings`, above the catalog part; the catalog part (`print_catalog_part`) is unchanged and still shows both hashes.
- Update the header's *What it reads* if the wording about who calls `catalog_read` changes.

## Files to Change
- `shell/module/show.sh` — use the shared lazy catalog read in `show_installed`; header touch-up if needed.
