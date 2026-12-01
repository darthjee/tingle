# Spec: install guard chain

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#394](https://github.com/darthjee/tingle/issues/394).

The shared contracts are in [README.md](README.md). This spec covers
`install/module.sh`: the checks that run before a module is installed, and the
procedure that writes it. The command that calls it is in
[module-install.md](module-install.md). This is the second feature in the
[merge order](README.md#merge-order).

## Scope

`install/module.sh` is a new sourced helper library, next to
[`install/manifest.sh`](../../../../install/manifest.sh) and
[`install/update.sh`](../../../../install/update.sh). It runs on bash 3.2.

- `tingle module install` sources it, and `install/installer.sh` sources it if
  the installer ever needs it. The guard chain therefore has exactly one
  implementation.
- It holds its own copies of `module_name_is_valid`, `command_name_is_valid`
  and `command_path_is_safe`, which behave exactly as the hub's. See
  [Naming](README.md#naming) and [The `path` rule](README.md#the-path-rule).
- It ships in the release zip, because `install` is in the allowlist.

> **Open question:** Which functions does `install/module.sh` expose, with which arguments (including the replacement request), do they return or exit, and does it keep its own copy of the map reading program? (#387, see README.md#open-questions)

> **Open question:** Does `install/installer.sh` add `module.sh` to its helper check list while it does not source it? (#387, see README.md#open-questions)

## Inputs

| Input | Meaning |
|---|---|
| module source tree | the tree that becomes `vendor/<name>/`: the resolved `<dir>` for `--path`, or the tree the [fetch step](catalog.md#fetch-step-contract) chooses inside the unpacked zip for install by name |
| command map | `commands.json` at the root of the module source tree, installed as `commands/vendor/<name>.json` and also copied into `vendor/<name>/` with the rest of the tree |
| module name | `<name>`: the `name` key of `module.json` at the root of the module source tree |
| install root | the tingle folder being installed into |
| replacement request | `--replace`: an installed module, or an orphan half, of the same name may be replaced. On a module that is not installed it is a plain install. |
| force | `--force`: proceed over drift found by the [drift guard](#replacement-and-the-drift-guard). Only with `--replace` |
| dry run | `--check`: run every check, write nothing (see [Dry run](#dry-run)) |
| origin | `path`, or, for an install by name, `default` or `<source name>` with the catalog entry's `version` and `sha256`, all stored in the [integrity record](README.md#integrity-record) |

A `path` of `vendor/<name>/<file>` refers to `<file>` in the module source
tree. The tree itself becomes `vendor/<name>/`: there is no wrapper folder (see
[Layout](README.md#layout),
[#385](https://github.com/darthjee/tingle/issues/385)).

- The command map has a fixed name, `commands.json`, at the root of the tree.
- The module name comes from the `name` key of `module.json`, at the root of
  the tree. `module.json` is therefore required, with at least a string `name`.
  The rest of its schema and of its validation belongs to
  [#391](https://github.com/darthjee/tingle/issues/391).
- The whole tree, `commands.json` and `module.json` included, is staged as is,
  with no special case.

**Snapshot.** The checks, the integrity hashes and the installed bytes must all
see the same bytes. So, for `--path`, nothing after
[check 0](#guard-chain) reads `<dir>` directly:

1. Check 0 runs on the resolved path of `<dir>`.
2. The **snapshot step** walks the tree once, then copies it with `cp -RP`
   (symlinks kept as symlinks, never followed) into a private folder created
   with `mktemp -d`, outside the install root.
3. Checks 1 to 11, the integrity hashes and staging all run on the snapshot.
   Later changes to `<dir>` have no effect.

Install by name already works this way: the fetch step unpacks into its own
temporary folder and chooses the tree inside it. From check 1 onwards, both
forms share one pipeline.

Install by name runs the [fetch step](catalog.md#fetch-step-contract) first and
hands the guard chain a local tree exactly as `--path` would, so the guard chain
itself does not change. The fetch step also hands over the origin, `version` and
`sha256` that the [write procedure](#write-procedure) records.

The flags are set by [The `tingle module` surface](README.md#the-tingle-module-surface)
([#381](https://github.com/darthjee/tingle/issues/381)). `--force` without
`--replace` is refused before the chain runs, with
`tingle module install: --force requires --replace`, and nothing is written.
How the flags reach the functions of `install/module.sh` as arguments belongs to
[#387](https://github.com/darthjee/tingle/issues/387).

## Guard chain

The policy is **fail closed**. All checks run before anything is written, in
this order. The first failure stops the chain.

| # | Check | Refused when |
|---|---|---|
| 0 | Source location | the source is missing or is not a directory (a regular file, such as a zip, gets the unzip hint), or its resolved path (`pwd -P`) equals the install root, is inside it, or contains it |
| — | Snapshot (not a numbered check) | the tree holds a special file (FIFO, socket, block or character device) or an unreadable entry, or the copy into the snapshot fails |
| 1 | The command map | `commands.json` is missing at the root of the tree, or it does not parse, is not a single JSON object, declares no command, or a command has an empty or missing `path` or `short_help` |
| 2 | Names | `module.json` is missing, or holds no string `name`; the module name (`module.json`'s `name`) does not match `^[a-z][a-z0-9-]*$`, or a command name fails `command_name_is_valid` (malformed, or a hub verb) |
| 3 | Reserved module name | the module name is a core command name |
| 4 | Already installed | either half of the name exists (`commands/vendor/<name>.json` or `vendor/<name>/`) and no replacement was requested |
| 5 | Free command names | a command name is a core command name, or is registered by another installed module or by another name's orphan map |
| 6 | The `path` rule | a `path` fails `command_path_is_safe "<name>" "<path>"`, including a `path` whose `vendor/<x>/` folder differs from `module.json`'s `name` |
| 7 | Referenced files | a referenced file does not exist, is not a regular file, or is not executable |
| 8 | Symlinks and special files | the snapshot contains a symlink, anywhere (special files and unreadable entries are already refused by the snapshot step) |
| 9 | Reserved entries | a top-level entry of the module source tree has a name starting with `.tingle-`, or the name of any file or folder in the tree holds a newline |
| 10 | Writability | the install root is not writable |
| 11 | Drift guard | a replacement was requested, the module is installed, its tree has drifted from its integrity record, and `--force` was not given (see [Replacement and the drift guard](#replacement-and-the-drift-guard)) |

A refusal exits with a non-zero status, prints a message on stderr and
**writes nothing**: nothing is created, changed or removed, including the
vendor folders and any leftover staging folder.

The snapshot step is not a write under the install root: it writes only to its
private temporary folder outside it, so "a refusal writes nothing" still holds
for the install root. The temporary folder is removed on success, on refusal
and under `--check`, through a trap on exit.

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

### Check details

**0. Source location.** Any overlap between the source and the install root is
refused ([#385](https://github.com/darthjee/tingle/issues/385)). Both paths are
resolved to physical paths (`cd … && pwd -P`) before they are compared, so
symlinks and `..` cannot get around the check. The install is refused when the
source:

- equals the install root;
- is inside the install root (for example `vendor/<name>/`, a
  `.tingle-new` or `.tingle-old` leftover, or any other subfolder);
- contains the install root (for example `--path ~` with tingle in
  `~/.tingle`). Otherwise the staging folder would sit inside the tree being
  copied, and the copy would recurse into itself.

Check 0 runs first. It looks only at paths and reads nothing in the source, so
a dangerous source is refused before its map is parsed. It also refuses a
source that does not exist or is not a directory. The refusals are:

- `tingle module install: <dir> overlaps the install root <root>; use a folder outside it`
- `tingle module install: <dir> is not a directory` (a missing path, or anything other than a regular file)
- `tingle module install: <dir> is not a directory; unzip it and pass the folder` (a regular file, such as a zip: zip support for `--path` is [deferred](module-install.md#behaviour))

For install by name, the fetch step unpacks into a temporary folder outside the
install root (see the [fetch step contract](catalog.md#fetch-step-contract)),
so check 0 never refuses tingle's own fetch.

Check 0 alternatives considered:

| Rejected | Why |
|---|---|
| Refuse only `vendor/`, `commands/vendor/` and containment | Allows `<root>/dev/mymod`, but the rule is longer and has to follow every future change to the layout. Keeping a module beside the checkout instead of inside it is a small cost. |
| No check; rely on staging | Copying before moving makes self-replacement mostly work, but recursion and staging leftovers are left to chance. This goes against fail closed. |
| Place the check next to writability (check 10) | Grouped with the other root checks, but every content check would then run on a source that will be refused anyway. |

**Snapshot step.** It runs between check 0 and check 1 and is not a numbered
check. It walks the source tree once and refuses:

- a special file (FIFO, socket, block or character device):
  `tingle module install: <entry> is not a regular file or folder`. Reading a
  FIFO while hashing would hang the install, and none of them belongs in a
  module;
- an entry that is not readable, or a folder that cannot be read or entered:
  `tingle module install: <entry> is not readable; fix its permissions`. The
  failure is caught before anything is written, not halfway through staging.

It then copies the tree with `cp -RP` into a private `mktemp -d` folder outside
the install root. A copy that fails partway (for example the disk is full, or
the source vanishes) is a refusal: the temporary folder is removed, and nothing
is written under the install root. The cost is one extra copy of the tree,
accepted since a module is small next to the safety gained. The snapshot must be
its own function of `install/module.sh`, so that it can be tested on its own
(see [Tests](#tests)); the interface belongs to
[#387](https://github.com/darthjee/tingle/issues/387).

Snapshot alternatives considered:

| Rejected | Why |
|---|---|
| Accept the TOCTOU window as a documented limitation | The source is trusted anyway, but the checks, hashes and installed bytes could then differ, and `--path` and install by name would follow different pipelines. |
| A size limit on the tree | Bundled libraries make any limit arbitrary. Hashing and copying cost time in proportion to the tree's size, which is accepted. Zip bomb limits for sources belong to the [fetch step](catalog.md#fetch-step-contract) (#401). |

**1. The command map.** The map is `commands.json` at the root of the tree; a
missing `commands.json`, or one that is not a regular file, is refused before
any parse. The check refuses every map that the loader would
reject as `not a valid command map` (see the
[map reading contract](README.md#map-reading-contract)). It is stricter than
the loader about `short_help`, which the loader replaces with
`(no description)`.

> **Open question:** How is a map handled whose key or value holds a NUL character (`\u0000` is legal JSON and shifts the field framing)? (#388, see README.md#open-questions)

> **Open question:** Is a map file that holds a raw NUL byte, which `jq` below 1.8.2 can accept, refused, or accepted as a known limitation? (#388, see README.md#open-questions)

> **Open question:** Must `path`, `short_help` and `long_help` be strings, may they hold newlines or other control characters, and what happens to a command whose value is not an object? (#388, see README.md#open-questions)

**2. Names.** The module name is the `name` key of `module.json`, at the root
of the tree. A missing `module.json`, one that is not a regular file, or one
that holds no string `name`, is refused. #385 owns only this constraint; every
other key of `module.json` and the rest of its validation belong to
[#391](https://github.com/darthjee/tingle/issues/391). The name must then match
the module name pattern.

Every top-level key of the map is a command name, so an extra
top-level key such as a version string is refused unless it is a valid command
with a valid entry. Module metadata belongs in `module.json`, at the root of
the module source tree.

> **Open question:** What is the schema of `module.json`, is it validated at install, and what does `list` do with an invalid one? (#391, see README.md#open-questions)

**3. Reserved module name.** The reserved set is the set of command names that
the core maps register. It is derived at runtime from the keys of
`commands/*.json`, never from a written-out list: a written list ages, and
would miss commands such as `code_check` and `kube`, which do not live in
`shell.json`. If a core map cannot be read, the install is refused. The message
names the collision.

Note for the future move epics: when `linux`, `code_check` or `kube` leaves
core ([core split](README.md#core-split),
[#383](https://github.com/darthjee/tingle/issues/383)), its name drops out of
the reserved set. The epic that moves it must keep that name from being
claimed by another module (from `--path` or a non-default source); see
[Obligations for each move epic](README.md#obligations-for-each-move-epic).

> **Open question:** Is a module name that equals a hub verb (`help`, `resolve`, `commands`) refused at install? (#389, see README.md#open-questions)

**4. Already installed.** A module is **installed** when both halves exist:
`commands/vendor/<name>.json` and `vendor/<name>/`. For check 4, a name is
**taken** when either half exists
([#385](https://github.com/darthjee/tingle/issues/385)). Replacing is never
implicit: without `--replace`, an install over a full module, an orphan map or
an orphan folder is refused and writes nothing. This matches
[`remove`](module-remove.md), which treats each half as removable and reports
"not installed" only when neither half exists, and it keeps install fail
closed: nothing the user did not agree to is overwritten.

| map | folder | check 4 without `--replace` |
|---|---|---|
| yes | yes | refused: already installed |
| yes | no | refused: orphan map |
| no | yes | refused: orphan folder |
| no | no | proceeds |

The refusals are:

- full module: `tingle module install: <name> is already installed; use --replace to replace it`
- orphan map: `tingle module install: <name> has an orphan map; use --replace to replace it, or tingle module remove <name>`
- orphan folder: `tingle module install: <name> has an orphan folder vendor/<name>/; use --replace to replace it, or tingle module remove <name>`

Retrying after an interrupted fresh install therefore needs `--replace`, and the
orphan-folder message says so. With `--replace`, an orphan half goes through
the [drift guard](#replacement-and-the-drift-guard).

Check 4 alternatives considered:

| Rejected | Why |
|---|---|
| Installed = map exists (orphan folder overwritten silently) | Friendlier retry, but a hand-placed or edited folder could be destroyed without consent, and it disagrees with `remove`'s notion of a half. |
| Installed = both halves (either orphan overwritten silently) | Destroys state without consent for both orphan kinds. |
| `--replace` over an orphan skips the drift guard | Loses a hand-edited orphan folder without `--force`. This is inconsistent with `remove`. |
| `install` refuses orphans and points to `remove` only | One more step, and `--replace` stops being idempotent for scripts. |

**5. Free command names.** This is the install-time twin of the loader's
all-or-nothing collision rule. Without it, a module named `foo` that registers
`update` would pass every other check, only for the loader to skip it on every
invocation. The core set is the same runtime-derived set as in check 3. When a
replacement was requested, the commands of the module being replaced do not
count. The message names the command and its owner.

An orphan map's commands are live, because the loader reads the map alone. They
therefore count as taken by that map's name, unless that name is the one being
replaced ([#385](https://github.com/darthjee/tingle/issues/385)).

> **Open question:** Does the install collision check count the names declared by an installed map that the loader skips? (#390, see README.md#open-questions)

> **Open question:** May one module invoke another through `tingle <cmd>`, and does that make the flat command namespace a stability constraint? (#379, see README.md#open-questions)

**6. The `path` rule.** Every `path` must start with `vendor/<name>/`, where
`<name>` is `module.json`'s `name`. A map whose paths use a different folder
name than `module.json` is therefore refused here.

**7. Referenced files.** The hub `exec`s the file directly, so a `main.sh`
without the execute bit is refused.

**8. Symlinks and special files.** The `path` rule only looks at the text of
the path, so a `vendor/<name>/main.sh` that links to a file outside the install
root would pass it. Install is the only point where this can be enforced,
because the loader never looks at files on disk. The snapshot keeps symlinks as
symlinks (`cp -RP`), so check 8 refuses every symlink in the snapshot. Special
files and unreadable entries never reach it: the snapshot step has already
refused them. Only regular files and folders are installed.

**9. Reserved entries.** tingle writes `.tingle-integrity.json` into
`vendor/<name>/`, so a module may not ship it, or any other top-level entry
whose name starts with `.tingle-`: those names are reserved (see
[Integrity](README.md#integrity-record)). The refusal names the entry, and
nothing is overwritten, so a record planted in a source tree is never installed.
A newline in a file or folder name is refused because the integrity record
follows the rule of the release `MANIFEST`, whose line format cannot represent
such a name. A folder's name is part of the recorded path of every file under
it, so folders are checked too. Spaces are fine.

**10. Writability.** An install root that is not writable is refused before
anything is written.

> **Open question:** Which folders are checked for writability (the install root, `vendor/`, `commands/vendor/`), and does `remove` check them too? (#386, see README.md#open-questions)

### Replacement and the drift guard

Check 11 runs only when `--replace` was given and either half of the name
exists (a full module or an orphan half, see [check 4](#check-details)). It
comes after the name and collision checks and before anything is staged, so a
refusal writes nothing. It is **fail closed**.

- It re-hashes `vendor/<name>/` against its
  [integrity record](README.md#integrity-record), using the shared re-hash
  routine. That routine is introduced by
  [#395](https://github.com/darthjee/tingle/issues/395), which already hashes
  files to write the record, and is reused by `remove` (#397) and
  `tingle module check` (#414). Its interface belongs to
  [#387](https://github.com/darthjee/tingle/issues/387).
- **Drift** is a recorded file that has changed or is missing. A recorded path
  that is no longer a regular file (a folder or a symlink), or is unreadable,
  counts as changed. Symlinks are never followed.
- A missing, corrupt or unknown-`format` record is drift. A record with an
  unsafe path (empty, absolute, holding a `..` component, or resolving through a
  symlinked folder outside `vendor/<name>/`) is corrupt as a whole, and nothing
  outside `vendor/<name>/` is read.
- Extra (unrecorded) files are run-time files, not drift.
- On drift without `--force`, the replacement is refused and the drifted files
  are listed on stderr:

  ```
  tingle module install: <name> has local changes:
    changed: <file>
    missing: <file>
  use --force to replace it anyway
  ```

  A missing or corrupt record is reported in the same shape, naming the record.
- With `--force`, the replacement proceeds. `--force` with no drift has no
  effect.
- `--replace` with the same version and zip hash proceeds as a reinstall. With
  `--force`, this is the documented way to repair a drifted module.
- Re-hashing always reads from disk, with no cache and no size limit; files are
  hashed in one batch per module.

Over an orphan half, the same rules as
[`remove`](module-remove.md#drift-guard) apply
([#385](https://github.com/darthjee/tingle/issues/385)):

- **Orphan map:** there is nothing to hash, so it is replaced, and `--force`
  has no effect.
- **Orphan folder with an integrity record:** the drift guard checks it like a
  full module's folder. A fresh install cut off between steps 4 and 5 of the
  [write procedure](#write-procedure) leaves a matching record, so retrying with
  `--replace` passes.
- **Orphan folder without a record, or with a missing, corrupt or
  unknown-`format` record:** treated as drift, so it is refused unless
  `--force` is given.

### Dry run

With `--check`, the chain runs to completion, including the
[fetch step](catalog.md#fetch-step-contract) for an install by name and the
drift guard when `--replace` is given, but the
[write procedure](#write-procedure) does not run.

- The fetch step downloads into a `mktemp -d` folder, which is removed
  afterwards. For `--path`, the snapshot is taken and removed in the same way.
- Nothing is written under the install root: no folder is created, and no
  leftover staging folder is removed.
- The catalog is not refreshed.
- The trust notice is printed exactly as in a real run.
- The exit status equals the real run's: 0 when it would succeed, non-zero when
  it would be refused. Without `--force`, drift is reported as a refusal.

`--check` here is a dry run, not the
[`tingle module check`](README.md#tingle-module-check) integrity check; the two
share a word, following `tingle update --check`. What `--check` prints is in
[module-install.md](module-install.md#messages).

### Guards that depend on open questions

No guard exists for the topics below. Each answer may add one.

No signature guard: signing is deferred (see [Signing](README.md#signing)).

> **Open question:** Does a module declare a minimum tingle version, who validates it, and what happens when it is violated at load time? (#376, see README.md#open-questions)

No guard exists for [Docker images](README.md#docker-images) either, and this is
settled ([#375](https://github.com/darthjee/tingle/issues/375)): tingle ignores
them. A check on declared image references was rejected, because a declaration
does not bind what the entry point runs.

## Write procedure

It runs only after every check passed. `vendor/` and `commands/vendor/` are
created if absent.

Rule S2 of [`install/installer.sh`](../../../../install/installer.sh) makes a
single file atomic: write `<dir>/.<name>.tingle-new`, then rename it over the
target, never copy in place. A module is a folder, so the same idea covers the
whole tree: stage it next to the target, then rename.

| Step | Action |
|---|---|
| 1 | Remove any leftover `vendor/.<name>.tingle-new/` and `vendor/.<name>.tingle-old/` from an earlier interrupted run. |
| 2 | Copy the snapshot into `vendor/.<name>.tingle-new/`, keeping only the `rwx` permission bits (setuid, setgid and sticky are stripped). Then hash the staged files and write the [integrity record](#the-integrity-record) inside that folder. |
| 3 | When replacing, rename `vendor/<name>/` to `vendor/.<name>.tingle-old/`. An orphan folder is moved aside the same way. Skipped for a fresh install and for an orphan map, which has no folder. |
| 4 | Rename `vendor/.<name>.tingle-new/` to `vendor/<name>/`. |
| 5 | Write the map from the snapshot's `commands.json` with rule S2 (over an orphan map too): stage it as `commands/vendor/.<name>.json.tingle-new`, then rename it to `commands/vendor/<name>.json`. |
| 6 | Delete `vendor/.<name>.tingle-old/`. |

- **The map is written last.** No map is written before its code is in place.
- The old code is kept as `.tingle-old` until the new map is written.
- Step 4 never moves the staged folder *into* an existing `vendor/<name>/`.
- Staging names start with `.`, so no module name can name them, and the
  loader's `commands/vendor/*.json` glob never matches the staged map.
- The staged tree holds `commands.json` too, so the registered map and
  `vendor/<name>/commands.json` are byte-identical copies of the same file.
- Setuid, setgid and sticky bits are stripped when staging: a module never needs
  them, and on a shared install root they would be a privilege risk. The
  execute bit is kept, and check 7 still requires it.

> **Open question:** When a write step fails without the process being killed, are the staged files removed and the old folder restored? (#386, see README.md#open-questions)

> **Open question:** Do `install` and `remove` take a lock against each other and against `tingle update`? (#386, see README.md#open-questions)

A replacement swaps the whole folder: nothing that was added inside the old
`vendor/<name>/`, including bundled libraries and run-time files, is carried
over.

### The integrity record

Step 2 ends by writing `vendor/.<name>.tingle-new/.tingle-integrity.json`. Its
format and field rules are set under
[Integrity](README.md#integrity-record).

- Every regular file of the **staged** copy, which is exactly what will be
  installed, is hashed with `tingle_sha256`. The record is written last inside
  the staged folder.
- For an install by name, `source`, `version` and `zip_sha256` come from the
  [fetch step](catalog.md#fetch-step-contract). For `--path`, `source` is
  `"path"`, and `version` and `zip_sha256` are `null`.
- The record is part of the staged folder, so the rename of step 4 installs code
  and record together, and a replacement swaps them together: no field of the old
  record survives.
- It is written with the same permissions as the map, and the
  [shared-install warning](README.md#trust-model) covers it too.
- The files are hashed once, so the cost grows linearly with the size of the
  module.

## Interruption guarantee

State left by a run that is cut off:

| Cut off | Fresh install | Replacement |
|---|---|---|
| before or during step 2 | Nothing registered. A partial `.tingle-new` may remain. | The old module works. A partial `.tingle-new` may remain. |
| between steps 3 and 4 | (no step 3) | The old map is registered but `vendor/<name>/` is missing: its commands fail to run. `.tingle-old` and `.tingle-new` remain. |
| between steps 4 and 5 | Nothing registered. `vendor/<name>/` is an orphan folder. | The old map is registered over the new code: a command whose file the new code lacks fails to run. `.tingle-old` remains. |
| between steps 5 and 6 | The module is installed. | The new module is installed. `.tingle-old` remains. |

What is guaranteed:

- A **fresh** install cut off before step 5 completes leaves no map, so the
  loader registers nothing. Code without a map is invisible and harmless.
- A fresh install never leaves a map whose code is missing.
- The integrity record is staged with the code, so a run cut off between steps 4
  and 5 leaves a folder whose record matches its files (on a fresh install, an
  orphan folder).
- A **replacement** is not atomic across the folder and the map. It can leave
  the old map pointing at missing or different files. Every such `path` still
  stays inside `vendor/<name>/`.
- The next install of the same name removes the leftover staging folders.

> **Open question:** How is an interrupted replacement recovered, given that the next install first deletes `.tingle-old` (possibly the only copy of the old code) and finds no folder to move aside? (#386, see README.md#open-questions)

## Edge cases

| Case | Behaviour |
|---|---|
| Module name equals a core command name | Refused, with a message naming the collision. |
| Module name does not match `^[a-z][a-z0-9-]*$` | Refused. |
| Command name owned by a core command or another installed module | Refused, with a message naming the command and its owner. |
| Map registers `help`, `resolve`, `commands`, `--help`, an upper-case name or a name with spaces | Refused. |
| Installed module name installed again without a replacement request | Refused. |
| Orphan map or orphan folder of the same name, without `--replace` | Refused, with the orphan text of [check 4](#check-details); nothing written. |
| `--replace` over an orphan map | Replaced; `--force` has no effect. |
| `--replace` over an orphan folder | The drift guard checks its record; no record, or a bad one, needs `--force`. |
| `--force` with no drift | Accepted; it has no effect. |
| Repeated flag (`--replace --replace`) | Accepted, idempotent. |
| `--check` combined with `--force` | Allowed; reports what the forced run would do. |
| `--check` on an installed module without `--replace` | Reports the "already installed" refusal and exits non-zero. |
| `--replace` over a module whose map the loader skips | The drift guard runs on its folder, then the module is replaced (the fix `list` points to). |
| `--force` without `--replace` | Refused, nothing written. |
| Valid map, but `main.sh` lacks the execute bit | Refused. |
| Symlink anywhere in the module source tree | Refused, nothing written. |
| Source tree holds `.tingle-integrity.json`, or another top-level `.tingle-*` entry | Refused, nothing written; the message names the entry. |
| A file or folder name in the module source tree holds a newline | Refused, nothing written. |
| The same version and zip hash installed again | The normal rule of check 4: refused unless a replacement was requested. With `--replace`, it proceeds as a reinstall; with `--force` too, it repairs a drifted module. |
| A replacement switches between `--path` and install by name | The normal replacement rule applies. The new record replaces the old one entirely: no old `source`, `version` or `zip_sha256` survives, and no history is kept. |
| Install root not writable | Refused before anything is written. |
| Interrupted while copying | Only `.tingle-new` is left; nothing is registered; the next install removes it first. |
| Replacement interrupted after the old folder is moved aside | The old map stays, [`tingle module list`](module-list.md) reports the interrupted install, and the next install completes the cleanup. |
| `foo/` (trailing slash), `./foo`, `foo/../foo` | Same as `foo`: the path is resolved with `pwd -P` before check 0. |
| `.` | Allowed. It resolves to the current folder, and the name comes from `module.json`, so the folder name does not matter. |
| Relative path | Resolved against the current folder when the command runs. |
| Path with spaces | Allowed. |
| Path starting with `-` | Must follow `--`, per the [flag syntax](README.md#flag-syntax). |
| `--path ""` | Refused by check 0: not a directory. |
| `<dir>` is a regular file, such as a zip | Refused by check 0 with the unzip hint; nothing written. |
| `<dir>` equals, is inside or contains the install root, directly or through a symlink | Refused by check 0; nothing written. |
| `<dir>` is itself a symlink to a folder | Allowed. The argument is resolved to its target; check 0 compares the resolved path, and the snapshot is taken from the target's contents. Symlinks *inside* the tree are still refused by check 8. |
| A file in the tree is not readable, or a folder cannot be read or entered | Refused by the snapshot step, which names the entry, before anything is written. |
| A FIFO, socket or device file in the tree | Refused by the snapshot step, which names the entry; the install does not hang. |
| `commands.json` or `module.json` is a folder | Refused: check 1 (no parse) or check 2. |
| `commands.json` or `module.json` is a symlink | Refused by check 8. |
| `module.json` is missing, or has no string `name` | Refused by check 2. |
| `module.json` `name` fails the name pattern | Refused by check 2. |
| `module.json` `name` differs from the `vendor/<x>/` folder in the map's paths | Refused by check 6. |
| `Commands.json` on a case-insensitive file system (macOS) | Known limitation, accepted. The lookup is by exact name and may match there. The file is copied with its original case. |
| Source on another file system or mount | No special case: the snapshot and staging copy the tree, they never rename it. |
| A setuid, setgid or sticky bit in the source | Installed without the bit. |

## Tests

> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)

- Valid module: code and map both present, the map written last.
- Invalid JSON: nothing written.
- Reserved module name: refused, the message names the collision, nothing
  written.
- Module name failing the pattern: refused.
- Already installed without a replacement request: refused.
- Command name owned by a core command: refused, nothing written.
- Command name owned by another installed module: refused, nothing written;
  allowed when replacing that same module.
- `path` outside `vendor/<name>/`: refused.
- Referenced file missing: refused.
- Referenced file not executable: refused.
- Command name invalid, or a hub verb: refused.
- Symlink anywhere in the source tree: refused, nothing written.
- Leftover `.tingle-new` or `.tingle-old` folders from an earlier run: removed
  before staging.
- Replacement: the old code is kept as `.tingle-old` until the new map is
  written, then deleted.
- Install root not writable: refused.
- Interruption between the code copy and the map write of a fresh install: no
  command registered on the next load.
- A source tree holding `.tingle-integrity.json`, or any other top-level
  `.tingle-*` entry: refused, nothing written, and the message names the entry.
- A valid install writes `vendor/<name>/.tingle-integrity.json` with
  `format: 1`, one entry per regular file, in `LC_ALL=C` order, with hashes that
  match `tingle_sha256`, and no entry for the record itself.
- A `--path` install records the `source` `path`, with `version` and
  `zip_sha256` `null`.
- The record is inside the staged folder before step 4: a run cut off between
  steps 4 and 5 leaves an orphan folder whose record matches its files.
- A replacement swaps the record together with the folder; no field of the old
  record survives, including when the origin changes.
- A file name or a folder name holding a newline is refused; a file name holding
  spaces is recorded correctly.
- Installed name without `--replace`: refused with the exact text, nothing
  written.
- `--replace` on a module that is not installed: a plain install.
- `--replace` with a changed recorded file: refused, the file listed on stderr
  with the exact text, nothing written; with `--force`: replaced.
- `--replace` with a missing recorded file: refused; with `--force`: replaced.
- `--replace` with a missing or corrupt record, or an unknown `format`: refused;
  with `--force`: replaced.
- `--replace` with only an extra run-time file: replaced (not drift).
- `--replace` over a record with an absolute, `..`, empty or symlinked-folder
  path: treated as corrupt, and no file outside `vendor/<name>/` is opened.
- A recorded path that is a symlink or a folder: reported as changed, never
  followed.
- `--force` without `--replace`: refused, nothing written.
- `--replace` with the same version and zip hash: reinstalled.
- `--check`: exits with the same status as the real run; the install root is
  byte-identical afterwards; the temp dir is removed; the catalog is not
  refreshed; the trust notice is printed.
- No test needs a `/dev/tty`.

Install source and the meaning of "installed"
([#385](https://github.com/darthjee/tingle/issues/385)). Every refusal asserts
its exact text and that nothing is written under the install root:

- Layout: `commands.json` missing: refused. `module.json` missing, or with no
  string `name`: refused. `name` fails the name pattern: refused. `name` differs
  from the folder in the map's paths: refused by check 6. After install,
  `commands.json` and `module.json` are in `vendor/<name>/` and in the integrity
  record. The registered map is byte-identical to `commands.json`.
- Installed: each of the four rows of the map/folder table of check 4, without
  `--replace`, gives its exact refusal text (or proceeds). `--replace` over an
  orphan map: replaced, and `--force` has no effect. `--replace` over an orphan
  folder with a matching record (from an interrupted fresh install): replaced.
  Orphan folder with no record or a bad record: refused, then replaced with
  `--force`. An orphan map's commands block a collision in check 5.
- Location: a source that is the install root, inside `vendor/<name>/`, inside a
  `.tingle-new` leftover, a parent of the install root, or a symlink leading into
  the install root: all refused, nothing written. A missing path and `""`:
  refused. A regular file (`foo.zip`): refused with the unzip hint.
- Edge cases: trailing slash, `.`, relative path, path with spaces, symlinked
  `<dir>` argument: accepted.
- Security: a FIFO in the tree: refused, and the install does not hang (special
  files are tested through a FIFO only: `mkfifo` needs no root, and sockets and
  devices are covered by the same `find -type` rule). An unreadable file or
  folder: refused, with the entry named. A setuid file in the source is
  installed without the bit (setting `u+s` on your own file works without root
  on Linux and macOS). The temporary folder is gone after success, refusal and
  `--check`.
- Snapshot guarantee, at function level: the test calls `install/module.sh`'s
  snapshot function, changes the source afterwards, runs the checks and staging
  on the snapshot, and asserts that the installed tree matches the snapshot.
  This requires [#387](https://github.com/darthjee/tingle/issues/387) to expose
  the snapshot step as its own function. A test-only hook in production code
  (for example `TINGLE_TEST_AFTER_SNAPSHOT`) to drive the race end to end was
  rejected, and so was leaving the guarantee untested.
