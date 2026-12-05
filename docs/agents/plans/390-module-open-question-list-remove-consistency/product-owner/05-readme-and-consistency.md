# README and final consistency pass
Close the open questions in `README.md` and check the specs against each other.

- Remove the six #390 rows from `## Open questions` → `### With an issue`, and
  add one row to `### Resolved`: "`list`/`remove` consistency", a short
  summary of topics 1 to 6 with links to the sections that now hold the rules,
  and `#390`.
- Update the shared text that the answers touch: Hub verbs (done in step 01, check
  it), Trust model ("Planted staging entries" and symlinks), the `tingle module
  check` text that says a symlinked folder is corrupt, the layout bullet that
  lists the staging names, and the intro line that says the specs do not answer
  open questions (if it still holds).
- Update the deviations list only if an answer deviates from #364.
- Final pass: `grep -rn "#390" docs/agents/specs/module/` must show no
  `> **Open question:**` marker, and only the intended links; check that the
  texts of the messages and findings are identical wherever they appear; check
  that every relative link and anchor added by steps 01 to 04 resolves.

- **Order and hand-off (issue section 12).** Steps run in the numbered order, so
  each cross-reference points at text that already exists. Do not post comments
  on #393 to #397 from this issue; the issue body's table maps each topic to the
  implementation issues (#393 loader, #394 install guard, #395 `install`, #396
  `list`, #397 `remove`), and a comment can follow once the specs merge.
- Nothing is deferred: no answer is "not now", so no deferral note is needed.

## Files to Change
- `docs/agents/specs/module/README.md` — open-questions table, resolved row, trust model, layout and symlink text.
- `docs/agents/specs/module/*.md` — only the fixes the consistency pass finds.
