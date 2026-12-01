# catalog.md: fetch outside the lock

- Replace "Locking against concurrent `install`, `remove` and `tingle update` is left to #386" and its marker with the outcome:
  - the fetch step, check 0 and the snapshot run before the root lock is taken, because they read only the source and a temporary folder outside the install root;
  - a slow or hanging download never blocks `tingle update`, `install` or `remove`;
  - the lock is taken right before the recovery step (link to install-guard.md).
- **Install-by-name tests.** Add that the lock is not held during the fetch.

## Files to Change
- `docs/agents/specs/module/catalog.md` — the locking note, and one install-by-name test.
