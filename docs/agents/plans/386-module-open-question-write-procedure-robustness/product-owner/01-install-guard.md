# install-guard.md: recovery, rollback, lock, writability

This file owns the write procedure, so most of the decisions land here. Put each one into its section of the spec, using the issue's `## Solution` subsections (Interrupted replacement, Failed write, Concurrency, Writability, Edge cases, Testing strategy, Performance and security) as the source text.

- **Guard chain / order.** Say where the lock is taken:
  - after check 0, the snapshot and (for install by name) the catalog fetch;
  - right before the new recovery step;
  - held through checks 1–11 and every write step;
  - released by the EXIT trap, after any rollback.

  The root's `test -w` runs before the lock is taken.
- **Check 10 (Writability).** Widen it from "the install root" to the root, `vendor/` and `commands/vendor/`. When either of those is absent, test the folder that would create it (the root, or `commands/`). The test is advisory, and the rollback covers whatever it misses. Add the refusal shape `<folder> is not writable; fix its permissions`. Remove the `#386` writability marker.
- **New "Recovery step" subsection,** before the write procedure:
  - the rules for each state (lone `.tingle-old` → roll back; both present → delete `.tingle-old`; delete leftover `.tingle-new` and `.tingle-trash`);
  - why the rules are unambiguous (step 3 is one atomic rename);
  - it runs under the lock, in `install` and `remove`;
  - the symlink / not-a-folder refusal from Performance and security;
  - the alternatives (roll forward, refuse) as rejected.
- **Write procedure.**
  - Step 1 is replaced by the recovery step: drop it, or reduce it to a pointer.
  - Step 2 adds `u+w` (owner bit only) to every staged folder, next to the setuid/setgid/sticky stripping, and says folder modes are not in the integrity record.
  - Add the rule that the write steps call the external `mv`, `cp` and `rm` (needed by the `PATH`-shim tests).
  - Add the `vendor/.<name>.tingle-trash/` staging name.
- **New "Failed write and rollback" subsection:**
  - the rollback table for each step, with the step-5 replacement rollback through `.tingle-trash`;
  - a failed rollback points to retrying (the recovery step repairs it);
  - a failed step 6 is a success with a warning and exit 0;
  - signals: INT/TERM roll back during step 2, are ignored during steps 3–5, and are ignored for the whole rollback;
  - the rejected alternatives.

  Remove the `#386` failed-write and lock markers under the write procedure.
- **New "Lock" subsection,** or a pointer to the README section added in step 06:
  - the path and the `mkdir` + `pid` protocol;
  - the stale rule, with clearing by atomic rename to `<lock>.stale.<pid>`;
  - only all-digit pids count;
  - refuse at once with the busy text and the hand-removal hint;
  - readers (`--check`, `list`, `check`, the loader) never take it;
  - the known limitations: pid reuse, and roots shared across hosts on NFS;
  - the rejected alternatives (new lock name, a lock only for module commands, one lock per name, waiting, locking only the writes, readers locking).
- **Interruption guarantee.**
  - Replace "The next install of the same name removes the leftover staging folders" with the recovery-step behaviour.
  - Add that an interrupted replacement between steps 3 and 4 is rolled back on the next `install`/`remove` of that name.
  - Replace the `#386` interrupted-replacement marker with the outcome.
- **Dry run.** `--check` writes nothing and takes no lock. It reports a live lock as the refusal the real run would get. It simulates the recovered state and prints `Would recover <name> from an interrupted replacement`.
- **Edge cases table.** Add the rows from the issue's Edge cases section (both the decided cases and those already handled).
- **Tests.** Add the coverage from the issue's Testing strategy section:
  - recovery states built on disk;
  - each step 2–5 failing;
  - signals;
  - the lock;
  - writability;
  - `u+w`;
  - the `PATH`-shim injection rule, the non-root rule, and bash 3.2 and 5.x.

  The `#382` marker stays.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — guard-chain order with the lock, check 10, recovery step, write procedure (step 1, step 2 `u+w`, external tools, trash name), the failed-write rollback, the lock, the interruption guarantee, dry run, edge cases and tests. Removes every `#386` marker in the file.
