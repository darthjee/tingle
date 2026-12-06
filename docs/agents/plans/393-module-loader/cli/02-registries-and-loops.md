# Two registries and their loops
Replace today's single glob/`jq empty`/per-field loop with the spec's "The two loops" block:

- Glob `commands/*.json` and `commands/vendor/*.json` under `nullglob`; no core map is still fatal.
- Vendor loop: validate each file's module name before the sort; warn (control characters as `?`) and record it in `skipped_modules`/`skipped_reasons` when invalid.
- Sort both lists with `LC_ALL=C sort` inside `set -f` … `set +f`.
- `register_core_map`: fatal on a missing `ok` header with the unchanged error; first core map wins silently; empty names ignored.
- `core_count` assigned once between the loops.
- `register_vendor_map`: whole-or-nothing, with validation order header → name → collision (core vs module) → path → not empty. One warning per skipped map, recorded for `--status`, return 0.

The loader never stats vendor files and never reads `module.json` or `.tingle-integrity.json`.

## Files to Change
- `bin/tingle` — replace the loading section with the two loops, `register_core_map` and `register_vendor_map`.
