# module-remove.md: drift guard, flags, messages, tests

1. **Usage**:
   - `tingle module remove [--check] [--force] <name>`;
   - remove the `#381` marker and "That question decides any flag, any confirmation prompt and the message texts";
   - state that there is no prompt (`TINGLE_ASSUME_YES` unused, no tty needed).
2. **New `## Drift guard` section**, before *Removal order*:
   - re-hash `vendor/<name>/` against its record before deleting;
   - a changed or missing recorded file refuses the removal (stderr list, nothing deleted, non-zero) unless `--force` is given;
   - a missing, corrupt or unsafe-path record does **not** need `--force`, with the reason from the issue;
   - an orphan map has nothing to hash; an orphan folder with a record is checked;
   - extra files are not drift.
3. **Removal order**: replace "`remove` never reads it" with the fact that the drift guard reads the record before step 1. The record is still deleted with the folder.
4. **Dry run**: `--check` lists the halves that would be deleted and any drift, deletes nothing, and exits with the real run's status.
5. **Messages** (new section): `Removed <name> (commands: …)`, `Removed orphan map for <name>`, `Removed orphan folder vendor/<name>/`, `Would remove …`, the refusals `<name> is not installed`, invalid name and drift guard.
6. **Exit codes and edge cases**: add the drift refusal, `--check`, `--force` with no drift (no effect) and `--force` on an orphan map.
7. **Tests**: add the `module-remove.md` part of the issue's *Testing strategy*.

## Files to Change
- `docs/agents/specs/module/module-remove.md` — Usage, the drift guard, the removal order note, the dry run, messages, exit codes, edge cases and tests; the `#381` marker removed.
