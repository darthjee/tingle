# Consistency pass
Check the whole folder after the edits:

- `grep -rn "#389" docs/agents/specs/module/`: no `> **Open question:**` marker
  remains for #389, and the only #389 references left are the Resolved row and
  "see #389" links.
- `grep -rn "non-zero" docs/agents/specs/module/`: every remaining "non-zero"
  that concerns `tingle module` is either intended (for example, a dispatched
  command's own status) or replaced with 1 or 2.
- Every new anchor (`#usage-errors-and-help`, `#completion`) resolves, and
  `catalog.md`'s "completion never reads `sources/` or the cache" rule still
  agrees with the Completion section (it concerns the loader and the
  completion hub; module completion also reads neither).
- `docs/agents/specs.md` needs no change: the folder is unchanged.

## Files to Change
- `docs/agents/specs/module/*.md` — fixes found by the pass only.
