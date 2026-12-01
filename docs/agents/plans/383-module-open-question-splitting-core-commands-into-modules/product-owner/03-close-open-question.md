# Close the open question
- `README.md` `## Open questions` → `### With an issue`: remove the Core split row.
- `### Resolved`: add a row `| Core split | One-time split of `linux`, `code_check` and `kube` into modules (each a future epic), then a one-way freeze; `install`, `uninstall`, `update`, `module` and the hub verbs stay core. See [Core split](#core-split). | [#383](https://github.com/darthjee/tingle/issues/383) |` (adjust the anchor to the heading chosen in step 01).
- `### Dependencies` (merge order): remove #383 from the non-blocking list, and add a sentence that the core split (#383) is resolved and adds no work to #364.
- Run `grep -rn "#383" docs/agents/specs/module` and confirm that no `> **Open question:**` marker for #383 remains, and that every remaining reference points to the resolved decision.

## Files to Change
- `docs/agents/specs/module/README.md` — `## Open questions`, `### Dependencies`.
