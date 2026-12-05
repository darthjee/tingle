# catalog.md, module-install.md and the consistency pass
Close the remaining references, then check the whole folder.

1. **`catalog.md`:** remove the `> **Open question:**` marker under `## Deferred`. If the paragraph needs it, add one line saying the `module.json` schema is settled in `README.md#module-metadata`.
2. **`module-install.md`:** where it lists `module.json` (layout, the forged-origin sentence, the `min_tingle_version` edge row, the untrusted-text bullet, the layout tests), make it consistent with the answer: mention check 2b where install refusals are listed, link `README.md#module-metadata` once, and add a test line for a non-string `version`/`description` being refused (it may just point to `install-guard.md` tests).
3. **`module-remove.md`:** the hand-placed module note about adding a `module.json` only needs a link to `README.md#module-metadata` if it states the required content.
4. **Consistency pass over `docs/agents/specs/module/`:**
   - `grep -n "Open question" docs/agents/specs/module/*.md` shows no line about `module.json`/#391;
   - `grep -n "391" docs/agents/specs/module/*.md` shows only links to the resolved answer, the merge-order dependencies and the Resolved row, with no "belongs to #391" or "#391's decision";
   - every `#module-metadata` link resolves to the new heading;
   - the wording "version, source, description" no longer appears.

## Files to Change
- `docs/agents/specs/module/catalog.md` — marker removed.
- `docs/agents/specs/module/module-install.md` — check 2b and a link to the schema.
- `docs/agents/specs/module/module-remove.md` — link, only if needed.
