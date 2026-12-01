# Issue: module: open question — write-procedure robustness

## Description
Resolve a group of related open questions of the module design (parent #364): **Write-procedure robustness**.

How writing and removing a module behaves when a replacement is interrupted, a write step fails, two writes run at the same time, or a folder is not writable. The specs fix the order of the writes (code first, map last) and the interruption guarantee, and leave these cases open.

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Interrupted replacement | How is an interrupted replacement recovered, given that the next install first deletes `.tingle-old` (possibly the only copy of the old code) and finds no folder to move aside? | install guard chain, `install`, `list` |
| Failed write | When a write step fails without the process being killed, are the staged files removed and the old folder restored? | install guard chain, `install` |
| Concurrency | Do `install` and `remove` take a lock against each other and against `tingle update`? | install guard chain, `install`, `remove` |
| Writability | Which folders are checked for writability (the install root, `vendor/`, `commands/vendor/`), and does `remove` check them too? | install guard chain, `remove` |

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled, and they block the implementation of the install guard chain (#394). One gap is a data-loss bug in the specified write procedure itself: a replacement cut off between moving the old folder aside and moving the new one in leaves the old code only in `.tingle-old`, and the next install deletes it in its first step.

## Expected Behavior
- `docs/agents/specs/module/` is updated with the decisions under [Solution](#solution): each becomes normative text, the inline `> **Open question:**` markers for these four questions are removed, and their `README.md` `## Open questions` entries are each replaced by a link to this issue and its outcome.
- Every decision records the alternatives considered and the reason for the choice (already captured below, to be carried into the specs).
- None of the four answers is deferred.
- The code each answer needs belongs to the existing implementation issues (the install guard chain, #394, and the `remove` implementation); no separate implementation issue is spawned. This issue changes only the specs.

### Scope

In scope: spec changes only, under `docs/agents/specs/module/`:

- `install-guard.md`:
  - the recovery step, which replaces write-procedure step 1;
  - rollback at each failed step, and signal handling;
  - `u+w` on staged folders;
  - check 10 widened to the root, `vendor/` and `commands/vendor/`;
  - where the lock is taken in the chain (after fetch, check 0 and the snapshot);
  - the interruption guarantee table, edge cases and tests.
- `module-install.md`: replacement, messages (lock busy, folder not writable, `Would recover …`, the step-6 warning), exit codes and edge cases.
- `module-remove.md`: the `.tingle-trash` removal order, the lock and writability.
- `module-list.md`: the `interrupted replacement` finding.
- `catalog.md`: the locking note, and that the fetch step runs outside the lock.
- `README.md`:
  - the `## Open questions` entries, each replaced by a link to this issue and its outcome;
  - that `tingle module check` does not take the lock.

### Out of scope
- Any code change. Moving the lock helper out of `install/update.sh`, and taking the lock, recovering and rolling back in `install` and `remove`, belong to the install guard chain implementation (#394) and the `remove` implementation.
- The exact non-zero exit statuses: #389.
- Cleaning leftovers of other names, reporting a leftover staged map, and symlinked vendor entries: #390.
- Where the shell tests live and what runs them: #382.
- Moving the map inside the module folder: not pursued (see Alternatives to the overall approach).
- The other open questions, each of which is tracked by its own issue under #364.

### Responsible agent

 `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution

### Interrupted replacement

**Analysis.** Of the interruption points in the write procedure, only one loses data. A replacement cut off between step 3 (rename `vendor/<name>/` to `vendor/.<name>.tingle-old/`) and step 4 (rename `.tingle-new` to `vendor/<name>/`) leaves:

- no `vendor/<name>/`;
- a complete `.tingle-old` holding the old code;
- a complete `.tingle-new`;
- the old map, still registered.

Today the next install's step 1 deletes `.tingle-old`. The name then looks like an orphan map, so `--replace` goes ahead without a drift guard, and the old code is lost for good. That matters because it may not be fetchable again: a `--path` install, or a version the catalog no longer serves.

The other cut-off points are safe:

- **During step 2:** the old module is intact.
- **Between steps 4 and 5:** the new folder's record matches its files, so a retry passes the drift guard.
- **Between steps 5 and 6, or partway through step 6:** the new module is installed.

**Decision: automatic rollback.** A new **recovery step** runs for the target name before the guard chain, in both `install` and `remove`.

- Step 3 is one atomic `rename`, so `.tingle-old` is always a complete copy. This rule tells the states apart without guessing:
  1. `.tingle-old` exists and `vendor/<name>/` does not: the swap never happened. Rename `.tingle-old` back to `vendor/<name>/` (roll back). The old module then works again with its old map.
  2. `.tingle-old` and `vendor/<name>/` both exist: the swap happened. Delete `.tingle-old`. This also covers a step 6 that was cut off partway through.
  3. Delete any leftover `.tingle-new`, and any leftover `.tingle-trash` (see Failed write).
- After this step, the guard chain sees a consistent module, and the drift guard of `--replace` (or of `remove`) runs on the restored old code as usual.
- The recovery step replaces the old step 1 of the write procedure ("remove any leftover `.tingle-new` and `.tingle-old`"). Step 1 is then left with nothing to do, or is dropped.
- **`--check`** writes nothing. It runs the checks as if the rollback had happened and prints an extra `Would recover <name> from an interrupted replacement` line, so `--check` still reports the status the real run would have.
- **`list`** stays read-only. It reports this state as its own finding: `interrupted replacement`, with the remedy `tingle module install --replace <name>` or `tingle module remove <name>`. Both commands recover first. It is not reported as a generic orphan map, because that finding would point at a fix that destroyed the old code under the old rules.

**Alternatives considered:**

- **Roll forward** (finish steps 4–6 from the staged `.tingle-new` when its integrity record is present). Rejected: it needs more state inspection, and it would complete a request whose source and flags the new run does not know.
- **Refuse and ask the user to fix it by hand.** Rejected: it pushes a mechanical, unambiguous repair onto the user.

**Interactions:**

- The recovery step writes, so it must run under the same lock as the rest of the write (see Concurrency).
- Cleaning staging leftovers of *other* names, and reporting a leftover staged map, stay with #390.

### Failed write

**Decision: full rollback.** When an `install` write step fails and the process is still alive, an EXIT trap undoes the work for whichever step had been reached. The command then exits non-zero with nothing written, and the refusal follows the usual `tingle module install: <what>; <what to do>` shape.

| Step that fails | Rollback |
|---|---|
| 2: stage, hash, write the record | Delete `.tingle-new`. |
| 3: move the old folder (or orphan folder) aside | Nothing moved; delete `.tingle-new`. |
| 4: rename `.tingle-new` into `vendor/<name>/` | Rename `.tingle-old` back to `vendor/<name>/` (on a replacement); delete `.tingle-new`. |
| 5: stage or rename the map | Delete the staged `commands/vendor/.<name>.json.tingle-new`. On a fresh install, delete the new `vendor/<name>/`. On a replacement, rename the new `vendor/<name>/` to `.tingle-trash`, rename `.tingle-old` back, then delete `.tingle-trash`. The old map was never touched (the rename is the only write to it). |
| 6: delete `.tingle-old` | Nothing to undo; see below. |

- **The rollback itself fails:** print what was left behind and say to retry. Every state a partial rollback can leave is one the recovery step (see Interrupted replacement) repairs on the next run.
- **Step 6 fails:** the new module is fully installed and works. `install` prints its normal `Installed …`/`Replaced …` line, warns on stderr that `vendor/.<name>.tingle-old/` was left behind (the next install or remove of that name deletes it), and exits 0.
- **Signals:** INT and TERM run the same rollback when they arrive during step 2. During the short rename steps 3–5 they are ignored, so the swap completes, as `install/update.sh` does for its swap phase. Only SIGKILL, a crash or a power loss can leave the in-between states, and the recovery step handles those.

**`remove`, partial folder deletion.** As specified, a `rm -rf` of `vendor/<name>/` that fails partway can delete some recorded files and keep the record, so a retry sees drift and needs `--force`. New removal order:

1. Delete `commands/vendor/<name>.json` (unchanged; if this fails, nothing else is deleted).
2. Rename `vendor/<name>/` to `vendor/.<name>.tingle-trash/` (one atomic rename).
3. Delete `vendor/.<name>.tingle-trash/`.

- The name is distinct from `.tingle-old` on purpose: the recovery step rolls a lone `.tingle-old` back, and it must never restore a folder the user removed. A leftover `.tingle-trash` is always safe to delete, and the recovery step deletes it.
- A failure at step 3 is a warning, not a failure: the module is already gone. `remove` exits 0.
- A failure at step 2 leaves an orphan folder whose record still matches, so a retry of `remove` works without `--force`.

**Alternatives considered:**

- **Cleanup only** (delete staged files, never move folders back). Rejected: a failure at step 4 or 5 would leave a broken module until the next run.
- **No cleanup at all, relying only on the recovery step.** Rejected: a plain failure, such as a full disk, should not leave a broken module behind.
- **A non-zero exit when step 6 fails.** Rejected: it would report a working install as a failure to scripts.
- **Not ignoring signals during steps 3–5.** Rejected: unwinding a half-done swap in reverse adds failure modes to a window of a few renames.

### Concurrency

**Decision: one lock for the whole install root, shared with `tingle update`.**

- **The lock.** `install` and `remove` take `<root>/.tingle-update.lock/`, the lock `install/update.sh` already takes, with the same protocol:
  - an atomic `mkdir`, with the owner's pid written to `pid` inside it;
  - a lock whose process is gone, or that has no pid file, is stale: it is cleared with a message and taken.

  The helper moves out of `update.sh` into a shared library, so there is only one copy of the protocol. Keeping the existing name means a `tingle update` from an already-released version also serializes against module writes.
- **Why one lock for the whole root, and not one per module:**
  - The collision check reads every map, so two installs of *different* names can both claim the same command.
  - `remove` frees commands that another install's check depends on.
  - `tingle update` rewrites the core maps under `commands/`, which the collision check also reads.
- **Held by a running process:** refuse at once and never wait, as `update` does. The text is `tingle module <install|remove>: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`, and the exit status is non-zero. The exact status belongs to #389.
- **Scope:** `install` and `remove` take the lock right before the recovery step, and hold it through guard checks 1–11 and every write step. Nothing the checks read can change between the check and the write. An EXIT trap releases the lock, and it is released after any rollback.
- **Fetch stays outside the lock.** For an install by name, the catalog fetch step, check 0 and the snapshot run *before* the lock is taken. They read only the source and a temporary folder outside the install root, and a slow or hanging download must not block `tingle update`, `install` or `remove`.
- **Commands that never take it:**
  - **`install --check`** writes nothing, so it does not create a lock directory. If a live lock is present, it reports the refusal the real run would get.
  - **`tingle module list`, `tingle module check` and the loader** are read-only and lock-free. They may briefly see an in-flight state. The renames and the map-last order keep that state harmless (no map whose code is missing on a fresh install), and the findings go away once the writer finishes.

**Alternatives considered:**

- **A new generic `.tingle.lock`.** Rejected: older releases of `update.sh` would not see it, so `update` would need to take both locks during a transition.
- **A lock only for module commands.** Rejected: it leaves the collision race with the core maps that `update` rewrites.
- **One lock per module name.** Rejected: it does not cover the collision check, which spans every map.
- **Waiting with a timeout.** Rejected: it needs a polling loop and a timeout that cannot be configured, for a personal tool where a clash is rare and a retry is cheap.
- **Locking only the write steps.** Rejected: it leaves a race between the check and the write (TOCTOU) on the collision check.
- **Readers taking the lock.** Rejected: `list` and `check` would then write, and would need a writable root.

**Code.** Moving the lock helper into a shared library, and taking the lock in `install` and `remove`, is part of the install guard chain implementation (#394) and the `remove` implementation. No separate issue is needed.

### Writability

**Decision: check the install root, `vendor/` and `commands/vendor/`, in both `install` and `remove`.**

- **Install root:** tested with `test -w` *before* taking the lock. A non-writable root is then refused with a clear writability message rather than "could not take the lock". Taking the lock (`mkdir`) is itself a real write to the root, so it confirms the test.
- **`vendor/` and `commands/vendor/`:** each is tested with `test -w`. When one is absent, the folder that would create it is tested instead: the root for `vendor/`, and `commands/` for `commands/vendor/`.
- **Order:** check 10 runs after the lock is taken and the recovery step has run, and before anything else is written. The root test is the one exception, and runs before the lock as above. Refusal shape: `tingle module <install|remove>: <folder> is not writable; fix its permissions`.
- **`test -w` is advisory.** It can be wrong for a read-only mount, ACLs, or the root user. A write that still fails goes through the Failed write rollback, so the result is still "nothing written".
- **`remove`** runs the same check on the root, `commands/vendor/` (to delete the map) and `vendor/` (to rename the folder to `.tingle-trash`) before it deletes anything. It never deletes the map and then fails to move the code aside.
- **Same-parent renames** (steps 3–4, the trash rename) need write permission on `vendor/` only, not on the folder being moved, so `vendor/<name>/` itself is not checked.
- **`install --check`** runs the same tests and reports the refusal the real run would get.

**Staged folders are made owner-writable.** Step 2 already strips setuid, setgid and sticky. It now also adds `u+w` to every staged **folder**; files keep their `rwx` bits as shipped. Without this, a module that ships a read-only folder (for example `0555`) installs fine but cannot be deleted. Every later step 6 and `remove` would then leave a `.tingle-old` or `.tingle-trash` behind. Folder modes are not part of the integrity record, which hashes file contents only, so this changes no hash.

**Alternatives considered:**

- **Checking the root only, as specified before.** Rejected: a non-writable `vendor/` or `commands/vendor/` would only be caught by the rollback, with a less specific message.
- **Probe writes** (create and delete a file in each folder). Rejected: an extra write that needs its own cleanup on interrupt, for little gain over `test -w` backed by the rollback.
- **No check in `remove`.** Rejected: a non-writable `vendor/` would leave an orphan folder after the map is gone.
- **`u+w` on files too.** Rejected: deletion depends only on folder permissions, and it changes more of what the author shipped.

### Alternatives to the overall approach

The chosen approach keeps the specified two-part layout: code in `vendor/<name>/`, map in `commands/vendor/<name>.json`. It makes the layout robust with:

- a recovery step;
- a rollback trap;
- the lock shared with `tingle update`;
- writability checks.

It reuses the patterns `install/update.sh` already uses. Each topic above records its own rejected alternatives. These were weighed against the approach as a whole and rejected:

- **An intent journal.** A `vendor/.<name>.tingle-txn` file would record the operation and the step reached, and recovery would read it to roll back or forward. Rejected: every move is one atomic rename, so the on-disk state is already unambiguous (see Interrupted replacement). A journal adds a file format and new failure modes without adding information.
- **The map inside the module folder.** The loader would glob `vendor/*/commands.json` and `commands/vendor/` would go away, so code and map would move in one rename and a replacement would be atomic. Rejected **for this issue**, as out of scope: it reopens the loader, the registry layout, the "either half takes the name" rules, `list` and `remove`, all settled by #364/#367.
- **A symlink swap.** `vendor/<name>` would be a symlink to a versioned folder and be replaced atomically. Rejected:
  - an atomic rename over a symlink needs `mv -T`, which the BSD `mv` on macOS lacks;
  - symlinks under `vendor/` are refused or still open elsewhere (#390);
  - it would still not be atomic with the map.
- **Documenting a manual recovery only.** Rejected: it leaves the data loss of an interrupted replacement in place.

### Edge cases

**Decided:**

- **Pid reuse.** A stale lock whose pid now belongs to an unrelated live process is refused as busy. `tingle update` behaves the same today. This is accepted as a limitation. The busy message names the lock path and adds that it can be removed by hand if no tingle operation is running.
- **Two processes clearing the same stale lock.** A clears the lock and takes it; B, which also judged it stale, then deletes A's fresh lock and takes it too. To prevent this, a stale lock is cleared by an atomic rename to `<lock>.stale.<pid>`, which is then deleted, so only one clearer wins. Each clearer then retries the `mkdir`. The helper is shared, so this also fixes the same race in `tingle update`.
- **A signal during the rollback.** INT and TERM are ignored for the whole rollback, which is a few renames and deletes.
- **Step 5 rollback on a replacement.** Deleting the new tree in place can fail partway and leave half a folder where `.tingle-old` must go back. Instead: rename the new `vendor/<name>/` to `.tingle-trash`, rename `.tingle-old` back, then delete the trash. This is the same pattern `remove` uses.

**Already handled by the decisions above (recorded for the tests):**

- **`vendor/<name>/` deleted by hand while a `.tingle-old` from a failed step 6 remains.** Recovery brings the old code back. This is harmless: recovery runs only at the start of `install --replace` or `remove`, which then overwrite or delete it, and the drift guard checks it against its own record.
- **An interrupted replacement of an orphan folder (no map).** The rollback restores the orphan folder, so the state is unchanged.
- **`remove` of a name that left only a `.tingle-old`.** Recovery turns it into an orphan folder, which `remove` then deletes.
- **A lock holder killed by SIGKILL.** The lock goes stale (its pid is gone) and the next run clears it.
- **A shared install root on a network filesystem, used from several hosts.** A pid only means something on the host that wrote it. This is a known limitation: tingle does not support locking across hosts.

### Backward compatibility

- **No on-disk module state exists yet.** Modules are not implemented, so changing the write procedure, the removal order or check 10 needs no migration. These are spec changes only.
- **The lock is unchanged on disk.** It keeps the same path (`<root>/.tingle-update.lock/`) and the same `pid` file, so `tingle update` and the module commands see each other.
- **Mixed versions.** `tingle update` runs the *downloaded* release's `installer.sh`, so whenever module commands exist, the update code that runs already has the shared lock helper. The only exception is a downgrade with `tingle update` to a release from before modules. That runs the old stale-lock clearer (`rm -rf`) and has the race described under Edge cases again; this is accepted as negligible.
- **Stale-lock clearing changes in `update`.** It now uses an atomic rename and then deletes (see Edge cases). This is a change in `update`'s internals that users do not see.
- **`tingle update`'s busy message is generalized.** Once the lock is shared, the holder may be a module command, so `another update of '<target>' is in progress` would mislead. It becomes `another tingle operation on '<target>' is in progress (pid <pid> holds '<lock>'); nothing was changed`, plus the hint from Edge cases that the lock can be removed by hand if no tingle operation is running. The change is made in `install/update.sh`, the header of `install/installer.sh` and `docs/guides/update.md` (Another update in progress), as part of the code work (#394), not in this issue.
- **Rejected:** keeping the old message (wrong when a module command holds the lock), and writing the operation name into the lock beside the pid (a second field in the lock format for a rare message).

### Testing strategy

Where the tests live and what runs them belongs to #382. This issue sets what the spec test lists must cover, and how the hard cases are produced reliably.

**Coverage added to the test lists** of `install-guard.md`, `module-install.md`, `module-remove.md` and `module-list.md`:

- **Recovery.** Each interrupted state is built directly on disk, never by racing a real kill:
  - `.tingle-old` with no `vendor/<name>/`;
  - `.tingle-old` and `vendor/<name>/` both present;
  - a lone `.tingle-new`;
  - a lone `.tingle-trash`;
  - only a `.tingle-old`, with neither map nor folder.

  For each state, assert what each command does:
  - `install --replace` and `remove`: the recovery, then the normal result;
  - `install --check`: the `Would recover …` line, with the tree byte-identical before and after;
  - `list`: the `interrupted replacement` finding.
- **Rollback.** Each of steps 2, 3, 4 and 5 is made to fail, on both a fresh install and a replacement. Assert a non-zero exit and a tree identical to before the run, including the `.tingle-trash` path of the step-5 rollback. A step-6 failure gives exit 0, the success line, the warning, and a leftover `.tingle-old` that the next run deletes.
- **Signals.** TERM during step 2 rolls back. TERM during steps 3–5 is ignored and the install completes. TERM during the rollback does not interrupt it.
- **Lock:**
  - a lock held by a live pid is refused with the busy text, and nothing is written;
  - a dead pid, or a missing pid file, is cleared with a message and taken;
  - `<lock>.stale.*` leftovers are removed;
  - `install --check`, `list`, `check` and the loader never create the lock, and `--check` reports a live lock;
  - the fetch step runs before the lock is taken;
  - `tingle update`'s generalized busy message.
- **Writability.** For `install` and `remove`, each of these is refused before anything is written: a non-writable root, `vendor/`, `commands/vendor/`, and `commands/` when `commands/vendor/` is absent.
- **`u+w`.** A module that ships a `0555` folder installs with owner-writable folders, files keep their bits, the integrity record is unchanged, and the module can be replaced and removed with no leftovers.

**Failure and signal injection uses `PATH` shims.** Tests put fake `mv`, `cp` and `rm` first on `PATH`. A fake fails, or sends TERM to its parent, only when its arguments match the step under test (for example a destination of `vendor/<name>`), and otherwise runs the real tool. The shipped code has no test hooks. This needs the write steps to call these external tools, not bash builtins or functions that wrap them in-process, and the specs state this as a rule for the implementation. **Rejected:**
- a test-only `TINGLE_TEST_FAIL_STEP` variable, which ships a test hook in production code;
- failing steps through permissions only, which cannot reach steps 4 and 5 independently and does not work as root.

**Permission tests run as a user other than root.** Writability and `u+w` tests cannot fail as root. The spec requires them to run as a user other than root: the harness (#382) provides one, for example a test user in the Docker image. When run as root they fail loudly instead of passing or skipping silently. **Rejected:** skipping them under root, because Docker-based CI would then never run them.

**Platforms.** Traps, `trap '' INT TERM` and `mkdir` locking are checked on bash 3.2 (macOS) and bash 5.x (Debian), like the technical checks. How both are run belongs to #382.

### Performance and security

**Performance:**

- The lock is held through checks 1–11 and the write steps. The slowest part is the drift guard's re-hash, which grows linearly with the module's size and can briefly hold up a `tingle update`. This is accepted. The network fetch runs outside the lock (see Concurrency).
- The recovery step costs a few `stat` calls. A rollback is a few renames, plus one tree deletion in the worst case. The tree is copied only once, at step 2.

**Security:**

- **A planted lock as a denial of service.** On a shared install root, a `.tingle-update.lock` holding the pid of a long-lived process (for example `1`) blocks module commands and `tingle update` for good. This is accepted: whoever can write the install root can already plant code, which is the trust boundary set by the [trust model](README.md#trust-model). The busy message says how to clear the lock by hand (see Edge cases).
- **Planted staging entries.** The recovery step rolls back a `vendor/.<name>.tingle-old` only when it is a real folder: a directory, and not a symlink. If any staging entry is a symlink or not a folder, the run refuses with a message naming it and deletes nothing. The staging entries are `.tingle-old`, `.tingle-new`, `.tingle-trash` and the staged map `commands/vendor/.<name>.json.tingle-new`. Every deletion of a leftover uses the exact path built from the validated module name, and never follows a symlink. Symlinked vendor entries in general stay with #390.
- **`u+w` never widens access.** Staging adds only the owner write bit to folders, never a group or other bit. The owner is whoever ran the install, who can already write there.
- **The lock's pid file is untrusted.** As in `update.sh` today, only an all-digit value counts as a pid, and anything else makes the lock stale. The lock path and pid are printed with control characters replaced, per [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal).

## Benefits
- No interruption or failure can lose the only copy of a module's old code.
- A failed `install` or `remove` leaves the install root as it found it, or in a state the next run repairs on its own.
- `install`, `remove` and `tingle update` cannot interleave, closing the collision race on command names.
- Permission problems are refused up front with a clear message instead of failing partway.
- It reuses the lock and trap patterns `tingle update` already ships, and fixes that lock's stale-clear race on the way.
