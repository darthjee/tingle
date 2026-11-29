# Verify the specs
Check the result before committing:

- `grep -n "#371" docs/agents/specs/module/*.md` shows no
  `> **Open question:**` line, and the remaining mentions are links to the
  outcome.
- The `## Open questions` table has no Curation row; `### Resolved` has it,
  linking `#curation`.
- `grep -n -i -E "verified|approved|audited|\bsafe\b" docs/agents/specs/module/*.md`
  finds nothing describing default-source modules (other uses, e.g. "safe"
  about promotion to core, are fine if they don't describe module quality —
  prefer rewording them anyway).
- Every new in-file link (`README.md#curation`, `README.md#trust-notices`)
  resolves to an existing heading.
- Feature specs do not contradict the README (the README wins).

## Files to Change
- none (verification only).
