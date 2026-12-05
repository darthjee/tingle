# Resolved row, dependencies and merge order

In `docs/agents/specs/module/README.md`:

- **Open questions → With an issue:** remove the Release guard row.
- **Open questions → Resolved:** add a row in the existing shape: `| Release guard | scripts/release_cli.sh build refuses root-anchored vendor/, commands/vendor/, sources/vendor/ and sources/cache/ paths; implemented by #NNN. See [Release guard](#release-guard). | [#392](https://github.com/darthjee/tingle/issues/392) |`.
- **Merge order → Dependencies table:** add a row `| Release guard (#NNN) | #421 |`.
- **"Non-blocking" paragraph (~line 276):** replace "and Release guard (#392)" with wording in the style of the Compatibility (#376) sentence: Release guard (#392) is resolved and adds [#NNN](https://github.com/darthjee/tingle/issues/NNN), which blocks no other sub-issue but merges no later than the sub-issue that adds `sources` to `INCLUDES`.
- If the docs-to-update table (~line 220–235) lists release-related docs, add a row for `docs/agents/tingle-release-zip.md` (the vendor guard), owned by #NNN.
- If the Cleanup (#398) dependency row lists every implementation sub-issue, decide whether #NNN belongs there, and add it if the cleanup must wait for it.
- Check the intro of `README.md` (~line 16) and any "N open questions" counts, and update them if they enumerate the open questions.

Finally, run `grep -rn '#392\|Open question' docs/agents/specs/module/` and confirm that no marker for this question remains.

## Files to Change
- `docs/agents/specs/module/README.md` — Open questions tables, Dependencies table, Non-blocking paragraph, and the docs-to-update table if applicable.
