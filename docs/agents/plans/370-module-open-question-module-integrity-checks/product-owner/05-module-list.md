# module-list.md: integrity findings

1. **What it reads.** Add rows: `vendor/<name>/.tingle-integrity.json` (integrity findings and the recorded origin); `sources/cache/` (only to compare an installed module's recorded zip hash — never fetched, never refreshed).
2. **Findings.** Add three rows (exit status stays 0):
   - Missing integrity record — `vendor/<name>/` has no `.tingle-integrity.json` — install it again as a replacement.
   - Corrupt integrity record — not valid JSON, unknown `format`, or wrong shape — install it again as a replacement.
   - Index changed for an installed version — the record's `source` is a source (not `path`) whose local cache lists the same name and `version` with a different `sha256` — check with the source, then install again as a replacement.
   Bullets: commands still run in every case; if the source or the entry is no longer in the cache, nothing is reported; `list` never re-hashes, so changed or extra files are reported only by the explicit check (CLI owned by #381: changed and missing recorded files, extra files as information; the record never counts as extra); the existing "Missing file" finding still catches a deleted or non-executable command file. If `install` were ever to ship without the record, this finding must be softened to an "integrity unknown" note until reinstall — state it as the ship-order rule from README.md.
3. **Metadata / authority.** For integrity, the record is authoritative; `module.json`'s `version`/`source` are never used for the comparison. Which value `list` displays as "the version" stays with #378/#391 — keep their markers.
4. **Tests.** Add: missing record flagged, exit 0; corrupt record or unknown `format` flagged; same version with a different `sha256` in the cache flagged, never for `source: "path"`; `list` output unchanged after a module file is edited (no re-hashing).

## Files to Change
- `docs/agents/specs/module/module-list.md` — all of the above.
