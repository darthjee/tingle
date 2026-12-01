# module-install.md: command-level behaviour and messages

Bring `tingle module install` in line with step 01.

- **Replacement.**
  - Replace the paragraph "An interrupted replacement can leave the old map pointing at missing or different files…" and its `#386` marker with the outcome: the next `install` or `remove` of the name rolls the old code back before the guard chain runs (link to the recovery step in install-guard.md).
  - In the "Retrying an interrupted fresh install" bullet, note that the recovery step deletes the leftover staging folders.
- **Messages.**
  - Add the refusals: lock busy (`tingle module install: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`, plus the hand-removal hint); folder not writable (`tingle module install: <folder> is not writable; fix its permissions`); a symlink or non-folder staging entry (word it in the same `<what>; <what to do>` shape, naming the entry).
  - Add the stderr warning for a failed step 6.
  - Add the `--check` line `Would recover <name> from an interrupted replacement`.
  - Lock path, pid and folder names are printed sanitized.
- **Exit codes.**
  - Add the rows: a failed write step (non-zero, rolled back, nothing written); lock held (non-zero, nothing written); a failed step 6 (0, with a warning).
  - Remove the `#386` failed-write marker. The `#389` marker stays.
- **Edge cases.**
  - Add rows for a replacement interrupted between steps 3 and 4 (rolled back by the next run), lock held, stale lock, non-writable folder, a source that ships a `0555` folder, and `--check` while the lock is held.
  - Remove the `#386` concurrency marker.
- **Tests.** Add the command-level assertions from the issue's Testing strategy that are not already covered by "every case of the install guard chain tests holds".

## Files to Change
- `docs/agents/specs/module/module-install.md` — Replacement, Messages, Exit codes, Edge cases and Tests, with the `#386` markers removed.
