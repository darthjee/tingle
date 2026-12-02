# Alternatives, merge order, dependencies and open questions

In `docs/agents/specs/module/README.md`:

- **`### Alternatives considered`:** add a `#### Compatibility alternatives` block ([#376](https://github.com/darthjee/tingle/issues/376)), in the style of the #374 block. List the six alternatives from the issue, each with its verdict:
  1. No declaration (Rejected).
  2. A check in the loader (Rejected).
  3. Warn only at install (Rejected).
  4. A range or a maximum (Rejected).
  5. A declaration in the map or in the index only (Rejected).
  6. An override flag (Rejected).

  Also note that the "Index versions" question of #400 decides whether an index entry repeats the key.
- **`## Merge order`:** add the compatibility sub-issue ([#424](https://github.com/darthjee/tingle/issues/424)). It stands outside the numbered chain and merges after #396 (and after #415 for its `show` part). Like the rest of the epic, it merges before the release.
- **`### Dependencies`:**
  - Add a row for #424: it depends on #394, #396, #421, Metadata (#391), and #415 for `show`.
  - In the "Non-blocking" paragraph, replace `#376` with a note that #376 is resolved and adds #424, which blocks no other sub-issue.
- **`### Shared work` / `## Documentation to be written`:** add to the `docs/guides/module.md` row that the guide documents `min_tingle_version` for module authors (owned by #424, or by #398 if the guide is not written yet).
- **`## Open questions`:**
  - Remove the Compatibility row from `### With an issue`.
  - Add a row to `### Resolved`, in the existing style: "Compatibility | Optional `min_tingle_version` (minimum only) in `module.json`, checked by the install guard chain (refuse; warn and proceed when tingle's version is unknown), never by the loader; `list` reports a violation after a downgrade. Implemented by [#424](https://github.com/darthjee/tingle/issues/424). See [Compatibility](#compatibility). | [#376](https://github.com/darthjee/tingle/issues/376)".

## Files to Change
- `docs/agents/specs/module/README.md` — alternatives, merge order, dependencies, documentation table and open questions.
