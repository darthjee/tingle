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

- Every `tingle module` subcommand sources it, and `install/installer.sh` does
  not (see [install/module.sh interface](#installmodulesh-interface)). The
  guard chain therefore has exactly one implementation.
- It holds its own copies of `module_name_is_valid`, `command_name_is_valid`
  and `command_path_is_safe`, which behave exactly as the hub's. See
  [Naming](README.md#naming) and [The `path` rule](README.md#the-path-rule).
- It ships in the release zip, because `install` is in the allowlist.

## install/module.sh interface

What `install/module.sh` exposes to its callers, and how `install/installer.sh`
treats it ([#387](https://github.com/darthjee/tingle/issues/387)).

### Shape

- The file follows the shape of
  [`install/update.sh`](../../../../install/update.sh): it only defines
  functions and a few empty globals, sets no shell options and runs nothing
  when sourced.
- Its header has a `Functions:` list. That list is the whole interface; every
  other function is internal and may change freely.
- Every name uses the `module_` prefix. The exceptions are `read_command_map`,
  `command_name_is_valid` and `command_path_is_safe`, which keep the names of
  [the hub's copies](#the-map-reading-program).
- It sources its own dependencies,
  [`install/manifest.sh`](../../../../install/manifest.sh), the shared
  [lock](#lock) library [`install/lock.sh`](../../../../install/lock.sh) and
  the Docker helpers `install/docker.sh`, from
  its own folder, via `${BASH_SOURCE[0]}`. Callers
  source this one file. Sourcing a helper twice is harmless, because the helpers
  only define functions.
- Every `tingle module` subcommand (`install`, `remove`, `check`, `list` and
  `show`) sources it. `list` and `show` use its map reader and name checks,
  never `module_rehash`. Any record-reading helper they share also lives here,
  and its shape is left to
  [#395](https://github.com/darthjee/tingle/issues/395),
  [#414](https://github.com/darthjee/tingle/issues/414) and
  [#415](https://github.com/darthjee/tingle/issues/415).

### Public functions

| Function | Role | Ends with |
|---|---|---|
| `module_install_main <install_root> <source_tree>` | Orchestrates `tingle module install`: check 0, snapshot, lock, checks 1 and 2, recovery, checks 2a to 11, then the [write procedure](#write-procedure) (or the [dry run](#dry-run)). | `exit` |
| `module_remove_main <install_root> <name>` | Orchestrates [`tingle module remove`](module-remove.md): lock, recovery, drift guard, removal. | `exit` |
| `module_snapshot <source_tree> <dest_dir>` | The [snapshot step](#check-details), on its own so that the snapshot guarantee can be tested at function level. | `return` |
| `module_recover <install_root> <name> [--dry-run]` | The [recovery step](#recovery-step), shared by `install` and `remove`. With `--dry-run` it only reports what it would recover. | `return` |
| `module_rehash <module_dir>` | The shared [re-hash routine](#the-re-hash-routine). | `return` |
| `read_command_map <file>` | The [map reader](#the-map-reading-program). | `return` |
| `module_name_is_valid`, `command_name_is_valid`, `command_path_is_safe` | The [name](README.md#naming) and [path](README.md#the-path-rule) checks. | `return` |

`remove` is orchestrated here as well, not in `shell/module/`. It shares the
lock, the recovery step and the drift guard with `install`, and keeping every
write to `vendor/` in one file preserves the rule that `install/module.sh` is
the only implementation of the write paths.

### The request

- The two paths are positional:
  `module_install_main <install_root> <source_tree>`.
- The rest of the request is passed in globals, which `install/module.sh`
  declares empty when it is sourced:

  | Global | Value |
  |---|---|
  | `MODULE_REPLACE` | `1` or empty: the replacement request |
  | `MODULE_FORCE` | `1` or empty: force. `module_remove_main` reads it too. |
  | `MODULE_PRUNE_IMAGES` | `1` or empty: [`--prune-images`](#pruning-images-on-replacement) ([#410](https://github.com/darthjee/tingle/issues/410)). `module_remove_main` reads it too. |
  | `MODULE_DRY_RUN` | `1` or empty: the dry run. `module_remove_main` reads it too, for [`remove --check`](module-remove.md#dry-run). |
  | `MODULE_ORIGIN` | `path`, `default` or `<source name>` |
  | `MODULE_ORIGIN_VERSION` | the catalog entry's `version`, for an install by name |
  | `MODULE_ORIGIN_SHA256` | the catalog entry's `sha256`, for an install by name |

- `shell/module/main.sh` owns CLI parsing, usage text and its messages
  ([#389](https://github.com/darthjee/tingle/issues/389)). It parses the flags,
  sources `install/module.sh`, sets the globals and then calls the
  orchestrator. The globals must be set **after** sourcing, because sourcing
  declares them empty and would wipe earlier values.
- For an install by name, `main.sh` runs the
  [fetch step](catalog.md#fetch-step-contract) after sourcing and before setting
  the globals. It passes the chosen tree as `<source_tree>`, with the origin
  globals set from the catalog entry.
- `main.sh` refuses `--force` without `--replace`, and `--prune-images` without
  `--replace`, before calling, with the messages set under [Inputs](#inputs). `module_install_main` refuses that
  combination too, as a fail-closed guard against a caller bug (status 1, since
  the orchestrator never exits 2).
- **The `--path` trust notice** is printed by `module_install_main`, not by
  `main.sh`: when `MODULE_ORIGIN` is `path` or empty, on stderr, with no
  `tingle module install:` prefix, right after check 0 passes, in a real run and
  under `--check` alike. `main.sh` must not print it again
  ([implementation note 4](#implementation-notes-394)).

### Return or exit

- The step and query functions (`module_snapshot`, `module_recover`,
  `module_rehash`, `read_command_map` and the name checks) never exit. They
  print any refusal message on stderr and return non-zero. That way
  [`tingle module check`](README.md#tingle-module-check) can check several
  modules in one run, and tests can call them directly.
- The two orchestrators exit. `module_install_main` and `module_remove_main`
  exit 0 on success and 1 on every refusal or failure, and never 2
  ([#389](https://github.com/darthjee/tingle/issues/389), see
  [Exit codes](README.md#exit-codes)). Usage errors (status 2) are detected by
  `shell/module/main.sh` before it sources `install/module.sh`, so they never
  reach an orchestrator and never take the lock (see
  [Usage errors and help](README.md#usage-errors-and-help)).
- The orchestrator that runs owns the single EXIT trap. In order, the trap does
  any [rollback](#failed-write-and-rollback), releases the [lock](#lock) and
  removes the snapshot or fetch temporary folder. It runs on success, on
  failure and when SIGINT or SIGTERM ends the run (where those are not
  [ignored](#failed-write-and-rollback)). A run ended by a signal exits 1, not
  128 plus the signal number, so the orchestrator still exits only 0 or 1
  ([implementation note 10](#implementation-notes-394)).
- `MODULE_CLEANUP_PATHS` is a bash array of temporary paths that the
  orchestrator's trap also removes. `install/module.sh` declares it empty when
  sourced, so `main.sh` appends to it after sourcing.
- The only trap `shell/module/main.sh` may set before calling an orchestrator
  is the [fetch step](catalog.md#fetch-step-contract)'s work-folder trap, on
  EXIT, INT and TERM, which covers failures and signals during the fetch. Once
  the fetch succeeds, `main.sh` appends the work folder to
  `MODULE_CLEANUP_PATHS`, leaves its trap in place and calls the orchestrator.
  The orchestrator's trap replaces it when installed, and must cover every one
  of EXIT, INT and TERM, so the folder is never unprotected. From then on the
  orchestrator owns the single EXIT trap and removes the folder. Any other
  temporary path of `main.sh` is only registered in the array.
- `shell/module/main.sh` runs as its own process (the `run` verb of the
  entrypoint convention), so an orchestrator's `exit` ends only that command.

### The re-hash routine

`module_rehash <module_dir>` compares `<module_dir>` with its
[integrity record](README.md#integrity-record), keeping the semantics of
`tingle_sha256` in [`install/manifest.sh`](../../../../install/manifest.sh). It
ships with [#394](https://github.com/darthjee/tingle/issues/394), which writes
the integrity record and whose [drift guard](#replacement-and-the-drift-guard)
(check 11, `install --replace`) needs it. It is reused by `remove`
([#397](https://github.com/darthjee/tingle/issues/397)) and by
`tingle module check` ([#414](https://github.com/darthjee/tingle/issues/414)).

- **Output** on stdout: NUL-terminated records `<kind><TAB><path>`, where
  `<kind>` is `changed`, `missing` or `extra`. They come in record order, with
  the `extra` entries last.
- **Return status:**

  | Status | Meaning |
  |---|---|
  | 0 | the folder matches the record |
  | 1 | drift: at least one `changed` or `missing` record |
  | 2 | the record is missing or corrupt, or its `format` is unknown, or `<module_dir>` is a symlink or not a folder. Nothing is printed on stdout, and a reason is printed on stderr, prefixed `module_rehash: `. |

- **Corrupt record.** Besides a record that does not parse, is not a single
  JSON object of `format` 1, or has a `files` entry that is not an object with
  string `path` and `sha256`, a record is corrupt as a whole when one recorded
  path is unsafe: empty, absolute, holding a `..` component, holding a NUL or a
  newline, or going through **any** symlinked folder under `<module_dir>`
  (whatever the link points to). Every path is checked before any file is
  opened ([implementation note 8](#implementation-notes-394)).
- **Hashing.** One hashing process per batch of up to 500 files, with a
  fallback to `tingle_sha256` per file when a batch fails
  ([implementation note 9](#implementation-notes-394)).
- **Known limitation.** A file name that is not valid UTF-8 is recorded with
  U+FFFD in place of the bad bytes (`jq -R`), so the recorded path names no file
  and such a module always shows drift
  ([implementation note 12](#implementation-notes-394)).
- Callers sanitize the paths before printing them, per
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal).

### The map reading program

`install/module.sh` keeps its own copy of `JQ_MAP_PROGRAM` and
`read_command_map` (see the
[map reading contract](README.md#map-reading-contract)), for the same reason as
the [name checks](README.md#naming): the hub must not gain a sourced
dependency, and [`architecture.md`](../../architecture.md) allows no shared
internal library without a clear, recurring need. `tingle module list` and the
install checks use the copy in `module.sh`, so there are exactly two copies in
total: the hub's and `module.sh`'s. Both carry the raw NUL pre-check at the top
of `read_command_map` (`IFS= read -r -d '' _nul < "$1"`, which makes the
function print nothing for a file that holds a NUL byte), and the same stricter
program, so the copies stay byte-identical
([#388](https://github.com/darthjee/tingle/issues/388), see
[Minimum `jq` version](README.md#minimum-jq-version)).

The copies of `JQ_MAP_PROGRAM`, `read_command_map`, `module_name_is_valid`,
`command_name_is_valid` and `command_path_is_safe` are **byte-identical** in the
two files. A [test](#tests) extracts each copy from both files and compares
them. This is stronger than "behaves the same", and it makes the deliberate
duplication safe.

### Installer helper list

`install/installer.sh` does **not** add `module.sh` to its helper check list.
The list (`for helper in manifest.sh lock.sh update.sh verify.sh`) stays "the
helpers the installer sources". It gains `lock.sh`, because `update.sh` now
sources the shared [lock](#lock) library
([implementation note 13](#implementation-notes-394)). If the installer ever
sources `module.sh`, adding it to the list is part of that change. Instead, a release [test](#tests) asserts that the
release zip contains `install/module.sh`, which `shell/module/main.sh` needs.

### Interface alternatives considered

| Rejected | Why |
|---|---|
| Only one entry point (`module_install_main`) | The snapshot test and the shared re-hash routine need separately callable functions. |
| Step functions only, with `shell/module/main.sh` chaining them | The order of the chain (lock placement, recovery before the checks that read the installed state, the map written last) is a safety property, and it would then live in the caller. |
| `remove` in `shell/module/` | Its lock, recovery and drift guard would be split across two files. |
| Positional booleans (`module_install_main root tree 1 "" 1 ...`) | Unreadable at the call site and easy to misorder. |
| `--replace`-style options re-parsed inside `module.sh` | A second parser of the same flags, which can drift from `main.sh`'s. |
| Environment variables, as `installer.sh` uses `TINGLE_UPDATE_*` | They are exported to every child process (`jq`, `cp`, `find`) and can be inherited from the caller's environment by accident. Plain shell globals, reset when the file is sourced, cannot. |
| Everything exits, as `update_die` does | `check` could not continue past the first module, and every unit test would need a subshell. |
| Everything returns, with the caller owning the trap | The trap order (rollback, then unlock, then cleanup) is a safety property that would end up in the caller. |
| The hub sources `install/module.sh` | The hub entrypoint must not gain a sourced dependency. |
| `module.sh` asks the hub to read a map (a new hidden verb) | It adds a hub verb, a process per map, and a hub-to-installer coupling. |
| A third file holding only the reader, sourced by both | The same objection as sourcing `module.sh` from the hub. |
| Adding `module.sh` to the installer's helper list now | A first install or `tingle update` would fail on a file the installer never uses, and the list would no longer mean "what I source". |

## Inputs

| Input | Meaning |
|---|---|
| module source tree | the tree that becomes `vendor/<name>/`: the resolved `<dir>` for `--path`, or the tree the [fetch step](catalog.md#fetch-step-contract) chooses inside the unpacked zip for install by name |
| command map | `commands.json` at the root of the module source tree, installed as `commands/vendor/<name>.json` and also copied into `vendor/<name>/` with the rest of the tree |
| module name | `<name>`: the `name` key of `module.json` at the root of the module source tree |
| install root | the tingle folder being installed into |
| replacement request | `--replace`: an installed module, or an orphan half, of the same name may be replaced. On a module that is not installed it is a plain install. |
| force | `--force`: proceed over drift found by the [drift guard](#replacement-and-the-drift-guard). Only with `--replace` |
| prune images | `--prune-images`: with `--replace`, also remove the Docker images the old version declared and the new one does not (see [Pruning images on replacement](#pruning-images-on-replacement)). Only with `--replace` |
| dry run | `--check`: run every check, write nothing (see [Dry run](#dry-run)) |
| origin | `path`, or, for an install by name, `default` or `<source name>` with the catalog entry's `version` and `sha256`, all stored in the [integrity record](README.md#integrity-record) |

A `path` of `vendor/<name>/<file>` refers to `<file>` in the module source
tree. The tree itself becomes `vendor/<name>/`: there is no wrapper folder (see
[Layout](README.md#layout),
[#385](https://github.com/darthjee/tingle/issues/385)).

- The command map has a fixed name, `commands.json`, at the root of the tree.
- The module name comes from the `name` key of `module.json`, at the root of
  the tree. `module.json` is therefore required, with at least a string `name`.
  The rest of its schema and of its validation is in
  [Module metadata](README.md#module-metadata).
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
`--prune-images` without `--replace` is refused the same way, with
`tingle module install: --prune-images requires --replace` (status 2, nothing
written, see [#410](https://github.com/darthjee/tingle/issues/410)). The flags and the origin reach `install/module.sh` in the
[request globals](#installmodulesh-interface)
([#387](https://github.com/darthjee/tingle/issues/387)).

## Guard chain

The policy is **fail closed**. All checks run before anything is written, in
this order. The first failure stops the chain.

| # | Check | Refused when |
|---|---|---|
| 0 | Source location | the source is missing or is not a directory (a regular file, such as a zip, gets the unzip hint), or its resolved path (`pwd -P`) equals the install root, is inside it, or contains it |
| — | Snapshot (not a numbered check) | the tree holds a special file (FIFO, socket, block or character device) or an unreadable entry, or the copy into the snapshot fails |
| 1 | The command map | `commands.json` is missing at the root of the tree, or it does not parse, is not a single JSON object, declares no command, or a command has an empty or missing `path` or `short_help` |
| 2 | Names | `module.json` is missing, or its root is not a JSON object, or it holds no string `name`; the module name (`module.json`'s `name`) does not match `^[a-z][a-z0-9-]*$`, or a command name fails `command_name_is_valid` (malformed, or a hub verb) |
| 2a | Compatibility | `module.json`'s `min_tingle_version` is present and is not a string matching `^[0-9]+\.[0-9]+\.[0-9]+$`, or is above the installed tingle version (see [Compatibility](README.md#compatibility)) |
| 2b | Metadata | `module.json`'s `version` or `description` is present and is not a string (see [Module metadata](README.md#module-metadata)) |
| 3 | Reserved module name | the module name is a core command name or a hub verb (`help`, `resolve`, `commands`) |
| 4 | Already installed | either half of the name exists (`commands/vendor/<name>.json` or `vendor/<name>/`) and no replacement was requested |
| 5 | Free command names | a command name is a core command name, or is registered by another installed module or by another name's orphan map |
| 6 | The `path` rule | a `path` fails `command_path_is_safe "<name>" "<path>"`, including a `path` whose `vendor/<x>/` folder differs from `module.json`'s `name` |
| 7 | Referenced files | a referenced file does not exist, is not a regular file, or is not executable |
| 8 | Symlinks and special files | the snapshot contains a symlink, anywhere (special files and unreadable entries are already refused by the snapshot step) |
| 9 | Reserved entries | a top-level entry of the module source tree has a name starting with `.tingle-`, or the name of any file or folder in the tree holds a newline |
| 10 | Writability | the install root, `vendor/` or `commands/vendor/` is not writable; when `vendor/` or `commands/vendor/` is absent, the folder that would create it (the install root, or `commands/`) is not writable |
| 11 | Drift guard | a replacement was requested, the module is installed, its tree has drifted from its integrity record, and `--force` was not given (see [Replacement and the drift guard](#replacement-and-the-drift-guard)) |

A refusal exits with status 1 (see [Exit codes](README.md#exit-codes)), prints a message on stderr and
**writes nothing**: nothing is created, changed or removed, including the
vendor folders. Two writes are exempt: the [lock](#lock), which is released on
exit, and the [recovery step](#recovery-step), which runs after checks 1 and 2
and before checks 2a to 11, and only repairs the staging leftovers of the
target name that an earlier interrupted run left behind. A refusal at check 0, at the snapshot, at the
fetch step or at the root's writability test comes before both, so it writes
nothing at all.

The snapshot step is not a write under the install root: it writes only to its
private temporary folder outside it, so "a refusal writes nothing" still holds
for the install root. The temporary folder is removed on success, on refusal
and under `--check`, through a trap on exit.

**Where the lock is taken**
([#386](https://github.com/darthjee/tingle/issues/386)). A real run takes the
[lock](#lock) part way through the chain:

1. Check 0, the snapshot and, for an install by name, the
   [fetch step](catalog.md#fetch-step-contract) run first, **outside the
   lock**. They read only the source and a temporary folder outside the install
   root, and a slow or hanging download must not block `tingle update`,
   `install` or `remove`.
2. The install root is tested with `test -w` (the first part of
   [check 10](#check-details)). A non-writable root is refused here with the
   writability message, rather than as "could not take the lock".
3. The lock is taken.
4. Checks 1 and 2 run on the snapshot. They read the target name from
   `module.json`, which the recovery step needs
   ([implementation note 3](#implementation-notes-394)).
5. The [recovery step](#recovery-step) runs for the target name.
6. Checks 2a to 11 run, then every step of the
   [write procedure](#write-procedure), all under the lock. Nothing the checks
   read can change between the check and the write.
7. An EXIT trap releases the lock, after any
   [rollback](#failed-write-and-rollback).

`--check` takes no lock; see [Dry run](#dry-run).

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
source that does not exist or is not a directory. It has three refusals,
whose exact texts are in [module-install.md](module-install.md#messages):

- the source overlaps the install root;
- the source is missing, or is anything other than a directory or a regular
  file;
- the source is a regular file, such as a zip: the text adds the unzip hint, as
  zip support for `--path` is [deferred](module-install.md#behaviour).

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

- a special file (FIFO, socket, block or character device). Reading a FIFO
  while hashing would hang the install, and none of them belongs in a module;
- an entry that is not readable, or a folder that cannot be read or entered.
  The failure is caught before anything is written, not halfway through
  staging.

Both refusals name the entry by its full resolved source path (the path the
user can fix), while checks 7, 8 and 9, which run on the snapshot, name an
entry relative to the module tree
([implementation note 7](#implementation-notes-394)). Their exact texts are in
[module-install.md](module-install.md#messages).

It then copies the tree with `cp -RP` into a private `mktemp -d` folder outside
the install root. A copy that fails partway (for example the disk is full, or
the source vanishes) is a refusal: the temporary folder is removed, and nothing
is written under the install root. The cost is one extra copy of the tree,
accepted since a module is small next to the safety gained. The snapshot is its
own function of `install/module.sh`,
[`module_snapshot`](#installmodulesh-interface), so that it can be tested on its
own (see [Tests](#tests);
[#387](https://github.com/darthjee/tingle/issues/387)).

`module_snapshot <source_tree> <dest_dir>`: `<dest_dir>` must not exist yet,
and its parent must be the private `mktemp -d` folder; the snapshot tree is
`<dest_dir>` itself, whose root keeps the source folder's mode. The copy runs
under `umask 0`, so the `rwx` bits are kept as shipped (the parent is private),
and every folder of the snapshot then gets `u+w`, so the trap can always delete
it ([implementation note 5](#implementation-notes-394)).

Snapshot alternatives considered:

| Rejected | Why |
|---|---|
| Accept the TOCTOU window as a documented limitation | The source is trusted anyway, but the checks, hashes and installed bytes could then differ, and `--path` and install by name would follow different pipelines. |
| A size limit on the tree | Bundled libraries make any limit arbitrary. Hashing and copying cost time in proportion to the tree's size, which is accepted. Zip bomb limits for sources belong to the [fetch step](catalog.md#fetch-step-contract) (#401). |

**1. The command map.** The map is `commands.json` at the root of the tree; a
missing `commands.json` is refused before any parse, and a folder of that name
does not parse. The lookup is by exact name. The check refuses every map that the loader would
reject as `not a valid command map` (see the
[map reading contract](README.md#map-reading-contract)). It is stricter than
the loader about `short_help`, which the loader replaces with
`(no description)`.

The shared reader's rules
([#388](https://github.com/darthjee/tingle/issues/388)) therefore refuse a map
at install, with the existing "not a valid command map" refusal and nothing
written, when:

- a command value is not an object;
- `path`, `short_help` or `long_help` is neither absent, `null` nor a string;
- a command name or a `path` holds a control character (C0 including NUL, DEL,
  C1);
- the file holds a raw NUL byte, on every `jq` version.

A control character in `short_help` or `long_help` is **not** a refusal: the
reader has already replaced it with `?`, so the check sees the sanitized text.
The "empty `short_help`" refusal of the table below applies to what the reader
returns. The install check reads the map through the same `read_command_map`
as the loader, so the install side and the loader cannot disagree on what a
valid map is.

**2. Names.** The module name is the `name` key of `module.json`, at the root
of the tree. A missing `module.json`, one that does not parse (a folder of that
name, for example), one whose root is not a JSON object (an array or a scalar
has no `name`), or one that holds no string `name`, is refused
([#385](https://github.com/darthjee/tingle/issues/385)). The other keys and the
rest of the validation are in
[Module metadata](README.md#module-metadata): the type of `version` and
`description` is checked by [check 2b](#check-details), and an unknown key is
never refused. The name must then match the module name pattern.

Every top-level key of the map is a command name, so an extra
top-level key such as a version string is refused unless it is a valid command
with a valid entry. Module metadata belongs in `module.json`, at the root of
the module source tree.

**2a. Compatibility**
([#376](https://github.com/darthjee/tingle/issues/376)). It runs right after
check 2 has read `module.json`'s `name`, and before any write. It reads the
optional `min_tingle_version` key of the same `module.json` (see
[Compatibility](README.md#compatibility)).

- No key: the check passes. This is never a refusal or a warning.
- The value is not a string, or does not match `^[0-9]+\.[0-9]+\.[0-9]+$` (for
  example `v1.0.0`, `1.0` or `>=1.0.0`): refused, as an author error. The value
  is never echoed raw; it goes through the
  [untrusted-text rules](README.md#untrusted-text-on-the-terminal).
- The installed version is `<root>/tingle.json` → `version`. The two versions
  are compared per component, as integers, in `jq` (`split(".") |
  map(tonumber)`, compared as arrays), which works with `jq` 1.6. `0.10.0` is
  above `0.9.0`. An equal version passes.
- The declared minimum is above the installed version: refused, with the
  remedy `tingle update`.
- The installed version is unknown (`"unknown"`, no `tingle.json` as in a git
  checkout, or an unreadable or corrupt `tingle.json`): the check is
  **skipped**, a warning is printed on stderr, and the install proceeds.
  Repairing `tingle.json` is `tingle update`'s job, not `install`'s.
- `--check` reports the same refusal, with the same exit status.
- A refused `--replace` leaves the installed module in place, as every refusal
  of the chain does.
- There is no override flag. `--force` keeps its single meaning, the
  [drift override](#replacement-and-the-drift-guard).

The exact texts are in [module-install.md](module-install.md#messages).

**2b. Metadata**
([#391](https://github.com/darthjee/tingle/issues/391)). It runs on the same
parsed `module.json` as checks 2 and 2a, right after 2a and before any write
(see [Module metadata](README.md#module-metadata)).

- A present `version` or `description` that is not a string (a number, an
  object, an array, a boolean or `null`) is refused, as an author error. The
  file holds the schema, so the refusal is made at the one point where the
  author can fix it, and `list` and `show` can rely on the types afterwards.
- It sets no length limit and no pattern on `version`; control characters in
  either string are accepted and sanitized only when printed. An empty
  `description` is accepted.
- It never refuses an unknown key (`source` included), as the constraint agreed
  in [#376](https://github.com/darthjee/tingle/issues/376) requires. With
  duplicate keys the last one wins, as in `jq`.
- The refusal names the key and the expected type, never the value. The text is
  `tingle module install: module.json: <key> is not a string; fix module.json in the module`,
  with `<key>` `version` or `description`. When both are wrong, the first one in
  that order is reported.
- `--check` reports the same refusal, with the same exit status.
- A refused `--replace` leaves the installed module in place, as every refusal
  of the chain does.
- There is no override flag. `--force` keeps its single meaning, the
  [drift override](#replacement-and-the-drift-guard).

The exact texts are in [module-install.md](module-install.md#messages).

**3. Reserved module name.** The module name is refused when it is a core
command name **or a hub verb** (`help`, `resolve`, `commands`). The refusal text
is `module name '<name>' is reserved`
([#389](https://github.com/darthjee/tingle/issues/389)).

- **Core command names** are the command names that the core maps register. The
  set is derived at runtime from the keys of `commands/*.json`, never from a
  written-out list: a written list ages, and would miss commands such as
  `code_check` and `kube`, which do not live in `shell.json`. If a core map
  cannot be read, the install is refused. The message names the collision.
- **Hub verbs** are a fixed list, as in `command_name_is_valid`. The core set
  stays runtime-derived.
- The hub-verb rule is install-only, like the core-name rule today. The loader
  does not skip a vendor map whose file name is a hub verb. Such a map can only
  appear when placed by hand, and its command names are still checked. It is not
  part of `module_name_is_valid`, which stays a pattern check.
- The same check applies with `--check`.

| Alternative | Why not |
|---|---|
| Allow a module named after a hub verb | No dispatch conflict, because module names are not dispatched. But `tingle module show help` next to `tingle help` reads as an alias, and a module conventionally ships a command of its own name, which `command_name_is_valid` would then refuse anyway. |
| Encode it in `module_name_is_valid` | The pattern check would then hold a word list, and the loader would start skipping such maps, which is a new loader rule for no gain. |

Note for the future move epics: when `linux`, `code_check` or `kube` leaves
core ([core split](README.md#core-split),
[#383](https://github.com/darthjee/tingle/issues/383)), its name drops out of
the reserved set. The epic that moves it must keep that name from being
claimed by another module (from `--path` or a non-default source); see
[Obligations for each move epic](README.md#obligations-for-each-move-epic).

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
| either half a symlink | | refused: symlink, **even with `--replace`**, with no flag to override it |

Each row has its own refusal text (already installed, orphan map, orphan
folder, symlink), set in [module-install.md](module-install.md#messages). The
orphan texts suggest both `--replace` and `tingle module remove <name>`.

**A symlinked half is refused**
([#390](https://github.com/darthjee/tingle/issues/390)). A module installed by
tingle never holds a symlink as its folder or its map, so one at
`vendor/<name>` or `commands/vendor/<name>.json` was placed by hand (for
instance a developer linking a working copy). The row comes first: it applies
whatever the other half is, and `--replace` never moves, hashes, reads or
deletes through a link. The refusal names the path, says it is a symlink and
that tingle does not replace through one, and points to
`tingle module remove <name>`, which unlinks it and never touches the target.

- Every check on a vendor path tests `-L` before `-e` or `-d`, so a **dangling**
  symlink is never read as "absent" and is refused like any other.
- A link to another module's folder is refused the same way; the target module
  is never read or touched.
- A symlink *inside* a module folder is unchanged: drift if it is recorded, and
  a run-time file if it is not. Only the folder and the map are tested here.
- A symlinked folder is never handled as `link/`: it is renamed and deleted
  without a trailing slash, never as `rm -rf link/`, so only the link goes (see
  [`remove`](module-remove.md)).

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
| `--replace` follows or replaces a symlinked half | It would move, hash or delete through a link, and break the rule that nothing outside `vendor/<name>/` is read ([#390](https://github.com/darthjee/tingle/issues/390)). A dev-link feature can come later as its own issue. |

**5. Free command names.** This is the install-time twin of the loader's
all-or-nothing collision rule. Without it, a module named `foo` that registers
`update` would pass every other check, only for the loader to skip it on every
invocation. The core set is the same runtime-derived set as in check 3. When a
replacement was requested, the commands of the module being replaced do not
count. The message names the command and its owner.

An orphan map's commands are live, because the loader reads the map alone. They
therefore count as taken by that map's name, unless that name is the one being
replaced ([#385](https://github.com/darthjee/tingle/issues/385)).

**Names claimed by skipped maps: counted**
([#390](https://github.com/darthjee/tingle/issues/390)). Check 5 counts the
command names of **every** installed map, including a map the loader skips. A
name that fails `command_name_is_valid` is ignored, since a new module cannot
declare it. A map that does not parse declares no readable name, so it claims
nothing.

- The loader's rule is unchanged: at run time a skipped map registers nothing
  (see [`register_vendor_map`](loader.md#register_vendor_map)). The guard is
  deliberately stricter than the loader.
- Why: the guard's job is that **an install never creates a collision that a
  later change can flip**. Suppose `S` is skipped only because `first` holds
  `foo`. If the guard ignored `S`, a new module could take `S`'s `bar`. Removing
  `first` would then un-skip `S`, and `S` and the new module would collide at
  load, with the winner chosen by sort order. Counting every installed map
  makes check 5 a pure function of the installed maps, with no loader
  simulation, no dependence on sort order and no second copy of the loader
  policy. It is the same fail-closed stance as check 4.
- Every map counts, including one whose file name is not a valid module name
  (the loader drops it, but its names are still claimed). A map that is a
  symlink or not a regular file is skipped without being read through
  ([implementation note 11](#implementation-notes-394)).
- Cost: a broken installed module blocks its names until it is removed or
  replaced. `--replace <broken>` works, because the commands of the module being
  replaced never count.
- Refusal text: it names the command and the owner module, says the owner may be
  skipped, and points to `tingle module list` (for whether that module is
  skipped) and to `tingle module remove <module>`. No new flag. The exact text is
  in [module-install.md](module-install.md#messages).

| Alternative rejected | Why |
|---|---|
| Count only what the loader registers | It needs the loader's whole policy at install time, and it gives the flip described above. |
| Count only maps that are not skipped for a collision | It is a partial copy of the policy, with the same flip. |

The collision check protects no module that another module calls, because the
guard chain knows of no dependency between modules
([#379](https://github.com/darthjee/tingle/issues/379), see
[Inter-module calls](README.md#inter-module-calls)).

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
refused them. Only regular files and folders are installed. A symlinked
`commands.json` or `module.json` is refused earlier, by check 1 or 2, with the
same symlink text, because those checks read the files and never read through
a link ([implementation note 14](#implementation-notes-394)).

**9. Reserved entries.** tingle writes `.tingle-integrity.json` into
`vendor/<name>/`, so a module may not ship it, or any other top-level entry
whose name starts with `.tingle-`: those names are reserved (see
[Integrity](README.md#integrity-record)). The refusal names the entry, and
nothing is overwritten, so a record planted in a source tree is never installed.
A newline in a file or folder name is refused because the integrity record
follows the rule of the release `MANIFEST`, whose line format cannot represent
such a name. A folder's name is part of the recorded path of every file under
it, so folders are checked too. Spaces are fine.

**10. Writability.** Three folders are tested with `test -w`, and each one
that is not writable is refused before anything is written
([#386](https://github.com/darthjee/tingle/issues/386)):

- **The install root**, tested *before* the [lock](#lock) is taken (see
  [Where the lock is taken](#guard-chain)), so a non-writable root gets the
  writability message rather than "could not take the lock". Taking the lock
  (`mkdir`) is itself a real write to the root, so it confirms the test.
- **`vendor/`** and **`commands/vendor/`**, tested after the lock is taken and
  the [recovery step](#recovery-step) has run, and before anything else is
  written. When one is absent, the folder that would create it is tested
  instead: the install root for `vendor/`, and `commands/` for
  `commands/vendor/`.

The refusal is
`tingle module install: <folder> is not writable; fix its permissions`.

- **`test -w` is advisory.** It can be wrong for a read-only mount, ACLs, or
  the root user. A write that still fails goes through the
  [rollback](#failed-write-and-rollback), so the result is still "nothing
  written".
- **Same-parent renames** (steps 3 and 4 of the
  [write procedure](#write-procedure), and the trash rename) need write
  permission on `vendor/` only, not on the folder being moved, so
  `vendor/<name>/` itself is not checked.
- [`remove`](module-remove.md) runs the same tests, with its own command name in
  the refusal.
- `--check` runs the same tests and reports the refusal the real run would get.

Check 10 alternatives considered:

| Rejected | Why |
|---|---|
| Checking the install root only | A non-writable `vendor/` or `commands/vendor/` would only be caught by the rollback, with a less specific message. |
| Probe writes (create and delete a file in each folder) | An extra write that needs its own cleanup on interrupt, for little gain over `test -w` backed by the rollback. |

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
  `tingle module check` (#414). It is
  [`module_rehash`](#the-re-hash-routine)
  ([#387](https://github.com/darthjee/tingle/issues/387)).
- **Drift** is a recorded file that has changed or is missing. A recorded path
  that is no longer a regular file (a folder or a symlink), or is unreadable,
  counts as changed. Symlinks are never followed.
- A missing, corrupt or unknown-`format` record is drift. A record with an
  unsafe path (empty, absolute, holding a `..` component, a NUL or a newline, or
  going through any symlinked folder under `vendor/<name>/`, see
  [the re-hash routine](#the-re-hash-routine)) is corrupt as a whole, and
  nothing outside `vendor/<name>/` is read.
- Extra (unrecorded) files are run-time files, not drift.
- On drift without `--force`, the replacement is refused and the drifted files
  are listed on stderr:

  ```
  tingle module install: <name> has local changes:
    changed: <file>
    missing: <file>
  use --force to replace it anyway
  ```

  A missing or corrupt record is reported in the same shape, naming the record:
  the indented line is `missing: .tingle-integrity.json` or
  `corrupt: .tingle-integrity.json` (a record of unknown `format`, or one that
  is a symlink or holds an unsafe path, is `corrupt`).
- With `--force`, the replacement proceeds. `--force` with no drift has no
  effect.
- `--replace` with the same version and zip hash proceeds as a reinstall. With
  `--force`, this is the documented way to repair a drifted module.
- Re-hashing always reads from disk, with no cache and no size limit; files are
  hashed in batches of up to 500 files per process.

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

### Pruning images on replacement

([#410](https://github.com/darthjee/tingle/issues/410).) `install --replace
--prune-images` also deletes the Docker images that the **old** version
declared in `images` (see [Module metadata](README.md#module-metadata)) and the
new version does not. Without the flag, a replacement leaves every image in the
cache, as before. The flag is opt-in and only with `--replace`. On a module that
is not installed, `--replace` is a plain install and `--prune-images` has
nothing to prune: it prints `<name> declares no images; no image was removed`
and goes on.

The Docker preflight and removal helpers live in `install/docker.sh`, shared
with `tingle update --prune-images`
([#473](https://github.com/darthjee/tingle/issues/473)); the behaviour here is
unchanged.

- **What is read, and when.** The installed `vendor/<name>/module.json` (or the
  one in `.tingle-old` under a simulated recovery) gives the old list, and the
  new tree's `module.json` (in the snapshot) gives the new list. Both are read
  after the [drift guard](#replacement-and-the-drift-guard) passes and before
  anything is staged or written. A refused replacement reads neither and calls
  no Docker command. Both lists use the validation of
  [`remove`](module-remove.md#pruning-images): a malformed old list is ignored
  with a warning, a malformed new list counts as an empty one, and a `-` entry
  is skipped.
- **Docker preflight before the write.** When there is at least one candidate,
  `command -v docker` and `docker info` (10 s timeout) run before the write
  procedure. If Docker is missing or not running, the replacement is refused
  with status 1, **nothing is written**, and the old version stays. It also runs
  under `--check`.
- **Selection.** The selection of
  [`remove`](module-remove.md#pruning-images) applies, with the extra step 3c:
  a candidate is also kept, as `still declared by the new version`, when its
  image ID equals the ID of an image the new version declares. The comparison is
  by image ID, so a retag of the same image is still the same image. The new
  version's own images are never inspected for anything else, and tingle never
  pulls them.
- **Order.** The images are removed after the write procedure ends
  successfully, so the new version is in place first. If the write fails and is
  rolled back, no image is removed.
- **Output and failure** are the ones of `remove`: `Removed image <ref>` on
  stdout (`Would remove image <ref>` under `--check`), `kept image <ref>
  (<reason>)` on stderr with the prefix `tingle module install: `, and a failed
  `docker image rm` is reported, with exit 1 at the end while the module stays
  replaced.
- The same-version reinstall (`--replace` with the same version and zip hash)
  prunes by the same rule. Both lists then match, so every image is kept as
  `still declared by the new version`, and nothing is removed.

### Dry run

With `--check`, the chain runs to completion, including the
[fetch step](catalog.md#fetch-step-contract) for an install by name and the
drift guard when `--replace` is given, but the
[write procedure](#write-procedure) does not run.

- The fetch step downloads into a `mktemp -d` folder, which is removed
  afterwards. For `--path`, the snapshot is taken and removed in the same way.
- Nothing is written under the install root: no folder is created, and no
  leftover staging folder is removed.
- **No lock is taken**: no lock directory is created. If a live
  [lock](#lock) is present, `--check` reports the busy refusal the real run
  would get, and exits as it would.
- **Recovery is simulated.** When the [recovery step](#recovery-step) would roll
  a lone `.tingle-old` back, `--check` runs the checks as if the rollback had
  happened and prints an extra line,
  `Would recover <name> from an interrupted replacement`, so it still reports
  the status the real run would have. Checks 1 and 2 run first, as in a real
  run, so a source whose map or `module.json` is refused gets its refusal and
  no `Would recover …` line.
- A stale lock is neither cleared nor reported under `--check`: only a lock
  held by a live process is a refusal.
- [Check 10](#check-details) runs the same writability tests as a real run.
- With `--prune-images`, the Docker preflight and the selection run too, using
  only the read-only Docker commands, and print `Would remove image <ref>` and
  the `kept image …` lines. `docker image rm` is never called.
- The catalog is not refreshed.
- The trust notice is printed exactly as in a real run.
- The exit status equals the real run's: 0 when it would succeed, 1 when it
  would be refused (a usage error is 2, as without `--check`). Without `--force`, drift is reported as a refusal.

`--check` here is a dry run, not the
[`tingle module check`](README.md#tingle-module-check) integrity check; the two
share a word, following `tingle update --check`. What `--check` prints is in
[module-install.md](module-install.md#messages).

### Guards that depend on open questions

No guard exists for the topics below. Each answer may add one.

No signature guard: signing is deferred (see [Signing](README.md#signing)).

The minimum tingle version now has a guard: [check 2a](#check-details)
([#376](https://github.com/darthjee/tingle/issues/376)).

No guard exists for [Docker images](README.md#docker-images) either, and this is
settled ([#375](https://github.com/darthjee/tingle/issues/375)): tingle never
checks them at install. A check on declared image references was rejected,
because a declaration does not bind what the entry point runs. The optional
`images` key is read only by the opt-in
[`--prune-images`](#pruning-images-on-replacement)
([#410](https://github.com/darthjee/tingle/issues/410)), and a malformed value
never refuses an install.

## Lock

`install` and [`remove`](module-remove.md#lock-and-writability) take one lock
for the whole install root, shared with `tingle update`
([#386](https://github.com/darthjee/tingle/issues/386)).

- **Path and protocol.** The lock is `<root>/.tingle-update.lock/`, the lock
  `install/update.sh` already takes, with the same protocol: an atomic `mkdir`,
  with the owner's pid written to `pid` inside it.
- **One copy of the protocol.** The helper lives in the shared library
  `install/lock.sh`, moved out of `install/update.sh` by
  [#394](https://github.com/darthjee/tingle/issues/394), and used by
  `tingle update`, `install` and `remove`. Keeping the existing name means a
  `tingle update` from an already-released version also serializes against
  module writes.
- **Interface.** `tingle_lock_take <root>` never waits and prints nothing. It
  returns 0 when the lock is taken (`TINGLE_LOCK_DIR` is set), 1 when a running
  process holds it (`TINGLE_LOCK_HOLDER` is set to its pid) and 2 when it
  cannot be taken for another reason (the root cannot be written, the pid file
  cannot be written, or the lock keeps coming back). Before clearing a stale lock it calls the caller's
  `tingle_lock_on_stale <lock> <old pid or empty>` hook, when defined, so each
  caller keeps its own warning. `tingle_lock_release` removes the lock only
  when its `pid` is this process's, and is safe to call twice.
- **Stale lock.** A lock whose process is gone, or that has no pid file, is
  stale: it is cleared with a message and taken. Only an all-digit value in
  `pid` counts as a pid; anything else makes the lock stale. A live process of
  another user, which `kill -0` cannot signal (`EPERM`, for example pid 1),
  still holds the lock ([implementation note 2](#implementation-notes-394)). A
  stale lock is cleared by an atomic rename to `<lock>.stale.<pid>`, which is
  then deleted, so that when two processes judge the same lock stale only one
  clearer wins. Each clearer then retries the `mkdir`. Leftover
  `<lock>.stale.*` folders are removed. The helper is shared, so this also
  fixes the same race in `tingle update`.
- **A fresh lock is never cleared.** The rename alone is not enough: it lets
  only one clearer win the rename of a given folder, but a clearer that judged
  the lock stale and renames late can rename, and then delete, a fresh lock
  that a faster clearer has just taken at the same path, and both would then
  hold the lock. So after its rename a clearer compares the pid in the renamed
  folder with the pid it judged stale. On a mismatch it puts the lock back and
  retries, then sees the live holder and refuses. A test pinned the race
  before the fix
  ([M1](technical-checks.md#m1-install-guard-chain-tests-on-each-jq)).
- **Held by a running process:** refuse at once and never wait, as `update`
  does. The text is
  `tingle module <install|remove>: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`,
  followed by the line `if no tingle operation is running, remove <lock> by hand`
  (exact texts in [module-install.md](module-install.md#messages) and
  [module-remove.md](module-remove.md#messages)). The exit status is 1. The lock path and
  pid are printed with control characters replaced, per
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal).
- **Scope.** `install` takes the lock right before checks 1 and 2 and the
  [recovery step](#recovery-step) (`remove` right before the recovery step),
  and holds it through checks 1 to 11 and every write step. The fetch step, check 0 and the snapshot run before it (see
  [Where the lock is taken](#guard-chain)). An EXIT trap releases it, after any
  [rollback](#failed-write-and-rollback).
- **Commands that never take it.** `install --check` writes nothing and
  creates no lock directory; it reports a live lock as the refusal the real run
  would get. [`tingle module list`](module-list.md),
  [`tingle module check`](README.md#tingle-module-check) and the
  [loader](loader.md) are read-only and lock-free. They may briefly see an
  in-flight state; the renames and the map-last order keep that state harmless
  (no map whose code is missing on a fresh install), and the findings go away
  once the writer finishes.

**Why one lock for the whole root, and not one per module:**

- The collision check (check 5) reads every map, so two installs of
  *different* names can both claim the same command.
- `remove` frees commands that another install's check depends on.
- `tingle update` rewrites the core maps under `commands/`, which the collision
  check also reads.

**Known limitations, accepted:**

- **Pid reuse.** A stale lock whose pid now belongs to an unrelated live process
  is refused as busy. `tingle update` behaves the same today. The busy message
  names the lock path and says it can be removed by hand.
- **A shared install root on a network filesystem, used from several hosts.** A
  pid only means something on the host that wrote it; tingle does not support
  locking across hosts.
- **A planted lock.** On a shared install root, a lock holding the pid of a
  long-lived process (for example `1`) blocks module commands and
  `tingle update` for good. Whoever can write the install root can already
  plant code, which is the boundary set by the
  [trust model](README.md#trust-model); the busy message says how to clear the
  lock by hand.
- **Holding time.** The slowest part under the lock is the drift guard's
  re-hash, which grows linearly with the module's size and can briefly hold up
  a `tingle update`. The network fetch runs outside the lock.

Lock alternatives considered:

| Rejected | Why |
|---|---|
| A new generic `.tingle.lock` | Older releases of `update.sh` would not see it, so `update` would need to take both locks during a transition. |
| A lock only for module commands | It leaves the collision race with the core maps that `update` rewrites. |
| One lock per module name | It does not cover the collision check, which spans every map. |
| Waiting with a timeout | It needs a polling loop and a timeout that cannot be configured, for a personal tool where a clash is rare and a retry is cheap. |
| Locking only the write steps | It leaves a race between the check and the write (TOCTOU) on the collision check. |
| Readers taking the lock | `list` and `check` would then write, and would need a writable root. |

## Recovery step

The recovery step repairs what an interrupted earlier run left for the target
name ([#386](https://github.com/darthjee/tingle/issues/386)). It runs in both
`install` and [`remove`](module-remove.md), under the [lock](#lock): in
`remove` right after the lock is taken, and in `install` after checks 1 and 2,
which read the target name, and before checks 2a to 11. It replaces the old step 1
of the [write procedure](#write-procedure), which removed any leftover
`.tingle-new` and `.tingle-old`.

Step 3 of the write procedure is one atomic `rename`, so `.tingle-old` is always
a complete copy of the old folder. The on-disk state therefore tells the cases
apart without guessing:

| State | Action |
|---|---|
| `vendor/.<name>.tingle-old/` exists and `vendor/<name>/` does not | The swap never happened. Rename `.tingle-old` back to `vendor/<name>/` (roll back). The old module then works again with its old map. |
| `vendor/.<name>.tingle-old/` and `vendor/<name>/` both exist | The swap happened. Delete `.tingle-old`. This also covers a step 6 that was cut off partway through. When `vendor/<name>` is a symlink, `.tingle-old` is kept: check 4 refuses the symlink, and the real folder is not deleted. |
| Any leftover `vendor/.<name>.tingle-new/` or `vendor/.<name>.tingle-trash/` | Delete it (after the rows above). |
| A leftover staged map `commands/vendor/.<name>.json.tingle-new` | Delete it ([#390](https://github.com/darthjee/tingle/issues/390)). It is never loaded (the globs skip dot-names), but it is a leftover, and `list` reports it. |

After this step, the guard chain sees a consistent module, and the drift guard
of `--replace` (or of `remove`) runs on the restored old code as usual. The
step costs a few `stat` calls. A real run's recovery prints nothing; only
`--check` reports it, with its `Would recover …` line.

Why it is needed: a replacement cut off between step 3 and step 4 leaves no
`vendor/<name>/`, a complete `.tingle-old`, a complete `.tingle-new` and the
old map, still registered. Deleting `.tingle-old` first, as the old step 1 did,
would make the name look like an orphan map, so `--replace` would go ahead
without a drift guard and the old code would be lost for good. It may not be
fetchable again: a `--path` install, or a version the catalog no longer serves.

**Planted staging entries.** The staging entries of a name are
`vendor/.<name>.tingle-old`, `vendor/.<name>.tingle-new`,
`vendor/.<name>.tingle-trash` and the staged map
`commands/vendor/.<name>.json.tingle-new`. A `.tingle-old` is rolled back only
when it is a real folder: a directory, and not a symlink. If any staging entry
is a symlink or is not a folder, the run refuses with a message naming it and
deletes nothing. Every deletion of a leftover uses the exact path built from
the validated module name, and never follows a symlink. A staging entry that
is a symlink is the one case where the user removes it by hand (`list` says
so). A symlinked `vendor/<name>` or map is not a staging entry: it is refused
by [check 4](#check-details) and unlinked by [`remove`](module-remove.md)
([#390](https://github.com/darthjee/tingle/issues/390)).

**`--check`** writes nothing: it simulates the recovered state (a leftover staged
map is treated as already deleted) and prints
`Would recover <name> from an interrupted replacement` (see
[Dry run](#dry-run)). [`list`](module-list.md) stays read-only and reports the
state as its own `interrupted replacement` finding.

**Who cleans leftovers** ([#390](https://github.com/darthjee/tingle/issues/390)).
No new command: `tingle module remove <name>` (and `install --replace <name>`)
run the recovery step for the name they are given, and `list` names `remove` in
its remedy. A leftover belongs to one name, since one run holds the lock, so the
recovery step never cleans the staging entries of *other* names. The staged map
is the fifth entry the step deletes, and `list` reports it. A staging entry
whose name is not a valid module name (`.Bad.tingle-new`) is not managed: `list`
flags it as an unmanaged entry, to remove by hand. A recovery-only run (nothing
else to remove or install) leaves any installed module alone; a staged map next
to an installed module is deleted on the next `remove <name>` or
`install --replace <name>`.

Recovery alternatives considered:

| Rejected | Why |
|---|---|
| Roll forward (finish steps 4–6 from the staged `.tingle-new` when its integrity record is present) | It needs more state inspection, and it would complete a request whose source and flags the new run does not know. |
| Refuse and ask the user to fix it by hand | It pushes a mechanical, unambiguous repair onto the user. |
| A `tingle module clean` or `prune` command | A new command for a case that already has a remedy named by the finding ([#390](https://github.com/darthjee/tingle/issues/390)). |
| `list` cleaning on its own | `list` stays read-only and lock-free. |
| Cleaning at every `install` or `remove`, whatever the name | It widens deletion past the name the user asked for. |

## Write procedure

It runs only after every check passed. `vendor/` and `commands/vendor/` are
created if absent.

Rule S2 of [`install/installer.sh`](../../../../install/installer.sh) makes a
single file atomic: write `<dir>/.<name>.tingle-new`, then rename it over the
target, never copy in place. A module is a folder, so the same idea covers the
whole tree: stage it next to the target, then rename.

| Step | Action |
|---|---|
| 1 | Nothing left to do: leftovers of an earlier interrupted run are handled by the [recovery step](#recovery-step), which runs before the checks. |
| 2 | Copy the snapshot into `vendor/.<name>.tingle-new/` (under `umask 0`), keeping only the `rwx` permission bits (setuid, setgid and sticky are stripped), and add `u+w` to every staged folder. Then hash the staged files and write the [integrity record](#the-integrity-record) inside that folder. |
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
- **Staged folders are made owner-writable**
  ([#386](https://github.com/darthjee/tingle/issues/386)). Step 2 adds `u+w`
  to every staged **folder**: the owner bit only, never a group or other bit.
  Files keep their `rwx` bits as shipped. Without this, a module that ships a
  read-only folder (for example `0555`) installs fine but cannot be deleted, and
  every later step 6 and `remove` would leave a `.tingle-old` or
  `.tingle-trash` behind. Folder modes are not part of the integrity record,
  which hashes file contents only, so this changes no hash. `u+w` on files too
  was rejected: deletion depends only on folder permissions, and it would change
  more of what the author shipped.
- **Staging names.** A name has four staging entries:
  `vendor/.<name>.tingle-new/` (the staged tree), `vendor/.<name>.tingle-old/`
  (the old folder moved aside), `vendor/.<name>.tingle-trash/` (a folder on its
  way to deletion: the step-5 rollback below, and
  [`remove`](module-remove.md#removal-order)) and
  `commands/vendor/.<name>.json.tingle-new` (the staged map). `.tingle-trash` is
  distinct from `.tingle-old` on purpose: the recovery step rolls a lone
  `.tingle-old` back, and must never restore a folder that is being deleted. A
  leftover `.tingle-trash` is always safe to delete.
- **External tools.** The write steps, and the rollback, call the external
  `mv`, `cp` and `rm`, not bash builtins or functions that wrap them in-process.
  The tests inject failures and signals through `PATH` shims of these tools (see
  [Tests](#tests)), and the shipped code has no test hooks.

A replacement swaps the whole folder: nothing that was added inside the old
`vendor/<name>/`, including bundled libraries and run-time files, is carried
over.

### Failed write and rollback

When a write step fails and the process is still alive, an EXIT trap undoes the
work for whichever step had been reached
([#386](https://github.com/darthjee/tingle/issues/386)). The command then exits
with status 1 and nothing written, and the refusal follows the usual
`tingle module install: <what>; <what to do>` shape.

| Step that fails | Rollback |
|---|---|
| 2: stage, hash, write the record | Delete `.tingle-new`. |
| 3: move the old folder (or orphan folder) aside | Nothing moved; delete `.tingle-new`. |
| 4: rename `.tingle-new` into `vendor/<name>/` | Rename `.tingle-old` back to `vendor/<name>/` (on a replacement); delete `.tingle-new`. |
| 5: stage or rename the map | Delete the staged `commands/vendor/.<name>.json.tingle-new`. On a fresh install, delete the new `vendor/<name>/`. On a replacement, rename the new `vendor/<name>/` to `.tingle-trash`, rename `.tingle-old` back, then delete `.tingle-trash`. The old map was never touched (the rename is the only write to it). |
| 6: delete `.tingle-old` | Nothing to undo; see below. |

- **Step-5 rollback on a replacement.** Deleting the new tree in place could
  fail partway and leave half a folder where `.tingle-old` must go back, so the
  new tree is renamed to `.tingle-trash` first. This is the same pattern
  `remove` uses.
- **The rollback itself fails:** print what was left behind and say to retry.
  Every state a partial rollback can leave is one the
  [recovery step](#recovery-step) repairs on the next run.
- **Step 6 fails:** the new module is fully installed and works. `install`
  prints its normal `Installed …`/`Replaced …` line, warns on stderr that
  `vendor/.<name>.tingle-old/` was left behind (the next install or remove of
  that name deletes it), and exits 0.
- **Signals.** INT and TERM run the same rollback when they arrive during
  step 2. During the short rename steps 3 to 5 they are ignored
  (`trap '' INT TERM`), so the swap completes, as `install/update.sh` does for
  its swap phase. They are also ignored for the whole rollback, which is a few
  renames and deletes. Only SIGKILL, a crash or a power loss can leave the
  in-between states, and the recovery step handles those.
- The [lock](#lock) is released after any rollback.
- **Cost.** A rollback is a few renames, plus one tree deletion in the worst
  case. The tree is copied only once, at step 2.

Rollback alternatives considered:

| Rejected | Why |
|---|---|
| Cleanup only (delete staged files, never move folders back) | A failure at step 4 or 5 would leave a broken module until the next run. |
| No cleanup at all, relying only on the recovery step | A plain failure, such as a full disk, should not leave a broken module behind. |
| A non-zero exit when step 6 fails | It would report a working install as a failure to scripts. |
| Not ignoring signals during steps 3–5 | Unwinding a half-done swap in reverse adds failure modes to a window of a few renames. |

### Alternatives to the overall approach

The write procedure keeps the two-part layout (code in `vendor/<name>/`, map in
`commands/vendor/<name>.json`) and makes it robust with the recovery step, the
rollback trap, the lock shared with `tingle update` and the writability checks,
reusing the patterns `install/update.sh` already uses. Weighed against the
approach as a whole and rejected
([#386](https://github.com/darthjee/tingle/issues/386)):

| Rejected | Why |
|---|---|
| An intent journal (`vendor/.<name>.tingle-txn`) | Every move is one atomic rename, so the on-disk state is already unambiguous (see [Recovery step](#recovery-step)). A journal adds a file format and new failure modes without adding information. |
| The map inside the module folder (the loader globs `vendor/*/commands.json`) | A replacement would be atomic, but it reopens the loader, the registry layout, the "either half takes the name" rules, `list` and `remove`, all settled by #364/#367. Out of scope for #386. |
| A symlink swap (`vendor/<name>` a symlink to a versioned folder) | An atomic rename over a symlink needs `mv -T`, which the BSD `mv` on macOS lacks; tingle never follows or creates a symlink under `vendor/`: [check 4](#check-details) refuses one ([#390](https://github.com/darthjee/tingle/issues/390)); and it would still not be atomic with the map. |
| Documenting a manual recovery only | It leaves the data loss of an interrupted replacement in place. |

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
- The record is read back by the shared re-hash routine,
  [`module_rehash`](#the-re-hash-routine)
  ([#387](https://github.com/darthjee/tingle/issues/387)).

## Interruption guarantee

State left by a run that is cut off:

| Cut off | Fresh install | Replacement |
|---|---|---|
| before or during step 2 | Nothing registered. A partial `.tingle-new` may remain. | The old module works. A partial `.tingle-new` may remain. |
| between steps 3 and 4 | (no step 3) | The old map is registered but `vendor/<name>/` is missing: its commands fail to run. `.tingle-old` and `.tingle-new` remain. The next `install` or `remove` of the name rolls `.tingle-old` back. |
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
- The next `install` or `remove` of the same name runs the
  [recovery step](#recovery-step) first
  ([#386](https://github.com/darthjee/tingle/issues/386)). A replacement cut
  off between steps 3 and 4 is rolled back: `.tingle-old` is renamed back to
  `vendor/<name>/`, so the old module works again with its old map, and the
  drift guard then runs on it as usual. A `.tingle-old` beside a
  `vendor/<name>/` is deleted, and leftover `.tingle-new` and `.tingle-trash`
  folders and a leftover staged map are deleted. No interruption can lose the only copy of the old code.
- The other cut-off points are safe without a rollback: during step 2 the old
  module is intact; between steps 4 and 5 the new folder's record matches its
  files, so a retry passes the drift guard; between steps 5 and 6, or partway
  through step 6, the new module is installed.
- A write step that fails while the process is alive is
  [rolled back](#failed-write-and-rollback) at once. INT and TERM are ignored
  during steps 3 to 5, so only SIGKILL, a crash or a power loss can leave the
  in-between states of this table.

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
| `--check` on an installed module without `--replace` | Reports the "already installed" refusal and exits 1. |
| `--replace` over a module whose map the loader skips | The drift guard runs on its folder, then the module is replaced (the fix `list` points to). |
| `--force` without `--replace` | Refused, nothing written. |
| Valid map, but `main.sh` lacks the execute bit | Refused. |
| Symlink anywhere in the module source tree | Refused, nothing written. |
| Source tree holds `.tingle-integrity.json`, or another top-level `.tingle-*` entry | Refused, nothing written; the message names the entry. |
| A file or folder name in the module source tree holds a newline | Refused, nothing written. |
| The same version and zip hash installed again | The normal rule of check 4: refused unless a replacement was requested. With `--replace`, it proceeds as a reinstall; with `--force` too, it repairs a drifted module. |
| A replacement switches between `--path` and install by name | The normal replacement rule applies. The new record replaces the old one entirely: no old `source`, `version` or `zip_sha256` survives, and no history is kept. |
| Install root not writable | Refused before the lock is taken; nothing written. |
| `vendor/` or `commands/vendor/` not writable (or, when absent, the install root or `commands/`) | Refused by check 10 before anything is written. |
| `test -w` passes but a write still fails (read-only mount, ACLs, root) | The [rollback](#failed-write-and-rollback) restores the tree; exit 1. |
| Another `install`, `remove` or `tingle update` holds the lock | Refused at once with the busy text; nothing written. |
| Lock whose pid is gone, or with no pid file, or a non-numeric pid | Stale: cleared by an atomic rename to `<lock>.stale.<pid>`, with a message, and taken. |
| Pid reuse: a stale lock's pid now belongs to an unrelated live process | Refused as busy (known limitation, as in `tingle update`); the message says the lock can be removed by hand. |
| Two processes clearing the same stale lock | The stale lock is cleared by an atomic rename to `<lock>.stale.<pid>`, then deleted, so only one clearer wins. A clearer that finds another pid in the folder it renamed has taken a fresh lock: it puts it back, so neither deletes the other's fresh lock. Each clearer then retries the `mkdir`. |
| The lock's pid is a live process of another user (`kill -0` fails with `EPERM`) | Refused as busy, never cleared as stale. |
| Lock holder killed by SIGKILL | The lock goes stale and the next run clears it. |
| Install root on a network filesystem, shared by several hosts | Known limitation: locking across hosts is not supported. |
| Interrupted while copying | Only `.tingle-new` is left; nothing is registered; the next install or remove of the name deletes it in the recovery step. |
| Replacement interrupted after the old folder is moved aside (between steps 3 and 4) | The old map stays, [`tingle module list`](module-list.md) reports an `interrupted replacement`, and the next `install` or `remove` of the name rolls `.tingle-old` back before its checks. |
| An interrupted replacement of an orphan folder (no map) | The rollback restores the orphan folder, so the state is unchanged. |
| `vendor/<name>/` deleted by hand while a `.tingle-old` from a failed step 6 remains | Recovery brings the old code back. Harmless: recovery runs only at the start of `install --replace` or `remove`, which then overwrite or delete it, and the drift guard checks it against its own record. |
| `remove` of a name that left only a `.tingle-old` | Recovery turns it into an orphan folder, which `remove` then deletes. |
| A staging entry of the name is a symlink, or is not a folder | Refused with a message naming it; nothing deleted. |
| A leftover staged map `commands/vendor/.<name>.json.tingle-new`, alone or next to an installed module | Deleted by the recovery step of the next `remove <name>` or `install [--replace] <name>`; `list` reports it. |
| `vendor/<name>` or `commands/vendor/<name>.json` is a symlink (even dangling, or to another module) | Refused by check 4, even with `--replace`; nothing written, nothing read through the link. |
| A new module's command equals one declared by an installed map the loader skips | Refused by check 5, naming the owner. `--replace` of the broken owner works. |
| A write step 2 to 5 fails | Rolled back; exit 1; the tree is as before the run. |
| Step 6 fails | Success line, a warning that `.tingle-old` was left behind, exit 0. |
| The rollback itself fails | What was left is printed, with the advice to retry; the recovery step repairs it on the next run. |
| A signal during the rollback | INT and TERM are ignored for the whole rollback. |
| INT or TERM during step 2 / during steps 3 to 5 | Rolled back / ignored, and the install completes. |
| Module ships a read-only folder (`0555`) | Staged with `u+w` on folders; files keep their bits; the integrity record is unchanged; later replacement and removal leave no leftovers. |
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
| `commands.json` or `module.json` is a symlink | Refused by check 1 or check 2, with the symlink text of check 8; nothing is read through the link. |
| `module.json` is missing, or has no string `name` | Refused by check 2. |
| `module.json`'s root is an array, a string, a number or `null` | Refused by check 2 (it has no `name`). |
| `module.json` `name` fails the name pattern | Refused by check 2. |
| `module.json` `name` differs from the `vendor/<x>/` folder in the map's paths | Refused by check 6. |
| `module.json` has no `min_tingle_version` | Check 2a passes; no warning. |
| `min_tingle_version` equal to or below the installed version | Check 2a passes. Compared per component as integers, so an installed `0.10.0` accepts `0.9.0`. |
| `min_tingle_version` above the installed version | Refused by check 2a; nothing written. A refused `--replace` leaves the installed module in place. |
| `min_tingle_version` not a string, or not `X.Y.Z` | Refused by check 2a; the value is never echoed raw. |
| Installed tingle version unknown (`"unknown"`, no `tingle.json`, or an unreadable or corrupt one) | Check 2a is skipped with a warning on stderr; the install proceeds. |
| `module.json` holds a key tingle does not know | Not refused by the guard chain (see [Module metadata](README.md#module-metadata) and [Compatibility](README.md#compatibility)). |
| `version` or `description` is a number, an object, an array, a boolean or `null` | Refused by check 2b; the value is never echoed raw; nothing written. |
| `description` is an empty string | Accepted; it means "no description". |
| `version` or `description` holds control characters or a newline | Accepted; sanitized (`?`) only when printed. |
| `module.json` has the same key twice | The last one wins (`jq` behaviour); no special rule. |
| `Commands.json` on a case-insensitive file system (macOS) | Known limitation, accepted. The lookup is by exact name and may match there. The file is copied with its original case. |
| Source on another file system or mount | No special case: the snapshot and staging copy the tree, they never rename it. |
| A setuid, setgid or sticky bit in the source | Installed without the bit. |

## Tests

These tests run in the [shell test harness](README.md#test-harness).

- Valid module: code and map both present, the map written last.
- Invalid JSON: nothing written.
- Map refusals of the shared reader, each refused with nothing written (on `jq`
  1.6, 1.7.1, 1.8.1 and 1.8.2, and bash 3.2 and 5.2): a command value that is
  not an object; a number, boolean, array or object in `path`, `short_help` or
  `long_help`; a `\u0000`, ESC, DEL or C1 character in a command name or in
  `path`; a raw NUL byte (probes X01 to X04).
- A control character in `short_help` or `long_help` is not a refusal: the map
  installs, and the help text read from it holds `?` in its place.
- Reserved module name: refused, the message names the collision, nothing
  written.
- A hub verb (`help`, `resolve`, `commands`) as the module name: refused with
  `module name '<name>' is reserved`, nothing written, with `--check` too.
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
- Leftover `.tingle-new` or `.tingle-trash` folders from an earlier run, and a
  `.tingle-old` beside `vendor/<name>/`: removed by the recovery step before the
  checks.
- Replacement: the old code is kept as `.tingle-old` until the new map is
  written, then deleted.
- Install root not writable: refused before the lock is taken.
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
- `--prune-images` ([#410](https://github.com/darthjee/tingle/issues/410)), with
  `docker` faked: without `--replace`, a usage error (exit 2) with the exact
  text, nothing written; with `--replace`, the old version's image that the new
  one does not declare is removed after the write, with `Removed image …`; an
  image the new version still declares (also under a retag, by ID) is kept as
  `still declared by the new version`; core, shared-with-another-module,
  in-use and absent images are kept with their reasons; Docker missing or down
  refuses with exit 1 and writes nothing; a refused drift guard calls no Docker
  command; a rolled-back write removes no image; `--check` prints `Would remove
  image …` and never calls `docker image rm`; a malformed `images` in either
  version never refuses the install.
- `--replace` with the same version and zip hash: reinstalled.
- `--check`: exits with the same status as the real run; the install root is
  byte-identical afterwards; the temp dir is removed; the catalog is not
  refreshed; the trust notice is printed.
- Check 2a ([#376](https://github.com/darthjee/tingle/issues/376)), in both
  harness lanes: no key; a value equal to, lower than and higher than the
  installed version; the `0.10.0` vs `0.9.0` trap; a non-string, `v1.0.0`,
  `1.0`, `>=1.0.0` and a value with control characters (refused, sanitized);
  an `"unknown"` version, a missing and a corrupt `tingle.json` (warning, then
  installed); `--check` with the same status; a refused `--replace` leaves the
  old module untouched and the lock released.
- Check 2b ([#391](https://github.com/darthjee/tingle/issues/391)), in both
  harness lanes: `version` and `description` each as a number, an object, an
  array, a boolean and `null` (refused, with the key and the expected type);
  the same refusal with `--check` and the same status; a refused `--replace`
  leaves the old module untouched and the lock released; the value, with control
  characters, is not echoed raw; an empty `description`, a long `version`, a
  `version` such as `latest` and control characters in either string are
  accepted; unknown keys (`source`, `homepage`, `requires`) are accepted; a
  duplicate key resolves to the last one.
- Check 2, non-object root: `module.json` as `[]`, `"x"` and `null` is refused
  with nothing written.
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
- Names claimed by skipped maps
  ([#390](https://github.com/darthjee/tingle/issues/390)): a new module whose
  command collides with a command declared by an installed map the loader
  skips is refused by check 5, one fixture per skip reason (a collision with a
  core command, a collision with another module, an unsafe path, an invalid or
  reserved command name in another entry), with the exact refusal text and
  nothing written; a name that fails `command_name_is_valid` and an unparsable
  map claim nothing; `install --replace <broken>` of that module is accepted.
- Symlinked halves (#390): `install --replace` over a symlinked `vendor/<name>`
  and over a symlinked map is refused with the symlink text and nothing is
  written, with a sentinel file in the link's target unchanged; the same for a
  dangling link and for a link to another module's folder (which is left with
  its record intact). Run on the Debian and Alpine lanes too.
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
  The function is [`module_snapshot`](#installmodulesh-interface)
  ([#387](https://github.com/darthjee/tingle/issues/387)). A test-only hook in
  production code
  (for example `TINGLE_TEST_AFTER_SNAPSHOT`) to drive the race end to end was
  rejected, and so was leaving the guarantee untested.

`install/module.sh` interface
([#387](https://github.com/darthjee/tingle/issues/387)):

- **Copies.** The hub's and `install/module.sh`'s copies of `JQ_MAP_PROGRAM`,
  `read_command_map`, `module_name_is_valid`, `command_name_is_valid` and
  `command_path_is_safe` are byte-identical.
- **Re-hash.** `module_rehash` returns 0 on a match, 1 on drift and 2 on a
  missing, corrupt or unknown-`format` record, with the documented
  NUL-terminated records, `extra` entries last, and nothing on stdout for 2.
- **Return, not exit.** The step and query functions return on a refusal and
  never exit.
- **Fail-closed guard.** `--force` without `--replace`, passed straight to
  `module_install_main`, is refused, and nothing is written.
- **Release.** The release zip contains `install/module.sh`.

Write-procedure robustness
([#386](https://github.com/darthjee/tingle/issues/386)):

- **Recovery.** Each interrupted state is built directly on disk, never by
  racing a real kill:
  - `.tingle-old` with no `vendor/<name>/`;
  - `.tingle-old` and `vendor/<name>/` both present;
  - a lone `.tingle-new`;
  - a lone `.tingle-trash`;
  - a lone staged map `commands/vendor/.<name>.json.tingle-new`, alone and next
    to an installed module (#390);
  - only a `.tingle-old`, with neither map nor folder.

  For each state, assert what each command does:
  - `install --replace` and `remove`: the recovery, then the normal result;
  - `install --check`: the `Would recover …` line, with the tree byte-identical
    before and after;
  - `list`: the `interrupted replacement` finding.

  A staging entry that is a symlink or not a folder: refused, the entry named,
  nothing deleted.
- **Rollback.** Each of steps 2, 3, 4 and 5 is made to fail, on both a fresh
  install and a replacement. Assert exit 1 and a tree identical to
  before the run, including the `.tingle-trash` path of the step-5 rollback. A
  step-6 failure gives exit 0, the success line, the warning, and a leftover
  `.tingle-old` that the next run deletes.
- **Signals.** TERM during step 2 rolls back. TERM during steps 3 to 5 is
  ignored and the install completes. TERM during the rollback does not
  interrupt it.
- **Lock:**
  - a lock held by a live pid is refused with the busy text, and nothing is
    written;
  - a dead pid, a missing pid file or a non-numeric pid is cleared with a
    message and taken;
  - `<lock>.stale.*` leftovers are removed;
  - `install --check`, `list`, `check` and the loader never create the lock,
    and `--check` reports a live lock;
  - the fetch step runs before the lock is taken;
  - `tingle update`'s generalized busy message;
  - a live process of another user holds the lock;
  - a slow clearer never clears a fresh lock that a faster clearer took.
- **Writability.** For `install` and `remove`, each of these is refused before
  anything is written: a non-writable install root, `vendor/`,
  `commands/vendor/`, and `commands/` when `commands/vendor/` is absent.
  `--check` reports the same refusal.
- **`u+w`.** A module that ships a `0555` folder installs with owner-writable
  folders, files keep their bits, the integrity record is unchanged, and the
  module can be replaced and removed with no leftovers.

How the hard cases are produced:

- **Failure and signal injection uses `PATH` shims.** Tests put fake `mv`, `cp`
  and `rm` first on `PATH`, as [`fake_command`](README.md#faking-commands)
  rules. A fake fails, or sends TERM to its parent, only when
  its arguments match the step under test (for example a destination of
  `vendor/<name>`), and otherwise runs the real tool. The shipped code has no
  test hooks; this is why the write steps must call the external tools (see
  [Write procedure](#write-procedure)). Rejected: a test-only
  `TINGLE_TEST_FAIL_STEP` variable, which ships a test hook in production code;
  and failing steps through permissions only, which cannot reach steps 4 and 5
  independently and does not work as root.
- **Permission tests run as a user other than root.** Writability and `u+w`
  tests cannot fail as root. Both images of the
  [shell test harness](README.md#test-harness) run as a non-root user. This
  sub-issue (#394) adds the fixture that makes these tests fail loudly when run
  as root, instead of passing or skipping silently. Rejected: skipping them
  under root, because Docker-based CI would then never run them.
- **Platforms.** Traps, `trap '' INT TERM` and `mkdir` locking are checked on
  bash 3.2 and bash 5.x by the harness's two [lanes](README.md#lanes) (Alpine
  bash 3.2.57 and Debian bash 5.x). Behaviour that reproduces on macOS only,
  like [D3](technical-checks.md#d3-a-z-under-a-utf-8-locale), is checked by
  hand on a Mac.

## Implementation notes (#394)

[#394](https://github.com/darthjee/tingle/issues/394) shipped `install/lock.sh`
and `install/module.sh`. Where the code proved the text above wrong or left it
open, the text was corrected in place, and each change is recorded here with
its reason, as #393 did for the loader. `install/module.sh` and its tests are
the reference.

| # | Change | Reason |
|---|---|---|
| 1 | `tingle update`'s busy refusal is the two-line text of [Write lock](README.md#write-lock), with the installer's own prefix and quoting: `installer.sh: another tingle operation on '<target>' is in progress (pid <pid> holds '<lock>'); nothing was changed`, then `installer.sh: if no tingle operation is running, remove '<lock>' by hand`. When the lock cannot be taken for another reason it prints `installer.sh: could not take the lock '<lock>'; nothing was changed`; the separate "could not write the lock file" text is gone. | The holder may now be a module command. The shared helper prints nothing and returns status 2 for every "cannot take" cause, so the caller has one text for all of them. |
| 2 | A lock whose pid is a live process of another user (`kill -0` fails with `EPERM`, for example pid 1) is held, not stale. The old `update.sh` code treated it as stale. | `EPERM` proves the process exists. Clearing its lock would let two writers run at once on a shared install root. A planted pid 1 then blocks writers, which is already an accepted [limitation](#lock). |
| 3 | Checks 1 and 2 run before the [recovery step](#recovery-step), still under the lock. Under `--check`, a bad map or `module.json` is refused before any `Would recover …` line. | The recovery step needs the target name, which comes from `module.json` (check 2, which also reads check 1's command list). Both read only the snapshot, so running them first changes nothing under the install root. |
| 4 | The `--path` [trust notice](README.md#trust-notices) is printed by `module_install_main` when `MODULE_ORIGIN` is `path` or empty: on stderr, with no prefix, after check 0 passes, in a real run and under `--check`. [#395](https://github.com/darthjee/tingle/issues/395)'s `main.sh` must not print it again. | One place prints it, so real runs and dry runs cannot differ. A source refused by check 0 gets the refusal only. |
| 5 | `module_snapshot <src> <dest>`: `<dest>` must not exist and its parent must be the private `mktemp -d` folder. The snapshot root keeps the source folder's mode. The snapshot and staging copies run under `umask 0`, and snapshot folders get `u+w`. | `cp -RP` copies into an existing `<dest>` as a subfolder, so `<dest>` must be new. `umask 0` keeps the `rwx` bits as shipped (the snapshot's parent is private; staging strips the special bits). `u+w` lets the trap delete a module that ships `0555` folders. |
| 6 | The texts the specs did not set are fixed by `install/module.sh`, all with the `tingle module install: ` prefix, and listed under [module-install.md Messages](module-install.md#messages). | Tests assert every refusal exactly. |
| 7 | Snapshot refusals name an entry by its full resolved source path. Checks 7, 8 and 9 name it relative to the module tree. | The snapshot walks the source, whose path the user can fix. Checks 7 to 9 run on the snapshot, whose temporary path means nothing to the user. |
| 8 | `module_rehash` is stricter than the first text: any symlinked folder in a recorded path (not only one leading outside `vendor/<name>/`) makes the record corrupt, and so does a recorded path holding a NUL or a newline; a `<module_dir>` that is a symlink or not a folder returns 2. Its stderr reasons start with `module_rehash: `. It ships with #394, not #395. | Telling where a symlinked folder leads means following it, which the drift guard must never do. tingle never writes such paths (check 9 refuses newlines). Check 11 needs the routine. |
| 9 | Files are hashed with one process per batch of up to 500 files, falling back to `tingle_sha256` per file when a batch fails. | One process for the whole module can exceed the argument-length limit (`ARG_MAX`) of a large module. |
| 10 | A run ended by a signal exits 1. | The orchestrator exits only 0 or 1 ([Exit codes](README.md#exit-codes)); status 2 is for usage errors. |
| 11 | Recovery: a `.tingle-old` next to a symlinked `vendor/<name>` is kept, and check 4 refuses the run. A real run's recovery prints nothing. Check 5 also counts maps whose file name is not a valid module name, and skips a map that is a symlink or not a regular file without reading through it. | Deleting `.tingle-old` there would destroy the only real folder because of a link the user placed. Only `--check` has a recovery line to print. Check 5 counts every installed map ([#390](https://github.com/darthjee/tingle/issues/390)), and nothing under `commands/vendor/` is read through a link or opened as a FIFO. |
| 12 | Known limitation: a file name that is not valid UTF-8 comes out of `jq -R` with U+FFFD in place of the bad bytes. The record then names no file, and such a module always shows drift. | `jq` handles text only. Such names are rare in a module, and the drift guard still fails closed: `--force` replaces the module. |
| 13 | `installer.sh`'s helper list gains `lock.sh`. `module.sh` stays out. | `update.sh` sources `lock.sh`, so a release without it must be refused before anything starts. The installer still never sources `module.sh`. |
| 14 | A symlinked `commands.json` or `module.json` is refused by check 1 or 2, with check 8's symlink text, not by check 8. | Checks 1 and 2 read those files, and nothing is ever read through a link. |
