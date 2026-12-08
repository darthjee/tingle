# Update README.md

Fold #400's decisions into the shared module contracts in `docs/agents/specs/module/README.md`:

- **Feature specs** table: add a `sources.md` row (feature "Sources", sub-issue "to be spawned under #364", with a summary).
- **Merge order** and the dependency table:
  - add the sources implementation (it depends on #395 and #421);
  - make Catalog (#401) and `show` (#415) depend on it, not on "#400, spec and implementation".
- **Layout** tree: add `sources/index/default.json` (the default index, in the repository), and note that `sources/default.json` points at it through the tag-pinned URL.
- **Subcommand table**: the `source …` row's spec column becomes [sources.md](sources.md), and its implementation column becomes the sub-issue to be spawned under #364.
- **Completion**:
  - the `source` verb and its `list|add|remove` subverbs are offered;
  - source names stay deferred, because completion never reads `sources/`.
- **Trust, Curation and Signing sections**: replace "#400 keeps / belongs to #400" wording with links to the decided rules in `sources.md`:
  - the ambiguity rule;
  - the default-source path and URL;
  - the release mechanism that pins the hashes in the default index;
  - unknown fields being ignored (which covers the `signature` field).
- **Version visibility**: note that #378's deferred "`list` flags updates" is unblocked, because an index lists one version per name. It stays deferred.
- **Open questions**:
  - remove the four #400 rows (source and index format, index versions, ambiguous names, private sources) from *With an issue*;
  - add one row per topic under *Resolved* with a short outcome and a link to `sources.md`;
  - delete the inline `> **Open question:** … (#400 …)` marker (around the trust-notice section).

## Files to Change
- `docs/agents/specs/module/README.md`: feature-spec row, merge order and dependencies, layout, subcommand table, completion, trust, curation and signing references, version visibility, open questions moved to Resolved.
