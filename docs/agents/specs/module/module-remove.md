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

There is no confirmation prompt: the command is the consent. `remove` stays
scriptable, needs no `/dev/tty`, and ignores `TINGLE_ASSUME_YES`.

Alternatives considered:

- **No prompt and no guard** (like `rm`): rejected, because local edits would be
  lost silently, with no undo.
- **A y/N prompt like `tingle update`:** rejected, because it gets in the way of
  scripts and of the orphan cleanup that [`list`](module-list.md) recommends.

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
- A refusal exits non-zero and deletes nothing.

> **Open question:** `list` is meant to flag what `remove` can clean, but `remove` refuses a name that fails the module name pattern. How is a map or folder with such a name flagged and removed? (#390, see README.md#open-questions)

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
  stderr (see [Messages](#messages)), deletes nothing, and exits non-zero.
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
2. Delete `vendor/<name>/`.

- The map goes first. Cut off between the two steps, the run leaves invisible
  code and never a registered command without its code.
- If deleting the map fails, `remove` deletes no code and fails.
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

> **Open question:** Which folders are checked for writability (the install root, `vendor/`, `commands/vendor/`), and does `remove` check them too? (#386, see README.md#open-questions)

> **Open question:** Do `install` and `remove` take a lock against each other and against `tingle update`? (#386, see README.md#open-questions)

`remove` deletes bundled libraries with the folder and leaves
`~/.tingle/<name>/` in place
([Runtime dependencies](README.md#runtime-dependencies)).

`remove` never deletes Docker images from the local cache. Another module, or
the core, may use the same image, and tingle does not know which images a module
used. Removing a module's images is explicitly deferred to
[#410](https://github.com/darthjee/tingle/issues/410) and, if it is added, must
be opt-in, never the default behaviour (see
[Images left in the cache](README.md#images-left-in-the-cache)).

> **Open question:** Is enabling and disabling a module without uninstalling it required? (#380, see README.md#open-questions)

## Dry run

`remove --check` runs the name check and the [drift guard](#drift-guard), then
prints which halves would be deleted (map, folder) and any drift found. It
deletes nothing. The exit status is the one the real run would have had: without
`--force`, drift is reported as a refusal. `--check` with `--force` reports what
the forced run would do.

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

File names are printed with every control character replaced with `?` (see
[Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).

## Exit codes

| Result | Status |
|---|---|
| Module or orphan half removed | 0 |
| Unknown name (neither half exists) | non-zero, nothing deleted |
| Name failing the module name pattern | non-zero, nothing deleted |
| Refused by the drift guard (no `--force`) | non-zero, nothing deleted |
| `--check` | the status the real run would have had, nothing deleted |

See [Exit codes](README.md#exit-codes).

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

## Completion

> **Open question:** Does `tingle module` ship a `completion.sh`, and what does it suggest? (#389, see README.md#open-questions)

## Edge cases

| Case | Behaviour |
|---|---|
| Unknown name | Refused, non-zero exit, nothing deleted. |
| Core command name, for example `update`, with no vendor half | Refused as unknown; nothing in the core is touched. |
| Map with no folder, or folder with no map | The half that exists is removed. |
| Interrupted after deleting the map | An orphan folder remains; [`list`](module-list.md) flags it, and `remove <name>` deletes it. |
| Module removed | Its commands are gone from dispatch, `--help` and completion on the next invocation. |
| Integrity record missing, corrupt or with an unsafe path | Removed without `--force`. |
| Recorded file changed or missing | Refused, nothing deleted; removed with `--force`. |
| Only extra (run-time) files | Removed; not drift. |
| `--force` with no drift | Accepted; it has no effect. |
| `--force` on an orphan map (nothing to hash) | Accepted; it has no effect. |
| Orphan folder that still has a record | Checked against it, like a full module. |
| `--check` combined with `--force` | Allowed; reports what the forced run would do. |

## Tests

> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)

- Removing a module deletes both the map and the code folder, the map first.
- Removing an orphan map or an orphan folder deletes the half that exists.
- Removing an unknown name: refused, non-zero exit, nothing deleted.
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
