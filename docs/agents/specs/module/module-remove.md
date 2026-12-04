# Spec: `tingle module remove`

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#397](https://github.com/darthjee/tingle/issues/397).

The shared contracts are in [README.md](README.md). This is the fifth feature
in the [merge order](README.md#merge-order). The `tingle module` command itself
(registration, entrypoint and dispatch) is described in
[module-install.md](module-install.md#the-tingle-module-command).

## Usage

```
tingle module remove [--check] [--force] <name>
```

| Flag | Meaning |
|---|---|
| `--force` | Remove even when the [drift guard](#drift-guard) finds local changes. Same meaning as `tingle update --force`: go ahead over local edits. |
| `--check` | Dry run (see [Dry run](#dry-run)): report what would be removed, delete nothing. |

Flags follow the [flag syntax](README.md#flag-syntax) set by
[The `tingle module` surface](README.md#the-tingle-module-surface)
([#381](https://github.com/darthjee/tingle/issues/381)).

Usage errors ([#389](https://github.com/darthjee/tingle/issues/389)) exit 2,
detected by `shell/module/main.sh` before anything else runs, with the message
and the `remove` usage lines on stderr (see
[Usage errors and help](README.md#usage-errors-and-help)): a missing `<name>`
(`tingle module remove: missing <name>`), a second positional argument
(`unexpected argument '<x>'`) and an unknown option (`unknown option '<x>'`).
`remove --help` prints the usage lines and one line per flag on stdout and exits
0, and wins over every other check, before `--`.

There is no confirmation prompt: the command is the consent. `remove` stays
scriptable, needs no `/dev/tty`, and ignores `TINGLE_ASSUME_YES`.

Alternatives considered:

- **No prompt and no guard** (like `rm`): rejected, because local edits would be
  lost silently, with no undo.
- **A y/N prompt like `tingle update`:** rejected, because it gets in the way of
  scripts and of the orphan cleanup that [`list`](module-list.md) recommends.

## Implementation

`remove` is orchestrated by
[`module_remove_main <install_root> <name>`](install-guard.md#public-functions)
in `install/module.sh`, not in `shell/module/`
([#387](https://github.com/darthjee/tingle/issues/387)). It reads the
[request globals](install-guard.md#the-request) `MODULE_FORCE` and
`MODULE_DRY_RUN`. Its [lock](install-guard.md#lock), recovery step
([`module_recover`](install-guard.md#public-functions)) and drift guard
([`module_rehash`](install-guard.md#the-re-hash-routine)) are the same as
`install`'s. `shell/module/main.sh` adds no write of its own.

## Which names are accepted

`<name>` must pass `module_name_is_valid` (see [Naming](README.md#naming)). The
check runs first, so a name such as `../x` never reaches a path.

| Halves present | Behaviour |
|---|---|
| map and folder | both removed |
| map only (orphan map) | the map is removed |
| folder only (orphan folder) | the folder is removed |
| neither | refused |

- A **half** is `commands/vendor/<name>.json` or `vendor/<name>/`.
- Removal does not depend on the map being valid. A map the loader skips is
  removed like any other.
- A refusal exits 1 and deletes nothing.

> **Open question:** `list` is meant to flag what `remove` can clean, but `remove` refuses a name that fails the module name pattern. How is a map or folder with such a name flagged and removed? (#390, see README.md#open-questions)

## Lock and writability

`remove` writes under the install root, so it follows the same rules as
`install` ([#386](https://github.com/darthjee/tingle/issues/386)). After the
name check and before anything is deleted, in this order:

1. **The install root** is tested with `test -w`, before the lock is taken, so
   a non-writable root gets the writability message rather than "could not take
   the lock".
2. **The [lock](install-guard.md#lock)** `<root>/.tingle-update.lock/`, shared
   with `install` and `tingle update`, is taken. A lock held by a running
   process is refused at once, never waited for; a stale lock is cleared with a
   message and taken. The lock is held through every later step and released by
   an EXIT trap.
3. **The [recovery step](install-guard.md#recovery-step)** runs for the name. A
   replacement interrupted between moving the old folder aside and moving the
   new one in is rolled back, so `remove` then sees, checks and removes the old
   module. A name that left only a `.tingle-old` becomes an orphan folder, which
   is then removed. Leftover `.tingle-new` and `.tingle-trash` folders are
   deleted.
4. **`commands/vendor/`** (to delete the map) and **`vendor/`** (to rename the
   folder to `.tingle-trash`) are tested with `test -w`. `remove` never deletes
   the map and then fails to move the code aside. The folder being removed,
   `vendor/<name>/`, is not checked: a same-parent rename needs write
   permission on `vendor/` only.

The halves are then looked up (a name with neither half is refused as not
installed), and the [drift guard](#drift-guard) runs. `test -w` is advisory
(it can be wrong for a read-only mount, ACLs or the root user); a delete or
rename that still fails is reported as described in
[Removal order](#removal-order).

A check in `remove` was chosen over no check: without it, a non-writable
`vendor/` would leave an orphan folder after the map is gone.

## Drift guard

Before deleting anything, `remove` re-hashes `vendor/<name>/` against its
[integrity record](README.md#integrity-record), using the same routine as
[`tingle module check`](README.md#tingle-module-check) and the drift guard of
[`install --replace`](install-guard.md#replacement-and-the-drift-guard).

- **Drift** is a recorded file that has changed or is missing. A recorded path
  that is no longer a regular file (a folder or a symlink), or is unreadable,
  counts as changed. Symlinks are never followed.
- Extra (unrecorded) files are run-time files, not drift.
- On drift without `--force`, `remove` refuses, lists the drifted files on
  stderr (see [Messages](#messages)), deletes nothing, and exits 1.
- With `--force`, it removes the module. `--force` with no drift has no effect.
- **Unlike `install --replace`**, a missing, corrupt, unknown-`format` or
  unsafe-path record does **not** require `--force`: the module is removed.
  `remove` is the cleanup path that [`list`](module-list.md#findings) points to
  for broken modules, and requiring `--force` there would make every recovery a
  forced one. A replacement keeps failing closed, because there the old code is
  overwritten by an operation the user may expect to be routine.
- A record with an unsafe path is corrupt as a whole: no file outside
  `vendor/<name>/` is ever read.
- An **orphan map** (no folder) has nothing to hash and is removed as before;
  `--force` on it has no effect. An **orphan folder** that still has a record is
  checked against it.

## Removal order

1. Delete `commands/vendor/<name>.json`.
2. Rename `vendor/<name>/` to `vendor/.<name>.tingle-trash/` (one atomic
   rename).
3. Delete `vendor/.<name>.tingle-trash/`.

([#386](https://github.com/darthjee/tingle/issues/386).)

- The map goes first. Cut off between steps 1 and 2, the run leaves invisible
  code (an orphan folder) and never a registered command without its code. Cut
  off between steps 2 and 3, or during step 3, it leaves a `.tingle-trash`
  folder that nothing loads.
- If deleting the map fails, `remove` deletes nothing else and fails.
- A failure at step 2 leaves an orphan folder whose record still matches, so a
  retry of `remove` works without `--force`. A plain `rm -rf` of
  `vendor/<name>/` that failed partway could delete some recorded files and
  keep the record, so a retry would see drift and need `--force`; the rename
  avoids that.
- A failure at step 3 is a warning, not a failure: the module is already gone.
  `remove` prints its success line, warns on stderr that the trash folder was
  left behind, and exits 0. The next `install` or `remove` of the name deletes
  it in the recovery step.
- The name is `.tingle-trash`, distinct from `.tingle-old`, on purpose: the
  [recovery step](install-guard.md#recovery-step) rolls a lone `.tingle-old`
  back, and must never restore a folder the user removed. A leftover
  `.tingle-trash` is always safe to delete.
- The renames and deletes call the external `mv` and `rm`, as in the
  [write procedure](install-guard.md#write-procedure), so the tests can inject
  failures through `PATH` shims.
- The [integrity record](README.md#integrity-record) is read by the
  [drift guard](#drift-guard) before step 1. It lives inside `vendor/<name>/`,
  so it is deleted with the folder, and no orphan record can be left behind.
- `remove` deletes nothing else under the install root. Everything a module's
  map can reach is under `vendor/<name>/` (see
  [The `path` rule](README.md#the-path-rule)).

`tingle module remove` is the only removal path for a module. `tingle
uninstall` only removes the `~/.bashrc` block, and `tingle update` never
touches a path outside its manifest.

> **Open question:** Which command, other than reinstalling the same name, removes leftover staging folders and staged maps, and is a leftover staged map reported? (#390, see README.md#open-questions)

> **Open question:** What do `list` and `remove` do when a vendor folder or map is a symlink, placed by hand after install? (#390, see README.md#open-questions)

`remove` deletes bundled libraries with the folder and leaves
`~/.tingle/<name>/` in place
([Runtime dependencies](README.md#runtime-dependencies)).

`remove` never deletes Docker images from the local cache. Another module, or
the core, may use the same image, and tingle does not know which images a module
used. Removing a module's images is explicitly deferred to
[#410](https://github.com/darthjee/tingle/issues/410) and, if it is added, must
be opt-in, never the default behaviour (see
[Images left in the cache](README.md#images-left-in-the-cache)).

## Switching a module off

There is no `enable` or `disable`: both are explicitly deferred by
[#380](https://github.com/darthjee/tingle/issues/380) (see
[Enable and disable](README.md#enable-and-disable)). A module is switched off by
removing it:

1. **Reinstallable from a source or from the original directory:** run
   `tingle module remove <name>`, and install it again later.
2. **Otherwise:** copy `<root>/vendor/<name>/` to a directory outside the
   install root, delete `.tingle-integrity.json` from the copy (the
   [install guard](install-guard.md#check-details) refuses a source tree that
   holds it), then run `tingle module remove <name>`. Reinstall later with
   `tingle module install --path <copy>`.

Two cases need one more step:

- If the [drift guard](#drift-guard) finds local changes, `remove` needs
  `--force`; the copy keeps the edits. A missing or corrupt integrity record
  does not require `--force` on `remove`.
- A hand-placed module without a `module.json` needs one added to the copy, with
  a string `name` equal to `<name>`, before it can be installed.

Reinstalling from the copy records the origin as `path`: the previous source and
recorded version are not restored. `remove` keeps `~/.tingle/<name>/` in both
cases. The reinstall passes the full
[guard chain](install-guard.md#guard-chain), so it is refused if one of the
module's command names has been claimed in the meantime. The chain also applies
to the copy's content: it must hold `commands.json` (a hand-placed module may
lack it, and `remove` deletes the map in `commands/vendor/`), and it must hold
no symlink and no other top-level `.tingle-*` entry.

## Dry run

`remove --check` runs the name check and the [drift guard](#drift-guard), then
prints which halves would be deleted (map, folder) and any drift found. It
deletes nothing. The exit status is the one the real run would have had: without
`--force`, drift is reported as a refusal. `--check` with `--force` reports what
the forced run would do.

- `--check` takes no lock and creates no lock directory. If a live lock is
  present, it reports the busy refusal the real run would get.
- It runs the same writability tests and reports the refusal the real run would
  get.
- It simulates the [recovery step](install-guard.md#recovery-step): when an
  interrupted replacement would be rolled back, it prints
  `Would recover <name> from an interrupted replacement` on stdout, then
  reports on the recovered state.

`--check` here is a dry run, not the
[`tingle module check`](README.md#tingle-module-check) integrity check; the two
share a word, following `tingle update --check`.

## Messages

The texts below are normative and asserted exactly by the tests. They follow the
[output and message conventions](README.md#output-and-message-conventions).

Success (stdout), one line:

| Case | Text |
|---|---|
| both halves | `Removed <name> (commands: <cmds>)` |
| orphan map | `Removed orphan map for <name>` |
| orphan folder | `Removed orphan folder vendor/<name>/` |

`<cmds>` are the commands the module unregistered, with `, ` between them, in
`LC_ALL=C` order. Under `--check`, each line becomes a `Would remove …` line with
the same rest of the line.

Refusals (stderr):

| Case | Text |
|---|---|
| neither half | `tingle module remove: <name> is not installed` |
| invalid name | `tingle module remove: invalid module name '<name>'` |
| drift guard | `tingle module remove: <name> has local changes:`, then indented `changed: <file>` / `missing: <file>` lines, then `use --force to remove it anyway` |
| lock held by a running process | `tingle module remove: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`, then `if no tingle operation is running, remove <lock> by hand` |
| folder not writable | `tingle module remove: <folder> is not writable; fix its permissions` |
| staging entry is a symlink or not a folder | `tingle module remove: <entry> is a symlink or not a folder; remove it by hand and retry` |

Warning (stderr), when step 3 of the [removal order](#removal-order) fails;
the success line is still printed, and the exit status is 0:

`tingle module remove: vendor/.<name>.tingle-trash/ was left behind; the next install or remove of <name> deletes it`

Under `--check`, the recovery line (stdout) is
`Would recover <name> from an interrupted replacement`.

File names, folder names, the lock path and the pid read from the lock are
printed with every control character replaced with `?` (see
[Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).

## Exit codes

| Result | Status |
|---|---|
| Module or orphan half removed | 0 |
| `remove --help` | 0, usage on stdout |
| Missing name, extra positional argument, unknown option | 2, usage error, nothing deleted |
| Unknown name (neither half exists) | 1, nothing deleted |
| Name failing the module name pattern (also `remove -- --x`) | 1, nothing deleted |
| Refused by the drift guard (no `--force`) | 1, nothing deleted |
| `--check` | the status the real run would have had (0, 1, or 2 for a usage error), nothing deleted |
| Lock held by a running process | 1, nothing deleted |
| A folder is not writable | 1, nothing deleted |
| Deleting the map, or renaming the folder to `.tingle-trash`, fails | 1 |
| Deleting `.tingle-trash` fails (step 3) | 0, with a warning on stderr |

See [Exit codes](README.md#exit-codes)
([#389](https://github.com/darthjee/tingle/issues/389)). `module_remove_main`
exits only 0 or 1: usage errors never reach it. An invalid module name is a
refusal (1), not a usage error, because the argument is well-formed CLI-wise.

## Completion

After `remove`, completion suggests `--check`, `--force` (each not repeated) and
the installed module names. Names include orphan halves, because `remove` cleans
them: they come from the file names of `commands/vendor/*.json` and the folder
names of `vendor/*/`, kept only when they pass `module_name_is_valid`, so
`.tingle-*` staging entries and control characters never appear. See
[README.md → Completion](README.md#completion)
([#389](https://github.com/darthjee/tingle/issues/389)). The `remove` issue
([#397](https://github.com/darthjee/tingle/issues/397)) adds its usage lines, its
help line and its completion row.

## Edge cases

| Case | Behaviour |
|---|---|
| Unknown name | Refused, exit 1, nothing deleted. |
| `remove -- --x` | Refused as an invalid module name (1), not a usage error: after `--`, `--x` is a positional argument. |
| No name, a second name, or an unknown option | Usage error (2), nothing deleted. |
| `--help` with an unknown option or no name | Prints help, exits 0. |
| Core command name, for example `update`, with no vendor half | Refused as unknown; nothing in the core is touched. |
| Map with no folder, or folder with no map | The half that exists is removed. |
| Interrupted after deleting the map | An orphan folder remains; [`list`](module-list.md) flags it, and `remove <name>` deletes it. |
| Interrupted after renaming the folder to `.tingle-trash` | Nothing is registered; the next `install` or `remove` of the name deletes the trash folder. |
| Step 2 (the rename to `.tingle-trash`) fails | Exit 1; an orphan folder remains whose record still matches, so a retry works without `--force`. |
| Step 3 (deleting `.tingle-trash`) fails | Success line, warning, exit 0. |
| A replacement of the name was interrupted (only `.tingle-old`, no `vendor/<name>/`) | The recovery step rolls it back first; `remove` then removes the old module (or, with no map, the orphan folder). |
| Another `install`, `remove` or `tingle update` holds the lock | Refused at once with the busy text; nothing deleted. |
| Stale lock (its pid is gone, or no pid file) | Cleared with a message, then taken. |
| `--check` while the lock is held | Takes no lock, and reports the busy refusal. |
| Install root, `vendor/` or `commands/vendor/` not writable | Refused with the writability text before anything is deleted. |
| The module ships a read-only folder (`0555`) | Removed with no leftover: staging made its folders owner-writable at install. |
| Module removed | Its commands are gone from dispatch, `--help` and completion on the next invocation. |
| Integrity record missing, corrupt or with an unsafe path | Removed without `--force`. |
| Recorded file changed or missing | Refused, nothing deleted; removed with `--force`. |
| Only extra (run-time) files | Removed; not drift. |
| `--force` with no drift | Accepted; it has no effect. |
| `--force` on an orphan map (nothing to hash) | Accepted; it has no effect. |
| Orphan folder that still has a record | Checked against it, like a full module. |
| `--check` combined with `--force` | Allowed; reports what the forced run would do. |

## Tests

These tests run in the [shell test harness](README.md#test-harness).

- Removing a module deletes both the map and the code folder, the map first.
- Removing an orphan map or an orphan folder deletes the half that exists.
- Removing an unknown name: refused, exit 1, nothing deleted.
- Usage ([#389](https://github.com/darthjee/tingle/issues/389)): no name, two
  names and an unknown option exit 2 with the exact first line on stderr and the
  `remove` usage lines after it, deleting nothing; `remove --help` exits 0 on
  stdout, also with an unknown option; `remove -- --x` exits 1.
- Completion after `remove`: `--check`, `--force` (not repeated) and the
  installed names, including an orphan map and an orphan folder; `.tingle-*`
  entries and invalid names are hidden; absent vendor folders offer no names;
  exit 0 in every case.
- Removing a name that fails the module name pattern: refused, nothing deleted
  (added by these specs).
- Unchanged module: removed with no prompt and no tty needed.
- Changed or missing recorded file: refused, the file listed on stderr with the
  exact text, nothing deleted; with `--force`: removed.
- Missing or corrupt record: removed without `--force`.
- A record with an unsafe path: removed without `--force`, and no file outside
  `vendor/<name>/` is opened.
- Only an extra run-time file: removed.
- Orphan map with `--force`: removed.
- `--check`: lists the halves and any drift, deletes nothing, and exits with the
  real run's status.
- Success lines are exact: `Removed …`, orphan map, orphan folder, and
  `Would remove …` under `--check`.
- Every refusal text is asserted exactly, and every refusal leaves nothing
  deleted.
- Write-procedure robustness
  ([#386](https://github.com/darthjee/tingle/issues/386)):
  - trash order: the map is deleted first, then `vendor/<name>/` is renamed to
    `vendor/.<name>.tingle-trash/`, then the trash folder is deleted;
  - a failing step 3 (through a `PATH` shim of `rm`): exit 0, the success line,
    the exact warning, and a `.tingle-trash` that the next run deletes;
  - a failing step 2: exit 1, an orphan folder whose record matches, and a
    retry that succeeds without `--force`;
  - recovery before removal, for each recovery state of the install guard
    chain tests built on disk: `.tingle-old` with no folder is rolled back and
    then removed; only a `.tingle-old`, with neither map nor folder, is removed
    as an orphan folder; a lone `.tingle-new` or `.tingle-trash` is deleted;
    `--check` prints `Would recover <name> from an interrupted replacement` and
    leaves the tree byte-identical;
  - lock: a lock held by a live pid gives the exact busy text, exit 1,
    nothing deleted; a stale lock is cleared with a message and taken;
    `--check` creates no lock directory and reports a live lock;
  - writability: a non-writable install root, `vendor/` or `commands/vendor/`
    is refused with the exact text before anything is deleted, run as a user
    other than root.
