# Verify against the acceptance criteria

Run the issue's review checklist:

1. `grep -rn "Do modules carry a signature" docs/agents/specs/module/` returns nothing.
2. Every hit of `grep -rn "#372" docs/agents/specs/module/` is in the `### Signing` subsection, the *Resolved* row, the "accepted limitations (signing deferred)" lines, the overview and merge-order mentions, or the two yanked/advisory-flag cross-references. No "left to #372" or "until #372 is answered" remains.
3. The `Signing` row is gone from *With an issue* and present under *Resolved*.
4. `README.md` has a `### Signing` heading, and every `#signing` / `README.md#signing` link points at it.
5. `git diff --stat origin/main` touches only `docs/agents/specs/module/` (plus the issue and plan files of this branch).

## Files to Change
- None (verification only).
