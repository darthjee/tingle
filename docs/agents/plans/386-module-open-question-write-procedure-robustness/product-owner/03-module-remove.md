# module-remove.md: trash removal order, lock, writability

- **Before the drift guard.** `remove` takes the lock, checks writability (the root, `commands/vendor/`, `vendor/`) and runs the recovery step (link to install-guard.md). This all happens before anything is deleted, so a name that left only a `.tingle-old` becomes an orphan folder and is removed.
- **Removal order.** Replace it with the three steps:
  1. delete the map (unchanged; a failure deletes nothing else);
  2. rename `vendor/<name>/` to `vendor/.<name>.tingle-trash/`;
  3. delete `.tingle-trash`.

  Then:
  - explain why the name is not `.tingle-old`;
  - a failure at step 3 is a warning with exit 0;
  - a failure at step 2 leaves an orphan folder whose record still matches, so the retry needs no `--force`;
  - keep the existing "cut off between the steps" guarantee, updated for the three steps.
- **Dry run.** `remove --check` takes no lock, reports a live lock as the refusal, runs the writability tests, and simulates the recovery step, printing the same `Would recover …` line as `install`.
- **Messages.** Add lock busy, folder not writable, the staging-entry refusal, and the stderr warning for a leftover `.tingle-trash`.
- **Exit codes and edge cases.** Add the matching rows. Remove both `#386` markers (writability and lock). The `#390` markers stay.
- **Tests.** Add the trash order, a step-3 failure, recovery before removal, the lock, and writability.

## Files to Change
- `docs/agents/specs/module/module-remove.md` — the steps before the drift guard, the removal order, dry run, messages, exit codes, edge cases and tests, with the `#386` markers removed.
