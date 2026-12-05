# Spec: `tingle module list`

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#396](https://github.com/darthjee/tingle/issues/396).

The shared contracts are in [README.md](README.md). This is the fourth feature
in the [merge order](README.md#merge-order). The `tingle module` command itself
(registration, entrypoint and dispatch) is described in
[module-install.md](module-install.md#the-tingle-module-command).

## Usage

```
tingle module list
```

`list` reports what is installed and what is inconsistent. It changes nothing.

`list` takes no flag and no argument. `list --help` prints the usage line on
stdout and exits 0; an extra positional or an unknown option is a usage error
(see [Exit codes](#exit-codes)). It never re-hashes a file: the integrity check is
[`tingle module check`](README.md#tingle-module-check). What is reported is set
below; how it is printed is set in [Output format](#output-format)
([#381](https://github.com/darthjee/tingle/issues/381)).

## Output format

One block per module, everything on stdout, sorted. There is no `--json` for
now (see [Deferred](README.md#deferred)).

```
foo  1.2.0  (default)
  foo-run     Run the foo thing.
  foo-lint    Lint with foo.

bar  (path)
  bar         Bar tool.
  ! missing file: vendor/bar/main.sh
    → tingle module install --replace --force --path <dir>

Other findings:
  ! interrupted install: vendor/.baz.tingle-new/
    → tingle module remove baz cleans it up
```

- **Block per module**, separated by a blank line:
  - **Header line:** the module name, then its [origin](README.md#curation) in
    parentheses (`default`, `<source name>`, `path` or `unknown`), as a plain
    value with no badge. Between them goes the recorded version, from the
    [integrity record](README.md#integrity-record): `foo  1.2.0  (default)`.
    It is omitted when the version is `null` (a `--path` install) or the record
    is missing or corrupt: `bar  (path)`, `baz  (unknown)` (see
    [Version visibility](README.md#version-visibility),
    [#378](https://github.com/darthjee/tingle/issues/378)). `list` shows no
    `module.json` metadata (no description, no declared version);
    [`show`](README.md#tingle-module-show) is the detailed view.
  - **Commands:** indented two spaces. The name and `short_help` are aligned in
    columns, in the style of `tingle help`.
  - **Findings** for the module come after its commands. Each is an indented
    line `! <finding>: <detail>`, followed by an indented `→ <recovery>` line
    taken from the [findings table](#findings).
- **Other findings:** findings that belong to no installed module (orphan
  folders, orphan maps, skipped maps, interrupted installs, interrupted
  replacements, unmanaged entries, symlinks of a module that has no block) go in
  a trailing `Other findings:` section, in the same `!`/`→` shape. The section
  is printed only when it has entries. A finding that is about a module with a
  block (a leftover staged map next to an installed module, a symlinked folder
  of a registered module) goes in that module's own block instead
  ([#390](https://github.com/darthjee/tingle/issues/390)).
- **Streams:** all of `list`'s report goes to stdout, findings included. stderr
  carries only the loader's own warnings (printed by the hub in the same
  invocation) and real errors. The exit status stays 0.
- **Order:** modules sorted by name, and commands sorted by name within a
  module, both with `LC_ALL=C`. Other findings are sorted by path.
- **Untrusted text:** catalog text, `module.json` metadata and file names are
  printed with every control character (C0, DEL, C1) replaced with `?` (see
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).
  The `short_help` of a command is already sanitized by the map reader: every
  control character is replaced with `?` at read time (see the
  [map reading contract](README.md#map-reading-contract),
  [#388](https://github.com/darthjee/tingle/issues/388)).
- **Stability:** this human format is not a stable interface and may change. A
  machine-readable form, if it comes later, applies to `list`, `show` and
  `check` together.

Alternatives considered:

- **A compact table** (`NAME VERSION ORIGIN COMMANDS`) with a separate findings
  section: rejected, because it loses the command help and puts each finding
  away from its module.
- **Showing the declared version** (`module.json`'s `version`) in `list`, next
  to the recorded one or as a fallback for it: rejected (see
  [Version visibility alternatives](README.md#version-visibility-alternatives)).
- **Showing the `description`** of `module.json` in `list` (on its own indented
  line under the header, or at the end of the header line): rejected (see
  [Metadata alternatives](README.md#metadata-alternatives)).
- **Plain `name: cmd…` lines:** rejected as less readable.
- **Findings on stderr:** rejected, because findings are part of what `list`
  reports.
- **`list --check`** (re-hashing in `list`): rejected, because it would mix
  `list`'s cheap read with re-hashing; the check is `tingle module check`.

## What it reads

| Path | Used for |
|---|---|
| `tingle commands --status`, run as `"$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null` | the registered vendor commands (module, name, `short_help`) and the skipped maps with the loader's own reason: the **only** source of both ([#390](https://github.com/darthjee/tingle/issues/390), see [`commands --status`](loader.md#commands---status)) |
| `commands/vendor/*.json` | which map files exist (orphan maps, unmanaged names, symlinks); never parsed by `list` |
| `vendor/<name>/` | orphan folders and referenced files |
| `vendor/<name>/module.json` | only for its [findings](#findings) (required at install; may be absent from a hand-placed module); no metadata is displayed |
| `<root>/tingle.json` | the installed tingle version, for the `Requires newer tingle` finding |
| `vendor/<name>/.tingle-integrity.json` | the [integrity findings](#integrity-findings) and the recorded origin |
| `sources/cache/` | only to compare an installed module's recorded zip hash; never fetched, never refreshed |
| `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-old/`, `vendor/.<name>.tingle-trash/`, `commands/vendor/.<name>.json.tingle-new` | interrupted installs, removals and replacements (the staged map included) |
| the names of the entries of `vendor/` | directories that are neither a valid module name nor a valid staging form (unmanaged entries); a regular file is ignored |

`list` gets the *registered commands* and the *skip reasons* from the one
loader and never re-validates a map or copies its policy
([#390](https://github.com/darthjee/tingle/issues/390)). The records are read
with `IFS=<TAB> read`; no field is ever empty, and a record kind `list` does not
know is ignored. The dispatching invocation's own loader warnings still appear
once on stderr, since `list` runs through the hub, and `--status` is run with
`2>/dev/null`. If `commands --status` exits non-zero, `list` prints a one-line
message on stderr and exits 1 (see [Exit codes](#exit-codes)). Every check of a
path under `vendor/` or `commands/vendor/` tests `-L` before `-e` or `-d`, and
`list` never reads or hashes through a symlink.

## Empty registry

`list` prints the plain `no modules installed` message on stdout whenever **no
module block would be printed**, and exits 0
([#390](https://github.com/darthjee/tingle/issues/390)). Then, if there are
findings, it prints a blank line and the `Other findings:` section. The first
line is therefore always the answer to "what is installed".

```
no modules installed

Other findings:
  ! orphan folder: vendor/foo/
    → tingle module remove foo
```

- "No module block" means no registered map has a folder (a real folder, or a
  symlink, which is flagged in the block). A map that is registered but has no
  folder is an **orphan map**: its commands are live, so it is reported in
  `Other findings:` with its commands listed under the finding, indented as in
  a module block. It is not "installed", so the message still applies. A skipped
  map registers nothing, so it makes no block either: its finding is in
  `Other findings:`.
- The exit status stays 0.
- Inconsistencies are still reported when the registry is empty: a leftover or
  orphan folder can exist with no map at all.

Alternatives considered: *suppressing the message when findings exist* (the
output would start with a different shape, and scripts could not rely on the
first line); *printing only the findings* (it hides that nothing works).

## Installed modules

For each module, `list` reports:

- the module name;
- the commands it registers;
- its [origin](README.md#curation): `default`, `<source name>` or `path`.

The origin is the `source` field of the
[integrity record](README.md#integrity-record) that tingle wrote at install,
never a value taken from the catalog. It is shown as that plain value, with no
badge or other mark of endorsement. A module whose record is missing or corrupt
shows `unknown`; tingle never guesses or backfills it. The layout is set in
[Output format](#output-format).

### Metadata

`tingle module install` requires `vendor/<name>/module.json`, with a string
`name` ([#385](https://github.com/darthjee/tingle/issues/385)), but a module
placed by hand may lack it. Its absence is not a finding. It is
the only place for the module author's module-level metadata (version,
description, min_tingle_version), which never appears as a top-level key of the
command map. Its schema is in
[Module metadata](README.md#module-metadata)
([#391](https://github.com/darthjee/tingle/issues/391)).

`list` reads `module.json` **only for its findings** (`Invalid module.json`,
`Requires newer tingle` and `Invalid min_tingle_version`), in one `jq` read per
module and never through a symlink. It displays none of its metadata. It never
compares the `name` of `module.json` with the folder: once installed, the
folder name is the module name, and tampering is the job of
[`tingle module check`](README.md#tingle-module-check).

Because the module's author writes this file, a `source` field in it is
self-declared: it is never used as the module's origin, so a module cannot
declare the origin that `list` shows. tingle's own
[integrity record](README.md#integrity-record) is kept apart from the file.

For anything about integrity, that record, which says what tingle actually
installed, is authoritative: a `version` or `source` in `module.json` is never
used for the [index comparison](#integrity-findings). As a module's version,
`list` shows only the recorded one, never the `version` of `module.json`, not
even when the record holds none; a difference between the two is not a finding
(see [Version visibility](README.md#version-visibility),
[#378](https://github.com/darthjee/tingle/issues/378)).

tingle has no `--version` option today.

`list` shows no runtime dependencies: a module does not declare them
([#374](https://github.com/darthjee/tingle/issues/374), deferred).

`list` does not read or show a module's
[Docker images](README.md#docker-images)
([#375](https://github.com/darthjee/tingle/issues/375)). A module does not
declare them in the first version: a declaration is deferred with
[#374](https://github.com/darthjee/tingle/issues/374). Should one be added, it
stays optional and informational, and a module without one is never refused for
that reason.

`list` reads the optional `min_tingle_version` key of `module.json` for its
[findings](#findings) (`Requires newer tingle` and
`Invalid min_tingle_version`), and compares it with the installed version from
`<root>/tingle.json`
([#376](https://github.com/darthjee/tingle/issues/376); see
[Compatibility](README.md#compatibility)).

## Findings

`list` flags the following, without failing: the exit status stays 0.

| Finding | Condition | Recovery |
|---|---|---|
| Orphan folder | `vendor/<name>/` has no `commands/vendor/<name>.json` | [`tingle module remove <name>`](module-remove.md) deletes the folder, or `tingle module install --replace` replaces it (see [check 4](install-guard.md#check-details)) |
| Orphan map | `commands/vendor/<name>.json` has no `vendor/<name>/` | `tingle module remove <name>` deletes the map, or `tingle module install --replace` replaces it |
| Missing file | a map entry's `path` does not exist or is not executable | remove the module, or replace it with [`tingle module install --replace --force`](module-install.md#replacement) |
| Skipped map | the loader skips the map (a `skipped` record of `commands --status`, other than an invalid module name) | depends on the reason; see the [remedy table](#skipped-maps) |
| Unmanaged entry | a `commands/vendor/*.json` whose stem fails the module name pattern, or a directory under `vendor/` that is neither a valid module name nor a valid staging form | tingle cannot manage this name; remove it by hand |
| Symlink | `vendor/<name>` or `commands/vendor/<name>.json` is a symlink (also dangling, or to another module) | `tingle module remove <name>` unlinks it; the target is not touched |
| Interrupted replacement | `vendor/.<name>.tingle-old/` is present and `vendor/<name>/` is absent | `tingle module install --replace <name>`, or `tingle module remove <name>`; both recover first |
| Interrupted install | a `.<name>.tingle-new/` or `.<name>.tingle-trash/` folder is left under `vendor/`, a `.<name>.tingle-old/` beside `vendor/<name>/`, or a staged map `commands/vendor/.<name>.json.tingle-new` | `tingle module remove <name>` cleans it up (installing the same name again also does) |
| Invalid module.json | `vendor/<name>/module.json` is present and does not parse, has a root that is not an object, or has a `version` or `description` that is not a string | `tingle module install --replace --force <name>` |
| Missing integrity record | `vendor/<name>/` has no `.tingle-integrity.json` | `tingle module install --replace --force <name>` |
| Corrupt integrity record | the record is not valid JSON, has an unknown `format`, has an unsafe path, or has the wrong shape | `tingle module install --replace --force <name>` |
| Index changed for an installed version | the record's `source` is a source (not `path`) whose local cache lists the same name and `version` with a different `sha256` | check with the source, then `tingle module install --replace --force <name>` |
| Requires newer tingle | `module.json`'s `min_tingle_version` is above the version in `<root>/tingle.json` (reachable only by downgrading tingle after the install) | `tingle update`, or install an older version of the module |
| Invalid min_tingle_version | `module.json`'s `min_tingle_version` is present and is not a string matching `^[0-9]+\.[0-9]+\.[0-9]+$` | replace the module with a fixed one (`tingle module install --replace --force <name>`) |

A recovery that replaces a module includes `--force`, because the
[drift guard](install-guard.md#replacement-and-the-drift-guard) treats a missing
or corrupt record, and a missing file, as drift and would refuse a plain
`--replace`. For a module whose origin is `path` (or `unknown`), the remedy
reads `tingle module install --replace --force --path <dir>`.

- Leftover staging folders and staged maps are reported as interrupted
  installs, never as modules or orphan folders.
- **Interrupted replacement**
  ([#386](https://github.com/darthjee/tingle/issues/386)). A replacement cut
  off between moving the old folder aside and moving the new one in leaves the
  old map registered, no `vendor/<name>/`, and the old code only in
  `vendor/.<name>.tingle-old/`. `list` reports this state as its own finding,
  `! interrupted replacement: vendor/.<name>.tingle-old/`, **instead of** the
  orphan-map finding for that name: the orphan-map remedy would have pointed at
  a fix that destroyed the old code under the old rules. Both remedies run the
  [recovery step](install-guard.md#recovery-step) first, which rolls the old
  code back, so the drift guard then sees the old module. As for every remedy
  that installs, a module whose origin is `path` reads
  `tingle module install --replace --path <dir>`.
- `list` stays read-only and lock-free: it never recovers anything itself, and
  never takes the [lock](install-guard.md#lock). While an `install`, `remove`
  or `tingle update` holds the lock, `list` may briefly report an in-flight
  state (for example an interrupted install, or an interrupted replacement
  during the swap). The renames and the map-last order keep that state
  harmless, and the finding goes away once the writer finishes.
- For a skipped map, `list` gives the same reason as the loader's warning,
  followed by what to do about it, as `! skipped map:
  commands/vendor/<name>.json: <reason>`. The reason is the text of the
  `skipped` record of `commands --status`, byte for byte
  ([#390](https://github.com/darthjee/tingle/issues/390)); a change of loader
  text cannot drift from `list`. The reasons are every reason in
  [Warning and error text](README.md#warning-and-error-text): not a valid
  command map, invalid or reserved command name, redefines a core command,
  redefines a module command, unsafe path, and declares no commands. The
  invalid-module-name case is reported as an
  [unmanaged entry](#unmanaged-entries) instead.
- A skipped map registers nothing, so none of its commands is reported as
  registered.
- **Invalid module.json**
  ([#391](https://github.com/darthjee/tingle/issues/391)). `list` prints
  `! invalid module.json: <reason>`, with one of the fixed reasons
  `not valid JSON`, `not an object`, `version is not a string` or
  `description is not a string`. The value is never echoed. A file that does not
  parse or is not an object gets one line, and no metadata of it is used: no
  compatibility finding is produced for that module. When only a key has the
  wrong type, that key is ignored and the rest is used, and a module with
  several wrong keys gets one line per reason, in the order above. An invalid
  `min_tingle_version` keeps its own finding. A missing `module.json` is not a
  finding. The exit status stays 0, and the module's commands still run (the
  loader never reads `module.json`). After a validated install this state is
  reachable only by a hand edit or a hand-placed module, so the recovery is the
  replacement of the module (with `--path <dir>` for a `path` or `unknown`
  origin, as above).
- **Compatibility findings**
  ([#376](https://github.com/darthjee/tingle/issues/376)). `Requires newer
  tingle` prints `! requires newer tingle: <min> (installed: <installed>)`;
  `Invalid min_tingle_version` prints `! invalid min_tingle_version: <value>`,
  where `<value>` is the value as compact JSON (`jq -c`), never echoed raw: it
  goes through the
  [untrusted-text rules](README.md#untrusted-text-on-the-terminal). The value
  is pattern-validated before it is compared or printed as a version. The
  versions are compared per component, as integers, as in
  [check 2a](install-guard.md#check-details). There is no finding when the
  module has no `module.json`, when the key is absent, or when the installed
  version is unknown (`"unknown"`, no `tingle.json`, or an unreadable or
  corrupt one). The exit status stays 0, and the module's commands still run.
- `list` runs through the hub, so the loader's own warnings also appear on
  stderr in the same invocation.

### Skipped maps

The recovery advice per reason stays in `list`, as a small table keyed by the
**fixed prefix** of the reason (the part before the quoted name). It is the only
policy `list` holds; the reason text itself always comes from the loader.

| Reason prefix | Recovery |
|---|---|
| `not a valid command map` | `tingle module install --replace --force <name>` with a fixed module, or `tingle module remove <name>` |
| `invalid or reserved command name` | the same |
| `unsafe path for` | the same |
| `declares no commands` | the same |
| `redefines core command` | `tingle module remove <name>`, or replace it with a version that renames the command |
| `redefines module command` | `tingle module remove <name>` or remove the module that owns the command, then reload |

(The prefixes are the loader's, so the test below fails when one changes.)

### Unmanaged entries

([#390](https://github.com/darthjee/tingle/issues/390).) Install only writes
valid names, so an entry whose name fails the module name pattern was placed by
hand, and tingle does not extend its own deleting to a name it cannot validate:
[`remove`](module-remove.md) keeps refusing such names. `list` reports each one
in `Other findings:`, with the path sanitized:

```
  ! unmanaged entry: commands/vendor/My_Mod.json
    → tingle cannot manage this name; remove it by hand
```

- A `commands/vendor/*.json` whose stem fails the pattern: the loader already
  warns about it, and `--status` reports it as a skipped map with the
  invalid-module-name reason. `list` turns that record into this finding.
- A **directory** under `vendor/` whose name is neither a valid module name nor
  one of the four valid staging forms (`.<name>.tingle-old`, `.tingle-new`,
  `.tingle-trash` with a valid `<name>`). A staging entry with an invalid name
  (`.Bad.tingle-new`) is an unmanaged entry too.
- A regular file under `vendor/` or any non-`.json` file under
  `commands/vendor/` is ignored, so `.DS_Store` is never a finding.
- `list` does not claim that `remove` can clean the entry. Every other remedy
  `list` prints is one that `remove` accepts, and a test keeps it so (see
  [Tests](#tests)).

Alternatives rejected: *`remove` accepts any existing name* (a name could reach
a path before it is validated: `../x`, a leading `-`); *`remove --unmanaged
<path>`* (new surface for a hand-made problem); *not flagging them* (a folder
under `vendor/` would stay invisible).

### Staging leftovers

([#390](https://github.com/darthjee/tingle/issues/390).) No new command:
`tingle module remove <name>` runs the
[recovery step](install-guard.md#recovery-step) and cleans every staging entry
of the name, the staged map included. `list` reports the staged map
`commands/vendor/.<name>.json.tingle-new` under the existing interrupted
install finding, with the same remedy:

```
  ! interrupted install: commands/vendor/.baz.json.tingle-new
    → tingle module remove baz cleans it up
```

The staged map is never loaded (the globs skip dot-names), so it is not in
`--status`; `list` finds it by name. Next to an installed module it is reported
in that module's own block. `list` stays read-only and never cleans on its own.

### Symlinks

([#390](https://github.com/darthjee/tingle/issues/390).) A module installed by
tingle never holds a symlink as its folder or its map, so one there was placed
by hand. tingle never follows a symlink under `vendor/` or `commands/vendor/`:

```
  ! symlink: vendor/foo (not followed)
    → tingle module remove foo unlinks it; the target is not touched
```

(or `! symlink: commands/vendor/<name>.json (not followed)`.)

- The finding is in the module's own block when the module is registered and has
  a folder, and in `Other findings:` otherwise. It takes the place of the orphan
  folder or orphan map finding for that link: its target is never examined.
- `list` never reads `module.json` or the integrity record through a link, so a
  symlinked folder shows the origin `unknown`, with no version. `--status` still
  reports the commands, since the loader reads the map as it always has.
- A dangling symlink, and a link to another module's folder, are flagged like any
  other: `-L` is tested first, and nothing is read through the link. The finding
  is for the link (`vendor/b`), and the module it points at (`vendor/a`) is
  unaffected.
- A symlink *inside* a module folder is unchanged: `list` never re-hashes, and
  `tingle module check` reports it as drift when it is recorded.

Alternative rejected: *following the link as a supported development workflow*
(it needs reading and hashing through links, and breaks the rule that no file
outside `vendor/<name>/` is read). A dev-link feature can come later as its own
issue.

### Integrity findings

The last three findings come from the
[integrity record](README.md#integrity-record)
([#370](https://github.com/darthjee/tingle/issues/370)).

- The module's commands still run in every case.
- A corrupt record is treated like a missing one (origin `unknown`, nothing to
  compare), and `list` also warns that it is corrupt.
- The index comparison reads only the local catalog cache: there is no network
  access and no refresh. If the source or the entry is no longer in the cache,
  nothing is reported, since a module that left its index is not an integrity
  problem.
- `list` reads the record and **never re-hashes** a file, so it does not report
  changed or extra files. Only the explicit check,
  [`tingle module check`](README.md#tingle-module-check), does: it reports
  changed and missing recorded files, and extra files as information. The record
  itself never counts as an extra file.
- The "Missing file" finding still catches a deleted or non-executable command
  file.
- Ship order (see [Merge order](README.md#merge-order)): the record ships with
  the first `install`
  ([#395](https://github.com/darthjee/tingle/issues/395)), so a legitimately
  installed module always has one. If `install` were ever to ship without it,
  `list` ([#396](https://github.com/darthjee/tingle/issues/396)) must soften
  "Missing integrity record" to an "integrity unknown" note until the module is
  installed again.

## Exit codes

| Result | Status |
|---|---|
| Modules listed, with or without findings | 0 |
| No modules installed, with or without findings | 0 |
| `commands --status` exits non-zero | 1, `tingle module list: cannot read the loader status`, on stderr; nothing else is printed |
| `list --help` | 0, usage on stdout |
| An extra positional argument (`list x`) or an unknown option | 2, usage error: `tingle module list: unexpected argument '<x>'` or `tingle module list: unknown option '<x>'`, then the usage line, on stderr |

`list` exits 0 for every result, 1 only if the loader status cannot be read, and
2 only for a usage error, detected by
`shell/module/main.sh` before anything else runs. See
[Exit codes](README.md#exit-codes) and
[Usage errors and help](README.md#usage-errors-and-help)
([#389](https://github.com/darthjee/tingle/issues/389)).

## Completion

`list` takes no argument and no flag, so completion suggests nothing after
`list`. The `list` subcommand itself is offered at the first level of
`tingle module`. See [README.md → Completion](README.md#completion)
([#389](https://github.com/darthjee/tingle/issues/389)). The `list` issue
([#396](https://github.com/darthjee/tingle/issues/396)) adds its usage lines,
its help line and its completion row.

## Edge cases

| Case | Behaviour |
|---|---|
| No modules | Exit 0 and the `no modules installed` message on stdout. |
| No module block but findings (orphan folder, orphan map, leftovers) | `no modules installed`, a blank line, then `Other findings:`; exit 0. |
| Orphan map (live commands, no folder) | In `Other findings:` with its commands listed under the finding; the message `no modules installed` still applies. |
| Map file or `vendor/` directory with an invalid name | `! unmanaged entry`, remove by hand; `remove` still refuses the name. |
| `.DS_Store`, or any non-`.json` file under `commands/vendor/`, or a file under `vendor/` | Ignored. |
| Staged map `commands/vendor/.<name>.json.tingle-new`, alone or beside an installed module | Interrupted install; in the module's block when it has one; `remove <name>` cleans it. |
| `vendor/<name>` or `commands/vendor/<name>.json` is a symlink (also dangling, or to another module) | `! symlink`, not followed; origin `unknown`; `remove <name>` unlinks it. |
| `commands --status` exits non-zero | One-line message, exit 1. |
| `commands --status` prints a record kind `list` does not know | Ignored. |
| `commands/vendor/` present but empty | Same as absent. |
| Module installed from a source | The header shows its recorded version. |
| Module installed with `--path` (recorded version `null`) | The header shows no version, even when `module.json` declares one. |
| Integrity record missing or corrupt | The header shows `(unknown)` and no version; the integrity finding applies. |
| `module.json` `version` differs from the recorded version | The header shows the recorded one; no finding. |
| Map with no folder, or folder with no map | Flagged; `remove <name>` cleans it up. |
| Map entry whose file was deleted by hand | Flagged as missing. |
| Install interrupted while copying | Reported as an interrupted install. |
| Replacement interrupted after the old folder is moved aside | The old map stays; an `interrupted replacement` is reported instead of an orphan map, with the remedy `tingle module install --replace <name>` or `tingle module remove <name>`. |
| Only a `.tingle-old`, with neither map nor folder | Reported as an `interrupted replacement`. |
| A write in progress in another process | `list` takes no lock and may briefly report the in-flight state; it clears once the writer finishes. |
| `remove` interrupted after deleting the map | The orphan folder is flagged. |
| tingle downgraded below a module's `min_tingle_version` | Flagged as `Requires newer tingle`; the module is still registered; exit 0. |
| `min_tingle_version` not a string, or not `X.Y.Z` (placed by hand, or edited after install) | Flagged as `Invalid min_tingle_version`; the value is sanitized; exit 0. |
| Installed tingle version unknown, or no `module.json` | No compatibility finding. |
| `module.json` does not parse, or its root is not an object | Flagged as `Invalid module.json`; no metadata is used, so no compatibility finding; exit 0. |
| `module.json` has a `version` or `description` that is not a string | Flagged as `Invalid module.json` (one line per reason); only that key is ignored; exit 0. |
| `module.json` has no `description`, or holds unknown keys | Nothing is shown and nothing is flagged. |
| `module.json` `name` differs from the folder | Not compared; no finding. |

## Tests

These tests run in the [shell test harness](README.md#test-harness).

- Empty registry: exit 0 and a plain message
  ([#390](https://github.com/darthjee/tingle/issues/390)):
  - with no findings, the message alone;
  - with findings (an orphan folder, an orphan map with live commands, leftovers),
    the message first, a blank line, then `Other findings:`, exit 0.
- One module with two commands: both listed.
- No `module.json` metadata is shown: not the `description`, and not the
  declared `version`.
- An orphan folder, an orphan map, a missing or non-executable file and
  leftover staging folders are each flagged.
- A map the loader skips is flagged with the loader's reason (added by these
  specs). One fixture per row of the
  [warning text table](README.md#warning-and-error-text): the reason printed by
  `list` equals the loader's (`commands --status`), so a change of loader text
  cannot drift from `list`; the recovery table covers every reason prefix
  ([#390](https://github.com/darthjee/tingle/issues/390)).
- Unmanaged entries (#390): an invalid-named map file and an invalid-named
  folder under `vendor/` are flagged `! unmanaged entry` with the path
  sanitized; `remove <name>` of either still refuses; a `.DS_Store` in
  `vendor/` and in `commands/vendor/` is ignored.
- Staging leftovers (#390): each of the four staging entries and the staged map
  alone is reported, the staged map also in a module's block next to an
  installed module; `list` writes nothing.
- Symlinks (#390): a symlinked folder and a symlinked map, a dangling link, and
  `vendor/b` linked to `vendor/a`, each flagged and not followed (origin
  `unknown` for a folder link; `a` and its record unaffected); a sentinel file
  in the target is untouched.
- `commands --status` exits non-zero: one line on stderr and exit 1; an unknown
  record kind is ignored.
- Consistency (#390): for every finding `list` can emit, run the remedy it
  prints on the fixture and assert that the finding is gone; every remedy other
  than "remove it by hand" is accepted by `remove` (or `install --replace`).
- The recorded origin of a module is shown.
- Version ([#378](https://github.com/darthjee/tingle/issues/378)):
  - a source install shows its recorded version in the header;
  - a `path` install shows no version, even when `module.json` declares one;
  - a missing or corrupt record shows `(unknown)` with no version;
  - a `module.json` `version` that differs from the record changes nothing in
    the output and produces no finding.
- A `source` field in `module.json` claiming `default` is ignored: the recorded
  origin is shown.
- A module with no integrity record shows the origin `unknown`.
- A missing integrity record is flagged; the exit status stays 0.
- A corrupt record, or one with an unknown `format`, is flagged as corrupt, with
  a warning, and the module shows the origin `unknown`; the exit status stays 0.
- The same version listed in the cache with a different `sha256` is flagged as
  "Index changed for an installed version"; it is never flagged for a module
  whose `source` is `path`.
- `list` never re-hashes: its output is unchanged after a module file is
  edited.
- Block layout: header line (name and origin in parentheses), commands indented
  two spaces with aligned `short_help`, then `!` findings, each followed by a
  `→` remedy line; blocks separated by a blank line.
- The `Other findings:` section appears only when it has entries.
- `LC_ALL=C` order of modules, of commands within a module, and of other
  findings (by path).
- Findings go to stdout; stderr carries only the loader's warnings.
- Remedies that replace a module include `--force`, with `--path <dir>` for a
  `path` origin.
- `.tingle-old` with no `vendor/<name>/` (with the old map, and with neither
  map nor folder): reported as `interrupted replacement` with its remedy, and
  not as an orphan map; the tree is byte-identical afterwards.
- A `.tingle-old` beside `vendor/<name>/`, a lone `.tingle-new`, a lone
  `.tingle-trash` and a lone staged map: each reported as an interrupted
  install.
- `list` never creates the lock directory, and runs while a live lock is held.
- Usage ([#389](https://github.com/darthjee/tingle/issues/389)): `list x` and
  `list --bogus` exit 2 with the exact first line on stderr and the usage line
  after it; `list --help` exits 0 on stdout, also with an unknown option; and
  completion after `list` offers nothing and exits 0.
- An escape sequence in a catalog description, in `module.json` or in a file
  name is printed with `?` in place of each control character. An escape
  sequence in a `description` is never printed by `list`.
- Invalid `module.json` ([#391](https://github.com/darthjee/tingle/issues/391)),
  in both harness lanes:
  - one test per reason, with the exact line and its remedy, exit 0: not valid
    JSON, a root that is an array, a string or `null` (`not an object`), a
    non-string `version` and a non-string `description` (the value is never
    echoed);
  - a file that does not parse gives no compatibility finding, even when it
    holds a `min_tingle_version` text;
  - a wrong-typed `version` is ignored while a valid `min_tingle_version` is
    still used (for example `Requires newer tingle` still appears);
  - an invalid `min_tingle_version` keeps its own finding;
  - several wrong keys give one line per reason;
  - no `module.json`: no finding;
  - a `name` that differs from the folder: no finding;
  - unknown keys: no finding.
- Compatibility ([#376](https://github.com/darthjee/tingle/issues/376)), in
  both harness lanes:
  - after `tingle.json`'s version is lowered by hand below a module's
    `min_tingle_version` (simulating a downgrade): the exact
    `requires newer tingle` line and its remedy; exit 0;
  - an equal or lower minimum, including the `0.10.0` vs `0.9.0` trap: no
    finding;
  - an invalid value (a non-string, `v1.0.0`, `1.0`, `>=1.0.0`, control
    characters): `Invalid min_tingle_version`, sanitized; exit 0;
  - installed version `"unknown"`, `tingle.json` missing or corrupt, no
    `module.json`, or no key: no compatibility finding.
