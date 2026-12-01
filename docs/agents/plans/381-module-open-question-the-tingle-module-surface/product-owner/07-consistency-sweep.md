# Consistency sweep

Check the result as a whole:

1. `grep -n "#381" docs/agents/specs/module/*.md` finds only links to #381 in the *Resolved* row and in the surface section: no `> **Open question:**` marker and no "belongs to #381" or "left to #381" phrasing.
2. Every recovery or remedy text that replaces a module includes `--force` wherever the drift guard would refuse without it (`list` findings, `check` output, the README recovery text).
3. Every new anchor (`#the-tingle-module-surface` and its subsections) resolves, and the cross-file links between the specs point at existing headings.
4. Terms are consistent across files: "replacement request" means `--replace`, "drift guard", "`--check` (dry run)" and "`tingle module check`".
5. The other issues' markers (#378, #380, #385, #386, #387, #388, #389, #390, #391, #400) are untouched, except where a marker sentence named #381 and now names the decided behaviour.
6. `docs/agents/specs.md` needs no change, since the topic folder is unchanged. Confirm this.

## Files to Change
- `docs/agents/specs/module/*.md` — fixes found by the sweep only.
