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
| module source tree | the local directory tree that becomes `vendor/<name>/` |
| command map | the module's map, installed as `commands/vendor/<name>.json` |
| module name | `<name>` |
| install root | the tingle folder being installed into |
| replacement request | whether an installed module of the same name may be replaced |
| origin | `path`, or, for an install by name, `default` or `<source name>` with the catalog entry's `version` and `sha256`, all stored in the [integrity record](README.md#integrity-record) |

A `path` of `vendor/<name>/<file>` refers to `<file>` in the module source
tree.

> **Open question:** Where is the command map inside `<dir>`, what is the module name derived from, is `<dir>` itself the tree that becomes `vendor/<name>/`, and is the map file copied into it? (#385, see README.md#open-questions)

Install by name runs the [fetch step](catalog.md#fetch-step-contract) first and
hands the guard chain a local tree exactly as `--path` would, so the guard chain
itself does not change. The fetch step also hands over the origin, `version` and
`sha256` that the [write procedure](#write-procedure) records.

> **Open question:** What does `tingle module` offer beyond `list`, `install` and `remove`: flags, output format, and whether `--force` mirrors `tingle update --force`? (#381, see README.md#open-questions)

That question decides how a replacement is requested. This spec only fixes what
a replacement does.

## Guard chain

The policy is **fail closed**. All checks run before anything is written, in
this order. The first failure stops the chain.

| # | Check | Refused when |
|---|---|---|
| 1 | The command map | it does not parse, is not a single JSON object, declares no command, or a command has an empty or missing `path` or `short_help` |
| 2 | Names | the module name does not match `^[a-z][a-z0-9-]*$`, or a command name fails `command_name_is_valid` (malformed, or a hub verb) |
| 3 | Reserved module name | the module name is a core command name |
| 4 | Already installed | the module is already installed and no replacement was requested |
| 5 | Free command names | a command name is a core command name, or is registered by another installed module |
| 6 | The `path` rule | a `path` fails `command_path_is_safe "<name>" "<path>"` |
| 7 | Referenced files | a referenced file does not exist, is not a regular file, or is not executable |
| 8 | Symlinks | the module source tree contains a symlink, anywhere |
| 9 | Reserved entries | a top-level entry of the module source tree has a name starting with `.tingle-`, or the name of any file or folder in the tree holds a newline |
| 10 | Writability | the install root is not writable |

A refusal exits with a non-zero status, prints a message on stderr and
**writes nothing**: nothing is created, changed or removed, including the
vendor folders and any leftover staging folder.

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

### Check details

**1. The command map.** The check refuses every map that the loader would
reject as `not a valid command map` (see the
[map reading contract](README.md#map-reading-contract)). It is stricter than
the loader about `short_help`, which the loader replaces with
`(no description)`.

> **Open question:** How is a map handled whose key or value holds a NUL character (`\u0000` is legal JSON and shifts the field framing)? (#388, see README.md#open-questions)

> **Open question:** Is a map file that holds a raw NUL byte, which `jq` below 1.8.2 can accept, refused, or accepted as a known limitation? (#388, see README.md#open-questions)

> **Open question:** Must `path`, `short_help` and `long_help` be strings, may they hold newlines or other control characters, and what happens to a command whose value is not an object? (#388, see README.md#open-questions)

**2. Names.** Every top-level key of the map is a command name, so an extra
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

> **Open question:** Is a module name that equals a hub verb (`help`, `resolve`, `commands`) refused at install? (#389, see README.md#open-questions)

**4. Already installed.** Replacing is never implicit.

> **Open question:** Is a module installed when its map exists, its folder exists, or only both, and what does `install` do over an orphan folder or an orphan map? (#385, see README.md#open-questions)

**5. Free command names.** This is the install-time twin of the loader's
all-or-nothing collision rule. Without it, a module named `foo` that registers
`update` would pass every other check, only for the loader to skip it on every
invocation. The core set is the same runtime-derived set as in check 3. When a
replacement was requested, the commands of the module being replaced do not
count. The message names the command and its owner.

> **Open question:** Does the install collision check count the names declared by an installed map that the loader skips? (#390, see README.md#open-questions)

> **Open question:** May one module invoke another through `tingle <cmd>`, and does that make the flat command namespace a stability constraint? (#379, see README.md#open-questions)

**7. Referenced files.** The hub `exec`s the file directly, so a `main.sh`
without the execute bit is refused.

**8. Symlinks.** The `path` rule only looks at the text of the path, so a
`vendor/<name>/main.sh` that links to a file outside the install root would
pass it. Install is the only point where this can be enforced, because the
loader never looks at files on disk.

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

> **Open question:** Is a source inside the install root refused? (#385, see README.md#open-questions)

### Guards that depend on open questions

No guard exists for the topics below. Each answer may add one.

> **Open question:** Do modules carry a signature, and who verifies it? (#372, see README.md#open-questions)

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
| 2 | Copy the module source tree into `vendor/.<name>.tingle-new/`, keeping file permissions. Then hash the staged files and write the [integrity record](#the-integrity-record) inside that folder. |
| 3 | When replacing, rename `vendor/<name>/` to `vendor/.<name>.tingle-old/`. |
| 4 | Rename `vendor/.<name>.tingle-new/` to `vendor/<name>/`. |
| 5 | Write the map with rule S2: stage it as `commands/vendor/.<name>.json.tingle-new`, then rename it to `commands/vendor/<name>.json`. |
| 6 | Delete `vendor/.<name>.tingle-old/`. |

- **The map is written last.** No map is written before its code is in place.
- The old code is kept as `.tingle-old` until the new map is written.
- Step 4 never moves the staged folder *into* an existing `vendor/<name>/`.
- Staging names start with `.`, so no module name can name them, and the
  loader's `commands/vendor/*.json` glob never matches the staged map.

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
| Valid map, but `main.sh` lacks the execute bit | Refused. |
| Symlink anywhere in the module source tree | Refused, nothing written. |
| Source tree holds `.tingle-integrity.json`, or another top-level `.tingle-*` entry | Refused, nothing written; the message names the entry. |
| A file or folder name in the module source tree holds a newline | Refused, nothing written. |
| The same version and zip hash installed again | The normal rule of check 4: refused unless a replacement was requested. |
| A replacement switches between `--path` and install by name | The normal replacement rule applies. The new record replaces the old one entirely: no old `source`, `version` or `zip_sha256` survives, and no history is kept. |
| Install root not writable | Refused before anything is written. |
| Interrupted while copying | Only `.tingle-new` is left; nothing is registered; the next install removes it first. |
| Replacement interrupted after the old folder is moved aside | The old map stays, [`tingle module list`](module-list.md) reports the interrupted install, and the next install completes the cleanup. |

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
