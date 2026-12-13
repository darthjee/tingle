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
tingle module remove [--check] [--force] [--prune-images] <name>
```

| Flag | Meaning |
|---|---|
| `--force` | Remove even when the [drift guard](#drift-guard) finds local changes. Same meaning as `tingle update --force`: go ahead over local edits. |
| `--prune-images` | Also remove the Docker images the module declared in `module.json` (see [Pruning images](#pruning-images)). Off by default. |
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
| neither, but the [recovery step](install-guard.md#recovery-step) deleted leftovers of the name | `Removed leftovers of <name>`, exit 0 ([#390](https://github.com/darthjee/tingle/issues/390)) |
| neither, and nothing to clean | refused |
| a half that is a symlink | the link is unlinked, never its target (see [Symlinks](#symlinks)) |

- A **half** is `commands/vendor/<name>.json` or `vendor/<name>/`. A symlink at
  either path counts as that half, whatever it points to.
- Removal does not depend on the map being valid. A map the loader skips is
  removed like any other.
- A refusal exits 1 and deletes nothing.
- **The invalid-name refusal is final** ([#390](https://github.com/darthjee/tingle/issues/390)). Install only writes valid
  names, so an entry whose name fails the pattern was placed by hand. `remove`
  never extends its deleting to a name it cannot validate: `../x` and a leading
  `-` never reach a path. [`list`](module-list.md#unmanaged-entries) flags such
  a map file or folder as an `unmanaged entry`, with the remedy `tingle cannot
  manage this name; remove it by hand`, and does not claim that `remove` can
  clean it. Rejected: accepting any existing name (it weakens the rule that a
  name is validated before it reaches a path); a `remove --unmanaged <path>`
  option (new surface for a hand-made problem).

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
   is then removed. Leftover `.tingle-new` and `.tingle-trash` folders, and a
   leftover staged map `commands/vendor/.<name>.json.tingle-new`, are deleted
   ([#390](https://github.com/darthjee/tingle/issues/390)).
4. **`commands/vendor/`** (to delete the map) and **`vendor/`** (to rename the
   folder to `.tingle-trash`) are tested with `test -w`. `remove` never deletes
   the map and then fails to move the code aside. The folder being removed,
   `vendor/<name>/`, is not checked: a same-parent rename needs write
   permission on `vendor/` only.

The halves are then looked up. A name with neither half is refused as not
installed, unless the recovery step just deleted leftovers of the name: then
`remove` prints `Removed leftovers of <name>` and exits 0, and the drift guard
and the removal order do not run. The [drift guard](#drift-guard) runs
otherwise. `test -w` is advisory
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
- A **symlinked folder** is treated as a corrupt record, which already means
  "removed without `--force`" and already reads nothing through the link
  ([#390](https://github.com/darthjee/tingle/issues/390)).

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

`tingle module remove` is the only removal path for a module, **and the cleaner
of its leftovers** ([#390](https://github.com/darthjee/tingle/issues/390)): `remove <name>` runs the recovery step, so it
deletes every staging entry of the name (`.tingle-new`, `.tingle-trash`, and the
staged map `commands/vendor/.<name>.json.tingle-new`), whether or not the module
itself is installed. `tingle uninstall` only removes the `~/.bashrc` block, and
`tingle update` never touches a path outside its manifest.

### Staging leftovers

([#390](https://github.com/darthjee/tingle/issues/390).) No new command is added.

- `tingle module remove <name>` when neither half exists and the recovery step
  deleted something prints `Removed leftovers of <name>` and exits 0. Before
  this rule it ran the recovery and then refused "not installed" with exit 1,
  after deleting. With nothing to clean it is still "not installed", exit 1.
- A staged map next to an installed module is removed by the recovery step, and
  `remove` then goes on to remove the module as asked. A recovery-only run (no
  installed module) leaves nothing else to do.
- `--check` prints `Would remove leftovers of <name>` and writes nothing.
- A staging entry with an invalid name (`.Bad.tingle-new`) is an unmanaged entry
  of [`list`](module-list.md#unmanaged-entries): remove it by hand.
- Rejected: `tingle module clean` or `prune` (a new command for a case that
  already has a remedy named by the finding, since leftovers belong to one name
  and one run holds one lock); `list` cleaning on its own (`list` stays
  read-only and lock-free); cleaning at every `install` or `remove` whatever the
  name (it widens deletion past the name the user asked for).

### Symlinks

([#390](https://github.com/darthjee/tingle/issues/390).) A module installed by tingle never holds a symlink as its folder or
map, so one there was placed by hand. tingle never follows a symlink under
`vendor/` or `commands/vendor/`: `remove` deletes the **link, and never its
target**.

- The map link is deleted as the map is (step 1). The folder link is renamed to
  `.tingle-trash` and then deleted, as today, but always **without a trailing
  slash**, never as `rm -rf link/`, so only the link goes.
- The [drift guard](#drift-guard) reads nothing through the link, and no
  `--force` is needed.
- The success line is the one of the matching case: `Removed <name> (commands:
  <cmds>)`, `Removed orphan map for <name>` or `Removed orphan folder
  vendor/<name>/`.
- Every test of a vendor path uses `-L` before `-e` or `-d`, so a dangling link
  is unlinked like any other, and a link to another module's folder unlinks only
  the link: `remove b` leaves `vendor/a` and its integrity record intact.
- Checked on macOS (BSD `mv` and `rm`): renaming a symlinked folder and then
  `rm -rf` of it removes only the link. The implementation must add a test with
  a sentinel file in the target, on the Debian and Alpine lanes too.
- Rejected: `remove` refusing a symlink ("remove by hand"), which forces the
  user to `rm` something tingle can unlink at no risk; following the link as a
  supported development workflow, which needs reading and hashing through links
  and breaks the rule that no file outside `vendor/<name>/` is read (a dev-link
  feature can come later as its own issue).

`remove` deletes bundled libraries with the folder and leaves
`~/.tingle/<name>/` in place
([Runtime dependencies](README.md#runtime-dependencies)).

`remove` never deletes Docker images from the local cache by default. Another
module, or the core, may use the same image. Removing the images a module
declared is opt-in, with `--prune-images`: see [Pruning images](#pruning-images)
and [Images left in the cache](README.md#images-left-in-the-cache).

## Pruning images

([#410](https://github.com/darthjee/tingle/issues/410).) `remove --prune-images`
deletes the Docker images that the module declared in the optional `images` key
of its `module.json` (see [Module metadata](README.md#module-metadata)). It is
opt-in and never the default. tingle still never pulls or runs a module's
images. The same rules apply to
[`install --replace --prune-images`](install-guard.md#pruning-images-on-replacement),
which prunes the old version's images.

The Docker preflight and removal helpers live in `install/docker.sh`, shared
with `tingle update --prune-images`
([#473](https://github.com/darthjee/tingle/issues/473)); the behaviour here is
unchanged.

**When the list is read.** After the [drift guard](#drift-guard) passes (or is
overridden by `--force`), and before anything is deleted. The file read is
`vendor/<name>/module.json`, or the one in the `.tingle-old` folder when the
[recovery step](install-guard.md#recovery-step) is simulated under `--check`. A
refused `remove` therefore never reads it, never calls Docker, and prunes
nothing.

**Reading `images`.**

- The key is read with `jq` and validated: an array of non-empty strings. A
  value that is not an array, or any entry that is not a non-empty string,
  makes pruning ignore the **whole** key, warn
  `module.json: images is not a list of strings; no image was removed`, and go
  on. It never fails the command.
- An entry that starts with `-` is skipped with a warning (`skipped image entry
  '<entry>': it starts with '-'`). Every reference is passed to Docker after
  `--`.
- No `module.json`, an unreadable or invalid one, or no `images` key (including
  an orphan map, which has no folder) is `<name> declares no images; no image
  was removed`, a warning, and the removal goes on. The empty list is the same
  case.

**Docker preflight.** When at least one candidate is left after reading, and
before anything is deleted: `command -v docker`, then `docker info` with a 10 s
timeout. If Docker is missing, or the daemon is not running or does not answer
in time, `remove --prune-images` refuses with status 1 and **deletes nothing,
the module included**. The user retries without the flag, or starts Docker. The
preflight runs also under `--check`. With no candidate, Docker is not called.

**Selection.** Each declared image is a candidate. In order, a candidate is
kept (never an error) when:

1. its image ID cannot be read with
   `docker image inspect --format '{{.Id}}' -- <ref>`: `not present`;
2. its ID is the ID of a local image of a core repository (`darthjee/tingle` or
   `darthjee/tingle_*`, with or without a `docker.io/` prefix), found with one
   `docker image ls --no-trunc --format '{{.Repository}}\t{{.ID}}'`: `core
   image`. This compares by ID, so a module that retags a core image under
   another name still keeps it;
3. its ID is the ID of an image declared by another installed module
   (`vendor/<other>/module.json`, valid names only, never dot-prefixed
   folders, never through a symlink): `used by module <other>`;
4. `docker ps -a -q --filter ancestor=<id>` prints anything, that is, a running
   or stopped container uses it: `in use by a container`.

(For `install --replace`, a further step keeps an image that the new version
also declares: `still declared by the new version`. It does not apply to
`remove`.) The candidates that are left are removed.

**Order.** The module is removed first, as in the
[removal order](#removal-order). Then each remaining image is removed with
`docker image rm -- <ref>`. Never `-f`, never `docker image prune`. If the
module could not be removed, no image is touched. If an image cannot be removed
(Docker refuses: for example a dependent child image, or a race with a new
container), the command goes on to the next one, prints the warning and exits 1
at the end. The module stays removed, so the exit status is the only sign that
the run was not complete.

**Output.**

- Each removed image prints `Removed image <ref>` on stdout, after the `Removed
  <name> …` line. Under `--check` it prints `Would remove image <ref>`.
- Each kept image prints, on stderr, `tingle module remove: kept image <ref>
  (<reason>)`, with `<reason>` one of `core image`, `used by module <other>`,
  `in use by a container` or `not present`.
- The references, the module name and the reasons are printed with control
  characters replaced with `?` (see
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).
- A failure to remove prints `tingle module remove: could not remove image
  <ref>; remove it with 'docker image rm <ref>'`.

**`--check`.** It does everything above except the writes: it reads the list,
runs the preflight (so a missing Docker is reported as the real run would
report it, with status 1), computes the selection, and prints `Would remove
image <ref>` and the kept lines. It calls only the read-only Docker commands
(`info`, `image inspect`, `image ls`, `ps`) and never `docker image rm`.

**Orphans and broken modules.**

- An **orphan map** has no folder, so no `module.json`: `<name> declares no
  images; no image was removed`. The map is removed as usual.
- An **orphan folder** is read like a module's folder. A broken or invalid
  `module.json` declares nothing.
- A name that has only leftovers (`Removed leftovers of <name>`) prunes nothing:
  the flag has no effect, and Docker is not called.
- The record, the map and the guard chain never read `images`: a module with a
  malformed `images` installs, lists and checks as before.

Alternatives considered:

- **Always prune.** Rejected: a module can declare an image the user uses on
  its own, so deleting by default would surprise.
- **Prune without a declaration** (guess from the module's files). Rejected:
  tingle never reads the entry point, and a guess could delete the wrong image.
- **`docker image rm -f` or `docker image prune`.** Rejected: `-f` would remove
  an image a container uses, and `prune` would remove images that are not the
  module's.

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
  a string `name` equal to `<name>` (see
  [Module metadata](README.md#module-metadata)), before it can be installed.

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
  reports on the recovered state. When the name has neither half and only
  leftovers, it prints `Would remove leftovers of <name>` ([#390](https://github.com/darthjee/tingle/issues/390)).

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
| neither half, only leftovers of the name removed by the recovery step | `Removed leftovers of <name>` |

`<cmds>` are the commands the module unregistered, with `, ` between them, in
`LC_ALL=C` order. Under `--check`, each line becomes a `Would remove …` line with
the same rest of the line (`Would remove leftovers of <name>` for the last row).
A symlinked half gives the line of its case.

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
| Only leftovers of the name removed (`Removed leftovers of <name>`) | 0 |
| `remove --help` | 0, usage on stdout |
| Missing name, extra positional argument, unknown option | 2, usage error, nothing deleted |
| Unknown name (neither half exists, and no leftover) | 1, nothing deleted |
| Name failing the module name pattern (also `remove -- --x`) | 1, nothing deleted |
| Refused by the drift guard (no `--force`) | 1, nothing deleted |
| `--check` | the status the real run would have had (0, 1, or 2 for a usage error), nothing deleted |
| Lock held by a running process | 1, nothing deleted |
| A folder is not writable | 1, nothing deleted |
| Deleting the map, or renaming the folder to `.tingle-trash`, fails | 1 |
| Deleting `.tingle-trash` fails (step 3) | 0, with a warning on stderr |
| `--prune-images`: done, every image removed or kept for a listed reason | 0 |
| `--prune-images`: Docker missing, or its daemon not running | 1, nothing deleted, the module included |
| `--prune-images`: a `docker image rm` failed | 1, the module is already removed |
| `--check --prune-images` | the status the real run would have had, nothing deleted |

See [Exit codes](README.md#exit-codes)
([#389](https://github.com/darthjee/tingle/issues/389)). `module_remove_main`
exits only 0 or 1: usage errors never reach it. An invalid module name is a
refusal (1), not a usage error, because the argument is well-formed CLI-wise.

## Completion

After `remove`, completion suggests `--check`, `--force`, `--prune-images` (each not repeated) and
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
| Neither half, but a `.tingle-new`, `.tingle-trash` or staged map of the name (a lone `.tingle-old` is rolled back into an orphan folder, which is then removed) | Deleted by the recovery step; `Removed leftovers of <name>`, exit 0; `--check` prints `Would remove leftovers of <name>` and writes nothing. |
| Staged map `commands/vendor/.<name>.json.tingle-new` beside an installed module | Deleted by the recovery step, then the module is removed as asked. |
| Invalid name, also when an entry with that name exists (a hand-placed `My_Mod.json` or `Bad/`) | Refused (1), nothing deleted; `list` flags it as an unmanaged entry, to remove by hand. |
| `vendor/<name>` or `commands/vendor/<name>.json` is a symlink, also dangling or to another module | The link is unlinked, never the target; no `--force`; the folder link is renamed to `.tingle-trash` and deleted without a trailing slash. |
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
| `--prune-images` on a refused `remove` (drift guard, lock, not writable, unknown name) | Refused as before; the list is not read and Docker is not called. |
| `--prune-images` and the module declares no images, or a malformed list | The warning, then the module is removed; exit 0. |
| `--prune-images` with Docker missing or stopped | Exit 1 before anything is deleted, the module included. |
| An image is a core image, declared by another module, in use by a container, or not present | Kept, with a `kept image …` line; exit 0. |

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
  (added by these specs), also when a hand-placed map or folder with that name
  exists ([#390](https://github.com/darthjee/tingle/issues/390)).
- Leftovers ([#390](https://github.com/darthjee/tingle/issues/390)): for each of `.tingle-new`, `.tingle-trash`, a lone
  `.tingle-old` (rolled back, then removed as an orphan folder) and a lone staged
  map, `remove <name>` removes it and exits 0 with `Removed leftovers of <name>`
  (the `.tingle-old` case prints the orphan folder line); `--check` prints
  `Would remove leftovers of <name>` and writes nothing; a name with nothing to
  clean is still "not installed", exit 1; a staged map beside an installed
  module is removed and the module is then removed.
- Symlinks ([#390](https://github.com/darthjee/tingle/issues/390)): a symlinked folder and a symlinked map are unlinked with
  the target and a sentinel file in it intact, on the Debian and Alpine lanes
  too; a dangling link is unlinked; `vendor/b` linked to `vendor/a`: `remove b`
  leaves `vendor/a` and its integrity record intact; no `--force` is needed.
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
- `--prune-images` ([#410](https://github.com/darthjee/tingle/issues/410)),
  with `docker` faked in the harness: removes an unshared image (`Removed
  image …`, and the calls use `--` and no `-f`); keeps a core image (also under
  a retag and a `docker.io/` prefix), an image another installed module
  declares, an image a container uses and an image that is not present, with
  the exact `kept image` text for each; an `images` that is not an array, a
  non-string entry and an entry starting with `-` are handled as above; no
  `images` key and an orphan map warn and remove the module; Docker missing and
  daemon down refuse with exit 1 and leave the module in place; a refused
  `remove` (drift) never calls Docker; the module is removed before any
  `docker image rm`; a failing `docker image rm` exits 1 with the module
  removed and the exact text; `--check` prints `Would remove image …` and never
  calls `docker image rm`; without the flag Docker is never called.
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
