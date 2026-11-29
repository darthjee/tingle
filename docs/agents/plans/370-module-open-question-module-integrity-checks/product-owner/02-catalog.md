# catalog.md: version pattern, fetch hardening, record fields

1. **Requirements on #400.** Add: an entry's `version` must match a version pattern (semver-like `X.Y.Z`, optional pre-release/build; exact grammar is #400's) that excludes non-versions such as `latest`, `stable`, `main` or an empty string; a `sha256` is exactly 64 hex characters (case-insensitive, stored lowercase).
2. **Install argument.** Where `@version` is reserved, add that `latest` is never a valid pin once pinning ships.
3. **Fetch step contract.**
   - Step 5: compare full lowercase 64-hex strings, never by prefix; state that the hash is verified before step 6's `unzip -Z`, so nothing from an unverified zip is ever parsed.
   - New bullet under the table: no `.sha256` sidecar is ever requested; a `MANIFEST` or sidecar inside the zip is an ordinary module file.
   - Step 8: the fetch step hands the guard chain the entry's source, `version` and `sha256`, which the write procedure stores in the integrity record (link `install-guard.md#write-procedure`).
4. **Edge cases.** Refresh edge cases: an entry whose `version` fails the pattern (including `latest` in any casing) is invalid, so the whole index is rejected; an uppercase `sha256` is accepted. Install by name edge cases: same `version` republished with a different `sha256` → install uses the new hash (the index is the authority); `list` reports the change for installed copies (link `module-list.md#findings`); a URL that moves (`/releases/latest/`) is not detected, the hash mismatch surfaces it.
5. **Trust and hardening.** Link the hardening list to README.md's new Integrity subsection; add "sidecars are ignored" and "verify before parsing".
6. **Performance.** Add: hashing the zip once is negligible; the integrity record is never read by the loader, `--help` or completion.
7. **Tests.** Add to Refresh tests: `version` of `latest` / `LATEST` / `stable` / empty rejects the whole index and keeps the previous copy; an uppercase `sha256` is accepted and stored lowercase; a 63- or 65-character or non-hex hash rejects the index. Add to Install by name tests: a mismatch is reported before `unzip -Z` runs (a zip that would also fail the entry check reports the hash error); no sidecar is requested (stub HTTPS source that records requests — the same stub the other fetch tests use); the record holds the entry's source, `version` and `sha256`.

## Files to Change
- `docs/agents/specs/module/catalog.md` — all of the above.
