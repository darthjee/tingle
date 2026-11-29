# README.md: resolve the question, trust model, merge order

Make `README.md` state the integrity outcome and route readers to the feature specs.

1. **Overview and staging.** Replace "Out of scope: integrity beyond the index `sha256` (#370), …" with the remaining out-of-scope items only (signing #372, …). Integrity is now in scope.
2. **Merge order.** Remove #370 from the "Non-blocking, each additive over the first version" list. Add it as an input of rows 2 (#394), 3 (#395) and 4 (#396) in the dependency table, with a short reason: the integrity record must ship with the first `install`, so "Missing integrity record" is never raised for a legitimate install.
3. **Trust model — new `### Integrity` subsection** (after the sources bullets, before `### Curation`), normative:
   - Download integrity is the index `sha256` alone; a `.sha256` sidecar is optional for authors and ignored by tingle; there is no module `MANIFEST`. Rejected alternatives in one short list (mandatory sidecar; sidecar instead of index hash; author `MANIFEST`; loader re-hashing).
   - No mutable versions: an index `version` must be an exact version (pattern required of #400, see `catalog.md`); `latest` is never valid, as a version or as a pin; an entry's URL must point to immutable content (stated for authors, not detected).
   - The at-rest **integrity record** `vendor/<name>/.tingle-integrity.json`: purpose (drift detection, **not** tamper resistance — anyone who can write `vendor/` can rewrite it and already runs code as the user), computed by tingle over the accepted tree, never taken from the module. Format block (`format`, `source`, `version`, `zip_sha256`, `files[]`), the field rules (sorted `LC_ALL=C`, lowercase hex via `tingle_sha256`, relative paths, self-excluded), versioning (integer `format`; added fields allowed and ignored by readers; removals/meaning changes bump it; unknown `format` = corrupt; SHA-256 fixed by `format: 1`, changing it also bumps the index major `format`, no algorithm negotiation).
   - Who reads it: `list` (reads only), the explicit check (CLI owned by #381), never the loader, `--help` or completion. Link to `install-guard.md#write-procedure` and `module-list.md#findings`.
   - Threats covered / not covered as two short lists (tampered or swapped zip, truncated download, silent swap of a moving target, accidental local edits; versus a malicious source and rollback/freeze → #372, a deliberate local attacker, `--path` sources).
4. **Origin record.** In the Curation "Origin record" paragraph, state that the origin is stored as the `source` field of the integrity record (`default`, `<source name>` or `path`); keep the rule that `module.json`'s `source` is never used. Remove the sentence assigning the origin record's storage to #391/#385. In the format block, `version` and `zip_sha256` are `null` when `source` is `path`.
5. **Curation.** In "Released with tingle", drop the "#370 (integrity)" pointer as unresolved; link to the new Integrity subsection instead. Amend the edge case "`list` reads the installed state, never the catalog" to: `list` never fetches or refreshes the catalog; it reads the local cache only to compare an installed module's recorded zip hash. A module missing from the cache still produces no finding.
6. **Inline marker** after Trust notices: delete the #370 `> **Open question:**` line.
7. **Open questions.** Delete the Integrity row from `### With an issue`; add to `### Resolved`: `| Integrity | Index `sha256` only, no mutable versions, and a tingle-computed integrity record for drift detection. See [Integrity](#integrity). | [#370](https://github.com/darthjee/tingle/issues/370) |`.
8. **Feature specs / Backward compatibility.** If the Backward compatibility section lists module-side constraints, add: a module may not ship a top-level `.tingle-*` entry.

## Files to Change
- `docs/agents/specs/module/README.md` — all of the above.
