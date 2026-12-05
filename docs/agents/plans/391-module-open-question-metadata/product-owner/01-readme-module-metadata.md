# README: Module metadata section and resolution
`docs/agents/specs/module/README.md` holds the shared contract, so the schema is defined here once and the feature specs link to it.

1. **New `### Module metadata` section**, placed where the `> **Open question:**` marker now stands (just before `### Version visibility`). Remove that marker. The section holds:
   - the schema table (`name`, `version`, `min_tingle_version`, `description`: required, type, rule, owner issue);
   - the rules: a JSON object root; unknown keys ignored (allowed, never read, never displayed; `source` included); "present" means the key exists (`null` is the wrong type); duplicate keys: the last one wins (`jq` behaviour); no size limit; no `version` pattern; an empty `description` means none;
   - who reads it: the install guard chain (checks 2, 2a, 2b), `list` (findings only; it displays no metadata), `show` (displays `description`, the declared `version` and `min_tingle_version`), and never the loader;
   - backward compatibility: new optional keys can be added later and an older tingle ignores them; the type of a known key is frozen once released;
   - all values are untrusted text (see `### Untrusted text on the terminal`): validated before use, never interpolated into a shell command, and invalid values are described, never echoed.
2. **`#### Metadata alternatives`** under `### Alternatives considered`, next to `#### Version visibility alternatives`: no schema / only the keys tingle uses; a JSON Schema file; refusing unknown keys; ignoring wrong types without an install check; an `X.Y.Z` pattern for `version`; validation in the loader; the description in `list` (on its own line, or at the end of the header). Each is rejected, with the reason from the issue.
3. **Wording fixes that point at the answer:**
   - layout tree comment `metadata (required, with \`name\`; schema in #391)` → `metadata (required, with \`name\`; see Module metadata)`;
   - the `module.json` bullet under the source tree ("#385 owns only that constraint; every other key … belong to #391") → link to `#module-metadata`;
   - "The author's module-level metadata (version, source, description)" → "(version, description, min_tingle_version)", and add that a `source` key is ignored;
   - Version visibility: "must accept an optional string `version` key; its validation … is #391's decision" → "`version` is any string, with no pattern; a non-string value is refused at install (check 2b) and ignored by `show`, see Module metadata";
   - Compatibility: keep the "Constraint on #391 (agreed)" bullet, and add that #391 adopted it (link to the section);
   - Curation / origin record paragraph ("The schema of `module.json` belongs to #391") → link to the section;
   - the deferred-declaration bullets for dependencies and Docker images ("its schema would belong to #391") → "would be added as an optional key, see Module metadata".
4. **`### \`tingle module show\``:** replace "The place of metadata follows #391" with: it prints `description: <value> (module.json, set by the module author)` when `description` is a non-empty string, sanitized; it prints only known keys; it prints `! invalid module.json: <reason>` for an invalid file. Add tests: description printed and sanitized; empty or non-string description not printed; unknown keys not printed; an invalid file reported.
5. **Merge-order table (around line 254–261):** keep the `Metadata (#391)` dependencies, since the answer is still an input to those issues.
6. **Open questions:** remove the `Metadata file` row from `### With an issue`, and add a `Metadata` row to `### Resolved` with a one-line outcome (a JSON object with four known keys, unknown keys ignored; check 2b refuses non-string `version`/`description`; `list` flags an invalid file and displays no metadata; `show` displays the description) and a link to `#module-metadata` and #391.

## Files to Change
- `docs/agents/specs/module/README.md` — new `### Module metadata` section and `#### Metadata alternatives`; wording fixes; `show` section; Open questions → Resolved.
